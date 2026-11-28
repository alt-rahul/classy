"""Candidate table, PubChem shortlist and feature store (ROADMAP R5).

One table per (molecule, cell): every LIB, NP-tier and shortlisted PubChem-only candidate (VA
and GEN candidates of R13 slot in as further tagged sources) with every feature the ranker
(R8, ``casmi.ranker``) reads, cached to parquet so ranker experiments never recompute features.
The same stages run at inference, so the features of a test molecule are computed exactly as in
validation.

Stages (plugin ``casmi.features``; ``configs/r5_features.yaml`` builds the tables,
``configs/r1_ranker.yaml`` ranks with them)::

    mass, pool, lib, features, r5_pool, fragments, r5_analogs, [encoder], r5_features,
    score, [rank], assemble

``r5_pool`` (after the base ``features`` stage, before anything that costs per candidate)
-------------------------------------------------------------------------------------------
Pass 1 on the FULL pool (median 10,470 rows per molecule with PubChem):

- formula evidence (``casmi.formula.explain``): per distinct candidate formula of the
  molecule, the explained share of the pooled cleaned fragment intensity and of the peak
  count over every spectrum and adduct; ``fm_expl``, ``fm_expl_peaks``, ``fm_rank`` (dense
  rank of the formula in the molecule, 1 = best), ``fm_gap`` (minus the best);
- formula context: ``n_same_formula`` / ``n_same_formula_np`` (rows / NP-tier rows of the pool
  with the candidate's formula; the NP-tier formula frequency);
- analog hits (``casmi.analogs.search_hits`` under the molecule's validation library mask, the
  same hits the ``r5_analogs`` stage uses later) and pass-1 analog Tanimoto on FAST
  fingerprints (Morgan r2 4096 on the SMILES as stored, no standardisation: 0.09 ms instead of
  1.3 ms per structure; NP rows use ``np_fp.npy``): ``an1_tan_max``, ``an1_tan_wmax``,
  ``an1_tan_wmean``;
- documentation prior ``doc`` = log1p(sid) + log1p(pmid) + 0.5 log1p(synonyms) + 0.25
  log1p(depositors) (missing counts 0; the public prior without its NP and source bonuses);
- encoder scores when present (``enc_cos``, ``enc_ll``): from an ``encoder`` stage that ran
  before (``enc_con`` / ``enc_fpcos`` and ``enc_bern`` of ``casmi.encoder``) or, in
  validation, joined from ``PROCESSED/<r5_enc_scores_dir>/scores_<cell>.parquet``
  (molecule_id, cell, ik14, enc_cos, enc_ll; written by R4); NaN stubs otherwise;
- full-pool ranks (pool context, also features): ``fr_doc``, ``fr_an1``, ``fr_an1w``,
  ``fr_enc`` (1 = best over the whole window, every source), ``fr_doc_f`` (within the formula),
  and molecule constants ``ctx_n_pool``, ``ctx_n_np``, ``ctx_n_pc``, ``ctx_n_lib``, ``ctx_n_va``,
  ``ctx_n_formula``, ``ctx_fm_best``.

Two-pass shortlist: LIB, NP-tier, VA (``r5_va_keep``) and GEN rows are always kept;
PubChem-only rows are kept when they are in the top n of the molecule's PubChem-only rows for
any criterion of ``cfg.r5_pc_keep`` ("criterion:n"; ``enc``, ``prior_fm`` = ``doc`` among rows
whose formula is in the top group (``r5_formula_top`` best formulas and every formula within
``r5_formula_gap`` of the best), ``doc``, ``an1_max``, ``an1_wmax``, ``an1_wmean``). The
shortlist never prunes by library similarity. ``sl_flags`` records which criteria kept a row
(bit i = criterion i; NP/LIB/VA/GEN rows carry bit 30).

Then ``fragments`` (``casmi.fragments``, set ``frag_top_k`` to cover the shortlist) and
``r5_analogs`` (``casmi.analogs.score_pool`` on the shortlist with the pass-1 hits and
standardised fingerprints) add their features.

``r5_features`` (last feature stage)
------------------------------------
Source flags (``is_lib``, ``is_np``, ``is_pc_only``, ``is_va``, ``is_gen``), log counts
(``lg_*``), within-molecule normalisations over the shortlist (``<f>_z``, ``<f>_rank``,
``<f>_gap`` for ``NORM_COLUMNS``; ``doc_fz`` / ``doc_frank`` within the formula group), pool
context (``ctx_n_sl``, ``ctx_np_best_prior``, ``ctx_enc_gap12``, ``ctx_doc_gap12``) and the
NaN stubs of every encoder column. ``FEATURE_GROUPS`` lists the ranker's feature groups; the
fallback fusion's ``score`` (b1 rules) is stored as ``b1_score`` by the ranker.

Feature store (``FeatureStore``, ``capture_predictor``; ``scripts/build_features.py``)
----------------------------------------------------------------------------------------
``validation.evaluate_v2`` with ``capture_predictor(store)`` runs the cells; the wrapped last
stage captures every shortlisted row with ``is_truth`` (truth keys of the cell) right before
assembly, flushes parts to disk per batch (memory bounded by the batch) and merges them into
``PROCESSED/features/<panel>/<set_slug>__<cell>.parquet`` (``load_tables`` reads them back
with column projection). Rows are written in pool order (molecules by mass, candidates in the
pipeline's order), numeric features as float32: two runs give byte-identical files.

Inference-path rule: numpy, pandas, pyarrow, numba, rdkit and casmi modules only.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from . import paths
from .config import Config

__all__ = [
    "ID_COLUMNS",
    "ENC_COLUMNS",
    "NORM_COLUMNS",
    "FEATURE_GROUPS",
    "SHORTLIST_CRITERIA",
    "KEEP_BIT",
    "group_features",
    "feature_columns",
    "fast_fingerprints",
    "pass1_fingerprints",
    "doc_prior",
    "formula_evidence",
    "encoder_scores",
    "parse_keep",
    "shortlist_mask",
    "within_group",
    "stage_r5_pool",
    "stage_r5_analogs",
    "stage_r5_features",
    "FeatureStore",
    "capture_predictor",
    "features_dir",
    "load_tables",
]

log = logging.getLogger(__name__)

ID_COLUMNS: tuple[str, ...] = ("set", "cell", "molecule_id", "ik14", "smiles", "formula", "tier",
                               "db_tier", "source")
ENC_COLUMNS: tuple[str, ...] = ("enc_cos", "enc_ll")
SHORTLIST_CRITERIA: tuple[str, ...] = ("enc", "prior_fm", "doc", "an1_max", "an1_wmax", "an1_wmean")
KEEP_BIT = 30                      # sl_flags bit of rows kept by source (LIB, NP, VA, GEN)
_N_BYTES = 512
_NAN = float("nan")

# within-molecule normalisations over the shortlist: <f>_z, <f>_rank (1 = largest), <f>_gap
NORM_COLUMNS: tuple[str, ...] = ("prior", "doc", "lg_sid", "fm_expl", "enc_cos", "enc_ll",
                                 "an1_tan_max", "an1_tan_wmean")

# Raw count priors (monotone +1 in the ranker when cfg.rank_monotone_priors).
COUNT_PRIORS: tuple[str, ...] = ("lg_sid", "lg_pmid", "lg_syn", "lg_pcpat", "lg_mesh", "lg_vend",
                                 "lg_dep", "doc", "prior")

_B1 = (
    # what the b1 fusion reads: source, mass error, NP-tier prior and its inputs, library match
    # (in_coconut / in_npatlas / in_lotus / in_pubchemlite / in_pubchem are left out: object-typed in
    # most batches of the 2026-11-27 builds, so absent or NaN in 97 percent of the stored rows;
    # is_np / is_pc_only and the prior carry them)
    "is_lib", "is_np", "is_pc_only", "is_va", "is_gen", "abs_ppm_err", "ppm_err",
    "prior", "prior_z", "prior_rank", "prior_gap", "b1_score",
    "coconut_annotation_level",
    "coconut_np_likeness", "n_organisms", "n_citations", "n_collections", "pubmed_count",
    "patent_count", "anno_type_count", "lg_pmid", "lg_ncid",
    "ctx_n_pool", "ctx_n_np", "ctx_n_pc", "ctx_n_lib", "ctx_n_va", "ctx_n_sl", "ctx_np_best_prior",
)
_PRIORS = ("lg_sid", "lg_syn", "lg_pcpat", "lg_mesh", "lg_vend", "lg_dep", "doc", "doc_z",
           "doc_rank", "doc_gap", "lg_sid_z", "lg_sid_rank", "lg_sid_gap", "doc_fz", "doc_frank",
           "fr_doc", "fr_doc_f", "ctx_doc_gap12")
_FORMULA = ("fm_expl", "fm_expl_peaks", "fm_rank", "fm_gap", "fm_expl_z", "fm_expl_rank",
            "fm_expl_gap", "n_same_formula", "n_same_formula_np", "ctx_n_formula", "ctx_fm_best")
_ENCODER = ("enc_cos", "enc_ll", "enc_cos_z", "enc_cos_rank", "enc_cos_gap", "enc_ll_z",
            "enc_ll_rank", "enc_ll_gap", "fr_enc", "ctx_enc_gap12")
_AN1 = ("an1_tan_max", "an1_tan_wmax", "an1_tan_wmean", "an1_tan_max_z", "an1_tan_max_rank",
        "an1_tan_max_gap", "an1_tan_wmean_z", "an1_tan_wmean_rank", "an1_tan_wmean_gap",
        "fr_an1", "fr_an1w")
_CONTEXT = ("sl_flags",)


def _lib_features() -> tuple[str, ...]:
    from .libmatch import LIB_FEATURE_MAP

    cols = [v for v in LIB_FEATURE_MAP.values() if v not in ("lib_struct_idx", "lib_best_ref_lib")]
    cols += ["lib_graded_cos", "lib_graded_n", "lib_best_cos", "lib_n_matched", "lib_pool_best",
             "lib_pool_second", "lib_gap", "lib_pool_n", "lib_rank"]
    from .libmatch import GRADED_KS

    cols += [f"lib_cos_n{k}" for k in GRADED_KS]
    out: list[str] = []
    for c in cols:
        if c not in out:
            out.append(c)
    return tuple(out)


def _fragment_features() -> tuple[str, ...]:
    from .fragments import FEATURES

    return tuple(FEATURES)


def _analog_features() -> tuple[str, ...]:
    from .analogs import FEATURES

    return tuple(FEATURES) + _AN1


def group_features() -> dict[str, tuple[str, ...]]:
    """Ranker feature groups -> columns (the single source of truth, ROADMAP R5/R8)."""
    return {
        "b1": _B1 + _lib_features(),
        "priors": _PRIORS,
        "formula": _FORMULA,
        "fragments": _fragment_features(),
        "analogs": _analog_features(),
        "encoder": _ENCODER,
        "context": _CONTEXT,
    }


FEATURE_GROUPS = group_features


def feature_columns(groups: Sequence[str], available: Sequence[str] | None = None) -> list[str]:
    """Columns of ``groups`` in group order (deduped); ``available``: keep only those (plus
    any ``lib_*`` column of a new LIB source when the b1 group is on)."""
    g = group_features()
    out: list[str] = []
    for name in groups:
        if name not in g:
            raise KeyError(f"unknown feature group {name!r}; known {sorted(g)}")
        for c in g[name]:
            if c not in out:
                out.append(c)
    if available is not None:
        av = set(available)
        if "b1" in groups:   # new LIB sources (R2 external libraries: stage lib_ext) add lib_* / ext_* columns
            for c in sorted(av):
                if (c.startswith("lib_") or c.startswith("ext_")) and c not in out and c not in (
                        "lib_struct_idx", "ext_best_src"):
                    out.append(c)
        out = [c for c in out if c in av]
    return out


# ======================================================================================
# helpers
# ======================================================================================

def _num(df: pd.DataFrame, col: str) -> np.ndarray:
    if col not in df.columns:
        return np.full(len(df), np.nan, dtype=np.float64)
    s = df[col]
    try:
        return s.to_numpy(dtype=np.float64, na_value=np.nan)
    except (TypeError, ValueError):
        return pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def _count(df: pd.DataFrame, col: str) -> np.ndarray:
    return np.clip(np.nan_to_num(_num(df, col), nan=0.0), 0.0, None)


def _flag(df: pd.DataFrame, col: str) -> np.ndarray:
    if col not in df.columns:
        return np.zeros(len(df), dtype=bool)
    s = df[col]
    if s.dtype == bool:
        return s.to_numpy()
    return s.fillna(False).astype(bool).to_numpy()


def _text(df: pd.DataFrame, col: str) -> np.ndarray:
    if col not in df.columns:
        return np.full(len(df), "", dtype=object)
    return df[col].astype(object).where(df[col].notna(), "").to_numpy(dtype=object)


def _groups(mids: np.ndarray) -> tuple[np.ndarray, list[np.ndarray]]:
    """(sorted unique ids, row index arrays per id in row order)."""
    codes, uniq = pd.factorize(pd.Series(mids, dtype=object), sort=True)
    order = np.argsort(codes, kind="mergesort")
    cuts = np.flatnonzero(np.diff(codes[order])) + 1
    return np.asarray(uniq, dtype=object), np.split(order, cuts) if len(order) else []


def within_group(x: np.ndarray, g: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(z-score, rank (1 = largest, ties share the lowest rank), gap = x - max) within groups,
    over non-NaN values; NaN where x is NaN; z is 0 in groups with zero spread."""
    x = np.asarray(x, dtype=np.float64)
    s = pd.Series(x)
    gs = pd.Series(np.asarray(g))
    grp = s.groupby(gs, sort=False)
    mean = grp.transform("mean").to_numpy()
    std = grp.transform("std", ddof=0).to_numpy()
    mx = grp.transform("max").to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(std > 0, (x - mean) / np.where(std > 0, std, 1.0), 0.0)
    rank = np.array(grp.rank(method="min", ascending=False).to_numpy(dtype=np.float64), copy=True)
    z = np.array(z, copy=True)
    nan = np.isnan(x)
    z[nan] = np.nan
    rank[nan] = np.nan
    gap = x - mx
    return z, rank, gap


