"""Track A2 simulator: expected public-board gain of merging our candidates into the fork.

The derived notebook (``scripts/make_fork_merge.py``) keeps the fork's rank 1 and, for
molecules of the chosen fork-evidence groups whose calibrated confidence is at least ``tau``,
puts our top candidates at ranks ``start`` .. ``k`` (``fork_merge_plugin.merge_lists``). This
script estimates what that is worth on the public board, from

- OUR side (measured, ROADMAP 2 validation): the b1 run's stored pools and v2 result table
  (fast panel, the run whose P(A) = 0.204 matched the board's 0.207). Per molecule: the
  confidence features (``fork_merge_plugin.features_sorted``, the same code the notebook runs),
  the official rank of the truth in our list, the cell (C1 = NP-TIMS, C1o = NP-OTHER, C2-NP,
  C2-PC; C3h built from the C2-NP pools by deleting the truth and its Tanimoto >= 0.75
  neighbours, i.e. our top-1 is always wrong there), weights w_fast x w_obs (alpha of the mix)
  and the mix shares. The weak-group proxy keeps molecules whose best library cosine in our
  pool is below the fork's 0.825 gate.
- the FORK side (assumed, KAGGLE_INTEL 11.3): the weak group holds S_W = 0.127 of the public
  score, almost all at rank 1; its size n_W, the fork's tail mass there (molecule-RR at ranks
  >= 2, which the reversal probe cannot rule out for ranks 2-10) and the dependence between
  the fork's misses and our hits (rho: 1 = independent, lower = we tend to find only what the
  fork also finds) are scenario parameters.

Gain (board units) = [sum_c M_c rho G_c(tau, k) - cost(tau, k)] / N_pub, with M_c the fork's
weak-group misses of class c, G_c the weighted mean over our class-c molecules of
1{p1 >= tau} x [our rank r <= k - start + 1] / (start - 1 + r) (out-of-fold p1), and cost the
fork's tail hits on merged molecules pushed down by the inserts.

Writes ``data/processed/fork_merge/sim_<tag>.json`` (scenarios x configurations, the confidence
model's out-of-fold calibration, class shares, marginal values) and
``confidence_<tag>.json`` (the logistic model the notebook applies).

    python scripts/sim_fork_merge.py --tag b1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fork_merge_plugin as fmp  # noqa: E402

from casmi import paths  # noqa: E402
from casmi.config import Config  # noqa: E402
from casmi.log import get_logger, log_run  # noqa: E402

POOL_FILES = {("NP-TIMS", "C1"): "np_tims__C1", ("NP-OTHER", "C1"): "np_other__C1",
              ("NP-TIMS", "C2-NP"): "np_tims__C2-NP", ("NP-OTHER", "C2-NP"): "np_other__C2-NP",
              ("SYN-TIMS", "C2-PC"): "syn_tims__C2-PC"}
POOL_COLS = ["set", "cell", "molecule_id", "ik14", "score", "pool_rank", "is_truth", "tier",
             "is_lib", "in_np", "lib_best_cos", "n_pool"]
CLASSES = ("C1", "C1o", "C2-NP", "C2-PC", "C3h")
N_PUB = 124                 # 31 percent of the 400 hidden molecules
S_W = 0.127                 # weak-group share of the public score (0.500 base; KAGGLE_INTEL 11.3)
LIB_GATE = 0.825            # the fork's weak-group library gate
# n_w: public weak-group molecules; tail_rr: the fork's molecule-RR at ranks >= 2 there (hits
# spread as r^-2); rho: P(our hit | the fork missed) / P(our hit) for classes 1-2 (rho3: class 3,
# where the fork has no generator in this group, so our generated hits are independent);
# a_c1 / a_c3: the fork's rank-1 rate on class 1 / class 3; class 2-PC rate = pc_ratio x 2-NP
# rate, the 2-NP rate solved from S_W.
SCENARIOS = {
    "pessimistic": dict(n_w=40, tail_rr=1.8, rho=0.25, rho3=0.5, a_c1=0.7, a_c3=0.05, pc_ratio=0.5),
    "central": dict(n_w=50, tail_rr=1.0, rho=0.5, rho3=1.0, a_c1=0.7, a_c3=0.02, pc_ratio=0.5),
    "optimistic": dict(n_w=62, tail_rr=0.3, rho=1.0, rho3=1.0, a_c1=0.6, a_c3=0.0, pc_ratio=0.5),
}
REVERSED = (0.005, 0.007)   # weak-group score with reversed lists (0.006, rounding of two scores)
CONFIGS_K = (2, 3, 4, 6, 11, 25)
CONFIGS_TAU = (0.0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5)
CONFIGS_START = (2, 4, 11)


def _cells(results: pd.DataFrame) -> pd.Series:
    return pd.Series(np.where((results["cell"] == "C1") & (results["set"] == "NP-OTHER"), "C1o",
                              results["cell"]), index=results.index)


def load_records(pool_dir: Path, results_path: Path, log) -> pd.DataFrame:
    """One row per (class cell, molecule): features, rank of the truth, set, mkey, fold."""
    res = pd.read_parquet(results_path)
    res = res[res["in_cell"].astype(bool)].copy()
    res["klass"] = _cells(res)
    parts = []
    c2np_pools = []
    for (s, c), name in POOL_FILES.items():
        p = pd.read_parquet(pool_dir / f"{name}.parquet", columns=POOL_COLS)
        p = p.sort_values(["molecule_id", "pool_rank"], kind="mergesort").reset_index(drop=True)
        f = fmp.features_sorted(p, "molecule_id")
        f["set"], f["cell"] = s, c
        parts.append(f)
        if c == "C2-NP":
            c2np_pools.append(p)
        log.info("features %s %s: %d molecules from %d pool rows", s, c, len(f), len(p))
    # C3h: the C2-NP pools without the truth and its near neighbours (same scores)
    nb = pd.read_parquet(paths.PROCESSED / "validation" / "c3h_neighbours.parquet")
    drop = {}
    for m, ks in zip(nb["mkey"].astype(str), nb["ik14"].astype(str)):
        drop.setdefault(m, set()).update(k for k in ks.split(";") if k)
    key = res[res["cell"] == "C2-NP"][["set", "molecule_id", "mkey"]]
    mk = {(s, m): k for s, m, k in zip(key["set"], key["molecule_id"], key["mkey"])}
    for p in c2np_pools:
        s = str(p["set"].iloc[0])
        km = np.array([mk.get((s, m), "") for m in p["molecule_id"].astype(str)], dtype=object)
        bad = p["is_truth"].astype(bool).to_numpy() | np.fromiter(
            (ik in drop.get(k, ()) for ik, k in zip(p["ik14"].astype(object), km)), bool, len(p))
        q = p.loc[~bad].reset_index(drop=True)
        f = fmp.features_sorted(q, "molecule_id")
        f["set"], f["cell"] = s, "C3h"
        parts.append(f)
        log.info("features %s C3h: %d molecules (%d rows removed)", s, len(f), int(bad.sum()))
    feats = pd.concat(parts, ignore_index=True)
    rec = res.merge(feats, on=["set", "cell", "molecule_id"], how="inner")
    rec["rank"] = pd.to_numeric(rec["rank"], errors="coerce").fillna(0).astype(int)
    rec.loc[rec["cell"] == "C3h", "rank"] = 0
    rec["top1"] = rec["rank"] == 1
    return rec


def add_weights(rec: pd.DataFrame, mix: str, cfg: Config) -> pd.DataFrame:
    from casmi.splits import load_holdout_v2, load_holdout_v2_meta, w_obs_weights
    from casmi.validation import v2_attributes, v2_mixes

    attrs = v2_attributes(load_holdout_v2())
    alpha = float(load_holdout_v2_meta().get("alpha", {}).get(mix, 0.0))
    pi = dict(zip(("C1", "C2-NP", "C2-PC", "C3h"), v2_mixes(cfg)[mix]))
    a = attrs.reindex(rec["mkey"].astype(str))
    wf = a["w_fast"].astype(float).fillna(0.0).to_numpy()
    wo = w_obs_weights(a["pmid_count"].to_numpy(), alpha)
    k = rec["klass"].to_numpy(object)
    w = wf * np.where(np.isin(k, ("C1", "C1o", "C2-NP")), wo, 1.0)
    rec = rec.assign(w_in=w, fold=a["fold"].fillna(0).astype(int).to_numpy(),
                     pmid=a["pmid_count"].astype(float).to_numpy())
    share = {"C1": pi["C1"] / 2, "C1o": pi["C1"] / 2, "C2-NP": pi["C2-NP"], "C2-PC": pi["C2-PC"],
             "C3h": pi["C3h"]}
    tot = rec.groupby("klass")["w_in"].transform("sum").to_numpy()
    rec["w_mix"] = np.where(tot > 0, rec["w_in"] / np.where(tot > 0, tot, 1), 0.0) * \
        rec["klass"].map(share).to_numpy(np.float64)
    rec["weak"] = rec["lib_best"].to_numpy(np.float64) < LIB_GATE
    rec.attrs.update(alpha=alpha, share=share)
    return rec


def fit_confidence(rec: pd.DataFrame, seed: int, log) -> tuple[dict, np.ndarray]:
    """Weighted logistic model of top1 on the weak-proxy molecules; out-of-fold p1 for all."""
    from sklearn.linear_model import LogisticRegression

    cols = list(fmp.FEATURES)
    X = rec[cols].to_numpy(np.float64)
    lo, hi = np.nanquantile(X, 0.005, axis=0), np.nanquantile(X, 0.995, axis=0)
    X = np.clip(np.nan_to_num(X), lo, hi)
    y = rec["top1"].to_numpy(bool).astype(int)
    w = rec["w_mix"].to_numpy(np.float64) * np.where(rec["weak"], 1.0, 0.25)
    w = w / w.mean()
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    Z = (X - mu) / sd
    oof = np.zeros(len(rec))
    folds = rec["fold"].to_numpy()
    for f in sorted(set(folds.tolist())):
        tr = folds != f
        m = LogisticRegression(C=1.0, max_iter=2000, random_state=seed)
        m.fit(Z[tr], y[tr], sample_weight=w[tr])
        oof[~tr] = m.predict_proba(Z[~tr])[:, 1]
    m = LogisticRegression(C=1.0, max_iter=2000, random_state=seed).fit(Z, y, sample_weight=w)
    model = {"features": cols, "mean": mu.tolist(), "scale": sd.tolist(),
             "coef": m.coef_[0].tolist(), "intercept": float(m.intercept_[0]),
             "clip_lo": lo.tolist(), "clip_hi": hi.tolist(),
             "target": "our top-1 is the truth (official rank 1)",
             "fit": "weighted logistic, weights mix share x w_fast x w_obs, weak-proxy rows x1 "
                    "and others x0.25, 5-fold out-of-fold check by holdout fold"}
    log.info("confidence model: %s", {c: round(v, 3) for c, v in zip(cols, model["coef"])})
    return model, oof


def calibration(rec: pd.DataFrame, p: np.ndarray, mask: np.ndarray) -> dict:
    """Weighted reliability table and AUC of out-of-fold p1 on ``mask`` rows."""
    w = rec["w_mix"].to_numpy(np.float64)[mask]
    y = rec["top1"].to_numpy(bool)[mask]
    q = p[mask]
    edges = [0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0001]
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        s = (q >= a) & (q < b)
        if s.any() and w[s].sum() > 0:
            rows.append({"bin": f"[{a:.2f}, {min(b, 1):.2f})", "share": float(w[s].sum() / w.sum()),
                         "mean_p": float(np.average(q[s], weights=w[s])),
                         "observed": float(np.average(y[s], weights=w[s])), "n": int(s.sum())})
    pos, neg = q[y], q[~y]
    wp, wn = w[y], w[~y]
    auc = None
    if len(pos) and len(neg):
        order = np.argsort(np.r_[neg, pos], kind="mergesort")
        lab = np.r_[np.zeros(len(neg)), np.ones(len(pos))][order]
        ww = np.r_[wn, wp][order]
        cum_neg = np.cumsum(ww * (lab == 0))
        auc = float((ww * (lab == 1) * cum_neg).sum() / (wp.sum() * wn.sum()))
    return {"bins": rows, "auc_weighted": auc,
            "mean_p": float(np.average(q, weights=w)), "observed": float(np.average(y, weights=w))}


def class_values(rec: pd.DataFrame, p: np.ndarray, tau: float, k: int, start: int) -> dict:
    """Per class on the weak proxy: G (value per molecule of the inserts if the fork missed),
    share of molecules merged, our top-1 and MRR there."""
    out = {}
    n_ins = k - start + 1
    for c in CLASSES:
        s = (rec["klass"].to_numpy(object) == c) & rec["weak"].to_numpy(bool)
        if not s.any():
            out[c] = {"G": 0.0, "merged": 0.0, "n": 0}
            continue
        w = rec["w_in"].to_numpy(np.float64)[s]
        w = w / w.sum() if w.sum() > 0 else np.full(s.sum(), 1.0 / s.sum())
        r = rec["rank"].to_numpy(int)[s]
        on = p[s] >= tau
        val = np.where(on & (r >= 1) & (r <= n_ins), 1.0 / (start - 1 + np.maximum(r, 1)), 0.0)
        out[c] = {"G": float((w * val).sum()), "merged": float((w * on).sum()),
                  "top1": float((w * (r == 1)).sum()),
                  "mrr": float((w * np.where(r > 0, 1.0 / np.maximum(r, 1), 0.0)).sum()),
                  "n": int(s.sum())}
    return out


def fork_side(sc: dict, pi_w: dict) -> dict:
    """Fork's rank-1 hits, tail hits and misses per class in the public weak group."""
    n_w = float(sc["n_w"])
    tail_rr = float(sc["tail_rr"])
    r = np.arange(2, 26, dtype=np.float64)
    shape = r ** -2.0
    t_r = shape * tail_rr / (shape / r).sum()          # tail hits at rank r, sum t_r / r = tail_rr
    h_w = S_W * N_PUB - tail_rr                         # rank-1 hits (molecules)
    n_c = {c: n_w * pi_w[c] for c in CLASSES}
    fixed = n_c["C1"] * sc["a_c1"] + n_c["C1o"] * sc["a_c1"] + n_c["C3h"] * sc["a_c3"]
    denom = n_c["C2-NP"] + sc["pc_ratio"] * n_c["C2-PC"]
    a_np = float(np.clip((h_w - fixed) / denom, 0.0, 0.95)) if denom > 0 else 0.0
    a = {"C1": sc["a_c1"], "C1o": sc["a_c1"], "C2-NP": a_np, "C2-PC": sc["pc_ratio"] * a_np,
         "C3h": sc["a_c3"]}
    hits = {c: n_c[c] * a[c] for c in CLASSES}
    tot_hits = sum(hits.values())
    t_tot = float(t_r.sum())
    tail_c = {c: (t_tot * hits[c] / tot_hits if tot_hits > 0 else 0.0) for c in CLASSES}
    miss = {c: max(0.0, n_c[c] - hits[c] - tail_c[c]) for c in CLASSES}
    rev = (h_w / 25.0 + float((t_r / (26.0 - r)).sum())) / N_PUB   # the reversal probe
    return {"a": a, "n": n_c, "hits": hits, "tail_hits": tail_c, "miss": miss,
            "t_r": t_r.tolist(), "h_w_implied": h_w, "fork_w_mrr": S_W * N_PUB / n_w,
            "reversed_score": rev, "reversal_consistent": bool(REVERSED[0] <= rev <= REVERSED[1])}


