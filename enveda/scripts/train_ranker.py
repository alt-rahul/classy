"""R8 joint ranker: out-of-fold evaluation, feature-group ablations, rank-1 gate, final fit.

Reads the R5 feature tables (``scripts/build_features.py``), fits LightGBM lambdarank models
(``casmi.ranker``) cross-fitted by the holdout fold, scores every variant with the protocol-v2
LB proxy (``validation.proxy_report``; paired bootstrap against b1 and against the full model)
and writes ``<val-dir>/results_v2_<tag>_<variant>.parquet`` (so ``scripts/evaluate.py
--compare`` works on them), ``<val-dir>/r8_<tag>.json`` and the printed table.

Subcommands:
    python scripts/train_ranker.py cv --features data/processed/features/fast --tag r8fast \\
        --variants b1 b1+priors b1+fragments b1+analogs all all-priors all-fragments all-analogs
    python scripts/train_ranker.py fit --features data/processed/features/fast \\
        --groups b1 priors formula fragments analogs encoder context --out models/ranker/v1

Variant names: ``all`` (cfg.rank_groups), ``all-<group>`` (drop one), ``b1+<g1>+<g2>`` (b1 plus
groups), ``all-syn`` (C2-PC groups left out of training), ``gate`` (``all`` with the rank-1
gate; base ranker on cfg.rank_gate_groups).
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
from casmi.config import load_config
from casmi.log import get_logger, log_run, peak_rss_mb

ID = ["set", "cell", "molecule_id", "ik14", "smiles", "formula", "tier", "is_truth", "source_rank",
      "abs_ppm_err", "score"]


def parse_variant(name: str, all_groups: list[str]) -> tuple[list[str], dict]:
    opts: dict = {}
    if name == "gate":
        return list(all_groups), {"gate": True}
    if name == "all-syn":
        return list(all_groups), {"no_syn": True}
    if name == "all":
        return list(all_groups), opts
    if name.startswith("all-"):
        drop = name[4:].split("-")
        return [g for g in all_groups if g not in drop], opts
    parts = name.split("+")
    return parts, opts


def load(features_dir: Path, cfg, lg):
    from casmi.features import load_tables
    from casmi.ranker import prepare_table

    t0 = time.perf_counter()
    df = load_tables(features_dir)
    df = prepare_table(df)
    base = pd.read_parquet(features_dir / "base_results.parquet")
    mk = base.drop_duplicates(["set", "molecule_id"]).set_index(["set", "molecule_id"])
    idx = pd.MultiIndex.from_arrays([df["set"].astype(str), df["molecule_id"].astype(str)])
    df["mkey"] = mk["mkey"].reindex(idx).to_numpy(object)
    df["fold"] = mk["fold"].reindex(idx).to_numpy()
    lg.info("feature tables %s: %d rows, %d groups, %d columns, %.1f s, RSS %.0f MB", features_dir,
            len(df), int(df["_g"].max()) + 1, df.shape[1], time.perf_counter() - t0, peak_rss_mb())
    return df, base


def evaluate_scores(df, score, base, b1_struct, cfg, kc, n_jobs):
    from casmi.validation import ranks_from_pools, rescore_table

    pools = df[["set", "cell", "molecule_id", "ik14", "smiles", "is_truth", "source_rank",
                "abs_ppm_err"]].assign(_s=np.asarray(score, np.float64))
    ranks = ranks_from_pools(pools, cfg, "_s", exact=True, n_jobs=n_jobs, fallback=base, key_cache=kc)
    t = rescore_table(base, ranks)
    if b1_struct is not None and len(b1_struct):
        t = pd.concat([t, b1_struct[t.columns]], ignore_index=True)
    return t


def cmd_cv(args, cfg, lg) -> int:
    from casmi.features import feature_columns
    from casmi.ranker import apply_gate, cross_fit, flip_report, gate_fit, group_weights
    from casmi.splits import load_holdout_v2, load_holdout_v2_meta
    from casmi.validation import (load_pool_keys, paired_report, proxy_report, save_pool_keys,
                                  v2_attributes)

    ho2 = load_holdout_v2(args.holdout_v2)
    attrs = v2_attributes(ho2)
    meta = load_holdout_v2_meta(args.holdout_v2)
    df, base = load(args.features, cfg, lg)
    b1 = pd.read_parquet(args.val_dir / f"results_v2_{args.b1}.parquet")
    b1_struct = b1[b1["structural"].astype(bool) & b1["cell"].isin(["C3h", "C3e"])]
    groups = df.groupby("_g").agg(rcell=("rcell", "first"), mkey=("mkey", "first"),
                                  fold=("fold", "first"), set=("set", "first"))
    gw = group_weights(groups, attrs, cfg, meta)
    gw = gw / gw[gw > 0].mean()
    folds = df["fold"].to_numpy()
    kc_dir = args.features
    kc = load_pool_keys(kc_dir)
    n0 = len(kc)
    avail = [c for c in df.columns]
    all_groups = list(cfg.rank_groups)
    seeds = [cfg.seed + k for k in range(args.seeds)]
    res: dict = {"features": str(args.features), "seeds": seeds, "variants": {}}
    tabs: dict = {}
    # fallback fusion on the shortlist (the build run) and b1 on the full pool
    t_base = evaluate_scores(df, df["score"].to_numpy(np.float64), base, b1_struct, cfg, kc, cfg.n_jobs)
    tabs["b1_shortlist"] = t_base
    oof_cache: dict = {}
    for v in args.variants:
        grp, opts = parse_variant(v, all_groups)
        feats = feature_columns(grp, avail)
        t0 = time.perf_counter()
        train_groups = None
        if opts.get("no_syn"):
            train_groups = (groups["rcell"] != "C2-PC").to_numpy()
        key = (tuple(grp), bool(opts.get("no_syn")))
        if key in oof_cache:
            oof = oof_cache[key]
        else:
            oof = cross_fit(df, feats, gw, folds, cfg, seeds, train_groups=train_groups,
                            n_trees=args.n_trees)
            oof_cache[key] = oof
        extra = {}
        score = oof
        if opts.get("gate"):
            bfeats = feature_columns(list(cfg.rank_gate_groups), avail)
            bkey = (tuple(cfg.rank_gate_groups), False)
            if bkey not in oof_cache:
                oof_cache[bkey] = cross_fit(df, bfeats, gw, folds, cfg, seeds, n_trees=args.n_trees)
            boof = oof_cache[bkey]
            fg = groups["fold"].to_numpy()
            gf = gate_fit(df, boof, oof, gw, cfg.rank_gate_precision, folds_g=fg)
            score, fl = apply_gate(df, boof, oof, gf["per_fold"], folds_g=fg)
            extra["gate"] = {"threshold_all": gf["threshold"], "per_fold": gf["per_fold"],
                             "flips": flip_report(fl, df)}
            _, fl_un = apply_gate(df, boof, oof, -np.inf)
            extra["ungated_flips"] = flip_report(fl_un, df)
        t = evaluate_scores(df, score, base, b1_struct, cfg, kc, cfg.n_jobs)
        tabs[v] = t
        t.to_parquet(args.out_dir / f"results_v2_{args.tag}_{v}.parquet", index=False)
        rep = proxy_report(t, attrs, cfg, panel=args.panel, meta=meta)
        res["variants"][v] = {"groups": grp, "n_features": len(feats), "seconds": round(time.perf_counter() - t0, 1),
                              "P": {m: d["P"] for m, d in rep["mixes"].items()},
                              "P_ci": {m: d.get("P_ci") for m, d in rep["mixes"].items()},
                              "cells_A": {c: d.get("mrr") for c, d in rep["mixes"]["A"]["cells"].items()},
                              "top1_A": rep["mixes"]["A"]["P_top1"], **extra}
        lg.info("variant %-16s %3d features: P(A) %.4f %s  P(B) %.4f  P(C) %.4f  cells %s (%.0f s)", v, len(feats),
                rep["mixes"]["A"]["P"], [round(x, 4) for x in rep["mixes"]["A"]["P_ci"]],
                rep["mixes"]["B"]["P"], rep["mixes"]["C"]["P"],
                {c: round(x, 4) for c, x in res["variants"][v]["cells_A"].items() if x is not None},
                time.perf_counter() - t0)
        if len(kc) > n0:
            save_pool_keys(kc_dir, kc)
            n0 = len(kc)
        if args.save_oof:
            np.save(args.features / f"oof_{args.tag}_{v}.npy", score)
        (args.out_dir / f"r8_{args.tag}.json").write_text(json.dumps(res, indent=2, default=float))
    # paired comparisons
    ref = args.reference if args.reference in tabs else None
    for v, t in tabs.items():
        cmp = {}
        pb = paired_report(b1, t, attrs, cfg, panel=args.panel, meta=meta)
        cmp["vs_b1"] = {m: {"diff": d["diff"], "ci": d["ci"]} for m, d in pb["mixes"].items()}
        cmp["vs_b1_cells_A"] = {c: {"diff": x["diff"], "ci": x["ci"]} for c, x in pb["mixes"]["A"]["cells"].items()}
        cmp["adopt_vs_b1"] = pb.get("adopt")
        if ref and v != ref:
            pr = paired_report(t, tabs[ref], attrs, cfg, panel=args.panel, meta=meta)
            cmp[f"{ref}_minus_this"] = {m: {"diff": d["diff"], "ci": d["ci"]} for m, d in pr["mixes"].items()}
        res["variants"].setdefault(v, {})["paired"] = cmp
        a = cmp["vs_b1"]["A"]
        msg = f"{v:<16s} vs b1: P(A) {a['diff']:+.4f} [{a['ci'][0]:+.4f}, {a['ci'][1]:+.4f}]"
        if ref and v != ref:
            r = cmp[f"{ref}_minus_this"]["A"]
            msg += f"; {ref} minus this {r['diff']:+.4f} [{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}]"
        lg.info(msg)
    rep0 = proxy_report(tabs["b1_shortlist"], attrs, cfg, panel=args.panel, meta=meta)
    res["b1_shortlist"] = {"P": {m: d["P"] for m, d in rep0["mixes"].items()},
                           "cells_A": {c: d.get("mrr") for c, d in rep0["mixes"]["A"]["cells"].items()}}
    rb = proxy_report(b1, attrs, cfg, panel=args.panel, meta=meta)
    res["b1"] = {"P": {m: d["P"] for m, d in rb["mixes"].items()},
                 "P_ci": {m: d.get("P_ci") for m, d in rb["mixes"].items()},
                 "cells_A": {c: d.get("mrr") for c, d in rb["mixes"]["A"]["cells"].items()}}
    (args.out_dir / f"r8_{args.tag}.json").write_text(json.dumps(res, indent=2, default=float))
    lg.info("b1 (full pool) P(A) %.4f; b1 fusion on the shortlist P(A) %.4f", rb["mixes"]["A"]["P"],
            rep0["mixes"]["A"]["P"])
    return 0


def cmd_fit(args, cfg, lg) -> int:
    from casmi.features import feature_columns
    from casmi.ranker import RankerModel, cross_fit, fit, gate_fit, group_weights
    from casmi.splits import load_holdout_v2, load_holdout_v2_meta
    from casmi.validation import v2_attributes

    ho2 = load_holdout_v2(args.holdout_v2)
    attrs = v2_attributes(ho2)
    meta = load_holdout_v2_meta(args.holdout_v2)
    df, base = load(args.features, cfg, lg)
    groups = df.groupby("_g").agg(rcell=("rcell", "first"), mkey=("mkey", "first"),
                                  fold=("fold", "first"))
    gw = group_weights(groups, attrs, cfg, meta)
    gw = gw / gw[gw > 0].mean()
    avail = list(df.columns)
    grp = list(args.groups or cfg.rank_groups)
    feats = feature_columns(grp, avail)
    seeds = [cfg.seed + k for k in range(int(args.seeds or cfg.rank_n_seeds))]
    usable = df.groupby("_g")["is_truth"].transform("any").to_numpy(bool)
    tr = df.loc[usable]
    t0 = time.perf_counter()
    boosters = [fit(tr, feats, gw, cfg, seed=s, n_trees=args.n_trees) for s in seeds]
    lg.info("full ranker: %d features, %d seeds, %d rows, %.0f s", len(feats), len(seeds), len(tr),
            time.perf_counter() - t0)
    base_b, bfeats, thr = [], [], float("inf")
    gate_info = {}
    if args.gate:
        bfeats = feature_columns(list(cfg.rank_gate_groups), avail)
        base_b = [fit(tr, bfeats, gw, cfg, seed=s, n_trees=args.n_trees) for s in seeds]
        # threshold from out-of-fold scores (one seed each, as in cv)
        folds = df["fold"].to_numpy()
        oof_f = cross_fit(df, feats, gw, folds, cfg, seeds[:1], n_trees=args.n_trees)
        oof_b = cross_fit(df, bfeats, gw, folds, cfg, seeds[:1], n_trees=args.n_trees)
        gf = gate_fit(df, oof_b, oof_f, gw, cfg.rank_gate_precision)
        thr = float(gf["threshold"])
        gate_info = {"threshold": thr, "precision": cfg.rank_gate_precision}
        lg.info("gate: base %d features, threshold %.4f", len(bfeats), thr)
    imp = pd.Series(np.mean([b.feature_importance("gain") for b in boosters], axis=0), index=feats)
    imp = (imp / imp.sum()).sort_values(ascending=False)
    model = RankerModel(features=feats, boosters=boosters, base_features=bfeats, base_boosters=base_b,
                        threshold=thr, meta={"groups": grp, "seeds": seeds, "features_dir": str(args.features),
                                             "n_rows": int(len(tr)), "n_groups": int(groups.shape[0]),
                                             "mix": cfg.rank_mix, "pc_cap": cfg.rank_pc_weight_cap,
                                             "n_trees": int(args.n_trees or cfg.rank_n_trees),
                                             "gate": gate_info, "importance_top30": imp.head(30).round(5).to_dict()})
    out = model.save(args.out)
    lg.info("saved %s; top features by gain: %s", out, imp.head(25).round(4).to_dict())
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("cv", "fit"):
        p = sub.add_parser(name)
        p.add_argument("--config", type=Path, default=paths.ROOT / "configs" / "r1_ranker.yaml")
        p.add_argument("--features", type=Path, default=paths.PROCESSED / "features" / "fast")
        p.add_argument("--holdout-v2", type=Path, default=paths.SPLITS / "holdout_v2.csv")
        p.add_argument("--val-dir", type=Path, default=paths.PROCESSED / "validation")
        p.add_argument("--panel", choices=["fast", "full"], default="fast")
        p.add_argument("--n-trees", type=int, default=None)
        p.add_argument("--seeds", type=int, default=None)
    cv = sub.choices["cv"]
    cv.add_argument("--tag", default="r8")
    cv.add_argument("--variants", nargs="+", default=["b1", "all"])
    cv.add_argument("--reference", default="all")
    cv.add_argument("--b1", default="b1_library_prior", help="results_v2_<this> of the b1 run")
    cv.add_argument("--save-oof", action="store_true")
    cv.add_argument("--out-dir", type=Path, default=None, help="results and summary (default --val-dir)")
    ft = sub.choices["fit"]
    ft.add_argument("--groups", nargs="+", default=None)
    ft.add_argument("--gate", action="store_true")
    ft.add_argument("--out", type=Path, default=paths.MODELS / "ranker" / "v1")
    args = ap.parse_args(argv)
    lg = get_logger("train_ranker")
    log_run(lg, args)
    cfg = load_config(args.config)
    if args.cmd == "cv":
        if args.seeds is None:
            args.seeds = 1
        args.out_dir = paths.ensure_dir(args.out_dir or args.val_dir)
        return cmd_cv(args, cfg, lg)
    return cmd_fit(args, cfg, lg)


if __name__ == "__main__":
    sys.exit(main())
