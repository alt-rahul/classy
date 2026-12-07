"""E2 / E4 (docs/FABLE_PLAN_1207.md): joint score for virtual-analog (VA) window rows, its
calibration on a weak-group-like mixed set, and the rank-1 replacement check.

Stages (outputs in ``data/processed/va_score/``)::

    python scripts/fit_va_score.py encode  [--threads 3]   # E1 encoder (tta) on the C3h queries
    python scripts/fit_va_score.py windows                  # compact-tier windows + encoder scores
    python scripts/fit_va_score.py fit --oof-model joint    # E2: cross-fitted joint score, C3h / C3e
    python scripts/fit_va_score.py calib                    # p(top VA row correct) on C3h + C2-NP 60/40
    python scripts/fit_va_score.py e4                       # E4 rank-1 replacement under strong agreement
    python scripts/fit_va_score.py export --window "[-4,8]" --model joint   # configs/va_score.yaml

Results of 2026-12-07 (window -4..+8 ppm, cross-fitted by fold, 3,250 molecules):
C3h top-1 0.212 (n_seeds, n_pairs, PubMed ordering) -> 0.280 (joint); C3e 0.335 -> 0.411.

The C3h world (truth and every Tanimoto >= 0.75 neighbour masked, effective seed counts, the
truth as a virtual row) and the simulated timsTOF query mass come from
``scripts/make_va_insert.py`` (E1 calibration; imported, not modified), so E1 and E2 measure on
the same windows.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from casmi import paths  # noqa: E402
from casmi.config import Config  # noqa: E402

OUT = paths.PROCESSED / "va_score"
VALPACK = paths.PROCESSED / "va" / "valpack"
ENC_PATH = paths.MODELS / "encoder" / "v1" / "encoder_e1_focal_con.pt"


def _log():
    from casmi.log import get_logger
    return get_logger("fit_va_score")


# ======================================================================================
# encode: molecule embeddings of the C3h queries (test-schema frames, encode_frame, tta)
# ======================================================================================

def stage_encode(a: argparse.Namespace) -> int:
    import torch

    from casmi import encoder as E
    from casmi.io import mass_tables

    log = _log()
    cfg = Config()
    torch.set_num_threads(a.threads)
    model = E.EncoderModel.load(ENC_PATH, "cpu")
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {k: [] for k in ("molecule_id", "M", "z", "logits")}
    t0 = time.time()
    for slug in ("np_tims", "np_other"):
        q = pd.read_parquet(VALPACK / f"queries_{slug}.parquet")
        mt = mass_tables(q, cfg)[0]
        for i0 in range(0, len(mt), a.chunk):
            mc = mt.iloc[i0:i0 + a.chunk].reset_index(drop=True)
            qq = q[q["molecule_id"].isin(set(mc["molecule_id"]))].reset_index(drop=True)
            e = model.encode_frame(qq, cfg, mc)
            parts["molecule_id"].append(np.asarray(e["molecule_id"]).astype(str))
            parts["M"].append(mc.set_index("molecule_id").loc[e["molecule_id"], "M"].to_numpy(np.float64))
            parts["z"].append(e["z"])
            parts["logits"].append(e["logits"])
            log.info("encoded %s %d/%d molecules (%.0f s)", slug, i0 + len(mc), len(mt), time.time() - t0)
    d = {k: np.concatenate(v) for k, v in parts.items()}
    np.savez(OUT / "enc_c3h_tta.npz", **d)
    log.info("wrote %s: %d molecules in %.0f s", OUT / "enc_c3h_tta.npz", len(d["molecule_id"]), time.time() - t0)
    return 0


# ======================================================================================
# windows: compact-tier rows near the simulated query mass, with C3h / C3e / full counts
# ======================================================================================

WIN_PPM = 10.5      # rows kept around the simulated query mass (evaluation windows lie inside)


def _masks(m: pd.DataFrame) -> dict[str, dict[str, list[int]]]:
    """Seed ids masked per molecule: C3h (truth keys + Tanimoto >= 0.75 neighbours, the E1
    definition) and C3e (truth keys only)."""
    import make_va_insert as vi

    _, masked_h = vi.c3h_frame()
    seeds = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "ik14"])
    ik2sid: dict[str, list[int]] = {}
    for s, k in zip(seeds["seed_id"].to_numpy(), seeds["ik14"].to_numpy()):
        ik2sid.setdefault(k, []).append(int(s))
    masked_e = {}
    for x in m.itertuples(index=False):
        ex = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
        masked_e[str(x.molecule_id)] = sorted({s for k in ex for s in ik2sid.get(k, ())})
    return {"c3h": masked_h, "c3e": masked_e}


def _truth(m: pd.DataFrame, masked: dict[str, list[int]]) -> pd.DataFrame:
    """``make_va_insert.truth_rows`` plus the preferred allowed seed and its lowest rule code
    (the tier's ``seed_id`` / ``rule`` convention)."""
    import make_va_insert as vi

    t = vi.truth_rows(m, masked)
    V = paths.PROCESSED / "validation"
    hits = pd.read_parquet(V / "va_holdout_hits.parquet")
    sd = pd.read_parquet(paths.PROCESSED / "va_inputs" / "seeds.parquet", columns=["seed_id", "pri"])
    pri = dict(zip(sd["seed_id"].astype(int), sd["pri"].astype(int)))
    by_mkey = {k: g for k, g in hits.groupby(hits["mkey"].astype(str))}
    by_ik = {k: g for k, g in hits.groupby(hits["ik14"].astype(str))}
    seed_, rule_ = [], []
    for x in m.itertuples(index=False):
        grp = set(str(x.ik14_group).split(";")) | {str(x.ik14)}
        parts = ([by_mkey[str(x.mkey)]] if str(x.mkey) in by_mkey else []) + \
            [by_ik[k] for k in sorted(grp) if k in by_ik]
        cand = pd.concat(parts, ignore_index=True) if parts else hits.iloc[:0]
        own = cand[cand["ik14"].isin(grp) & ~cand["seed_id"].isin(set(masked[str(x.molecule_id)]))]
        rules: dict[int, set] = {}
        for s, rl in zip(own["seed_id"], own["rules"]):
            rules.setdefault(int(s), set()).update(int(r) for r in str(rl).split(";") if r != "")
        if rules:
            best = min(rules, key=lambda s: (pri.get(s, s), s))
            seed_.append(best)
            rule_.append(min(rules[best]))
        else:
            seed_.append(-1)
            rule_.append(-1)
    t["v_seed"] = seed_
    t["v_rule"] = rule_
    return t


def _delta_counts(W: pd.DataFrame, masked: dict[str, list[int]], prods: pd.DataFrame
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Seeds and seed-rule pairs that the masked seeds contribute to each window row
    (``make_va_insert.windows`` logic)."""
    by_seed = {s: g for s, g in prods.groupby("seed_id")}
    dn: dict[str, dict] = {}
    for mid, sids in masked.items():
        acc: dict[str, list[int]] = {}
        for s in sids:
            g = by_seed.get(s)
            if g is None:
                continue
            for k, nr in zip(g["ik14"], g["n_rules"]):
                a_ = acc.setdefault(k, [0, 0])
                a_[0] += 1
                a_[1] += int(nr)
        dn[mid] = acc
    ds = np.zeros(len(W), np.int64)
    dp = np.zeros(len(W), np.int64)
    for i, (mid, k) in enumerate(zip(W["molecule_id"].to_numpy(), W["ik14"].to_numpy())):
        a_ = dn.get(mid, {}).get(k)
        if a_:
            ds[i], dp[i] = a_
    return ds, dp


def stage_windows(a: argparse.Namespace) -> int:
    """One row per (molecule, compact-tier row within WIN_PPM of the simulated query mass)
    plus one virtual truth row per molecule (its C3h / C3e seed counts), with the E1 encoder
    scores (con, fpcos, bern; tta). Writes windows.parquet and molecules.parquet."""
    import torch

    import make_va_insert as vi
    from casmi import chem, va
    from casmi import encoder as E

    log = _log()
    cfg = Config()
    t0 = time.time()
    m, _ = vi.c3h_frame()
    masks = _masks(m)
    prods = vi.masked_products(m, masks["c3h"], a.n_jobs)
    truths = {w: _truth(m, masks[w]) for w in ("c3h", "c3e")}
    # E1's simulated query mass (same rng draw as make_va_insert.windows)
    tims = m[m["set"] == "NP-TIMS"]
    err = ((tims["query_mass"] - tims["mono_mass"]) / tims["mono_mass"] * 1e6).to_numpy()
    rng = np.random.default_rng(int(cfg.seed))
    e = np.where(m["set"] == "NP-TIMS", (m["query_mass"] - m["mono_mass"]) / m["mono_mass"] * 1e6,
                 rng.choice(err, len(m)))
    m = m.assign(e_sim=e, q_sim=m["mono_mass"] * (1 + e * 1e-6))
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    seeds = tier.seeds()
    rate = tier.rule_np_rate()
    W = tier.windows((m["q_sim"] / (1 + WIN_PPM * 1e-6)).to_numpy(), (m["q_sim"] / (1 - WIN_PPM * 1e-6)).to_numpy())
    q = W["_q"].to_numpy()
    W["molecule_id"] = m["molecule_id"].to_numpy()[q]
    W["ppm"] = (m["q_sim"].to_numpy()[q] - W["mono_mass"]) / W["mono_mass"] * 1e6
    W["virtual"] = False
    for w in ("c3h", "c3e"):
        ds, dp = _delta_counts(W, masks[w], prods)
        W[f"n_seeds_{w}"] = W["n_seeds"].to_numpy() - ds
        W[f"n_pairs_{w}"] = W["n_pairs"].to_numpy() - dp
    keys = {r.molecule_id: set(r.keys.split(";")) for r in truths["c3h"].itertuples(index=False)}
    W["is_truth"] = [k in keys[mid] for mid, k in zip(W["molecule_id"], W["ik14"])]
    log.info("window rows %d (%.0f s)", len(W), time.time() - t0)
    # virtual truth rows: the truth structure with its masked-world counts
    tr = pd.concat([pd.read_parquet(paths.PROCESSED / "validation" / f"truth_{s}.parquet",
                                    columns=["molecule_id", "smiles"]) for s in ("np_tims", "np_other")])
    smi = dict(zip(tr["molecule_id"].astype(str), tr["smiles"].astype(str)))
    th, te = truths["c3h"].set_index("molecule_id"), truths["c3e"].set_index("molecule_id")
    V = pd.DataFrame({"molecule_id": m["molecule_id"].astype(str).to_numpy()})
    V["ik14"] = m["ik14"].astype(str).to_numpy()
    V["smiles"] = [smi[x] for x in V["molecule_id"]]
    V["mono_mass"] = m["mono_mass"].to_numpy()
    V["ppm"] = m["e_sim"].to_numpy()
    V["virtual"] = True
    V["is_truth"] = True
    V["n_seeds"] = 0
    V["n_pairs"] = 0
    for w, t in (("c3h", th), ("c3e", te)):
        V[f"n_seeds_{w}"] = t.loc[V["molecule_id"], "v_seeds"].to_numpy()
        V[f"n_pairs_{w}"] = t.loc[V["molecule_id"], "v_pairs"].to_numpy()
        V[f"seed_{w}"] = t.loc[V["molecule_id"], "v_seed"].to_numpy()
        V[f"rule_{w}"] = t.loc[V["molecule_id"], "v_rule"].to_numpy()
    W["seed_c3h"] = W["seed_c3e"] = W["seed_id"].astype(np.int64)
    W["rule_c3h"] = W["rule_c3e"] = W["rule"].astype(np.int64)
    cols = ["molecule_id", "ik14", "smiles", "mono_mass", "ppm", "virtual", "is_truth", "n_seeds", "n_pairs",
            "n_seeds_c3h", "n_pairs_c3h", "n_seeds_c3e", "n_pairs_c3e", "seed_c3h", "seed_c3e", "rule_c3h", "rule_c3e"]
    A = pd.concat([W[cols], V[cols]], ignore_index=True)
    pub = seeds["pubmed_count"].astype(np.float64)
    for w in ("c3h", "c3e"):
        sid, rl = A[f"seed_{w}"].to_numpy(np.int64), A[f"rule_{w}"].to_numpy(np.int64)
        A[f"tb_{w}"] = np.where(sid >= 0, np.log1p(np.maximum(pub[np.clip(sid, 0, len(pub) - 1)], 0.0)), 0.0)
        A[f"rate_{w}"] = np.where(rl >= 0, rate[np.clip(rl, 0, len(rate) - 1)], np.nan)
    A = A.sort_values(["molecule_id", "virtual", "ik14"], kind="mergesort").reset_index(drop=True)
    log.info("rows with the virtual truths: %d; distinct smiles %d", len(A), A["smiles"].nunique())
    # fingerprints (the encoder's convention: chem.morgan_fps, standardised fp_mol)
    usmi = np.sort(A["smiles"].astype(str).unique())
    fp, ok = chem.morgan_fps(list(usmi), cfg, n_jobs=a.n_jobs)
    log.info("fingerprints: %d (%d failed) in %.0f s", len(usmi), int((~ok).sum()), time.time() - t0)
    fi = np.searchsorted(usmi, A["smiles"].astype(str).to_numpy())
    # encoder scores per molecule
    torch.set_num_threads(a.threads)
    model = E.EncoderModel.load(ENC_PATH, "cpu")
    enc = np.load(OUT / "enc_c3h_tta.npz", allow_pickle=False)
    erow = {str(k): i for i, k in enumerate(enc["molecule_id"])}
    proba = 1.0 / (1.0 + np.exp(-enc["logits"].astype(np.float64)))
    sc = {k: np.full(len(A), np.nan) for k in ("con", "fpcos", "bern")}
    mids = A["molecule_id"].to_numpy()
    bounds = np.flatnonzero(np.r_[True, mids[1:] != mids[:-1], True])
    for b0, b1 in zip(bounds[:-1], bounds[1:]):
        i = erow.get(str(mids[b0]))
        if i is None:
            continue
        pk = fp[fi[b0:b1]]
        s = model.score(enc["z"][i], proba[i], pk, cfg)
        good = ok[fi[b0:b1]]
        for k in sc:
            v = np.asarray(s[k], np.float64)
            sc[k][b0:b1] = np.where(good, v, np.nan)
    for k, v in sc.items():
        A[f"enc_{k}"] = v.astype(np.float32)
    A["fp_ok"] = ok[fi]
    A = A.drop(columns=["smiles"])
    A.to_parquet(OUT / "windows.parquet", index=False)
    m.to_parquet(OUT / "molecules.parquet", index=False)
    log.info("wrote %s (%d rows) in %.0f s", OUT / "windows.parquet", len(A), time.time() - t0)
    return 0


# ======================================================================================
# fit: cross-fitted conditional logit over the window rows (E2)
# ======================================================================================

WORLDS = ("c3h", "c3e", "c2")
ENC = ("con", "fpcos", "bern")
FAMILY = ("ls", "lpp", "rate", "tb")
ZS = ("z_con", "z_fpcos", "z_bern")
PPM = ("ppm", "ppm2")
SETS = {   # feature subsets compared in the report
    "n_seeds": ("ls",),
    "family": FAMILY,
    "encoder": ZS,
    "n_seeds+ppm": ("ls", *PPM),
    "family+ppm": (*FAMILY, *PPM),
    "ls+z": ("ls", *ZS),
    "joint": (*FAMILY, *ZS),
    "joint_no_tb": ("ls", "lpp", "rate", *ZS),
    "joint+ppm": (*FAMILY, *ZS, *PPM),
}


def world_rows(A: pd.DataFrame, world: str, lo: float, hi: float, rate_fill: float) -> pd.DataFrame:
    """Candidate rows per molecule in a world: compact rows with >= 2 (effective) seeds inside
    [lo, hi] ppm of the simulated query mass, plus the virtual truth row in C3h / C3e; z-scores
    of the encoder inside that window. World c2: full counts, no virtual row, molecules with a
    truth tautomer among the rows dropped (the E1 calibration world)."""
    if world == "c2":
        s, p = A["n_seeds"].to_numpy(), A["n_pairs"].to_numpy()
        tb, rate = A["tb_c3h"].to_numpy(), A["rate_c3h"].to_numpy()
        keep = ~A["virtual"].to_numpy()
    else:
        s, p = A[f"n_seeds_{world}"].to_numpy(), A[f"n_pairs_{world}"].to_numpy()
        tb, rate = A[f"tb_{world}"].to_numpy(), A[f"rate_{world}"].to_numpy()
        keep = np.ones(len(A), bool)
    ppm = A["ppm"].to_numpy()
    keep &= (s >= 2) & (ppm >= lo) & (ppm <= hi)
    D = pd.DataFrame({"molecule_id": A["molecule_id"].to_numpy()[keep], "ik14": A["ik14"].to_numpy()[keep],
                      "virtual": A["virtual"].to_numpy()[keep], "is_truth": A["is_truth"].to_numpy()[keep],
                      "n_seeds": s[keep].astype(np.float64), "n_pairs": p[keep].astype(np.float64),
                      "tb": tb[keep].astype(np.float64), "rate": rate[keep].astype(np.float64),
                      "ppm": ppm[keep].astype(np.float64)})
    for k in ENC:
        D[f"enc_{k}"] = A[f"enc_{k}"].to_numpy(np.float64)[keep]
    if world == "c2":
        bad = set(D.loc[D["is_truth"], "molecule_id"])
        D = D[~D["molecule_id"].isin(bad)].reset_index(drop=True)
    return add_features(D, rate_fill)


def add_features(D: pd.DataFrame, rate_fill: float) -> pd.DataFrame:
    """Model features (``FEATS``) of window rows grouped by molecule_id (rows of a molecule
    contiguous or not). Same definitions as ``casmi.va_score.features``."""
    from casmi import va_score as vs

    return vs.features(D, rate_fill=rate_fill)


def _bounds(mid: np.ndarray) -> np.ndarray:
    return np.flatnonzero(np.r_[True, mid[1:] != mid[:-1], True])


def fit_clogit(X: np.ndarray, y: np.ndarray, mid: np.ndarray, l2: float = 1e-3) -> np.ndarray:
    """Conditional logit: maximise sum over molecules with a correct row of
    log sum_{correct} exp(s) - log sum_{all} exp(s), s = X w (rows grouped by ``mid``)."""
    from scipy.optimize import minimize

    o = np.argsort(mid, kind="mergesort")
    X, y, mid = X[o], y[o].astype(bool), mid[o]
    b = _bounds(mid)
    has = np.add.reduceat(y.astype(np.int64), b[:-1]) > 0
    rows = np.concatenate([np.arange(b0, b1) for b0, b1, h in zip(b[:-1], b[1:], has) if h])
    X, y, mid = X[rows], y[rows], mid[rows]
    b = _bounds(mid)
    starts = b[:-1]
    gid = np.repeat(np.arange(len(starts)), np.diff(b))
    n_g = len(starts)

    def f(w):
        s = X @ w
        mx = np.maximum.reduceat(s, starts)
        e = np.exp(s - mx[gid])
        za = np.add.reduceat(e, starts)
        et = np.where(y, e, 0.0)
        zt = np.add.reduceat(et, starts)
        ll = np.sum(np.log(zt) - np.log(za))
        pa = e / za[gid]
        pt = et / zt[gid]
        g = X.T @ (pt - pa)
        return -(ll / n_g) + l2 * float(w @ w), -(g / n_g) + 2 * l2 * w

    r = minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B")
    return r.x


def _exp_rr(above: int, tie: int, c: int, k: int = 25) -> tuple[float, float, float]:
    import make_va_insert as vi
    return vi._exp_rr(above, tie, c, k)


def rank_metrics(D: pd.DataFrame, score: np.ndarray, mols: np.ndarray) -> dict:
    """Mean top-1, top-5 and MRR@25 over ``mols`` (molecules without a correct row count 0);
    exact ties in random order (expected values)."""
    rr = t1 = t5 = 0.0
    mid = D["molecule_id"].to_numpy()
    y = D["is_truth"].to_numpy(bool)
    o = np.argsort(mid, kind="mergesort")
    mid, y, sc = mid[o], y[o], np.asarray(score, np.float64)[o]
    b = _bounds(mid)
    n_hit = 0
    for b0, b1 in zip(b[:-1], b[1:]):
        yy = y[b0:b1]
        if not yy.any():
            continue
        n_hit += 1
        ss = sc[b0:b1]
        best = ss[yy].max()
        above = int(np.sum(ss > best))
        tie = ss == best
        r_, a_, f_ = _exp_rr(above, int(tie.sum()), int((tie & yy).sum()))
        rr, t1, t5 = rr + r_, t1 + a_, t5 + f_
    n = len(mols)
    return {"n": n, "reach": round(n_hit / n, 4), "top1": round(t1 / n, 4), "top5": round(t5 / n, 4),
            "mrr": round(rr / n, 4)}


def baseline_score(D: pd.DataFrame, tb: bool = True) -> np.ndarray:
    """E1 ordering as one number: n_seeds, then n_pairs, then log1p(seed PubMed) (tb)."""
    return D["n_seeds"].to_numpy() * 1e7 + np.minimum(D["n_pairs"].to_numpy(), 9999) * 1e2 + \
        (np.minimum(D["tb"].to_numpy(), 99.0) if tb else 0.0)


def stage_fit(a: argparse.Namespace) -> int:
    log = _log()
    A = pd.read_parquet(OUT / "windows.parquet")
    m = pd.read_parquet(OUT / "molecules.parquet")
    fold = dict(zip(m["molecule_id"].astype(str), m["fold"].astype(int)))
    rate_fill = float(np.nanmedian(A["rate_c3h"].to_numpy()))
    report: dict = {"rate_fill": rate_fill, "windows": {}}
    oof_rows = []
    for lo, hi in ((-10.0, 10.0), (-4.0, 8.0)):
        wkey = f"[{lo:g},{hi:g}]"
        R: dict = {}
        Ds = {w: world_rows(A, w, lo, hi, rate_fill) for w in WORLDS}
        mols = m["molecule_id"].astype(str).to_numpy()
        for w in ("c3h", "c3e"):
            D = Ds[w]
            R[w] = {"rows_median": float(D.groupby("molecule_id").size().reindex(mols, fill_value=0).median()),
                    "n_seeds_tb": rank_metrics(D, baseline_score(D, True), mols),
                    "n_seeds_no_tb": rank_metrics(D, baseline_score(D, False), mols)}
        fits: dict = {}
        fos = {w: Ds[w]["molecule_id"].map(fold).to_numpy() for w in WORLDS}
        for name, cols in SETS.items():
            Dh = Ds["c3h"]
            X = Dh[list(cols)].to_numpy(np.float64)
            fo = fos["c3h"]
            oof = {w: np.zeros(len(Ds[w])) for w in WORLDS}
            ws = []
            for f in sorted(set(fold.values())):
                wv = fit_clogit(X[fo != f], Dh["is_truth"].to_numpy()[fo != f], Dh["molecule_id"].to_numpy()[fo != f])
                ws.append(wv)
                for w in WORLDS:
                    sel = fos[w] == f
                    oof[w][sel] = Ds[w].loc[sel, list(cols)].to_numpy(np.float64) @ wv
            wall = fit_clogit(X, Dh["is_truth"].to_numpy(), Dh["molecule_id"].to_numpy())
            fits[name] = {"cols": list(cols), "w": [round(float(v), 4) for v in wall],
                          "w_fold_sd": [round(float(v), 4) for v in np.std(ws, axis=0)]}
            for w in ("c3h", "c3e"):
                R[w][name] = rank_metrics(Ds[w], oof[w], mols)
            if name == a.oof_model:
                for w in WORLDS:
                    oof_rows.append(Ds[w].assign(world=w, window=wkey, score=oof[w]))
            log.info("%s %s: C3h %s | C3e %s", wkey, name, R["c3h"][name], R["c3e"][name])
        R["fits"] = fits
        report["windows"][wkey] = R
    out = OUT / "fit_report.json"
    out.write_text(json.dumps(report, indent=1) + "\n")
    pd.concat(oof_rows, ignore_index=True).to_parquet(OUT / "oof_scores.parquet", index=False)
    log.info("wrote %s", out)
    for wkey, R in report["windows"].items():
        for w in ("c3h", "c3e"):
            for k in ("n_seeds_tb", "n_seeds_no_tb", *SETS):
                log.info("%s %s %-14s %s", wkey, w, k, R[w][k])
    return 0


# ======================================================================================
# calib: p(top VA row correct) on a weak-group-like mix (C3h 60 / C2-NP 40)
# ======================================================================================

CALIB_FEATS = ("p_soft", "ls1", "lratio", "gap", "lnw")


def top_rows(O: pd.DataFrame, world: str, wkey: str, mols: np.ndarray) -> pd.DataFrame:
    """Per molecule of ``mols``: the best row of the world's window by the OOF joint score,
    whether it is correct, and its calibration features (n = 0 when the window is empty)."""
    from casmi import va_score as vs

    D = O[(O["world"] == world) & (O["window"] == wkey)]
    groups = {k: g for k, g in D.groupby("molecule_id", sort=True)}
    rows = []
    for mid in mols:
        g = groups.get(mid)
        r = {"molecule_id": mid, "world": world, "n": 0, "y": 0.0, "s1": 0, "s2max": 0, "s2run": 0}
        if g is not None and len(g):
            sc = g["score"].to_numpy(np.float64)
            o = np.argsort(-sc, kind="mergesort")
            x = vs.calib_features(g, sc)
            s = g["n_seeds"].to_numpy()
            r.update(n=len(g), y=float(g["is_truth"].to_numpy()[o[0]]), s1=int(s[o[0]]),
                     s2max=int(np.delete(s, o[0]).max()) if len(g) > 1 else 0,
                     s2run=int(s[o[1]]) if len(g) > 1 else 0, ik14=str(g["ik14"].to_numpy()[o[0]]), **x)
        rows.append(r)
    return pd.DataFrame(rows)


def _wlogit(X: np.ndarray, y: np.ndarray, w: np.ndarray):
    from sklearn.linear_model import LogisticRegression

    lr = LogisticRegression(C=10.0, max_iter=5000)
    ww = w / w.mean()
    lr.fit(np.r_[X, X], np.r_[np.ones(len(y)), np.zeros(len(y))], sample_weight=np.r_[ww * y, ww * (1 - y)])
    return lr


def mixed_set(O: pd.DataFrame, m: pd.DataFrame, wkey: str, share3: float = 0.6,
              mols: np.ndarray | None = None) -> pd.DataFrame:
    """C3h world (class 3, VA may be right) and C2 world (class 2, VA always wrong) molecules
    with weights share3 / (1 - share3) per cell, E1's mixture; molecules whose C2 window holds
    a truth tautomer are not in the C2 part."""
    mols = m["molecule_id"].astype(str).to_numpy() if mols is None else mols
    c3 = top_rows(O, "c3h", wkey, mols)
    D2 = O[(O["world"] == "c2") & (O["window"] == wkey)]
    A_ = pd.read_parquet(OUT / "windows.parquet", columns=["molecule_id", "ppm", "virtual", "is_truth", "n_seeds"])
    lo, hi = (float(v) for v in wkey.strip("[]").split(","))
    bad = set(A_.loc[(~A_["virtual"]) & A_["is_truth"] & (A_["n_seeds"] >= 2) & (A_["ppm"] >= lo) & (A_["ppm"] <= hi),
                     "molecule_id"])
    c2 = top_rows(O, "c2", wkey, np.array([x for x in mols if x not in bad]))
    c2["y"] = 0.0
    del D2
    c3["w"] = share3 / len(c3)
    c2["w"] = (1 - share3) / len(c2)
    fold = dict(zip(m["molecule_id"].astype(str), m["fold"].astype(int)))
    M = pd.concat([c3, c2], ignore_index=True)
    M["fold"] = [fold[x] for x in M["molecule_id"]]
    return M


def calibrate_mixed(M: pd.DataFrame) -> tuple[np.ndarray, dict]:
    """Cross-fitted (by fold) weighted logistic of y on CALIB_FEATS over molecules with a
    candidate; returns OOF p (0 for empty windows) and the all-data model."""
    A_ = M[M["n"] > 0]
    X = A_[list(CALIB_FEATS)].to_numpy(np.float64)
    y, w, f = A_["y"].to_numpy(), A_["w"].to_numpy(), A_["fold"].to_numpy()
    oof = np.zeros(len(A_))
    for k in sorted(set(f)):
        tr = f != k
        oof[~tr] = _wlogit(X[tr], y[tr], w[tr]).predict_proba(X[~tr])[:, 1]
    lr = _wlogit(X, y, w)
    p = np.zeros(len(M))
    p[(M["n"] > 0).to_numpy()] = oof
    return p, {"intercept": float(lr.intercept_[0]), "coef": {k: float(v) for k, v in zip(CALIB_FEATS, lr.coef_[0])}}


def reliability(M: pd.DataFrame, p: np.ndarray) -> list[dict]:
    bins = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]
    b = pd.cut(pd.Series(p), bins, right=False)
    out = []
    W = M["w"].sum()
    for iv, idx in pd.Series(np.arange(len(M))).groupby(b, observed=True):
        g = M.iloc[idx.to_numpy()]
        pp = p[idx.to_numpy()]
        out.append({"bin": f"[{iv.left:g},{min(iv.right, 1):g})", "n_c3h": int((g.world == "c3h").sum()),
                    "n_c2": int((g.world == "c2").sum()), "w_share": round(float(g.w.sum() / W), 4),
                    "mean_p": round(float(np.average(pp, weights=g.w)), 3),
                    "observed": round(float(np.average(g.y, weights=g.w)), 3)})
    return out


def precision_curve(M: pd.DataFrame, p: np.ndarray, ts=(0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
                    ) -> list[dict]:
    W = M["w"].sum()
    out = []
    for t in ts:
        f = p >= t
        sw = float(M["w"][f].sum())
        out.append({"t": t, "fire_share": round(sw / W, 4), "n_c3h": int((f & (M.world == "c3h")).sum()),
                    "n_c2": int((f & (M.world == "c2")).sum()),
                    "precision": round(float(np.sum(M["w"][f] * M["y"][f]) / sw), 3) if sw else None})
    return out


def stage_calib(a: argparse.Namespace) -> int:
    log = _log()
    O = pd.read_parquet(OUT / "oof_scores.parquet")
    m = pd.read_parquet(OUT / "molecules.parquet")
    rep: dict = {}
    rows = []
    for wkey in sorted(O["window"].unique()):
        M = mixed_set(O, m, wkey, 0.6)
        p, model = calibrate_mixed(M)
        M["p"] = p
        rep[wkey] = {"n_c3h": int((M.world == "c3h").sum()), "n_c2": int((M.world == "c2").sum()),
                     "model": model, "reliability": reliability(M, p), "precision": precision_curve(M, p)}
        # the same rule on n_seeds-ordered top rows (E1-like features only) for comparison
        for k, v in rep[wkey].items():
            log.info("%s %s: %s", wkey, k, v)
        rows.append(M.assign(window=wkey))
    (OUT / "calib_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    pd.concat(rows, ignore_index=True).to_parquet(OUT / "calib_rows.parquet", index=False)
    (OUT / "gain_report.json").write_text(json.dumps(
        {wkey: insert_gains(M) for wkey, M in zip(sorted(O["window"].unique()), rows)}, indent=1) + "\n")
    return 0


def insert_gains(M: pd.DataFrame) -> list[dict]:
    """Expected public-board gain of insert rules with the calibrated p (E1's ``board_gain``
    and scenarios: q 0.30, a3 0.02, r2 0.08, r3 0.04; transfer 1.0 / 0.5 / 0.0)."""
    import make_va_insert as vi

    A_ = M.assign(cell=np.where(M["world"] == "c3h", "C3h", "C2-NP"), top1=M["y"])
    A_ = A_[A_["n"] > 0].reset_index(drop=True)
    res = []
    for mode, ts in (("rank2", (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7)),
                     ("rank3", (0.05, 0.1, 0.2, 0.3, 0.5)), ("replace", (0.5, 0.6, 0.7, 0.8, 0.9))):
        for t in ts:
            for t2 in ((None,) if mode != "replace" else (None, 0.2)):
                r: dict = {"mode": mode, "t": t, "t2": t2}
                for name, sc in vi.SCENARIOS.items():
                    g = vi.board_gain(A_, A_["p"].to_numpy(), sc, mode, t, t2)
                    r[name] = round(g["gain"], 4)
                    r["share"], r["precision"] = round(g["share"], 4), round(g["precision"], 3)
                res.append(r)
    return res


# ======================================================================================
# gain_nw: VA-NW, the insert outside the weak group (rank 2 / rank 3 placement, rank 1 kept)
# ======================================================================================

NW_SCENARIOS = {   # non-weak fork: q rank-1 precision, r2 / r3 truth at rank 2 / 3 (FABLE_LEVERS_1207C row 1)
    "central": dict(q=0.6, r2=0.15, r3=0.03, a3=0.02, transfer=1.0),
    "pessimistic": dict(q=0.6, r2=0.15, r3=0.03, a3=0.05, transfer=0.5),
    "pessimistic_a3_0.15": dict(q=0.6, r2=0.15, r3=0.03, a3=0.15, transfer=0.5),
    "failure": dict(q=0.6, r2=0.15, r3=0.03, a3=0.02, transfer=0.0),
}


def nonweak_gain(M: pd.DataFrame, sc: dict, t2: float = 0.5, t3: float = 0.10, vt_overlap: float = 0.0
                 ) -> dict:
    """Expected change of reciprocal rank per molecule when our VA top row goes to rank 2
    (p >= t2) or rank 3 (t3 <= p < t2) of a non-weak fork list; rank 1 never changes.
    c = transfer x [our top row correct]. Class 3 (C3h world): rank 2 gains c(1 - a3)/2,
    rank 3 gains c(1 - a3)/3; when our row is wrong, the fork's rank-2 / rank-3 answers move
    down one place: - r2/6 - r3/12 (rank 2), - r3/12 (rank 3). ``vt_overlap``: share of our
    correct rows that the fork already holds at ranks 3-10 (taken at rank 5: the gain is then
    1/2 - 1/5 or 1/3 - 1/5). Class 2 (C2 world, our row never correct): the losses only."""
    p = M["p"].to_numpy(np.float64)
    c = M["y"].to_numpy(np.float64) * sc["transfer"]
    r2 = p >= t2
    r3 = (p >= t3) & ~r2
    base2, base3 = 0.5 - vt_overlap * 0.2, 1 / 3 - vt_overlap * 0.2
    g = np.where(r2, c * (1 - sc["a3"]) * base2 - (1 - c) * (sc["r2"] / 6 + sc["r3"] / 12),
                 np.where(r3, c * (1 - sc["a3"]) * base3 - (1 - c) * sc["r3"] / 12, 0.0))
    out = {}
    for w, cls in (("c3h", "class3"), ("c2", "class2")):
        f = (M["world"] == w).to_numpy()
        out[cls] = {"gain_per_molecule": round(float(g[f].mean()), 5),
                    "fire_rank2": round(float(r2[f].mean()), 4), "fire_rank3": round(float(r3[f].mean()), 4),
                    "precision_rank2": round(float(M["y"].to_numpy()[f & r2].mean()), 3) if (f & r2).any() else None,
                    "precision_rank3": round(float(M["y"].to_numpy()[f & r3].mean()), 3) if (f & r3).any() else None,
                    "n": int(f.sum())}
    return out


def stage_gain_nw(a: argparse.Namespace) -> int:
    """VA-NW gain check on the cross-fitted calibration rows: E2 (calib_rows.parquet, -4..+8
    ppm) and E5 (full/e5_calib_rows.parquet when present). Writes gain_nw_report.json."""
    log = _log()
    sets = {}
    C = pd.read_parquet(OUT / "calib_rows.parquet")
    sets["E2"] = C[C["window"] == E2_KEY].reset_index(drop=True)
    if (FULL_DIR / "e5_calib_rows.parquet").exists():
        sets["E5"] = pd.read_parquet(FULL_DIR / "e5_calib_rows.parquet")
    rep: dict = {"rule": "rank 2 if p >= 0.5, rank 3 if 0.10 <= p < 0.5, rank 1 unchanged",
                 "scenarios": NW_SCENARIOS}
    for name, M in sets.items():
        R = {}
        for sn, sc in NW_SCENARIOS.items():
            R[sn] = nonweak_gain(M, sc)
            R[sn + "+vt_overlap_0.3"] = nonweak_gain(M, sc, vt_overlap=0.3)
        # public board units for the doc's central eligible mix (20 class-3, 35 class-2 public molecules)
        for sn in list(R):
            R[sn]["board_20c3_35c2"] = round((20 * R[sn]["class3"]["gain_per_molecule"] +
                                              35 * R[sn]["class2"]["gain_per_molecule"]) / 124, 5)
        rep[name] = R
        for sn, r in R.items():
            log.info("%s %-30s class3 %+.4f class2 %+.4f board %+.5f", name, sn, r["class3"]["gain_per_molecule"],
                     r["class2"]["gain_per_molecule"], r["board_20c3_35c2"])
    (OUT / "gain_nw_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    log.info("wrote %s", OUT / "gain_nw_report.json")
    return 0


# ======================================================================================
# e4_both: rank-1 promotion (E4) with the E5 p, weak and non-weak fork scenarios
# ======================================================================================

E4B_GROUPS = {   # public molecules eligible per group and the fork leader's precision on fired molecules
    "weak": {"n3": 30, "n2": 20, "a3": 0.02, "a3_pess": 0.05, "r2": 0.08},
    "nonweak": {"n3": 20, "n2": 35, "a3": 0.05, "a3_pess": 0.15, "r2": 0.15},
}


def stage_e4_both(a: argparse.Namespace) -> int:
    """E4-both offline: fire rate and precision of 'VA top row to rank 1 when p >= t1 and the
    fork's leader is weak' with the E5 p (full/e5_calib_rows.parquet, cross-fitted) on the
    C3h 60 / C2 40 mix of the fast panel, the R8 list as the fork-leader stand-in (``r8_leaders``;
    leader weak = its calibrated p1 < t). The gain is counted over the rank-2 placement both
    groups already make at these p (weak insert, VA-NW): v from rank 2 to 1 gains
    0.5 x tau x [v right] and loses 0.5 x [fork leader right]; the fork's rank 2 keeps rank 3.
    Leader precision on fired molecules: class 2 = the stand-in's measured rate (and a stress
    value 0.6 = the non-weak q), class 3 = a3 of the group. Writes e4_both_report.json."""
    log = _log()
    M = pd.read_parquet(FULL_DIR / "e5_calib_rows.parquet")
    L = r8_leaders()
    Lk = L.set_index(["molecule_id", "world"])
    fast = set(L["molecule_id"])
    M = M[M["molecule_id"].isin(fast)].reset_index(drop=True)
    key = list(zip(M["molecule_id"], M["world"]))
    M["p1"] = Lk["p1"].reindex(key).to_numpy(np.float64)
    M["lead_ok"] = Lk["lead_ok"].reindex(key).fillna(False).to_numpy(bool).astype(np.float64)
    c3 = (M["world"] == "c3h").to_numpy()
    rep: dict = {"n_c3h": int(c3.sum()), "n_c2": int((~c3).sum()), "groups": E4B_GROUPS, "rules": []}
    for t1 in (0.6, 0.7, 0.8):
        for tl in (0.3, 0.5, 0.7, 1.01):
            f = ((M["p"] >= t1) & (M["p1"] < tl)).to_numpy()
            y, lo = M["y"].to_numpy(np.float64), M["lead_ok"].to_numpy()
            f3, f2 = f[c3].mean(), f[~c3].mean()
            prec3 = float(y[c3 & f].mean()) if (c3 & f).any() else float("nan")
            a2m = float(lo[~c3 & f].mean()) if (~c3 & f).any() else 0.0
            r: dict = {"p_ge": t1, "leader_p1_lt": tl, "fire_c3h": round(float(f3), 4), "fire_c2": round(float(f2), 4),
                       "n_fired_c3h": int((c3 & f).sum()), "n_fired_c2": int((~c3 & f).sum()),
                       "precision_c3h": round(prec3, 3), "fire_mix_60_40": round(float(0.6 * f3 + 0.4 * f2), 4),
                       "precision_mix_60_40": round(float(0.6 * f3 * prec3 / (0.6 * f3 + 0.4 * f2)), 3)
                       if f3 + f2 > 0 else None,
                       "leader_right_fired_c2": round(a2m, 3)}
            for g, G in E4B_GROUPS.items():
                for a2_name, a2 in (("a2_measured", a2m), ("a2_0.6", 0.6)):
                    for a3_name in ("a3", "a3_pess"):
                        a3 = G[a3_name]
                        # per class molecule: 0.5 x fire x (tau x precision - a)
                        num = G["n3"] * f3 * a3 + G["n2"] * f2 * a2
                        den = G["n3"] * f3 * (prec3 if np.isfinite(prec3) else 0.0)
                        tau_be = num / den if den > 0 else float("inf")
                        gains = {}
                        for tau in (0.2, 0.4, 0.7):
                            g3 = 0.5 * f3 * (tau * (prec3 if np.isfinite(prec3) else 0.0) - a3)
                            g2 = -0.5 * f2 * a2
                            gains[f"tau_{tau}"] = {"per_class3": round(float(g3), 5), "per_class2": round(float(g2), 5),
                                                   "board": round(float((G["n3"] * g3 + G["n2"] * g2) / 124), 5)}
                        r[f"{g}|{a2_name}|{a3_name}"] = {"tau_break_even": round(float(tau_be), 4), **gains}
            rep["rules"].append(r)
            log.info("p>=%.1f p1<%.2f: fire c3h %.4f c2 %.4f prec c3h %.3f leader-right c2 %.3f | weak tau* %.3f "
                     "board@0.4 %+.5f | nonweak tau* %.3f board@0.4 %+.5f", t1, tl, f3, f2, prec3, a2m,
                     r["weak|a2_measured|a3"]["tau_break_even"], r["weak|a2_measured|a3"]["tau_0.4"]["board"],
                     r["nonweak|a2_measured|a3"]["tau_break_even"], r["nonweak|a2_measured|a3"]["tau_0.4"]["board"])
    (OUT / "e4_both_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    log.info("wrote %s", OUT / "e4_both_report.json")
    return 0


# ======================================================================================
# e4: rank-1 replacement under strong agreement, against our R8 top-1 as the fork leader
# ======================================================================================

def r8_leaders() -> pd.DataFrame:
    """Per fast-panel molecule and world: our R8 list's top 5 (smiles, ik14), the leader's p and
    whether it is right. C2 world: the C2-NP out-of-fold list as is. C3h world: the same list
    without the truth and its Tanimoto >= 0.75 neighbours, p recomputed with R8's calibration
    (``sim_fork_merge.load_r8_records`` logic: molecule-level term back-solved)."""
    import sim_fork_merge as sfm

    coef = np.asarray(json.loads((paths.MODELS / "ranker" / "v1" / "meta.json").read_text())
                      ["calibration"]["coef"], np.float64)
    nb = pd.read_parquet(paths.PROCESSED / "validation" / "c3h_neighbours.parquet")
    drop: dict = {}
    for mk, ks in zip(nb["mkey"].astype(str), nb["ik14"].astype(str)):
        drop.setdefault(mk, set()).update(k for k in ks.split(";") if k)
    d = pd.read_parquet(paths.PROCESSED / "ranker" / "val_preds_C2-NP.parquet")
    d = d.sort_values(["set", "molecule_id", "rank"], kind="mergesort")
    rows = []
    for (st, mid), g in d.groupby(["set", "molecule_id"], sort=True):
        tr = g["is_truth"].to_numpy(bool)
        p = g["p_true"].to_numpy(np.float64)
        smi, ik = g["smiles"].astype(str).to_numpy(), g["ik14"].astype(str).to_numpy()
        rows.append({"molecule_id": str(mid), "world": "c2", "p1": float(p[0]), "lead_ok": bool(tr[0]),
                     "top5_smiles": list(smi[:5]), "top5_ik14": list(ik[:5])})
        sc = g["score"].to_numpy(np.float64)
        rk = g["rank"].to_numpy(np.float64)
        ispc = (g["source"].astype(str).to_numpy() == "pubchem").astype(np.float64)
        pp = np.clip(p, 1e-12, 1 - 1e-12)
        Mo = float(np.median(np.log(pp / (1 - pp)) - sfm._calib_partial(sc, rk, ispc, coef)))
        keep = ~(tr | g["ik14"].astype(str).isin(drop.get(str(g["mkey"].iloc[0]), set())).to_numpy())
        if keep.any():
            z = sfm._calib_partial(sc[keep], np.arange(1, keep.sum() + 1, dtype=np.float64), ispc[keep], coef) + Mo
            q1 = float(1.0 / (1.0 + np.exp(-np.clip(z[0], -35, 35))))
        else:
            q1 = 0.0
        rows.append({"molecule_id": str(mid), "world": "c3h", "p1": q1, "lead_ok": False,
                     "top5_smiles": list(smi[keep][:5]), "top5_ik14": list(ik[keep][:5])})
    return pd.DataFrame(rows)


def stage_e4(a: argparse.Namespace) -> int:
    from casmi import chem
    from casmi import encoder as E

    log = _log()
    cfg = Config()
    O = pd.read_parquet(OUT / "oof_scores.parquet")
    m = pd.read_parquet(OUT / "molecules.parquet")
    A = pd.read_parquet(OUT / "windows.parquet", columns=["molecule_id", "ik14", "virtual", "enc_con", "enc_fpcos",
                                                          "enc_bern"])
    L = r8_leaders()
    fast = np.array(sorted(L["molecule_id"].unique()))
    CR = pd.read_parquet(OUT / "calib_rows.parquet", columns=["molecule_id", "world", "window", "p"])
    # encoder scores of the leaders' top 5
    model = E.EncoderModel.load(ENC_PATH, "cpu")
    enc = np.load(OUT / "enc_c3h_tta.npz", allow_pickle=False)
    erow = {str(k): i for i, k in enumerate(enc["molecule_id"])}
    allsmi = sorted({s for v in L["top5_smiles"] for s in v})
    fp, ok = chem.morgan_fps(allsmi, cfg, n_jobs=a.n_jobs)
    fpi = {s: i for i, s in enumerate(allsmi)}
    lead_sc = []
    for x in L.itertuples(index=False):
        i = erow[x.molecule_id]
        idx = [fpi[s] for s in x.top5_smiles]
        if not idx:
            lead_sc.append({k: np.zeros(0) for k in ("con", "fpcos")})
            continue
        s = model.score(enc["z"][i], 1.0 / (1.0 + np.exp(-enc["logits"][i].astype(np.float64))), fp[idx], cfg)
        lead_sc.append({k: np.where(ok[idx], np.asarray(s[k], np.float64), np.nan) for k in ("con", "fpcos")})
    L["sc"] = lead_sc
    Lk = {(r.molecule_id, r.world): r for r in L.itertuples(index=False)}
    rep: dict = {}
    for wkey in sorted(O["window"].unique()):
        rep[wkey] = {}
        for share3 in (0.7, 0.6):
            M = mixed_set(O, m, wkey, share3, mols=fast)
            # spectrum agreement: VA top row first among {leader top 5, VA top 5} by mean z(con, fpcos)
            agree = np.zeros(len(M), bool)
            D = O[(O["window"] == wkey)]
            groups = {k: g for k, g in D.groupby(["molecule_id", "world"], sort=True)}
            for j, x in enumerate(M.itertuples(index=False)):
                g = groups.get((x.molecule_id, x.world))
                if g is None or not len(g):
                    continue
                g = g.sort_values("score", ascending=False, kind="mergesort").head(5)
                lr = Lk[(x.molecule_id, x.world)]
                con = np.r_[g["enc_con"].to_numpy(np.float64), lr.sc["con"]]
                fpc = np.r_[g["enc_fpcos"].to_numpy(np.float64), lr.sc["fpcos"]]
                from casmi.va_score import window_z
                zz = (window_z(con) + window_z(fpc)) / 2
                zz = np.where(np.isfinite(con) & np.isfinite(fpc), zz, -9.0)
                agree[j] = int(np.argmax(zz)) == 0
            M["agree"] = agree
            pc = CR[CR["window"] == wkey].set_index(["molecule_id", "world"])["p"]
            M["p"] = [float(pc.get((x.molecule_id, x.world), 0.0)) for x in M.itertuples(index=False)]
            M["p1"] = [Lk[(x.molecule_id, x.world)].p1 for x in M.itertuples(index=False)]
            M["lead_ok"] = [Lk[(x.molecule_id, x.world)].lead_ok for x in M.itertuples(index=False)]
            res = []
            W = M["w"].sum()
            gates = []
            for s2col in ("s2max", "s2run"):
                fam = (M["s1"] >= 3) & (M["s1"] >= 2 * M[s2col]) & (M["n"] > 0)
                for use_agree in (True, False):
                    gates.append(({"gate": f"family({s2col})" + ("+agree" if use_agree else "")},
                                  fam & (M["agree"] if use_agree else True)))
            for tp in (0.5, 0.7, 0.8):
                gates.append(({"gate": f"p_top>={tp}"}, M["p"] >= tp))
                gates.append(({"gate": f"p_top>={tp}+family(s2max)+agree"},
                              (M["p"] >= tp) & (M["s1"] >= 3) & (M["s1"] >= 2 * M["s2max"]) & M["agree"]))
            for gd, gm in gates:
                for t in (0.3, 0.5, 0.7, 1.01):
                    f = (gm & (M["p1"] < t)).to_numpy()
                    sw = float(M["w"][f].sum())
                    prec = float(np.sum(M["w"][f] * M["y"][f]) / sw) if sw else float("nan")
                    lost = float(np.sum(M["w"][f] * M["lead_ok"][f]) / sw) if sw else float("nan")
                    res.append({**gd, "lead_p1_lt": t, "fire": round(sw / W, 4),
                                "n_c3h": int((f & (M.world == "c3h")).sum()), "n_c2": int((f & (M.world == "c2")).sum()),
                                "precision": round(prec, 3), "leader_right_when_fired": round(lost, 3),
                                "net_per_fired": round(prec - lost, 3)})
            rep[wkey][f"c3h_share_{share3}"] = {"n_c3h": int((M.world == "c3h").sum()), "n_c2": int((M.world == "c2").sum()),
                                                "rules": res}
            for r in res:
                log.info("%s share %.1f %s", wkey, share3, r)
    (OUT / "e4_report.json").write_text(json.dumps(rep, indent=1) + "\n")
    return 0


# ======================================================================================
# E5 (reach extension): n_seeds >= 1 windows from the full tier (casmi-db-va)
# ======================================================================================

FULL_DIR = OUT / "full"
E5_WIN = (-4.0, 8.0)
E5_COLS = ["ik14", "smiles", "mono_mass", "seed_id", "rule", "n_seeds", "n_pairs"]


def _e5_bounds(q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lo_ppm, hi_ppm = E5_WIN       # ppm = (q - mono) / mono x 1e6 in [lo, hi]
    return q / (1 + hi_ppm * 1e-6), q / (1 + lo_ppm * 1e-6)


def stage_full_windows(a: argparse.Namespace) -> int:
    """Stream the full tier's shards (kernel output casmi-va-build-merge/va, one shard on disk
    at a time) and keep the rows within -4..+8 ppm of each C3h molecule's simulated query mass;
    count the rows in the windows of the visible test's 400 molecules (cost estimate)."""
    import pyarrow.parquet as pq

    import kaggle_common as kc
    import kaggle_job as kj
    from casmi.io import mass_tables, read_test

    log = _log()
    FULL_DIR.mkdir(parents=True, exist_ok=True)
    m = pd.read_parquet(OUT / "molecules.parquet")
    qm = m["q_sim"].to_numpy(np.float64)
    lo, hi = _e5_bounds(qm)
    tm = mass_tables(read_test(), Config())[0]
    tq = tm["M"].to_numpy(np.float64)
    tlo, thi = _e5_bounds(tq)
    files, _ = kj.list_output(kc.owner(), "casmi-va-build-merge")
    shards = sorted((f for f in files if (f.get("fileName") or "").startswith("va/mass_")), key=lambda f: f["fileName"])
    tmp = FULL_DIR / "_shard.parquet"
    parts, tcount, t0, nbytes = [], np.zeros(len(tq), np.int64), time.time(), 0
    for k, f in enumerate(shards):
        b = int(Path(f["fileName"]).stem.split("_")[1])
        sel = np.flatnonzero((hi >= b) & (lo < b + 10))
        tsel = np.flatnonzero((thi >= b) & (tlo < b + 10))
        if not len(sel) and not len(tsel):
            continue
        nbytes += kj._download(f["url"], tmp, None)
        t = pq.read_table(tmp, columns=E5_COLS).to_pandas()
        mass = t["mono_mass"].to_numpy()
        for i in sel:
            i0, i1 = np.searchsorted(mass, lo[i], "left"), np.searchsorted(mass, hi[i], "right")
            if i1 > i0:
                parts.append(t.iloc[i0:i1].assign(molecule_id=str(m["molecule_id"].iloc[i])))
        for i in tsel:
            tcount[i] += np.searchsorted(mass, thi[i], "right") - np.searchsorted(mass, tlo[i], "left")
        tmp.unlink()
        if k % 10 == 0:
            log.info("shard %s: %d parts, %.0f MB downloaded, %.0f s", f["fileName"], len(parts), nbytes / 1e6,
                     time.time() - t0)
    W = pd.concat(parts, ignore_index=True)
    W["ppm"] = (W["molecule_id"].map(dict(zip(m["molecule_id"], m["q_sim"]))) - W["mono_mass"]) / W["mono_mass"] * 1e6
    W.to_parquet(FULL_DIR / "rows.parquet", index=False)
    pd.DataFrame({"molecule_id": tm["molecule_id"], "M": tq, "n_rows": tcount}).to_parquet(
        FULL_DIR / "test_window_rows.parquet", index=False)
    log.info("full windows: %d rows for %d molecules, test windows %d rows; %.0f MB downloaded in %.0f s",
             len(W), W["molecule_id"].nunique(), int(tcount.sum()), nbytes / 1e6, time.time() - t0)
    return 0


