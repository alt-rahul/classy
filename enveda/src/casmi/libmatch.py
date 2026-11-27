"""Library candidates and their spectral-match features: the "lib" pipeline stage (WP8).

PLAN.md 4.2 (library matching), 4.6 (fusion rule 1), 4.8 (assembly), 5.3 (validation masks).

Use
---
List the module as a plugin and put the stage after ``pool``::

    pipeline_plugins: [casmi.libmatch]
    pipeline_stages: [mass, pool, lib, features, score, assemble]

(``configs/b1_library.yaml``). The stage is registered under its own name, so importing
this module never changes runs that do not list it.

What the stage does, per batch
------------------------------
1. Library handle: ``state.extras["library"]`` (the validation harness passes one), else
   ``Library.load(lib_dir(cfg))``, cached per process. No library on disk: a warning, and
   the pool is left as it is (Baseline 0 behaviour), so a missing artefact cannot sink a run.
2. Per molecule (sorted ids): ``Library.search_by_mass(M, cfg.lib_mass_tol_ppm,
   queries=<the molecule's test rows>)``. Passing the rows (they carry ``molecule_id``) lets
   the validation guard apply that molecule's exclusions; when ``state.extras["validation"]``
   is present its ``library_mask`` is passed as well (the two are OR-ed, so this is
   harmless). Pairs are same-polarity only (``search_by_mass``). If the DB pool was found
   with every adduct replaced by its polarity default (``pool_attempt`` default_adduct*,
   PLAN risk 11), the library is searched at that mass too.
3. One row per LIB structure, columns ``LIB_COLUMNS``: the search output renamed with a
   ``lib_`` prefix (``LIB_FEATURE_MAP``), plus

   - ``lib_best_cos`` / ``lib_n_matched``: the similarity fusion reads (``cfg.lib_sim``:
     cos_max = best (query spectrum, reference) cosine; ent_max = same for entropy;
     cons_cos = query consensus vs reference consensus; max_cos_cons = the larger of
     cos_max and cons_cos; mean_cos_ent = (cos_max + ent_max) / 2; graded = over ALL pairs
     of the candidate, (query spectrum, reference spectrum) and (query consensus, reference
     consensus) of the same polarity (and adduct family for consensus), the pair that
     passes the stricter fusion rule (1, then 1b), then has the higher cosine, then more
     matched peaks (``graded_evidence``): the search's single best pair can be a 2-peak
     spectrum with cosine 1.0 that hides a 20-peak match at 0.98) and the matched peaks of
     the pair it came from (graded: that pair's; cons_cos: cons_n_matched; else
     n_matched_best);
   - ``lib_graded_cos`` / ``lib_graded_n`` (the best-graded pair, ``graded_evidence``) and
     ``lib_cos_n<k>`` for k in ``GRADED_KS`` (best cosine over the candidate's spectrum and
     consensus pairs with at least k matched peaks; NaN if none);
   - pool context per molecule: ``lib_pool_n`` (LIB candidates), ``lib_pool_best`` and
     ``lib_pool_second`` (best and second-best lib_best_cos, NaN if absent), ``lib_rank``
     (1 = best lib_best_cos in the molecule, ties by search order), ``lib_gap`` (own
     lib_best_cos minus the best other LIB candidate's).

4. Join with the DB pool on (molecule_id, ik14): a LIB structure that the DB pool also holds
   becomes ONE row with ``tier = "lib"``, the DB row's prior columns (in_np, counts, ...)
   and ``db_tier`` = the DB row's tier; LIB structures not in the DB pool get ``db_tier``
   NA and no priors. LIB rows keep the library SMILES (the train label). ``is_lib`` is True
   on LIB rows, False elsewhere. Rows stay grouped by molecule_id.
5. Report columns on ``state.molecules``: lib_n, lib_n_db (also in the DB pool), lib_best,
   lib_second, lib_n_rule1 (candidates passing fusion rule 1 at the configured thresholds).

Fusion (``casmi.fusion.fuse``) then applies rule 1 (lib_best_cos >= fusion_lib_cos_min and
lib_n_matched >= fusion_lib_min_matched: 3 + lib_best_cos) and, when the config turns them
on, rule 1b (band or additive) and the demotion (``fusion.lib_extra_rules``). The values in
``configs/b1_library.yaml`` and why: docs/EXPERIMENTS.md, "WP8 tuning".

Inference-path rule (PLAN 7): numpy, pandas and casmi modules only.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import paths, pipeline
from .config import Config

__all__ = [
    "LIB_FEATURE_MAP",
    "LIB_COLUMNS",
    "LIB_SIMS",
    "GRADED_KS",
    "lib_dir",
    "get_library",
    "clear_library_cache",
    "lib_similarity",
    "graded_evidence",
    "lib_candidates",
    "merge_pool",
    "stage_lib",
]

log = logging.getLogger(__name__)

# Library.search_by_mass column -> pool column.
LIB_FEATURE_MAP: dict[str, str] = {
    "struct_idx": "lib_struct_idx",
    "mass_err_ppm": "lib_mass_err_ppm",
    "n_refs": "lib_n_refs",
    "n_refs_pol": "lib_n_refs_pol",
    "n_refs_tims": "lib_n_refs_tims",
    "has_tims": "lib_has_tims",
    "n_cons": "lib_n_cons",
    "cos_max": "lib_cos_max",
    "cos_mean": "lib_cos_mean",
    "ent_max": "lib_ent_max",
    "ent_mean": "lib_ent_mean",
    "cos_max_tims": "lib_cos_max_tims",
    "cos_mean_tims": "lib_cos_mean_tims",
    "ent_max_tims": "lib_ent_max_tims",
    "ent_mean_tims": "lib_ent_mean_tims",
    "cos_max_same_adduct": "lib_cos_max_same_adduct",
    "cos_mean_same_adduct": "lib_cos_mean_same_adduct",
    "ent_max_same_adduct": "lib_ent_max_same_adduct",
    "ent_mean_same_adduct": "lib_ent_mean_same_adduct",
    "cons_cos": "lib_cons_cos",
    "cons_ent": "lib_cons_ent",
    "cons_n_matched": "lib_cons_n_matched",
    "n_matched_best": "lib_n_matched_best",
    "best_ref_lib": "lib_best_ref_lib",
    "ce_dist_best": "lib_ce_dist_best",
}
GRADED_KS: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 8)
_DERIVED = (("lib_graded_cos", "lib_graded_n") + tuple(f"lib_cos_n{k}" for k in GRADED_KS)
            + ("lib_best_cos", "lib_n_matched", "lib_pool_n", "lib_pool_best", "lib_pool_second",
               "lib_rank", "lib_gap"))
LIB_COLUMNS: tuple[str, ...] = tuple(LIB_FEATURE_MAP.values()) + _DERIVED
LIB_SIMS = ("cos_max", "ent_max", "cons_cos", "max_cos_cons", "mean_cos_ent", "graded")
_ROW_COLUMNS = ("molecule_id", "query_mass", "ik14", "smiles", "formula", "mono_mass", "ppm_err",
                "tier", "is_lib")

_LIB_CACHE: dict[tuple, Any] = {}
_WARNED: set[str] = set()


def _warn_once(key: str, msg: str, *args: Any) -> None:
    if key not in _WARNED:
        _WARNED.add(key)
        log.warning(msg, *args)


# --- library handle --------------------------------------------------------------------

def lib_dir(cfg: Config) -> Path:
    """Library directory: ``cfg.lib_dir`` (relative paths under ``paths.PROCESSED``), else
    ``paths.PROCESSED / "library"``."""
    d = str(getattr(cfg, "lib_dir", "") or "").strip()
    if not d:
        return paths.PROCESSED / "library"
    p = Path(d)
    return p if p.is_absolute() else paths.PROCESSED / p


def _cfg_key(cfg: Config) -> tuple:
    names = ("frag_tol_same_da", "frag_tol_cross_da", "entropy_weighted", "intensity_floor",
             "top_n_peaks", "keep_precursor", "precursor_window_low_da",
             "precursor_window_high_da", "clean_max_above_precursor_da", "consensus_merge_da",
             "intensity_transform", "mass_tol_min_da")
    return tuple(getattr(cfg, n) for n in names)


def get_library(state: pipeline.State | None, cfg: Config) -> Any:
    """The Library for this run (see module docstring, step 1), or None if none exists."""
    if state is not None and state.extras.get("library") is not None:
        lib = state.extras["library"]
        if _cfg_key(lib.cfg) != _cfg_key(cfg):
            _warn_once("cfg", "libmatch: the library handle was loaded with other cleaning or "
                       "fragment settings than the run config; its own settings are used")
        return lib
    d = lib_dir(cfg)
    key = (str(d), _cfg_key(cfg))
    if key in _LIB_CACHE:
        return _LIB_CACHE[key]
    if not (d / "meta.parquet").exists():
        _warn_once(f"missing:{d}", "libmatch: no library at %s; LIB candidates skipped", d)
        return None
    from .library import Library

    t0 = time.perf_counter()
    lib = Library.load(d, cfg)
    log.info("libmatch: library %s loaded (%d spectra, %d structures) in %.1f s", d,
             lib.n_spectra, lib.n_structures, time.perf_counter() - t0)
    _LIB_CACHE[key] = lib
    return lib


def clear_library_cache() -> None:
    _LIB_CACHE.clear()
    _WARNED.clear()


# --- features --------------------------------------------------------------------------

def lib_similarity(res: pd.DataFrame, cfg: Config) -> tuple[np.ndarray, np.ndarray]:
    """(lib_best_cos, lib_n_matched) per search row, from ``cfg.lib_sim``."""
    how = str(cfg.lib_sim)
    if how not in LIB_SIMS:
        raise ValueError(f"lib_sim must be one of {LIB_SIMS}, got {how!r}")

    def num(c: str) -> np.ndarray:
        return pd.to_numeric(res[c], errors="coerce").to_numpy(dtype=np.float64)

    cos, ent, cons = num("cos_max"), num("ent_max"), num("cons_cos")
    nm, nmc = num("n_matched_best"), num("cons_n_matched")
    if how == "cos_max":
        return cos, nm
    if how == "ent_max":
        return ent, nm
    if how == "cons_cos":
        return cons, nmc
    if how == "mean_cos_ent":
        with np.errstate(invalid="ignore"):
            return (cos + ent) / 2.0, nm
    if how == "graded":
        if "_g_cos" not in res.columns:
            raise ValueError("lib_sim 'graded' needs graded_evidence columns (_g_cos, _g_n)")
        return num("_g_cos"), num("_g_n")
    # max_cos_cons: the larger of the two (cons wins only when strictly larger)
    use_cons = np.nan_to_num(cons, nan=-np.inf) > np.nan_to_num(cos, nan=-np.inf)
    return np.where(use_cons, cons, cos), np.where(use_cons, nmc, nm)


def _grade(cos: np.ndarray, n: np.ndarray, cfg: Config) -> np.ndarray:
    """Pair grade: 4 x (passes rule 1) + 2 x (passes rule 1b thresholds) + cos / 2."""
    c = np.nan_to_num(cos, nan=-1.0)
    k = np.nan_to_num(n, nan=0.0)
    r1 = (c >= cfg.fusion_lib_cos_min) & (k >= cfg.fusion_lib_min_matched)
    rb = (c >= cfg.fusion_lib_weak_cos_min) & (k >= cfg.fusion_lib_weak_min_matched)
    return r1 * 4.0 + rb * 2.0 + c / 2.0


def graded_evidence(lib: Any, qs: Any, struct_idx: np.ndarray, exclude_mask: np.ndarray | None,
                    cfg: Config) -> tuple[np.ndarray, np.ndarray, dict[int, np.ndarray]]:
    """(cosine, matched peaks) of each candidate structure's best-graded pair, plus
    ``{k: best cosine over its pairs with >= k matched peaks}`` for k in ``GRADED_KS``.

    Pairs: every non-excluded reference spectrum of the structure against every query
    spectrum of the same polarity, and every non-excluded reference consensus against every
    query consensus of the same polarity and adduct family; fragment tolerance as in
    ``Library.search_by_mass`` (``frag_tol_same_da`` when both are timsTOF, else
    ``frag_tol_cross_da``, from the library's config). Best = highest ``_grade``, then
    cosine, then matched peaks, then lower pair index. NaN / 0 without pairs.

    The best-graded pair follows from the per-k maxima: rule 1 holds iff cos_k[K1] >=
    c1, then the chosen cosine is cos_k[K1]; else rule 1b iff cos_k[Kw] >= cw (cosine
    cos_k[Kw]); else the overall best cosine. So thresholds with K in ``GRADED_KS`` can be
    tuned offline from the ``lib_cos_n<k>`` columns.
    """
    from .library import _expand_ranges
    from .similarity import pair_scores_batch

    cand = np.asarray(struct_idx, dtype=np.int64)
    nc = cand.size
    best_cos = np.full(nc, np.nan)
    best_n = np.zeros(nc, dtype=np.float64)
    at_k = {k: np.full(nc, np.nan) for k in GRADED_KS}
    if nc == 0 or qs is None or len(qs) == 0:
        return best_cos, best_n, at_k
    lcfg = lib.cfg
    same, cross = float(lcfg.frag_tol_same_da), float(lcfg.frag_tol_cross_da)
    ex = None if exclude_mask is None else np.asarray(exclude_mask, dtype=bool)
    owners, coss, ns = [], [], []

    def run(qstore, q_pol, q_tims, q_fam, rstore, r_rows, r_own, r_pol, r_tims, r_fam):
        pq_l, pr_l, po_l, tol_l = [], [], [], []
        for q in range(len(qstore)):
            if qstore.n_peaks[q] == 0:
                continue
            sel = r_pol[r_rows] == q_pol[q]
            if q_fam is not None:
                sel &= r_fam[r_rows] == q_fam[q]
            sel = np.flatnonzero(sel)
            if not sel.size:
                continue
            pq_l.append(np.full(sel.size, q, np.int64))
            pr_l.append(r_rows[sel])
            po_l.append(r_own[sel])
            tol_l.append(np.where(r_tims[r_rows[sel]] & bool(q_tims[q]), same, cross))
        if not pq_l:
            return
        pq_, pr_ = np.concatenate(pq_l), np.concatenate(pr_l)
        cos, ncos, _, _ = pair_scores_batch(
            qstore.mz, qstore.intensity, qstore.offsets, rstore.mz, rstore.intensity,
            rstore.offsets, pq_, pr_, np.concatenate(tol_l), weighted=lcfg.entropy_weighted)
        owners.append(np.concatenate(po_l))
        coss.append(np.asarray(cos, dtype=np.float64))
        ns.append(np.asarray(ncos, dtype=np.float64))

    refs, own = _expand_ranges(lib.struct_spec[cand, 0], lib.struct_spec[cand, 1])
    if ex is not None:
        k = ~ex[refs]
        refs, own = refs[k], own[k]
    q_tims = np.asarray(qs.instrument_family == "timstof", dtype=bool)
    run(qs.store, qs.polarity, q_tims, None, lib.store, refs, own, lib.spec_pol, lib.spec_tims,
        None)
    if len(qs.cons_store):
        cr, cown = _expand_ranges(lib.struct_cons[cand, 0], lib.struct_cons[cand, 1])
        if ex is not None:
            k = ~lib.consensus_mask(ex)[cr]
            cr, cown = cr[k], cown[k]
        cq_tims = np.asarray(qs.cons_instrument_family == "timstof", dtype=bool)
        run(qs.cons_store, qs.cons_polarity, cq_tims, qs.cons_family, lib.cons_store, cr, cown,
            lib.cons_pol, lib.cons_tims, lib.cons_family)
    if not owners:
        return best_cos, best_n, at_k
    o = np.concatenate(owners)
    c = np.concatenate(coss)
    n = np.concatenate(ns)
    g = _grade(c, n, cfg)
    order = np.lexsort((np.arange(o.size), -n, -np.nan_to_num(c, nan=-1.0), -g, o))
    first = np.ones(order.size, dtype=bool)
    first[1:] = o[order][1:] != o[order][:-1]
    b = order[first]
    best_cos[o[b]] = c[b]
    best_n[o[b]] = n[b]
    for k in GRADED_KS:
        sel = n >= k
        if sel.any():
            m = np.full(nc, -np.inf)
            np.maximum.at(m, o[sel], c[sel])
            at_k[k] = np.where(np.isfinite(m), m, np.nan)
    return best_cos, best_n, at_k


def _pool_context(df: pd.DataFrame) -> pd.DataFrame:
    """lib_pool_n, lib_pool_best, lib_pool_second, lib_rank, lib_gap (rows of one or more
    molecules, in search order inside each molecule)."""
    n = len(df)
    out = {c: np.full(n, np.nan) for c in ("lib_pool_best", "lib_pool_second", "lib_gap")}
    out["lib_pool_n"] = np.zeros(n, dtype=np.int64)
    out["lib_rank"] = np.zeros(n, dtype=np.int64)
    if not n:
        return df.assign(**out)
    mids = df["molecule_id"].astype(str).to_numpy(dtype=object)
    sim = df["lib_best_cos"].to_numpy(dtype=np.float64)
    for mid in sorted(set(mids)):
        idx = np.flatnonzero(mids == mid)
        s = sim[idx]
        key = np.where(np.isnan(s), np.inf, -s)
        order = np.lexsort((np.arange(idx.size), key))
        rank = np.empty(idx.size, dtype=np.int64)
        rank[order] = np.arange(1, idx.size + 1)
        fin = np.sort(s[~np.isnan(s)])[::-1]
        best = fin[0] if fin.size else np.nan
        second = fin[1] if fin.size > 1 else np.nan
        out["lib_pool_n"][idx] = idx.size
        out["lib_rank"][idx] = rank
        out["lib_pool_best"][idx] = best
        out["lib_pool_second"][idx] = second
        other_best = np.where(rank == 1, second, best)
        out["lib_gap"][idx] = s - other_best
    return df.assign(**out)


def _search_one(lib: Any, mid: str, masses: list[float], sub: pd.DataFrame, cfg: Config,
                hooks: Any) -> pd.DataFrame | None:
    mask = None
    if hooks is not None:
        try:
            mask = hooks.library_mask(lib, mid)
        except Exception:  # noqa: BLE001 - the guard still applies its own mask
            log.exception("libmatch: validation library_mask failed for %s", mid)
    parts = []
    for M in masses:
        r = lib.search_by_mass(float(M), tol_ppm=cfg.lib_mass_tol_ppm, queries=sub,
                               exclude_mask=mask, min_da=cfg.mass_tol_min_da)
        if len(r):
            from .library import prepare_queries

            qs = prepare_queries(sub, lib.cfg, M=float(M))
            gc, gn, gk = graded_evidence(lib, qs, r["struct_idx"].to_numpy(np.int64), mask, cfg)
            r = r.assign(_M=float(M), _g_cos=gc, _g_n=gn,
                         **{f"_gk{k}": v for k, v in gk.items()})
            parts.append(r)
    if not parts:
        return None
    r = parts[0] if len(parts) == 1 else pd.concat(parts, ignore_index=True)
    return r.drop_duplicates("ik14", keep="first").reset_index(drop=True)


def lib_candidates(lib: Any, test_df: pd.DataFrame, molecules: pd.DataFrame, cfg: Config,
                   hooks: Any = None) -> pd.DataFrame:
    """LIB rows for every molecule of ``molecules`` (``_ROW_COLUMNS`` + ``LIB_COLUMNS``),
    grouped by molecule_id in sorted order, search order inside a molecule."""
    tdf = test_df.assign(molecule_id=test_df["molecule_id"].astype(str))
    pos = tdf.groupby("molecule_id", sort=True).indices
    n = len(molecules)
    mol_ids = molecules["molecule_id"].astype(str).to_numpy(dtype=object)
    m_arr = pd.to_numeric(molecules["M"], errors="coerce").to_numpy(dtype=np.float64)
    m_pool = (pd.to_numeric(molecules["M_pool"], errors="coerce").to_numpy(dtype=np.float64)
              if "M_pool" in molecules.columns else m_arr)
    attempt = (molecules["pool_attempt"].astype(object).fillna("").astype(str).to_numpy(dtype=object)
               if "pool_attempt" in molecules.columns else np.full(n, "", dtype=object))
    frames = []
    for i in np.argsort(mol_ids, kind="mergesort"):
        mid, M, mp = mol_ids[i], float(m_arr[i]), float(m_pool[i])
        if mid not in pos or not np.isfinite(M):
            continue
        masses = [M]
        if str(attempt[i]).startswith("default_adduct") and np.isfinite(mp) and abs(mp - M) > 1e-9:
            masses.append(mp)
        sub = tdf.iloc[np.sort(pos[mid])].reset_index(drop=True)
        r = _search_one(lib, mid, masses, sub, cfg, hooks)
        if r is None or not len(r):
            continue
        sim, nm = lib_similarity(r, cfg)
        f = pd.DataFrame({
            "molecule_id": mid,
            "query_mass": r["_M"].to_numpy(dtype=np.float64),
            "ik14": r["ik14"].astype(str).to_numpy(dtype=object),
            "smiles": r["smiles"].astype(object).to_numpy(dtype=object),
            "formula": r["formula"].astype(object).to_numpy(dtype=object),
            "mono_mass": r["mono_mass"].to_numpy(dtype=np.float64),
            "ppm_err": r["mass_err_ppm"].to_numpy(dtype=np.float64),
            "tier": "lib",
            "is_lib": True,
        })
        for src, dst in LIB_FEATURE_MAP.items():
            f[dst] = r[src].to_numpy()
        f["lib_graded_cos"] = r["_g_cos"].to_numpy(dtype=np.float64)
        f["lib_graded_n"] = r["_g_n"].to_numpy(dtype=np.float64)
        for k in GRADED_KS:
            f[f"lib_cos_n{k}"] = r[f"_gk{k}"].to_numpy(dtype=np.float64)
        f["lib_best_cos"] = sim
        f["lib_n_matched"] = nm
        frames.append(f)
    if not frames:
        return lib_candidates_empty()
    out = pd.concat(frames, ignore_index=True)
    out["lib_has_tims"] = out["lib_has_tims"].astype(bool)
    out["lib_best_ref_lib"] = out["lib_best_ref_lib"].astype(object)
    return _pool_context(out)


def merge_pool(pool: pd.DataFrame | None, lib_rows: pd.DataFrame | None) -> pd.DataFrame:
    """DB pool + LIB rows, deduplicated on (molecule_id, ik14) (module docstring, step 4).

    Every ``LIB_COLUMNS`` column, ``is_lib`` and ``db_tier`` exist in the result, also when
    there are no LIB rows (NaN / False / the DB tier)."""
    lib_rows = lib_candidates_empty() if lib_rows is None else lib_rows
    if pool is None:
        pool = pd.DataFrame({"molecule_id": pd.Series([], dtype=object),
                             "ik14": pd.Series([], dtype=object)})
    pool = pool.copy()
    pool["is_lib"] = False
    pool["db_tier"] = (pool["tier"].astype(object) if "tier" in pool.columns
                       else pd.Series([pd.NA] * len(pool), dtype=object, index=pool.index))
    in_lib = np.zeros(len(pool), dtype=bool)
    merged = lib_rows.copy()
    if len(lib_rows) and len(pool):
        pk = pool["molecule_id"].astype(str) + "|" + pool["ik14"].astype(str)
        lk = lib_rows["molecule_id"].astype(str) + "|" + lib_rows["ik14"].astype(str)
        in_lib = pk.isin(set(lk)).to_numpy()
        own = set(_ROW_COLUMNS) | set(LIB_COLUMNS)
        db_cols = [c for c in pool.columns if c not in own and c != "_key"]
        db_part = (pool.loc[in_lib, db_cols].assign(_key=pk[in_lib].to_numpy())
                   .drop_duplicates("_key"))
        merged = (lib_rows.assign(_key=lk.to_numpy())
                  .merge(db_part, on="_key", how="left", sort=False).drop(columns="_key"))
    elif len(lib_rows):
        merged["db_tier"] = pd.Series([pd.NA] * len(merged), dtype=object)
    parts = [f for f in (pool.loc[~in_lib], merged) if len(f)]
    out = (pd.concat(parts, ignore_index=True, sort=False) if len(parts) > 1
           else parts[0].reset_index(drop=True) if parts else pool.iloc[:0].copy())
    for c in LIB_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
    out["is_lib"] = out["is_lib"].fillna(False).astype(bool)
    for c in pool.columns:
        if c not in out.columns:          # pool columns absent from LIB-only rows
            out[c] = pd.Series([pd.NA] * len(out), dtype=object, index=out.index)
    cols = list(pool.columns) + [c for c in out.columns if c not in pool.columns]
    return out[cols].sort_values("molecule_id", kind="mergesort").reset_index(drop=True)


# --- the stage -------------------------------------------------------------------------

def _rule1_count(lib_rows: pd.DataFrame, cfg: Config) -> pd.Series:
    if not len(lib_rows):
        return pd.Series(dtype=np.int64)
    cos = lib_rows["lib_best_cos"].to_numpy(dtype=np.float64)
    nm = lib_rows["lib_n_matched"].to_numpy(dtype=np.float64)
    with np.errstate(invalid="ignore"):
        ok = (cos >= cfg.fusion_lib_cos_min) & (nm >= cfg.fusion_lib_min_matched)
    return pd.Series(ok.astype(np.int64)).groupby(
        lib_rows["molecule_id"].astype(str).to_numpy()).sum()


def stage_lib(state: pipeline.State, cfg: Config) -> pipeline.State:
    """Add LIB candidates with spectral-match features to ``state.pool`` (module docstring)."""
    mols = state.molecules
    lib = get_library(state, cfg)
    ids = mols["molecule_id"].astype(str)
    if lib is None:
        state.pool = merge_pool(state.pool, None)
        state.molecules = mols.assign(lib_n=0, lib_n_db=0, lib_best=np.nan, lib_second=np.nan,
                                      lib_n_rule1=0)
        return state
    t0 = time.perf_counter()
    rows = lib_candidates(lib, state.test_df, mols, cfg, state.extras.get("validation"))
    n_db = pd.Series(dtype=np.int64)
    if state.pool is not None and len(state.pool) and len(rows):
        pk = set(state.pool["molecule_id"].astype(str) + "|" + state.pool["ik14"].astype(str))
        lk = rows["molecule_id"].astype(str) + "|" + rows["ik14"].astype(str)
        n_db = pd.Series(lk.isin(pk).astype(np.int64).to_numpy()).groupby(
            rows["molecule_id"].astype(str).to_numpy()).sum()
    state.pool = merge_pool(state.pool, rows)
    if len(rows):
        g = rows.groupby(rows["molecule_id"].astype(str))
        n = g.size()
        best = g["lib_pool_best"].first()
        second = g["lib_pool_second"].first()
    else:
        n = best = second = pd.Series(dtype=np.float64)
    r1 = _rule1_count(rows, cfg)
    state.molecules = mols.assign(
        lib_n=ids.map(n).fillna(0).astype(np.int64).to_numpy(),
        lib_n_db=ids.map(n_db).fillna(0).astype(np.int64).to_numpy(),
        lib_best=ids.map(best).astype(np.float64).to_numpy(),
        lib_second=ids.map(second).astype(np.float64).to_numpy(),
        lib_n_rule1=ids.map(r1).fillna(0).astype(np.int64).to_numpy(),
    )
    log.debug("libmatch: %d molecules, %d LIB rows, %.2f s", len(mols), len(rows),
              time.perf_counter() - t0)
    return state


def lib_candidates_empty() -> pd.DataFrame:
    """An empty LIB row frame with the right columns."""
    empty = {c: pd.Series([], dtype=object) for c in _ROW_COLUMNS}
    empty.update({c: pd.Series([], dtype=np.float64) for c in LIB_COLUMNS})
    return pd.DataFrame(empty)


pipeline.register_stage("lib", stage_lib)


# =======================================================================================
# External spectral libraries: stage "lib_ext" (ROADMAP R2). Appended by R2; the code above
# is unchanged and runs exactly as before when "lib_ext" is not in cfg.pipeline_stages.
# =======================================================================================
#
# Use: put "lib_ext" right after "lib" (configs/r2_extlib.yaml)::
#
#     pipeline_plugins: [casmi.libmatch]
#     pipeline_stages: [mass, pool, lib, lib_ext, features, score, assemble]
#
# What it does, per batch:
# 1. External library handle: ``state.extras["ext_library"]``, else ``Library.load`` of
#    ``ext_lib_dir(cfg)`` (``cfg.extlib_lib_dir``, default PROCESSED/extlib/library, built by
#    ``scripts/build_extlib.py --stage library``), cached per process, plus its
#    ``ext_structures.parquet`` (mkey and train membership per structure). No library on
#    disk: a warning and the pool is left as the lib stage made it.
# 2. Per molecule: ``search_by_mass`` of the external library at the lib stage's masses and
#    every (query, reference) spectrum and consensus pair of the candidates (as
#    ``graded_evidence``), each pair tagged with its source (``ingest_lib`` "ext_<source>").
#    Only pairs of the query's adduct family count as evidence (``ext_evidence``).
#    Validation (``state.extras["ext_validation"]`` if present, else ``["validation"]``):
#    the cell's ``library_mask`` plus, under C2 / C3, every external structure
#    whose ik14 is in the molecule's group or truth keys or whose mkey is the truth mkey (an
#    external structure can carry the truth mkey under another ik14). Under C1 external
#    spectra stay visible (protocol v2: only the query library is hidden).
# 3. Source gate (``cfg.extlib_thresholds``, rows (source, cos, k) calibrated by
#    ``build_extlib.py --stage calibrate``, 95 percent rank-1 precision for timsTOF queries):
#    a candidate passes if one of its pairs from a gated source has cosine >= cos and
#    matched peaks >= k. Sources without a row never pass.
# 4. Merge into the pool on (molecule_id, ik14): a structure that is already a LIB row (train
#    spectra) or a DB row gets the ext_* columns (a DB row becomes a LIB row, db_tier keeps
#    its tier); other external structures are new LIB rows (db_tier NA, no priors, train
#    lib_* columns NaN).
# 5. Combined LIB decision, read by casmi.fusion and casmi.probes: ``lib_best_cos`` /
#    ``lib_n_matched`` become the better (``_grade``) of the train pair (kept unchanged in
#    ``lib_train_best_cos`` / ``lib_train_n_matched``) and the external pair: gate passed ->
#    (cos, matched) of the passing pair, lifted to rule 1 (at least fusion_lib_cos_min and
#    fusion_lib_min_matched) when ``cfg.extlib_promote``; gate missed -> with
#    ``extlib_fail_mode`` "cap" the best-graded external pair with its cosine capped just
#    below fusion_lib_cos_min (rule 1b and the demotion still apply, rule 1 never), with
#    "train" the same pair uncapped (exactly the rules of a train pair), with "none"
#    nothing. lib_pool_n / lib_pool_best / lib_pool_second / lib_rank / lib_gap are
#    recomputed over all LIB rows. Every other lib_* column stays train-only.
#
# Columns added (EXT_COLUMNS; NaN / False / 0 where a row has no external reference):
#   ext_n_refs, ext_n_cons, ext_n_sources   external spectra / consensus / sources left after masks
#   ext_has_tims                            a timsTOF external reference (Enveda-180 Zenodo)
#   ext_cos_max, ext_ent_max, ext_cons_cos, ext_cons_n_matched, ext_n_matched_best,
#   ext_cos_max_same_adduct                 Library.search_by_mass output of the external library
#   ext_best_cos, ext_best_n                best-graded external pair of the query's adduct family
#                                           (like lib_graded_cos / _n; spectrum and consensus pairs)
#   ext_xfam_cos                            best cosine of the cross-family pairs (not used by fusion)
#   ext_best_src, ext_best_source           its source (index into EXT_SOURCES, -1 other; name)
#   ext_best_tims                           its reference is timsTOF
#   ext_cos_n2, ext_cos_n4, ext_cos_n6      best same-family external cosine over pairs with >= k matched peaks
#   ext_pass                                source gate passed
#   ext_pass_cos, ext_pass_n, ext_pass_margin, ext_pass_src   the passing pair (largest cos - gate)
#   ext_struct_in_train                     the structure has train spectra (by ik14)
#   ext_pool_n, ext_rank, ext_gap           external candidates of the molecule, rank by
#                                           ext_best_cos, own minus best other ext_best_cos
#   ext_decides                             the combined lib_best_cos came from the external pair
#   lib_train_best_cos, lib_train_n_matched train-only lib_best_cos / lib_n_matched
# Molecule columns: ext_n (external candidates), ext_n_pass, ext_best.

EXT_SOURCES: tuple[str, ...] = ("massbank", "gnps", "mona", "msnlib", "gnps_multiplex",
                                "enveda180", "massspecgym", "kaggle_gnpsfull")
EXT_KS: tuple[int, ...] = (2, 4, 6)
EXT_COLUMNS: tuple[str, ...] = (
    "ext_n_refs", "ext_n_cons", "ext_n_sources", "ext_has_tims", "ext_cos_max", "ext_ent_max",
    "ext_cons_cos", "ext_cons_n_matched", "ext_n_matched_best", "ext_cos_max_same_adduct",
    "ext_best_cos", "ext_best_n", "ext_best_src", "ext_best_source", "ext_best_tims",
) + tuple(f"ext_cos_n{k}" for k in EXT_KS) + (
    "ext_pass", "ext_pass_cos", "ext_pass_n", "ext_pass_margin", "ext_pass_src",
    "ext_struct_in_train", "ext_pool_n", "ext_rank", "ext_gap", "ext_xfam_cos",
)
EXT_MERGE_COLUMNS: tuple[str, ...] = EXT_COLUMNS + ("ext_decides", "lib_train_best_cos",
                                                     "lib_train_n_matched")
_EXT_SEARCH_MAP = {"n_refs": "ext_n_refs", "n_cons": "ext_n_cons", "has_tims": "ext_has_tims",
                   "cos_max": "ext_cos_max", "ent_max": "ext_ent_max", "cons_cos": "ext_cons_cos",
                   "cons_n_matched": "ext_cons_n_matched", "n_matched_best": "ext_n_matched_best",
                   "cos_max_same_adduct": "ext_cos_max_same_adduct"}
_EXT_LIB_CODE = {f"ext_{s}": i for i, s in enumerate(EXT_SOURCES)}


def ext_lib_dir(cfg: Config) -> Path:
    """External library directory: ``cfg.extlib_lib_dir`` (relative = under PROCESSED)."""
    p = Path(str(getattr(cfg, "extlib_lib_dir", "") or "extlib/library").strip())
    return p if p.is_absolute() else paths.PROCESSED / p


def _attach_ext_info(lib: Any, d: Path) -> Any:
    """``ext_struct_mkey`` / ``ext_struct_in_train`` arrays (aligned with struct_ik14) and the
    ik14 / mkey -> struct_idx indices the masks use."""
    ik = np.asarray(lib.struct_ik14, dtype=object)
    mk = ik.copy()
    in_tr = np.zeros(ik.size, dtype=bool)
    p = d / "ext_structures.parquet"
    if p.exists():
        es = pd.read_parquet(p, columns=["ik14", "mkey", "in_train"])
        m = dict(zip(es["ik14"].astype(str), es["mkey"].astype(object)))
        t = dict(zip(es["ik14"].astype(str), es["in_train"].astype(bool)))
        mk = np.asarray([m.get(str(k)) or k for k in ik], dtype=object)
        in_tr = np.asarray([t.get(str(k), False) for k in ik], dtype=bool)
    else:
        _warn_once(f"extinfo:{d}", "libmatch: %s missing; external masks use ik14 only", p)
    lib.ext_struct_mkey = mk
    lib.ext_struct_in_train = in_tr
    lib.ext_ik14_index = {str(k): i for i, k in enumerate(ik)}
    by_mk: dict[str, list[int]] = {}
    for i, k in enumerate(mk):
        by_mk.setdefault(str(k), []).append(i)
    lib.ext_mkey_index = by_mk
    lib.ext_spec_code = np.asarray([_EXT_LIB_CODE.get(str(x), -1) for x in lib.spec_lib],
                                   dtype=np.int64)
    lib.ext_cons_code = np.asarray([_EXT_LIB_CODE.get(str(x), -1) for x in lib.cons_lib],
                                   dtype=np.int64)
    lib.ext_spec_family = lib.meta["adduct_family"].astype(object).to_numpy()
    return lib


def get_ext_library(state: pipeline.State | None, cfg: Config) -> Any:
    """The external Library for this run, or None (warning once) if none is on disk."""
    if state is not None and state.extras.get("ext_library") is not None:
        lib = state.extras["ext_library"]
        return lib if hasattr(lib, "ext_struct_mkey") else _attach_ext_info(lib, Path(lib.dir))
    d = ext_lib_dir(cfg)
    key = ("ext", str(d), _cfg_key(cfg))
    if key in _LIB_CACHE:
        return _LIB_CACHE[key]
    if not (d / "meta.parquet").exists():
        _warn_once(f"missing:{d}", "libmatch: no external library at %s; lib_ext skipped", d)
        return None
    from .library import Library

    t0 = time.perf_counter()
    lib = _attach_ext_info(Library.load(d, cfg), d)
    log.info("libmatch: external library %s loaded (%d spectra, %d structures) in %.1f s", d,
             lib.n_spectra, lib.n_structures, time.perf_counter() - t0)
    _LIB_CACHE[key] = lib
    return lib


def ext_thresholds(cfg: Config) -> dict[int, tuple[float, float]]:
    """Source code (EXT_SOURCES index) -> (cos, min matched) of the source gate."""
    out = {}
    for row in tuple(getattr(cfg, "extlib_thresholds", ()) or ()):
        name, c, k = row
        code = _EXT_LIB_CODE.get(f"ext_{name}", _EXT_LIB_CODE.get(str(name), -1))
        if code < 0:
            raise ValueError(f"extlib_thresholds: unknown source {name!r} (known {EXT_SOURCES})")
        out[code] = (float(c), float(k))
    return out


def _ext_mask(lib: Any, mid: str, hooks: Any) -> np.ndarray | None:
    """Validation exclusions of one molecule in the external library (module notes, 2)."""
    if hooks is None:
        return None
    base = None
    try:
        base = hooks.library_mask(lib, mid)
    except Exception:  # noqa: BLE001 - the guard still applies its own mask
        log.exception("libmatch: validation library_mask failed for %s (external)", mid)
    e = getattr(hooks, "excl", {}).get(str(mid))
    if e is None or getattr(hooks, "condition", "") == "C1":
        return base
    structs: set[int] = set()
    for k in set(e.group) | set(e.truth) | set(e.db_ik14):
        s = lib.ext_ik14_index.get(str(k))
        if s is not None:
            structs.add(s)
    structs.update(lib.ext_mkey_index.get(str(e.mkey), ()))
    if not structs:
        return base
    mask = np.zeros(lib.n_spectra, dtype=bool) if base is None else np.asarray(base, bool).copy()
    for s in structs:
        a, b = (int(v) for v in lib.struct_spec[s])
        mask[a:b] = True
    return mask


def _ext_pairs(lib: Any, qs: Any, cand: np.ndarray, ex: np.ndarray | None
               ) -> tuple[np.ndarray, ...]:
    """Every (query, reference) spectrum pair and (query, reference) consensus pair of the
    candidates, as in ``graded_evidence``: (owner, cosine, matched peaks, source code,
    reference is timsTOF, same adduct family)."""
    from .library import _expand_ranges
    from .similarity import pair_scores_batch

    lcfg = lib.cfg
    same, cross = float(lcfg.frag_tol_same_da), float(lcfg.frag_tol_cross_da)
    acc: list[tuple] = []

    def run(qstore, q_pol, q_tims, q_fam, rstore, r_rows, r_own, r_pol, r_tims, r_fam, r_code,
            q_fam_all, r_fam_all):
        pq_l, pr_l, po_l, tol_l = [], [], [], []
        for q in range(len(qstore)):
            if qstore.n_peaks[q] == 0:
                continue
            sel = r_pol[r_rows] == q_pol[q]
            if q_fam is not None:
                sel &= r_fam[r_rows] == q_fam[q]
            sel = np.flatnonzero(sel)
            if not sel.size:
                continue
            pq_l.append(np.full(sel.size, q, np.int64))
            pr_l.append(r_rows[sel])
            po_l.append(r_own[sel])
            tol_l.append(np.where(r_tims[r_rows[sel]] & bool(q_tims[q]), same, cross))
        if not pq_l:
            return
        pq_, pr_ = np.concatenate(pq_l), np.concatenate(pr_l)
        cos, ncos, _, _ = pair_scores_batch(
            qstore.mz, qstore.intensity, qstore.offsets, rstore.mz, rstore.intensity,
            rstore.offsets, pq_, pr_, np.concatenate(tol_l), weighted=lcfg.entropy_weighted)
        acc.append((np.concatenate(po_l), np.asarray(cos, np.float64), np.asarray(ncos, np.float64),
                    r_code[pr_], r_tims[pr_], q_fam_all[pq_] == r_fam_all[pr_]))

    if cand.size and qs is not None and len(qs):
        refs, own = _expand_ranges(lib.struct_spec[cand, 0], lib.struct_spec[cand, 1])
        if ex is not None:
            k = ~ex[refs]
            refs, own = refs[k], own[k]
        q_tims = np.asarray(qs.instrument_family == "timstof", dtype=bool)
        run(qs.store, qs.polarity, q_tims, None, lib.store, refs, own, lib.spec_pol, lib.spec_tims,
            None, lib.ext_spec_code, np.asarray(qs.adduct_family, dtype=object), lib.ext_spec_family)
        if len(qs.cons_store):
            cr, cown = _expand_ranges(lib.struct_cons[cand, 0], lib.struct_cons[cand, 1])
            if ex is not None:
                k = ~lib.consensus_mask(ex)[cr]
                cr, cown = cr[k], cown[k]
            cq_tims = np.asarray(qs.cons_instrument_family == "timstof", dtype=bool)
            run(qs.cons_store, qs.cons_polarity, cq_tims, qs.cons_family, lib.cons_store, cr, cown,
                lib.cons_pol, lib.cons_tims, lib.cons_family, lib.ext_cons_code,
                np.asarray(qs.cons_family, dtype=object), lib.cons_family)
    if not acc:
        z = np.zeros(0)
        return (z.astype(np.int64), z, z, z.astype(np.int64), z.astype(bool), z.astype(bool))
    return tuple(np.concatenate([a[i] for a in acc]) for i in range(6))


def ext_evidence(lib: Any, qs: Any, cand: np.ndarray, ex: np.ndarray | None, cfg: Config,
                 gates: dict[int, tuple[float, float]]) -> dict[str, np.ndarray]:
    """Pair-level external evidence per candidate (EXT_COLUMNS ext_best_*, ext_cos_n<k>,
    ext_pass*, ext_n_sources, ext_xfam_cos); ties: higher grade, cosine, matched peaks, lower
    pair index. Only pairs of the same adduct family count for ext_best_*, ext_cos_n<k> and the
    gate: the deduplication keeps exactly the adducts train lacks, so most external spectra of
    a train structure are other adducts, and a cross-family cosine is no evidence against the
    candidate (it would trigger the demotion rule); its best value is ext_xfam_cos."""
    nc = int(np.asarray(cand).size)
    out: dict[str, np.ndarray] = {
        "ext_best_cos": np.full(nc, np.nan), "ext_best_n": np.zeros(nc),
        "ext_best_src": np.full(nc, -1, np.int64), "ext_best_tims": np.zeros(nc, bool),
        "ext_pass": np.zeros(nc, bool), "ext_pass_cos": np.full(nc, np.nan),
        "ext_pass_n": np.zeros(nc), "ext_pass_margin": np.full(nc, np.nan),
        "ext_pass_src": np.full(nc, -1, np.int64), "ext_n_sources": np.zeros(nc, np.int64),
        "ext_xfam_cos": np.full(nc, np.nan)}
    for k in EXT_KS:
        out[f"ext_cos_n{k}"] = np.full(nc, np.nan)
    o, c, n, code, tims, fam = _ext_pairs(lib, qs, np.asarray(cand, np.int64), ex)
    if o.size and (~fam).any():
        x = np.full(nc, -np.inf)
        np.maximum.at(x, o[~fam], np.nan_to_num(c[~fam], nan=-np.inf))
        out["ext_xfam_cos"] = np.where(np.isfinite(x), x, np.nan)
    if o.size:
        pairs_src = np.unique(np.stack([o, code]), axis=1)
        out["ext_n_sources"] = np.bincount(pairs_src[0], minlength=nc).astype(np.int64)
    o, c, n, code, tims = o[fam], c[fam], n[fam], code[fam], tims[fam]
    if not o.size:
        return out
    cz = np.nan_to_num(c, nan=-1.0)
    g = _grade(c, n, cfg)
    idx = np.arange(o.size)
    order = np.lexsort((idx, -n, -cz, -g, o))
    first = np.ones(order.size, dtype=bool)
    first[1:] = o[order][1:] != o[order][:-1]
    b = order[first]
    out["ext_best_cos"][o[b]] = c[b]
    out["ext_best_n"][o[b]] = n[b]
    out["ext_best_src"][o[b]] = code[b]
    out["ext_best_tims"][o[b]] = tims[b]
    for k in EXT_KS:
        sel = n >= k
        if sel.any():
            m = np.full(nc, -np.inf)
            np.maximum.at(m, o[sel], c[sel])
            out[f"ext_cos_n{k}"] = np.where(np.isfinite(m), m, np.nan)
    if gates:
        thr_c = np.full(o.size, np.inf)
        thr_k = np.full(o.size, np.inf)
        for sc, (gc, gk) in gates.items():
            s = code == sc
            thr_c[s] = gc
            thr_k[s] = gk
        ok = (cz >= thr_c) & (n >= thr_k)
        if ok.any():
            oi = np.flatnonzero(ok)
            marg = cz[oi] - thr_c[oi]
            ordp = np.lexsort((oi, -n[oi], -cz[oi], -marg, o[oi]))
            fp = np.ones(ordp.size, dtype=bool)
            fp[1:] = o[oi][ordp][1:] != o[oi][ordp][:-1]
            bp = oi[ordp[fp]]
            out["ext_pass"][o[bp]] = True
            out["ext_pass_cos"][o[bp]] = c[bp]
            out["ext_pass_n"][o[bp]] = n[bp]
            out["ext_pass_margin"][o[bp]] = cz[bp] - thr_c[bp]
            out["ext_pass_src"][o[bp]] = code[bp]
    return out


def _ext_pool_context(df: pd.DataFrame) -> pd.DataFrame:
    """ext_pool_n, ext_rank, ext_gap per molecule (rows in search order)."""
    n = len(df)
    pool_n = np.zeros(n, dtype=np.int64)
    rank = np.zeros(n, dtype=np.int64)
    gap = np.full(n, np.nan)
    if n:
        mids = df["molecule_id"].astype(str).to_numpy(dtype=object)
        sim = df["ext_best_cos"].to_numpy(dtype=np.float64)
        for mid in sorted(set(mids)):
            idx = np.flatnonzero(mids == mid)
            s = sim[idx]
            order = np.lexsort((np.arange(idx.size), np.where(np.isnan(s), np.inf, -s)))
            r = np.empty(idx.size, dtype=np.int64)
            r[order] = np.arange(1, idx.size + 1)
            fin = np.sort(s[~np.isnan(s)])[::-1]
            best = fin[0] if fin.size else np.nan
            second = fin[1] if fin.size > 1 else np.nan
            pool_n[idx] = idx.size
            rank[idx] = r
            gap[idx] = s - np.where(r == 1, second, best)
    return df.assign(ext_pool_n=pool_n, ext_rank=rank, ext_gap=gap)


def ext_candidates_empty() -> pd.DataFrame:
    """An empty external-row frame with the right columns."""
    d = {c: pd.Series([], dtype=object) for c in _ROW_COLUMNS}
    d.update({c: pd.Series([], dtype=np.float64) for c in EXT_COLUMNS})
    d["ext_best_source"] = pd.Series([], dtype=object)
    return pd.DataFrame(d)


def ext_candidates(lib: Any, test_df: pd.DataFrame, molecules: pd.DataFrame, cfg: Config,
                   hooks: Any = None) -> pd.DataFrame:
    """External LIB rows (``_ROW_COLUMNS`` + EXT_COLUMNS) for every molecule of ``molecules``,
    grouped by molecule_id in sorted order, search order inside a molecule."""
    from .library import prepare_queries

    gates = ext_thresholds(cfg)
    tdf = test_df.assign(molecule_id=test_df["molecule_id"].astype(str))
    pos = tdf.groupby("molecule_id", sort=True).indices
    n = len(molecules)
    mol_ids = molecules["molecule_id"].astype(str).to_numpy(dtype=object)
    m_arr = pd.to_numeric(molecules["M"], errors="coerce").to_numpy(dtype=np.float64)
    m_pool = (pd.to_numeric(molecules["M_pool"], errors="coerce").to_numpy(dtype=np.float64)
              if "M_pool" in molecules.columns else m_arr)
    attempt = (molecules["pool_attempt"].astype(object).fillna("").astype(str).to_numpy(dtype=object)
               if "pool_attempt" in molecules.columns else np.full(n, "", dtype=object))
    frames = []
    for i in np.argsort(mol_ids, kind="mergesort"):
        mid, M, mp = mol_ids[i], float(m_arr[i]), float(m_pool[i])
        if mid not in pos or not np.isfinite(M):
            continue
        masses = [M]
        if str(attempt[i]).startswith("default_adduct") and np.isfinite(mp) and abs(mp - M) > 1e-9:
            masses.append(mp)
        sub = tdf.iloc[np.sort(pos[mid])].reset_index(drop=True)
        mask = _ext_mask(lib, mid, hooks)
        parts = []
        for Mx in masses:
            r = lib.search_by_mass(float(Mx), tol_ppm=cfg.lib_mass_tol_ppm, queries=sub,
                                   exclude_mask=mask, min_da=cfg.mass_tol_min_da)
            if not len(r):
                continue
            qs = prepare_queries(sub, lib.cfg, M=float(Mx))
            ev = ext_evidence(lib, qs, r["struct_idx"].to_numpy(np.int64), mask, cfg, gates)
            parts.append(r.assign(_M=float(Mx), **ev))
        if not parts:
            continue
        r = parts[0] if len(parts) == 1 else pd.concat(parts, ignore_index=True)
        r = r.drop_duplicates("ik14", keep="first").reset_index(drop=True)
        sidx = r["struct_idx"].to_numpy(np.int64)
        f = pd.DataFrame({
            "molecule_id": mid,
            "query_mass": r["_M"].to_numpy(dtype=np.float64),
            "ik14": r["ik14"].astype(str).to_numpy(dtype=object),
            "smiles": r["smiles"].astype(object).to_numpy(dtype=object),
            "formula": r["formula"].astype(object).to_numpy(dtype=object),
            "mono_mass": r["mono_mass"].to_numpy(dtype=np.float64),
            "ppm_err": r["mass_err_ppm"].to_numpy(dtype=np.float64),
            "tier": "lib",
            "is_lib": True,
        })
        for src, dst in _EXT_SEARCH_MAP.items():
            f[dst] = r[src].to_numpy()
        for c in ("ext_best_cos", "ext_best_n", "ext_best_src", "ext_best_tims", "ext_pass",
                  "ext_pass_cos", "ext_pass_n", "ext_pass_margin", "ext_pass_src",
                  "ext_n_sources", "ext_xfam_cos") + tuple(f"ext_cos_n{k}" for k in EXT_KS):
            f[c] = r[c].to_numpy()
        f["ext_best_source"] = np.asarray([EXT_SOURCES[k] if 0 <= k < len(EXT_SOURCES) else None
                                           for k in f["ext_best_src"]], dtype=object)
        f["ext_struct_in_train"] = lib.ext_struct_in_train[sidx]
        frames.append(f)
    if not frames:
        return ext_candidates_empty()
    out = pd.concat(frames, ignore_index=True)
    for c in ("ext_has_tims", "ext_best_tims", "ext_pass", "ext_struct_in_train"):
        out[c] = out[c].astype(bool)
    return _ext_pool_context(out)[list(_ROW_COLUMNS) + list(EXT_COLUMNS)]


def ext_combined(train_cos: np.ndarray, train_n: np.ndarray, df: pd.DataFrame, cfg: Config
                 ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(lib_best_cos, lib_n_matched, ext_decides) from the train pair and the ext_* columns of
    ``df`` (module notes, 5). Used by the stage and by offline rescoring of stored pools."""
    def num(col: str, fill: float = np.nan) -> np.ndarray:
        if col not in df.columns:
            return np.full(len(df), fill)
        return pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=np.float64, na_value=fill)

    tc = np.asarray(train_cos, dtype=np.float64)
    tn = np.nan_to_num(np.asarray(train_n, dtype=np.float64), nan=0.0)
    c1, k1 = float(cfg.fusion_lib_cos_min), float(cfg.fusion_lib_min_matched)
    passed = num("ext_pass", 0.0) > 0.5
    pc, pn = num("ext_pass_cos"), np.nan_to_num(num("ext_pass_n"), nan=0.0)
    bc, bn = num("ext_best_cos"), np.nan_to_num(num("ext_best_n"), nan=0.0)
    ec = np.full(len(df), np.nan)
    en = np.zeros(len(df))
    if bool(cfg.extlib_promote):
        ec[passed] = np.where(pc[passed] >= c1, pc[passed], c1 + 1e-3 * np.nan_to_num(pc[passed]))
        en[passed] = np.maximum(pn[passed], k1)
    else:
        ec[passed] = pc[passed]
        en[passed] = pn[passed]
    mode = str(cfg.extlib_fail_mode)
    if mode not in ("cap", "none", "train"):
        raise ValueError(f"extlib_fail_mode must be 'cap', 'none' or 'train', got {mode!r}")
    if mode in ("cap", "train"):
        q = ~passed & np.isfinite(bc)
        ec[q] = np.minimum(bc[q], np.nextafter(c1, -np.inf)) if mode == "cap" else bc[q]
        en[q] = bn[q]
    use = np.isfinite(ec) & (~np.isfinite(tc) | (_grade(ec, en, cfg) > _grade(tc, tn, cfg)))
    return np.where(use, ec, tc), np.where(use, en, tn), use


