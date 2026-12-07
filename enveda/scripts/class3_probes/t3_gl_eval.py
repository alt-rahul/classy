"""T3 probe B, fusion test: joint score + forward-model score on the C3h top-k window rows.

    python scripts/class3_probes/t3_gl_eval.py --arm gl_ft=PATH/gl_ft_out.json --arm gl_base=PATH/gl_base_out.json \
        --arm ice=PATH/ice_out.json [--folds PATH/truth_folds.parquet]

Each arm file is the runner output {mid: {smiles: score | null}}. --folds: columns truth_ik14,
fold_identity (the fine-tune held out fold_identity == 1; the kernel writes this file). The
fine-tuned arm is judged on the leak-free subset (fold_identity == 1) only.
Feature per arm: z of the score inside the molecule's top-k rows (missing = 0) and a covered flag.
Conditional logit on [joint score, z, covered], cross-fitted over the fit_va_score.py folds.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import t3_eval as te  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
N_ALL = 3250


def add_arm(D, name, out, k):
    v = np.array([(out.get(m) or {}).get(s) for m, s in zip(D.molecule_id, D.smiles)], dtype=object)
    x = np.array([np.nan if t is None else float(t) for t in v])
    x[D["rank"].to_numpy() > k] = np.nan
    g = pd.Series(x).groupby(D.molecule_id.to_numpy())
    mu, sd, n = g.transform("mean"), g.transform("std"), g.transform("count")
    z = ((x - mu) / sd).where((sd > 1e-9) & (n >= 2), 0.0).fillna(0.0).to_numpy()
    D[f"z_{name}"] = z
    D[f"cov_{name}"] = (n.to_numpy() >= 2).astype(float)
    return D


def report(D, cols, k, fold, mols_all, tag, rng):
    hit, w, _ = te.fit_eval(D, cols, k, fold)
    base = D[D["rank"] == 1].set_index("molecule_id").is_truth.astype(float).reindex(hit.index)
    d = (hit - base).to_numpy()
    full = np.r_[d, np.zeros(mols_all - len(d))]
    bs = [full[rng.integers(0, mols_all, mols_all)].mean() for _ in range(2000)]
    r = {"n_all": mols_all, "joint": round(base.sum() / mols_all, 4), "fused": round(hit.sum() / mols_all, 4),
         "delta": round(d.sum() / mols_all, 4), "ci95": [round(float(np.percentile(bs, q)), 4) for q in (2.5, 97.5)],
         "gained": int((d > 0).sum()), "lost": int((d < 0).sum()), "w": {c: round(float(x), 3) for c, x in zip(cols, w)}}
    print(tag, r, flush=True)
    r["_hit"] = hit                                    # for the paired comparisons; dropped before writing
    return r


def paired(ha, hb, mols_all, tag, rng):
    """Arm a minus arm b (each fused with the joint score), paired over the same molecules."""
    d = (ha - hb.reindex(ha.index)).to_numpy()
    full = np.r_[d, np.zeros(mols_all - len(d))]
    bs = [full[rng.integers(0, mols_all, mols_all)].mean() for _ in range(2000)]
    r = {"delta": round(d.sum() / mols_all, 4), "ci95": [round(float(np.percentile(bs, q)), 4) for q in (2.5, 97.5)],
         "better": int((d > 0).sum()), "worse": int((d < 0).sum())}
    print(tag, r, flush=True)
    return r


def standalone(Ds, out, k=10):
    """The arm alone inside the top-k rows: pairwise accuracy truth vs sibling (both scored; tie = 0.5, micro over
    pairs) and in-list top-1 (arm argmax == truth; molecules with the truth scored and >= 2 scored rows; ties broken
    by joint rank), next to the joint top-1 on the same molecules."""
    X = Ds[Ds["rank"] <= k].copy()
    X["a"] = [(out.get(m) or {}).get(s) for m, s in zip(X.molecule_id, X.smiles)]
    X["a"] = pd.to_numeric(X["a"], errors="coerce")
    X = X[X.a.notna()]
    ok = X.groupby("molecule_id").agg(n=("a", "size"), t=("is_truth", "any"))
    X = X[X.molecule_id.isin(ok.index[(ok.n >= 2) & ok.t])]
    if X.empty:
        return {"n_mols": 0}
    t = X[X.is_truth.astype(bool)].groupby("molecule_id").a.max()  # tautomer truths (11 molecules): best one
    sib = X[~X.is_truth.astype(bool)]
    d = sib.a.to_numpy() - t.reindex(sib.molecule_id).to_numpy()
    pw = float(np.mean(np.where(d < 0, 1.0, np.where(d == 0, 0.5, 0.0))))
    pw_mol = pd.Series(np.where(d < 0, 1.0, np.where(d == 0, 0.5, 0.0))).groupby(sib.molecule_id.to_numpy()).mean()
    top = X.sort_values(["molecule_id", "a", "rank"], ascending=[True, False, True], kind="mergesort") \
        .groupby("molecule_id").head(1)
    jt = X.sort_values(["molecule_id", "rank"]).groupby("molecule_id").head(1)
    return {"n_mols": int(X.molecule_id.nunique()), "n_pairs": int(len(d)), "pairwise_acc": round(pw, 4),
            "pairwise_acc_mol_mean": round(float(pw_mol.mean()), 4),
            "inlist_top1": round(float(top.is_truth.mean()), 4), "joint_top1_same_mols": round(float(jt.is_truth.mean()), 4),
            "rows_per_mol": round(len(X) / X.molecule_id.nunique(), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", default=[])
    ap.add_argument("--folds", default=None)
    ap.add_argument("--rows", default=str(OUT / "t3_gl" / "rows.parquet"))
    a = ap.parse_args()
    D0 = pd.read_parquet(a.rows)
    fold = dict(zip(D0.molecule_id, D0.fold))
    arms = dict(x.split("=", 1) for x in a.arm)
    outs = {n: json.load(open(p)) for n, p in arms.items()}
    fid = None
    if a.folds:
        f = pd.read_parquet(a.folds)
        fid = dict(zip(f.truth_ik14, f.fold_identity))
    rng = np.random.default_rng(0)
    rep = {}
    fi0 = D0.truth_ik14.map(fid) if fid is not None else None
    subs0 = {"all": np.ones(len(D0), bool), "NP-TIMS": (D0["set"] == "NP-TIMS").to_numpy()}
    if fi0 is not None:
        subs0["fold1"] = (fi0 == 1).to_numpy()
        subs0["fold1 NP-TIMS"] = ((fi0 == 1) & (D0["set"] == "NP-TIMS")).to_numpy()
        subs0["other folds"] = (fi0.notna() & (fi0 != 1)).to_numpy()
    for sn, sel in subs0.items():
        for n, o in outs.items():
            r = standalone(D0[sel], o, 10)
            rep[f"standalone|k10|{sn}|{n}"] = r
            print("standalone top-10", sn, n, r, flush=True)
    # molecules of the 3,250 per (set): the denominator of a subset is scaled by the share of
    # probe molecules that fall in it (the probe holds only molecules with the truth in the top 10)
    for k in (5, 10):
        D = D0.copy()
        for n, o in outs.items():
            D = add_arm(D, n, o, k)
        subsets = {"all": np.ones(len(D), bool)}
        if fid is not None:
            fi = D.truth_ik14.map(fid)
            subsets["fold1 (leak-free for the fine-tune)"] = (fi == 1).to_numpy()
            subsets["other folds (fine-tune saw the truth)"] = (fi.notna() & (fi != 1)).to_numpy()
            subsets["not in fold table"] = fi.isna().to_numpy()
        subsets["NP-TIMS"] = (D["set"] == "NP-TIMS").to_numpy()
        for sn, sel in subsets.items():
            Ds = D[sel]
            if Ds.molecule_id.nunique() < 40:
                continue
            n_all = int(round(N_ALL * Ds.molecule_id.nunique() / D.molecule_id.nunique()))
            for n in outs:
                rep[f"k{k}|{sn}|{n}"] = report(Ds, ["score", f"z_{n}", f"cov_{n}"], k, fold, n_all, f"k{k} {sn} joint+{n}", rng)
            if "gl_base" in outs:                      # what the fine-tune / the other arms add over stock GLACIER
                for n in outs:
                    if n != "gl_base":
                        rep[f"k{k}|{sn}|paired {n} - gl_base"] = paired(
                            rep[f"k{k}|{sn}|{n}"]["_hit"], rep[f"k{k}|{sn}|gl_base"]["_hit"], n_all,
                            f"k{k} {sn} paired {n} - gl_base", rng)
            if "ice" in outs:                          # ICEBERG + one GLACIER arm (the fork's pairing)
                for n in outs:
                    if n.startswith("gl"):
                        cols = ["score", "z_ice", "cov_ice", f"z_{n}", f"cov_{n}"]
                        rep[f"k{k}|{sn}|ice+{n}"] = report(Ds, cols, k, fold, n_all, f"k{k} {sn} joint+ice+{n}", rng)
            if len(outs) > 1:
                cols = ["score"] + [c for n in outs for c in (f"z_{n}", f"cov_{n}")]
                rep[f"k{k}|{sn}|all_arms"] = report(Ds, cols, k, fold, n_all, f"k{k} {sn} joint+all arms", rng)
    for r in rep.values():
        r.pop("_hit", None)
    (OUT / "t3_gl_eval.json").write_text(json.dumps(rep, indent=1) + "\n")


if __name__ == "__main__":
    main()
