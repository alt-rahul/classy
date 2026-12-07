"""Class-3 family completion: the 0.527 fork plus our VA candidate in its weak-evidence lists.

Builds a derived notebook from our private fork ``ograhulrajkumar/casmi26-kozykappa-0527-fork``
(byte-identical to kozykappa's public 0.527 notebook, code sha256 b1f4fd08ffe2e0d1): every fork
cell unchanged, ONE code cell appended. The cell

1. finds the fork's weak group exactly as the fork's own STRAT cell does (``_weak_group``:
   positive-only spectra, best library match < 0.825, no external-library rank-1 change; read
   from ``submission_pre_strat.csv``, the file STRAT classified);
2. computes each molecule's neutral mass (median over its spectra of the ten test adducts);
3. reads the compact virtual-analog tier (dataset ``casmi-db-va-compact``: the 2.2M rows of
   ``casmi-db-va`` made by >= 2 seeds) in the window ``VA_WIN_PPM`` and ranks the rows by
   n_seeds, then n_pairs, then log(1 + PubMed count of the preferred seed), then ik14;
4. turns the top row's n_seeds s1 and the runner-up's s2 into p = P(top row correct) with the
   logistic model fitted here (``calibrate``) and applies ``VA_MODE``: 'rank2' / 'rank3' put the
   top row at rank 2 / 3 when p >= VA_T; 'replace' puts it at rank 1 when p >= max(0.5, VA_T1)
   (the fork's rank 1 moves to 2), else at rank 2 when p >= VA_T2; 'control2' (displacement
   control) puts methane at rank 2 on exactly the molecules whose list 'rank2' changes. ik14
   de-duplication against the fork's list, 25 kept. ``VA_E4_P`` (E4-both, off by default) first
   moves the top row to rank 1 when its E5 joint p >= VA_E4_P (weak group; VA-NW group only for
   the fork's own VT / AN2 insert key or no library hit >= VA_E4_NW_LIB);
5. validates the result (same ids and order, 1 to 25 entries, rank 1 unchanged outside
   'replace' decisions) and replaces submission.csv atomically; any exception, a 20-minute
   budget overrun or a failed check keeps the fork's file byte for byte.

The commit run sees 12 visible molecules that all have library matches; with
``VA_COMMIT_EXERCISE`` the commit run treats every molecule with a list as eligible at
threshold 0, so the whole path runs (the scoring rerun never does this).

Commands::

    python scripts/make_va_insert.py calibrate [--n-jobs 3]          # validation, writes calib.json
    python scripts/make_va_insert.py notebook [--mode rank2 --t 0.2]
    python scripts/make_va_insert.py push [--wait --fetch --retry-gpu-s 7200]
    python scripts/make_va_insert.py status | fetch
    python scripts/make_va_insert.py local --work DIR --comp DIR [--va DIR] [--rerun]
    python scripts/make_va_insert.py pull-fork --base e160           # pull only, nothing pushed
    python scripts/make_va_insert.py notebook --base e160 --plain --slug casmi26-e160-fork
    python scripts/make_va_insert.py notebook --base e160 --slug casmi26-e160-va-joint --score joint --t 0.1
    python scripts/make_va_insert.py notebook --score joint --score-config configs/va_score_e5.yaml \
        --min-seeds 1 --nw --e4-p 0.7                                # E4-both on top of VA-NW (E5 p)

``--base`` picks the base notebook (``BASES``): '0527' (default, our fork above) or 'e160' (jnliang's
public 0.526 e160, the parent of 0.527; same cells except the analog TOP_NEIGHBOURS lines).

Kernel ``ograhulrajkumar/casmi26-0527-va-insert`` (private, GPU T4, internet off, the fork's
Docker image and data sources plus ``casmi-db-va-compact``). Never submits.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pprint
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
from make_fork_merge import _code, _git_commit, _src, code_sha  # noqa: E402

from casmi import paths  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "va_insert"
CALIB_DIR = paths.PROCESSED / "va_insert"
FORK_OWNER = "ograhulrajkumar"
FORK_SLUG = "casmi26-kozykappa-0527-fork"
FORK_CODE_SHA = "b1f4fd08ffe2e0d1"     # code cells of kozykappa 0.527 v36 (logs/fork_0527.log)
# Base notebooks (--base): where the source is pulled from, the code sha256 prefix it must have, the cache name
# under dist/kaggle/va_insert/. e160 (jnliang's public 0.526 v2, the parent of 0.527) is pulled from the public
# kernel: its cells 1..39 equal the 0.527 fork's except the two 'ac.TOP_NEIGHBOURS = 12' lines of the analog cell,
# so the STRAT cells (_weak_group, submission_pre_strat.csv), the evidence file and COMMIT_MODE line are the same.
BASES = {
    "0527": {"owner": FORK_OWNER, "slug": FORK_SLUG, "code_sha": FORK_CODE_SHA, "cache": "fork"},
    "e160": {"owner": "jnliang", "slug": "casmi-e160-0524-strat-keep1-6p-h1n1", "code_sha": "b113fd004d2dafd3",
             "cache": "fork_e160"},
}
SLUG = "casmi26-0527-va-insert"
TITLE = "CASMI26 0527 VA insert"
VA_DATASET = "casmi-db-va-compact"
FEATURES = ("log_s1", "d", "log_ratio")

DEFAULT_CFG = {
    "VA_ON": True,
    "VA_MODE": "rank2",            # 'rank2' | 'rank3' | 'replace'
    "VA_T": 0.2,                   # rank2 / rank3: insert when p >= VA_T
    "VA_T1": 0.6,                  # replace: our top row at rank 1 when p >= max(0.5, VA_T1)
    "VA_T2": None,                 # replace: else rank 2 when p >= VA_T2 (None: no fallback)
    "VA_WIN_PPM": (-4.0, 8.0),     # window on (M_query - M_cand) / M_cand, ppm
    "VA_MIN_SEEDS": 2,
    "VA_BUDGET_S": 1200,           # hard time budget of the cell
    "VA_SESSION_END_S": 8.5 * 3600,  # entry guard: skip the whole insert when the notebook has run longer (limit 9 h)
    "VA_COMMIT_EXERCISE": True,    # commit run: every listed molecule eligible at threshold 0
    "VA_DATASET": VA_DATASET,
    "VA_OWNER": FORK_OWNER,
    "VA_CONTROL_SMILES": ("C", "O=C=O", "N#N"),   # control2: never a test answer (test molecules are > 100 Da)
    # E2 joint score (VA_SCORE = 'joint'): casmi.va_score.VAScorer from the code dataset in a child process
    "VA_SCORE": "nseeds",          # 'nseeds' (E1 ordering) | 'joint' (family terms + encoder z inside the window)
    "VA_CODE_DATASET": "casmi-code",
    "VA_SCORE_CONFIG": "configs/va_score.yaml",   # relative to the code dataset
    "VA_ENC_DATASETS": ("casmi-encoder-models", "casmi-enc-e1-model"),
    "VA_ENC_FILE": "encoder_e1_focal_con.pt",
    "VA_JOINT_BUDGET_S": 900,      # child (encode + fingerprints + scores); molecules it misses use the fallback
    "VA_JOINT_FALLBACK": "nseeds",  # joint unavailable for a molecule: 'nseeds' ordering or 'skip' (no insert)
    "VA_FALLBACK_MIN_SEEDS": 2,    # the 'nseeds' ordering and its p use only rows with n_seeds >= this (E1 calibration)
    # va-joint2: stock ICEBERG + GLACIER (the fork's cell-36 runners) re-order the joint top VA_FWD_K rows by
    # w_joint x joint + w_ice x z_ice + w_gl x z_gl (z inside the top K; docs/FABLE_T3_WINDOW_RANK.md B.3, NP-TIMS fit)
    "VA_FWD": False,
    "VA_FWD_K": 10,
    "VA_FWD_W": (1.374, 0.893, 0.687),
    "VA_FWD_BUDGET_S": 1200,       # guard of the whole ICEBERG + GLACIER step; an overrun keeps the joint order
    # notebook-elapsed guards (elapsed from the fork's NB_T0 or the kernel process start, whichever is earlier)
    "VA_FWD_SKIP_AFTER_S": 7.75 * 3600,   # no ICEBERG / GLACIER step when the cell starts later than this
    "VA_FWD_END_S": 8.25 * 3600,          # ... and the step's budget ends by this elapsed time
    "VA_LATE_AFTER_S": 8.0 * 3600,        # later than this at cell start: the v5 path below instead of E5
    "VA_LATE_MIN_SEEDS": 2,               # v5 path: n_seeds >= 2 rows only ...
    "VA_LATE_SCORE_CONFIG": "configs/va_score.yaml",   # ... scored with the v5 (E2) config
    "VA_HARD_END_S": 8.75 * 3600,         # every step stops by this elapsed time (fork file kept on overrun)
    # VA-NW (docs/FABLE_LEVERS_1207C.md 2.4): molecules outside the weak group with library_max < VA_NW_LIB_TAU and a
    # list, any polarity; VA top row v left when already at rank 1-2, else rank 2 when p >= VA_NW_T2, rank 3 when
    # p >= VA_NW_T3 (moved up when the list has it lower), else nothing; rank 1 never changes
    "VA_NW": False,
    "VA_NW_T2": 0.5,
    "VA_NW_T3": 0.10,
    "VA_NW_LIB_TAU": 0.825,
    "VA_NW_CONTROL": False,        # control arm: methane (VA_CONTROL_SMILES) at exactly the non-weak positions VA-NW writes
    "VA_WEAK_EXTRA": 0,            # weak lists: VA rows 2..1+k at the ranks right below the row-1 insert (row 4: k = 2)
    "VA_WEAK": True,               # False: no insert at all in the weak group (VA-NW non-weak branch only)
    "VA_UNIQUE_KEYS": True,        # a VA key is written for one test molecule only (highest p first)
    # E4-both (docs/FABLE_LEVERS_1207C.md row 2): the VA top row to rank 1 (the fork's leader to rank 2) when its joint
    # p >= VA_E4_P under the E5 config (configs/va_score_e5.yaml; other configs, the 'nseeds' fallback and a fused top
    # row other than the joint one: no promotion), in the weak group, and in the VA-NW group only when the key is the
    # fork's own VT / AN2 insert (ranks 1-2 of its final list, absent from submission_before_vt.csv) or the molecule
    # has no library hit >= VA_E4_NW_LIB; None: off (rank 1 never changes outside VA_MODE 'replace')
    "VA_E4_P": None,
    "VA_E4_NW_LIB": 0.5,
}


# ======================================================================================
# 1. calibration on validation (C3h masked world + C2-NP)
# ======================================================================================

def _log():
    from casmi.log import get_logger
    return get_logger("make_va_insert")


def c3h_frame() -> tuple[pd.DataFrame, dict[str, list[int]]]:
    """The 3,250 C3h molecules (NP-TIMS + NP-OTHER) and, per molecule, the seed ids masked in
    C3h (truth keys and every Tanimoto >= 0.75 neighbour, ``c3h_neighbours.parquet``)."""
    V = paths.PROCESSED / "validation"
    r = pd.read_parquet(V / "va_reach_v2.parquet")
    r = r[r["cell"] == "C3h"]
    tr = pd.concat([pd.read_parquet(V / f"truth_{s}.parquet") for s in ("np_tims", "np_other")])
    m = r[["set", "molecule_id", "mkey", "query_mass"]].merge(
        tr[["molecule_id", "mono_mass", "ik14", "ik14_group", "fold"]], on="molecule_id")
    near: dict[str, set] = {}
    nb = pd.read_parquet(V / "c3h_neighbours.parquet")
    for mk, v in zip(nb["mkey"].astype(str), nb["ik14"]):
        if isinstance(v, str) and v:
            near.setdefault(mk, set()).update(v.split(";"))
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "ik14"])
    ik2sid: dict[str, list[int]] = {}
    for s, k in zip(seeds["seed_id"].to_numpy(), seeds["ik14"].to_numpy()):
        ik2sid.setdefault(k, []).append(int(s))
    masked = {}
    for x in m.itertuples(index=False):
        ex = set(str(x.ik14_group).split(";")) | {str(x.ik14)} | near.get(str(x.mkey), set())
        masked[str(x.molecule_id)] = sorted({s for k in ex for s in ik2sid.get(k, ())})
    return m.sort_values("molecule_id", kind="mergesort").reset_index(drop=True), masked


def truth_rows(m: pd.DataFrame, masked: dict[str, list[int]]) -> pd.DataFrame:
    """Per molecule: the truth as a virtual VA row in the C3h world (allowed seeds of the hit
    table rows whose ik14 is the truth's own, seed-rule pairs, preferred seed) and every key that
    counts as correct (truth ik14 group plus tautomers in the hit table by metric key)."""
    V = paths.PROCESSED / "validation"
    hits = pd.read_parquet(V / "va_holdout_hits.parquet")
    sd = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet",
                         columns=["seed_id", "pri", "pubmed_count"])
    pri = dict(zip(sd["seed_id"].astype(int), sd["pri"].astype(int)))
    pub = dict(zip(sd["seed_id"].astype(int), sd["pubmed_count"].astype(float)))
    by_mkey = {k: g for k, g in hits.groupby(hits["mkey"].astype(str))}
    by_ik = {k: g for k, g in hits.groupby(hits["ik14"].astype(str))}
    rows = []
    for x in m.itertuples(index=False):
        grp = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
        parts = ([by_mkey[str(x.mkey)]] if str(x.mkey) in by_mkey else []) + \
            [by_ik[k] for k in sorted(grp) if k in by_ik]
        cand = pd.concat(parts, ignore_index=True) if parts else hits.iloc[:0]
        keys = grp | set(cand["ik14"].astype(str))
        own = cand[cand["ik14"].isin(grp) & ~cand["seed_id"].isin(set(masked[str(x.molecule_id)]))]
        own = own.drop_duplicates(["seed_id", "ik14"])
        pairs: dict[int, set] = {}
        for s, rl in zip(own["seed_id"], own["rules"]):
            pairs.setdefault(int(s), set()).update(str(rl).split(";"))
        best = min(pairs, key=lambda s: (pri.get(s, s), s)) if pairs else -1
        rows.append({"molecule_id": str(x.molecule_id), "v_seeds": len(pairs),
                     "v_pairs": int(sum(len(v) for v in pairs.values())),
                     "v_pubmed": float(pub.get(best, 0.0)) if best >= 0 else 0.0,
                     "keys": ";".join(sorted(keys))})
    return pd.DataFrame(rows)


def _rule_delta_mass() -> np.ndarray:
    from casmi import va
    from casmi.adducts import element_mass
    from casmi.formula import ELEMENTS

    em = np.array([element_mass(e) for e in ELEMENTS])
    return np.array([float(np.dot(np.asarray(r.delta, float), em)) for r in va.va_rules()])


def _products_chunk(task: list[tuple[int, str, list[int]]]) -> list[tuple[int, str, int]]:
    """(seed, ik14, number of rules) for the given rules of each seed (``va.seed_products`` rules
    and filters without the mass range)."""
    from rdkit import Chem, RDLogger, rdBase

    from casmi import generate as gen
    from casmi import va
    from casmi.chem import mol_from_smiles

    RDLogger.DisableLog("rdApp.*")
    rules = va.va_rules()
    out = []
    for sid, smi, codes in task:
        mol = gen.prepare_seed(smi)
        if mol is None or Chem.GetFormalCharge(mol) != 0 or len(Chem.GetMolFrags(mol)) != 1:
            continue
        seed_smi = Chem.MolToSmiles(mol, isomericSmiles=False)
        by: dict[str, set] = {}
        for c in codes:
            for p in gen._products(rules[c], mol, seed_smi):
                by.setdefault(p, set()).add(c)
        best: dict[str, set] = {}
        for p, cs in sorted(by.items()):
            pm = mol_from_smiles(p)
            if pm is None or Chem.GetFormalCharge(pm) != 0:
                continue
            with rdBase.BlockLogs():
                try:
                    k = Chem.MolToInchiKey(pm)[:14]
                except Exception:  # noqa: BLE001
                    k = ""
            if k:
                best.setdefault(k, set()).update(cs)
        out.extend((int(sid), k, len(cs)) for k, cs in sorted(best.items()))
    return out


def masked_products(m: pd.DataFrame, masked: dict[str, list[int]], n_jobs: int, ppm: float = 20.0
                    ) -> pd.DataFrame:
    """Products of the masked seeds by the rules whose mass delta lands within ``ppm`` of the
    truth mass: what each masked seed contributes to the window rows' n_seeds / n_pairs."""
    cache = CALIB_DIR / "masked_products.parquet"
    if cache.is_file():
        return pd.read_parquet(cache)
    from multiprocessing import Pool

    dm = _rule_delta_mass()
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet",
                            columns=["seed_id", "smiles", "mono_mass"])
    smass = dict(zip(seeds["seed_id"].astype(int), seeds["mono_mass"].astype(float)))
    ssmi = dict(zip(seeds["seed_id"].astype(int), seeds["smiles"].astype(str)))
    need: dict[int, set] = {}
    for x in m.itertuples(index=False):
        M = float(x.mono_mass)
        for s in masked[str(x.molecule_id)]:
            codes = np.flatnonzero(np.abs(smass[s] + dm - M) / M * 1e6 <= ppm)
            if len(codes):
                need.setdefault(s, set()).update(int(c) for c in codes)
    items = sorted((s, ssmi[s], sorted(c)) for s, c in need.items())
    chunks = [items[i:i + 200] for i in range(0, len(items), 200)]
    _log().info("masked products: %d seeds, %d seed-rule pairs, %d chunks", len(items),
                sum(len(c) for _, _, c in items), len(chunks))
    with Pool(max(1, n_jobs)) as pool:
        res = [r for part in pool.map(_products_chunk, chunks) for r in part]
    df = pd.DataFrame(res, columns=["seed_id", "ik14", "n_rules"])
    CALIB_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, index=False)
    return df


