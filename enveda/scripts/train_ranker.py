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
    """``<groups spec>[@pc=<cap>][@mix=<A|B|C>]``: options change the group weights."""
    opts: dict = {}
    if "@" in name:
        name, *rest = name.split("@")
        for r in rest:
            k, _, v = r.partition("=")
            if k == "pc":
                opts["pc_cap"] = float(v)
            elif k == "mix":
                opts["mix"] = v
            else:
                raise ValueError(f"unknown variant option {r!r}")
        grp, o2 = parse_variant(name, all_groups)
        o2.update(opts)
        return grp, o2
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

    import pyarrow.parquet as pq

    from casmi.features import feature_columns, group_features

    t0 = time.perf_counter()
    first = next(p for p in sorted(features_dir.glob("*__*.parquet"))
                 if not p.stem.endswith(("__pools", "__results")))
    have = pq.read_schema(first).names
    want = [c for c in ID if c in have] + ["db_tier", "source", "lib_pool_best", "is_pc_only", "ctx_n_sl"]
    want += feature_columns(list(group_features()), have)
    want = list(dict.fromkeys(c for c in want if c in have))
    df = load_tables(features_dir, columns=want)
    df = prepare_table(df)
    parts = [pd.read_parquet(p) for p in sorted(features_dir.glob("*__results.parquet"))]
    parts = [p for p in parts if len(p)]
    base = (pd.concat(parts, ignore_index=True) if parts
            else pd.read_parquet(features_dir / "base_results.parquet"))
    mk = base.drop_duplicates(["set", "molecule_id"]).set_index(["set", "molecule_id"])
    idx = pd.MultiIndex.from_arrays([df["set"].astype(str), df["molecule_id"].astype(str)])
    df["mkey"] = mk["mkey"].reindex(idx).to_numpy(object)
    df["fold"] = mk["fold"].reindex(idx).to_numpy()
    lg.info("feature tables %s: %d rows, %d groups, %d columns, %.1f s, RSS %.0f MB", features_dir,
            len(df), int(df["_g"].max()) + 1, df.shape[1], time.perf_counter() - t0, peak_rss_mb())
    return df, base


EVAL_MASK = None   # optional bool per row of the loaded table: rows that are evaluated


def evaluate_scores(df, score, base, b1_struct, cfg, kc, n_jobs):
    from casmi.validation import ranks_from_pools, rescore_table

    pools = df[["set", "cell", "molecule_id", "ik14", "smiles", "is_truth", "source_rank",
                "abs_ppm_err"]].assign(_s=np.asarray(score, np.float64))
    if EVAL_MASK is not None and len(EVAL_MASK) == len(pools):
        pools = pools[EVAL_MASK]
        base = base[base["mkey"].astype(str).isin(set(df.loc[EVAL_MASK, "mkey"].astype(str)))]
    ranks = ranks_from_pools(pools, cfg, "_s", exact=True, n_jobs=n_jobs, fallback=base, key_cache=kc)
    t = rescore_table(base, ranks)
    if b1_struct is not None and len(b1_struct):
        t = pd.concat([t, b1_struct[t.columns]], ignore_index=True)
    return t


def subgroup_keys(df, val_dir, nolib_cos):
    """(set, cell, molecule_id) of C2-NP / C2-PC groups whose molecule is positive mode only
    and has no library match (no LIB candidate, or the best lib_best_cos below ``nolib_cos``)."""
    from casmi.validation import load_queries

    pol = {}
    for s in sorted(set(df["set"].astype(str))):
        q, _ = load_queries(s, val_dir)
        m = q.groupby(q["molecule_id"].astype(str))["ionization_mode"].agg(
            lambda x: bool((x.astype(str).str.lower().str.startswith("pos")).all()))
        pol.update({(s, k): bool(v) for k, v in m.items()})
    lb = df.groupby(["set", "cell", "molecule_id"])["lib_pool_best"].max()
    out = set()
    for (s, c, m), v in lb.items():
        if c not in ("C2-NP", "C2-PC"):
            continue
        if not pol.get((s, m), False):
            continue
        if not np.isfinite(v) or v < nolib_cos:
            out.add((s, c, m))
    return out


