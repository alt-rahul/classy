"""VA-PC: one-edit products that ARE PubChem compounds, as extra VA window rows (row 3 of
docs/FABLE_LEVERS_1207C.md; offline test in ``scripts/eval_va_pc.py``).

The VA tier (``casmi.va``) keeps only novel products: a product whose ik14 is a PubChem, NP-tier
or train structure is dropped at build time. VA-PC rows are the products that are PubChem
compounds and neither NP-tier nor train structures, with the same provenance as tier rows
(``n_seeds``, ``n_pairs``, preferred seed, its lowest rule code).

A targeted build only enumerates what lands in a set of query windows: every product of a
(seed, rule) pair has the seed's mass plus the rule's formula delta (``rule_delta_mass``), so
``targeted_codes`` picks, per seed, the rule codes whose product mass falls in a window, and
``va.seed_products(..., codes=...)`` applies only those (same filters as the tier build).
``enum_chunk`` is the worker (PubChem / NP / train key arrays set by ``init_keys``; with a
fork pool the arrays are shared). Its rows are one per (seed, product); ``window_rows`` turns
them into per-molecule window rows with the seeds of a mask removed (the C3h world), so masked
family counts are exact rather than approximated.

Only numpy and pandas at import; RDKit through ``casmi.va`` inside the worker.
"""

from __future__ import annotations

import time
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
import pandas as pd

from . import va
from .config import Config

PC_COLUMNS = ("seed_id", "ik14", "smiles", "formula", "mono_mass", "rule", "n_rules", "in_np", "in_train")

_W: dict[str, Any] = {}


def rule_delta_mass() -> np.ndarray:
    """Monoisotopic mass change of each rule of ``va.va_rules()`` (code order)."""
    from .adducts import element_mass
    from .formula import ELEMENTS

    em = np.array([element_mass(e) for e in ELEMENTS])
    return np.array([float(np.dot(np.asarray(r.delta, float), em)) for r in va.va_rules()])


def window_bounds(q: np.ndarray, lo_ppm: float, hi_ppm: float) -> tuple[np.ndarray, np.ndarray]:
    """Candidate mono-mass bounds of windows lo <= (q - m) / m x 1e6 <= hi around query masses q."""
    q = np.asarray(q, np.float64)
    return q / (1 + hi_ppm * 1e-6), q / (1 + lo_ppm * 1e-6)