def windows(m: pd.DataFrame, masked: dict[str, list[int]], prods: pd.DataFrame,
            truth: pd.DataFrame, rng_seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compact-tier rows within +-20 ppm of a simulated timsTOF query mass per molecule, with
    full (C2 world) and masked (C3h world) seed counts.

    Query mass: NP-TIMS molecules keep their measured neutral mass; NP-OTHER molecules (other
    instruments, wider errors) get the truth mass shifted by an NP-TIMS error drawn at random."""
    from casmi import va

    tims = m[m["set"] == "NP-TIMS"]
    err = ((tims["query_mass"] - tims["mono_mass"]) / tims["mono_mass"] * 1e6).to_numpy()
    rng = np.random.default_rng(rng_seed)
    e = np.where(m["set"] == "NP-TIMS", (m["query_mass"] - m["mono_mass"]) / m["mono_mass"] * 1e6,
                 rng.choice(err, len(m)))
    m = m.assign(e_sim=e, q_sim=m["mono_mass"] * (1 + e * 1e-6))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    seeds = tier.seeds()
    lo = (m["q_sim"] / (1 + 20e-6)).to_numpy()
    hi = (m["q_sim"] / (1 - 20e-6)).to_numpy()
    W = tier.windows(lo, hi)
    q = W["_q"].to_numpy()
    W["molecule_id"] = m["molecule_id"].to_numpy()[q]
    W["ppm"] = (m["q_sim"].to_numpy()[q] - W["mono_mass"]) / W["mono_mass"] * 1e6
    by_seed = {s: g for s, g in prods.groupby("seed_id")}
    dn: dict[str, dict] = {}
    for x in m.itertuples(index=False):
        acc: dict[str, list[int]] = {}
        for s in masked[str(x.molecule_id)]:
            g = by_seed.get(s)
            if g is None:
                continue
            for k, nr in zip(g["ik14"], g["n_rules"]):
                a = acc.setdefault(k, [0, 0])
                a[0] += 1
                a[1] += int(nr)
        dn[str(x.molecule_id)] = acc
    ds = np.zeros(len(W), np.int64)
    dp = np.zeros(len(W), np.int64)
    for i, (mid, k) in enumerate(zip(W["molecule_id"].to_numpy(), W["ik14"].to_numpy())):
        a = dn[mid].get(k)
        if a:
            ds[i], dp[i] = a
    W["n_seeds_c3h"] = W["n_seeds"].to_numpy() - ds
    W["n_pairs_c3h"] = W["n_pairs"].to_numpy() - dp
    pubmed = seeds["pubmed_count"][W["seed_id"].to_numpy()].astype(np.float64)
    W["tb"] = np.log1p(np.maximum(pubmed, 0.0))
    keys = {r.molecule_id: set(r.keys.split(";")) for r in truth.itertuples(index=False)}
    W["is_truth"] = [k in keys[mid] for mid, k in zip(W["molecule_id"], W["ik14"])]
    return W.drop(columns=["smiles", "formula"]), m


def _exp_rr(above: int, tie: int, c: int, k: int = 25) -> tuple[float, float, float]:
    """(E[1/rank], P(rank 1), P(rank <= 5)) of the first correct entity when ``above`` entities
    rank strictly higher and it sits in a tie group of ``tie`` with ``c`` correct members."""
    rr = t1 = t5 = 0.0
    for j in range(1, tie - c + 2):
        p = math.comb(tie - j, c - 1) / math.comb(tie, c)
        r = above + j
        rr += p / r if r <= k else 0.0
        t1 += p if r == 1 else 0.0
        t5 += p if r <= 5 else 0.0
    return rr, t1, t5


def evaluate(W: pd.DataFrame, m: pd.DataFrame, truth: pd.DataFrame, world: str, lo: float, hi: float,
             tb: bool = True, min_seeds: int = 2) -> pd.DataFrame:
    """One row per molecule: the ranked window's top features (s1, s2: n_seeds of the first two
    rows) and the truth's expected RR / top-1 / top-5 (exact ties in random order).

    ``world`` 'c3h': masked counts plus the truth as a virtual row; 'c2': full counts, no truth
    row, molecules with a truth tautomer in the window dropped (VA top-1 always wrong there)."""
    w = W[(W["ppm"] >= lo) & (W["ppm"] <= hi)]
    sc, pc = ("n_seeds_c3h", "n_pairs_c3h") if world == "c3h" else ("n_seeds", "n_pairs")
    T = truth.set_index("molecule_id")
    M = m.set_index("molecule_id")
    groups = {k: g for k, g in w.groupby("molecule_id", sort=True)}
    rows = []
    for mid in M.index:
        g = groups.get(mid)
        x, t = M.loc[mid], T.loc[mid]
        s = g[sc].to_numpy() if g is not None else np.zeros(0, np.int64)
        p = g[pc].to_numpy() if g is not None else np.zeros(0, np.int64)
        c = g["is_truth"].to_numpy(bool) if g is not None else np.zeros(0, bool)
        b = g["tb"].to_numpy(np.float64) if (g is not None and tb) else np.zeros(len(s))
        if world == "c3h" and t.v_seeds >= 1 and lo <= x.e_sim <= hi:
            s, p, c = np.r_[s, t.v_seeds], np.r_[p, t.v_pairs], np.r_[c, True]
            b = np.r_[b, math.log1p(max(t.v_pubmed, 0.0)) if tb else 0.0]
        keep = s >= min_seeds
        s, p, c, b = s[keep], p[keep], c[keep], b[keep]
        if world == "c2" and c.any():
            continue
        row = {"molecule_id": mid, "set": x.set, "fold": int(x.fold), "n": int(len(s)), "s1": 0, "s2": 0,
               "rr": 0.0, "top1": 0.0, "top5": 0.0}
        if len(s):
            o = np.lexsort((-b, -p, -s))
            key = list(zip(s[o], p[o], b[o]))
            co = c[o]
            row.update(s1=int(s[o][0]), s2=int(s[o][1]) if len(s) > 1 else 0)
            if co.any():
                kk = key[int(np.flatnonzero(co)[0])]
                above = sum(1 for z in key if z > kk)
                same = [i for i, z in enumerate(key) if z == kk]
                rr, t1, t5 = _exp_rr(above, len(same), int(co[same].sum()))
                row.update(rr=rr, top1=t1, top5=t5)
        rows.append(row)
    return pd.DataFrame(rows)


def features(s1: np.ndarray, s2: np.ndarray) -> np.ndarray:
    """Model features of the top row: log s1, min(s1 - s2, 8), log(s1 / max(s2, 1))."""
    s1 = np.asarray(s1, np.float64)
    s2 = np.asarray(s2, np.float64)
    return np.column_stack([np.log(s1), np.minimum(s1 - s2, 8.0), np.log(s1 / np.maximum(s2, 1.0))])


def _fit(X: np.ndarray, y: np.ndarray, w: np.ndarray):
    from sklearn.linear_model import LogisticRegression

    lr = LogisticRegression(C=10.0, max_iter=2000)
    ww = w / w.mean()
    lr.fit(np.r_[X, X], np.r_[np.ones(len(y)), np.zeros(len(y))], sample_weight=np.r_[ww * y, ww * (1 - y)])
    return lr


SCENARIOS = {   # fork side in the public weak group (q: fork rank-1 precision; r2: truth at rank 2)
    "central": dict(n_w=50, q=0.30, a3=0.02, r2=0.08, r3=0.04, transfer=1.0),
    "pessimistic": dict(n_w=40, q=0.30, a3=0.05, r2=0.08, r3=0.04, transfer=0.5),
    "failure": dict(n_w=50, q=0.30, a3=0.02, r2=0.08, r3=0.04, transfer=0.0),
}
N_PUB = 124


def board_gain(A: pd.DataFrame, p: np.ndarray, sc: dict, mode: str, t1: float, t2: float | None = None
               ) -> dict:
    """Expected public-board gain of a rule. Per weak molecule (weights ``w``, C3h = class 3,
    C2-NP = class 2), c = transfer x P(our top row correct): rank2 gains c(1-a3)/2 and loses
    (1-c)(r2/6 + r3/12) (the fork's rank-2/3 answers move down); rank3 gains c(1-a3)/3, loses
    (1-c) r3/12; replace gains c(1-a3) and loses (1-c)(a_k/2 + r2/6), a_k the fork's rank-1
    precision on the class (a2 solved from q = 0.6 a3 + 0.4 a2). Board = mean x n_w / 124."""
    a3 = sc["a3"]
    a2 = (sc["q"] - 0.6 * a3) / 0.4
    c3 = (A["cell"] == "C3h").to_numpy()
    c = A["top1"].to_numpy() * sc["transfer"]
    w = A["w"].to_numpy() / A["w"].sum()
    g2 = c * (1 - a3) / 2 - (1 - c) * (sc["r2"] / 6 + sc["r3"] / 12)
    if mode == "rank2":
        trig, g = p >= t1, g2
    elif mode == "rank3":
        trig, g = p >= t1, c * (1 - a3) / 3 - (1 - c) * sc["r3"] / 12
    else:
        rp = p >= max(0.5, t1)
        r2 = ~rp & (p >= t2) if t2 is not None else np.zeros(len(p), bool)
        trig = rp | r2
        g = np.where(rp, c * (1 - a3) - (1 - c) * (np.where(c3, a3, a2) / 2 + sc["r2"] / 6), g2)
    share = float(np.sum(w * trig))
    return {"gain": float(np.sum(w * trig * g)) * sc["n_w"] / N_PUB, "share": share,
            "precision": float(np.sum(w * trig * A["top1"].to_numpy()) / share) if share else 0.0}


def calibrate(a: argparse.Namespace) -> int:
    from casmi.config import Config

    log = _log()
    t0 = time.time()
    cfg = Config()
    CALIB_DIR.mkdir(parents=True, exist_ok=True)
    m, masked = c3h_frame()
    truth = truth_rows(m, masked)
    log.info("C3h molecules %d; effective n_seeds >= 1 / 2 / 3: %.4f / %.4f / %.4f", len(m),
             (truth.v_seeds >= 1).mean(), (truth.v_seeds >= 2).mean(), (truth.v_seeds >= 3).mean())
    prods = masked_products(m, masked, a.n_jobs)
    W, m = windows(m, masked, prods, truth, int(cfg.seed))
    out: dict = {"built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git": _git_commit(),
                 "n_c3h": len(m), "reach": {f"n_seeds>={k}": round(float((truth.v_seeds >= k).mean()), 4)
                                            for k in (1, 2, 3)},
                 "masked_seeds_median": float(np.median([len(v) for v in masked.values()])),
                 "window_rows_median": {}, "grid": []}
    for lo, hi in ((-10.0, 10.0), (-4.0, 8.0), (-3.0, 6.0)):
        sel = W[(W.ppm >= lo) & (W.ppm <= hi)]
        out["window_rows_median"][f"[{lo:g},{hi:g}] n_seeds>=2 full"] = float(
            sel.groupby("molecule_id").size().reindex(m.molecule_id, fill_value=0).median())
        for tb in (False, True):
            e = evaluate(W, m, truth, "c3h", lo, hi, tb=tb)
            out["grid"].append({"window": [lo, hi], "tiebreak_pubmed": tb, "top1": round(e.top1.mean(), 4),
                                "top5": round(e.top5.mean(), 4), "mrr": round(e.rr.mean(), 4)})
            log.info("C3h %s", out["grid"][-1])
    unm = W.assign(n_seeds_c3h=W.n_seeds, n_pairs_c3h=W.n_pairs)
    e = evaluate(unm, m, truth, "c3h", -10.0, 10.0, tb=False)
    out["unmasked_competitors_10ppm_no_tb"] = {"top1": round(e.top1.mean(), 4), "top5": round(e.top5.mean(), 4),
                                               "mrr": round(e.rr.mean(), 4)}
    lo, hi = DEFAULT_CFG["VA_WIN_PPM"]
    c3 = evaluate(W, m, truth, "c3h", lo, hi).assign(cell="C3h")
    c2 = evaluate(W, m, truth, "c2", lo, hi).assign(cell="C2-NP", top1=0.0, rr=0.0, top5=0.0)
    c3["w"] = 0.6 / len(c3)
    c2["w"] = 0.4 / len(c2)
    A = pd.concat([c3, c2], ignore_index=True)
    A = A[A.n > 0].reset_index(drop=True)
    out["calibration_mix"] = {"C3h": len(c3), "C2-NP": len(c2), "weight_with_candidates": round(float(A.w.sum()), 4)}
    X = features(A.s1, A.s2)
    y, w = A.top1.to_numpy(), A.w.to_numpy()
    oof = np.zeros(len(A))
    for f in sorted(A.fold.unique()):
        tr = (A.fold != f).to_numpy()
        oof[~tr] = _fit(X[tr], y[tr], w[tr]).predict_proba(X[~tr])[:, 1]
    lr = _fit(X, y, w)
    model = {"features": list(FEATURES), "intercept": float(lr.intercept_[0]),
             "coef": [float(v) for v in lr.coef_[0]]}
    out["model"] = model
    bins = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]
    A["p_oof"] = oof
    A["bin"] = pd.cut(A.p_oof, bins, right=False).astype(str)
    out["oof_calibration"] = [{"bin": b, "w_share": round(float(g.w.sum() / A.w.sum()), 4), "n": int(len(g)),
                               "mean_p": round(float(np.average(g.p_oof, weights=g.w)), 3),
                               "observed": round(float(np.average(g.top1, weights=g.w)), 3)}
                              for b, g in A.groupby("bin", sort=False)]
    A["s1b"] = A.s1.clip(upper=8)
    A["db"] = (A.s1 - A.s2).clip(upper=4)
    out["precision_by_s1_and_margin"] = [
        {"s1": int(s1), "margin": int(d), "n_c3h": int((g.cell == "C3h").sum()), "n_c2": int((g.cell == "C2-NP").sum()),
         "w_share": round(float(g.w.sum() / A.w.sum()), 4), "p_top1": round(float(np.average(g.top1, weights=g.w)), 3)}
        for (s1, d), g in A.groupby(["s1b", "db"])]
    out["precision_by_margin"] = [
        {"margin": int(d), "n_c3h": int((g.cell == "C3h").sum()), "n_c2": int((g.cell == "C2-NP").sum()),
         "w_share": round(float(g.w.sum() / A.w.sum()), 4), "p_top1": round(float(np.average(g.top1, weights=g.w)), 3)}
        for d, g in A.groupby("db")]
    rules = []
    for mode, ts in (("rank2", (0.05, 0.1, 0.2, 0.3, 0.5, 0.7)), ("rank3", (0.05, 0.1, 0.2, 0.3, 0.5)),
                     ("replace", (0.5, 0.6, 0.7, 0.8))):
        for t in ts:
            for t2 in ((None,) if mode != "replace" else (None, 0.2)):
                r = {"mode": mode, "t": t, "t2": t2}
                for name, sc in SCENARIOS.items():
                    g = board_gain(A, oof, sc, mode, t, t2)
                    r[f"gain_{name}"] = round(g["gain"], 4)
                    r["share_triggered"], r["val_precision"] = round(g["share"], 4), round(g["precision"], 3)
                rules.append(r)
    out["rules"] = rules
    out["scenarios"] = SCENARIOS
    out["seconds"] = round(time.time() - t0, 1)
    (CALIB_DIR / "calib.json").write_text(json.dumps(out, indent=1) + "\n")
    A.drop(columns=["bin"]).to_parquet(CALIB_DIR / "calib_rows.parquet", index=False)
    log.info("model %s", model)
    for r in rules:
        log.info("rule %s", r)
    log.info("wrote %s in %.0f s", CALIB_DIR / "calib.json", time.time() - t0)
    return 0


# ======================================================================================
# 2. the appended cell
# ======================================================================================

VA_CELL = r'''
# ===== Ours (VA insert): class-3 family completion in the weak group (runs last, fail closed) =====
# Weak group = the fork's STRAT 'weak' stratum (positive only, library max < 0.825, no ExtLib rank-1 change).
# Candidates: our compact virtual-analog tier (dataset casmi-db-va-compact, one-edit products of >= 2 known seeds),
# window VA_WIN_PPM around the neutral mass, ranked by n_seeds, n_pairs, log1p(seed PubMed count), ik14.
# p = P(top row correct) from its n_seeds s1 and the runner-up's s2 (logistic, fitted on held-out natural products).
# Any exception, a budget overrun or a failed check keeps the fork's submission.csv.
import os as _va_os, json as _va_json, time as _va_time, math as _va_math, traceback as _va_tb
import collections as _va_coll
_VA_T0 = _va_time.time()
_VA_WORK = _va_os.environ.get('VA_WORK_DIR', '/kaggle/working')
_VA_INPUT = _va_os.environ.get('VA_INPUT_DIR', '/kaggle/input')
VA_STATE = {'status': 'not started'}


class _VABudget(Exception):
    pass


def _va_session_t0():
    """(notebook start, source): the fork's NB_T0 (first lines of its cell 2) or the kernel process start, the
    earlier of the two; the cell's own start if neither is available."""
    c = []
    v = globals().get('NB_T0')
    if isinstance(v, (int, float)):
        c.append((float(v), 'NB_T0'))
    try:
        import psutil
        c.append((float(psutil.Process(_va_os.getpid()).create_time()), 'process'))
    except Exception:
        pass
    now = _va_time.time()
    c = [x for x in c if now - 36 * 3600 < x[0] <= now]
    return min(c) if c else (_VA_T0, 'cell')


_VA_SESS_T0, _VA_SESS_SRC = _va_session_t0()


def _va_check_time():
    if _va_time.time() - _VA_T0 > float(VA_BUDGET_S):
        raise _VABudget(f'budget {VA_BUDGET_S} s exceeded')
    if _va_time.time() - _VA_SESS_T0 > float(VA_HARD_END_S):
        raise _VABudget(f'notebook elapsed > {float(VA_HARD_END_S) / 3600:.2f} h')


def _va_is_rerun():
    return bool(_va_os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or bool(globals().get('IS_RERUN', False))


def _va_comp():
    comp = globals().get('COMP')
    if comp is not None and _va_os.path.isfile(_va_os.path.join(str(comp), 'test.parquet')):
        return str(comp)
    for dp, dn, fn in _va_os.walk(_VA_INPUT):
        if 'test.parquet' in fn and 'sample_submission.csv' in fn:
            return dp
        if dp[len(_VA_INPUT):].count(_va_os.sep) >= 3:
            dn[:] = []
    raise FileNotFoundError('competition data not found')


def _va_find_dataset():
    want = str(VA_DATASET).lower()
    for d in (_va_os.path.join(_VA_INPUT, VA_DATASET), _va_os.path.join(_VA_INPUT, 'datasets', VA_OWNER, VA_DATASET)):
        if _va_os.path.isdir(d) and any(f.startswith('mass_') for f in _va_os.listdir(d)):
            return d
    hits = []
    for dp, dn, fn in _va_os.walk(_VA_INPUT, followlinks=True):
        depth = dp[len(_VA_INPUT):].count(_va_os.sep)
        if _va_os.path.basename(dp).lower() == want and any(f.startswith('mass_') for f in fn):
            hits.append(dp)
        if depth >= 4:
            dn[:] = []
        dn.sort()
    if not hits:
        raise FileNotFoundError(f'dataset {VA_DATASET} not attached')
    return sorted(hits, key=lambda p: (len(p), p))[0]


def _va_weak(work, sub_path, comp, lib_tau=0.825):
    """The fork's _weak_group, on the submission file STRAT classified."""
    import pandas as pd
    ev, pre, pu, bv = (_va_os.path.join(work, n) for n in ('frozen_candidate_evidence.parquet', 'submission_pre_apex_extlib.csv',
                                                           'submission_pre_uniq.csv', 'submission_before_vt.csv'))
    test = pd.read_parquet(_va_os.path.join(comp, 'test.parquet'), columns=['molecule_id', 'ionization_mode'])
    t = test.assign(m=test.molecule_id.astype(str), p=test.ionization_mode.astype(str).str.lower().str.startswith('pos'))
    g = t.groupby('m').p
    pol = {str(m): ('pos' if a else ('neg' if not b else 'dual')) for (m, a), b in zip(g.all().items(), g.any().values)}
    if not _va_os.path.exists(ev):     # the fork's STRAT fails without it (no weak group): none here either
        return set(), False, _va_os.path.exists(pre), {'lm': None, 'pol': pol}
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    lm = pd.read_parquet(ev, columns=['molecule_id', 'library_max']).groupby('molecule_id').library_max.max().to_dict()
    rd = lambda p: dict(pd.read_csv(p, dtype=str, keep_default_na=False).iloc[:, :2].values) if _va_os.path.exists(p) else {}
    pr, cur, ref = rd(pre), rd(pu), rd(bv)
    po = test.assign(p=test.ionization_mode.astype(str).str.lower().str.startswith('pos')).groupby('molecule_id').p.all().to_dict()
    r1 = lambda s: s.split(';')[0]
    weak = set()
    for m, x in zip(sub.molecule_id, sub.smiles):
        x0 = ref.get(m, x)
        if not lm.get(m, 0.0) >= lib_tau and r1(pr.get(m, x0)) == r1(cur.get(m, x0)) and bool(po.get(m, False)):
            weak.add(str(m))
    return weak, bool(lm), bool(pr), {'lm': {str(k): v for k, v in lm.items()}, 'pol': pol}


def _va_neutral(comp):
    """molecule_id -> median neutral mass over its spectra (ten test adducts; others skipped)."""
    import numpy as np
    import pandas as pd
    t = pd.read_parquet(_va_os.path.join(comp, 'test.parquet'), columns=['molecule_id', 'adduct', 'precursor_mz'])
    a = t.adduct.astype(str).map(lambda s: _VA_ADDUCTS.get(s))
    ok = a.notna().to_numpy()
    t = t[ok]
    mult = np.array([v[0] for v in a[ok]], float)
    shift = np.array([v[1] for v in a[ok]], float)
    chg = np.array([abs(v[2]) for v in a[ok]], float)
    t = t.assign(M=(t.precursor_mz.to_numpy(float) * chg - shift) / mult)
    return {str(k): float(v) for k, v in t.groupby('molecule_id').M.median().items()}


class _VATier:
    def __init__(self, d):
        import pandas as pd
        self.d = d
        self.files = {}
        for f in sorted(_va_os.listdir(d)):
            if f.startswith('mass_') and f.endswith('.parquet'):
                self.files[int(f[5:9])] = _va_os.path.join(d, f)
        sp = _va_os.path.join(d, 'seeds.parquet')
        self.pub = None
        if _va_os.path.isfile(sp):
            import numpy as np
            s = pd.read_parquet(sp, columns=['seed_id', 'pubmed_count'])
            sid = s.seed_id.to_numpy(np.int64)
            arr = np.zeros(int(sid.max()) + 1 if len(sid) else 0, np.float64)
            arr[sid] = np.maximum(s.pubmed_count.to_numpy(np.float64), 0.0)
            self.pub = arr

    def load(self, b, spans=()):
        """One shard (10 Da bin), read on demand and not kept (the caller holds one shard at a time); with spans
        [(lo, hi)], only the row groups whose mono_mass range meets one of them (rows are sorted by mono_mass)."""
        import pyarrow.parquet as pq
        p = self.files.get(b)
        if not p:
            return None
        cols = ['ik14', 'smiles', 'mono_mass', 'seed_id', 'rule', 'n_seeds', 'n_pairs']
        pf = pq.ParquetFile(p)
        md, keep = pf.metadata, []
        j = pf.schema_arrow.get_field_index('mono_mass')
        for i in range(md.num_row_groups):
            s = md.row_group(i).column(j).statistics
            if not spans or s is None or not s.has_min_max or any(lo <= s.max and hi >= s.min for lo, hi in spans):
                keep.append(i)
        if not keep:
            return None
        return pf.read_row_groups(keep, columns=cols).to_pandas()


def _va_windows(tier, masses, min_seeds):
    """molecule_id -> tier rows in its VA_WIN_PPM window (rows with n_seeds >= min_seeds), streaming the shards
    in mass order with one shard in memory at a time (the n_seeds >= 1 tier is too large to cache)."""
    import numpy as np
    import pandas as pd
    lo_ppm, hi_ppm = VA_WIN_PPM
    rng, need = {}, {}
    for m, M in masses.items():
        lo, hi = M / (1 + hi_ppm * 1e-6), M / (1 + lo_ppm * 1e-6)
        rng[m] = (lo, hi)
        for b in range(int(lo // 10) * 10, int(hi // 10) * 10 + 10, 10):
            need.setdefault(b, []).append(m)
    parts = {}
    for b in sorted(need):
        _va_check_time()
        df = tier.load(b, [rng[m] for m in need[b]])
        if df is None or not len(df):
            continue
        mm = df.mono_mass.to_numpy()
        for m in need[b]:
            lo, hi = rng[m]
            i0, i1 = int(np.searchsorted(mm, lo, 'left')), int(np.searchsorted(mm, hi, 'right'))
            if i1 > i0:
                x = df.iloc[i0:i1]
                x = x[x.n_seeds.to_numpy() >= int(min_seeds)]
                if len(x):
                    parts.setdefault(m, []).append(x.copy())
        del df
    return {m: pd.concat(v, ignore_index=True) for m, v in parts.items()}


def _va_rank(tier, w):
    """Window rows in the n_seeds order (n_seeds, n_pairs, log1p seed PubMed count, ik14) and p of the top row
    from the E1 model on the rows with n_seeds >= VA_FALLBACK_MIN_SEEDS, or (None, 0.0)."""
    import numpy as np
    if w is None or not len(w):
        return None, 0.0
    w = w[w.smiles.astype(str).map(lambda s: bool(s) and ';' not in s and ',' not in s)]
    if not len(w):
        return None, 0.0
    sid = w.seed_id.to_numpy(np.int64)
    pub = tier.pub[np.clip(sid, 0, len(tier.pub) - 1)] if tier.pub is not None and len(tier.pub) else np.zeros(len(w))
    w = w.assign(tb=np.log1p(pub), _ik=w.ik14.astype(str))
    w = w.sort_values(['n_seeds', 'n_pairs', 'tb', '_ik'], ascending=[False, False, False, True], kind='mergesort')
    ns = w.n_seeds.to_numpy()
    ns = ns[ns >= int(VA_FALLBACK_MIN_SEEDS)]
    if not len(ns):
        return w, 0.0
    s1 = float(ns[0])
    s2 = float(ns[1]) if len(ns) > 1 else 0.0
    x = [_va_math.log(s1), min(s1 - s2, 8.0), _va_math.log(s1 / max(s2, 1.0))]
    z = VA_MODEL['intercept'] + sum(c * v for c, v in zip(VA_MODEL['coef'], x))
    return w, 1.0 / (1.0 + _va_math.exp(-max(-50.0, min(50.0, z))))


def _va_find_ds(slug, pred):
    """Mount directory of an attached dataset (any Kaggle layout) that satisfies pred(dir)."""
    for d in (_va_os.path.join(_VA_INPUT, slug), _va_os.path.join(_VA_INPUT, 'datasets', VA_OWNER, slug)):
        if _va_os.path.isdir(d) and pred(d):
            return d
    hits = []
    for dp, dn, fn in _va_os.walk(_VA_INPUT, followlinks=True):
        if _va_os.path.basename(dp).lower() == str(slug).lower() and pred(dp):
            hits.append(dp)
        if dp[len(_VA_INPUT):].count(_va_os.sep) >= 4:
            dn[:] = []
        dn.sort()
    return sorted(hits, key=lambda p: (len(p), p))[0] if hits else None


def _va_find_file(root, name, max_depth=6):
    for dp, dn, fn in _va_os.walk(root, followlinks=True):
        if name in fn:
            return _va_os.path.join(dp, name)
        if dp[len(root):].count(_va_os.sep) >= max_depth:
            dn[:] = []
        dn.sort()
    return None


_VA_JOINT_CHILD = """
import json, os, sys, time, traceback
t0 = time.time()
rd, budget, ckpt, conf = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
st = {'status': 'started'}
try:
    import numpy as np
    import pandas as pd
    import torch
    torch.set_num_threads(max(1, int(os.environ.get('VA_JOINT_THREADS', '2'))))   # more threads thrash a busy CPU
    from casmi.va_score import VAScorer
    rows = pd.read_parquet(os.path.join(rd, 'rows.parquet'))
    spec = pd.read_parquet(os.path.join(rd, 'spectra.parquet'))
    nj = max(1, min(4, os.cpu_count() or 1))
    dl = t0 + float(os.environ.get('VA_JOINT_ENCODE_SHARE', '0.6')) * budget
    dev = os.environ.get('VA_JOINT_DEVICE', 'auto')
    try:
        sc = VAScorer.from_files(ckpt, conf, device=dev, n_jobs=nj)
        st['encoded'] = sc.encode(spec, deadline=dl)
        st['device'] = 'cuda' if dev != 'cpu' and torch.cuda.is_available() else 'cpu'
    except Exception as e:
        st['gpu_error'] = repr(e)[:300]
        sc = VAScorer.from_files(ckpt, conf, device='cpu', n_jobs=nj)
        st['encoded'] = sc.encode(spec, deadline=dl)
        st['device'] = 'cpu (fallback)'
    st['to_encode'] = int(spec['molecule_id'].nunique())
    st['encode_s'] = round(time.time() - t0, 1)
    sc.prefetch(rows['smiles'].astype(str).unique().tolist())
    st['fp_s'] = round(time.time() - t0, 1)
    st['weights'] = dict(sc.conf.weights)
    st['has_calib'] = bool(sc.conf.calib_coef)
    out, ptop = [], {}
    for m, g in rows.groupby('molecule_id', sort=False):
        if time.time() - t0 > budget:
            st['stopped_at_budget'] = True
            break
        r, p = sc.rank(g.reset_index(drop=True), str(m))
        out.append(pd.DataFrame({'molecule_id': m, 'pos': np.arange(len(r)), 'ri': r['ri'].to_numpy(np.int64),
                                 'score': r['va_score'].to_numpy(float)}))
        ptop[str(m)] = float(p)
    pd.concat(out, ignore_index=True).to_parquet(os.path.join(rd, 'scores.parquet'), index=False)
    with open(os.path.join(rd, 'ptop.json'), 'w') as fh:
        json.dump(ptop, fh)
    st['scored'] = len(out)
    st['status'] = 'ok'
except Exception:
    st['status'] = 'error'
    st['error'] = traceback.format_exc()[-1500:]
st['seconds'] = round(time.time() - t0, 1)
with open(os.path.join(rd, 'child_status.json'), 'w') as fh:
    json.dump(st, fh)
"""


def _va_joint(wins, comp, st, t_sess, conf_rel):
    """E2 joint scores for every window: molecule_id -> (row order best first, p or None, joint score of each row
    in that order). Runs
    casmi.va_score in a child process (the fork keeps a module named casmi in /kaggle/working);
    any failure returns what was scored (possibly nothing) and the caller falls back."""
    import subprocess as _sp
    import sys as _sys
    import tempfile as _tf
    import glob as _glob
    import numpy as np
    import pandas as pd
    js = st.setdefault('joint', {})
    t0 = _va_time.time()
    left = min(float(VA_JOINT_BUDGET_S), float(VA_BUDGET_S) - (t0 - _VA_T0) - 120.0,
               float(VA_HARD_END_S) - (t0 - t_sess) - 120.0)
    js['budget_s'] = round(left, 1)
    if left < 60.0:
        js['status'] = 'skipped: no time left'
        return {}
    rd = None
    try:
        code = _va_find_ds(VA_CODE_DATASET, lambda d: _va_os.path.isfile(_va_os.path.join(d, 'casmi', '__init__.py')))
        assert code is not None, f'code dataset {VA_CODE_DATASET} not attached'
        conf = _va_os.path.join(code, conf_rel)
        assert _va_os.path.isfile(conf), f'{conf_rel} missing in {code}'
        ckpt = None
        for slug in VA_ENC_DATASETS:
            d = _va_find_ds(slug, lambda d: True)
            ckpt = _va_find_file(d, VA_ENC_FILE) if d else None
            if ckpt:
                break
        ckpt = ckpt or _va_find_file(_VA_INPUT, VA_ENC_FILE)
        assert ckpt, f'encoder checkpoint {VA_ENC_FILE} not attached'
        js.update(code=code, ckpt=ckpt)
        rd = _tf.mkdtemp(prefix='va_joint_')
        parts = []
        for m, (M, w, _p) in wins.items():
            mm = w.mono_mass.to_numpy(np.float64)
            parts.append(pd.DataFrame({'molecule_id': m, 'ri': np.arange(len(w), dtype=np.int64),
                                       'ik14': w.ik14.astype(str).to_numpy(),
                                       'smiles': w.smiles.astype(str).to_numpy(), 'n_seeds': w.n_seeds.to_numpy(),
                                       'n_pairs': w.n_pairs.to_numpy(), 'rule': w.rule.to_numpy(np.int64),
                                       'tb': w.tb.to_numpy(np.float64), 'ppm': (M - mm) / mm * 1e6}))
        pd.concat(parts, ignore_index=True).to_parquet(_va_os.path.join(rd, 'rows.parquet'), index=False)
        t = pd.read_parquet(_va_os.path.join(comp, 'test.parquet'))
        t[t.molecule_id.astype(str).isin(set(wins))].to_parquet(_va_os.path.join(rd, 'spectra.parquet'), index=False)
        child = _va_os.path.join(rd, 'va_joint_child.py')
        with open(child, 'w') as fh:
            fh.write(_VA_JOINT_CHILD)
        env = dict(_va_os.environ)
        for k in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP'):
            env.pop(k, None)
        env.update({'PYTHONPATH': code, 'CASMI_ROOT': rd, 'CASMI_CONFIGS': _va_os.path.dirname(conf),
                    'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'VA_JOINT_THREADS': '2',
                    'NUMBA_CACHE_DIR': _va_os.path.join(rd, 'numba'), 'PYTHONHASHSEED': '0',
                    'PYTHONUNBUFFERED': '1', 'PYTHONNOUSERSITE': '1'})
        probe = [_sys.executable, '-c', 'import rdkit, torch, yaml, casmi.va_score; print(rdkit.__version__, torch.__version__)']
        chk = _sp.run(probe, capture_output=True, text=True, cwd=rd, env=env, timeout=300)
        if chk.returncode != 0 and 'rdkit' in (chk.stderr or ''):
            tag = f'cp{_sys.version_info.major}{_sys.version_info.minor}'
            whl = sorted(x for x in _glob.glob(_va_os.path.join(_VA_INPUT, '**', 'rdkit-*.whl'), recursive=True) if tag in x)
            if whl:
                r = _sp.run([_sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[-1]],
                            capture_output=True, text=True, timeout=600)
                js['rdkit_install'] = [r.returncode, (r.stderr or '')[-300:]]
                chk = _sp.run(probe, capture_output=True, text=True, cwd=rd, env=env, timeout=300)
        js['child_versions'] = (chk.stdout or '').strip() or (chk.stderr or '')[-400:]
        assert chk.returncode == 0, 'child cannot import rdkit / torch / casmi.va_score'
        left = min(left, float(VA_BUDGET_S) - (_va_time.time() - _VA_T0) - 90.0)
        with open(_va_os.path.join(rd, 'child.log'), 'wb') as lf:
            _sp.run([_sys.executable, child, rd, str(max(30.0, left - 60.0)), ckpt, conf], stdout=lf, stderr=_sp.STDOUT,
                    cwd=rd, env=env, timeout=max(60.0, left))
        cs_p = _va_os.path.join(rd, 'child_status.json')
        cs = _va_json.load(open(cs_p)) if _va_os.path.isfile(cs_p) else {'status': 'no status file'}
        js['child'] = cs
        sp = _va_os.path.join(rd, 'scores.parquet')
        if not _va_os.path.isfile(sp):
            js['status'] = 'failed: ' + str(cs.get('status'))
            js['log_tail'] = open(_va_os.path.join(rd, 'child.log'), errors='replace').read()[-1500:]
            return {}
        sc = pd.read_parquet(sp)
        pt = _va_json.load(open(_va_os.path.join(rd, 'ptop.json'))) if cs.get('has_calib') else {}
        out = {}
        for m, g in sc.groupby('molecule_id', sort=False):
            m = str(m)
            if m not in wins:
                continue
            g = g.sort_values('pos')
            order = g.ri.to_numpy(np.int64)                           # VAScorer.rank: best first, ties by ik14
            n = len(wins[m][1])
            if not len(order) or order.min() < 0 or order.max() >= n or len(set(order.tolist())) != len(order):
                continue
            out[m] = (order, pt.get(m), g.score.to_numpy(np.float64))
        js['scored'] = len(out)
        js['status'] = 'ok' if len(out) == len(wins) else f'partial {len(out)}/{len(wins)}'
        return out
    except _sp.TimeoutExpired:
        js['status'] = 'timeout'
        return {}
    except Exception:
        js['status'] = 'failed'
        js['error'] = _va_tb.format_exc()[-1500:]
        return {}
    finally:
        js['seconds'] = round(_va_time.time() - t0, 1)
        if rd:
            try:
                import shutil as _sh
                for f in ('child.log', 'child_status.json'):
                    if _va_os.path.isfile(_va_os.path.join(rd, f)):
                        _sh.copy2(_va_os.path.join(rd, f), _va_os.path.join(_VA_WORK, 'va_joint_' + f))
                _sh.rmtree(rd, ignore_errors=True)
            except Exception:
                pass


def _va_stage_ice_pkg(pkg_dir, staging, kaggle_input):
    """Same logic as the fork's cell-36 _v9_stage_ice_pkg (used only when that function is not in globals): link
    the ICEBERG package and the wheels that fit this Python into staging; returns the runner flags."""
    from pathlib import Path as _P
    from packaging.tags import sys_tags
    from packaging.utils import parse_wheel_filename
    supported = set(sys_tags())
    pkg, stg = _P(pkg_dir), _P(staging)
    whls = stg / 'wheels'
    whls.mkdir(parents=True, exist_ok=True)
    for entry in pkg.iterdir():
        if entry.name != 'wheels':
            (stg / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())

    def winfo(p):
        return parse_wheel_filename(p.name[:-4] if p.name.endswith('.ice') else p.name)
    has_rd = False
    for w in sorted((pkg / 'wheels').glob('*.whl*')):
        nm, _, _, tags = winfo(w)
        if not supported.isdisjoint(tags):
            (whls / w.name).symlink_to(w)
            has_rd |= (nm == 'rdkit')
    if has_rd:
        return ()
    for w in sorted(_P(kaggle_input).rglob('rdkit-2026.3.3-*.whl')):
        if 'rdkit-2026-3-3-wheel' in w.parts and not supported.isdisjoint(winfo(w)[3]):
            (whls / w.name).symlink_to(w)
            return ('--any-rdkit',)
    return ('--any-rdkit',)


def _va_fwd_pkgs():
    """(GLACIER package dir, ICEBERG package dir): where the fork's cell 36 imported gl_fuse / fuse from, else
    located as cell 36 does (shortest gl_runner.py path containing 'glacier', fuse.py path containing 'iceberg')."""
    import sys as _sys
    found = []
    for name, runner in (('gl_fuse', 'gl_runner.py'), ('fuse', 'ice_runner.py')):
        f = getattr(_sys.modules.get(name), '__file__', None) or ''
        d = _va_os.path.dirname(_va_os.path.abspath(f)) if f else ''
        found.append(d if d and _va_os.path.isfile(_va_os.path.join(d, runner)) else None)
    if all(found):
        return found[0], found[1]
    from pathlib import Path as _P
    inp = _P(_VA_INPUT)
    gl = sorted([x for x in inp.rglob('gl_runner.py') if 'glacier' in str(x).lower()], key=lambda x: len(str(x)))
    ice = sorted([x for x in inp.rglob('fuse.py') if 'iceberg' in str(x).lower()], key=lambda x: len(str(x)))
    assert gl and ice, 'ICEBERG / GLACIER packages not attached'
    return str(gl[0].parent), str(ice[0].parent)


def _va_fwd_mod(pkg, name):
    """The fork's loaded module when it comes from pkg, else the same file loaded under a private name."""
    import importlib.util as _ilu
    import sys as _sys
    mod = _sys.modules.get(name)
    f = getattr(mod, '__file__', None) or ''
    if mod is not None and f and _va_os.path.dirname(_va_os.path.abspath(f)) == _va_os.path.abspath(pkg):
        return mod
    spec = _ilu.spec_from_file_location('_va_' + name, _va_os.path.join(pkg, name + '.py'))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _va_fwd(cands, comp, st, t_sess):
    """Stock ICEBERG and GLACIER scores of the joint top rows, {mid: {smiles: score or None}} each, from the fork's
    runners (fuse.run_ice, gl_fuse.run_gl: subprocesses that stop at their own budgets and never raise), same item
    format for both (positive [M+H]+ / [M+Na]+ spectra). cands: {mid: [smiles]} in priority order. The step is
    guarded by VA_FWD_BUDGET_S: an exception or an overrun returns ({}, {}), i.e. every molecule keeps the joint
    order; molecules or rows the runners did not score keep it too."""
    import shutil as _sh
    import tempfile as _tf
    import pandas as pd
    fs = st.setdefault('fwd', {})
    t0 = _va_time.time()
    left = min(float(VA_FWD_BUDGET_S), float(VA_FWD_END_S) - (t0 - t_sess), float(VA_BUDGET_S) - (t0 - _VA_T0) - 120.0,
               float(VA_HARD_END_S) - (t0 - t_sess) - 120.0)
    fs.update(budget_s=round(left, 1), molecules=len(cands), rows=sum(len(v) for v in cands.values()))
    if not cands:
        fs['status'] = 'skipped: nothing to score'
        return {}, {}
    if left < 180.0:
        fs['status'] = 'skipped: no time left'
        return {}, {}
    tmp, logs = None, []

    def lg(*a):
        logs.append(' '.join(str(x) for x in a)[-1500:])
    try:
        gl_pkg, ice_pkg = _va_fwd_pkgs()
        gl_fuse, ice_fuse = _va_fwd_mod(gl_pkg, 'gl_fuse'), _va_fwd_mod(ice_pkg, 'fuse')
        fs['pkgs'] = [gl_pkg, ice_pkg]
        test = pd.read_parquet(_va_os.path.join(comp, 'test.parquet'))
        test = test[test.molecule_id.astype(str).isin(set(cands))]
        items = [it for it in ice_fuse.build_ice_input(test, cands, covered_only=True) if it['spectra']]
        fs['covered'] = len(items)
        if not items:
            fs['status'] = 'no covered molecule'
            return {}, {}
        tmp = _tf.mkdtemp(prefix='va_fwd_')
        stage = globals().get('_v9_stage_ice_pkg')
        stage = stage if callable(stage) else _va_stage_ice_pkg
        stg = _va_os.path.join(tmp, 'stg')
        xargs = tuple(stage(ice_pkg, stg, _VA_INPUT))
        site = _va_os.path.join(_VA_WORK, 'ice_site')             # the fork's site (cell 36): installed once
        fs.update(xargs=list(xargs), site_reused=_va_os.path.isfile(_va_os.path.join(site, '.ice_site_ok')))
        try:
            import torch
            dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        except Exception:
            dev = 'cpu'
        fs['device'] = dev
        grace = 60.0
        keep = ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'n_pred', 'seconds',
                't_load', 'pred_per_s', 'device', 'rdkit', 'max_mem_gb')

        def meta(wd, f):
            mp = _va_os.path.join(wd, f + '.meta.json')
            return {k: v for k, v in _va_json.load(open(mp)).items() if k in keep} if _va_os.path.isfile(mp) else {}
        t1 = _va_time.time()
        b_ice = max(60.0, 0.6 * (left - 2 * grace - 30.0))
        wd = _va_os.path.join(tmp, 'ice')
        ice = ice_fuse.run_ice(stg, items, workdir=wd, device=dev, budget_s=b_ice, site=site, extra_args=xargs,
                               grace_s=grace, log=lg) or {}
        fs['ice'] = dict(meta(wd, 'ice_out.json'), budget_s=round(b_ice, 1), wall_s=round(_va_time.time() - t1, 1))
        gl = {}
        b_gl = left - (_va_time.time() - t0) - grace - 30.0
        if b_gl >= 60.0:
            t1 = _va_time.time()
            wd = _va_os.path.join(tmp, 'gl')
            gl = gl_fuse.run_gl(gl_pkg, items, workdir=wd, device=dev, budget_s=b_gl, site=site,
                                wheels=_va_os.path.join(stg, 'wheels'), extra_args=xargs, grace_s=grace, log=lg) or {}
            fs['gl'] = dict(meta(wd, 'gl_out.json'), budget_s=round(b_gl, 1), wall_s=round(_va_time.time() - t1, 1))
        else:
            fs['gl'] = {'status': 'skipped: no time left'}
        if _va_time.time() - t0 > left:
            fs['status'] = 'guard overrun: joint order kept'
            return {}, {}
        n = lambda d: sum(1 for v in d.values() if isinstance(v, dict) and any(x is not None for x in v.values()))
        fs.update(ice_mols=n(ice), gl_mols=n(gl), status='ok')
        return ice, gl
    except Exception:
        fs['status'] = 'failed: joint order kept'
        fs['error'] = _va_tb.format_exc()[-1500:]
        return {}, {}
    finally:
        fs['seconds'] = round(_va_time.time() - t0, 1)
        fs['log_tail'] = [x[-600:] for x in logs[-4:]]
        if tmp:
            _sh.rmtree(tmp, ignore_errors=True)


def _va_z(vals):
    """z inside the list with pandas semantics (sample std): missing, fewer than 2 values or std 0 give 0."""
    ok = [v is not None and isinstance(v, (int, float)) and _va_math.isfinite(v) for v in vals]
    xs = [float(v) for v, o in zip(vals, ok) if o]
    if len(xs) < 2:
        return [0.0] * len(vals)
    mu = sum(xs) / len(xs)
    sd = _va_math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))
    if not sd > 1e-9:
        return [0.0] * len(vals)
    return [((float(v) - mu) / sd) if o else 0.0 for v, o in zip(vals, ok)]


def _va_fuse(smis, joint, ice_d, gl_d):
    """Order (indices into smis, best first) by w_joint x joint + w_ice x z_ice + w_gl x z_gl; ties keep the joint
    order. Also returns z_ice, z_gl and the fused values."""
    wj, wi, wg = (float(x) for x in VA_FWD_W)
    zi = _va_z([(ice_d or {}).get(s) for s in smis])
    zg = _va_z([(gl_d or {}).get(s) for s in smis])
    f = [wj * float(a) + wi * b + wg * c for a, b, c in zip(joint, zi, zg)]
    return sorted(range(len(smis)), key=lambda i: (-f[i], i)), zi, zg, f


_va_key_cache = {}


def _va_ik14(smi):
    if smi not in _va_key_cache:
        k = None
        try:
            from rdkit import Chem, RDLogger
            RDLogger.DisableLog('rdApp.*')
            mol = Chem.MolFromSmiles(smi)
            k = Chem.MolToInchiKey(mol)[:14] if mol is not None else None
        except Exception:
            k = None
        _va_key_cache[smi] = k or ('smiles', smi)
    return _va_key_cache[smi]


def _va_place(lst, smi, ik, pos):
    """Our structure at rank pos (1-based), the fork's entries in order around it, one per ik14, 25 kept."""
    keys = [_va_ik14(s) for s in lst]
    if ik in keys[:pos]:
        return list(lst), 'already_above'
    how = 'inserted'
    if ik in keys:
        smi, how = lst[keys.index(ik)], 'moved'     # move the fork's own string for that structure
    rest = [s for s, k in zip(lst, keys) if k != ik]
    out = rest[:pos - 1] + [smi] + rest[pos - 1:]
    return out[:25], how


def _va_run():
    import numpy as np
    import pandas as pd
    st = VA_STATE
    if not VA_ON:
        st['status'] = 'disabled'
        return
    t_sess = _VA_SESS_T0
    el = _VA_T0 - t_sess
    st['session'] = {'elapsed_h_at_entry': round(el / 3600, 3), 't0_source': _VA_SESS_SRC}
    if el > float(VA_SESSION_END_S):
        st['status'] = f'skipped: notebook elapsed {el / 3600:.2f} h > {float(VA_SESSION_END_S) / 3600:.2f} h'
        return
    late = el > float(VA_LATE_AFTER_S)
    min_seeds = max(int(VA_MIN_SEEDS), int(VA_LATE_MIN_SEEDS)) if late else int(VA_MIN_SEEDS)
    score_conf = str(VA_LATE_SCORE_CONFIG) if late else str(VA_SCORE_CONFIG)
    fwd_on = bool(VA_FWD) and el <= float(VA_FWD_SKIP_AFTER_S)
    st['session'].update(late_path=late, min_seeds=min_seeds, score_config=score_conf,
                         fwd=('on' if fwd_on else ('skipped: elapsed' if VA_FWD else 'off')))
    rerun = _va_is_rerun()
    exercise = bool(VA_COMMIT_EXERCISE) and not rerun
    work, comp = _VA_WORK, _va_comp()
    sub_path = _va_os.path.join(work, 'submission.csv')
    before = open(sub_path, 'rb').read()
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    strat_sub = _va_os.path.join(work, 'submission_pre_strat.csv')
    weak, have_ev, have_ext, info = _va_weak(work, strat_sub if _va_os.path.isfile(strat_sub) else sub_path, comp)
    st.update(rerun=rerun, exercise=exercise, molecules=len(sub), weak=len(weak), evidence=have_ev, extlib_file=have_ext,
              weak_source='submission_pre_strat.csv' if _va_os.path.isfile(strat_sub) else 'submission.csv')
    fwg = globals().get('_weak_group')
    if callable(fwg):
        try:
            fw = fwg(work)
            st['fork_weak_group'] = {'n': len(fw), 'same_as_ours': set(map(str, fw)) == weak}
        except Exception as exc:
            st['fork_weak_group'] = repr(exc)[:200]
    ids = [str(m) for m in sub.molecule_id]
    lists = {m: [t for t in x.split(';') if t] for m, x in zip(ids, sub.smiles)}
    # eligibility: the weak group; with VA_NW also every other listed molecule whose library_max < VA_NW_LIB_TAU (any
    # polarity; no evidence file: no non-weak molecule); without VA_NW the commit exercise takes every listed molecule
    nw_on = bool(VA_NW)
    lmx, pol = (info.get('lm') or {}), (info.get('pol') or {})
    tau_nw = float(VA_NW_LIB_TAU)
    branch = {}
    for m in ids:
        if not lists[m]:
            continue
        if m in weak:
            if bool(VA_WEAK):
                branch[m] = 'weak'
        elif nw_on and info.get('lm') is not None and not lmx.get(m, 0.0) >= tau_nw:
            branch[m] = 'nonweak'
        elif exercise and not nw_on and bool(VA_WEAK):
            branch[m] = 'weak'
    elig = [m for m in ids if m in branch]
    st['eligible'] = len(elig)
    if nw_on:
        nwm = [m for m in elig if branch[m] == 'nonweak']
        st['nw'] = {'control': bool(VA_NW_CONTROL), 'eligible_weak': len(elig) - len(nwm), 'eligible_nonweak': len(nwm),
                    'nonweak_negative_only': sum(1 for m in nwm if pol.get(m) == 'neg'),
                    'nonweak_dual': sum(1 for m in nwm if pol.get(m) == 'dual'),
                    'nonweak_positive_only': sum(1 for m in nwm if pol.get(m) == 'pos'),
                    'protected': sum(1 for m in ids if lists[m] and m not in branch and m not in weak),
                    'weak_on': bool(VA_WEAK),
                    't2': float(VA_NW_T2), 't3': 0.0 if exercise else float(VA_NW_T3)}
    if not elig:
        st['status'] = 'no eligible molecule: fork submission kept'
        return
    mass = _va_neutral(comp)
    tier = _VATier(_va_find_dataset())
    st['tier_shards'] = len(tier.files)
    mode = str(VA_MODE)
    assert mode in ('rank2', 'rank3', 'replace', 'control2'), mode
    t_e4 = None if VA_E4_P is None else float(VA_E4_P)
    assert t_e4 is None or not (bool(VA_NW_CONTROL) or mode == 'control2'), 'VA_E4_P with a control arm'
    t_ins = 0.0 if exercise else float(VA_T)
    t_rep = 0.0 if exercise else max(0.5, float(VA_T1))
    t_fb = (0.0 if exercise else float(VA_T2)) if VA_T2 is not None else None
    t_nw2, t_nw3 = float(VA_NW_T2), (0.0 if exercise else float(VA_NW_T3))
    t_min = lambda m: min(t_nw2, t_nw3) if branch.get(m) == 'nonweak' else t_ins
    new, acts, dec, ps = dict(lists), {}, [], []
    replaced = set()
    wins, masses = {}, {}
    for m in elig:
        M = mass.get(m)
        if M is None or not np.isfinite(M):
            acts['no_mass'] = acts.get('no_mass', 0) + 1
            continue
        masses[m] = M
    t_win = _va_time.time()
    raw = _va_windows(tier, masses, min_seeds)
    for m in elig:
        if m not in masses:
            continue
        w, p = _va_rank(tier, raw.pop(m, None))
        if w is None:
            acts['no_candidate'] = acts.get('no_candidate', 0) + 1
            continue
        wins[m] = (masses[m], w, p)
    st['windows'] = {'molecules': len(wins), 'rows': int(sum(len(v[1]) for v in wins.values())),
                     'seconds': round(_va_time.time() - t_win, 1)}
    if wins:
        nw = np.array([len(v[1]) for v in wins.values()])
        st['windows'].update(rows_median=int(np.median(nw)), rows_p90=int(np.percentile(nw, 90)), rows_max=int(nw.max()))
    kind = str(VA_SCORE)
    assert kind in ('nseeds', 'joint'), kind
    joint = _va_joint(wins, comp, st, t_sess, score_conf) if kind == 'joint' and wins else {}
    rk = _va_coll.Counter()
    ready = {}
    for m, (M, w, p) in wins.items():
        _va_check_time()
        js = None
        if kind == 'joint':
            j = joint.get(m)
            if j is not None:
                w = w.iloc[j[0]]
                p = float(j[1]) if j[1] is not None else p
                js = j[2]
                rk['joint'] += 1
            elif str(VA_JOINT_FALLBACK) == 'skip':
                rk['skipped'] += 1
                acts['joint_missing'] = acts.get('joint_missing', 0) + 1
                continue
            else:
                w = w[w.n_seeds.to_numpy() >= int(VA_FALLBACK_MIN_SEEDS)]      # the E1 ordering on its own rows
                if not len(w):
                    rk['skipped'] += 1
                    acts['no_candidate_fallback'] = acts.get('no_candidate_fallback', 0) + 1
                    continue
                rk['nseeds_fallback'] += 1
        ready[m] = (M, w, p, js)
    # va-joint2: ICEBERG + GLACIER re-order the joint top K of the molecules that pass the insert threshold
    # (p stays the joint p); fail closed to the joint order
    fwd_rows, fstat, fwd_top = [], _va_coll.Counter(), set()
    if bool(VA_FWD) and not fwd_on:
        st['fwd'] = {'status': f'skipped: notebook elapsed {el / 3600:.2f} h > {float(VA_FWD_SKIP_AFTER_S) / 3600:.2f} h'}
    if fwd_on and kind == 'joint':
        K = int(VA_FWD_K)
        # negative-only molecules: no ICEBERG / GLACIER (positive spectra only; dual molecules use their positive ones)
        todo = sorted([m for m, v in ready.items() if v[3] is not None and v[2] >= t_min(m) and len(v[1]) >= 2
                       and pol.get(m) != 'neg'], key=lambda m: -ready[m][2])
        if nw_on:
            st['nw']['fwd_todo'] = {'weak': sum(1 for m in todo if branch[m] == 'weak'),
                                    'nonweak': sum(1 for m in todo if branch[m] == 'nonweak'),
                                    'negative_only_skipped': sum(1 for m, v in ready.items() if pol.get(m) == 'neg'
                                                                 and v[3] is not None and v[2] >= t_min(m))}
        cands = {m: [str(x) for x in ready[m][1].smiles.iloc[:K]] for m in todo}
        ice, gl = _va_fwd(cands, comp, st, t_sess)
        for m in todo:
            M, w, p, js = ready[m]
            k = min(K, len(w))
            smis = cands[m]
            ice_d, gl_d = (ice.get(m) or {}), (gl.get(m) or {})
            cov = any(ice_d.get(x) is not None for x in smis) or any(gl_d.get(x) is not None for x in smis)
            order, zi, zg, f = _va_fuse(smis, js[:k], ice_d, gl_d)
            fstat['covered' if cov else 'uncovered'] += 1
            if order != list(range(k)):
                fstat['reordered'] += 1
                if order[0] != 0:
                    fstat['top_changed'] += 1
                    fwd_top.add(m)
                w = w.iloc[order + list(range(k, len(w)))]
                ready[m] = (M, w, p, js[order + list(range(k, len(w)))] if len(js) == len(w) else js)
            for pos, i in enumerate(order):
                fwd_rows.append({'molecule_id': m, 'joint_pos': i + 1, 'fused_pos': pos + 1, 'smiles': smis[i],
                                 'joint': round(float(js[i]), 6), 'ice': ice_d.get(smis[i]), 'gl': gl_d.get(smis[i]),
                                 'z_ice': round(zi[i], 6), 'z_gl': round(zg[i], 6), 'fused': round(f[i], 6),
                                 'p': round(p, 6)})
        st.setdefault('fwd', {})['fused'] = dict(fstat)
    # decisions, highest p first: a VA key goes to one test molecule only (VA_UNIQUE_KEYS); control structures exempt
    uniq = bool(VA_UNIQUE_KEYS)
    used, written, extra_todo = {}, {}, []
    ctl_nw = bool(VA_NW_CONTROL)
    keys_of = lambda L: [_va_ik14(x) for x in L]
    # E4-both: on only with joint p under the E5 config; the fork's own VT / AN2 insert keys of a molecule = keys at
    # ranks 1-2 of its final list (submission_pre_strat.csv, else submission.csv at cell entry) that its
    # submission_before_vt.csv list lacks (an AN2 key moved up from lower in that list is not caught)
    e4_on, e4_done, e4c = False, set(), _va_coll.Counter()
    if t_e4 is not None:
        e4_why = ('on' if kind == 'joint' and _va_os.path.basename(score_conf) == 'va_score_e5.yaml' else
                  f'off: needs the joint score under va_score_e5.yaml (score {kind}, config {score_conf})')
        e4_on = e4_why == 'on'
        st['e4'] = {'p': t_e4, 'nw_lib': float(VA_E4_NW_LIB), 'status': e4_why}
        _rd = lambda q: dict(pd.read_csv(q, dtype=str, keep_default_na=False).iloc[:, :2].values)
        _bv_p = _va_os.path.join(work, 'submission_before_vt.csv')
        e4_fin = _rd(strat_sub) if _va_os.path.isfile(strat_sub) else dict(zip(ids, sub.smiles))
        e4_bv = _rd(_bv_p) if e4_on and _va_os.path.isfile(_bv_p) else None
        st['e4'].update(final_list=('submission_pre_strat.csv' if _va_os.path.isfile(strat_sub) else 'submission.csv'),
                        before_vt=e4_bv is not None)

        def fork_ins(m):
            if e4_bv is None or m not in e4_bv:
                return set()
            ref = {_va_ik14(t) for t in str(e4_bv[m]).split(';') if t}
            return {k for k in (_va_ik14(t) for t in str(e4_fin.get(m, '')).split(';')[:2] if t) if k not in ref}
    e4_extra = {'rank2': 2, 'rank3': 3}.get(mode)      # weak VA rows 2.. stay right below the fork's leader
    e4_lib = float(VA_E4_NW_LIB)
    for m in (sorted(ready, key=lambda m: -ready[m][2]) if uniq else list(ready)):
        M, w, p, js = ready[m]
        _va_check_time()
        ps.append(p)
        smi, ik = str(w.smiles.iloc[0]), _va_ik14(str(w.smiles.iloc[0]))
        s1, s2 = int(w.n_seeds.iloc[0]), int(w.n_seeds.iloc[1]) if len(w) > 1 else 0
        L = lists[m]
        br = branch[m]
        claim = False
        e4_by = None
        if e4_on and p >= t_e4 and js is not None and m not in fwd_top and ik != _va_ik14(L[0]):
            if br == 'weak':
                e4_by = 'weak'
            elif ik in fork_ins(m):
                e4_by = 'vt_insert'
            elif not lmx.get(m, 0.0) >= e4_lib:
                e4_by = 'no_lib_hit'
            else:
                e4c['nonweak_blocked'] += 1
        if uniq and ik is not None and used.get(ik, m) != m:
            act = 'dup_key' if br == 'weak' else 'nw_dup_key'
        elif e4_by is not None:
            # E4-both: the VA top row to rank 1, the fork's list in order below it (its leader at rank 2)
            out, how = _va_place(L, smi, ik, 1)
            new[m], claim = out, True
            act = ('e4_rank1_' if br == 'weak' else 'nw_e4_rank1_') + how
            replaced.add(m)
            e4_done.add(m)
            e4c[e4_by] += 1
            written.setdefault(m, []).append(ik)
            if br == 'weak' and e4_extra is not None:
                extra_todo.append((m, e4_extra))
        elif br == 'nonweak':
            # VA-NW: v at rank 1-2 left; p >= t2 rank 2, t3 <= p < t2 rank 3 (moved up when lower); rank 1 never changes
            keys = keys_of(L)
            claim = True
            if ik in keys[:2]:
                act = 'nw_left_r%d' % (keys.index(ik) + 1)
            elif p >= t_nw2 or p >= t_nw3:
                pos = 2 if p >= t_nw2 else 3
                out, how = _va_place(L, smi, ik, pos)
                if how == 'already_above':
                    act = 'nw_left_r%d' % (keys.index(ik) + 1)
                else:
                    act = f'nw_rank{pos}_{how}'
                    if ctl_nw:
                        ks = set(keys)
                        ctl = next((c for c in VA_CONTROL_SMILES if _va_ik14(c) not in ks), None)
                        assert ctl is not None, 'no control structure outside the list'
                        out, _ = _va_place(L, ctl, _va_ik14(ctl), pos)
                    else:
                        written.setdefault(m, []).append(ik)
                    new[m] = out
            else:
                act, claim = 'nw_below_threshold', False
        elif ik == _va_ik14(L[0]):
            act, claim = 'agree', True
        elif mode == 'replace' and p >= t_rep:
            out, how = _va_place(L, smi, ik, 1)
            new[m], act, claim = out, 'replace_' + how, True
            replaced.add(m)
            if how != 'already_above':
                written.setdefault(m, []).append(ik)
        elif (mode == 'rank2' and p >= t_ins) or (mode == 'replace' and t_fb is not None and p >= t_fb):
            out, how = _va_place(L, smi, ik, 2)
            new[m], act, claim = out, 'rank2_' + how, True
            if how != 'already_above':
                written.setdefault(m, []).append(ik)
            if mode == 'rank2':
                extra_todo.append((m, 2))
        elif mode == 'rank3' and p >= t_ins:
            out, how = _va_place(L, smi, ik, 3)
            new[m], act, claim = out, 'rank3_' + how, True
            if how != 'already_above':
                written.setdefault(m, []).append(ik)
            extra_todo.append((m, 3))
        elif mode == 'control2' and p >= t_ins:
            # displacement control: a structure that can never be the answer at rank 2, on exactly the
            # molecules whose list the 'rank2' arm changes
            out2, _ = _va_place(L, smi, ik, 2)
            if out2 != L:
                keys = set(_va_ik14(x) for x in L)
                ctl = next((c for c in VA_CONTROL_SMILES if _va_ik14(c) not in keys), None)
                assert ctl is not None, 'no control structure outside the list'
                out, how = _va_place(L, ctl, _va_ik14(ctl), 2)
                new[m], act = out, 'control2_' + how
            else:
                act = 'control2_rank2_unchanged'
        else:
            act = 'below_threshold'
        if claim and uniq and ik is not None:
            used[ik] = m
        acts[act] = acts.get(act, 0) + 1
        dec.append({'molecule_id': m, 'mass': round(M, 5), 'n_window': int(len(w)), 's1': s1, 's2': s2,
                    'p': round(p, 4), 'action': act, 'ik14': ik if isinstance(ik, str) else None, 'branch': br,
                    'polarity': pol.get(m), 'lib_max': (None if lmx.get(m) is None or lmx.get(m) != lmx.get(m)
                                                        else round(float(lmx[m]), 4))})
    # row 4 (weak lists): VA rows 2..1+k at the ranks right below the row-1 insert, after every row-1 decision
    k_extra, ex = int(VA_WEAK_EXTRA), _va_coll.Counter()
    for m, pos0 in (extra_todo if k_extra > 0 else []):
        _va_check_time()
        w, L = ready[m][1], new[m]
        for j in range(1, 1 + k_extra):
            if j >= len(w):
                ex['no_row'] += 1
                continue
            smi2 = str(w.smiles.iloc[j])
            ik2 = _va_ik14(smi2)
            if ik2 is None:
                ex['no_key'] += 1
                continue
            if uniq and used.get(ik2, m) != m:
                ex['dup_key'] += 1
                continue
            out, how = _va_place(L, smi2, ik2, pos0 + j)
            ex[how] += 1
            if how != 'already_above':
                L = out
                written.setdefault(m, []).append(ik2)
            if uniq:
                used[ik2] = m
        new[m] = L
    if k_extra > 0:
        st['weak_extra'] = dict(ex, k=k_extra)
    # swap guard (begin): the swap cell stacked after this one (sanpier 0.531, rank-1 swap) takes a challenger only from
    # strings the e160 cell scored for that molecule (V10, V9, CP, V11 dicts keyed by SMILES; exported as
    # _C2_E160_STATE). A string we inserted is normally absent there; if one is present, the list is taken back.
    _sw = globals().get('_C2_E160_STATE')
    if isinstance(_sw, dict):
        _sd = [d if isinstance(d, dict) else {} for d in (_sw.get(n) for n in ('_v10_out', '_v9_out', '_cp_out', '_v11_out'))]
        sg = _va_coll.Counter()
        for m in ids:
            if new[m] == lists[m]:
                continue
            sg['changed'] += 1
            _old = set(lists[m])
            _hit = [s for s in new[m] if s not in _old and any(isinstance(d.get(m), dict) and s in d[m] for d in _sd)]
            if not _hit:
                continue
            sg['reverted'] += 1
            new[m] = list(lists[m])
            written.pop(m, None)
            replaced.discard(m)
            e4_done.discard(m)
            for d in dec:
                if d['molecule_id'] == m:
                    acts[d['action']] = acts.get(d['action'], 0) - 1
                    d['action_before_guard'], d['action'] = d['action'], 'swap_scored_kept'
                    acts['swap_scored_kept'] = acts.get('swap_scored_kept', 0) + 1
        st['swap_guard'] = dict(sg, checked=True)
    # swap guard (end)
    _va_check_time()
    if kind == 'joint':
        st['ranked'] = dict(rk)
    st['actions'] = acts
    st['p_quantiles'] = [round(float(v), 4) for v in np.quantile(ps, [0.1, 0.5, 0.9, 1.0])] if ps else None
    changed = [m for m in ids if new[m] != lists[m]]
    st['changed'] = len(changed)
    _ch = set(changed)
    st['inserted_n_seeds'] = {str(k): v for k, v in sorted(_va_coll.Counter(
        d['s1'] for d in dec if d['molecule_id'] in _ch).items(), reverse=True)}
    if nw_on:
        nw = st['nw']
        for b in ('weak', 'nonweak'):
            db = [d for d in dec if d['branch'] == b]
            nw[b] = {'decided': len(db), 'no_window': sum(1 for m in elig if branch[m] == b) - len(db),
                     'changed': sum(1 for m in changed if branch.get(m) == b),
                     'actions': dict(_va_coll.Counter(d['action'] for d in db))}
        a_nw = [d['action'][3:] for d in dec if d['branch'] == 'nonweak']
        nw['placement'] = {'rank2': sum(1 for a in a_nw if a.startswith('rank2_')),
                           'rank3': sum(1 for a in a_nw if a.startswith('rank3_')),
                           'inserted': sum(1 for a in a_nw if a.endswith('_inserted')),
                           'moved': sum(1 for a in a_nw if a.endswith('_moved')),
                           'left': sum(1 for a in a_nw if a.startswith('left_')),
                           'below': a_nw.count('below_threshold'), 'dup_key': a_nw.count('dup_key')}
        nw['nonweak']['changed_by_polarity'] = dict(_va_coll.Counter(
            pol.get(m) for m in changed if branch.get(m) == 'nonweak'))
        if e4_on:
            nw['placement']['e4_rank1'] = sum(1 for a in a_nw if a.startswith('e4_rank1_'))
    if 'e4' in st:
        st['e4'].update(promoted=len(e4_done), by=dict(e4c))
    # checks: same ids and order, 1..25 entries, no empty / separator-bearing entry, rank 1 kept unless replaced
    res = pd.DataFrame({'molecule_id': sub.molecule_id, 'smiles': [';'.join(new[m]) for m in ids]})
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id), 'ids / order'
    for m in ids:
        L = new[m]
        assert 1 <= len(L) <= 25 or not lists[m], f'list length {m}'
        assert all(s and ';' not in s and ',' not in s for s in L), f'bad entry {m}'
        if m not in replaced and lists[m]:
            assert L[0] == lists[m][0], f'rank 1 changed {m}'
        if m not in branch:
            assert L == lists[m], f'list outside the eligible set changed {m}'
    _wk = _va_coll.Counter(k for v in written.values() for k in set(v))
    assert not uniq or all(c == 1 for c in _wk.values()), 'a VA key written for two molecules'
    assert not any(branch.get(m) == 'nonweak' for m in replaced - e4_done), 'non-weak rank 1 replaced'
    assert all(_va_ik14(new[m][1]) == _va_ik14(lists[m][0]) for m in e4_done), 'E4: the fork leader not at rank 2'
    st['rank1_changed'] = sum(1 for m in ids if lists[m] and new[m][0] != lists[m][0])
    assert open(sub_path, 'rb').read() == before, 'submission.csv changed while the cell ran'
    for d in dec:
        d['written'] = written.get(d['molecule_id'])
    with open(_va_os.path.join(work, 'va_insert_decisions.json'), 'w') as fh:
        _va_json.dump(dec, fh)
    if fwd_rows:
        pd.DataFrame(fwd_rows).to_csv(_va_os.path.join(work, 'va_joint2_top10.csv'), index=False)
    if not changed:
        st['status'] = 'no list changed: fork submission kept'
        return
    _va_check_time()
    tmp = sub_path + '.va_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert list(chk.molecule_id) == list(sub.molecule_id) and list(chk.smiles) == list(res.smiles), 'staged file differs'
    with open(_va_os.path.join(work, 'submission_pre_va.csv'), 'wb') as fh:
        fh.write(before)
    _va_os.replace(tmp, sub_path)
    st['status'] = 'applied'


