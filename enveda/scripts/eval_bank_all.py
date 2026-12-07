"""Unified offline judge on a labelled-bank run: every candidate arm against the fork, in minutes.

Reads a fetched bank kernel output (scripts/make_rrf_bank.py fetch -> dist/kaggle/output/casmi26-0527-bank[-np]_<tag>:
the fork's final lists submission_pre_rrf.csv, the layer files submission_pre_*.csv / submission_before_*.csv,
the six scorer dicts w4_scores.json (v10, v9, cp, v11) and w4_icegl.json (ice, gl), w4_lists.json, library_max from
frozen_candidate_evidence.parquet / neural_candidate_features.parquet, the e160 audit) and the bank truth
(data/processed/bank or data/processed/bank_np, picked by molecule ids), applies a registry of arms (pure functions:
lists + dumps -> new lists; each reuses the cell's own functions) and reports per arm:

- MRR@25 delta against the fork's final lists, with a paired bootstrap 90% interval over molecules;
- rank-1 changes (by metric key), truths gained / lost at rank 1, precision gained / (gained + lost) with a Wilson
  90% interval;
- the same split by group: weak (cell 37's _weak_group), nonweak, lib (library_max >= 0.825, library-protected),
  ice_blind (neither ICEBERG nor GLACIER scored a candidate), ice_covered, npq (the top quarter of the evaluated
  truths by NP_Score, when the truth has an np_score column: the most test-like slice of a drug-like bank);
- candidate recall: the share of truths in the final 25, at rank 1, in the pre-overlay lists, in the top 25 the
  scorers saw, in the frozen candidate pool, and per layer file.

Arms (``--list-arms``): nlc, wtr, nlc+wtr (scripts/nlc_cell.py, scripts/wtr_cell.py); swap_a15, swap_a25, swap_ab
(sanpier's cell 41 verbatim via make_swap.swap_cell_source, its own _c2_neural; caps per 400 lists, scaled to the
bank), nlc+swap_a15 (the nlc-swap board arm); arb_k5 and swap_a15+arb_k5 (scripts/arbiter_cell.py _arb_select, the
5-of-6 gate, ICE-covered scope, ceiling 0.50, cap 15); w4a and w4b (scripts/rrf_cell.py _rrf_list); ext:<name>@w<w>
[_lock|_all] (any external scorer: a parquet of molecule_id, candidate metric key, score; RRF with K = 10 of the base
position and the scorer's rank, rank 1 free or locked); ltr_* (a learned reranker fitted on the bank itself with
5-fold cross-validation by molecule: LightGBM lambdarank and a pairwise logistic regression, rank 1 free or locked).

CAVEAT: the v1 bank is drug-like (NP_Score median -1.46), unlike the natural-product-heavy test. A bank gain is a
weed-out filter (kill when clearly negative), not a guarantee of a board gain.

Usage::

    python scripts/eval_bank_all.py dist/kaggle/output/casmi26-0527-bank-np_v1
    python scripts/eval_bank_all.py DIR --ext glft=path/glft_scores.parquet --ext hj=path/hj.parquet --md out.md
    python scripts/eval_bank_all.py DIR --arms 'swap*,arb*' --no-ltr
    python scripts/eval_bank_all.py --list-arms

Writes DIR/bank_all_eval.json (and ``--md``), DIR/ltr/ (the full-fit reranker models) and prints the tables.
"""

from __future__ import annotations

import argparse
import collections
import fnmatch
import hashlib
import importlib.util
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import eval_arbiter_bank as ea  # noqa: E402
import eval_w4_bank as ew  # noqa: E402

BANK_DIRS = {"v1": ROOT / "data" / "processed" / "bank", "np": ROOT / "data" / "processed" / "bank_np"}
LIB_TAU = 0.825
SCORERS = ("v10", "v9", "cp", "v11", "ice", "gl")
NEURAL = ("v10", "v9", "cp", "v11")
FAMILIES = (("fwd", ("v10", "v9", "ice", "gl")), ("x", ("v11", "cp")))
SPLITS = ("all", "weak", "nonweak", "lib", "ice_blind", "ice_covered", "npq")
BOARD_LISTS = 400                     # the swap / arbiter caps are per 400 lists (the hidden test)
BASE_FILES = ("submission_pre_rrf.csv", "bank_lists_fork.csv", "submission_pre_nlc.csv", "submission_pre_c2probe.csv",
              "submission.csv")
KERNEL_LISTS = (("nlc", ("nlc",), "bank_lists_nlc.csv"),                # the kernel's own stacked tail: fork -> NLC
                ("nlc+swap_a15", ("nlc", "swap_a15"), "bank_lists_final.csv"))   # -> swap (arm a, cap 15)
GATE_DELTA = 0.005                    # docs/PORTFOLIO.md: a bank gain >= +0.005 with a 90% CI above 0
CAVEATS = {
    "v1": ("bank v1 is drug-like (392 of 400 Enveda-180 structures, NP_Score median -1.46), unlike the "
           "natural-product-heavy test. A bank gain is a weed-out filter (kill when clearly negative), not a guarantee "
           "of a board gain."),
    "np": ("the NP bank is the 250 enveda-np-examples with their spectra removed from train in the kernel, but the "
           "fork's scorers were trained with them in the data, so scorer-driven arms read as an upper bound; the 30 "
           "answers with linked external reference spectra are dropped. A bank gain is a weed-out filter (kill when "
           "clearly negative), not a guarantee of a board gain."),
}
Z90 = 1.6448536269514722


# --------------------------------------------------------------------------------------------------------------
# the cells (imported from their files, as their own tests do)
# --------------------------------------------------------------------------------------------------------------

_MODS: dict = {}