def merge_intervals(lo: np.ndarray, hi: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sorted, disjoint union of the closed intervals [lo_i, hi_i]."""
    lo, hi = np.asarray(lo, np.float64), np.asarray(hi, np.float64)
    if not len(lo):
        return lo.copy(), hi.copy()
    o = np.argsort(lo, kind="mergesort")
    lo, hi = lo[o], hi[o]
    L, H = [lo[0]], [hi[0]]
    for a, b in zip(lo[1:], hi[1:]):
        if a <= H[-1]:
            H[-1] = max(H[-1], b)
        else:
            L.append(a)
            H.append(b)
    return np.asarray(L), np.asarray(H)


def in_intervals(x: np.ndarray, L: np.ndarray, H: np.ndarray) -> np.ndarray:
    """Mask: x inside one of the disjoint sorted intervals [L_k, H_k]."""
    x = np.asarray(x, np.float64)
    if not len(L):
        return np.zeros(len(x), bool)
    i = np.searchsorted(L, x, "right") - 1
    return (i >= 0) & (x <= H[np.clip(i, 0, None)])


def targeted_codes(seed_mass: np.ndarray, lo: np.ndarray, hi: np.ndarray,
                   dm: np.ndarray | None = None) -> dict[int, list[int]]:
    """Seed index -> ascending rule codes whose product mass (seed mass + rule delta) lies in
    one of the windows [lo_i, hi_i]. Seeds with no such rule are absent."""
    dm = rule_delta_mass() if dm is None else np.asarray(dm, np.float64)
    L, H = merge_intervals(lo, hi)
    sm = np.asarray(seed_mass, np.float64)
    si, cc = [], []
    for c, d in enumerate(dm):
        k = np.flatnonzero(in_intervals(sm + d, L, H))
        si.append(k)
        cc.append(np.full(len(k), c, np.int64))
    s = np.concatenate(si) if si else np.zeros(0, np.int64)
    c = np.concatenate(cc) if cc else np.zeros(0, np.int64)
    o = np.lexsort((c, s))
    s, c = s[o], c[o]
    out: dict[int, list[int]] = {}
    if not len(s):
        return out
    b = np.flatnonzero(np.r_[True, s[1:] != s[:-1], True])
    for b0, b1 in zip(b[:-1], b[1:]):
        out[int(s[b0])] = c[b0:b1].tolist()
    return out


# --------------------------------------------------------------------------------------
# enumeration worker
# --------------------------------------------------------------------------------------

def init_keys(pubchem: np.ndarray, np_keys: np.ndarray, train_keys: np.ndarray,
              cfg: Config | None = None) -> None:
    """Sorted uint64 key arrays (``va.sorted_keys``) the worker tests products against; call
    before forking the pool so the workers share them."""
    _W.clear()
    _W.update(pubchem=pubchem, np=np_keys, train=train_keys, cfg=cfg or Config())


def enum_chunk(task: Sequence[tuple[int, str, Sequence[int]]]) -> dict[str, Any]:
    """Products of (seed_id, smiles, rule codes) items that are PubChem compounds: rows
    ``PC_COLUMNS`` (one per seed and product ik14; ``rule`` / ``n_rules`` over the given codes;
    ``in_np`` / ``in_train`` flag NP-tier and train structures) and counters."""
    cfg: Config = _W.get("cfg") or Config()
    t0 = time.perf_counter()
    rows: list[tuple] = []
    st = {"seeds": 0, "pairs": 0, "products": 0, "pc": 0, "fail": 0, "cut": 0}
    for sid, smi, codes in task:
        st["seeds"] += 1
        st["pairs"] += len(codes)
        try:
            prods, per_rule, cut = va.seed_products(smi, cfg, cfg.va_seed_time_s, codes=codes)
        except Exception:  # noqa: BLE001 - a broken seed must not stop the shard
            prods, per_rule, cut = [], {}, False
        st["fail"] += int(not prods and not per_rule)
        st["cut"] += int(cut)
        for p in prods:   # (ik14, smiles, formula, mass, rule, n_rules, rules)
            rows.append((int(sid), p[0], p[1], p[2], float(p[3]), int(p[4]), int(p[5])))
    st["products"] = len(rows)
    keys = va.ik14_keys([r[1] for r in rows])
    pc = va.in_sorted(keys, _W["pubchem"]) if "pubchem" in _W else np.zeros(len(rows), bool)
    in_np = va.in_sorted(keys, _W["np"]) if "np" in _W else np.zeros(len(rows), bool)
    in_tr = va.in_sorted(keys, _W["train"]) if "train" in _W else np.zeros(len(rows), bool)
    k = np.flatnonzero(pc)
    st["pc"] = len(k)
    out = [(*rows[i], bool(in_np[i]), bool(in_tr[i])) for i in k]
    return {"rows": out, "stats": st, "seconds": time.perf_counter() - t0}


def rows_frame(rows: Iterable[tuple]) -> pd.DataFrame:
    """``enum_chunk`` rows as a frame with compact dtypes."""
    df = pd.DataFrame(list(rows), columns=list(PC_COLUMNS))
    return df.astype({"seed_id": np.int32, "mono_mass": np.float64, "rule": np.int16, "n_rules": np.int16,
                      "in_np": bool, "in_train": bool})


# --------------------------------------------------------------------------------------
# per-molecule window rows
# --------------------------------------------------------------------------------------

def window_rows(P: pd.DataFrame, queries: pd.DataFrame, masked: Mapping[str, Iterable[int]],
                seed_pri: np.ndarray, truth_keys: Mapping[str, Iterable[str]] | None = None,
                lo_ppm: float = -4.0, hi_ppm: float = 8.0,
                drop_only: Iterable[int] | None = None) -> pd.DataFrame:
    """Per molecule, the VA-PC rows of its window: products in ``P`` (``PC_COLUMNS``, one row
    per seed and product) with lo <= (q - m) / m x 1e6 <= hi for the molecule's query mass
    ``queries.q_sim``, NP-tier and train structures removed (except the molecule's own truth
    keys, ``truth_keys``), aggregated by ik14:

    - ``n_seeds`` / ``n_pairs``: distinct seeds / seed-rule pairs over all seeds (the C2 world,
      what a deployed lookup sees);
    - ``n_seeds_m`` / ``n_pairs_m``: the same without the molecule's ``masked`` seeds (C3h);
    - ``seed_id`` / ``rule``: preferred allowed seed (lowest ``seed_pri``, then id) and its lowest
      rule code (the preferred seed over all seeds when every seed is masked);
    - ``ppm``, ``mono_mass``, ``smiles``, ``formula``, ``is_truth``.

    ``drop_only``: seed ids (e.g. train_x seeds) whose products are dropped when no other seed
    makes them (the tier's rule). Rows whose masked count is 0 are kept (``n_seeds_m == 0``)."""
    cols = ["molecule_id", "ik14", "smiles", "formula", "mono_mass", "ppm", "n_seeds", "n_pairs", "n_seeds_m",
            "n_pairs_m", "seed_id", "rule", "is_truth"]
    if P is None or not len(P) or not len(queries):
        return pd.DataFrame(columns=cols)
    P = P.sort_values(["mono_mass", "ik14", "seed_id"], kind="mergesort").reset_index(drop=True)
    mass = P["mono_mass"].to_numpy(np.float64)
    q = queries["q_sim"].to_numpy(np.float64)
    lo, hi = window_bounds(q, lo_ppm, hi_ppm)
    a = np.searchsorted(mass, lo, "left")
    b = np.searchsorted(mass, hi, "right")
    n = b - a
    if not n.sum():
        return pd.DataFrame(columns=cols)
    mids = queries["molecule_id"].astype(str).to_numpy(object)
    qi = np.repeat(np.arange(len(q)), n)
    ri = np.concatenate([np.arange(x, y) for x, y in zip(a, b)])
    X = P.iloc[ri].reset_index(drop=True)
    X.insert(0, "molecule_id", mids[qi])
    X["ppm"] = (q[qi] - X["mono_mass"].to_numpy()) / X["mono_mass"].to_numpy() * 1e6
    tk = {str(k): {str(x) for x in v} for k, v in (truth_keys or {}).items()}
    own = np.fromiter((ik in tk.get(m, ()) for m, ik in zip(X["molecule_id"], X["ik14"])), bool, len(X))
    known = X["in_np"].to_numpy(bool) | X["in_train"].to_numpy(bool)
    X = X[~known | own].reset_index(drop=True)
    own = np.fromiter((ik in tk.get(m, ()) for m, ik in zip(X["molecule_id"], X["ik14"])), bool, len(X))
    X["is_truth"] = own
    if drop_only is not None:
        dset = np.fromiter(set(int(s) for s in drop_only), np.int64)
        bad = pd.Series(np.isin(X["seed_id"].to_numpy(np.int64), dset))
        allbad = bad.groupby([X["molecule_id"], X["ik14"]], sort=False).transform("all").to_numpy(bool)
        X = X[~allbad].reset_index(drop=True)
    mk = {str(k): set(int(s) for s in v) for k, v in masked.items()}
    X["masked"] = np.fromiter((s in mk.get(m, ()) for m, s in zip(X["molecule_id"], X["seed_id"])), bool, len(X))
    pri = np.asarray(seed_pri, np.int64)
    X["pri"] = pri[X["seed_id"].to_numpy(np.int64)]
    X["nr_m"] = np.where(X["masked"], 0, X["n_rules"].astype(np.int64))
    X["one_m"] = (~X["masked"]).astype(np.int64)
    # preferred seed: allowed seeds first, then priority, then id
    X = X.sort_values(["molecule_id", "ik14", "masked", "pri", "seed_id"], kind="mergesort")
    g = X.groupby(["molecule_id", "ik14"], sort=False)
    R = g.agg(smiles=("smiles", "first"), formula=("formula", "first"), mono_mass=("mono_mass", "first"),
              ppm=("ppm", "first"), n_seeds=("seed_id", "nunique"), n_pairs=("n_rules", "sum"),
              n_seeds_m=("one_m", "sum"), n_pairs_m=("nr_m", "sum"), seed_id=("seed_id", "first"),
              rule=("rule", "first"), is_truth=("is_truth", "first")).reset_index()
    R = R.astype({"n_seeds": np.int64, "n_pairs": np.int64, "n_seeds_m": np.int64, "n_pairs_m": np.int64,
                  "seed_id": np.int64, "rule": np.int64, "is_truth": bool})
    return R[cols].sort_values(["molecule_id", "mono_mass", "ik14"], kind="mergesort").reset_index(drop=True)