try:
    _va_run()
except Exception as _va_exc:
    VA_STATE['status'] = 'failed: fork submission kept'
    VA_STATE['error'] = _va_tb.format_exc()[-2000:]
    _va_tb.print_exc()
    try:
        _va_t = _va_os.path.join(_VA_WORK, 'submission.csv.va_tmp')
        if _va_os.path.exists(_va_t):
            _va_os.remove(_va_t)
    except Exception:
        pass
VA_STATE['seconds'] = round(_va_time.time() - _VA_T0, 1)
VA_STATE['config'] = {'mode': VA_MODE, 'score': VA_SCORE, 't': VA_T, 't1': VA_T1, 't2': VA_T2, 'win_ppm': list(VA_WIN_PPM),
                      'min_seeds': VA_MIN_SEEDS, 'fwd': VA_FWD, 'fwd_k': VA_FWD_K, 'fwd_w': list(VA_FWD_W),
                      'score_config': VA_SCORE_CONFIG, 'dataset': VA_DATASET, 'nw': VA_NW, 'nw_t2': VA_NW_T2,
                      'nw_t3': VA_NW_T3, 'nw_lib_tau': VA_NW_LIB_TAU, 'nw_control': VA_NW_CONTROL,
                      'weak_extra': VA_WEAK_EXTRA, 'weak': VA_WEAK, 'unique_keys': VA_UNIQUE_KEYS, 'e4_p': VA_E4_P,
                      'e4_nw_lib': VA_E4_NW_LIB}
