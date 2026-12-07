"""X1 offline check: list-wide reciprocal-rank fusion of a base ranking with two scorers.

The rank-3 team's final order is ``1/(k+base_pos) + 1/(k+r_fwd) + 1/(k+r_x)`` over the whole
top-25 list (k = 10, ungated). This script measures the same formula on our validation harness
(fast panel, cells C1 and C2-NP, out of fold):

- base: top 25 (ik14 de-duplicated) of an out-of-fold score over the R5 feature tables:
  ``r8`` (R8 v1, ``oof_r8final_all.npy``; uses fragments, no encoder), ``r8nofrag`` (R8 trained
  without the fragment group, ``--oof-nofrag``; no encoder either) and ``b1`` (the stored b1
  fusion ``score``: library match plus DB prior, neither scorer);
- scorer "fwd": MetFrag-lite ``frag_score`` of the same feature-table row;
- scorer "x": the contrastive encoder (``data/processed/encoder/scores_<cell>.parquet``, e1,
  holdout-free), mean of the within-list z-scores of enc_cos and enc_ll.

Scorer ranks are taken within the 25-entry list (z-score, missing values at z = 0, ties by base
position). Arms: (a) rank 1 fixed, ranks 2-25 re-ordered by the fused score; (b) ungated.
Per cell and pooled: MRR@25, top-1, the share of lists whose leader changed, wins / losses of
changed leaders and their precision wins / (wins + losses), with a paired bootstrap interval of
the MRR gain.

    python scripts/eval_listfuse.py [--oof-nofrag PATH] [--out data/processed/listfuse/offline.json]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from casmi import paths
from casmi.log import get_logger, log_run, peak_rss_mb

CELLS = ("C1", "C2-NP")
TOPN = 25


def load_rows(features: Path) -> pd.DataFrame:
    """The feature-table rows in the exact order of ``train_ranker.load`` (so OOF arrays align)."""
    from casmi.features import load_tables
    from casmi.ranker import prepare_table

    df = load_tables(features, columns=["set", "cell", "molecule_id", "ik14", "score", "is_truth", "frag_score"])
    return prepare_table(df)


def top_frame(df: pd.DataFrame, score: np.ndarray, cells=CELLS) -> pd.DataFrame:
    from casmi.ranker import top_lists

    tl = top_lists(df, score, TOPN)
    rows = tl["row"].to_numpy(np.int64)
    out = pd.DataFrame({
        "g": tl["_g"].to_numpy(np.int64), "pos": tl["rank"].to_numpy(np.int64),
        "set": df["set"].astype(str).to_numpy(object)[rows], "cell": df["cell"].astype(str).to_numpy(object)[rows],
        "molecule_id": df["molecule_id"].astype(str).to_numpy(object)[rows],
        "ik14": df["ik14"].astype(str).to_numpy(object)[rows],
        "truth": df["is_truth"].astype(bool).to_numpy()[rows],
        "frag": df["frag_score"].to_numpy(np.float64)[rows]})
    return out[out["cell"].isin(cells)].reset_index(drop=True)


def attach_encoder(t: pd.DataFrame, enc_dir: Path, cols=("enc_cos", "enc_ll", "enc_con")) -> pd.DataFrame:
    import pyarrow.parquet as pq

    parts = []
    for c in sorted(t["cell"].unique()):
        sub = t[t["cell"] == c]
        e = pq.read_table(enc_dir / f"scores_{c}.parquet", columns=["molecule_id", "ik14", *cols]).to_pandas()
        e["molecule_id"] = e["molecule_id"].astype(str)
        e["ik14"] = e["ik14"].astype(str)
        want = set(zip(sub["molecule_id"], sub["ik14"]))
        e = e[[k in want for k in zip(e["molecule_id"], e["ik14"])]]
        e = e.groupby(["molecule_id", "ik14"], sort=False)[list(cols)].max().reset_index()
        parts.append(sub.merge(e, on=["molecule_id", "ik14"], how="left"))
    out = pd.concat(parts, ignore_index=True).sort_values(["g", "pos"], kind="mergesort").reset_index(drop=True)
    assert len(out) == len(t)
    return out


def zlist(t: pd.DataFrame, col: str) -> np.ndarray:
    """Within-list z-score, NaN -> 0 (lists with < 2 finite values or no spread: all 0)."""
    x = t[col].to_numpy(np.float64)
    g = t["g"].to_numpy()
    s = pd.Series(x)
    n = s.notna().groupby(g).transform("sum").to_numpy()
    mu = s.groupby(g).transform("mean").to_numpy()
    sd = s.groupby(g).transform(lambda v: v.std(ddof=0)).to_numpy()
    z = (x - mu) / np.where(sd > 1e-12, sd, np.nan)
    z[(n < 2) | ~np.isfinite(z)] = 0.0
    return z


def list_rank(t: pd.DataFrame, z: np.ndarray) -> np.ndarray:
    """1-based rank by z (descending) inside each list, ties by base position."""
    o = np.lexsort((t["pos"].to_numpy(), -z, t["g"].to_numpy()))
    r = np.empty(len(t), np.int64)
    r[o] = pd.Series(t["g"].to_numpy()[o]).groupby(t["g"].to_numpy()[o]).cumcount().to_numpy() + 1
    return r


def fuse(t: pd.DataFrame, ranks: list[np.ndarray], k: float, arm: str) -> np.ndarray:
    """New 1-based position of every row."""
    pos = t["pos"].to_numpy(np.float64)
    f = 1.0 / (k + pos)
    for r in ranks:
        f = f + 1.0 / (k + r)
    if arm == "a":
        f = np.where(pos == 1, np.inf, f)
    o = np.lexsort((pos, -f, t["g"].to_numpy()))
    newpos = np.empty(len(t), np.int64)
    go = t["g"].to_numpy()[o]
    newpos[o] = pd.Series(go).groupby(go).cumcount().to_numpy() + 1
    return newpos


def per_group(t: pd.DataFrame, newpos: np.ndarray, groups: pd.DataFrame) -> pd.DataFrame:
    """rr, top1, leader changed / win / loss per group (groups without the truth in the list: rr 0)."""
    g = t["g"].to_numpy()
    tr = t["truth"].to_numpy()
    big = np.where(tr, newpos, 10**6)
    best = pd.Series(big).groupby(g).min()
    r = best.reindex(groups.index).fillna(10**6).to_numpy()
    rr = np.where(r <= TOPN, 1.0 / r, 0.0)
    lead_new = pd.Series(np.where(newpos == 1, t["pos"].to_numpy(), 0)).groupby(g).max().reindex(groups.index).fillna(1)
    changed = lead_new.to_numpy() != 1
    new_lead_truth = pd.Series(tr & (newpos == 1)).groupby(g).any().reindex(groups.index).fillna(False).to_numpy()
    old_lead_truth = pd.Series(tr & (t["pos"].to_numpy() == 1)).groupby(g).any().reindex(groups.index).fillna(False).to_numpy()
    return pd.DataFrame({"rr": rr, "top1": r == 1, "changed": changed, "win": changed & new_lead_truth,
                         "loss": changed & old_lead_truth}, index=groups.index)


def summarise(base: pd.DataFrame, arm: pd.DataFrame, n_boot: int, seed: int) -> dict:
    d = arm["rr"].to_numpy() - base["rr"].to_numpy()
    rng = np.random.default_rng(seed)
    n = len(d)
    bs = np.array([d[rng.integers(0, n, n)].mean() for _ in range(n_boot)]) if n_boot and n else np.array([np.nan])
    w, l_, c = int(arm["win"].sum()), int(arm["loss"].sum()), int(arm["changed"].sum())
    return {"n": n, "mrr": round(float(arm["rr"].mean()), 4), "mrr_base": round(float(base["rr"].mean()), 4),
            "gain": round(float(d.mean()), 4), "gain_ci90": [round(float(np.quantile(bs, 0.05)), 4),
                                                             round(float(np.quantile(bs, 0.95)), 4)],
            "top1": round(float(arm["top1"].mean()), 4), "top1_base": round(float(base["top1"].mean()), 4),
            "r1_changed": round(c / max(n, 1), 4), "wins": w, "losses": l_,
            "prec_wl": round(w / (w + l_), 3) if (w + l_) else None, "prec_raw": round(w / c, 3) if c else None}


def evaluate(t: pd.DataFrame, fams: dict[str, list[str]], ks, arms, n_boot: int, seed: int) -> dict:
    groups = t.groupby("g").agg(cell=("cell", "first"), set=("set", "first"))
    base = per_group(t, t["pos"].to_numpy(), groups)
    ranks = {f: list_rank(t, np.mean([zlist(t, c) for c in cols], axis=0)) for f, cols in fams.items()}
    out: dict = {"scorer_alone": {}}
    for f, r in ranks.items():   # each scorer alone as the ranking (diagnostic)
        pg = per_group(t, r, groups)
        out["scorer_alone"][f] = {"mrr": round(float(pg["rr"].mean()), 4), "top1": round(float(pg["top1"].mean()), 4)}
    for k in ks:
        for arm in arms:
            pg = per_group(t, fuse(t, list(ranks.values()), k, arm), groups)
            key = f"k{k:g}_{arm}"
            res = {"all": summarise(base, pg, n_boot, seed)}
            for c in sorted(groups["cell"].unique()):
                m = (groups["cell"] == c).to_numpy()
                res[c] = summarise(base[m], pg[m], n_boot, seed)
                for s in sorted(groups.loc[m, "set"].unique()):
                    ms = m & (groups["set"] == s).to_numpy()
                    res[f"{c}/{s}"] = summarise(base[ms], pg[ms], 0, seed)
            out[key] = res
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--features", type=Path, default=paths.PROCESSED / "features" / "fast")
    ap.add_argument("--oof-r8", type=Path, default=paths.PROCESSED / "features" / "fast" / "oof_r8final_all.npy")
    ap.add_argument("--oof-nofrag", type=Path, default=None, help="OOF of R8 trained without the fragment group")
    ap.add_argument("--enc-dir", type=Path, default=paths.PROCESSED / "encoder")
    ap.add_argument("--ks", type=float, nargs="+", default=[5, 10, 20])
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--out", type=Path, default=paths.PROCESSED / "listfuse" / "offline.json")
    a = ap.parse_args(argv)
    lg = get_logger("eval_listfuse")
    log_run(lg, a)
    t0 = time.perf_counter()
    df = load_rows(a.features)
    bases = {"r8": np.load(a.oof_r8), "b1": df["score"].to_numpy(np.float64)}
    if a.oof_nofrag is not None:
        bases["r8nofrag"] = np.load(a.oof_nofrag)
    for k, v in bases.items():
        assert len(v) == len(df), (k, len(v), len(df))
    fam_sets = {"enc+frag": {"fwd": ["frag"], "x": ["enc_cos", "enc_ll"]},
                "enc_only": {"x": ["enc_cos", "enc_ll"]}, "frag_only": {"fwd": ["frag"]},
                "enccon+frag": {"fwd": ["frag"], "x": ["enc_con"]}}
    res: dict = {"topn": TOPN, "cells": list(CELLS), "bases": {}}
    for name, sc in bases.items():
        t = attach_encoder(top_frame(df, sc), a.enc_dir)
        cov = {c: round(float(t[c].notna().mean()), 4) for c in ("frag", "enc_cos", "enc_ll", "enc_con")}
        lg.info("base %s: %d rows, %d lists, coverage %s", name, len(t), t["g"].nunique(), cov)
        res["bases"][name] = {"coverage": cov}
        for fs, fams in fam_sets.items():
            main_set = fs == "enc+frag"
            ev = evaluate(t, fams, a.ks if main_set else [10], ("a", "b"), a.n_boot if main_set else 200, a.seed)
            res["bases"][name][fs] = ev
            for key in [k for k in ev if k.startswith("k")]:
                r = ev[key]
                lg.info("%-8s %-11s %-6s all gain %+.4f %s prec %s chg %.3f | C1 %+.4f prec %s | C2-NP %+.4f prec %s",
                        name, fs, key, r["all"]["gain"], r["all"]["gain_ci90"], r["all"]["prec_wl"],
                        r["all"]["r1_changed"], r["C1"]["gain"], r["C1"]["prec_wl"], r["C2-NP"]["gain"],
                        r["C2-NP"]["prec_wl"])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    lg.info("wrote %s (%.0f s, peak RSS %.0f MB)", a.out, time.perf_counter() - t0, peak_rss_mb())
    return 0


if __name__ == "__main__":
    sys.exit(main())