def subgroup_report(t, keys, attrs, cfg, meta):
    """Weighted MRR / top-1 / top-5 per cell on the subgroup, and P(A) over it (mix A shares of
    C2-NP and C2-PC, raw and normalised to their sum)."""
    from casmi.splits import w_obs_weights
    from casmi.validation import v2_mixes

    k = list(zip(t["set"].astype(str), t["cell"].astype(str), t["molecule_id"].astype(str)))
    sub = t[np.array([x in keys for x in k], bool) & t["in_cell"].astype(bool)].copy()
    alpha = float((meta.get("alpha") or {}).get("A", 0.0))
    a = attrs.reindex(sub["mkey"].astype(str))
    wf = a["w_fast"].astype(float).fillna(0.0).to_numpy()
    wo = w_obs_weights(a["pmid_count"].to_numpy(), alpha)
    sub["w"] = np.where(sub["cell"] == "C2-NP", wf * wo, wf)
    out = {}
    for c, g in sub.groupby("cell"):
        w = g["w"].to_numpy()
        rr = g["rr"].astype(float).fillna(0.0).to_numpy()
        rk = g["rank"].astype(float).fillna(0).to_numpy()
        out[c] = {"n": int(len(g)), "mrr": float((w * rr).sum() / w.sum()),
                  "top1": float((w * (rk == 1)).sum() / w.sum()),
                  "top5": float((w * ((rk >= 1) & (rk <= 5))).sum() / w.sum()),
                  "mrr_unweighted": float(rr.mean())}
    pi = v2_mixes(cfg)["A"]
    num = pi[1] * out.get("C2-NP", {}).get("mrr", 0.0) + pi[2] * out.get("C2-PC", {}).get("mrr", 0.0)
    out["P_A"] = float(num)
    out["P_A_normalised"] = float(num / (pi[1] + pi[2]))
    return out


