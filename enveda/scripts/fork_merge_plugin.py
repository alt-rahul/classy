"""Track A2 helpers shared by the fork-merge notebook and its simulator.

``scripts/make_fork_merge.py`` embeds this file in the derived notebook (written next to our
pipeline run as ``a2conf.py``); ``scripts/sim_fork_merge.py`` imports it, so validation and
the Kaggle run compute the same confidence features and apply the same merge rule.

1. Confidence features of our pipeline's scored pool, one row per molecule
   (``confidence_features``), and the casmi pipeline stage ``a2conf`` that writes them to
   ``$A2_CONF_DIR`` (list the module in ``pipeline_plugins`` and put ``a2conf`` right before
   ``assemble`` in ``pipeline_stages``; the stage never changes the state).
2. The calibrated confidence: a logistic model of "our top-1 is correct" fitted by the
   simulator (``confidence``).
3. The fork-side evidence groups of KAGGLE_INTEL 11.3 / 11.9 (``fork_groups``) and the
   leader-safe merge (``merge_lists``): the fork's rank 1 stays, our candidates take ranks
   ``start`` .. ``start + n - 1`` after metric-key de-duplication, the fork's list follows.

Inference-path rule: numpy, pandas and the standard library at import; casmi lazily.
"""

from __future__ import annotations

import glob
import json
import math
import os
from typing import Any, Callable, Mapping, Sequence

import numpy as np
import pandas as pd

FEATURES: tuple[str, ...] = ("gap", "s1", "src_lib", "src_np", "cos1", "lib_best", "log_n")
GAP_NONE = 5.0          # gap when the pool has a single distinct structure
STAGE = "a2conf"
# Fork evidence groups, in the order they are assigned (first match wins).
GROUPS: tuple[str, ...] = ("unknown", "ext", "lib_hi", "lib_mid", "neg", "weak")


# --- 1. confidence features ---------------------------------------------------------------

def _source(df: pd.DataFrame) -> np.ndarray:
    """"lib" / "gen" / "np" / "pubchem" per row (``casmi.fusion.candidate_source`` rules)."""
    def text(c: str) -> np.ndarray:
        return (df[c].astype(object).fillna("").astype(str).str.lower().to_numpy(object)
                if c in df.columns else np.full(len(df), "", dtype=object))

    def flag(c: str) -> np.ndarray:
        if c not in df.columns:
            return np.zeros(len(df), bool)
        return pd.Series(df[c]).astype("boolean").fillna(False).astype(bool).to_numpy()

    tier = text("tier")
    is_lib = (tier == "lib") | flag("is_lib")
    is_gen = ~is_lib & ((tier == "gen") | flag("is_gen"))
    is_np = ~is_lib & ~is_gen & (flag("in_np") | (tier == "np"))
    out = np.full(len(df), "pubchem", dtype=object)
    out[is_np] = "np"
    out[is_gen] = "gen"
    out[is_lib] = "lib"
    return out