def merge_ext(pool: pd.DataFrame | None, ext_rows: pd.DataFrame | None, cfg: Config) -> pd.DataFrame:
    """Pool after the lib stage + external rows (module notes, 4 and 5)."""
    ext_rows = ext_candidates_empty() if ext_rows is None else ext_rows
    if pool is None:
        pool = merge_pool(None, None)
    pool = pool.copy()
    for c, v in (("is_lib", False), ("lib_best_cos", np.nan), ("lib_n_matched", np.nan)):
        if c not in pool.columns:
            pool[c] = v
    if "db_tier" not in pool.columns:
        pool["db_tier"] = pool["tier"].astype(object) if "tier" in pool.columns else pd.NA
    pool["lib_train_best_cos"] = pd.to_numeric(pool["lib_best_cos"], errors="coerce").astype(np.float64)
    pool["lib_train_n_matched"] = pd.to_numeric(pool["lib_n_matched"], errors="coerce").astype(np.float64)
    pk = (pool["molecule_id"].astype(str) + "|" + pool["ik14"].astype(str)).to_numpy(dtype=object)
    ek = (ext_rows["molecule_id"].astype(str) + "|" + ext_rows["ik14"].astype(str)).to_numpy(dtype=object)
    epos = {k: i for i, k in enumerate(ek)}
    hit = np.fromiter((k in epos for k in pk), bool, len(pk))
    take = np.fromiter((epos.get(k, -1) for k in pk), np.int64, len(pk))
    for c in EXT_COLUMNS:
        col = ext_rows[c].to_numpy()
        if col.dtype == bool:
            v = np.zeros(len(pool), dtype=bool)
        elif col.dtype == object:
            v = np.full(len(pool), None, dtype=object)
        else:
            v = np.full(len(pool), np.nan)
        v[hit] = col[take[hit]]
        pool[c] = v
    # DB rows with external spectra become LIB rows (db_tier keeps the DB tier)
    newlib = hit & ~pool["is_lib"].fillna(False).astype(bool).to_numpy()
    if newlib.any():
        pool.loc[newlib, "is_lib"] = True
        pool.loc[newlib, "tier"] = "lib"
    used = np.zeros(len(ext_rows), dtype=bool)
    used[take[hit]] = True
    extra = ext_rows.loc[~used].copy()
    if len(extra):
        extra["db_tier"] = pd.Series([pd.NA] * len(extra), dtype=object, index=extra.index)
        extra["lib_train_best_cos"] = np.nan
        extra["lib_train_n_matched"] = np.nan
        out = pd.concat([pool, extra], ignore_index=True, sort=False)
    else:
        out = pool.reset_index(drop=True)
    for c in LIB_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
    for c in ("ext_has_tims", "ext_best_tims", "ext_pass", "ext_struct_in_train"):
        out[c] = out[c].astype(object).where(out[c].notna(), False).astype(bool)
    out["is_lib"] = out["is_lib"].astype(object).where(out["is_lib"].notna(), False).astype(bool)
    cos, nm, dec = ext_combined(out["lib_train_best_cos"].to_numpy(np.float64),
                                out["lib_train_n_matched"].to_numpy(np.float64), out, cfg)
    out["lib_best_cos"] = cos
    out["lib_n_matched"] = nm
    out["ext_decides"] = dec
    # LIB pool context over train + external LIB rows
    is_lib = out["is_lib"].to_numpy()
    ctx = _pool_context(out.loc[is_lib, ["molecule_id", "lib_best_cos"]].copy())
    for c in ("lib_pool_n", "lib_pool_best", "lib_pool_second", "lib_rank", "lib_gap"):
        v = np.full(len(out), np.nan)
        v[is_lib] = ctx[c].to_numpy(dtype=np.float64)
        out[c] = v
    for c in pool.columns:
        if c not in out.columns:
            out[c] = pd.Series([pd.NA] * len(out), dtype=object, index=out.index)
    cols = list(pool.columns) + [c for c in out.columns if c not in pool.columns]
    return out[cols].sort_values("molecule_id", kind="mergesort").reset_index(drop=True)