try:
    with open(_va_os.path.join(_VA_WORK, 'va_insert_report.json'), 'w') as _va_fh:
        _va_json.dump(VA_STATE, _va_fh, indent=1, default=str)
except Exception:
    _va_tb.print_exc()
if 'joint' in VA_STATE:
    print('[va-joint]', _va_json.dumps({k: v for k, v in VA_STATE['joint'].items() if k != 'child'}, default=str)[:3000],
          _va_json.dumps((VA_STATE['joint'].get('child') or {}), default=str)[:1500], flush=True)
if VA_FWD:
    _va_f = dict(VA_STATE.get('fwd') or {})
    print('[va-joint2]', _va_json.dumps({'elapsed_h_at_entry': (VA_STATE.get('session') or {}).get('elapsed_h_at_entry'),
          'session': VA_STATE.get('session'), 'status': VA_STATE.get('status'), 'windows': VA_STATE.get('windows'),
          'joint': {k: (VA_STATE.get('joint') or {}).get(k) for k in ('status', 'scored', 'seconds')},
          'fwd': {k: v for k, v in _va_f.items() if k not in ('log_tail', 'pkgs')}, 'actions': VA_STATE.get('actions'),
          'changed': VA_STATE.get('changed'), 'rank1_changed': VA_STATE.get('rank1_changed'),
          'p_quantiles': VA_STATE.get('p_quantiles'), 'nw': VA_STATE.get('nw'), 'weak_extra': VA_STATE.get('weak_extra'),
          'seconds': VA_STATE.get('seconds')}, default=str)[:5000], flush=True)