def _rank_desc(x: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Rank within groups, 1 = largest, ties share the lowest rank, NaN last (rank NaN)."""
    s = pd.Series(np.asarray(x, dtype=np.float64))
    return s.groupby(pd.Series(np.asarray(g)), sort=False).rank(
        method="min", ascending=False).to_numpy(dtype=np.float64)


def source_labels(pool: pd.DataFrame) -> np.ndarray:
    """lib | gen | va | np | pubchem (fusion.candidate_source, with the R13 VA tier split off)."""
    from .fusion import candidate_source

    src = candidate_source(pool)
    tier = _text(pool, "tier")
    src = src.copy()
    src[(src == "pubchem") & (tier == "va")] = "va"
    return src


# ======================================================================================
# pass-1 features
# ======================================================================================

def fast_fingerprints(smiles: Sequence[Any], cfg: Config | None = None, n_jobs: int = 1
                      ) -> tuple[np.ndarray, np.ndarray]:
    """(packed (n, 512) uint8, ok): Morgan r2 4096 on the SMILES as stored (no
    standardisation, no InChI round trip; the pass-1 shortlist only)."""
    from .chem import morgan_fps

    cfg = cfg or Config()
    n = len(smiles)
    if n == 0:
        return np.zeros((0, _N_BYTES), np.uint8), np.zeros(0, bool)
    f, o = morgan_fps([s if isinstance(s, str) else "" for s in smiles], cfg,
                      n_jobs=max(1, int(n_jobs)), standardize=False)
    f = np.asarray(f, dtype=np.uint8)
    o = np.asarray(o, dtype=bool)
    f[~o] = 0
    return f, o


def pass1_fingerprints(pool: pd.DataFrame, cfg: Config, db: Any = None
                       ) -> tuple[np.ndarray, np.ndarray]:
    """Pass-1 candidate fingerprints aligned with ``pool``: NP rows from ``np_fp.npy``, the
    rest from ``fast_fingerprints``."""
    n = len(pool)
    fp = np.zeros((n, _N_BYTES), dtype=np.uint8)
    ok = np.zeros(n, dtype=bool)
    if not n:
        return fp, ok
    np_row = (pd.to_numeric(pool["np_row"], errors="coerce").fillna(-1).to_numpy(np.int64)
              if "np_row" in pool.columns else np.full(n, -1, np.int64))
    has = np_row >= 0
    if has.any():
        try:
            from . import db as cdb

            dbh = db if db is not None else cdb.get_db(cfg)
            fp[has] = dbh.np_fingerprints(np_row[has])
            ok[has] = fp[has].any(axis=1)
        except Exception:  # noqa: BLE001 - fall back to SMILES
            log.debug("features: NP fingerprints unavailable", exc_info=True)
            has = np.zeros(n, dtype=bool)
    rest = np.flatnonzero(~has)
    if len(rest):
        nj = int(cfg.analog_feat_n_jobs) if int(cfg.analog_feat_n_jobs) > 0 else int(cfg.n_jobs)
        f, o = fast_fingerprints(pool["smiles"].to_numpy(object)[rest], cfg,
                                 n_jobs=nj if len(rest) >= 20000 else 1)
        fp[rest] = f
        ok[rest] = o
    return fp, ok


def doc_prior(pool: pd.DataFrame) -> np.ndarray:
    """log1p(sid) + log1p(pmid) + 0.5 log1p(synonyms) + 0.25 log1p(depositors); pmid is
    max(pmid_count, pubmed_count); missing counts are 0."""
    pm = np.maximum(_count(pool, "pmid_count"), _count(pool, "pubmed_count"))
    return (np.log1p(_count(pool, "sid_count")) + np.log1p(pm)
            + 0.5 * np.log1p(_count(pool, "synonym_count"))
            + 0.25 * np.log1p(_count(pool, "n_depositors")))


def formula_evidence(pool: pd.DataFrame, test_df: pd.DataFrame, cfg: Config
                     ) -> dict[str, np.ndarray]:
    """``fm_expl``, ``fm_expl_peaks``, ``fm_rank``, ``fm_gap``, ``n_same_formula``,
    ``n_same_formula_np`` aligned with ``pool`` (module docstring)."""
    from .formula import explain, formula_counts, prepare_peaks, spectra_from_frame

    n = len(pool)
    out = {c: np.full(n, np.nan) for c in ("fm_expl", "fm_expl_peaks", "fm_rank", "fm_gap",
                                           "n_same_formula", "n_same_formula_np")}
    if not n:
        return out
    mids = pool["molecule_id"].astype(str).to_numpy(object)
    forms = _text(pool, "formula")
    is_np = _flag(pool, "in_np")
    tdf = test_df.assign(molecule_id=test_df["molecule_id"].astype(str))
    tpos = tdf.groupby("molecule_id", sort=True).indices
    uniq, idxs = _groups(mids)
    parsed: dict[str, Any] = {}
    for m, rows in zip(uniq, idxs):
        f = forms[rows]
        fu, inv = np.unique(f.astype(str), return_inverse=True)
        cnt = np.bincount(inv, minlength=len(fu)).astype(np.float64)
        cnt_np = np.bincount(inv, weights=is_np[rows].astype(np.float64), minlength=len(fu))
        out["n_same_formula"][rows] = cnt[inv]
        out["n_same_formula_np"][rows] = cnt_np[inv]
        if m not in tpos:
            continue
        ok_f, counts = [], []
        for j, s in enumerate(fu):
            if s not in parsed:
                parsed[s] = formula_counts(s) if s else None
            c = parsed[s]
            if c is not None:
                ok_f.append(j)
                counts.append(c)
        if not ok_f:
            continue
        sub = tdf.iloc[np.sort(tpos[m])]
        try:
            peaks = prepare_peaks(spectra_from_frame(sub), cfg)
            ex, ep, _ = explain(np.asarray(counts, dtype=np.int64), peaks)
        except Exception:  # noqa: BLE001 - formula evidence is optional
            log.exception("features: formula evidence failed for %s", m)
            continue
        e_all = np.full(len(fu), np.nan)
        p_all = np.full(len(fu), np.nan)
        e_all[ok_f] = ex
        p_all[ok_f] = ep
        if not np.isfinite(e_all).any():
            continue
        best = np.nanmax(e_all)
        # dense rank of the formula (1 = best)
        vals = np.unique(np.round(e_all[np.isfinite(e_all)], 12))[::-1]
        rank = np.full(len(fu), np.nan)
        fin = np.isfinite(e_all)
        rank[fin] = np.searchsorted(-vals, -np.round(e_all[fin], 12)) + 1
        out["fm_expl"][rows] = e_all[inv]
        out["fm_expl_peaks"][rows] = p_all[inv]
        out["fm_rank"][rows] = rank[inv]
        out["fm_gap"][rows] = e_all[inv] - best
    return out


_HIT_CACHES: dict[tuple, Any] = {}


def _hit_cache(cfg: Config) -> Any:
    from .analogs import StructCache

    key = (str(cfg.analog_feat_fp_path), cfg.fp_morgan_bits, cfg.fp_morgan_radius,
           cfg.fp_inchi_roundtrip)
    c = _HIT_CACHES.get(key)
    if c is None:
        c = _HIT_CACHES[key] = StructCache(cfg)
    return c


def _analog_hits(state: Any, cfg: Config, ids: Sequence[str]) -> dict[str, pd.DataFrame]:
    """Raw ``analogs.search_hits`` lists per molecule (cached in ``state.extras["r5_hits"]``)."""
    from .analogs import search_hits
    from .libmatch import get_library

    ex = state.extras.setdefault("r5_hits", {})
    todo = [m for m in ids if m not in ex]
    if not todo:
        return ex
    lib = get_library(state, cfg)
    if lib is None:
        for m in todo:
            ex[m] = None
        return ex
    from .library import prepare_queries

    hooks = state.extras.get("validation")
    tdf = state.test_df.assign(molecule_id=state.test_df["molecule_id"].astype(str))
    tpos = tdf.groupby("molecule_id", sort=True).indices
    mols = state.molecules
    M_of = dict(zip(mols["molecule_id"].astype(str), pd.to_numeric(mols["M"], errors="coerce")))
    for m in sorted(todo):
        if m not in tpos:
            ex[m] = None
            continue
        M = float(M_of.get(m, np.nan))
        sub = tdf.iloc[np.sort(tpos[m])].reset_index(drop=True)
        mask = None
        if hooks is not None:
            try:
                mask = hooks.library_mask(lib, m)
            except Exception:  # noqa: BLE001 - the guard still applies its own mask
                log.exception("features: validation library_mask failed for %s", m)
        # validation.library_guard masks the union over hooks.active (the whole batch) on every
        # open search; narrowing it to this molecule keeps its exclusions exact and makes the
        # hits independent of the batch (validation only; nothing is masked at inference)
        prev = getattr(hooks, "active", None) if hooks is not None else None
        try:
            if prev is not None:
                hooks.active = (m,)
            qs = prepare_queries(sub, lib.cfg, M=M if np.isfinite(M) else None)
            ex[m] = search_hits(lib, qs, cfg, M=M, exclude_mask=mask)
        except Exception:  # noqa: BLE001 - analog evidence is optional
            log.exception("features: analog search failed for %s", m)
            ex[m] = None
        finally:
            if prev is not None:
                hooks.active = prev
    return ex


def _analog_pass1(fp: np.ndarray, ok: np.ndarray, hits: pd.DataFrame | None, cfg: Config
                  ) -> dict[str, np.ndarray]:
    from .analogs import select_hits, tanimoto_matrix

    n = len(fp)
    out = {c: np.full(n, np.nan) for c in ("an1_tan_max", "an1_tan_wmax", "an1_tan_wmean")}
    if hits is None or not len(hits) or not n:
        return out
    h = select_hits(hits, cfg)
    if not len(h):
        return out
    hfp = _hit_cache(cfg).get(list(h["ik14"]), list(h["smiles"]))
    T = tanimoto_matrix(fp, hfp)
    w = h["w"].to_numpy(np.float64)
    wt = T * w[None, :]
    ws = float(w.sum())
    out["an1_tan_max"] = np.where(ok, T.max(axis=1), np.nan)
    out["an1_tan_wmax"] = np.where(ok, wt.max(axis=1), np.nan)
    out["an1_tan_wmean"] = np.where(ok, wt.sum(axis=1) / ws if ws > 0 else 0.0, np.nan)
    return out


def _encoder_columns(pool: pd.DataFrame, extras: Mapping[str, Any], cfg: Config) -> dict[str, np.ndarray]:
    """enc_cos / enc_ll aligned with ``pool``: from an encoder stage's columns, else the
    validation score files, else NaN."""
    n = len(pool)
    if "enc_cos" in pool.columns or "enc_ll" in pool.columns:
        return {c: _num(pool, c) for c in ENC_COLUMNS}
    if "enc_con" in pool.columns or "enc_fpcos" in pool.columns or "enc_bern" in pool.columns:
        cos = _num(pool, "enc_con")
        if np.isnan(cos).all():
            cos = _num(pool, "enc_fpcos")
        return {"enc_cos": cos, "enc_ll": _num(pool, "enc_bern")}
    out = {c: np.full(n, np.nan) for c in ENC_COLUMNS}
    cell = extras.get("r5_cell")
    if not cell or not cfg.r5_enc_scores_dir:
        return out
    tab = _enc_scores(cfg, str(cell))
    if tab is None or not n:
        return out
    key = pd.MultiIndex.from_arrays([pool["molecule_id"].astype(str).to_numpy(object),
                                     pool["ik14"].astype(str).to_numpy(object)])
    hit = key.isin(tab.index)
    if hit.any():
        sub = tab.loc[key[hit]]
        for c in ENC_COLUMNS:
            if c in sub.columns:
                out[c][hit] = sub[c].to_numpy(np.float64)
    return out


def encoder_scores(test_df: pd.DataFrame, molecules: pd.DataFrame, mol_ids: np.ndarray,
                   packed: np.ndarray, cfg: Config) -> dict[str, np.ndarray]:
    """``enc_cos`` (fpcos: cosine between the encoder's predicted fingerprint probabilities and
    the candidate bits) and ``enc_ll`` (Bernoulli log-likelihood, probabilities clipped to
    [fp_prob_min, fp_prob_max]) for every row; the same formulas as ``EncoderModel.score``
    without the molecule tower. Queries are encoded once per molecule with
    ``cfg.enc_infer_instrument`` (tta). Any failure leaves NaN (logged)."""
    n = len(mol_ids)
    out = {c: np.full(n, np.nan) for c in ENC_COLUMNS}
    if not n or not cfg.enc_model_path:
        return out
    try:
        from .encoder import bits_csr, get_model

        model = get_model(cfg)
        enc = model.encode_frame(test_df, cfg, molecules)
    except Exception:  # noqa: BLE001 - encoder features are optional
        log.warning("features: encoder unavailable; enc_* left NaN", exc_info=True)
        return out
    row_of = {str(m): i for i, m in enumerate(enc["molecule_id"])}
    idx, off = bits_csr(packed, model.spec.n_bits)
    nb = np.sqrt(np.diff(off).astype(np.float64))
    mids = np.asarray(mol_ids, dtype=object)
    uniq, groups = _groups(mids)
    for m, rows in zip(uniq, groups):
        i = row_of.get(str(m))
        if i is None:
            continue
        p = np.asarray(enc["proba"][i], np.float64)
        pc = np.clip(p, cfg.fp_prob_min, cfg.fp_prob_max)
        w = np.log(pc) - np.log1p(-pc)
        a, b = off[rows], off[rows + 1]
        cs_w = np.concatenate([[0.0], np.cumsum(w[idx])])
        cs_p = np.concatenate([[0.0], np.cumsum(p[idx])])
        out["enc_ll"][rows] = (cs_w[b] - cs_w[a]) + float(np.log1p(-pc).sum())
        out["enc_cos"][rows] = (cs_p[b] - cs_p[a]) / np.maximum(nb[rows] * np.linalg.norm(p), 1e-12)
    return out


_ENC_TABLES: dict[tuple, pd.DataFrame | None] = {}


def _enc_scores(cfg: Config, cell: str) -> pd.DataFrame | None:
    d = Path(cfg.r5_enc_scores_dir)
    d = d if d.is_absolute() else paths.PROCESSED / d
    p = d / f"scores_{cell}.parquet"
    key = (str(p), p.stat().st_mtime if p.exists() else 0.0)
    if key in _ENC_TABLES:
        return _ENC_TABLES[key]
    tab = None
    if p.exists():
        t = pd.read_parquet(p)
        cols = [c for c in ENC_COLUMNS if c in t.columns]
        t = t.assign(molecule_id=t["molecule_id"].astype(str), ik14=t["ik14"].astype(str))
        t = t.drop_duplicates(["molecule_id", "ik14"], keep="first")
        tab = t.set_index(["molecule_id", "ik14"])[cols].astype(np.float64)
        log.info("features: encoder scores %s: %d rows", p, len(tab))
    _ENC_TABLES.clear()
    _ENC_TABLES[key] = tab
    return tab


def parse_keep(spec: Sequence[str]) -> list[tuple[str, int]]:
    out = []
    for item in spec:
        name, _, k = str(item).partition(":")
        name = name.strip()
        if name not in SHORTLIST_CRITERIA:
            raise ValueError(f"r5_pc_keep: unknown criterion {name!r}; known {SHORTLIST_CRITERIA}")
        out.append((name, int(k) if k else 100))
    return out


def shortlist_mask(pool: pd.DataFrame, cfg: Config, src: np.ndarray | None = None
                   ) -> tuple[np.ndarray, np.ndarray]:
    """(keep mask, sl_flags) for a pool with the pass-1 columns (module docstring)."""
    n = len(pool)
    src = source_labels(pool) if src is None else src
    flags = np.zeros(n, dtype=np.int64)
    always = src != "pubchem"
    if int(cfg.r5_va_keep) > 0:
        always &= src != "va"
    flags[always] = 1 << KEEP_BIT
    if not n:
        return np.zeros(0, bool), flags
    mids = pool["molecule_id"].astype(str).to_numpy(object)
    ik = _text(pool, "ik14")
    pc = src == "pubchem"
    crit = {
        "enc": _num(pool, "enc_cos") if not np.isnan(_num(pool, "enc_cos")).all() else _num(pool, "enc_ll"),
        "doc": _num(pool, "doc"),
        "an1_max": _num(pool, "an1_tan_max"),
        "an1_wmax": _num(pool, "an1_tan_wmax"),
        "an1_wmean": _num(pool, "an1_tan_wmean"),
    }
    fm_rank = _num(pool, "fm_rank")
    fm_gap = _num(pool, "fm_gap")
    with np.errstate(invalid="ignore"):
        top_f = (fm_rank <= int(cfg.r5_formula_top)) | (fm_gap >= -float(cfg.r5_formula_gap))
    crit["prior_fm"] = np.where(top_f, crit["doc"], np.nan)
    eligible = {"va": src == "va"} if int(cfg.r5_va_keep) > 0 else {}
    for bit, (name, k) in enumerate(parse_keep(cfg.r5_pc_keep)):
        v = crit[name]
        sel = pc & np.isfinite(v)
        if not sel.any() or k <= 0:
            continue
        idx = np.flatnonzero(sel)
        df = pd.DataFrame({"m": mids[idx], "v": -v[idx], "ik": ik[idx], "i": idx})
        df = df.sort_values(["m", "v", "ik", "i"], kind="mergesort")
        pos = df.groupby("m", sort=False).cumcount().to_numpy()
        flags[df["i"].to_numpy()[pos < k]] |= 1 << bit
    for name, sel in eligible.items():   # VA rows: top r5_va_keep by pass-1 analog evidence
        v = np.where(sel, np.nan_to_num(crit["an1_wmean"], nan=-1.0), np.nan)
        idx = np.flatnonzero(sel)
        if len(idx):
            df = pd.DataFrame({"m": mids[idx], "v": -v[idx], "ik": ik[idx], "i": idx})
            df = df.sort_values(["m", "v", "ik", "i"], kind="mergesort")
            pos = df.groupby("m", sort=False).cumcount().to_numpy()
            flags[df["i"].to_numpy()[pos < int(cfg.r5_va_keep)]] |= 1 << KEEP_BIT
    return flags != 0, flags


# ======================================================================================
# stages
# ======================================================================================

def _assign(pool: pd.DataFrame, cols: Mapping[str, Any]) -> pd.DataFrame:
    """``pool`` with ``cols`` set (replaced or appended) in one concat (no fragmentation)."""
    if not cols:
        return pool
    add = pd.DataFrame({c: np.asarray(v) for c, v in cols.items()}, index=pool.index)
    keep = pool.drop(columns=[c for c in cols if c in pool.columns])
    return pd.concat([keep, add], axis=1)


def stage_r5_pool(state: Any, cfg: Config) -> Any:
    """Pass-1 features on the full pool, pool context, then the two-pass shortlist."""
    pool = state.pool
    if pool is None or not len(pool):
        return state
    t0 = time.perf_counter()
    pool = pool.reset_index(drop=True)
    n0 = len(pool)
    mids = pool["molecule_id"].astype(str).to_numpy(object)
    src = source_labels(pool)
    new: dict[str, Any] = {}
    # formula evidence and formula context
    new.update(formula_evidence(pool, state.test_df, cfg))
    new["doc"] = doc_prior(pool)
    # analog hits and pass-1 fingerprints
    uniq, idxs = _groups(mids)
    hits = _analog_hits(state, cfg, list(uniq))
    t_fp = time.perf_counter()
    fp, ok = pass1_fingerprints(pool, cfg, db=state.db)
    t_fp = time.perf_counter() - t_fp
    # encoder: an encoder stage's columns, validation files, this stage's own scoring, or NaN
    encc = _encoder_columns(pool, state.extras, cfg)
    t_enc = 0.0
    if cfg.r5_encoder and np.isnan(encc["enc_cos"]).all():
        t_enc = time.perf_counter()
        efp = fp
        if not cfg.r5_enc_fast_fp:
            from .encoder import candidate_fps

            efp = candidate_fps(pool, cfg, state.db, state.extras.setdefault("cand_fp", {}))
        encc = encoder_scores(state.test_df, state.molecules, mids, efp, cfg)
        t_enc = time.perf_counter() - t_enc
    new.update(encc)
    an = {c: np.full(n0, np.nan) for c in ("an1_tan_max", "an1_tan_wmax", "an1_tan_wmean")}
    for m, rows in zip(uniq, idxs):
        r = _analog_pass1(fp[rows], ok[rows], hits.get(m), cfg)
        for c in an:
            an[c][rows] = r[c]
    new.update(an)
    del fp, ok
    # full-pool ranks and molecule context
    g = mids
    new["fr_doc"] = _rank_desc(new["doc"], g)
    new["fr_an1"] = _rank_desc(an["an1_tan_max"], g)
    new["fr_an1w"] = _rank_desc(an["an1_tan_wmean"], g)
    enc = new["enc_cos"] if not np.isnan(new["enc_cos"]).all() else new["enc_ll"]
    new["fr_enc"] = _rank_desc(enc, g)
    forms = _text(pool, "formula")
    gf = (pd.Series(mids, dtype=object) + "|" + pd.Series(forms, dtype=object)).to_numpy(object)
    new["fr_doc_f"] = _rank_desc(new["doc"], gf)
    ctx = {"ctx_n_pool": np.zeros(n0), "ctx_n_np": np.zeros(n0), "ctx_n_pc": np.zeros(n0),
           "ctx_n_lib": np.zeros(n0), "ctx_n_va": np.zeros(n0), "ctx_n_formula": np.zeros(n0),
           "ctx_fm_best": np.full(n0, np.nan)}
    fmx = np.asarray(new["fm_expl"], dtype=np.float64)
    for m, rows in zip(uniq, idxs):
        s = src[rows]
        ctx["ctx_n_pool"][rows] = np.log1p(len(rows))
        ctx["ctx_n_np"][rows] = np.log1p((s == "np").sum())
        ctx["ctx_n_pc"][rows] = np.log1p((s == "pubchem").sum())
        ctx["ctx_n_lib"][rows] = float((s == "lib").sum())
        ctx["ctx_n_va"][rows] = np.log1p((s == "va").sum())
        ctx["ctx_n_formula"][rows] = np.log1p(len(set(forms[rows])))
        v = fmx[rows]
        if np.isfinite(v).any():
            ctx["ctx_fm_best"][rows] = np.nanmax(v)
    new.update(ctx)
    pool = _assign(pool, new)
    # shortlist
    keep, flags = shortlist_mask(pool, cfg, src)
    pool = _assign(pool, {"sl_flags": flags.astype(np.float64)})
    pool = pool.loc[keep].reset_index(drop=True)
    state.pool = pool
    if state.molecules is not None:
        kept = pd.Series(pool["molecule_id"].astype(str)).value_counts()
        full = pd.Series(mids).value_counts()
        ids = state.molecules["molecule_id"].astype(str)
        state.molecules["r5_n_full"] = ids.map(full).fillna(0).astype(np.int64).to_numpy()
        state.molecules["r5_n_kept"] = ids.map(kept).fillna(0).astype(np.int64).to_numpy()
    log.info("r5_pool: %d -> %d rows (%d molecules), fingerprints %.1f s, encoder %.1f s, total %.1f s",
             n0, len(pool), len(uniq), t_fp, t_enc, time.perf_counter() - t0)
    return state


def stage_r5_analogs(state: Any, cfg: Config) -> Any:
    """``analogs.FEATURES`` on the shortlist with the pass-1 hits (standardised fingerprints)."""
    from . import analogs

    pool = state.pool
    if pool is None or not len(pool):
        return state
    from .libmatch import get_library

    lib = get_library(state, cfg)
    ids = sorted(set(pool["molecule_id"].astype(str)))
    hits = _analog_hits(state, cfg, ids)
    hb = {m: h for m, h in hits.items() if h is not None}
    feats, mol, sel = analogs.score_pool(pool, state.test_df, lib, cfg, molecules=state.molecules,
                                         hooks=state.extras.get("validation"), db=state.db,
                                         extras=None, hits_by_mol=hb)
    state.pool = _assign(pool, {c: feats[c].to_numpy(dtype=np.float64) for c in analogs.FEATURES})
    state.extras.setdefault("analogs", {}).setdefault("hits", {}).update(sel)
    return state


def stage_r5_features(state: Any, cfg: Config) -> Any:
    """Source flags, log counts, normalisations and pool context on the shortlist."""
    pool = state.pool
    if pool is None or not len(pool):
        return state
    n = len(pool)
    src = source_labels(pool)
    mids = pool["molecule_id"].astype(str).to_numpy(object)
    new: dict[str, Any] = {}
    new["is_lib"] = (src == "lib").astype(np.float64)
    new["is_np"] = (_flag(pool, "in_np") | (src == "np")).astype(np.float64)
    new["is_pc_only"] = (src == "pubchem").astype(np.float64)
    new["is_va"] = (src == "va").astype(np.float64)
    new["is_gen"] = (src == "gen").astype(np.float64)
    pm = np.maximum(_count(pool, "pmid_count"), _count(pool, "pubmed_count"))
    for name, v in (("lg_sid", _count(pool, "sid_count")), ("lg_pmid", pm),
                    ("lg_syn", _count(pool, "synonym_count")),
                    ("lg_pcpat", _count(pool, "pc_patent_count")),
                    ("lg_mesh", _count(pool, "mesh_count")), ("lg_vend", _count(pool, "n_vendors")),
                    ("lg_dep", _count(pool, "n_depositors")), ("lg_ncid", _count(pool, "n_cids"))):
        new[name] = np.log1p(v)
    new["doc"] = _num(pool, "doc") if "doc" in pool.columns else doc_prior(pool)
    for c in ENC_COLUMNS:
        new[c] = _num(pool, c)

    def col(c: str) -> np.ndarray:
        return np.asarray(new[c], dtype=np.float64) if c in new else _num(pool, c)

    for c in NORM_COLUMNS:
        z, r, gap = within_group(col(c), mids)
        new[f"{c}_z"] = z
        new[f"{c}_rank"] = r
        new[f"{c}_gap"] = gap
    gf = (pd.Series(mids, dtype=object) + "|" + pd.Series(_text(pool, "formula"), dtype=object)
          ).to_numpy(object)
    z, r, _ = within_group(col("doc"), gf)
    new["doc_fz"] = z
    new["doc_frank"] = r
    # molecule context on the shortlist
    uniq, idxs = _groups(mids)
    ctx = {"ctx_n_sl": np.zeros(n), "ctx_np_best_prior": np.full(n, np.nan),
           "ctx_enc_gap12": np.full(n, np.nan), "ctx_doc_gap12": np.full(n, np.nan)}
    prior = col("prior")
    doc = col("doc")
    enc = col("enc_cos")
    isnp = new["is_np"] > 0
    for m, rows in zip(uniq, idxs):
        ctx["ctx_n_sl"][rows] = np.log1p(len(rows))
        p = prior[rows][isnp[rows]]
        if len(p) and np.isfinite(p).any():
            ctx["ctx_np_best_prior"][rows] = float(np.nanmax(p))
        for key, v in (("ctx_enc_gap12", enc[rows]), ("ctx_doc_gap12", doc[rows])):
            v = v[np.isfinite(v)]
            if len(v) >= 2:
                t2 = np.sort(v)[-2:]
                ctx[key][rows] = float(t2[1] - t2[0])
            elif len(v) == 1:
                ctx[key][rows] = 0.0
    new.update(ctx)
    state.pool = _assign(pool, new)
    return state


def _register() -> None:
    from . import pipeline

    pipeline.register_stage("r5_pool", stage_r5_pool)
    pipeline.register_stage("r5_analogs", stage_r5_analogs)
    pipeline.register_stage("r5_features", stage_r5_features)


try:  # registration at import, as pipeline plugins expect
    _register()
except Exception:  # noqa: BLE001 - never fail an import because of the registry
    log.debug("features stages not registered", exc_info=True)


# ======================================================================================
# feature store
# ======================================================================================

def features_dir(panel: str = "fast", root: Path | str | None = None) -> Path:
    base = Path(root) if root is not None else paths.PROCESSED / "features"
    return base / panel


_KEEP_TEXT = ID_COLUMNS


class FeatureStore:
    """Captures shortlisted pools per (set, cell) with ``is_truth`` (module docstring)."""

    def __init__(self, out_dir: Path | str, flush_rows: int = 200_000, float32: bool = True):
        self.out_dir = paths.ensure_dir(out_dir)
        self.part_dir = paths.ensure_dir(self.out_dir / "_parts")
        self.flush_rows = int(flush_rows)
        self.float32 = bool(float32)
        self.current: tuple[str, str] | None = None
        self.keys: Mapping[str, frozenset] = {}
        self.buf: list[pd.DataFrame] = []
        self.n_buf = 0
        self.parts: dict[tuple[str, str], list[Path]] = {}
        self.n_rows: dict[tuple[str, str], int] = {}
        self.columns: dict[tuple[str, str], list[str]] = {}
        self.pool_stats: dict[tuple[str, str], list[dict]] = {}

    def begin(self, set_name: str, cell: str, keys: Mapping[str, frozenset]) -> None:
        self._flush()
        self.current = (str(set_name), str(cell))
        self.keys = keys
        self.parts.setdefault(self.current, [])

    def _frame(self, pool: pd.DataFrame) -> pd.DataFrame:
        from .fusion import sort_pool

        p = sort_pool(pool) if "score" in pool.columns else pool
        mid = p["molecule_id"].astype(str).to_numpy(object)
        ik = p["ik14"].astype(object).to_numpy(object)
        truth = np.fromiter((k in self.keys.get(m, frozenset()) for m, k in zip(mid, ik)), bool, len(p))
        cols: dict[str, Any] = {"set": self.current[0], "cell": self.current[1]}
        for c in _KEEP_TEXT[2:]:
            if c in p.columns:
                cols[c] = p[c].astype(object).where(p[c].notna(), None).to_numpy(object)
        for c in p.columns:
            if c in _KEEP_TEXT or c in cols:
                continue
            s = p[c]
            if s.dtype == object:   # boolean flags that lost their dtype in a concat (None / bool)
                nn = s.dropna()
                if len(nn) and all(isinstance(x, (bool, np.bool_)) for x in nn.iloc[:1000]):
                    s = s.map(lambda x: np.nan if x is None or (isinstance(x, float) and np.isnan(x))
                              else float(bool(x)))
            if pd.api.types.is_bool_dtype(s) or pd.api.types.is_numeric_dtype(s):
                try:
                    v = s.to_numpy(dtype=np.float64, na_value=np.nan)
                except (TypeError, ValueError):
                    v = pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float64)
                keep64 = c in ("mono_mass", "query_mass", "cid", "np_row")
                cols[c] = v.astype(np.float32) if (self.float32 and not keep64) else v
        df = pd.DataFrame(cols)
        df["is_truth"] = truth
        df["pool_rank"] = (p.groupby(mid, sort=False).cumcount().to_numpy() + 1).astype(np.int32)
        return df

    def capture(self, pool: pd.DataFrame | None, molecules: pd.DataFrame | None, cfg: Config) -> None:
        if self.current is None or pool is None or not len(pool):
            return
        df = self._frame(pool)
        self.buf.append(df)
        self.n_buf += len(df)
        if molecules is not None and "r5_n_full" in molecules.columns:
            st = self.pool_stats.setdefault(self.current, [])
            for m, a, b in zip(molecules["molecule_id"].astype(str), molecules["r5_n_full"],
                               molecules["r5_n_kept"]):
                st.append({"molecule_id": m, "n_full": int(a), "n_kept": int(b)})
        if self.n_buf >= self.flush_rows:
            self._flush()

    def _flush(self) -> None:
        if not self.buf or self.current is None:
            self.buf, self.n_buf = [], 0
            return
        df = pd.concat(self.buf, ignore_index=True)
        k = self.current
        cols = self.columns.setdefault(k, list(df.columns))
        for c in df.columns:
            if c not in cols:
                cols.append(c)
        from .validation import set_slug

        p = self.part_dir / f"{set_slug(k[0])}__{k[1]}__{len(self.parts[k]):04d}.parquet"
        df.to_parquet(p, index=False)
        self.parts[k].append(p)
        self.n_rows[k] = self.n_rows.get(k, 0) + len(df)
        self.buf, self.n_buf = [], 0

    def close(self) -> list[Path]:
        """Merge the parts into one parquet per (set, cell); returns the written paths."""
        import pyarrow as pa
        import pyarrow.parquet as pq

        from .validation import set_slug

        self._flush()
        written = []
        for k, parts in self.parts.items():
            if not parts:
                continue
            cols = self.columns[k]
            out = self.out_dir / f"{set_slug(k[0])}__{k[1]}.parquet"
            writer = None
            schema = None
            for p in parts:
                df = pd.read_parquet(p)
                for c in cols:
                    if c not in df.columns:
                        df[c] = None if c in _KEEP_TEXT else np.float32(np.nan)
                df = df[cols]
                t = pa.Table.from_pandas(df, preserve_index=False)
                if schema is None:
                    schema = t.schema
                    writer = pq.ParquetWriter(out, schema)
                else:
                    t = t.cast(schema)
                writer.write_table(t, row_group_size=100_000)
            if writer is not None:
                writer.close()
                written.append(out)
            for p in parts:
                p.unlink(missing_ok=True)
            st = self.pool_stats.get(k)
            if st:
                pd.DataFrame(st).drop_duplicates("molecule_id", keep="last").to_parquet(
                    self.out_dir / f"{set_slug(k[0])}__{k[1]}__pools.parquet", index=False)
        try:
            self.part_dir.rmdir()
        except OSError:
            pass
        return written


def capture_predictor(store: FeatureStore) -> Any:
    """``pipeline.predict`` with the last stage wrapped so that ``store`` captures the
    shortlisted pool of every batch; the cell is passed to the stages as
    ``extras["r5_cell"]``."""

    def predict(test_df: pd.DataFrame, cfg: Config | None = None, **kwargs: Any) -> dict[str, list[str]]:
        from . import pipeline

        cfg = cfg or Config()
        pipeline.load_plugins(cfg)
        last = list(cfg.pipeline_stages)[-1]
        inner = pipeline.get_stage(last)

        def wrapped(state: Any, c: Config) -> Any:
            store.capture(state.pool, state.molecules, c)
            return inner(state, c)

        stages = dict(kwargs.pop("stages", None) or {})
        stages[last] = wrapped
        extras = dict(kwargs.pop("extras", None) or {})
        if store.current is not None:
            extras["r5_cell"] = store.current[1]
        return pipeline.predict(test_df, cfg, stages=stages, extras=extras, **kwargs)

    return predict


def load_tables(panel_dir: Path | str, cells: Sequence[str] | None = None,
                sets: Sequence[str] | None = None, columns: Sequence[str] | None = None
                ) -> pd.DataFrame:
    """Concatenate stored feature tables (``FeatureStore`` layout), optionally a subset of
    cells / sets and columns (columns absent from a file are NaN)."""
    import pyarrow.parquet as pq

    from .validation import set_slug

    d = Path(panel_dir)
    parts = []
    want_sets = {set_slug(s) for s in sets} if sets is not None else None
    for p in sorted(d.glob("*__*.parquet")):
        stem = p.stem
        if stem.endswith("__pools") or stem.endswith("__results"):
            continue
        s, _, c = stem.partition("__")
        if cells is not None and c not in cells:
            continue
        if want_sets is not None and s not in want_sets:
            continue
        have = set(pq.read_schema(p).names)
        cols = None if columns is None else [x for x in columns if x in have]
        df = pd.read_parquet(p, columns=cols)
        if columns is not None:
            for x in columns:
                if x not in df.columns:
                    df[x] = np.float32(np.nan)
            df = df[list(columns)]
        parts.append(df)
    if not parts:
        return pd.DataFrame(columns=list(columns) if columns is not None else list(ID_COLUMNS))
    return pd.concat(parts, ignore_index=True)


def build_tables(cfg: Config, *, panel: str = "fast", cells: Sequence[str] = ("C1", "C2-NP", "C2-PC"),
                 sets: Sequence[str] | None = None, out_dir: Path | str | None = None,
                 holdout: pd.DataFrame | Path | str | None = None, val_dir: Path | str | None = None,
                 library: Any = None, train_dir: Path | str | None = None, batch: int | None = None,
                 n_jobs: int = 1, max_molecules: int | None = None, shard: tuple[int, int] | None = None,
                 blind: bool = False, resume: bool = True) -> tuple[pd.DataFrame, list[Path]]:
    """Run the v2 cells with ``capture_predictor`` and write the feature tables plus the build
    run's result table (``base_results.parquet``: the b1 fusion on the shortlist; its
    ``in_pool_main`` is the truth in the full window). One (set, cell) at a time: each writes
    ``<set_slug>__<cell>.parquet`` and ``<set_slug>__<cell>__results.parquet`` when it completes,
    and ``resume`` skips pairs whose two files exist (a killed build restarts where it stopped).
    ``shard`` = (i, n): only molecules whose mkey hash falls in shard i of n
    (``splits.hash_uniform``), for parallel or Kaggle builds. ``blind``: every query spectrum
    replaced by one constant spectrum (spectrum-blind audit, ROADMAP 2.4;
    ``validation.blind_queries``)."""
    from .splits import hash_uniform, load_holdout_v2
    from .validation import evaluate_v2, set_slug, v2_sets

    out = paths.ensure_dir(out_dir if out_dir is not None else features_dir(panel))
    ho2 = holdout if isinstance(holdout, pd.DataFrame) else load_holdout_v2(holdout)
    if shard is not None:
        i, k = int(shard[0]), int(shard[1])
        u = hash_uniform(ho2["mkey"].astype(str).tolist(), cfg.seed, "r5shard")
        ho2 = ho2[np.floor(u * k).astype(int) == i].reset_index(drop=True)
    t0 = time.perf_counter()
    written: list[Path] = []
    for s in (list(sets) if sets is not None else v2_sets(val_dir)):
        for c in cells:
            final = out / f"{set_slug(s)}__{c}.parquet"
            resf = out / f"{set_slug(s)}__{c}__results.parquet"
            if resume and final.exists() and resf.exists():
                log.info("features: %s %s already built; skipped", s, c)
                written.append(final)
                continue
            for stale in (out / "_parts").glob(f"{set_slug(s)}__{c}__*.parquet"):
                stale.unlink()
            store = FeatureStore(out, float32=cfg.r5_store_float32)
            table, _ = evaluate_v2(capture_predictor(store), cfg, panel=panel, cells=[c], sets=[s],
                                   holdout=ho2, val_dir=val_dir, library=library, train_dir=train_dir,
                                   batch=batch, n_jobs=n_jobs, store=store, max_molecules=max_molecules,
                                   blind=blind)
            w = store.close()
            written.extend(w)
            if len(table) or w:
                table.to_parquet(resf, index=False)
    parts = [pd.read_parquet(p) for p in sorted(out.glob("*__results.parquet"))]
    parts = [p for p in parts if len(p)]
    table = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    table.to_parquet(out / "base_results.parquet", index=False)
    log.info("features: %d tables under %s in %.1f s", len(written), out, time.perf_counter() - t0)
    return table, sorted(set(written))