def features_sorted(df: pd.DataFrame, group: str = "molecule_id") -> pd.DataFrame:
    """Per-group confidence features of a pool already in emission order (best first).

    Columns used: ``group``, ``ik14``, ``score``, ``tier`` / ``is_lib`` / ``in_np``,
    ``lib_best_cos`` and, when present, ``n_pool`` (full pool size before any shortlist).
    Rows with the ik14 of an earlier row of the group are skipped (the assembler's dedup)."""
    if not len(df):
        return pd.DataFrame(columns=[group, *FEATURES, "src1"])
    g = df[group].astype(str).to_numpy(object)
    ik = df["ik14"].astype(object).where(df["ik14"].notna(), None).to_numpy(object)
    sc = pd.to_numeric(df["score"], errors="coerce").to_numpy(np.float64)
    src = _source(df)
    cos = (pd.to_numeric(df["lib_best_cos"], errors="coerce").to_numpy(np.float64)
           if "lib_best_cos" in df.columns else np.full(len(df), np.nan))
    npool = (pd.to_numeric(df["n_pool"], errors="coerce").to_numpy(np.float64)
             if "n_pool" in df.columns else None)
    starts = np.flatnonzero(np.r_[True, g[1:] != g[:-1]])
    ends = np.r_[starts[1:], len(df)]
    rows = []
    for a, b in zip(starts, ends):
        first, second = a, -1
        for i in range(a + 1, b):
            if ik[i] is None or ik[i] != ik[first]:
                second = i
                break
        s1 = sc[first] if np.isfinite(sc[first]) else 0.0
        s2 = sc[second] if second >= 0 and np.isfinite(sc[second]) else np.nan
        cb = cos[a:b]
        n = npool[a] if npool is not None and np.isfinite(npool[a]) else float(b - a)
        rows.append({
            group: g[a],
            "gap": float(s1 - s2) if np.isfinite(s2) else GAP_NONE,
            "s1": float(s1),
            "src_lib": float(src[first] == "lib"),
            "src_np": float(src[first] == "np"),
            "cos1": float(cos[first]) if np.isfinite(cos[first]) else 0.0,
            "lib_best": float(np.nanmax(cb)) if np.isfinite(cb).any() else 0.0,
            "log_n": float(math.log1p(max(n, 0.0))),
            "src1": str(src[first]),
        })
    return pd.DataFrame(rows)


def confidence_features(pool: pd.DataFrame, cfg: Any = None) -> pd.DataFrame:
    """Features of a scored pipeline pool (``State.pool`` before ``assemble``)."""
    from casmi import fusion

    if pool is None or not len(pool):
        return pd.DataFrame(columns=["molecule_id", *FEATURES, "src1"])
    p = pool if "score" in pool.columns else pool.assign(score=fusion.fuse(pool, cfg))
    p = fusion.sort_pool(p, cfg=cfg)
    return features_sorted(p, "molecule_id")


def _dump(df: pd.DataFrame, out: str, prefix: str) -> None:
    os.makedirs(out, exist_ok=True)
    first = str(df["molecule_id"].iloc[0])
    path = os.path.join(out, f"{prefix}_{first}_{os.getpid()}_{len(df)}.parquet")
    df.to_parquet(path + ".tmp", index=False)
    os.replace(path + ".tmp", path)


RP_COLS = ("molecule_id", "rank", "ik14", "smiles", "score", "p_true")


def stage_a2conf(state: Any, cfg: Any) -> Any:
    """Pipeline stage: append this batch's confidence features and, after the R8 ``rank`` stage,
    its calibrated lists (``state.extras["ranker_preds"]``: rank, smiles, p_true) to
    ``$A2_CONF_DIR``; the state is unchanged."""
    out = os.environ.get("A2_CONF_DIR", "").strip()
    if not out or state.pool is None or not len(state.pool):
        return state
    f = confidence_features(state.pool, cfg)
    if len(f):
        _dump(f, out, "conf")
    rp = state.extras.get("ranker_preds") if isinstance(getattr(state, "extras", None), dict) else None
    if isinstance(rp, list):
        rp = pd.concat(rp, ignore_index=True) if rp else None
    if isinstance(rp, pd.DataFrame) and len(rp) and set(RP_COLS) <= set(rp.columns):
        r = rp[list(RP_COLS)].copy()
        r["molecule_id"] = r["molecule_id"].astype(str)
        r["smiles"] = r["smiles"].astype(str)
        r["ik14"] = r["ik14"].astype(str)
        _dump(r, out, "rp")
    return state


def read_ranker_preds(conf_dir: str) -> dict[str, tuple[list[str], list[float]]]:
    """molecule_id -> (SMILES by rank, p_true by rank) from the ``rp_*`` batch files (last wins)."""
    parts = []
    for p in sorted(glob.glob(os.path.join(conf_dir, "rp_*.parquet"))):
        try:
            parts.append(pd.read_parquet(p))
        except Exception:  # noqa: BLE001
            continue
    if not parts:
        return {}
    d = pd.concat(parts, ignore_index=True)
    d["molecule_id"] = d["molecule_id"].astype(str)
    out: dict[str, tuple[list[str], list[float]]] = {}
    for m, g in d.groupby("molecule_id", sort=True):
        g = g.drop_duplicates("rank", keep="last").sort_values("rank", kind="mergesort")
        out[str(m)] = (g["smiles"].astype(str).tolist(),
                       pd.to_numeric(g["p_true"], errors="coerce").fillna(0.0).astype(float).tolist())
    return out