def _e5_subset(m: pd.DataFrame, n: int) -> list[str]:
    rng = np.random.default_rng(int(Config().seed) + 5)
    ids = np.sort(m["molecule_id"].astype(str).to_numpy())
    return sorted(rng.choice(ids, min(n, len(ids)), replace=False).tolist())


def _score_mols(S: list[str], ctx: dict, a: argparse.Namespace) -> tuple[pd.DataFrame, dict]:
    """Rows of the molecules ``S`` (full/rows.parquet) with C3h-masked counts, virtual truth
    rows, tb, rate and encoder scores (fingerprints per chunk of ``--chunk`` molecules)."""
    import pyarrow.parquet as pq

    from casmi import chem

    log = _log()
    t0 = time.time()
    m, truth, smi, prods = ctx["m"], ctx["truth"], ctx["smi"], ctx["prods"]
    W = pq.read_table(FULL_DIR / "rows.parquet", filters=[("molecule_id", "in", S)]).to_pandas()
    W["molecule_id"] = W["molecule_id"].astype(str)
    W["ik14"] = W["ik14"].astype(str)
    mh = {k: v for k, v in ctx["masks"]["c3h"].items() if k in set(S)}
    ds, dp = _delta_counts(W, mh, prods)
    W["n_seeds_c3h"] = W["n_seeds"].to_numpy() - ds
    W["n_pairs_c3h"] = W["n_pairs"].to_numpy() - dp
    keys = {r.molecule_id: set(r.keys.split(";")) for r in truth.itertuples(index=False)}
    W["is_truth"] = [k in keys[mid] for mid, k in zip(W["molecule_id"], W["ik14"])]
    W["virtual"] = False
    T = truth.set_index("molecule_id").loc[S]
    ms = m.set_index("molecule_id").loc[S]
    V = pd.DataFrame({"molecule_id": S, "ik14": ms["ik14"].astype(str).to_numpy(), "smiles": [smi[x] for x in S],
                      "mono_mass": ms["mono_mass"].to_numpy(), "seed_id": T["v_seed"].to_numpy(),
                      "rule": T["v_rule"].to_numpy(), "n_seeds": 0, "n_pairs": 0,
                      "n_seeds_c3h": T["v_seeds"].to_numpy(), "n_pairs_c3h": T["v_pairs"].to_numpy(),
                      "is_truth": True, "virtual": True, "ppm": ms["e_sim"].to_numpy()})
    V = V[(V["n_seeds_c3h"] >= 1) & (V["ppm"] >= E5_WIN[0]) & (V["ppm"] <= E5_WIN[1])]
    A = pd.concat([W[V.columns.tolist()], V], ignore_index=True)
    del W
    A = A.sort_values(["molecule_id", "virtual", "ik14"], kind="mergesort").reset_index(drop=True)
    pub, rate = ctx["pub"], ctx["rate"]
    sid, rl = A["seed_id"].to_numpy(np.int64), A["rule"].to_numpy(np.int64)
    A["tb"] = np.where(sid >= 0, np.log1p(np.maximum(pub[np.clip(sid, 0, len(pub) - 1)], 0.0)), 0.0)
    A["rate"] = np.where(rl >= 0, rate[np.clip(rl, 0, len(rate) - 1)], np.nan)
    model, enc, erow, cfg = ctx["model"], ctx["enc"], ctx["erow"], ctx["cfg"]
    sc = {k: np.full(len(A), np.nan, np.float32) for k in ENC}
    mids = A["molecule_id"].to_numpy()
    bounds = _bounds(mids)
    starts, ends = bounds[:-1], bounds[1:]
    n_fp, t_fp = 0, 0.0
    for c0 in range(0, len(starts), a.chunk):
        r0, r1 = starts[c0], ends[min(c0 + a.chunk, len(starts)) - 1]
        usmi = np.sort(A["smiles"].iloc[r0:r1].astype(str).unique())
        t1 = time.time()
        fp, ok = chem.morgan_fps(list(usmi), cfg, n_jobs=a.n_jobs)
        t_fp += time.time() - t1
        n_fp += len(usmi)
        for b0, b1 in zip(starts[c0:c0 + a.chunk], ends[c0:c0 + a.chunk]):
            i = erow[str(mids[b0])]
            fi = np.searchsorted(usmi, A["smiles"].iloc[b0:b1].astype(str).to_numpy())
            s_ = model.score(enc["z"][i], 1.0 / (1.0 + np.exp(-enc["logits"][i].astype(np.float64))), fp[fi], cfg)
            for k in ENC:
                sc[k][b0:b1] = np.where(ok[fi], np.asarray(s_[k], np.float64), np.nan)
        log.info("scored %d/%d molecules: %d fingerprints in %.0f s (%.2f ms each on %d procs), %.0f s total",
                 min(c0 + a.chunk, len(starts)), len(starts), n_fp, t_fp, 1e3 * t_fp / max(n_fp, 1), a.n_jobs,
                 time.time() - t0)
    for k in ENC:
        A[f"enc_{k}"] = sc[k]
    info = {"n_mol": len(S), "rows": int(len(A)), "fingerprints": n_fp, "fp_seconds": round(t_fp, 1),
            "n_jobs": a.n_jobs, "seconds": round(time.time() - t0, 1)}
    return A.drop(columns=["smiles"]), info


