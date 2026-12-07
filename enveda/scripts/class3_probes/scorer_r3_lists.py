"""Probe: structure of the rank-3 team's public OOF lists (no truth column; intelligence only).

    python scripts/class3_probes/scorer_r3_lists.py PATH/oof_lists_aprio3way.parquet

Reports score ranges of the two member scorers, their agreement with the base order and
with each other, how often and from which base position the leader changes, by class,
timsTOF flag and library_max band.
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr

d = pd.read_parquet(sys.argv[1])
print(d.shape, d.columns.tolist())
print(d[["fwdlite", "d1b", "base_pos", "library_max"]].describe().T.to_string())
g = d.groupby("qid")
d["n"] = g["rank"].transform("size")
for c in ("fwdlite", "d1b"):
    d["r_" + c] = g[c].rank(ascending=False, method="first", na_option="bottom")
q = d[d["rank"] == 1].set_index("qid")
q1 = d[d["base_pos"] == 1].set_index("qid")
meta = g.agg(cls=("cls", "first"), tims=("timstof", "first"), lm=("library_max", "first"), n=("rank", "size"))
meta["lead_base_pos"] = q["base_pos"].reindex(meta.index)
meta["lead_rf"] = q["r_fwdlite"].reindex(meta.index)
meta["lead_rd"] = q["r_d1b"].reindex(meta.index)
meta["b1_rf"] = q1["r_fwdlite"].reindex(meta.index)
meta["b1_rd"] = q1["r_d1b"].reindex(meta.index)
meta["b1_final"] = q1["rank"].reindex(meta.index)
meta["kept"] = meta["lead_base_pos"] == 1
meta["lmband"] = pd.cut(meta["lm"].fillna(0), [-1, 0.3, 0.6, 0.825, 0.95, 2], labels=["<0.3", "0.3-0.6", "0.6-0.825", "0.825-0.95", ">=0.95"])
print("\nquestions", len(meta), "by class", meta["cls"].value_counts().to_dict(), "tims", meta["tims"].mean())
print("\nleader kept by class x tims:\n", meta.groupby(["cls", "tims"])["kept"].agg(["mean", "size"]).round(3).to_string())
print("\nleader kept by class x library_max band:\n", meta.groupby(["cls", "lmband"], observed=True)["kept"].agg(["mean", "size"]).round(3).to_string())
ch = meta[~meta["kept"]]
print("\nbase position of the new leader (changed lists), by class:")
print(pd.crosstab(ch["cls"], ch["lead_base_pos"].clip(upper=8), normalize="index").round(3).to_string())
print("\nscorer ranks of the new leader (changed lists): both rank1 %.3f, fwd rank1 %.3f, d1b rank1 %.3f" % (
    ((ch["lead_rf"] == 1) & (ch["lead_rd"] == 1)).mean(), (ch["lead_rf"] == 1).mean(), (ch["lead_rd"] == 1).mean()))
print("where the displaced base leader ends (final rank):", ch["b1_final"].clip(upper=6).value_counts(normalize=True).sort_index().round(3).to_dict())
print("\nscorers on the base leader, all lists: fwd puts it first %.3f, d1b first %.3f, both %.3f, neither %.3f" % (
    (meta["b1_rf"] == 1).mean(), (meta["b1_rd"] == 1).mean(), ((meta["b1_rf"] == 1) & (meta["b1_rd"] == 1)).mean(),
    ((meta["b1_rf"] != 1) & (meta["b1_rd"] != 1)).mean()))
print(meta.groupby("cls").apply(lambda m: pd.Series({"fwd_first": (m["b1_rf"] == 1).mean(), "d1b_first": (m["b1_rd"] == 1).mean(),
      "both": ((m["b1_rf"] == 1) & (m["b1_rd"] == 1)).mean(), "median_n": m["n"].median()})).round(3).to_string())
# rank agreement
rows = []
for qid, x in d[d["n"] >= 8].groupby("qid"):
    a, b, c = x["base_pos"].to_numpy(), x["r_fwdlite"].to_numpy(), x["r_d1b"].to_numpy()
    rows.append((spearmanr(a, b)[0], spearmanr(a, c)[0], spearmanr(b, c)[0]))
    if len(rows) >= 2500:
        break
r = np.nanmean(np.array(rows), axis=0)
print("\nmean within-list Spearman: base~fwdlite %.3f, base~d1b %.3f, fwdlite~d1b %.3f (first %d lists)" % (*r, len(rows)))
# top-2 pair: does a scorer prefer base rank 2 over base rank 1?
p = d[d["base_pos"].isin([1, 2])].pivot_table(index="qid", columns="base_pos", values=["fwdlite", "d1b"])
p = p.dropna()
m2 = meta.reindex(p.index)
for c in ("fwdlite", "d1b"):
    pref2 = p[(c, 2)] > p[(c, 1)]
    print(f"{c}: prefers base rank 2 over rank 1 in", pref2.groupby(m2["cls"]).mean().round(3).to_dict())
both = (p[("fwdlite", 2)] > p[("fwdlite", 1)]) & (p[("d1b", 2)] > p[("d1b", 1)])
print("both prefer base rank 2:", both.groupby(m2["cls"]).mean().round(3).to_dict())
print("\nscore scale by rank-in-scorer (median): fwdlite r1 %.3f r2 %.3f r5 %.3f | d1b r1 %.3f r2 %.3f r5 %.3f" % (
    d.loc[d.r_fwdlite == 1, "fwdlite"].median(), d.loc[d.r_fwdlite == 2, "fwdlite"].median(), d.loc[d.r_fwdlite == 5, "fwdlite"].median(),
    d.loc[d.r_d1b == 1, "d1b"].median(), d.loc[d.r_d1b == 2, "d1b"].median(), d.loc[d.r_d1b == 5, "d1b"].median()))