def export_predictions(df, score, gw, groups, out_dir, lg, k=50):
    """Cross-fitted calibrated p_true for the top-k list of every group; one parquet per cell."""
    from casmi.ranker import apply_calibration, calib_matrix, fit_calibration, ranked_predictions, top_lists

    tl = top_lists(df, score, k)
    X = calib_matrix(df, tl)
    rows = tl["row"].to_numpy(np.int64)
    y = df["is_truth"].astype(bool).to_numpy()[rows].astype(float)
    gg = tl["_g"].to_numpy(np.int64)
    w = np.asarray(gw)[gg]
    fg = groups["fold"].to_numpy()[gg]
    p = np.zeros(len(tl))
    for f in sorted(set(int(x) for x in fg)):
        m = fg == f
        p[m] = apply_calibration(X[m], fit_calibration(X[~m], y[~m], w[~m]))
    coef = fit_calibration(X, y, w)
    preds = ranked_predictions(df, score, coef, k)
    preds["p_true"] = p     # cross-fitted (same row order as top_lists)
    preds["fold"] = fg
    preds["mkey"] = groups["mkey"].to_numpy()[gg]
    preds["w"] = w
    d = paths.ensure_dir(out_dir)
    for c, g in preds.groupby("cell"):
        g.drop(columns=["w"]).to_parquet(d / f"val_preds_{c}.parquet", index=False)
    # reliability (weighted), top-1 and all ranks
    rel = {}
    for name, m in (("rank1", preds["rank"].to_numpy() == 1), ("top25", preds["rank"].to_numpy() <= 25)):
        pp, yy, ww = p[m], y[m], w[m]
        bins = np.clip((pp * 10).astype(int), 0, 9)
        rel[name] = {"brier": float((ww * (pp - yy) ** 2).sum() / ww.sum()),
                     "mean_p": float((ww * pp).sum() / ww.sum()), "rate": float((ww * yy).sum() / ww.sum()),
                     "bins": {f"{b / 10:.1f}": [int((bins == b).sum()),
                                                round(float((ww * pp)[bins == b].sum() / max(ww[bins == b].sum(), 1e-12)), 4),
                                                round(float((ww * yy)[bins == b].sum() / max(ww[bins == b].sum(), 1e-12)), 4)]
                              for b in range(10) if (bins == b).any()}}
    lg.info("calibration (cross-fitted, weighted): %s", {k_: {x: v for x, v in r.items() if x != "bins"} for k_, r in rel.items()})
    return coef, rel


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
    if args.eval_panel_only and args.panel == "fast":
        global EVAL_MASK
        EVAL_MASK = df["mkey"].astype(str).map(attrs["fast"]).fillna(False).astype(bool).to_numpy()
        lg.info("evaluating the fast-panel rows only: %d of %d", int(EVAL_MASK.sum()), len(df))
    b1 = pd.read_parquet(args.val_dir / f"results_v2_{args.b1}.parquet")
    b1_struct = b1[b1["structural"].astype(bool) & b1["cell"].isin(["C3h", "C3e"])]
    groups = df.groupby("_g").agg(rcell=("rcell", "first"), mkey=("mkey", "first"),
                                  fold=("fold", "first"), set=("set", "first"))
    gw = group_weights(groups, attrs, cfg, meta, panel=args.train_panel)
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
    oof_scores: dict = {}
    for v in args.variants:
        grp, opts = parse_variant(v, all_groups)
        feats = feature_columns(grp, avail)
        t0 = time.perf_counter()
        train_groups = None
        vgw = gw
        if "pc_cap" in opts or "mix" in opts:
            c2 = cfg.replace(rank_pc_weight_cap=opts.get("pc_cap", cfg.rank_pc_weight_cap),
                             rank_mix=opts.get("mix", cfg.rank_mix))
            vgw = group_weights(groups, attrs, c2, meta, panel=args.train_panel)
            vgw = vgw / vgw[vgw > 0].mean()
        if opts.get("no_syn"):
            train_groups = (groups["rcell"] != "C2-PC").to_numpy()
        key = (tuple(grp), bool(opts.get("no_syn")), opts.get("pc_cap"), opts.get("mix"))
        if key in oof_cache:
            oof = oof_cache[key]
        else:
            oof = cross_fit(df, feats, vgw, folds, cfg, seeds, train_groups=train_groups,
                            n_trees=args.n_trees)
            oof_cache[key] = oof
        extra = {}
        score = oof
        if opts.get("gate"):
            bfeats = feature_columns(list(cfg.rank_gate_groups), avail)
            bkey = (tuple(cfg.rank_gate_groups), False, opts.get("pc_cap"), opts.get("mix"))
            if bkey not in oof_cache:
                oof_cache[bkey] = cross_fit(df, bfeats, vgw, folds, cfg, seeds, n_trees=args.n_trees)
            boof = oof_cache[bkey]
            fg = groups["fold"].to_numpy()
            gf = gate_fit(df, boof, oof, vgw, cfg.rank_gate_precision, folds_g=fg)
            score, fl = apply_gate(df, boof, oof, gf["per_fold"], folds_g=fg)
            extra["gate"] = {"threshold_all": gf["threshold"], "per_fold": gf["per_fold"],
                             "flips": flip_report(fl, df)}
            _, fl_un = apply_gate(df, boof, oof, -np.inf)
            extra["ungated_flips"] = flip_report(fl_un, df)
        t = evaluate_scores(df, score, base, b1_struct, cfg, kc, cfg.n_jobs)
        tabs[v] = t
        oof_scores[v] = score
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
    # spectrum-blind audit (ROADMAP 2.4): the same fold models on the blind tables
    if args.blind_features:
        bdf, bbase = load(args.blind_features, cfg, lg)
        bkc = load_pool_keys(args.blind_features)
        b_tab0 = evaluate_scores(bdf, bdf["score"].to_numpy(np.float64), bbase, b1_struct, cfg, bkc, cfg.n_jobs)
        r_b0 = proxy_report(b_tab0, attrs, cfg, panel=args.panel, meta=meta)
        r_r0 = proxy_report(tabs["b1_shortlist"], attrs, cfg, panel=args.panel, meta=meta)
        res["blind"] = {}
        for v in args.blind_variants:
            grp, opts = parse_variant(v, all_groups)
            feats = feature_columns(grp, avail)
            _, (boof,) = cross_fit(df, feats, gw, folds, cfg, seeds, n_trees=args.n_trees,
                                   others=[(bdf, bdf["fold"].to_numpy())])
            bt = evaluate_scores(bdf, boof, bbase, b1_struct, cfg, bkc, cfg.n_jobs)
            bt.to_parquet(args.out_dir / f"results_v2_{args.tag}_{v}_blind.parquet", index=False)
            rb = proxy_report(bt, attrs, cfg, panel=args.panel, meta=meta)
            rr = proxy_report(tabs[v], attrs, cfg, panel=args.panel, meta=meta) if v in tabs else None
            d = {}
            for c in ("C1", "C2-NP", "C2-PC"):
                if rb["mixes"]["A"]["cells"][c]["mrr"] is None or r_b0["mixes"]["A"]["cells"][c]["mrr"] is None:
                    continue
                real = (rr["mixes"]["A"]["cells"][c]["mrr"] - r_r0["mixes"]["A"]["cells"][c]["mrr"]) if rr else None
                bl = rb["mixes"]["A"]["cells"][c]["mrr"] - r_b0["mixes"]["A"]["cells"][c]["mrr"]
                d[c] = {"real_gain_vs_b1_shortlist": real, "blind_gain_vs_b1_shortlist_blind": bl,
                        "blind_mrr": rb["mixes"]["A"]["cells"][c]["mrr"],
                        "b1_blind_mrr": r_b0["mixes"]["A"]["cells"][c]["mrr"]}
            d["passes"] = bool(d["C2-NP"]["real_gain_vs_b1_shortlist"] is None or
                               d["C2-NP"]["blind_gain_vs_b1_shortlist_blind"] <= d["C2-NP"]["real_gain_vs_b1_shortlist"])
            d["P_A_blind"] = rb["mixes"]["A"]["P"]
            res["blind"][v] = d
            lg.info("blind audit %s: %s", v, json.dumps(d, default=float))
        if len(bkc):
            save_pool_keys(args.blind_features, bkc)
    # Track A2: positive-mode, no-library-match subgroup of C2-NP / C2-PC
    keys = subgroup_keys(df, args.val_dir, args.nolib_cos)
    res["subgroup"] = {"definition": f"C2-NP / C2-PC, positive mode only, no LIB candidate with "
                                     f"lib_best_cos >= {args.nolib_cos}", "n": len(keys),
                       "b1": subgroup_report(b1, keys, attrs, cfg, meta),
                       "b1_shortlist": subgroup_report(tabs["b1_shortlist"], keys, attrs, cfg, meta)}
    for v, t in tabs.items():
        if v == "b1_shortlist":
            continue
        res["subgroup"][v] = subgroup_report(t, keys, attrs, cfg, meta)
    for v, r in res["subgroup"].items():
        if isinstance(r, dict) and "P_A" in r:
            lg.info("subgroup %-14s P(A) part %.4f (normalised %.4f); %s", v, r["P_A"], r["P_A_normalised"],
                    {c: {k_: round(x, 4) if isinstance(x, float) else x for k_, x in d.items()}
                     for c, d in r.items() if isinstance(d, dict)})
    cal = args.calibrate if args.calibrate in oof_scores else None
    if cal:
        coef, rel = export_predictions(df, oof_scores[cal], gw, groups, args.preds_dir, lg)
        res["calibration"] = {"variant": cal, "coef": coef.tolist(), "reliability": rel,
                              "dir": str(args.preds_dir)}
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
    from casmi.ranker import CAL_FEATURES, RankerModel, cross_fit, fit, gate_fit, group_weights
    from casmi.splits import load_holdout_v2, load_holdout_v2_meta
    from casmi.validation import v2_attributes

    ho2 = load_holdout_v2(args.holdout_v2)
    attrs = v2_attributes(ho2)
    meta = load_holdout_v2_meta(args.holdout_v2)
    df, base = load(args.features, cfg, lg)
    groups = df.groupby("_g").agg(rcell=("rcell", "first"), mkey=("mkey", "first"),
                                  fold=("fold", "first"))
    gw = group_weights(groups, attrs, cfg, meta, panel=args.train_panel)
    gw = gw / gw[gw > 0].mean()
    avail = list(df.columns)
    grp = list(args.groups or cfg.rank_groups)
    feats = feature_columns(grp, avail)
    seeds = [cfg.seed + k for k in range(int(args.seeds or cfg.rank_n_seeds))]
    from casmi.ranker import train_subsample

    usable = df.groupby("_g")["is_truth"].transform("any").to_numpy(bool) & train_subsample(df, cfg)
    tr = df.loc[usable]
    t0 = time.perf_counter()
    boosters = [fit(tr, feats, gw, cfg, seed=s, n_trees=args.n_trees) for s in seeds]
    lg.info("full ranker: %d features, %d seeds, %d rows, %.0f s", len(feats), len(seeds), len(tr),
            time.perf_counter() - t0)
    base_b, bfeats, thr = [], [], float("inf")
    gate_info = {}
    cv = json.loads(Path(args.from_cv).read_text()) if args.from_cv else None
    if cv is not None:   # gate threshold and calibration from an earlier cv run (same features)
        g = (cv["variants"].get("gate") or {}).get("gate") or {}
        thr = float(g.get("threshold_all", float("inf"))) if args.gate else float("inf")
        coef = np.asarray(cv["calibration"]["coef"], np.float64)
        if args.gate:
            bfeats = feature_columns(list(cfg.rank_gate_groups), avail)
            base_b = [fit(tr, bfeats, gw, cfg, seed=s, n_trees=args.n_trees) for s in seeds]
            gate_info = {"threshold": thr, "precision": cfg.rank_gate_precision, "from_cv": str(args.from_cv)}
        lg.info("from cv %s: gate threshold %.4f, calibration of variant %s", args.from_cv, thr,
                cv["calibration"].get("variant"))
    else:
        folds = df["fold"].to_numpy()
        oof_f = cross_fit(df, feats, gw, folds, cfg, seeds[:1], n_trees=args.n_trees)
        score = oof_f
        if args.gate:
            from casmi.ranker import apply_gate

            bfeats = feature_columns(list(cfg.rank_gate_groups), avail)
            base_b = [fit(tr, bfeats, gw, cfg, seed=s, n_trees=args.n_trees) for s in seeds]
            oof_b = cross_fit(df, bfeats, gw, folds, cfg, seeds[:1], n_trees=args.n_trees)
            gf = gate_fit(df, oof_b, oof_f, gw, cfg.rank_gate_precision)
            thr = float(gf["threshold"])
            score, _ = apply_gate(df, oof_b, oof_f, thr)
            gate_info = {"threshold": thr, "precision": cfg.rank_gate_precision}
            lg.info("gate: base %d features, threshold %.4f", len(bfeats), thr)
        # calibration of p_true on the out-of-fold (gated) lists, as A2 receives them
        from casmi.ranker import calib_matrix, fit_calibration, top_lists

        tl = top_lists(df, score, 50)
        X = calib_matrix(df, tl)
        y = df["is_truth"].astype(bool).to_numpy()[tl["row"].to_numpy()].astype(float)
        coef = fit_calibration(X, y, np.asarray(gw)[tl["_g"].to_numpy()])
    lg.info("calibration coefficients %s", np.round(coef, 4).tolist())
    imp = pd.Series(np.mean([b.feature_importance("gain") for b in boosters], axis=0), index=feats)
    imp = (imp / imp.sum()).sort_values(ascending=False)
    model = RankerModel(features=feats, boosters=boosters, base_features=bfeats, base_boosters=base_b,
                        threshold=thr, meta={"groups": grp, "seeds": seeds, "features_dir": str(args.features),
                                             "n_rows": int(len(tr)), "n_groups": int(groups.shape[0]),
                                             "mix": cfg.rank_mix, "pc_cap": cfg.rank_pc_weight_cap,
                                             "n_trees": int(args.n_trees or cfg.rank_n_trees),
                                             "gate": gate_info, "importance_top30": imp.head(30).round(5).to_dict(),
                                             "calibration": {"features": list(CAL_FEATURES), "coef": coef.tolist(),
                                                             "k": 50}})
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
        p.add_argument("--train-panel", choices=["fast", "full"], default="fast",
                       help="group weights: fast (w_fast re-weighting) or full (every molecule 1)")
        p.add_argument("--n-trees", type=int, default=None)
        p.add_argument("--seeds", type=int, default=None)
        p.add_argument("--set", action="append", default=[], metavar="KEY=YAML",
                       help="Config override (repeatable), e.g. rank_train_random=20")
    cv = sub.choices["cv"]
    cv.add_argument("--tag", default="r8")
    cv.add_argument("--variants", nargs="+", default=["b1", "all"])
    cv.add_argument("--reference", default="all")
    cv.add_argument("--b1", default="b1_library_prior", help="results_v2_<this> of the b1 run")
    cv.add_argument("--save-oof", action="store_true")
    cv.add_argument("--out-dir", type=Path, default=None, help="results and summary (default --val-dir)")
    cv.add_argument("--calibrate", default="gate", help="variant whose OOF scores give val_preds_<cell>")
    cv.add_argument("--preds-dir", type=Path, default=paths.PROCESSED / "ranker")
    cv.add_argument("--nolib-cos", type=float, default=0.7, help="subgroup: no LIB match at or above this")
    cv.add_argument("--blind-features", type=Path, default=None, help="spectrum-blind feature tables (audit)")
    cv.add_argument("--eval-panel-only", action="store_true",
                    help="score only the --panel fast molecules (training still uses every group)")
    cv.add_argument("--blind-variants", nargs="+", default=["all"])
    ft = sub.choices["fit"]
    ft.add_argument("--groups", nargs="+", default=None)
    ft.add_argument("--gate", action="store_true")
    ft.add_argument("--out", type=Path, default=paths.MODELS / "ranker" / "v1")
    ft.add_argument("--from-cv", type=Path, default=None,
                    help="r8_<tag>.json of a cv run: reuse its gate threshold (variant 'gate') and calibration")
    args = ap.parse_args(argv)
    lg = get_logger("train_ranker")
    log_run(lg, args)
    cfg = load_config(args.config)
    if args.set:
        import yaml

        cfg = cfg.replace(**{k: yaml.safe_load(v) for k, _, v in (x.partition("=") for x in args.set)})
    if args.cmd == "cv":
        if args.seeds is None:
            args.seeds = 1
        args.out_dir = paths.ensure_dir(args.out_dir or args.val_dir)
        return cmd_cv(args, cfg, lg)
    return cmd_fit(args, cfg, lg)


if __name__ == "__main__":
    sys.exit(main())