def replace_lists(fork: Sequence[str], new1: str, key: Callable[[str], Any], top_k: int = 25) -> list[str]:
    """``new1`` at rank 1, then the fork's list (its rank 1 moves to rank 2), one entry per key."""
    return merge_lists([new1] + [s for s in fork if s], [], 0, key, start=2, top_k=top_k)


def read_features(conf_dir: str) -> pd.DataFrame:
    """Every batch file of ``stage_a2conf``; the last file wins per molecule."""
    parts = []
    for p in sorted(glob.glob(os.path.join(conf_dir, "conf_*.parquet"))):
        try:
            parts.append(pd.read_parquet(p))
        except Exception:  # noqa: BLE001 - a truncated file costs its batch only
            continue
    if not parts:
        return pd.DataFrame(columns=["molecule_id", *FEATURES, "src1"])
    f = pd.concat(parts, ignore_index=True)
    f["molecule_id"] = f["molecule_id"].astype(str)
    return f.drop_duplicates("molecule_id", keep="last").reset_index(drop=True)


try:  # register the stage when casmi is importable (the pipeline child process)
    from casmi import pipeline as _pipeline

    _pipeline.register_stage(STAGE, stage_a2conf)
except Exception:  # noqa: BLE001 - the simulator imports this file without a pipeline
    _pipeline = None


# --- 2. calibrated confidence -------------------------------------------------------------

def confidence(feats: pd.DataFrame, model: Mapping[str, Any] | None) -> np.ndarray:
    """P(our top-1 is correct) from the simulator's logistic model; NaN without a model."""
    n = len(feats)
    if not model or not n:
        return np.full(n, np.nan)
    cols = list(model["features"])
    X = np.column_stack([pd.to_numeric(feats[c], errors="coerce").to_numpy(np.float64)
                         if c in feats.columns else np.zeros(n) for c in cols])
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    lo = np.asarray(model.get("clip_lo", [-np.inf] * len(cols)), np.float64)
    hi = np.asarray(model.get("clip_hi", [np.inf] * len(cols)), np.float64)
    X = np.clip(X, lo, hi)
    z = (X - np.asarray(model["mean"], np.float64)) / np.asarray(model["scale"], np.float64)
    t = z @ np.asarray(model["coef"], np.float64) + float(model["intercept"])
    return 1.0 / (1.0 + np.exp(-np.clip(t, -50, 50)))


# --- 3. fork evidence groups and the merge -----------------------------------------------

def _split(cell: Any) -> list[str]:
    return [t for t in str(cell or "").split(";") if t]


def _lists(path: str) -> dict[str, list[str]] | None:
    if not path or not os.path.isfile(path):
        return None
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {str(m): _split(x) for m, x in zip(df["molecule_id"], df["smiles"])}