def _write_atomic(df: pd.DataFrame, path: Path) -> None:
    tmp = path.with_name(path.name + ".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def stage_full_score(a: argparse.Namespace) -> int:
    """n_seeds >= 1 windows of C3h molecules with C3h-masked counts, virtual truth rows and
    encoder scores. Default: the random subset (``--n-mol``) to full/scored.parquet.
    ``--batch k``: every other molecule in batches of k, one checkpoint file per batch
    (full/batches/scored_bNNN.parquet, written atomically; existing batches are skipped, so a
    restart resumes). ``--parts``/``--part``: the older one-file slices."""
    import torch

    import make_va_insert as vi
    from casmi import va
    from casmi import encoder as E

    log = _log()
    t0 = time.time()
    m = pd.read_parquet(OUT / "molecules.parquet")
    S = _e5_subset(m, a.n_mol)
    masks = _masks(m)
    tr = pd.concat([pd.read_parquet(paths.PROCESSED / "validation" / f"truth_{s_}.parquet",
                                    columns=["molecule_id", "smiles"]) for s_ in ("np_tims", "np_other")])
    tier = va.VATier(paths.PROCESSED / "db" / "va")
    torch.set_num_threads(a.threads)
    enc = np.load(OUT / "enc_c3h_tta.npz", allow_pickle=False)
    ctx = {"m": m, "masks": masks, "prods": vi.masked_products(m, masks["c3h"], a.n_jobs),
           "truth": _truth(m, masks["c3h"]), "smi": dict(zip(tr["molecule_id"].astype(str), tr["smiles"].astype(str))),
           "pub": tier.seeds()["pubmed_count"].astype(np.float64), "rate": tier.rule_np_rate(),
           "model": E.EncoderModel.load(ENC_PATH, "cpu"), "enc": {k: enc[k] for k in ("z", "logits")},
           "erow": {str(k): i for i, k in enumerate(enc["molecule_id"])}, "cfg": Config()}
    log.info("setup %.0f s", time.time() - t0)
    if a.batch > 0:
        rest = sorted(set(m["molecule_id"].astype(str)) - set(S))
        BD = FULL_DIR / "batches"
        BD.mkdir(parents=True, exist_ok=True)
        nb = (len(rest) + a.batch - 1) // a.batch
        for k in range(nb):
            out = BD / f"scored_b{k:03d}.parquet"
            if out.exists():
                continue
            A, info = _score_mols(rest[k * a.batch:(k + 1) * a.batch], ctx, a)
            _write_atomic(A, out)
            (BD / f"score_info_b{k:03d}.json").write_text(json.dumps(info) + "\n")
            log.info("batch %d/%d: %d molecules, %d rows (%.0f s total)", k + 1, nb, info["n_mol"], info["rows"],
                     time.time() - t0)
        return 0
    tag = ""
    if a.parts > 0:
        rest = sorted(set(m["molecule_id"].astype(str)) - set(S))
        S = [str(x) for x in np.array_split(np.asarray(rest, dtype=object), a.parts)[a.part]]
        tag = f"_part{a.part}of{a.parts}"
    A, info = _score_mols(S, ctx, a)
    _write_atomic(A, FULL_DIR / f"scored{tag}.parquet")
    (FULL_DIR / f"score_info{tag}.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("wrote %s: %d rows in %.0f s", FULL_DIR / f"scored{tag}.parquet", len(A), time.time() - t0)
    return 0


# ======================================================================================
# full_fit: E5, the n_seeds >= 1 reach extension (one tier, two tiers) on full/scored.parquet
# ======================================================================================

ONE_INT = ("one_rate", "one_z_con", "one_z_fpcos", "one_z_bern")
E5_SETS = {   # single-tier feature sets over n_seeds >= 1 windows (``one``: the n_seeds == 1 flag)
    "n_seeds": ("ls",),
    "joint": (*FAMILY, *ZS),
    "joint+one": (*FAMILY, *ZS, "one"),
    "joint+one+int": (*FAMILY, *ZS, "one", *ONE_INT),
}
E5_KEY = "e5[-4,8]"
E2_KEY = "[-4,8]"
E5_T = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 1.01)
KEEP = ["molecule_id", "ik14", "virtual", "is_truth", "n_seeds", "n_pairs"]


def e5_rows(A: pd.DataFrame, world: str, min_seeds: int, rate_fill: float) -> pd.DataFrame:
    """``world_rows`` for the full tier: rows with >= ``min_seeds`` (effective) seeds within
    E5_WIN, z-scores of the encoder inside that window, plus the n_seeds == 1 flag ``one`` and
    its interactions (``ONE_INT``)."""
    if world == "c2":
        s, p = A["n_seeds"].to_numpy(), A["n_pairs"].to_numpy()
        keep = ~A["virtual"].to_numpy()
    else:
        s, p = A["n_seeds_c3h"].to_numpy(), A["n_pairs_c3h"].to_numpy()
        keep = np.ones(len(A), bool)
    ppm = A["ppm"].to_numpy()
    keep &= (s >= min_seeds) & (ppm >= E5_WIN[0]) & (ppm <= E5_WIN[1])
    D = pd.DataFrame({"molecule_id": A["molecule_id"].to_numpy()[keep], "ik14": A["ik14"].to_numpy()[keep],
                      "virtual": A["virtual"].to_numpy()[keep], "is_truth": A["is_truth"].to_numpy()[keep],
                      "n_seeds": s[keep].astype(np.float64), "n_pairs": p[keep].astype(np.float64),
                      "tb": A["tb"].to_numpy(np.float64)[keep], "rate": A["rate"].to_numpy(np.float64)[keep],
                      "ppm": ppm[keep].astype(np.float64)})
    for k in ENC:
        D[f"enc_{k}"] = A[f"enc_{k}"].to_numpy(np.float64)[keep]
    if world == "c2":
        bad = set(D.loc[D["is_truth"], "molecule_id"])
        D = D[~D["molecule_id"].isin(bad)].reset_index(drop=True)
    D = add_features(D, rate_fill)
    one = (D["n_seeds"].to_numpy() == 1).astype(np.float64)
    D["one"] = one
    D["one_rate"] = one * D["rate"].to_numpy()
    for k in ENC:
        D[f"one_z_{k}"] = one * D[f"z_{k}"].to_numpy()
    return D[KEEP + sorted({c for v in E5_SETS.values() for c in v})]


def mol_metrics(D: pd.DataFrame, score: np.ndarray) -> pd.DataFrame:
    """Per molecule with rows: expected rr@25, top-1 and top-5 (exact ties in random order),
    whether a correct row exists, and the window size."""
    mid = D["molecule_id"].to_numpy()
    y = D["is_truth"].to_numpy(bool)
    o = np.argsort(mid, kind="mergesort")
    mid, y, sc = mid[o], y[o], np.asarray(score, np.float64)[o]
    b = _bounds(mid)
    rows = []
    for b0, b1 in zip(b[:-1], b[1:]):
        yy, ss = y[b0:b1], sc[b0:b1]
        r_ = a_ = f_ = 0.0
        if yy.any():
            best = ss[yy].max()
            tie = ss == best
            r_, a_, f_ = _exp_rr(int(np.sum(ss > best)), int(tie.sum()), int((tie & yy).sum()))
        rows.append((mid[b0], b1 - b0, bool(yy.any()), r_, a_, f_))
    return pd.DataFrame(rows, columns=["molecule_id", "n", "hit", "rr", "t1", "t5"]).set_index("molecule_id")


def summarise(P: pd.DataFrame, mols: list[str], ref: pd.DataFrame | None = None) -> dict:
    """Means over ``mols`` (no window: 0); with ``ref``, the paired top-1 / MRR difference and
    its standard error."""
    P = P.reindex(mols).fillna({"n": 0, "hit": False, "rr": 0.0, "t1": 0.0, "t5": 0.0})
    out = {"n": len(mols), "reach": round(float(P["hit"].astype(bool).mean()), 4),
           "top1": round(float(P["t1"].mean()), 4), "top5": round(float(P["t5"].mean()), 4),
           "mrr": round(float(P["rr"].mean()), 4)}
    if ref is not None:
        R = ref.reindex(mols).fillna({"rr": 0.0, "t1": 0.0})
        for k, c in (("top1", "t1"), ("mrr", "rr")):
            d = P[c].to_numpy() - R[c].to_numpy()
            out[f"d_{k}"] = round(float(d.mean()), 4)
            out[f"se_{k}"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 4)
    return out


def crossfit(Ds: dict[str, pd.DataFrame], cols: tuple[str, ...], fold: dict[str, int]
             ) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Conditional logit fitted on the c3h rows, out of fold by molecule, applied to every
    world of ``Ds``; also the all-data weights."""
    Dh = Ds["c3h"]
    X = Dh[list(cols)].to_numpy(np.float64)
    y, mid = Dh["is_truth"].to_numpy(), Dh["molecule_id"].to_numpy()
    fo = {w: D["molecule_id"].map(fold).to_numpy() for w, D in Ds.items()}
    oof = {w: np.zeros(len(D)) for w, D in Ds.items()}
    for f in sorted(set(fold.values())):
        tr = fo["c3h"] != f
        wv = fit_clogit(X[tr], y[tr], mid[tr])
        for w, D in Ds.items():
            sel = fo[w] == f
            oof[w][sel] = D.loc[sel, list(cols)].to_numpy(np.float64) @ wv
    return oof, fit_clogit(X, y, mid)


def _slim(D: pd.DataFrame, world: str, score: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame({"molecule_id": D["molecule_id"].to_numpy(), "ik14": D["ik14"].to_numpy(),
                         "n_seeds": D["n_seeds"].to_numpy(), "is_truth": D["is_truth"].to_numpy(),
                         "world": world, "window": E5_KEY, "score": score})


def calibrate_feats(M: pd.DataFrame, feats: tuple[str, ...]) -> tuple[np.ndarray, dict]:
    """``calibrate_mixed`` with a chosen feature list."""
    A_ = M[M["n"] > 0]
    X = A_[list(feats)].to_numpy(np.float64)
    y, w, f = A_["y"].to_numpy(), A_["w"].to_numpy(), A_["fold"].to_numpy()
    oof = np.zeros(len(A_))
    for k in sorted(set(f)):
        tr = f != k
        oof[~tr] = _wlogit(X[tr], y[tr], w[tr]).predict_proba(X[~tr])[:, 1]
    lr = _wlogit(X, y, w)
    p = np.zeros(len(M))
    p[(M["n"] > 0).to_numpy()] = oof
    return p, {"intercept": float(lr.intercept_[0]), "coef": {k: float(v) for k, v in zip(feats, lr.coef_[0])}}


def _gain_at(G: list[dict], mode: str = "rank2", ts=(0.05, 0.1, 0.15, 0.2, 0.3)) -> list[dict]:
    return [g for g in G if g["mode"] == mode and g["t"] in ts and g["t2"] is None]


def _rss_gb() -> float:
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def stage_full_fit(a: argparse.Namespace) -> int:
    """E5 on the scored subset: (1) single-tier joint score over n_seeds >= 1 windows (C3h,
    cross-fitted by molecule fold), against E2 on the same molecules; (2) two tiers: E2 on the
    n_seeds >= 2 window unless it is empty or its calibrated p < t, else the single tier;
    (3) p(top) calibration on the 60 / 40 C3h / C2 mix and the rank-2 insert gain; (4) window
    sizes and the Kaggle cost inputs. Writes full/e5_report.json."""
    import make_va_insert as vi

    log = _log()
    t0 = time.time()
    m = pd.read_parquet(OUT / "molecules.parquet")
    fold = dict(zip(m["molecule_id"].astype(str), m["fold"].astype(int)))
    rate_fill = float(json.loads((OUT / "fit_report.json").read_text())["rate_fill"])
    A = pd.read_parquet(FULL_DIR / "scored.parquet")
    A["molecule_id"] = A["molecule_id"].astype(str)
    S = sorted(A["molecule_id"].unique().tolist())
    rep: dict = {"n_mol": len(S), "rows": int(len(A))}
    # truth tautomers among the real n_seeds >= 1 rows: such molecules leave the C2 world
    inw = (A["ppm"] >= E5_WIN[0]) & (A["ppm"] <= E5_WIN[1])
    bad1 = set(A.loc[inw & ~A["virtual"] & A["is_truth"] & (A["n_seeds"] >= 1), "molecule_id"])
    D1 = {w: e5_rows(A, w, 1, rate_fill) for w in ("c3h", "c2")}
    D2 = e5_rows(A, "c3h", 2, rate_fill)
    del A
    S2 = [x for x in S if x not in bad1]
    log.info("rows: c3h n>=1 %d, c2 n>=1 %d (%d molecules), c3h n>=2 %d; rss %.1f GB (%.0f s)", len(D1["c3h"]),
             len(D1["c2"]), len(S2), len(D2), _rss_gb(), time.time() - t0)
    # window sizes and reach
    sz = {}
    for k, D in (("n_seeds>=1", D1["c3h"]), ("n_seeds>=2", D2)):
        n = D.groupby("molecule_id").size().reindex(S, fill_value=0).to_numpy()
        sz[k] = {"reach": round(float(D.groupby("molecule_id")["is_truth"].any().reindex(S, fill_value=False).mean()),
                                4),
                 "empty": round(float(np.mean(n == 0)), 4), "mean": round(float(n.mean()), 1),
                 **{f"p{q}": int(np.percentile(n, q)) for q in (10, 25, 50, 75, 90, 99)}}
    rep["window_c3h"] = sz
    log.info("window sizes (C3h-masked counts): %s", sz)
    # E2 as deployed (OOF over all 3,250 molecules) on the subset, and its calibrated p
    O = pd.read_parquet(OUT / "oof_scores.parquet", columns=["molecule_id", "ik14", "is_truth", "n_seeds", "world",
                                                             "window", "score"],
                        filters=[("window", "==", E2_KEY), ("molecule_id", "in", S)])
    Oh = O[O["world"] == "c3h"]
    P_e2 = mol_metrics(Oh, Oh["score"].to_numpy())
    agree = D2.groupby("molecule_id").size().reindex(S, fill_value=0).to_numpy() == \
        Oh.groupby("molecule_id").size().reindex(S, fill_value=0).to_numpy()
    log.info("n_seeds >= 2 windows: full-tier rows equal E2 rows for %.4f of molecules", agree.mean())
    rep["e2_rows_agree"] = round(float(agree.mean()), 4)
    C = pd.read_parquet(OUT / "calib_rows.parquet")
    C = C[(C["window"] == E2_KEY) & C["molecule_id"].isin(S)]
    res: dict = {"e2_oof": summarise(P_e2, S)}
    # tier-2 refit on the subset (training-size control) and the single-tier models
    oof2, _ = crossfit({"c3h": D2}, E5_SETS["joint"], fold)
    P_t2 = mol_metrics(D2, oof2["c3h"])
    res["tier2_refit_subset"] = summarise(P_t2, S, P_e2)
    P1, oof1, fits = {}, {}, {}
    for name, cols in E5_SETS.items():
        oof, wall = crossfit(D1, cols, fold)
        oof1[name] = oof
        P1[name] = mol_metrics(D1["c3h"], oof["c3h"])
        res[f"one_tier:{name}"] = summarise(P1[name], S, P_e2)
        fits[name] = dict(zip(cols, [round(float(v), 4) for v in wall]))
        log.info("one tier %-14s %s (rss %.1f GB, %.0f s)", name, res[f"one_tier:{name}"], _rss_gb(), time.time() - t0)
    rep["fits"] = fits
    best = max((k for k in E5_SETS if k != "n_seeds"), key=lambda k: (res[f"one_tier:{k}"]["mrr"], k))
    rep["best_one_tier"] = best
    # two tiers: gate on E2's calibrated p of the n_seeds >= 2 window's best row
    Ch = C[C["world"] == "c3h"].set_index("molecule_id").reindex(S)
    n2, p2 = Ch["n"].fillna(0).to_numpy(), Ch["p"].fillna(0.0).to_numpy()
    one_mask = D1["c3h"]["one"].to_numpy() == 1
    P_one = mol_metrics(D1["c3h"][one_mask], oof1[best]["c3h"][one_mask])
    E2a, P1a, Pon = (P.reindex(S).fillna({"n": 0, "hit": False, "rr": 0.0, "t1": 0.0, "t5": 0.0})
                     for P in (P_e2, P1[best], P_one))
    two = []
    for fb_name, F in (("one_tier", P1a), ("n_seeds=1_rows", Pon)):
        for t in E5_T:
            use2 = (n2 > 0) & (p2 >= t)
            T = pd.DataFrame({c: np.where(use2, E2a[c].to_numpy(), F[c].to_numpy()) for c in ("n", "rr", "t1", "t5")},
                             index=E2a.index).assign(hit=np.where(use2, E2a["hit"].astype(bool), F["hit"].astype(bool)))
            r = {"fallback": fb_name, "t": t, "fallback_share": round(float(1 - use2.mean()), 4),
                 **summarise(T, S, P_e2)}
            two.append(r)
            log.info("two tiers %s", r)
    res["two_tier"] = two
    rep["ranking"] = res
    # calibration on the 60 / 40 mix of the subset; rank-2 insert gain
    O1 = pd.concat([_slim(D1["c3h"], "c3h", oof1[best]["c3h"]), _slim(D1["c2"], "c2", oof1[best]["c2"])],
                   ignore_index=True)
    c3 = top_rows(O1, "c3h", E5_KEY, np.array(S))
    c2 = top_rows(O1, "c2", E5_KEY, np.array(S2))
    del O1
    c2["y"] = 0.0
    c3["w"], c2["w"] = 0.6 / len(c3), 0.4 / len(c2)
    M1 = pd.concat([c3, c2], ignore_index=True)
    M1["fold"] = [fold[x] for x in M1["molecule_id"]]
    M1["one1"] = (M1["s1"] == 1).astype(np.float64)
    # E2 on the same mix (its deployed p), and the two-tier mix at the best gate
    Ce = C[((C["world"] == "c3h")) | ((C["world"] == "c2") & C["molecule_id"].isin(S2))].copy()
    Ce["w"] = np.where(Ce["world"] == "c3h", 0.6 / (Ce["world"] == "c3h").sum(), 0.4 / (Ce["world"] == "c2").sum())
    tbest = max((r for r in two if r["fallback"] == "one_tier"), key=lambda r: (r["mrr"], -r["t"]))["t"]
    rep["two_tier_best_t"] = tbest
    e2k = Ce.set_index(["world", "molecule_id"])
    M2 = M1.copy()
    feats = list(CALIB_FEATS) + ["y", "n", "s1", "ik14"]
    k2 = list(zip(M2["world"], M2["molecule_id"]))
    E = e2k.reindex(k2)
    use2 = (E["n"].fillna(0).to_numpy() > 0) & (E["p"].fillna(0.0).to_numpy() >= tbest)
    for c in feats:
        M2[c] = np.where(use2, E[c].to_numpy(), M2[c].to_numpy())
    M2["fb"] = (~use2).astype(np.float64)
    M2["one1"] = ((M2["s1"] == 1) & ~use2).astype(np.float64)
    cal = {}
    for key, M, fs in (("one_tier", M1, (*CALIB_FEATS, "one1")),
                       ("two_tier", M2, (*CALIB_FEATS, "one1", "fb"))):
        p, model = calibrate_feats(M, fs)
        M = M.assign(p=p)
        G = insert_gains(M)
        cal[key] = {"model": model, "reliability": reliability(M, p), "precision": precision_curve(M, p),
                    "rank2_gain": _gain_at(G)}
        log.info("calibration %s: rank2 %s", key, cal[key]["rank2_gain"])
    Ge = insert_gains(Ce.reset_index(drop=True))
    cal["e2_on_subset"] = {"precision": precision_curve(Ce.reset_index(drop=True), Ce["p"].to_numpy()),
                           "rank2_gain": _gain_at(Ge)}
    log.info("calibration e2 on subset: rank2 %s", cal["e2_on_subset"]["rank2_gain"])
    rep["calibration"] = cal
    # Kaggle cost inputs
    import pyarrow.parquet as pq

    T = pd.read_parquet(FULL_DIR / "test_window_rows.parquet")
    pf = pq.ParquetFile(FULL_DIR / "rows.parquet")
    info = json.loads((FULL_DIR / "score_info.json").read_text())
    sample = pf.read_row_group(0, columns=E5_COLS).to_pandas()
    rep["kaggle"] = {"test_molecules": len(T), "test_rows": int(T["n_rows"].sum()),
                     **{f"test_rows_p{q}": int(np.percentile(T["n_rows"], q)) for q in (10, 50, 90, 99)},
                     "parquet_bytes_per_row": round((FULL_DIR / "rows.parquet").stat().st_size / pf.metadata.num_rows, 1),
                     "memory_bytes_per_row": round(float(sample.memory_usage(deep=True).sum() / len(sample)), 1),
                     "score_info": info,
                     "fp_ms_per_smiles_per_proc": round(1e3 * info["fp_seconds"] * info["n_jobs"] /
                                                        max(info["fingerprints"], 1), 3),
                     "unique_share_subset": round(float(D1["c3h"]["ik14"].nunique() / len(D1["c3h"])), 4)}
    rep["seconds"] = round(time.time() - t0, 1)
    rep["peak_rss_gb"] = round(_rss_gb(), 2)
    (FULL_DIR / "e5_report.json").write_text(json.dumps(rep, indent=1, default=float) + "\n")
    log.info("wrote %s (%.0f s, peak %.1f GB)", FULL_DIR / "e5_report.json", time.time() - t0, _rss_gb())
    return 0


# ======================================================================================
# e5_fit: the E5 model on every scored C3h molecule (memory-lean), configs/va_score_e5.yaml
# ======================================================================================

E5_MODEL = "joint+one+int"
E5_READ = ["molecule_id", "virtual", "is_truth", "n_seeds", "n_pairs", "n_seeds_c3h", "n_pairs_c3h", "ppm", "tb",
           "rate", "enc_con", "enc_fpcos", "enc_bern"]


def _e5_world(files: list[Path], world: str, rate_fill: float, cols: tuple[str, ...], step: int = 200) -> dict:
    """Feature matrix (float32, ``casmi.va_score.features`` with ``one_flag``) of a world's
    n_seeds >= 1 windows over the scored files, rows grouped by molecule; per group the
    molecule id and size. C2: full counts, no virtual row, molecules with a truth tautomer
    among the rows dropped (returned as ``bad``)."""
    import pyarrow.parquet as pq

    from casmi import va_score as vs

    Xs, ys, ss, mols, sizes, bad, seen = [], [], [], [], [], set(), set()
    for f in files:
        A = pq.read_table(f, columns=E5_READ).to_pandas()
        A["molecule_id"] = A["molecule_id"].astype(str)
        A = A[~A["molecule_id"].isin(seen)]
        seen |= set(A["molecule_id"].unique())
        if world == "c2":
            s, p, keep = A["n_seeds"].to_numpy(), A["n_pairs"].to_numpy(), ~A["virtual"].to_numpy()
        else:
            s, p, keep = A["n_seeds_c3h"].to_numpy(), A["n_pairs_c3h"].to_numpy(), np.ones(len(A), bool)
        ppm = A["ppm"].to_numpy()
        keep &= (s >= 1) & (ppm >= E5_WIN[0]) & (ppm <= E5_WIN[1])
        B = pd.DataFrame({"molecule_id": A["molecule_id"].to_numpy()[keep], "is_truth": A["is_truth"].to_numpy()[keep],
                          "n_seeds": s[keep].astype(np.float64), "n_pairs": p[keep].astype(np.float64),
                          "tb": A["tb"].to_numpy(np.float64)[keep], "rate": A["rate"].to_numpy(np.float64)[keep],
                          **{f"enc_{k}": A[f"enc_{k}"].to_numpy(np.float64)[keep] for k in ENC}})
        del A
        if world == "c2":
            b_ = set(B.loc[B["is_truth"], "molecule_id"])
            bad |= b_
            B = B[~B["molecule_id"].isin(b_)].reset_index(drop=True)
        mid = B["molecule_id"].to_numpy()
        b = _bounds(mid)
        for c0 in range(0, len(b) - 1, step):
            F = vs.features(B.iloc[b[c0]:b[min(c0 + step, len(b) - 1)]], rate_fill, one_flag=True)
            Xs.append(F[list(cols)].to_numpy(np.float32))
            ys.append(F["is_truth"].to_numpy(bool))
            ss.append(F["n_seeds"].to_numpy(np.float32))
        mols += [str(x) for x in mid[b[:-1]]]
        sizes.append(np.diff(b))
        del B
    return {"X": np.concatenate(Xs), "y": np.concatenate(ys), "s": np.concatenate(ss), "mols": mols,
            "sizes": np.concatenate(sizes).astype(np.int64), "bad": bad}


def _xw(X: np.ndarray, w: np.ndarray, chunk: int = 1_000_000) -> np.ndarray:
    out = np.empty(len(X))
    for a in range(0, len(X), chunk):
        out[a:a + chunk] = X[a:a + chunk].astype(np.float64) @ w
    return out


def fit_clogit_lean(X: np.ndarray, y: np.ndarray, sizes: np.ndarray, l2: float = 1e-3,
                    chunk: int = 1_000_000) -> np.ndarray:
    """``fit_clogit`` for float32 rows grouped contiguously (group sizes ``sizes``; groups
    without a correct row must be left out by the caller); float64 arithmetic in chunks."""
    from scipy.optimize import minimize

    st = np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int64)
    gid = np.repeat(np.arange(len(sizes), dtype=np.int32), sizes)
    n_g = len(sizes)

    def f(w):
        s = _xw(X, w, chunk)
        mx = np.maximum.reduceat(s, st)
        e = np.exp(s - mx[gid])
        za = np.add.reduceat(e, st)
        et = np.where(y, e, 0.0)
        zt = np.add.reduceat(et, st)
        ll = np.sum(np.log(zt) - np.log(za))
        r = et / zt[gid] - e / za[gid]
        g = np.zeros(X.shape[1])
        for a in range(0, len(X), chunk):
            g += X[a:a + chunk].astype(np.float64).T @ r[a:a + chunk]
        return -(ll / n_g) + l2 * float(w @ w), -(g / n_g) + 2 * l2 * w

    return minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B").x


def _rows_of(sizes: np.ndarray, sel: np.ndarray) -> np.ndarray:
    st = np.r_[0, np.cumsum(sizes)[:-1]]
    return np.concatenate([np.arange(a, a + n) for a, n in zip(st[sel], sizes[sel])]) if sel.any() \
        else np.zeros(0, np.int64)


def _group_metrics(sizes: np.ndarray, y: np.ndarray, score: np.ndarray) -> np.ndarray:
    """Per group: (rr@25, top-1, top-5, hit), exact ties in random order."""
    out = np.zeros((len(sizes), 4))
    st = np.r_[0, np.cumsum(sizes)]
    for g in range(len(sizes)):
        yy, ss = y[st[g]:st[g + 1]], score[st[g]:st[g + 1]]
        if yy.any():
            best = ss[yy].max()
            tie = ss == best
            out[g, :3] = _exp_rr(int(np.sum(ss > best)), int(tie.sum()), int((tie & yy).sum()))
            out[g, 3] = 1.0
    return out


def _e5_top(Wd: dict, score: np.ndarray, world: str, mols: list[str]) -> pd.DataFrame:
    """Per molecule of ``mols``: the best row's calibration features (``calib_features`` with
    one1) and whether it is correct; n = 0 for an empty window."""
    from casmi import va_score as vs

    st = np.r_[0, np.cumsum(Wd["sizes"])]
    pos = {m: i for i, m in enumerate(Wd["mols"])}
    rows = []
    for m in mols:
        r = {"molecule_id": m, "world": world, "n": 0, "y": 0.0, "s1": 0}
        g = pos.get(m)
        if g is not None and st[g + 1] > st[g]:
            sc = score[st[g]:st[g + 1]]
            s = Wd["s"][st[g]:st[g + 1]].astype(np.float64)
            i = int(np.argmax(sc))
            x = vs.calib_features(pd.DataFrame({"n_seeds": s}), sc, one_flag=True)
            r.update(n=int(st[g + 1] - st[g]), y=float(Wd["y"][st[g] + i]), s1=int(s[i]), **x)
        rows.append(r)
    return pd.DataFrame(rows)


def stage_e5_fit(a: argparse.Namespace) -> int:
    """E5 single tier (``E5_MODEL``) on every molecule in full/``--e5-files``: cross-fitted
    top-1 / top-5 / MRR against E2 (paired), p(top) calibration on the C3h 60 / C2 40 mix
    (cross-fitted), the rank-2 gain, and (``--e5-export``) configs/va_score_e5.yaml with the
    all-data weights and calibration. Writes full/e5_fit_report.json."""
    from casmi import va
    from casmi import va_score as vs

    log = _log()
    t0 = time.time()
    m = pd.read_parquet(OUT / "molecules.parquet")
    fold = dict(zip(m["molecule_id"].astype(str), m["fold"].astype(int)))
    fit = json.loads((OUT / "fit_report.json").read_text())
    rate_fill = float(fit["rate_fill"])
    files = [f for g in a.e5_files.split(",") for f in sorted(FULL_DIR.glob(g.strip()))]
    cols = E5_SETS[E5_MODEL]
    H = _e5_world(files, "c3h", rate_fill, cols)
    mols = H["mols"]
    log.info("c3h: %d molecules, %d rows; rss %.1f GB (%.0f s)", len(mols), len(H["X"]), _rss_gb(), time.time() - t0)
    gf = np.array([fold[x] for x in mols])
    st = np.r_[0, np.cumsum(H["sizes"])]
    has = np.add.reduceat(H["y"].astype(np.int64), st[:-1]) > 0 if len(H["y"]) else np.zeros(0, bool)
    # per-fold checkpoints (full/e5_ckpt): a restart reuses the weights fitted on the same data
    CK = FULL_DIR / "e5_ckpt"
    CK.mkdir(parents=True, exist_ok=True)
    sig = {"files": [f"{p.name}:{p.stat().st_size}" for p in files], "rows": int(len(H["X"])), "cols": list(cols)}

    def _ck(name: str, sel: np.ndarray) -> np.ndarray:
        p = CK / f"{name}.json"
        if p.exists():
            d = json.loads(p.read_text())
            if d.get("sig") == sig:
                log.info("%s: weights from checkpoint %s", name, p)
                return np.asarray(d["w"], np.float64)
        r = _rows_of(H["sizes"], sel)
        wv = fit_clogit_lean(H["X"][r], H["y"][r], H["sizes"][sel])
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps({"sig": sig, "w": wv.tolist()}) + "\n")
        tmp.replace(p)
        return wv

    oof = np.zeros(len(H["X"]))
    ws = []
    for f in sorted(set(gf)):
        wv = _ck(f"fold{f}", (gf != f) & has)
        ws.append(wv)
        r = _rows_of(H["sizes"], gf == f)
        oof[r] = _xw(H["X"][r], wv)
        log.info("fold %d: %s (%.0f s)", f, np.round(wv, 3).tolist(), time.time() - t0)
    wall = _ck("all", has)
    G = _group_metrics(H["sizes"], H["y"], oof)
    P1 = pd.DataFrame(G, columns=["rr", "t1", "t5", "hit"], index=mols)
    P1["n"] = H["sizes"]
    O = pd.read_parquet(OUT / "oof_scores.parquet", columns=["molecule_id", "ik14", "is_truth", "n_seeds", "world",
                                                             "window", "score"],
                        filters=[("window", "==", E2_KEY), ("world", "==", "c3h"), ("molecule_id", "in", mols)])
    P_e2 = mol_metrics(O, O["score"].to_numpy())
    del O
    rep: dict = {"n_mol": len(mols), "rows": int(len(H["X"])), "files": [p.name for p in files], "model": E5_MODEL,
                 "e2": summarise(P_e2, mols), "e5": summarise(P1, mols, P_e2),
                 "weights": dict(zip(cols, [round(float(v), 4) for v in wall])),
                 "weights_fold_sd": dict(zip(cols, [round(float(v), 4) for v in np.std(ws, axis=0)]))}
    n = H["sizes"]
    rep["window"] = {"mean": round(float(n.mean()), 1), **{f"p{q}": int(np.percentile(n, q)) for q in (10, 50, 90, 99)}}
    log.info("E2 %s | E5 %s", rep["e2"], rep["e5"])
    top3 = _e5_top(H, oof, "c3h", sorted(fold))
    del H
    C2 = _e5_world(files, "c2", rate_fill, cols)
    c2f = np.array([fold[x] for x in C2["mols"]])
    s2 = np.zeros(len(C2["X"]))
    for f in sorted(set(gf)):
        r = _rows_of(C2["sizes"], c2f == f)
        s2[r] = _xw(C2["X"][r], ws[sorted(set(gf)).index(f)])
    scored = set(mols)
    top2 = _e5_top(C2, s2, "c2", [x for x in sorted(fold) if x in scored and x not in C2["bad"]])
    top3 = top3[top3["molecule_id"].isin(scored)]
    del C2
    top2["y"] = 0.0
    top3["w"], top2["w"] = 0.6 / len(top3), 0.4 / len(top2)
    M = pd.concat([top3, top2], ignore_index=True)
    M["fold"] = [fold[x] for x in M["molecule_id"]]
    M["one1"] = (M["s1"] == 1).astype(np.float64)
    feats = (*CALIB_FEATS, "one1")
    p, model = calibrate_feats(M, feats)
    M["p"] = p
    rep["calibration"] = {"n_c3h": len(top3), "n_c2": len(top2), "model": model, "reliability": reliability(M, p),
                          "precision": precision_curve(M, p), "rank2_gain": _gain_at(insert_gains(M))}
    Ce = pd.read_parquet(OUT / "calib_rows.parquet")
    Ce = Ce[(Ce["window"] == E2_KEY) & Ce["molecule_id"].isin(scored)].reset_index(drop=True)
    Ce["w"] = np.where(Ce["world"] == "c3h", 0.6 / (Ce["world"] == "c3h").sum(), 0.4 / (Ce["world"] == "c2").sum())
    rep["calibration_e2"] = {"precision": precision_curve(Ce, Ce["p"].to_numpy()),
                             "rank2_gain": _gain_at(insert_gains(Ce))}
    log.info("calibration E5: %s", [x for x in rep["calibration"]["precision"] if x["t"] in (0.1, 0.2, 0.3)])
    log.info("rank2 E5 %s | E2 %s", rep["calibration"]["rank2_gain"], rep["calibration_e2"]["rank2_gain"])
    M.to_parquet(FULL_DIR / "e5_calib_rows.parquet", index=False)
    rep["seconds"] = round(time.time() - t0, 1)
    rep["peak_rss_gb"] = round(_rss_gb(), 2)
    (FULL_DIR / "e5_fit_report.json").write_text(json.dumps(rep, indent=1, default=float) + "\n")
    if a.e5_export:
        rate = va.VATier(paths.PROCESSED / "db" / "va").rule_np_rate()
        e5, e2 = rep["e5"], rep["e2"]
        pr = {x["t"]: x for x in rep["calibration"]["precision"]}[0.1]
        lines = [
            "# Joint score of virtual-analog window rows, E5 reach extension (casmi.va_score with one_flag).",
            "# Generated by: python scripts/fit_va_score.py e5_fit --e5-export (do not edit by hand).",
            f"# Fitted: conditional logit on {len(mols)} C3h held-out natural products, full-tier n_seeds >= 1 rows "
            f"within -4..+8 ppm, feature set '{E5_MODEL}'.",
            f"# Cross-fitted C3h: E5 top-1 {e5['top1']} top-5 {e5['top5']} MRR {e5['mrr']} (reach {e5['reach']}); "
            f"E2 on the same molecules {e2['top1']} / {e2['top5']} / {e2['mrr']}.",
            f"# p(top) >= 0.10 on the C3h 60 / C2 40 mix: precision {pr['precision']}, fires {pr['fire_share']}.",
            "# Windows: the whole n_seeds >= 1 window of the full tier (casmi-db-va) per molecule.",
            "weights:",
            *[f"  {k}: {float(v)!r}" for k, v in zip(cols, wall)],
            f"rate_fill: {rate_fill!r}",
            "min_seeds: 1",
            "one_flag: true",
            "calibration:   # p(best row correct), logistic on casmi.va_score.calib_features (one_flag), "
            "C3h 60 / C2 40 mix",
            f"  intercept: {model['intercept']!r}",
            "  coef:",
            *[f"    {k}: {v!r}" for k, v in model["coef"].items()],
            "rule_np_rate:   # per rule code 0..106: share of the rule's products that are NP-tier structures",
            *[f"  - {('null' if not np.isfinite(v) else repr(round(float(v), 6)))}" for v in rate],
            "meta:",
            "  window_ppm: '[-4,8]'",
            f"  model: {E5_MODEL}",
            "  tier: casmi-db-va (full, n_seeds >= 1)",
            f"  built_utc: '{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}'",
            f"  encoder: {ENC_PATH.name}",
            "  encoder_instrument: tta",
        ]
        p_ = paths.CONFIGS / vs.E5_CONFIG_NAME
        p_.write_text("\n".join(lines) + "\n")
        log.info("wrote %s", p_)
    log.info("wrote %s (%.0f s, peak %.1f GB)", FULL_DIR / "e5_fit_report.json", time.time() - t0, _rss_gb())
    return 0


# ======================================================================================
# export: configs/va_score.yaml
# ======================================================================================

def stage_export(a: argparse.Namespace) -> int:
    """Write the deployed weights (``--model`` feature set, fitted on all C3h molecules of the
    ``--window``), the rule NP rates, and the p(top) calibration to configs/va_score.yaml."""
    from casmi import va

    log = _log()
    fit = json.loads((OUT / "fit_report.json").read_text())
    cal = json.loads((OUT / "calib_report.json").read_text())
    R = fit["windows"][a.window]
    f = R["fits"][a.model]
    rate = va.VATier(paths.PROCESSED / "db" / "va").rule_np_rate()
    lines = [
        "# Joint score of virtual-analog window rows (casmi.va_score; E2 of docs/FABLE_PLAN_1207.md).",
        "# Generated by: python scripts/fit_va_score.py export (do not edit by hand).",
        f"# Fitted: conditional logit on C3h held-out natural products, window {a.window} ppm, feature set '{a.model}'.",
        f"# Cross-fitted C3h: n_seeds only {R['c3h']['n_seeds_tb']}; joint {R['c3h'][a.model]}.",
        f"# Cross-fitted C3e: n_seeds only {R['c3e']['n_seeds_tb']}; joint {R['c3e'][a.model]}.",
        "weights:",
        *[f"  {k}: {v!r}" for k, v in zip(f["cols"], f["w"])],
        f"rate_fill: {fit['rate_fill']!r}",
        "min_seeds: 2",
        "calibration:   # p(best row correct), logistic on casmi.va_score.calib_features, C3h 60 / C2-NP 40 mix",
        f"  intercept: {cal[a.window]['model']['intercept']!r}",
        "  coef:",
        *[f"    {k}: {v!r}" for k, v in cal[a.window]["model"]["coef"].items()],
        "rule_np_rate:   # per rule code 0..106: share of the rule's products that are NP-tier structures",
        *[f"  - {('null' if not np.isfinite(v) else repr(round(float(v), 6)))}" for v in rate],
        "meta:",
        f"  window_ppm: {a.window!r}",
        f"  model: {a.model}",
        f"  built_utc: '{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}'",
        f"  encoder: {ENC_PATH.name}",
        "  encoder_instrument: tta",
    ]
    p = paths.CONFIGS / "va_score.yaml"
    p.write_text("\n".join(lines) + "\n")
    log.info("wrote %s", p)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=["encode", "windows", "fit", "calib", "e4", "export", "full_windows",
                                     "full_score", "full_fit", "e5_fit", "gain_nw", "e4_both"])
    p.add_argument("--window", default="[-10,10]", help="export: evaluation window key of fit_report.json")
    p.add_argument("--model", default="joint", help="export: feature set (fit_va_score.SETS)")
    p.add_argument("--oof-model", default="joint", help="fit: feature set whose OOF scores feed calib / e4")
    p.add_argument("--threads", type=int, default=3)
    p.add_argument("--chunk", type=int, default=250)
    p.add_argument("--n-mol", type=int, default=1000, help="full_score: random C3h subset size")
    p.add_argument("--n-jobs", type=int, default=3)
    p.add_argument("--parts", type=int, default=0, help="full_score: score the molecules outside the subset in this "
                   "many slices (0: the subset itself)")
    p.add_argument("--part", type=int, default=0, help="full_score: which slice (0-based) with --parts")
    p.add_argument("--batch", type=int, default=0, help="full_score: checkpointed batches of this many molecules "
                   "outside the subset")
    p.add_argument("--e5-files", default="scored.parquet,batches/scored_b*.parquet",
                   help="e5_fit: comma-separated globs of scored files in full/")
    p.add_argument("--e5-export", action="store_true", help="e5_fit: write configs/va_score_e5.yaml")
    a = p.parse_args(argv)
    from casmi.log import log_run
    log_run(_log(), a)
    return {"encode": stage_encode, "windows": stage_windows, "fit": stage_fit, "calib": stage_calib,
            "e4": stage_e4, "export": stage_export, "full_windows": stage_full_windows,
            "full_score": stage_full_score, "full_fit": stage_full_fit, "e5_fit": stage_e5_fit, "gain_nw": stage_gain_nw, "e4_both": stage_e4_both}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