def stage_lib_ext(state: pipeline.State, cfg: Config) -> pipeline.State:
    """Add external LIB candidates and ext_* features to ``state.pool`` (module notes)."""
    mols = state.molecules
    lib = get_ext_library(state, cfg)
    if lib is None:
        return state
    t0 = time.perf_counter()
    # extras["ext_validation"] (even None) overrides the hooks for the external library only
    # (build_extlib.py --stage extonly: train spectra hidden, external spectra visible)
    hooks = (state.extras["ext_validation"] if "ext_validation" in state.extras
             else state.extras.get("validation"))
    rows = ext_candidates(lib, state.test_df, mols, cfg, hooks)
    state.pool = merge_ext(state.pool, rows, cfg)
    ids = mols["molecule_id"].astype(str)
    if len(rows):
        g = rows.groupby(rows["molecule_id"].astype(str))
        n, npass, best = g.size(), g["ext_pass"].sum(), g["ext_best_cos"].max()
    else:
        n = npass = best = pd.Series(dtype=np.float64)
    state.molecules = mols.assign(
        ext_n=ids.map(n).fillna(0).astype(np.int64).to_numpy(),
        ext_n_pass=ids.map(npass).fillna(0).astype(np.int64).to_numpy(),
        ext_best=ids.map(best).astype(np.float64).to_numpy(),
    )
    log.debug("libmatch: lib_ext %d molecules, %d external rows, %.2f s", len(mols), len(rows),
              time.perf_counter() - t0)
    return state


pipeline.register_stage("lib_ext", stage_lib_ext)