def fork_groups(work: str, test_path: str, lib_strong: float = 0.825, lib_hi: float = 0.9
                ) -> pd.DataFrame:
    """One row per molecule of ``work/submission.csv`` with the fork's evidence.

    ``lib_max``: best library match of the 0.465 base (``frozen_candidate_evidence``);
    ``ext_changed``: ExtLib moved rank 1 (rank 1 of ``submission_pre_apex_extlib.csv`` vs
    ``submission_pre_uniq.csv``, the VT cell's rule); ``all_pos``: every test spectrum is
    positive; ``vt_rank1``: the VT tier put a new structure at rank 1; ``rank1_channel``:
    where the final rank 1 came from (main list / engine2 / pubchem channel / later layers).
    ``group`` (first match): unknown (evidence files missing), ext, lib_hi (lib_max >=
    ``lib_hi``), lib_mid (>= ``lib_strong``), neg (a negative spectrum), weak (the VT
    "restpos" stratum: positive only, lib_max < ``lib_strong``, no ExtLib change)."""
    sub = _lists(os.path.join(work, "submission.csv")) or {}
    ev_path = os.path.join(work, "frozen_candidate_evidence.parquet")
    pre_ext = _lists(os.path.join(work, "submission_pre_apex_extlib.csv"))
    pre_uniq = _lists(os.path.join(work, "submission_pre_uniq.csv"))
    before_vt = _lists(os.path.join(work, "submission_before_vt.csv"))
    te = pd.read_parquet(test_path, columns=["molecule_id", "ionization_mode"])
    te["molecule_id"] = te["molecule_id"].astype(str)
    pos = (te.assign(p=te["ionization_mode"].astype(str).str.lower().str.startswith("pos"))
           .groupby("molecule_id")["p"].all().to_dict())
    have_ev = os.path.isfile(ev_path)
    lm: dict[str, float] = {}
    chan: dict[tuple[str, str], str] = {}
    if have_ev:
        ev = pd.read_parquet(ev_path)
        ev["molecule_id"] = ev["molecule_id"].astype(str)
        lm = ev.groupby("molecule_id")["library_max"].max().astype(float).to_dict()
        def col(c: str) -> np.ndarray:
            return (pd.to_numeric(ev[c], errors="coerce").fillna(0).to_numpy()
                    if c in ev.columns else np.zeros(len(ev)))

        for m, s, a, e, p in zip(ev["molecule_id"], ev["smiles"].astype(str),
                                 col("main_rank"), col("engine2_rank"), col("pubchem_rank")):
            chan[(m, s)] = ("main" if a else "engine2" if e else "pubchem" if p else "base")
    rows = []
    for m in sorted(sub):
        L = sub[m]
        r1 = L[0] if L else ""
        ext = None
        if pre_ext is not None:
            cur = pre_uniq.get(m) if pre_uniq is not None else L
            a = (pre_ext.get(m) or [""])[0]
            b = (cur or [""])[0]
            ext = bool(a and b and a != b)
        vt1 = None
        if before_vt is not None:
            vt1 = bool((before_vt.get(m) or [""])[0] != r1)
        lib = lm.get(m) if have_ev else None
        if not have_ev or pre_ext is None or m not in pos:
            grp = "unknown"
        elif ext:
            grp = "ext"
        elif lib is not None and lib >= lib_hi:
            grp = "lib_hi"
        elif lib is not None and lib >= lib_strong:
            grp = "lib_mid"
        elif not pos[m]:
            grp = "neg"
        else:
            grp = "weak"
        rows.append({"molecule_id": m, "group": grp, "lib_max": lib, "ext_changed": ext,
                     "all_pos": pos.get(m), "vt_rank1": vt1,
                     "rank1_channel": chan.get((m, r1), "later" if have_ev else None),
                     "n_fork": len(L)})
    return pd.DataFrame(rows)


def merge_lists(fork: Sequence[str], ours: Sequence[str], n_insert: int, key: Callable[[str], Any],
                start: int = 2, top_k: int = 25) -> list[str]:
    """Leader-safe merge: ``fork[:start-1]`` unchanged, then up to ``n_insert`` of ``ours``
    (in our order, skipping structures already placed), then the rest of ``fork``; one
    entry per metric key (``key``; a None key falls back to the SMILES itself), ``top_k``
    entries at most. ``start`` >= 2 keeps rank 1; an empty ``fork`` returns ``fork``."""
    fork = [s for s in fork if s]
    if not fork:
        return list(fork)
    start = max(2, int(start))
    out: list[str] = []
    seen: set = set()

    def add(s: str) -> bool:
        k = key(s)
        k = ("smiles", s) if k is None else k
        if k in seen:
            return False
        seen.add(k)
        out.append(s)
        return True

    head = fork[:start - 1]
    for s in head:
        add(s)
    n = 0
    for s in ours:
        if n >= int(n_insert) or len(out) >= top_k:
            break
        if s and ";" not in s and "," not in s and add(s):
            n += 1
    for s in fork[start - 1:]:
        if len(out) >= top_k:
            break
        add(s)
    return out[:top_k]


def write_json(path: str, obj: Any) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=str)
    os.replace(tmp, path)