if VA_NW:
    print('[va-nw]', _va_json.dumps({'status': VA_STATE.get('status'), 'control': bool(VA_NW_CONTROL),
          'exercise': VA_STATE.get('exercise'), 'elapsed_h_at_entry': (VA_STATE.get('session') or {}).get('elapsed_h_at_entry'),
          'nw': VA_STATE.get('nw'), 'weak_extra': VA_STATE.get('weak_extra'), 'changed': VA_STATE.get('changed'),
          'rank1_changed': VA_STATE.get('rank1_changed')}, default=str)[:4000], flush=True)
if VA_E4_P is not None:
    print('[va-e4]', _va_json.dumps({'status': VA_STATE.get('status'), 'e4': VA_STATE.get('e4'),
          'rank1_changed': VA_STATE.get('rank1_changed')}, default=str)[:2000], flush=True)
print('[va-insert]', _va_json.dumps({k: VA_STATE.get(k) for k in ('status', 'session', 'rerun', 'exercise', 'molecules', 'weak',
      'fork_weak_group', 'eligible', 'actions', 'changed', 'rank1_changed', 'inserted_n_seeds', 'p_quantiles', 'ranked',
      'nw', 'weak_extra', 'swap_guard', 'seconds')},
      default=str), flush=True)
'''


def _adduct_table() -> dict[str, tuple[int, float, int]]:
    from casmi.adducts import TEST_ADDUCTS

    return {k: (int(v.multiplier), float(v.shift), int(v.charge)) for k, v in TEST_ADDUCTS.items()}


def cell_source(cfg: dict, model: dict) -> str:
    """The appended cell: settings header (generated) + ``VA_CELL``."""
    head = [
        "# ===== Ours (VA insert): settings (generated by scripts/make_va_insert.py; edit here only) =====",
        f"# git {os.environ.get('VA_GIT_TAG') or _git_commit()}; model fitted by 'make_va_insert.py calibrate' "
        f"(features {', '.join(model['features'])})",
    ]
    for k, v in cfg.items():
        head.append(f"{k} = {v!r}")
    head.append(f"VA_MODEL = {pprint.pformat(model, sort_dicts=False, width=110)}")
    head.append(f"_VA_ADDUCTS = {pprint.pformat(_adduct_table(), sort_dicts=False, width=110)}")
    return "\n".join(head) + "\n" + VA_CELL.strip("\n") + "\n"


def load_model() -> dict:
    p = CALIB_DIR / "calib.json"
    if not p.is_file():
        kc.die(f"{p} missing: run 'python scripts/make_va_insert.py calibrate' first")
    return json.loads(p.read_text())["model"]


# ======================================================================================
# 3. notebook, Kaggle
# ======================================================================================

def fork_notebook(refresh: bool = False, base: str = "0527") -> tuple[dict, dict]:
    """The base notebook's source and metadata (pulled once, cached under dist/kaggle/va_insert/)."""
    b = BASES[base]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_p, meta_p = OUT_DIR / f"{b['cache']}.ipynb", OUT_DIR / f"{b['cache']}.meta.json"
    if refresh or not nb_p.is_file() or not meta_p.is_file():
        d = kc.get_v1("kernels/pull", {"userName": b["owner"], "kernelSlug": b["slug"]})
        nb_p.write_text(json.dumps(json.loads(d["blob"]["source"]), indent=1, ensure_ascii=True) + "\n",
                        encoding="utf-8")
        meta_p.write_text(json.dumps(d["metadata"], indent=1) + "\n")
    nb = json.loads(nb_p.read_text(encoding="utf-8"))
    meta = json.loads(meta_p.read_text())
    h = code_sha(nb)
    if not h.startswith(b["code_sha"]):
        kc.die(f"{base} base code sha256 {h[:16]} != expected {b['code_sha']} ({b['owner']}/{b['slug']} changed?)")
    return nb, meta


def _cfg(a: argparse.Namespace) -> dict:
    cfg = dict(DEFAULT_CFG)
    for k, v in (("VA_MODE", a.mode), ("VA_T", a.t), ("VA_T1", a.t1), ("VA_T2", a.t2), ("VA_SCORE", a.score),
                 ("VA_BUDGET_S", a.budget), ("VA_JOINT_BUDGET_S", getattr(a, "joint_budget", None)),
                 ("VA_FWD_BUDGET_S", getattr(a, "fwd_budget", None)), ("VA_MIN_SEEDS", getattr(a, "min_seeds", None)),
                 ("VA_DATASET", getattr(a, "dataset", None)), ("VA_SCORE_CONFIG", getattr(a, "score_config", None))):
        if v is not None:
            cfg[k] = v
    if getattr(a, "fwd", False):
        cfg["VA_FWD"] = True
    if getattr(a, "nw", False) or getattr(a, "nw_control", False):
        cfg["VA_NW"] = True
        cfg["VA_WEAK_EXTRA"] = 2           # row 4 of docs/FABLE_LEVERS_1207C.md goes with every VA-NW arm
    if getattr(a, "nw_control", False):
        cfg["VA_NW_CONTROL"] = True
    if getattr(a, "no_weak", False):
        cfg["VA_WEAK"] = False             # VA-NW only: the weak group keeps the fork's lists
    for k, v in (("VA_NW_T2", getattr(a, "nw_t2", None)), ("VA_NW_T3", getattr(a, "nw_t3", None)),
                 ("VA_WEAK_EXTRA", getattr(a, "weak_extra", None)), ("VA_E4_P", getattr(a, "e4_p", None)),
                 ("VA_E4_NW_LIB", getattr(a, "e4_nw_lib", None))):
        if v is not None:
            cfg[k] = v
    if cfg["VA_E4_P"] is not None:
        if cfg["VA_NW_CONTROL"] or cfg["VA_MODE"] == "control2":
            kc.die("--e4-p does not go with a control arm (--nw-control / --mode control2)")
        if cfg["VA_SCORE"] != "joint" or os.path.basename(str(cfg["VA_SCORE_CONFIG"])) != "va_score_e5.yaml":
            kc.die("--e4-p needs --score joint --score-config configs/va_score_e5.yaml (the E5 p)")
    if a.win:
        lo, hi = (float(x) for x in a.win.split(","))
        cfg["VA_WIN_PPM"] = (lo, hi)
    if a.no_exercise:
        cfg["VA_COMMIT_EXERCISE"] = False
    return cfg


def build(cfg: dict, model: dict, commit_mode: str | None = None, base: str = "0527", plain: bool = False) -> dict:
    """The base's cells unchanged plus our cell (``plain``: no cell, the base alone). ``commit_mode`` ('fast' or
    'smoke') rewrites the one line ``COMMIT_MODE = 'smoke'`` of the base's configuration cell (the scoring rerun
    ignores it: the base sets ``RUN_PIPELINE = IS_RERUN or COMMIT_MODE != 'fast'``); nothing else changes."""
    nb, _ = fork_notebook(base=base)
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["source"] = _src(c)
    edited = []
    if commit_mode is not None:
        assert commit_mode in ("fast", "smoke"), commit_mode
        line0 = "COMMIT_MODE = 'smoke'         #"
        hits = [i for i, c in enumerate(out["cells"]) if c["cell_type"] == "code" and line0 in c["source"]]
        assert len(hits) == 1 and out["cells"][hits[0]]["source"].count(line0) == 1, hits
        line1 = f"COMMIT_MODE = '{commit_mode}'".ljust(len(line0) - 1) + "#"
        if line1 != line0:
            out["cells"][hits[0]]["source"] = out["cells"][hits[0]]["source"].replace(line0, line1)
            edited = hits
    if not plain:
        cell = _code(cell_source(cfg, model))
        cell["id"] = "va-insert"
        out["cells"].append(cell)
    for i, c in enumerate(out["cells"]):
        c.setdefault("metadata", {})
        c["id"] = c.get("id") or f"c{i:02d}"
    b = BASES[base]
    out.setdefault("metadata", {})["va_insert"] = {
        "base": base, "fork": f"{b['owner']}/{b['slug']}", "fork_code_sha256": code_sha(nb),
        "fork_cells": len(nb["cells"]), "appended": 0 if plain else 1, "edited_fork_cells": edited,
        "commit_mode": commit_mode or "fork default (smoke)", "git": _git_commit()}
    n = len(nb["cells"])
    same = [_src(a) == _src(b) for a, b in zip(out["cells"][:n], nb["cells"])]
    assert [i for i, ok in enumerate(same) if not ok] == edited
    if not edited:
        assert code_sha({"cells": out["cells"][:n]}) == code_sha(nb)
    for i in edited:   # exactly one line differs
        a, b = _src(nb["cells"][i]).splitlines(), _src(out["cells"][i]).splitlines()
        assert len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
    return out


def _nb_cfg(nb: dict) -> dict:
    """The settings header of an already-built notebook's appended cell (KEY = literal lines)."""
    import ast

    cfg = {}
    cells = [c for c in nb["cells"] if c.get("id") == "va-insert"] or nb["cells"][-1:]   # a swap cell may follow it
    for line in _src(cells[-1]).splitlines():
        k, sep, v = line.partition(" = ")
        if sep and k in DEFAULT_CFG:
            cfg[k] = ast.literal_eval(v)
    return cfg


def write(a: argparse.Namespace) -> tuple[Path, dict]:
    if getattr(a, "nb", None):     # an already-built notebook, pushed exactly as it is on disk
        path = Path(a.nb).resolve()
        nb = json.loads(path.read_text(encoding="utf-8"))
        vi = nb.get("metadata", {}).get("va_insert", {})
        if vi.get("base", "0527") != a.base or path.stem != a.slug or vi.get("appended") != 1:
            kc.die(f"{path.name}: base {vi.get('base', '0527')} / appended {vi.get('appended')} does not match "
                   f"--base {a.base} --slug {a.slug}")
        nb_base, _ = fork_notebook(base=a.base)
        n = len(nb_base["cells"])
        if code_sha({"cells": nb["cells"][:n]}) != code_sha(nb_base) and not vi.get("edited_fork_cells"):
            kc.die(f"{path.name}: base cells differ from the {a.base} base")
        kc.say(f"using {path.relative_to(ROOT)} as built ({len(nb['cells'])} cells, git {vi.get('git')})")
        return path, _nb_cfg(nb)
    cfg = _cfg(a)
    base, plain = getattr(a, "base", "0527"), bool(getattr(a, "plain", False))
    nb = build(cfg, load_model(), getattr(a, "commit_mode", None), base=base, plain=plain)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{a.slug}.ipynb"
    if plain:
        path.write_text(json.dumps(nb, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
        kc.say(f"wrote {path.relative_to(ROOT)}: the {base} base unchanged ({len(nb['cells'])} cells, code sha256 "
               f"{code_sha(nb)[:16]})")
        return path, cfg
    src = _src(nb["cells"][-1])
    for bad in ("/home/", "/root/"):
        if bad in src:
            kc.die(f"appended cell would contain a local path ({bad})")
    if "\u2014" in src:
        kc.die("appended cell contains an em-dash")
    compile(src, "va_insert_cell", "exec")
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    ed = nb["metadata"]["va_insert"]["edited_fork_cells"]
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells ({base} base + 1; edited base cells {ed}, "
           f"COMMIT_MODE {nb['metadata']['va_insert']['commit_mode']}), config {cfg}")
    return path, cfg


SWAP_GUARD_ANCHOR = "    _va_check_time()\n    if kind == 'joint':\n        st['ranked'] = dict(rk)\n"


def swap_guard_block() -> str:
    """The VA cell's swap guard (from '# swap guard (begin)' to '# swap guard (end)', whole lines)."""
    a = VA_CELL.index("    # swap guard (begin)")
    b = VA_CELL.index("    # swap guard (end)\n") + len("    # swap guard (end)\n")
    assert VA_CELL[b:].startswith(SWAP_GUARD_ANCHOR)
    return VA_CELL[a:b]


def stack_swap(nb: dict) -> dict:
    """The full stack: a built VA notebook (base cells + the 'va-insert' cell last, or the NLC stack of one from
    scripts/make_nlc_cell.py stack) plus sanpier's 0.531 rank-1 swap, from scripts/make_swap.py's checked pieces:
    the one export line in the packed e160 cell's ``finally:`` block (cell 36) and the swap cell (sha256 pinned)
    appended LAST, after NLC and the VA insert. Every other cell unchanged, except that the VA cell gets the swap
    guard block (``swap_guard_block``) if it was built before it. VA-inserted rows cannot be swap challengers: a
    challenger needs a finite V10 / V9 / CP / V11 score, those dicts hold only strings the e160 cell scored (its
    top-25 lists and the AN2 pick, before our cell runs), and the guard takes back any VA list that inserted one."""
    import make_swap as ms

    out = json.loads(json.dumps(nb))
    vi = out.get("metadata", {}).get("va_insert") or {}
    base = vi.get("base", "0527")
    assert base == "0527" and vi.get("appended") == 1, (base, vi.get("appended"))
    nb_base, _ = fork_notebook(base=base)
    n = len(nb_base["cells"])
    assert out["cells"][-1].get("id") == "va-insert", "the VA cell must be last before the swap"
    assert not any(c.get("id") == ms.SWAP_CELL_ID for c in out["cells"]), "already has the swap cell"
    i = ms.mr.E160_INDEX
    out["cells"][i]["source"] = ms.patch_e160_cell(_src(out["cells"][i]))
    out["cells"].append(ms.mr._code(ms.swap_cell_source(), ms.SWAP_CELL_ID))
    changed = [j for j in range(n) if _src(out["cells"][j]) != _src(nb_base["cells"][j])]
    assert changed == [i], changed
    va = n + [c.get("id") for c in out["cells"][n:]].index("va-insert")
    old_va, guard = _src(out["cells"][va]), swap_guard_block()
    if guard not in old_va:
        assert old_va.count(SWAP_GUARD_ANCHOR) == 1, "VA cell: swap guard anchor"
        out["cells"][va]["source"] = old_va.replace(SWAP_GUARD_ANCHOR, guard + SWAP_GUARD_ANCHOR)
    assert _src(out["cells"][va]).replace(guard, "") == _src(nb["cells"][va]).replace(guard, "")
    assert [_src(c) for c in out["cells"][n:va]] == [_src(c) for c in nb["cells"][n:va]], "NLC cell changed"
    assert _src(out["cells"][-1]) == ms.swap_cell_source()
    vi["edited_fork_cells"] = sorted(set(vi.get("edited_fork_cells") or []) | {i})
    vi["swap_guard"] = True
    out["metadata"]["swap"] = {"swap_cell_index": len(out["cells"]) - 1, "patched_fork_cells": [i],
                               "swap_cell_sha256": ms.SWAP_CELL_SHA, "stacked_on": [c.get("id") for c in out["cells"][n:-1]],
                               "source": "sanpier/casmi26-lb-0-531-neural-rank-1-swap cell 41 verbatim + e160 export line "
                                         "(scripts/make_swap.py)", "git": _git_commit()}
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id") or "cell", "exec")
    return out


def push(a: argparse.Namespace) -> int:
    if a.plain:
        kc.die("push --plain is not supported: fork the base with scripts/fork_public.py push")
    own = kc.owner(a.owner)
    path, cfg = write(a)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = fork_notebook(base=a.base)
    tier = str(cfg.get("VA_DATASET", VA_DATASET))
    if kc.dataset_status(own, tier) != "READY":
        kc.die(f"dataset {own}/{tier} is not READY")
    datasets = list(meta["datasetDataSources"])
    if f"{own}/{tier}" not in datasets:
        datasets.append(f"{own}/{tier}")
    for ds in [x.strip() for x in a.extra_datasets.split(",") if x.strip()]:
        ref = ds if "/" in ds else f"{own}/{ds}"
        if kc.dataset_status(*ref.split("/", 1)) != "READY":
            kc.die(f"dataset {ref} is not READY")
        if ref not in datasets:
            datasets.append(ref)
    # Kaggle derives a new kernel's slug from its title: "CASMI26 0527 VA insert r3" -> casmi26-0527-va-insert-r3,
    # "CASMI26 e160 VA joint" -> casmi26-e160-va-joint
    pre = f"casmi26-{a.base}-va-"
    title = f"CASMI26 {a.base} VA " + a.slug[len(pre):].replace("-", " ") if a.slug.startswith(pre) else a.slug
    body = {"slug": f"{own}/{a.slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": datasets,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    t_try = time.time()
    while True:
        d = kc.rpc("kernels.KernelsApiService", "SaveKernel", body, timeout=300)
        problems = {k: d.get(k) for k in ("error", "invalidTags", "invalidDatasetSources",
                                           "invalidCompetitionSources", "invalidKernelSources") if d.get(k)}
        busy = "session count" in str(problems.get("error", "")).lower()
        if busy and time.time() - t_try < a.retry_gpu_s:
            kc.say(f"  {problems['error']} - retry in {max(180.0, a.retry_every_s):.0f} s "
                   f"({time.time() - t_try:.0f} s waited)")
            time.sleep(max(180.0, a.retry_every_s))     # the account is rate-limited (HTTP 429): >= 180 s
            continue
        break
    if problems:
        kc.die(f"SaveKernel: {problems}")
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')} (session {d.get('kernelSessionId')})")
    runs = OUT_DIR / "pushes.jsonl"
    with runs.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"slug": a.slug, "base": a.base, "version": ver, "session": d.get("kernelSessionId"),
                             "cfg": {k: cfg.get(k) for k in ("VA_MODE", "VA_T", "VA_T1", "VA_T2", "VA_WIN_PPM", "VA_SCORE",
                                                             "VA_MIN_SEEDS", "VA_FWD", "VA_DATASET", "VA_SCORE_CONFIG",
                                                             "VA_NW", "VA_NW_CONTROL", "VA_WEAK_EXTRA", "VA_WEAK", "VA_E4_P",
                                                             "VA_E4_NW_LIB")},
                             "datasets": datasets,
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, default=str) + "\n")
    kc.say(f"  {len(datasets)} datasets, kernel sources {meta['kernelDataSources']}, GPU {body['machineShape']}, "
           f"docker {'pinned to the base' if 'dockerImage' in body else 'default'}")
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": a.slug})["metadata"]
        kc.say(f"  kernel metadata: docker {pm.get('dockerImage')}, private {pm.get('isPrivate')}, "
               f"internet {pm.get('enableInternet')}, machine {pm.get('machineShape')}")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    t0 = time.time()
    st = kc.wait_kernel(own, a.slug, timeout_s=a.timeout, poll_s=max(180.0, float(a.poll)))
    kc.say(f"kernel {own}/{a.slug} v{ver}: {st} after {time.time() - t0:.0f} s")
    if a.fetch:
        fetch(own, f"v{ver}", a.slug)
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, tag: str, slug: str = SLUG) -> Path:
    import re

    import requests

    dest = ROOT / "dist" / "kaggle" / "output" / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    keep = re.compile(r"^(submission[^/]*\.csv|va_insert_[a-z]+\.json|va_joint\w*\.(json|csv|log)|000-v66ag-proof\.json|"
                      r"c2\w*_audit\.json|c2_real_dryrun\.csv|nlc\w*\.json)$")
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": own, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if not keep.match(name):
                continue
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / name).write_bytes(r.content)
                n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if "[va-insert]" in line or "[strat]" in line or "[c2" in line:
            kc.say("  " + line[:1500])
    sub = dest / "submission.csv"
    if sub.is_file():
        df = pd.read_csv(sub, dtype=str, keep_default_na=False)
        n_g = df["smiles"].map(lambda x: len([t for t in x.split(";") if t]))
        kc.say(f"submission.csv: {len(df)} rows, {df['molecule_id'].nunique()} ids, guesses {n_g.min()}..{n_g.max()}")
    return dest


def local(a: argparse.Namespace) -> int:
    """Run the appended cell on a local stand-in of /kaggle/working (VA_WORK_DIR) and /kaggle/input."""
    cfg = _cfg(a)
    src = cell_source(cfg, load_model())
    os.environ["VA_WORK_DIR"] = str(Path(a.work).resolve())
    os.environ["VA_INPUT_DIR"] = str(Path(a.input).resolve()) if a.input else str(Path(a.work).resolve())
    g: dict = {"__name__": "__main__", "IS_RERUN": bool(a.rerun), "NB_T0": time.time(), "COMP": Path(a.comp)}
    exec(compile(src, "va_insert_cell", "exec"), g)  # noqa: S102 - our own generated cell
    return 0 if str(g["VA_STATE"].get("status", "")).startswith(("applied", "no ")) else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("calibrate", "notebook", "push", "status", "fetch", "local", "pull-fork", "cancel",
                                   "stack-swap"))
    p.add_argument("--out", default=None, help="stack-swap: output notebook (default <nb stem>-swap.ipynb next to it)")
    p.add_argument("--session", type=int, default=None, help="cancel: kernelSessionId from dist/kaggle/va_insert/pushes.jsonl")
    p.add_argument("--owner", default=None)
    p.add_argument("--n-jobs", type=int, default=3)
    p.add_argument("--mode", default=None, choices=("rank2", "rank3", "replace", "control2"))
    p.add_argument("--slug", default=SLUG, help="kernel slug (one per E1 arm)")
    p.add_argument("--base", default="0527", choices=tuple(BASES),
                   help="base notebook: '0527' (our fork of kozykappa 0.527) or 'e160' (jnliang's public 0.526)")
    p.add_argument("--plain", action="store_true", help="notebook: write the base unchanged (no appended cell)")
    p.add_argument("--nb", default=None, help="push: this already-built notebook exactly as it is (no rebuild)")
    p.add_argument("--fwd", action="store_true", help="va-joint2: ICEBERG + GLACIER re-order the joint top 10")
    p.add_argument("--nw", action="store_true", help="VA-NW: also the non-weak molecules with library_max < 0.825 "
                   "(rank 2 at p >= 0.5, rank 3 at p >= 0.10); sets VA_WEAK_EXTRA = 2")
    p.add_argument("--nw-control", action="store_true", help="VA-NW control: methane at exactly the non-weak positions")
    p.add_argument("--nw-t2", type=float, default=None, help="VA_NW_T2 (non-weak rank 2 threshold)")
    p.add_argument("--nw-t3", type=float, default=None, help="VA_NW_T3 (non-weak rank 3 threshold)")
    p.add_argument("--no-weak", action="store_true", help="VA_WEAK = False: no insert in the weak group")
    p.add_argument("--weak-extra", type=int, default=None, help="VA_WEAK_EXTRA: VA rows 2.. below the weak row-1 insert")
    p.add_argument("--e4-p", type=float, default=None, help="E4-both: VA_E4_P, rank-1 promotion at E5 p >= this (0.7); "
                   "needs --score joint --score-config configs/va_score_e5.yaml")
    p.add_argument("--e4-nw-lib", type=float, default=None, help="VA_E4_NW_LIB: non-weak E4 without a fork VT / AN2 "
                   "insert of the key only when library_max < this (0.5)")
    p.add_argument("--fwd-budget", type=float, default=None, help="VA_FWD_BUDGET_S (guard of the ICEBERG + GLACIER step)")
    p.add_argument("--joint-budget", type=float, default=None, help="VA_JOINT_BUDGET_S (joint-score child)")
    p.add_argument("--min-seeds", type=int, default=None, help="VA_MIN_SEEDS (E5: 1)")
    p.add_argument("--dataset", default=None, help="VA_DATASET: the tier dataset (shards mass_XXXX.parquet + seeds.parquet)")
    p.add_argument("--score-config", default=None, help="VA_SCORE_CONFIG inside the code dataset (E5: configs/va_score_e5.yaml)")
    p.add_argument("--score", default=None, choices=("nseeds", "joint"), help="VA row ordering (E1 / E2)")
    p.add_argument("--budget", type=float, default=None, help="VA_BUDGET_S of the appended cell")
    p.add_argument("--extra-datasets", default="", help="comma-separated datasets to attach besides the fork's and ours")
    p.add_argument("--t", type=float, default=None)
    p.add_argument("--t1", type=float, default=None)
    p.add_argument("--t2", type=float, default=None)
    p.add_argument("--win", default=None, help="window lo,hi in ppm of (M_query - M_cand) / M_cand")
    p.add_argument("--no-exercise", action="store_true", help="commit run: do not force the insert path")
    p.add_argument("--commit-mode", default=None, choices=("fast", "smoke"),
                   help="rewrite the fork's COMMIT_MODE line (the scoring rerun runs in full either way)")
    p.add_argument("--retry-gpu-s", type=float, default=0.0)
    p.add_argument("--retry-every-s", type=float, default=300.0, help="GPU-cap retry interval (at least 180 s)")
    p.add_argument("--poll", type=float, default=180.0, help="--wait: status poll interval (at least 180 s)")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--timeout", type=float, default=9.5 * 3600)
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--work", default=None, help="local: stand-in for /kaggle/working")
    p.add_argument("--input", default=None, help="local: stand-in for /kaggle/input (holds the VA dataset dir)")
    p.add_argument("--comp", default=None, help="local: directory with test.parquet")
    p.add_argument("--rerun", action="store_true", help="local: behave as the scoring rerun")
    a = p.parse_args(argv)
    if a.cmd == "calibrate":
        return calibrate(a)
    if a.cmd == "cancel":
        if not a.session:
            kc.die("cancel needs --session (see dist/kaggle/va_insert/pushes.jsonl)")
        kc.say(str(kc.rpc("kernels.KernelsApiService", "CancelKernelSession", {"kernelSessionId": a.session})))
        return 0
    if a.cmd == "pull-fork":
        nb, meta = fork_notebook(refresh=True, base=a.base)
        kc.say(f"pulled {a.base} base {meta.get('ref')} v{meta.get('currentVersionNumber')}: {len(nb['cells'])} cells, "
               f"code sha256 {code_sha(nb)[:16]} (nothing pushed)")
        return 0
    if a.cmd == "notebook":
        write(a)
        return 0
    if a.cmd == "stack-swap":
        if not a.nb:
            kc.die("stack-swap needs --nb (a built VA notebook, or its NLC stack)")
        src = Path(a.nb)
        out = stack_swap(json.loads(src.read_text(encoding="utf-8")))
        dest = Path(a.out) if a.out else src.with_name(f"{src.stem}-swap.ipynb")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(out, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
        kc.say(f"wrote {dest}: {len(out['cells'])} cells, swap cell last, e160 cell {out['metadata']['swap']['patched_fork_cells']} "
               f"patched; push with: python scripts/make_va_insert.py push --nb {dest} --slug {dest.stem} "
               f"--extra-datasets casmi-code,casmi-encoder-models --wait --fetch")
        return 0
    if a.cmd == "push":
        return push(a)
    if a.cmd == "status":
        own = kc.owner(a.owner)
        st, msg = kc.kernel_status(own, a.slug)
        kc.say(f"{own}/{a.slug}: {st} {msg}")
        return 0
    if a.cmd == "fetch":
        fetch(kc.owner(a.owner), a.version_tag, a.slug)
        return 0
    if not a.work or not a.comp:
        kc.die("local needs --work and --comp")
    return local(a)


if __name__ == "__main__":
    sys.exit(main())
