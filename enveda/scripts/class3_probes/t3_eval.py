"""T3 probe, step 3: does the seed-differential evidence add top-1 to the joint score?

Reads _out/t3_rows_{world}.parquet (top-10 rows of the cross-fitted joint score for molecules
whose truth is in the top 10) and _out/t3_site_{world}.parquet (t3_site.py). Re-ranks the top k
rows with a conditional logit on [joint score, T3 features], cross-fitted over the molecule
folds of data/processed/va_score/molecules.parquet (the folds of fit_va_score.py). Top-1 is
reported over all 3,250 molecules (a molecule whose truth is outside the top k stays wrong).

    python scripts/class3_probes/t3_eval.py --world c3h
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from casmi import paths  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
N_ALL = 3250


def row_features(D: pd.DataFrame, F: pd.DataFrame) -> pd.DataFrame:
    F = F.copy()
    F["mx"] = F.m_sh + F.m_un + F.m_both
    F["c_sh"] = F.a_sh - F.b_sh
    F["c_un"] = F.a_un - F.b_un
    F["site"] = F.c_sh + F.c_un
    F["nz"] = (F.dmass.abs() > 1e-3).astype(float)
    # site contrast relative to the sibling rows of the same anchor, rule and adduct class
    # (pure position signal: the seed-level similarity cancels)
    g = F.groupby(["molecule_id", "struct_idx", "rule", "cls"])
    # one line per (row, anchor, rule, site, cls): best site of the row first
    best = F.sort_values("site", ascending=False).drop_duplicates(["molecule_id", "ik14", "struct_idx", "rule", "cls"])
    gb = best.groupby(["molecule_id", "struct_idx", "rule", "cls"])
    best = best.assign(site_rel=best.site - gb.site.transform("mean"), n_sib=gb.site.transform("size"))
    agg = best.groupby(["molecule_id", "ik14"]).agg(
        qx=("q_exp", "max"), mx=("mx", "max"), c_sh=("c_sh", "max"), c_un=("c_un", "max"), site=("site", "max"),
        site_rel=("site_rel", "max"), a_sh=("a_sh", "max"), b_sh=("b_sh", "min"), msh=("m_sh", "max"),
        n_anchor=("struct_idx", "nunique"), tmax=("tmax", "max"), lost=("a_lost", "min")).reset_index()
    agg["has"] = 1.0
    agg["ln_anchor"] = np.log1p(agg.n_anchor)
    X = D.merge(agg, on=["molecule_id", "ik14"], how="left")
    for c in agg.columns:
        if c not in ("molecule_id", "ik14"):
            X[c] = X[c].fillna(0.0)
    del g
    return X


def fit_eval(X: pd.DataFrame, cols: list[str], k: int, fold: dict, l2: float = 1e-3, fix_score: bool = False):
    import fit_va_score as fv
    Xk = X[X["rank"] <= k].sort_values(["molecule_id", "rank"], kind="mergesort").reset_index(drop=True)
    f = Xk.molecule_id.map(fold).to_numpy()
    y = Xk.is_truth.to_numpy(bool)
    mid = Xk.molecule_id.to_numpy()
    A = Xk[cols].to_numpy(np.float64)
    sd = A.std(0); sd[sd < 1e-9] = 1.0
    A = A / sd
    s = np.zeros(len(Xk))
    ws = []
    for fo in sorted(set(fold.values())):
        tr = f != fo
        has = pd.Series(y[tr]).groupby(mid[tr]).transform("any").to_numpy()
        w = fv.fit_clogit(A[tr][has], y[tr][has], mid[tr][has], l2=l2)
        ws.append(w / sd)
        s[f == fo] = A[f == fo] @ w
    Xk = Xk.assign(new=s)
    top = Xk.sort_values(["molecule_id", "new", "rank"], ascending=[True, False, True], kind="mergesort") \
        .groupby("molecule_id").head(1)
    hit = top.set_index("molecule_id").is_truth.astype(float)
    return hit, np.mean(ws, 0), np.std(ws, 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="c3h")
    a = ap.parse_args()
    D = pd.read_parquet(OUT / f"t3_rows_{a.world}.parquet")
    F = pd.read_parquet(OUT / f"t3_site_{a.world}.parquet")
    m = pd.read_parquet(paths.PROCESSED / "va_score" / "molecules.parquet")
    fold = dict(zip(m.molecule_id.astype(str), m.fold.astype(int)))
    X = row_features(D, F)
    rep: dict = {"world": a.world, "n_molecules_truth_top10": int(D.molecule_id.nunique()),
                 "rows": int(len(D)), "rows_with_anchor_spectrum": float(X.has.mean()),
                 "truth_rows_with_anchor_spectrum": float(X[X.is_truth].has.mean()),
                 "rank1_rows_with_anchor": float(X[X["rank"] == 1].has.mean()),
                 "molecules_with_any_anchor": float(X.groupby("molecule_id").has.max().mean())}
    base1 = D[(D["rank"] == 1)].set_index("molecule_id").is_truth.astype(float)
    rep["joint_top1"] = round(float(base1.sum()) / N_ALL, 4)
    sets = {
        "joint+site": ["score", "site"],
        "joint+site_rel": ["score", "site_rel"],
        "joint+has": ["score", "has"],
        "joint+seedsim": ["score", "has", "qx", "mx"],
        "joint+site4": ["score", "has", "c_sh", "c_un", "site_rel"],
        "joint+all": ["score", "has", "ln_anchor", "qx", "mx", "c_sh", "c_un", "site_rel", "tmax"],
    }
    rng = np.random.default_rng(0)
    for k in (5, 10):
        for name, cols in sets.items():
            hit, w, wsd = fit_eval(X, cols, k, fold)
            b = base1.reindex(hit.index).fillna(0.0)
            d = (hit - b).to_numpy()
            # molecules outside the probe contribute 0 difference
            full = np.r_[d, np.zeros(N_ALL - len(d))]
            bs = [full[rng.integers(0, N_ALL, N_ALL)].mean() for _ in range(2000)]
            rep[f"k{k}:{name}"] = {"top1": round(float(hit.sum()) / N_ALL, 4), "delta": round(float(d.sum()) / N_ALL, 4),
                                   "ci95": [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
                                   "gained": int((d > 0).sum()), "lost": int((d < 0).sum()),
                                   "w": {c: round(float(v), 3) for c, v in zip(cols, w)},
                                   "w_fold_sd": {c: round(float(v), 3) for c, v in zip(cols, wsd)}}
            print(k, name, rep[f"k{k}:{name}"], flush=True)
    # diagnostic: pure position signal among sibling rows of one anchor and rule
    Fz = F[F.dmass.abs() > 1e-3].copy()
    Fz["site"] = (Fz.a_sh - Fz.b_sh) + (Fz.a_un - Fz.b_un)
    tk = set(zip(D[D.is_truth].molecule_id, D[D.is_truth].ik14))
    Fz["y"] = [(x, y) in tk for x, y in zip(Fz.molecule_id, Fz.ik14)]
    b = Fz.sort_values("site", ascending=False).drop_duplicates(["molecule_id", "ik14", "struct_idx", "rule", "cls"])
    n = w_ = t_ = 0
    exp = 0.0
    for _, g in b.groupby(["molecule_id", "struct_idx", "rule", "cls"]):
        if len(g) < 2 or g.y.sum() != 1:
            continue
        n += 1
        s = g.site.to_numpy(); yy = g.y.to_numpy()
        st = s[yy][0]
        above, tie = (s > st).sum(), (s == st).sum()
        w_ += (above == 0) / tie
        exp += 1.0 / len(g)
    rep["sibling_groups"] = {"n": n, "site_top1": round(w_ / max(n, 1), 4), "random_top1": round(exp / max(n, 1), 4)}
    print("sibling groups (same anchor, rule, class; truth + positional isomers):", rep["sibling_groups"])
    (OUT / f"t3_eval_{a.world}.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rep.items() if not k.startswith("k")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