def _rho(sc: dict, c: str) -> float:
    return float(sc["rho3"] if c == "C3h" else sc["rho"])


def gain(cv: dict, fs: dict, sc: dict, k: int, start: int) -> dict:
    n_ins = k - start + 1
    r = np.arange(2, 26, dtype=np.float64)
    t_r = np.asarray(fs["t_r"])
    moved = np.where(r >= start, 1.0 / r - 1.0 / np.minimum(r + n_ins, 1e9), 0.0)
    moved = np.where(r + n_ins > 25, 1.0 / r, moved) * (r >= start)   # pushed off the list
    merged = sum(fs["n"][c] * cv[c]["merged"] for c in CLASSES) / max(sum(fs["n"].values()), 1e-9)
    cost = float((t_r * moved).sum() * merged)
    benefit = float(sum(fs["miss"][c] * _rho(sc, c) * cv[c]["G"] for c in CLASSES))
    return {"gain": (benefit - cost) / N_PUB, "benefit": benefit / N_PUB, "cost": cost / N_PUB,
            "merged_share": merged}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="b1")
    ap.add_argument("--pools", type=Path,
                    default=paths.PROCESSED / "validation" / "pools" / "b1_library_prior")
    ap.add_argument("--results", type=Path,
                    default=paths.PROCESSED / "validation" / "results_v2_b1_library_prior.parquet")
    ap.add_argument("--mix", default="A")
    ap.add_argument("--out-dir", type=Path, default=paths.PROCESSED / "fork_merge")
    a = ap.parse_args(argv)
    log = get_logger("sim_fork_merge")
    log_run(log, a)
    t0 = time.time()
    cfg = Config()
    rec = add_weights(load_records(a.pools, a.results, log), a.mix, cfg)
    model, oof = fit_confidence(rec, cfg.seed, log)
    weak = rec["weak"].to_numpy(bool)
    share = rec.attrs["share"]
    p_weak = {c: float(rec.loc[(rec["klass"] == c), "w_in"].pipe(
        lambda w: (w * weak[w.index]).sum() / w.sum())) for c in CLASSES}
    raw = {c: share[c] * p_weak[c] for c in CLASSES}
    pi_w = {c: raw[c] / sum(raw.values()) for c in CLASSES}
    log.info("P(weak proxy | class) %s; weak-group class shares %s",
             {c: round(v, 3) for c, v in p_weak.items()}, {c: round(v, 3) for c, v in pi_w.items()})
    cal = {"weak_proxy": calibration(rec, oof, weak), "all": calibration(rec, oof, np.ones(len(rec), bool))}
    out: dict = {"tag": a.tag, "mix": a.mix, "alpha": rec.attrs["alpha"], "n_records": int(len(rec)),
                 "n_pub": N_PUB, "S_W": S_W, "lib_gate": LIB_GATE, "p_weak_given_class": p_weak,
                 "weak_class_shares": pi_w, "calibration": cal, "scenarios": {}}
    for name, sc in SCENARIOS.items():
        fs = fork_side(sc, pi_w)
        grid = []
        for start in CONFIGS_START:
            for k in CONFIGS_K:
                if k < start:
                    continue
                for tau in CONFIGS_TAU:
                    cv = class_values(rec, oof, tau, k, start)
                    g = gain(cv, fs, sc, k, start)
                    grid.append({"start": start, "k": k, "tau": tau, **g,
                                 "G": {c: cv[c]["G"] for c in CLASSES}})
        best = max(grid, key=lambda d: d["gain"])
        # marginal value of +0.05 top-1 per class in the weak group, inserted at rank 2
        marg = {c: fs["miss"][c] * _rho(sc, c) * 0.05 * 0.5 / N_PUB for c in CLASSES}
        out["scenarios"][name] = {"params": sc, "fork": {k: v for k, v in fs.items() if k != "t_r"},
                                  "best": best, "grid": grid,
                                  "marginal_per_005_top1": marg}
        log.info("%s: fork misses %s; best %s", name,
                 {c: round(v, 1) for c, v in fs["miss"].items()},
                 {k: (round(v, 4) if isinstance(v, float) else v) for k, v in best.items() if k != "G"})
    # one configuration for all scenarios: best central gain with pessimistic >= -0.0005
    keyf = lambda d: (d["start"], d["k"], d["tau"])  # noqa: E731
    by = {n: {keyf(d): d for d in out["scenarios"][n]["grid"]} for n in SCENARIOS}
    cands = [c for c in by["central"] if by["pessimistic"][c]["gain"] >= -0.0005]
    pick = max(cands or list(by["central"]), key=lambda c: (round(by["central"][c]["gain"], 6),
                                                           -c[1], c[2]))
    out["recommended"] = {"start": pick[0], "k": pick[1], "tau": pick[2],
                          **{n: {x: by[n][pick][x] for x in ("gain", "benefit", "cost",
                                                             "merged_share")} for n in SCENARIOS}}
    log.info("recommended %s", out["recommended"])
    cvs = class_values(rec, oof, 0.0, 25, 2)
    out["our_weak_proxy"] = cvs
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / f"confidence_{a.tag}.json").write_text(json.dumps(model, indent=1) + "\n")
    (a.out_dir / f"sim_{a.tag}.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    log.info("our weak-proxy cells: %s", {c: {k: round(v, 4) if isinstance(v, float) else v
                                              for k, v in d.items()} for c, d in cvs.items()})
    log.info("calibration (weak proxy): %s", json.dumps(cal["weak_proxy"])[:1500])
    log.info("wrote %s (%.0f s)", a.out_dir / f"sim_{a.tag}.json", time.time() - t0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