def cell(name: str):
    """scripts/<name>_cell.py as a module (nlc, wtr, arbiter, rrf)."""
    if name not in _MODS:
        spec = importlib.util.spec_from_file_location(f"{name}_cell_bankall", ROOT / "scripts" / f"{name}_cell.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MODS[name] = mod
    return _MODS[name]


def swap_cell() -> tuple[dict | None, str]:
    """(namespace of sanpier's swap cell, how it was loaded). The cell text comes from make_swap.swap_cell_source
    (sha256-pinned, verbatim) and is executed with __name__ 'c2_test', so only its functions are defined (the cell's
    own test hook); on any failure the re-implementation in eval_arbiter_bank is used instead."""
    if "swap" not in _MODS:
        try:
            import make_swap
            src = make_swap.swap_cell_source("a")
            ns: dict = {"__name__": "c2_test"}
            exec(compile(src, "c2_swap_cell", "exec"), ns)  # noqa: S102 - our pinned copy of the cell
            assert callable(ns.get("_c2_neural")) and callable(ns.get("_c2_chem"))
            _MODS["swap"] = (ns, f"sanpier cell 41 verbatim (sha256 {make_swap.SWAP_CELL_SHA[:16]})")
        except Exception as e:  # noqa: BLE001
            _MODS["swap"] = (None, f"eval_arbiter_bank.sanpier_arm (cell unavailable: {type(e).__name__}: {e})")
    return _MODS["swap"]


# --------------------------------------------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------------------------------------------

def _num(v) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return math.nan
    return x if math.isfinite(x) else math.nan


@dataclass
class Bank:
    d: Path
    bank: str
    truth_path: Path
    test_path: Path
    base_file: str
    lists: dict[str, list[str]]            # every list of the base file (the fork's final lists), file order
    raw: dict[str, str]
    mids: list[str]                        # evaluated molecules (truth), sorted
    truth: dict[str, str]
    tkey: dict[str, str | None]
    key: dict[str, str | None]             # SMILES -> metric key
    form: dict[str, str | None]            # SMILES -> RDKit formula
    scores: dict[str, dict[str, dict]]
    lm: dict[str, float]                   # the e160 cell's _lm (frozen max, LIB_MAX proxy)
    lm_frozen: dict[str, float]            # frozen_candidate_evidence only (NLC, WTR, _weak_group)
    weak: set[str]
    blind: set[str]                        # ICE-blind lists
    all_pos: dict[str, bool]
    e160: dict
    layers: dict[str, dict[str, list[str]]]
    top25: dict[str, list[str]]
    pool: dict[str, set[str]]              # frozen candidate pool metric keys
    ext: dict[str, dict[str, dict[str, float]]] = field(default_factory=dict)
    info: dict = field(default_factory=dict)
    cache: dict = field(default_factory=dict)
    npq: set = field(default_factory=set)  # top quarter of the evaluated truths by NP_Score

    def group(self, m: str) -> str:
        return "lib" if self.lm.get(m, 0.0) >= LIB_TAU else ("weak" if m in self.weak else "nonweak")

    def in_split(self, m: str, s: str) -> bool:
        if s == "all":
            return True
        if s == "ice_blind":
            return m in self.blind
        if s == "ice_covered":
            return m not in self.blind
        if s == "npq":
            return m in self.npq
        return self.group(m) == s


def pick_bank(lists_ids: set[str], dirname: str, bank: str = "auto") -> str:
    if bank != "auto":
        return bank
    best, best_n = None, -1
    for name, p in BANK_DIRS.items():
        tp = p / "bank_truth.parquet"
        if not tp.is_file():
            continue
        ids = set(pd.read_parquet(tp, columns=["molecule_id"]).molecule_id.astype(str))
        n = len(ids & lists_ids)
        if ids and ids <= lists_ids and n > best_n:
            best, best_n = name, n
    if best is None:
        best = "np" if "bank-np" in dirname else "v1"
    return best


def _keys(smiles: list[str], keyfn, n_jobs: int) -> dict[str, str | None]:
    smi = sorted({s for s in smiles if isinstance(s, str) and s})
    if keyfn is None:
        from casmi.metric import mkeys
        vals = mkeys(smi, n_jobs=n_jobs)
    else:
        vals = keyfn(smi)
    return dict(zip(smi, vals))


def bank_dump(d: Path) -> dict:
    p = d / "bank_dump.json"
    try:
        return json.loads(p.read_text()) if p.is_file() else {}
    except ValueError:
        return {}


def read_weak_dump(d: Path) -> set[str] | None:
    """The kernel's weak flags: bank_dump.json ['weak']['weak_group'] (cell 37's _weak_group run in the kernel), else
    a w4_weak.json-like file (a list, {mid: bool} or {'weak': [...]})."""
    wg = (bank_dump(d).get("weak") or {}).get("weak_group")
    if isinstance(wg, list):
        return {str(m) for m in wg}
    for name in ("w4_weak.json", "weak_group.json", "w4_weak_group.json"):
        p = d / name
        if not p.is_file():
            continue
        x = json.loads(p.read_text())
        if isinstance(x, dict) and "weak" in x and isinstance(x["weak"], (list, dict)):
            x = x["weak"]
        if isinstance(x, list):
            return {str(m) for m in x}
        if isinstance(x, dict):
            return {str(m) for m, v in x.items() if v}
    return None


def load_bank(d: Path, bank: str = "auto", truth: Path | None = None, test: Path | None = None,
              keep_ext_ref: bool = False, ext: dict[str, Path] | None = None, keyfn=None, n_jobs: int = 4) -> Bank:
    d = Path(d)
    base = next((f for f in BASE_FILES if (d / f).is_file()), None)
    if base is None:
        raise FileNotFoundError(f"no base list file in {d} ({BASE_FILES})")
    lists = ew.read_lists(d / base)
    raw = ew.read_first(d / base)
    bank = pick_bank(set(lists), d.name, bank)
    truth_p = Path(truth) if truth else BANK_DIRS[bank] / "bank_truth.parquet"
    test_p = Path(test) if test else BANK_DIRS[bank] / "bank_test.parquet"
    tdf = pd.read_parquet(truth_p)
    notes = []
    if "ext_knowledge_ext_ref" in tdf.columns and not keep_ext_ref:
        n0 = len(tdf)
        tdf = tdf[~tdf["ext_knowledge_ext_ref"].fillna(False).astype(bool)]
        notes.append(f"dropped {n0 - len(tdf)} truths with linked external reference spectra (ext_knowledge_ext_ref)")
    truth_map = dict(zip(tdf.molecule_id.astype(str), tdf.smiles))
    missing = sorted(set(truth_map) - set(lists))
    if missing:
        raise ValueError(f"{len(missing)} truth ids missing from {base} (wrong bank? {missing[:3]})")
    layers = {}
    for p in sorted(list(d.glob("submission_pre_*.csv")) + list(d.glob("submission_before_*.csv"))
                    + list(d.glob("bank_lists_*.csv")) + [d / "submission.csv"]):
        if p.name != base and p.is_file():
            layers[p.name] = ew.read_lists(p)
    top25 = {}
    if (d / "w4_lists.json").is_file():
        top25 = {str(m): list(v) for m, v in json.loads((d / "w4_lists.json").read_text()).get("top25", {}).items()}
    pool: dict[str, set[str]] = {}
    ev_p = d / "frozen_candidate_evidence.parquet"
    if ev_p.is_file():
        cols = pd.read_parquet(ev_p).columns
        if "metric_key" in cols:
            ev = pd.read_parquet(ev_p, columns=["molecule_id", "metric_key"])
            for m, k in zip(ev.molecule_id.astype(str), ev.metric_key):
                if isinstance(k, str) and k:
                    pool.setdefault(m, set()).add(k)
    smi = ([s for L in lists.values() for s in L] + [s for v in layers.values() for L in v.values() for s in L]
           + [s for L in top25.values() for s in L] + list(truth_map.values()))
    key = _keys(smi, keyfn, n_jobs)
    ik = dict(zip(tdf.molecule_id.astype(str), tdf.ik14))
    tkey = {m: (ik.get(m) or key.get(s)) for m, s in truth_map.items()}
    form = ea.formulas(sorted({s for L in lists.values() for s in L}))
    lm_frozen = ew.library_max(d) if ev_p.is_file() else {}
    lm = ea.lib_max(d) if ev_p.is_file() else {}
    bd_lm = (bank_dump(d).get("library_max") or {})
    if isinstance(bd_lm.get("max_e160"), dict) and bd_lm["max_e160"]:
        lm = {str(k): float(v) for k, v in bd_lm["max_e160"].items() if v is not None}
        notes.append("library_max as e160 uses it (frozen evidence max LIB_MAX) from bank_dump.json")
    if not lm_frozen and isinstance(bd_lm.get("frozen_evidence"), dict):
        lm_frozen = {str(k): float(v) for k, v in bd_lm["frozen_evidence"].items() if v is not None}
    weak_dump = read_weak_dump(d)
    weak_calc = ew.weak_group(d, test_p, lm_frozen, raw, LIB_TAU)
    if weak_dump is not None:
        notes.append(f"weak flags from the kernel dump ({len(weak_dump)}); recomputed {len(weak_calc)}, "
                     f"agree on {len(set(lists)) - len(weak_dump ^ weak_calc)} of {len(lists)} lists")
    weak = weak_dump if weak_dump is not None else weak_calc
    if (d / "w4_scores.json").is_file() and (d / "w4_icegl.json").is_file():
        scores = ew.load_scores(d, [])
    elif (d / "bank_e160_state.json").is_file():
        st_ = json.loads((d / "bank_e160_state.json").read_text()).get("scorers") or {}
        scores = {str(nm): {str(m): x for m, x in (v or {}).items() if isinstance(x, dict)} for nm, v in st_.items()}
        notes.append("scores from bank_e160_state.json (w4_*.json missing)")
    else:
        raise FileNotFoundError(f"no scorer dump in {d}")
    ice, gl = scores.get("ice") or {}, scores.get("gl") or {}
    blind = {m for m in lists if not any(v is not None for v in (ice.get(m) or {}).values())
             and not any(v is not None for v in (gl.get(m) or {}).values())}
    tst = pd.read_parquet(test_p, columns=["molecule_id", "ionization_mode"])
    all_pos = (tst.assign(p=tst.ionization_mode.astype(str).str.lower().str.startswith("pos"))
               .groupby("molecule_id").p.all().to_dict())
    e160 = {}
    for p in sorted(d.glob("e160_*_audit.json")):
        e160 = json.loads(p.read_text())
    B = Bank(d=d, bank=bank, truth_path=truth_p, test_path=test_p, base_file=base, lists=lists, raw=raw,
             mids=sorted(truth_map), truth=truth_map, tkey=tkey, key=key, form=form, scores=scores, lm=lm,
             lm_frozen=lm_frozen, weak=weak, blind=blind, all_pos={str(k): bool(v) for k, v in all_pos.items()},
             e160=e160, layers=layers, top25=top25, pool=pool)
    for name, p in (ext or {}).items():
        B.ext[name] = load_ext(p, keyfn, n_jobs)
    if "np_score" in tdf.columns:
        nps = pd.Series(pd.to_numeric(tdf.np_score, errors="coerce").values, index=tdf.molecule_id.astype(str)).dropna()
        if len(nps):
            thr = float(nps.quantile(0.75))
            B.npq = {m for m, v in nps.items() if v >= thr}
            notes.append(f"npq split: top quarter by NP_Score (>= {thr:.2f}, n {len(B.npq)}; median of all "
                         f"{float(nps.median()):.2f}, of npq {float(nps[nps >= thr].median()):.2f})")
    B.info["notes"] = notes
    B.info["dumps"] = dump_summary(d)
    B.info["stages"] = stage_times(d)
    return B


def load_ext(path: Path, keyfn=None, n_jobs: int = 4) -> dict[str, dict[str, float]]:
    """External scorer parquet -> {mid: {metric key: score}}. Columns: molecule_id, a key column (mkey, metric_key,
    ik14, inchikey14 or key; else smiles, keyed here) and score. Duplicate keys keep the highest score."""
    df = pd.read_parquet(path)
    kcol = next((c for c in ("mkey", "metric_key", "ik14", "inchikey14", "key") if c in df.columns), None)
    if kcol is None:
        if "smiles" not in df.columns:
            raise ValueError(f"{path}: needs a key column or smiles")
        km = _keys(df["smiles"].astype(str).tolist(), keyfn, n_jobs)
        df = df.assign(_k=[km.get(s) for s in df["smiles"].astype(str)])
        kcol = "_k"
    if "score" not in df.columns:
        raise ValueError(f"{path}: no score column ({list(df.columns)})")
    out: dict[str, dict[str, float]] = {}
    for m, k, s in zip(df["molecule_id"].astype(str), df[kcol], df["score"]):
        x = _num(s)
        if not isinstance(k, str) or not k or not math.isfinite(x):
            continue
        k = k[:14]
        dm = out.setdefault(m, {})
        dm[k] = max(dm.get(k, -math.inf), x)
    return out


def stage_times(d: Path) -> list[list]:
    """Per-cell wall times from bank_stage_times.json (the kernel's IPython timer: [cell label, None, seconds]), else
    the fork's stage lines in the fetched log text ('<mark> 11.4 min  Engine 2 ... 627 s': [stage, end minute,
    seconds]) plus the 'elapsed_s' / 'seconds' of our tagged cell lines ([e160...], [nlc], [rrf], ...)."""
    import re
    p = d / "bank_stage_times.json"
    if p.is_file():
        try:
            return [[f"cell {e.get('n')}: {e.get('label', '')[:70]}", None, float(e.get("s") or 0.0)]
                    for e in json.loads(p.read_text()) if isinstance(e, dict)]
        except (ValueError, TypeError):
            pass
    out = []
    pat = re.compile(r"^\s*\S\s+([0-9.]+) min\s+(.+?)\s+([0-9.]+) s\s*$")
    tag = re.compile(r"^\[([a-z0-9_]+)\][^{]*(\{.*\})\s*$")
    for p in sorted(d.glob("*.log.txt")):
        for line in p.read_text(errors="replace").splitlines():
            m = pat.match(line)
            if m:
                out.append([m.group(2).strip(), float(m.group(1)), float(m.group(3))])
                continue
            m = tag.match(line)
            if m:
                try:
                    j = json.loads(m.group(2))
                except ValueError:
                    continue
                if isinstance(j, dict) and ("elapsed_s" in j or "seconds" in j):
                    out.append([f"[{m.group(1)}]", None, float(j.get("elapsed_s", j.get("seconds")) or 0.0)])
    return out


def dump_summary(d: Path) -> dict:
    """The extra kernel dumps (ICE/GL coverage, stage times, ...): small w4_*.json files other than the score and
    list files, verbatim; the names of the rest."""
    out = {}
    for p in sorted(d.glob("w4_*.json")):
        if p.name in ("w4_scores.json", "w4_icegl.json", "w4_lists.json", "w4_weak.json"):
            continue
        out[p.name] = json.loads(p.read_text()) if p.stat().st_size < 100_000 else f"{p.stat().st_size} bytes"
    return out


# --------------------------------------------------------------------------------------------------------------
# metrics
# --------------------------------------------------------------------------------------------------------------

def rr(B: Bank, L: list[str], m: str) -> float:
    return ew.rr_of([B.key.get(s) for s in L[:25]], B.tkey[m])


def _k1(B: Bank, L: list[str]):
    return (B.key.get(L[0]) or L[0]) if L else None


def boot_ci(diffs: np.ndarray, n: int = 5000, seed: int = 0, lo: float = 5.0, hi: float = 95.0) -> tuple[float, float]:
    if len(diffs) == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    means = diffs[rng.integers(0, len(diffs), size=(n, len(diffs)))].mean(axis=1)
    return (float(np.percentile(means, lo)), float(np.percentile(means, hi)))


def wilson(k: int, n: int, z: float = Z90) -> tuple[float, float]:
    return ea.wilson(k, n, z)


def judge(B: Bank, new: dict[str, list[str]], n_boot: int = 5000) -> dict:
    """Per split: n, base / arm MRR, delta + paired bootstrap 90% CI, changed lists, rank-1 changes, truths gained /
    lost at rank 1, precision (gained / (gained + lost)) with a Wilson 90% interval, improved / worsened."""
    base_rr = B.cache.setdefault("base_rr", {m: rr(B, B.lists[m], m) for m in B.mids})
    out = {}
    per = {}
    for m in B.mids:
        L0, L1 = B.lists[m], new.get(m, B.lists[m])
        r1 = rr(B, L1, m)
        per[m] = (r1, L1 != L0, _k1(B, L1) != _k1(B, L0), r1 == 1.0 and base_rr[m] < 1.0, base_rr[m] == 1.0 and r1 < 1.0)
    for s in SPLITS:
        ms = [m for m in B.mids if B.in_split(m, s)]
        if not ms:
            out[s] = {"n": 0}
            continue
        diffs = np.array([per[m][0] - base_rr[m] for m in ms])
        g = sum(per[m][3] for m in ms)
        lo_ = sum(per[m][4] for m in ms)
        out[s] = {"n": len(ms), "base_mrr": round(float(np.mean([base_rr[m] for m in ms])), 5),
                  "mrr": round(float(np.mean([per[m][0] for m in ms])), 5), "delta": round(float(diffs.mean()), 5),
                  "ci90": [round(x, 5) for x in boot_ci(diffs, n_boot)],
                  "changed": int(sum(per[m][1] for m in ms)), "r1_changed": int(sum(per[m][2] for m in ms)),
                  "gained": int(g), "lost": int(lo_), "precision": round(g / (g + lo_), 3) if g + lo_ else None,
                  "precision_ci90": list(wilson(g, g + lo_)), "improved": int((diffs > 1e-12).sum()),
                  "worsened": int((diffs < -1e-12).sum())}
    return out


def verdict(r: dict) -> str:
    if not r.get("n"):
        return "-"
    lo, hi = r["ci90"]
    if r["delta"] >= GATE_DELTA and lo > 0:
        return "GATE"
    if hi < 0:
        return "KILL"
    if r["delta"] < 0:
        return "neg"
    if r["changed"] == 0:
        return "inert"
    return "flat"


def recall(B: Bank) -> dict:
    """Share of truths per split: in the final 25, at rank 1 (fork MRR too), in the pre-overlay lists (top 25 / any
    length), in the top 25 the scorers saw (w4_lists.json), in the frozen candidate pool, in any layer file."""
    po = B.layers.get("submission_pre_overlay.csv", {})

    def has(L, m, k=None):
        t = B.tkey[m]
        return t is not None and any(B.key.get(s) == t for s in (L if k is None else L[:k]))

    out = {}
    for s in SPLITS:
        ms = [m for m in B.mids if B.in_split(m, s)]
        n = max(1, len(ms))
        r = {"n": len(ms),
             "final_mrr": round(sum(rr(B, B.lists[m], m) for m in ms) / n, 4),
             "final_r1": round(sum(rr(B, B.lists[m], m) == 1.0 for m in ms) / n, 4),
             "final_25": round(sum(has(B.lists[m], m, 25) for m in ms) / n, 4)}
        if po:
            r["pre_overlay_25"] = round(sum(has(po.get(m, []), m, 25) for m in ms) / n, 4)
            r["pre_overlay_any"] = round(sum(has(po.get(m, []), m) for m in ms) / n, 4)
        if B.top25:
            r["scorers_top25"] = round(sum(has(B.top25.get(m, []), m) for m in ms) / n, 4)
        if B.pool:
            r["frozen_pool"] = round(sum(B.tkey[m] in B.pool.get(m, set()) for m in ms) / n, 4)
        if B.layers:
            r["any_layer"] = round(sum(has(B.lists[m], m) or any(has(v.get(m, []), m) for v in B.layers.values())
                                       or B.tkey[m] in B.pool.get(m, set()) for m in ms) / n, 4)
        out[s] = r
    lay = {}
    for name, v in sorted(B.layers.items()):
        n = max(1, len(B.mids))
        lay[name] = {"lists": sum(m in v for m in B.mids),
                     "mrr": round(sum(rr(B, v.get(m, []), m) for m in B.mids) / n, 4),
                     "r1": round(sum(rr(B, v.get(m, []), m) == 1.0 for m in B.mids) / n, 4),
                     "in_25": round(sum(has(v.get(m, []), m, 25) for m in B.mids) / n, 4)}
    return {"splits": out, "layers": lay}


# --------------------------------------------------------------------------------------------------------------
# steps: (bank, lists) -> new lists; pure (inputs untouched), every list of the base file
# --------------------------------------------------------------------------------------------------------------

def _scaled(B: Bank, cap: int) -> int:
    return max(1, round(cap * len(B.lists) / BOARD_LISTS))


def step_nlc(B: Bank, lists: dict, note: dict) -> dict:
    """scripts/nlc_cell.py as the scoring rerun runs it: lists with frozen library_max < NLC_LM_CAP and >= 2 entries,
    same-formula groups re-sorted by z(1/rank) + NLC_LAMBDA z(NLC), rank 1 locked."""
    N = cell("nlc")
    if "nlc_views" not in B.cache:
        B.cache["nlc_views"] = N._nlc_raw_views(pd.read_parquet(B.test_path))
    raw = B.cache["nlc_views"]
    cap, lam = float(N.NLC_DEFAULTS["NLC_LM_CAP"]), float(N.NLC_DEFAULTS["NLC_LAMBDA"])
    fc = B.cache.setdefault("nlc_form", {})
    sc_cache = B.cache.setdefault("nlc_scores", {})
    out, active = dict(lists), 0
    for m, L in lists.items():
        v = B.lm_frozen.get(m)
        if v is None or not v < cap or len(L) < 2:
            continue
        active += 1
        if m not in sc_cache:
            views, _, _ = N._nlc_build_positive_views(raw.get(m, []), allow_proxy=True)
            sc_cache[m] = (views, {})
        views, per = sc_cache[m]
        sc = []
        for s in L:
            if s not in per:
                per[s] = N._nlc_score_candidate(s, views)
            sc.append(per[s])
        out[m], _ = N._nlc_rerank_full_groups(L, [N._nlc_formula(s, fc) for s in L], sc, lam=lam)
    note["nlc_active"] = active
    return out


def step_wtr(B: Bank, lists: dict, note: dict, w: float | None = None) -> dict:
    """scripts/wtr_cell.py: weak lists (frozen library_max < 0.825, 3-25 entries), same-formula blocks re-sorted by
    1/(K + block rank) + W * family RRF, rank 1 locked."""
    W = cell("wtr")
    k = float(W.WTR_DEFAULTS["WTR_K"])
    w = float(W.WTR_DEFAULTS["WTR_W"]) if w is None else float(w)
    fams = tuple(W.WTR_DEFAULTS["WTR_FAMILIES"])
    fc = B.cache.setdefault("wtr_form", {})
    out, n = dict(lists), 0
    for m, L in lists.items():
        if m not in B.weak or B.lm_frozen.get(m, 0.0) >= LIB_TAU or not 3 <= len(L) <= 25:
            continue
        n += 1
        out[m], _ = W._wtr_list(L, W._wtr_formulas(L, fc), m, B.scores, fams, k, w)
    note["wtr_eligible"] = n
    return out


def step_swap(B: Bank, lists: dict, note: dict, arms: str = "a", cap: int = 15) -> dict:
    """sanpier's neural rank-1 swap: for each arm (a: ICE-blind lists, b: ICE-covered), the cell's own _c2_neural
    (library guard 0.825, e160 member scores), the top ``cap`` (per 400 lists) by margin; the challenger goes to rank 1,
    the old leader to rank 2. Arms a and b have disjoint domains; 'ab' writes both."""
    ns, how = swap_cell()
    note["swap_impl"] = how
    st_e160 = B.e160.get("status")
    if st_e160 not in (None, "applied"):
        note["swap_skipped"] = f"e160 status {st_e160!r}: the cell keeps every list"
        return dict(lists)
    capn = _scaled(B, cap)
    S = {"_v10_out": B.scores.get("v10") or {}, "_v9_out": B.scores.get("v9") or {}, "_cp_out": B.scores.get("cp") or {},
         "_v11_out": B.scores.get("v11") or {}, "_ice_out": B.scores.get("ice") or {}, "_gl_out": B.scores.get("gl") or {}}
    out = dict(lists)
    picks = []
    for arm in arms:
        if ns is not None:
            if "swap_chem" not in B.cache:
                B.cache["swap_chem"] = ns["_c2_chem"]()
            formula, keyf = B.cache["swap_chem"]
            e, st = ns["_c2_neural"](arm, lists, S, B.lm, LIB_TAU, formula, keyf, float("inf"))
            st = dict(st)
        else:
            e, st = ea.sanpier_arm(arm, lists, B.scores, B.lm, B.form, B.key)
        note[f"swap_{arm}"] = dict(st, eligible=len(e), fired=min(len(e), capn), cap=capn)
        picks += e[:capn]
    for e in picks:
        L = out[e["mid"]]
        assert L and L[0] == e["lead"] and e["chal"] in L[1:], e
        out[e["mid"]] = [e["chal"], e["lead"]] + [t for t in L[1:] if t != e["chal"]]
    return out


def step_arb(B: Bank, lists: dict, note: dict, k: int = 5, ceil: float = 0.50, scope: str = "ice_covered",
             cap: int | None = 15, fam: bool = False) -> dict:
    """scripts/arbiter_cell.py: swap ranks 1 and 2 when >= min(k, n) of the n scorers scoring both prefer rank 2
    (n >= 4), library_max < ceil; scope ice_covered skips the ICE-blind lists; lists whose leader an earlier step
    changed (the swap) are never touched; the top ``cap`` (per 400 lists) by vote share, then mean z gap."""
    A = cell("arbiter")
    cfg = dict(A.ARB_DEFAULTS, ARB_K=k, ARB_LIB_CEIL=ceil, ARB_SCOPE=scope, ARB_FAM=fam,
               ARB_CAP=None if cap is None else _scaled(B, cap))
    rows = [(m, ";".join(L)) for m, L in lists.items()]
    skip = set(B.blind) if scope == "ice_covered" else set()
    skip |= {m for m, L in lists.items() if L and B.lists.get(m) and L[0] != B.lists[m][0]}
    try:
        picks, st = A._arb_select(rows, B.scores, B.lm, cfg, skip, lib_gates=True)
        fire = {e["mid"] for e in picks}
        after = A._arb_rewrite(rows, fire)
        A._arb_check(rows, after, fire)
    except A._ARBFail as e:
        note["arb_failed_closed"] = str(e)
        return dict(lists)
    note["arb"] = dict(st, fired=len(fire), cap=cfg["ARB_CAP"])
    out = dict(lists)
    for m, x in after:
        if m in fire:
            out[m] = x.split(";")
    return out


def step_rrf(B: Bank, lists: dict, note: dict, mode: str = "w4a", k: float = 10.0, w: float = 1.0) -> dict:
    """scripts/rrf_cell.py _rrf_list with the cell's rank-1 policy per group (lib lists never touched)."""
    R = cell("rrf")
    pol = R._RRF_POLICY[mode]
    fams = tuple(R.RRF_DEFAULTS["RRF_FAMILIES"])
    gate_pos = tuple(R.RRF_DEFAULTS["RRF_GATE_POS"])
    out, cnt = dict(lists), collections.Counter()
    for m, L in lists.items():
        p = pol.get(B.group(m))
        if p is None or not 2 <= len(L) <= 25:
            continue
        out[m], info = R._rrf_list(L, m, B.scores, fams, k, w, p, gate_pos)
        cnt["eligible"] += 1
        cnt["gate"] += bool(info["gate"])
    note["rrf"] = dict(cnt)
    return out


def step_ext(B: Bank, lists: dict, note: dict, name: str, w: float = 1.0, lock: bool = False, scope: str = "nonlib",
             k: float = 10.0) -> dict:
    """External scorer RRF: s_i = 1/(K + base position) + w / (K + rank of the candidate by the scorer), candidates
    without a score at the median rank; the rrf cell's own ranking code (one family = the scorer). Rank 1 free or
    locked; scope nonlib (library_max < 0.825) or all; lists with < 2 scored candidates kept."""
    R = cell("rrf")
    E = B.ext[name]
    out, cnt = dict(lists), collections.Counter()
    for m, L in lists.items():
        if scope == "nonlib" and B.lm.get(m, 0.0) >= LIB_TAU or not 2 <= len(L) <= 25:
            continue
        dm = E.get(m) or {}
        d = {s: dm.get(B.key.get(s) or "") for s in L}
        out[m], info = R._rrf_list(L, m, {name: {m: d}}, ((name, (name,)),), k, w, "lock" if lock else "free")
        cnt["active"] += info["active"] > 0
    note["ext"] = dict(cnt, scored_molecules=len(E))
    return out


# --------------------------------------------------------------------------------------------------------------
# learned reranker (cross-validated on the bank)
# --------------------------------------------------------------------------------------------------------------

LTR_FOLDS = 5
LGB_PARAMS = {"objective": "lambdarank", "metric": "map", "eval_at": [25], "lambdarank_truncation_level": 25,
              "num_leaves": 7, "max_depth": 3, "min_data_in_leaf": 20, "learning_rate": 0.05, "feature_fraction": 0.8,
              "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "max_bin": 63, "verbose": -1,
              "num_threads": 2, "deterministic": True, "force_row_wise": True, "seed": 0}
LGB_ROUNDS = 150
PLR_C = 0.1
LTR_LIST_FEATS = ("pos", "inv_pos", "is_leader", "same_formula_leader", "n_same_formula", "lib_max", "weak",
                  "ice_blind", "all_pos", "n_list")


def ltr_frame(B: Bank) -> dict:
    """One row per (truth molecule, candidate of its final list). Per scorer (the six fork scorers, then the external
    ones): raw value, within-list z, rank among the scored (1 = best), z gap to the leader, missing flag; plus the
    list features. Label 1 where the candidate's metric key is the truth's."""
    if "ltr_frame" in B.cache:
        return B.cache["ltr_frame"]
    R = cell("rrf")
    names = list(SCORERS) + [f"ext_{n}" for n in sorted(B.ext)]
    feats = list(LTR_LIST_FEATS) + [f"{s}_{x}" for s in names for x in ("raw", "z", "rank", "dlead", "miss")]
    X, y, mid_of, pos_of = [], [], [], []
    for m in B.mids:
        L = B.lists[m]
        n = len(L)
        if n == 0:
            continue
        f0 = B.form.get(L[0])
        fc = collections.Counter(B.form.get(s) for s in L)
        cols = []
        for s_name in names:
            if s_name.startswith("ext_"):
                dm = B.ext[s_name[4:]].get(m) or {}
                d = {s: dm.get(B.key.get(s) or "") for s in L}
            else:
                d = (B.scores.get(s_name) or {}).get(m) or {}
            raw = [_num(d.get(s)) for s in L]
            z = [math.nan if v is None else v for v in R._rrf_zscores(L, d)]
            ok = sorted((i for i in range(n) if math.isfinite(raw[i])), key=lambda i: (-raw[i], i))
            rk = [math.nan] * n
            for r_, i in enumerate(ok, 1):
                rk[i] = float(r_)
            dl = [z[i] - z[0] if math.isfinite(z[i]) and math.isfinite(z[0]) else math.nan for i in range(n)]
            cols.append((raw, z, rk, dl, [float(not math.isfinite(v)) for v in raw]))
        for i, s in enumerate(L):
            row = [i + 1, 1.0 / (i + 1), float(i == 0), float(f0 is not None and B.form.get(s) == f0),
                   float(fc[B.form.get(s)]) if B.form.get(s) is not None else 1.0, B.lm.get(m, 0.0),
                   float(m in B.weak), float(m in B.blind), float(B.all_pos.get(m, False)), float(n)]
            for raw, z, rk, dl, miss in cols:
                row += [raw[i], z[i], rk[i], dl[i], miss[i]]
            X.append(row)
            y.append(int(B.tkey[m] is not None and B.key.get(s) == B.tkey[m]))
            mid_of.append(m)
            pos_of.append(i)
    F = {"X": np.asarray(X, dtype=np.float64), "y": np.asarray(y, dtype=np.int32), "mid": np.asarray(mid_of),
         "pos": np.asarray(pos_of), "features": feats}
    B.cache["ltr_frame"] = F
    return F


def _folds(mids: list[str], repeat: int) -> dict[str, int]:
    order = sorted(mids, key=lambda m: hashlib.sha1(f"bankall|{repeat}|{m}".encode()).hexdigest())
    return {m: i % LTR_FOLDS for i, m in enumerate(order)}


def _groups(mid_arr: np.ndarray) -> list[int]:
    out, last = [], None
    for m in mid_arr:
        if m != last:
            out.append(0)
            last = m
        out[-1] += 1
    return out


def fit_lgb(X, y, mid_arr, rounds: int = LGB_ROUNDS):
    import lightgbm as lgb
    ds = lgb.Dataset(X, y, group=_groups(mid_arr), free_raw_data=False)
    return lgb.train(LGB_PARAMS, ds, num_boost_round=rounds)


def fit_plr(X, y, mid_arr) -> dict:
    """Pairwise logistic regression: (truth - other) feature differences within a list, standardised; no intercept."""
    from sklearn.linear_model import LogisticRegression
    mu = np.nanmean(X, axis=0)
    sd = np.nanstd(X, axis=0)
    mu = np.where(np.isfinite(mu), mu, 0.0)
    sd = np.where(np.isfinite(sd) & (sd > 1e-9), sd, 1.0)
    Z = np.nan_to_num((X - mu) / sd, nan=0.0)
    D = []
    start = 0
    for g in _groups(mid_arr):
        idx = np.arange(start, start + g)
        start += g
        P, N = idx[y[idx] == 1], idx[y[idx] == 0]
        for p in P:
            D.append(Z[p] - Z[N])
    D = np.vstack(D) if D else np.zeros((0, X.shape[1]))
    Xp = np.vstack([D, -D])
    yp = np.r_[np.ones(len(D)), np.zeros(len(D))]
    clf = LogisticRegression(C=PLR_C, fit_intercept=False, max_iter=5000)
    clf.fit(Xp, yp)
    return {"mu": mu.tolist(), "sd": sd.tolist(), "coef": clf.coef_[0].tolist()}


def predict(model, kind: str, X: np.ndarray) -> np.ndarray:
    if kind == "lgbm":
        return model.predict(X)
    Z = np.nan_to_num((X - np.asarray(model["mu"])) / np.asarray(model["sd"]), nan=0.0)
    return Z @ np.asarray(model["coef"])


def _trainable(F: dict, sel: np.ndarray) -> np.ndarray:
    """Rows of lists (within sel) holding the truth and >= 2 candidates."""
    ok = set()
    for m in np.unique(F["mid"][sel]):
        r = (F["mid"] == m)
        if F["y"][r].sum() > 0 and r.sum() >= 2:
            ok.add(m)
    return sel & np.isin(F["mid"], list(ok))


def ltr_cv_scores(B: Bank, kind: str, repeat: int = 0) -> np.ndarray:
    """Out-of-fold scores for every row of the frame (5 folds by molecule)."""
    ck = ("ltr_pred", kind, repeat)
    if ck in B.cache:
        return B.cache[ck]
    F = ltr_frame(B)
    fold = _folds(B.mids, repeat)
    fr = np.array([fold[m] for m in F["mid"]])
    pred = np.full(len(F["y"]), np.nan)
    for f in range(LTR_FOLDS):
        te = fr == f
        tr = _trainable(F, fr != f)
        if not te.any() or not tr.any():
            continue
        if kind == "lgbm":
            model = fit_lgb(F["X"][tr], F["y"][tr], F["mid"][tr])
        else:
            model = fit_plr(F["X"][tr], F["y"][tr], F["mid"][tr])
        pred[te] = predict(model, kind, F["X"][te])
    B.cache[ck] = pred
    return pred


def ltr_lists(B: Bank, pred: np.ndarray, lock: bool, scope: str) -> dict:
    F = ltr_frame(B)
    out = dict(B.lists)
    by: dict[str, list] = collections.defaultdict(list)
    for p, m, i in zip(pred, F["mid"], F["pos"]):
        by[m].append((i, p))
    for m, rows in by.items():
        if scope == "nonlib" and B.lm.get(m, 0.0) >= LIB_TAU:
            continue
        L = B.lists[m]
        if len(L) < 2 or not all(np.isfinite(p) for _, p in rows):
            continue
        sc = {i: p for i, p in rows}
        idx = range(1, len(L)) if lock else range(len(L))
        order = sorted(idx, key=lambda i: (-sc[i], i))
        out[m] = [L[i] for i in ([0] + order if lock else order)]
    return out


def step_ltr(B: Bank, lists: dict, note: dict, kind: str = "lgbm", lock: bool = False, scope: str = "all",
             repeats: int = 3, n_boot: int = 2000) -> dict:
    """Learned reranker on the fork's final lists (its base: ``lists`` must be the fork's), out-of-fold scores of
    5-fold CV by molecule; repeat 0 gives the lists, every repeat's MRR delta is noted (fold-assignment noise)."""
    if lists is not B.lists and lists != B.lists:
        raise ValueError("ltr arms rerank the fork's final lists only")
    t0 = time.time()
    out = ltr_lists(B, ltr_cv_scores(B, kind, 0), lock, scope)
    base_rr = {m: rr(B, B.lists[m], m) for m in B.mids}
    deltas = []
    for r in range(repeats):
        o = out if r == 0 else ltr_lists(B, ltr_cv_scores(B, kind, r), lock, scope)
        deltas.append(round(float(np.mean([rr(B, o[m], m) - base_rr[m] for m in B.mids])), 5))
    F = ltr_frame(B)
    note["ltr"] = {"kind": kind, "lock": lock, "scope": scope, "folds": LTR_FOLDS, "rows": int(len(F["y"])),
                   "lists_with_truth": int(len({m for m, y in zip(F["mid"], F["y"]) if y})),
                   "features": len(F["features"]), "repeat_deltas": deltas, "seconds": round(time.time() - t0, 1)}
    return out


def ltr_save(B: Bank, outdir: Path) -> dict:
    """Full fit on every bank list holding the truth: LightGBM text model and the pairwise logistic json, with the
    feature list (both small enough for a notebook cell / private dataset)."""
    F = ltr_frame(B)
    tr = _trainable(F, np.ones(len(F["y"]), bool))
    outdir.mkdir(parents=True, exist_ok=True)
    info = {"features": F["features"], "scorers": list(SCORERS), "ext": sorted(B.ext), "lgb_params": LGB_PARAMS,
            "lgb_rounds": LGB_ROUNDS, "plr_C": PLR_C, "bank": B.bank, "dir": str(B.d), "rows": int(tr.sum())}
    if not tr.any():
        return info
    gbm = fit_lgb(F["X"][tr], F["y"][tr], F["mid"][tr])
    gbm.save_model(str(outdir / "ltr_lgbm.txt"))
    imp = gbm.feature_importance(importance_type="gain")
    info["lgb_top_gain"] = [[F["features"][i], round(float(imp[i]), 2)] for i in np.argsort(-imp)[:12] if imp[i] > 0]
    plr = fit_plr(F["X"][tr], F["y"][tr], F["mid"][tr])
    (outdir / "ltr_plr.json").write_text(json.dumps(dict(plr, features=F["features"]), indent=0))
    coef = np.asarray(plr["coef"])
    info["plr_top_coef"] = [[F["features"][i], round(float(coef[i]), 3)] for i in np.argsort(-np.abs(coef))[:12]]
    info["bytes"] = {p.name: p.stat().st_size for p in sorted(outdir.glob("ltr_*")) if p.suffix in (".txt", ".json")}
    (outdir / "ltr_info.json").write_text(json.dumps(info, indent=1, default=str))
    return info


def consistency(B: Bank, reg: dict) -> dict:
    """Offline arms against the kernel's own stacked tail: NLC -> bank_lists_nlc.csv, NLC + swap -> bank_lists_final.csv
    (identical lists out of all); the swap's uncapped eligible picks on the post-NLC lists against bank_swap_all.json;
    the kernel's weak group and NLC gate against the recomputed ones."""
    out = {}
    for arm_name, _, fname in KERNEL_LISTS:
        p = B.d / fname
        if not p.is_file() or arm_name not in reg:
            continue
        kern = ew.read_lists(p)
        mine, _ = run_arm(B, reg[arm_name])
        diff = sorted(m for m in kern if kern[m] != mine.get(m))
        out[arm_name] = {"file": fname, "lists": len(kern), "identical": len(kern) - len(diff), "differ": diff[:10]}
    p = B.d / "bank_swap_all.json"
    if p.is_file() and "nlc" in reg:
        ns, how = swap_cell()
        allf = json.loads(p.read_text())
        nlc_lists, _ = run_arm(B, reg["nlc"])
        res = {"impl": how}
        for arm in ("a", "b"):
            kern = {(str(e.get("mid")), e.get("chal")) for e in allf.get(arm) or []}
            if ns is not None:
                if "swap_chem" not in B.cache:
                    B.cache["swap_chem"] = ns["_c2_chem"]()
                formula, keyf = B.cache["swap_chem"]
                S = {f"_{k}_out": B.scores.get(k) or {} for k in SCORERS}
                e, _ = ns["_c2_neural"](arm, nlc_lists, S, B.lm, LIB_TAU, formula, keyf, float("inf"))
            else:
                e, _ = ea.sanpier_arm(arm, nlc_lists, B.scores, B.lm, B.form, B.key)
            mine = {(e_["mid"], e_["chal"]) for e_ in e}
            res[arm] = {"kernel": len(kern), "offline": len(mine), "both": len(kern & mine)}
        out["swap_eligible"] = res
    bd = bank_dump(B.d).get("weak") or {}
    if isinstance(bd.get("weak_group"), list):
        calc = ew.weak_group(B.d, B.test_path, B.lm_frozen, B.raw, LIB_TAU)
        k = {str(m) for m in bd["weak_group"]}
        out["weak_group"] = {"kernel": len(k), "recomputed": len(calc), "both": len(k & calc)}
    if isinstance(bd.get("nlc_weak"), list):
        k = {str(m) for m in bd["nlc_weak"]}
        mine = {m for m, v in B.lm_frozen.items() if v < 0.5}
        out["nlc_gate"] = {"kernel": len(k), "offline": len(mine), "both": len(k & mine)}
    return out


# --------------------------------------------------------------------------------------------------------------
# the registry
# --------------------------------------------------------------------------------------------------------------

Step = Callable[[Bank, dict, dict], dict]


@dataclass
class Arm:
    name: str
    steps: tuple[tuple[str, Step], ...]
    doc: str


def _p(fn, **kw) -> Step:
    return lambda B, L, note: fn(B, L, note, **kw)


def registry(ext_names: list[str] = (), ext_ws: tuple[float, ...] = (0.5, 1.0, 2.0), ltr: bool = True,
             ltr_repeats: int = 3) -> dict[str, Arm]:
    S = {"nlc": ("nlc", step_nlc), "wtr": ("wtr", step_wtr),
         "swap_a15": ("swap_a15", _p(step_swap, arms="a", cap=15)),
         "swap_a25": ("swap_a25", _p(step_swap, arms="a", cap=25)),
         "swap_ab": ("swap_ab", _p(step_swap, arms="ab", cap=15)),
         "arb_k5": ("arb_k5", _p(step_arb)),
         "arb_k5_lm065": ("arb_k5_lm065", _p(step_arb, ceil=0.65)),
         "arb_k5_lm065_nocap": ("arb_k5_lm065_nocap", _p(step_arb, ceil=0.65, cap=None)),
         "w4a": ("w4a", _p(step_rrf, mode="w4a")), "w4b": ("w4b", _p(step_rrf, mode="nonweak"))}
    arms = [
        Arm("nlc", (S["nlc"],), "NLC neutral-loss rerank (frozen lm < 0.50, same-formula groups, rank 1 locked)"),
        Arm("wtr", (S["wtr"],), "WTR weak-tail reorder (weak lists, same-formula blocks, 6 scorers, rank 1 locked)"),
        Arm("nlc+wtr", (S["nlc"], S["wtr"]), "NLC then WTR (the cell order)"),
        Arm("swap_a15", (S["swap_a15"],), "sanpier swap arm a, cap 15 per 400 lists (board arm 'swap')"),
        Arm("swap_a25", (S["swap_a25"],), "sanpier swap arm a, cap 25 per 400"),
        Arm("swap_ab", (S["swap_ab"],), "sanpier swap arms a and b, cap 15 each per 400"),
        Arm("nlc+swap_a15", (S["nlc"], S["swap_a15"]), "NLC then swap arm a cap 15 (board arm 'nlc-swap')"),
        Arm("arb_k5", (S["arb_k5"],), "5-of-6 arbiter, ICE-covered lists, library_max < 0.50, cap 15 per 400"),
        Arm("arb_k5_lm065", (S["arb_k5_lm065"],), "5-of-6 arbiter, ceiling 0.65, cap 15 per 400"),
        Arm("arb_k5_lm065_nocap", (S["arb_k5_lm065_nocap"],), "5-of-6 arbiter, ceiling 0.65, no cap"),
        Arm("swap_a15+arb_k5", (S["swap_a15"], S["arb_k5"]), "swap arm a cap 15, then the arbiter on the rest"),
        Arm("w4a", (S["w4a"],), "W4-a RRF (non-weak non-library lists, rank 1 gated, K 10, W 1)"),
        Arm("w4b", (S["w4b"],), "W4-b RRF (non-weak non-library lists, rank 1 free)"),
    ]
    for n in ext_names:
        for w in ext_ws:
            for lock in (False, True):
                arms.append(Arm(f"ext:{n}@w{w:g}" + ("_lock" if lock else ""),
                                ((f"ext:{n}@w{w:g}{'_lock' if lock else ''}", _p(step_ext, name=n, w=w, lock=lock)),),
                                f"RRF K 10 of base position and {n} (w {w:g}), non-library lists, rank 1 "
                                + ("locked" if lock else "free")))
        arms.append(Arm(f"ext:{n}@w1_all", ((f"ext:{n}@w1_all", _p(step_ext, name=n, w=1.0, scope="all")),),
                        f"RRF K 10 of base position and {n} (w 1), every list incl. library, rank 1 free"))
    if ltr:
        for kind, label in (("lgbm", "LightGBM lambdarank"), ("plr", "pairwise logistic")):
            for lock, scope, sfx in ((False, "all", ""), (True, "all", "_lock"), (False, "nonlib", "_nonlib")):
                nm = f"ltr_{kind}{sfx}"
                arms.append(Arm(nm, ((nm, _p(step_ltr, kind=kind, lock=lock, scope=scope, repeats=ltr_repeats)),),
                                f"learned reranker ({label}, 5-fold CV by molecule), rank 1 "
                                + ("locked" if lock else "free") + (", library lists kept" if scope == "nonlib" else "")))
    return {a.name: a for a in arms}


def run_arm(B: Bank, arm: Arm) -> tuple[dict, dict]:
    """Apply the arm's steps in order (prefixes memoised: nlc is computed once for every arm that starts with it);
    check every list is a permutation of the fork's."""
    memo = B.cache.setdefault("chains", {})
    lists, note, sig = B.lists, {}, ()
    for name, fn in arm.steps:
        sig = sig + (name,)
        if sig in memo:
            lists, n0 = memo[sig]
            note.update(n0)
            continue
        n1: dict = {}
        new = fn(B, lists, n1)
        assert set(new) == set(lists)
        lists = new
        note.update(n1)
        memo[sig] = (lists, n1)
    bad = [m for m in B.lists if collections.Counter(lists[m]) != collections.Counter(B.lists[m])]
    if bad:
        raise AssertionError(f"{arm.name}: {len(bad)} lists are not permutations of the fork's ({bad[:3]})")
    return lists, note


def evaluate(B: Bank, arms: dict[str, Arm], n_boot: int = 5000, log=print) -> dict:
    rep = {"dir": str(B.d), "bank": B.bank, "truth": str(B.truth_path), "test": str(B.test_path),
           "base_file": B.base_file, "n": len(B.mids), "n_lists": len(B.lists),
           "groups": dict(collections.Counter(B.group(m) for m in B.mids)),
           "ice_blind": sum(m in B.blind for m in B.mids), "e160_status": B.e160.get("status"),
           "caveat": CAVEATS.get(B.bank, CAVEATS["v1"]), "swap_impl": swap_cell()[1], "notes": B.info.get("notes", []),
           "dumps": B.info.get("dumps", {}), "stages": B.info.get("stages", [])}
    rep["recall"] = recall(B)
    try:
        rep["consistency"] = consistency(B, registry(ltr=False))
    except Exception as e:  # noqa: BLE001
        rep["consistency"] = {"error": f"{type(e).__name__}: {e}"}
    rep["arms"] = {}
    for name, arm in arms.items():
        t0 = time.time()
        try:
            lists, note = run_arm(B, arm)
            res = {"doc": arm.doc, "splits": judge(B, lists, n_boot), "notes": note}
        except Exception as e:  # noqa: BLE001 - one broken arm must not hide the others
            res = {"doc": arm.doc, "error": f"{type(e).__name__}: {e}"}
        res["seconds"] = round(time.time() - t0, 2)
        rep["arms"][name] = res
        a = res.get("splits", {}).get("all")
        if a:
            log(f"  {name:22s} dMRR {a['delta']:+.4f} [{a['ci90'][0]:+.4f},{a['ci90'][1]:+.4f}] r1 {a['r1_changed']:3d} "
                f"+{a['gained']}/-{a['lost']} ({res['seconds']:.1f} s)")
        else:
            log(f"  {name:22s} ERROR {res.get('error')}")
    return rep


# --------------------------------------------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------------------------------------------

def _f(x, nd=4, sign=False):
    if x is None:
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def render_md(rep: dict) -> str:
    out = []
    g = rep["groups"]
    fk = rep["recall"]["splits"]["all"]
    out.append(f"Bank `{rep['bank']}` run `{Path(rep['dir']).name}`, base `{rep['base_file']}`: {rep['n']} molecules "
               f"(lists {rep['n_lists']}; weak {g.get('weak', 0)}, nonweak {g.get('nonweak', 0)}, lib {g.get('lib', 0)}, "
               f"ICE-blind {rep['ice_blind']}), e160 status {rep['e160_status']!r}. Fork MRR@25 {fk['final_mrr']:.4f}, "
               f"top-1 {fk['final_r1']:.3f}, recall@25 {fk['final_25']:.3f}.")
    for n in rep.get("notes", []):
        out.append(f"- note: {n}")
    out.append("")
    out.append("Candidate recall (share of truths):")
    out.append("")
    cols = ["final_mrr", "final_r1", "final_25", "pre_overlay_25", "pre_overlay_any", "scorers_top25", "frozen_pool",
            "any_layer"]
    cols = [c for c in cols if c in fk]
    out.append("| split | n | " + " | ".join(cols) + " |")
    out.append("|---|---|" + "---|" * len(cols))
    for s, r in rep["recall"]["splits"].items():
        out.append(f"| {s} | {r['n']} | " + " | ".join(_f(r.get(c), 3) for c in cols) + " |")
    if rep["recall"]["layers"]:
        out.append("")
        out.append("Per layer file (all molecules):")
        out.append("")
        out.append("| file | MRR | top-1 | in 25 |")
        out.append("|---|---|---|---|")
        for nm, r in rep["recall"]["layers"].items():
            out.append(f"| {nm} | {r['mrr']:.4f} | {r['r1']:.3f} | {r['in_25']:.3f} |")
    out.append("")
    out.append("Arms against the fork (all molecules; CI = paired bootstrap 90%; precision = gained / (gained + lost), "
               "Wilson 90%; verdict GATE = delta >= +0.005 with CI above 0, KILL = CI below 0):")
    out.append("")
    out.append("| arm | dMRR | 90% CI | MRR | changed | r1 changed | gained | lost | precision | verdict |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for name, r in rep["arms"].items():
        a = (r.get("splits") or {}).get("all")
        if not a:
            out.append(f"| {name} | error: {r.get('error', '')[:80]} | | | | | | | | |")
            continue
        pr = "-" if a["precision"] is None else f"{a['precision']:.2f} [{a['precision_ci90'][0]:.2f}, {a['precision_ci90'][1]:.2f}]"
        out.append(f"| {name} | {a['delta']:+.4f} | [{a['ci90'][0]:+.4f}, {a['ci90'][1]:+.4f}] | {a['mrr']:.4f} | "
                   f"{a['changed']} | {a['r1_changed']} | {a['gained']} | {a['lost']} | {pr} | {verdict(a)} |")
    out.append("")
    out.append("Splits (dMRR over the split's molecules, rank-1 truths +gained/-lost):")
    out.append("")
    sp = [s for s in SPLITS if s != "all"]
    out.append("| arm | " + " | ".join(f"{s} (n {rep['recall']['splits'][s]['n']})" for s in sp) + " |")
    out.append("|---|" + "---|" * len(sp))
    for name, r in rep["arms"].items():
        S = r.get("splits")
        if not S:
            continue
        cells = []
        for s in sp:
            x = S.get(s) or {}
            cells.append("-" if not x.get("n") else f"{x['delta']:+.4f} (+{x['gained']}/-{x['lost']})")
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    ci_sp = [s for s in ("npq", "weak", "nonweak", "lib", "ice_blind") if rep["recall"]["splits"].get(s, {}).get("n")]
    if ci_sp:
        out.append("")
        out.append("Split deltas with paired bootstrap 90% CI and verdict (npq = top quarter by NP_Score):")
        out.append("")
        out.append("| arm | " + " | ".join(f"{s} (n {rep['recall']['splits'][s]['n']})" for s in ci_sp) + " |")
        out.append("|---|" + "---|" * len(ci_sp))
        for name, r in rep["arms"].items():
            S = r.get("splits")
            if not S:
                continue
            cells = []
            for s in ci_sp:
                x = S.get(s) or {}
                cells.append("-" if not x.get("n") else
                             f"{x['delta']:+.4f} [{x['ci90'][0]:+.4f}, {x['ci90'][1]:+.4f}] {verdict(x)}")
            out.append(f"| {name} | " + " | ".join(cells) + " |")
    ltr = {n: r["notes"]["ltr"] for n, r in rep["arms"].items() if (r.get("notes") or {}).get("ltr")}
    if ltr:
        out.append("")
        out.append("Learned reranker, MRR delta per CV repeat (fold assignment): " +
                   "; ".join(f"{n} {v['repeat_deltas']}" for n, v in ltr.items()))
    if rep.get("ltr_model"):
        lm = rep["ltr_model"]
        out.append(f"Full-fit models in `{lm.get('dir_out', '')}` ({lm.get('bytes')}); LightGBM top gain: "
                   + ", ".join(f"{a} {b:g}" for a, b in (lm.get("lgb_top_gain") or [])[:8]))
    sw = {n: {k: v for k, v in r["notes"].items() if k.startswith(("swap_a", "swap_b", "swap_skipped", "arb"))}
          for n, r in rep["arms"].items()
          if r.get("notes") and any(k.startswith(("swap_a", "swap_b", "swap_skipped", "arb")) for k in r["notes"])}
    if sw:
        out.append("")
        out.append(f"Gate statistics (swap: {rep.get('swap_impl')}):")
        out.append("")
        for n, v in sw.items():
            out.append(f"- {n}: {json.dumps(v, default=str)}")
    if rep.get("consistency"):
        out.append("")
        out.append("Offline arms against the kernel's own lists (fidelity): " + json.dumps(rep["consistency"], default=str))
    if rep.get("stages"):
        st = sorted(rep["stages"], key=lambda x: -x[2])
        out.append("")
        out.append(f"Stage times, top 12 of {len(st)} (total {sum(x[2] for x in st) / 3600:.2f} h): " + "; ".join(
            f"{a} {'' if b is None else f'(to {b:g} min) '}{c:.0f} s" for a, b, c in st[:12]))
    out.append("")
    out.append(f"Caveat: {rep['caveat']}")
    # kernel cell labels (stage times) can carry dashes the repo style bans
    return ("\n".join(out) + "\n").replace(chr(0x2014), "-").replace(chr(0x2013), "-")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dir", type=Path, nargs="?")
    ap.add_argument("--bank", choices=("auto", "v1", "np"), default="auto")
    ap.add_argument("--truth", type=Path, default=None)
    ap.add_argument("--test", type=Path, default=None)
    ap.add_argument("--arms", default="*", help="comma-separated fnmatch patterns over the arm names")
    ap.add_argument("--ext", action="append", default=[], help="NAME=PATH: external scorer parquet (molecule_id, "
                    "mkey / metric_key / ik14 / smiles, score); repeatable")
    ap.add_argument("--ext-ws", default="0.5,1,2")
    ap.add_argument("--no-ltr", action="store_true")
    ap.add_argument("--ltr-repeats", type=int, default=3)
    ap.add_argument("--ltr-save", type=Path, default=None, help="full-fit model dir (default DIR/ltr)")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--n-jobs", type=int, default=4)
    ap.add_argument("--keep-ext-ref", action="store_true", help="NP bank: keep the answers with linked external spectra")
    ap.add_argument("--out", type=Path, default=None, help="report json (default DIR/bank_all_eval.json)")
    ap.add_argument("--md", type=Path, default=None, help="also write the markdown tables here")
    ap.add_argument("--list-arms", action="store_true")
    a = ap.parse_args(argv)
    ext = {}
    for e in a.ext:
        n, _, p = e.partition("=")
        if not n or not p:
            ap.error(f"--ext {e!r}: NAME=PATH")
        ext[n] = Path(p)
    ws = tuple(float(x) for x in a.ext_ws.split(",") if x)
    reg = registry(sorted(ext), ws, not a.no_ltr, a.ltr_repeats)
    if a.list_arms:
        for n, arm in reg.items():
            print(f"{n:24s} {arm.doc}")
        return 0
    if a.dir is None:
        ap.error("dir is required")
    pats = [p.strip() for p in a.arms.split(",") if p.strip()]
    sel = {n: arm for n, arm in reg.items() if any(fnmatch.fnmatchcase(n, p) for p in pats)}
    t0 = time.time()
    B = load_bank(a.dir, a.bank, a.truth, a.test, a.keep_ext_ref, ext, n_jobs=a.n_jobs)
    print(f"loaded {a.dir} ({B.bank}, base {B.base_file}, {len(B.mids)} molecules) in {time.time() - t0:.1f} s; "
          f"{len(sel)} arms")
    rep = evaluate(B, sel, a.boot)
    if not a.no_ltr and any(n.startswith("ltr_") for n in sel):
        od = a.ltr_save or (a.dir / "ltr")
        try:
            rep["ltr_model"] = dict(ltr_save(B, od), dir_out=str(od))
        except Exception as e:  # noqa: BLE001
            rep["ltr_model"] = {"error": f"{type(e).__name__}: {e}"}
    rep["seconds"] = round(time.time() - t0, 1)
    out = a.out or (a.dir / "bank_all_eval.json")
    out.write_text(json.dumps(rep, indent=1, default=str) + "\n")
    md = render_md(rep)
    print(md)
    if a.md:
        a.md.write_text(md)
    print(f"wrote {out}" + (f" and {a.md}" if a.md else "") + f" ({rep['seconds']} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
