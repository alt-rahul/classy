"""Evaluate the forward MS/MS model (casmi.fwdmodel, FABLE_INTEL_1207 X3 gate).

    # 1. scores (Kaggle GPU kernel after training, or locally on CPU):
    python scripts/eval_fwdmodel.py score --model fwd_model.npz --data data/processed/fwd \\
        --bundle data/processed/encoder/bundle_v3 --out data/processed/fwd/scores_<arm>
    # 2. gate report (local):
    python scripts/eval_fwdmodel.py report --scores data/processed/fwd/scores_<arm>

Panels (protocol v2 cells, truths masked: the model never trained on any holdout molecule;
query spectra = the bundle's evaluation packs, cleaned like training spectra):
- isomer panel (``eval_iso.parquet``): fast-panel C2-NP molecules (NP-TIMS 250, NP-OTHER 722
  with the truth in the shortlist), truth vs same-formula decoys of the R5 shortlist. Per
  molecule AUC (ties one half) and top-1 (truth strictly above every decoy), mean over
  molecules with at least one decoy; compared with MetFrag-lite ``frag_score`` and the
  encoder ``enc_cos`` / ``enc_ll`` on the same rows, plus z(enc_cos) + z(fwd).
- R8 lists (``eval_r8.parquet``, out of fold, top 50): fwd alone in the list (MRR@25, top-1),
  reciprocal-rank fusion ``1/(10+pos) + 1/(10+r_fwd)`` (ungated, and ranks 2-25 only with the
  leader kept), and R8 score + w z(fwd) with w chosen on the other folds (5-fold cross-fit,
  grid). Per cell (C1 and C2-NP split by set, C2-PC); deltas with a paired 90 percent
  bootstrap interval over molecules; changed leaders and their precision; C2-NP also
  weighted by ``w_obs`` (holdout_v2, mix A).
Score columns: ``fwd_<inst>_s<sigma>`` (inst "measured" = the query's instrument, or a
family name; sigma in mDa, 0 = binned cosine), the mean over the molecule's spectra.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi import fwdmodel as F  # noqa: E402
from casmi import paths  # noqa: E402
from casmi.log import get_logger  # noqa: E402

log = get_logger("eval_fwdmodel")

PACKS = {"NP-TIMS": "eval_np_tims", "NP-OTHER": "eval_np_other", "SYN-TIMS": "pc_syn_tims"}
K_RRF = 10
INST_SETS = ("NP-TIMS",)   # instrument-token variants are scored on the timsTOF queries only
W_GRID = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)


# ======================================================================================
# scoring
# ======================================================================================


def col_name(inst: str, sigma: float) -> str:
    return f"fwd_{inst}_s{int(round(sigma * 1000))}"


def score_table(model: F.FwdModel, sf: F.StructFeats, tab: pd.DataFrame,
                qsets: dict[str, F.QuerySpectra], sigmas, insts, batch: int) -> pd.DataFrame:
    out = pd.DataFrame(index=tab.index)
    for inst in insts:
        cols = {s: np.full(len(tab), np.nan, np.float32) for s in sigmas}
        for set_name, qs0 in qsets.items():
            sel = np.flatnonzero(tab["set"].to_numpy(object) == set_name)
            if not len(sel) or (inst != "measured" and set_name not in INST_SETS):
                continue
            qs = qs0 if inst == "measured" else qs0.with_instrument(inst)
            code = {m: i for i, m in enumerate(qs.molecule_id)}
            cm = np.array([code.get(str(m), -1) for m in tab["molecule_id"].to_numpy()[sel]])
            ok = cm >= 0
            sel, cm = sel[ok], cm[ok]
            order = np.argsort(qs.mol, kind="stable")
            cnt = np.bincount(qs.mol, minlength=len(qs.molecule_id))
            start = np.concatenate([[0], np.cumsum(cnt)[:-1]])
            ln = cnt[cm]
            pair_r = np.repeat(sel, ln)
            pair_q = order[F._segments(start[cm], ln)]
            t0 = time.time()
            sim = model.score_pairs(sf, tab["srow"].to_numpy()[pair_r], qs, pair_q, sigmas, batch)
            df = pd.DataFrame(sim, columns=list(range(len(sigmas))))
            df["r"] = pair_r
            agg = df.groupby("r").mean()
            for j, s in enumerate(sigmas):
                cols[s][agg.index.to_numpy()] = agg[j].to_numpy(np.float32)
            log.info("%s %s: %d rows, %d pairs, %.0f s", inst, set_name, len(sel), len(pair_r),
                     time.time() - t0)
        for s in sigmas:
            out[col_name(inst, s)] = cols[s]
    return out


def cmd_score(args: argparse.Namespace) -> None:
    model = F.FwdModel.load(args.model, args.device)
    log.info("model %s on %s; spec %s", args.model, model.device, model.spec)
    sf = F.StructFeats.load(args.data / "eval_struct.npz")
    qsets = {k: F.QuerySpectra.from_pack(args.bundle / v, model.spec) for k, v in PACKS.items()
             if (args.bundle / v).exists()}
    sigmas = [float(x) for x in args.sigmas.split(",")]
    insts = args.inst.split(",")
    out = paths.ensure_dir(args.out)
    for name in args.tables.split(","):
        tab = pd.read_parquet(args.data / f"eval_{name}.parquet")
        if args.limit_molecules:
            keep = tab.groupby("set")["molecule_id"].transform(
                lambda s: s.isin(sorted(s.unique())[:args.limit_molecules]))
            tab = tab[keep.to_numpy(bool)].reset_index(drop=True)
        t0 = time.time()
        sc = score_table(model, sf, tab, qsets, sigmas, insts, args.batch)
        keys = [c for c in ("set", "cell", "molecule_id", "ik14") if c in tab.columns]
        res = pd.concat([tab[keys].reset_index(drop=True), sc.reset_index(drop=True)], axis=1)
        res.to_parquet(out / f"scores_{name}.parquet", index=False)
        log.info("%s: %d rows scored in %.0f s", name, len(res), time.time() - t0)
    (out / "model_info.json").write_text(json.dumps(model.info, indent=1, default=str))


# ======================================================================================
# report
# ======================================================================================


def _auc_top1(g: pd.DataFrame, col: str) -> tuple[float, float]:
    y = g["is_truth"].to_numpy(bool)
    x = g[col].to_numpy(np.float64)
    x = np.where(np.isfinite(x), x, -np.inf)
    p, q = x[y], x[~y]
    if not len(p) or not len(q):
        return np.nan, np.nan
    pm = p.max()
    auc = float(((pm > q).sum() + 0.5 * (pm == q).sum()) / len(q))
    return auc, float(pm > q.max())


def zscore_within(values: np.ndarray, groups: np.ndarray) -> np.ndarray:
    s = pd.Series(values.astype(np.float64))
    g = pd.Series(groups)
    mu = s.groupby(g).transform("mean")
    sd = s.groupby(g).transform("std").fillna(0.0)
    z = (s - mu) / sd.where(sd > 0, 1.0)
    return z.fillna(z.min() if z.notna().any() else 0.0).to_numpy()


def iso_report(iso: pd.DataFrame, fwd_cols: list[str]) -> dict:
    iso = iso.copy()
    iso["z_enc"] = zscore_within(iso["enc_cos"].to_numpy(), iso["molecule_id"].to_numpy())
    extra = []
    for c in fwd_cols:
        z = zscore_within(iso[c].to_numpy(), iso["molecule_id"].to_numpy())
        iso[f"zsum_enc+{c}"] = iso["z_enc"] + z
        extra.append(f"zsum_enc+{c}")
    cols = ["frag_score", "enc_cos", "enc_ll", "score"] + fwd_cols + extra
    rep: dict = {}
    for set_name, d in iso.groupby("set"):
        rows = {}
        groups = list(d.groupby("molecule_id"))
        for c in cols:
            vals = np.array([_auc_top1(g, c) for _, g in groups], np.float64)
            ok = np.isfinite(vals[:, 0])
            rows[c] = {"auc": float(np.mean(vals[ok, 0])), "top1": float(np.mean(vals[ok, 1])),
                       "n": int(ok.sum())}
        rep[set_name] = rows
    return rep


def mrr25(rank: np.ndarray) -> np.ndarray:
    return np.where((rank >= 1) & (rank <= 25), 1.0 / np.maximum(rank, 1), 0.0)


def list_ranks(df: pd.DataFrame, key: np.ndarray) -> pd.DataFrame:
    """Per molecule: rank of the best truth row under descending ``key`` (ties: original
    position first), the leader's row and whether it is a truth."""
    d = df[["molecule_id", "rank", "is_truth"]].copy()
    d["key"] = key
    d = d.sort_values(["molecule_id", "key", "rank"], ascending=[True, False, True],
                      kind="mergesort")
    d["new"] = d.groupby("molecule_id").cumcount() + 1
    tr = d[d["is_truth"]].groupby("molecule_id")["new"].min()
    lead = d[d["new"] == 1].set_index("molecule_id")
    mols = df["molecule_id"].drop_duplicates().to_numpy()
    out = pd.DataFrame(index=mols)
    out["rank"] = tr.reindex(mols).fillna(0).astype(int).to_numpy()
    out["lead_rank"] = lead["rank"].reindex(mols).to_numpy()
    out["lead_truth"] = lead["is_truth"].reindex(mols).to_numpy(bool)
    return out


def boot_ci(diff: np.ndarray, w: np.ndarray, n: int = 1000, seed: int = 0) -> list[float]:
    rng = np.random.default_rng(seed)
    k = len(diff)
    if k == 0:
        return [np.nan, np.nan]
    idx = rng.integers(0, k, size=(n, k))
    m = (diff[idx] * w[idx]).sum(1) / w[idx].sum(1)
    return [float(np.quantile(m, 0.05)), float(np.quantile(m, 0.95))]


def fused_keys(d: pd.DataFrame, fcol: str) -> dict[str, np.ndarray]:
    pos = d["rank"].to_numpy(np.float64)
    f = d[fcol].to_numpy(np.float64)
    f = np.where(np.isfinite(f), f, -np.inf)
    tmp = pd.DataFrame({"m": d["molecule_id"].to_numpy(), "f": f, "pos": pos})
    tmp = tmp.sort_values(["m", "f", "pos"], ascending=[True, False, True], kind="mergesort")
    tmp["rf"] = tmp.groupby("m").cumcount() + 1
    r_fwd = tmp["rf"].sort_index().to_numpy(np.float64)     # d has a RangeIndex
    rrf = 1.0 / (K_RRF + pos) + 1.0 / (K_RRF + r_fwd)
    lock = np.where(pos == 1, 10.0, rrf)            # leader kept, ranks 2-25 re-fused
    return {"fwd_alone": f, "rrf": rrf, "rrf_lock1": lock}


def cell_report(d: pd.DataFrame, fcol: str, w: np.ndarray) -> dict:
    d = d.reset_index(drop=True)
    base = list_ranks(d, -d["rank"].to_numpy(np.float64))
    mols = base.index.to_numpy()
    wm = pd.Series(w, index=d["molecule_id"]).groupby(level=0).first().reindex(mols).to_numpy()
    rep = {"n": int(len(mols)), "base_mrr": float(np.average(mrr25(base["rank"]), weights=wm)),
           "base_top1": float(np.average(base["rank"] == 1, weights=wm))}
    keys = fused_keys(d, fcol)
    # cross-fitted weight on z(fwd) added to the R8 score
    z = zscore_within(np.where(np.isfinite(d[fcol]), d[fcol], np.nan), d["molecule_id"].to_numpy())
    sc = d["score"].to_numpy(np.float64)
    fold = d["fold"].to_numpy()
    mfold = pd.Series(fold, index=d["molecule_id"]).groupby(level=0).first().reindex(mols).to_numpy()
    grid_mrr = {}
    for wt in W_GRID:
        r = list_ranks(d, sc + wt * z)
        grid_mrr[wt] = mrr25(r["rank"].to_numpy())
    cf_key = np.empty(len(d))
    chosen = {}
    for f in sorted(set(fold)):
        tr = mfold != f
        best = max(W_GRID, key=lambda wt: (np.average(grid_mrr[wt][tr], weights=wm[tr]), -wt))
        chosen[int(f)] = best
        m = fold == f
        cf_key[m] = sc[m] + best * z[m]
    keys["r8+w*z_cf"] = cf_key
    rep["w_by_fold"] = chosen
    rep["grid_mrr_insample"] = {str(k): float(np.average(v, weights=wm)) for k, v in grid_mrr.items()}
    b = mrr25(base["rank"].to_numpy())
    for name, key in keys.items():
        r = list_ranks(d, key)
        m = mrr25(r["rank"].to_numpy())
        changed = r["lead_rank"].to_numpy() != 1
        right = changed & r["lead_truth"].to_numpy(bool)
        lost = changed & (base["lead_truth"].to_numpy(bool))
        rep[name] = {"mrr": float(np.average(m, weights=wm)),
                     "top1": float(np.average(r["rank"] == 1, weights=wm)),
                     "d_mrr": float(np.average(m - b, weights=wm)),
                     "d_mrr_ci90": boot_ci(m - b, wm),
                     "leaders_changed": int(changed.sum()), "changed_right": int(right.sum()),
                     "changed_lost_truth": int(lost.sum()),
                     "changed_precision": float(right.sum() / changed.sum()) if changed.any()
                     else np.nan}
    return rep


def r8_report(r8: pd.DataFrame, fcol: str, w_obs: pd.Series | None) -> dict:
    rep: dict = {}
    for (cell, set_name), d in r8.groupby(["cell", "set"]):
        w = np.ones(len(d))
        rep[f"{cell}/{set_name}"] = cell_report(d, fcol, w)
        if cell == "C2-NP" and w_obs is not None:
            w = d["mkey"].map(w_obs).fillna(1.0).to_numpy(np.float64)
            rep[f"{cell}/{set_name}/w_obs"] = cell_report(d, fcol, w)
    return rep


LF_WEIGHTS = (0.1, 0.2, 0.3, 0.5, 0.75, 1.0)


def listfuse_report(r8: pd.DataFrame, fcol: str) -> dict:
    """The X1 harness numbers (scripts/eval_listfuse.py) for the fwd scorer: same lists (R8
    out of fold, C1 + C2-NP, top 25 = val_preds ranks 1-25), same within-list z rank (NaN ->
    z 0, ties by base position), k-RRF arms a (rank 1 fixed) / b (ungated) at k 5, 10, 20, and
    the weighted form 1/(10+pos) + w/(10+r_fwd) for w in LF_WEIGHTS, both arms."""
    import eval_listfuse as L  # noqa: PLC0415

    t = r8[r8["cell"].isin(L.CELLS) & (r8["rank"] <= L.TOPN)].copy()
    t["g"] = pd.factorize(t["cell"].astype(str) + "|" + t["molecule_id"].astype(str))[0]
    t = t.rename(columns={"rank": "pos", "is_truth": "truth"})
    t = t.sort_values(["g", "pos"], kind="mergesort").reset_index(drop=True)
    t["fwd"] = t[fcol].astype(np.float64)
    groups = t.groupby("g").agg(cell=("cell", "first"), set=("set", "first"))
    base = L.per_group(t, t["pos"].to_numpy(), groups)
    r_fwd = L.list_rank(t, L.zlist(t, "fwd"))
    alone = L.per_group(t, r_fwd, groups)
    out: dict = {"n_lists": int(len(groups)), "coverage": float(t["fwd"].notna().mean()),
                 "scorer_alone": {}, "base": {}}
    for name, m in [("all", np.ones(len(groups), bool))] + [
            (c, (groups["cell"] == c).to_numpy()) for c in sorted(groups["cell"].unique())] + [
            (f"{c}/{s}", ((groups["cell"] == c) & (groups["set"] == s)).to_numpy())
            for c, s in sorted(set(zip(groups["cell"], groups["set"])))]:
        out["scorer_alone"][name] = {"mrr": round(float(alone["rr"][m].mean()), 4),
                                     "top1": round(float(alone["top1"][m].mean()), 4)}
        out["base"][name] = {"mrr": round(float(base["rr"][m].mean()), 4),
                             "top1": round(float(base["top1"][m].mean()), 4)}
    pos = t["pos"].to_numpy(np.float64)
    gg = t["g"].to_numpy()

    def newpos(f: np.ndarray) -> np.ndarray:
        o = np.lexsort((pos, -f, gg))
        npos = np.empty(len(t), np.int64)
        npos[o] = pd.Series(gg[o]).groupby(gg[o]).cumcount().to_numpy() + 1
        return npos

    def summ(pg: pd.DataFrame, n_boot: int) -> dict:
        res = {"all": L.summarise(base, pg, n_boot, 20261118)}
        for c in sorted(groups["cell"].unique()):
            m = (groups["cell"] == c).to_numpy()
            res[c] = L.summarise(base[m], pg[m], n_boot, 20261118)
        return res

    for k in (5.0, 10.0, 20.0):
        for arm in ("a", "b"):
            out[f"k{k:g}_{arm}"] = summ(L.per_group(t, L.fuse(t, [r_fwd], k, arm), groups), 1000)
    for w in LF_WEIGHTS:
        f = 1.0 / (K_RRF + pos) + w / (K_RRF + r_fwd)
        for arm in ("a", "b"):
            ff = np.where(pos == 1, np.inf, f) if arm == "a" else f
            out[f"w{w:g}_{arm}"] = summ(L.per_group(t, newpos(ff), groups), 300)
    # the encoder on the same lists: alone, correlation with fwd, and enc + fwd fusion
    try:
        te = L.attach_encoder(t[["g", "pos", "set", "cell", "molecule_id", "ik14", "truth"]],
                              paths.PROCESSED / "encoder")
    except Exception as exc:  # noqa: BLE001
        out["encoder"] = {"error": str(exc)[:200]}
        return out
    te["fwd"] = t["fwd"].to_numpy()
    z_enc = np.mean([L.zlist(te, "enc_cos"), L.zlist(te, "enc_ll")], axis=0)
    z_fwd = L.zlist(te, "fwd")
    r_enc = L.list_rank(te, z_enc)
    ea = L.per_group(te, r_enc, groups)
    sp = pd.DataFrame({"g": te["g"], "a": z_enc, "b": z_fwd}).groupby("g").apply(
        lambda d: d["a"].rank().corr(d["b"].rank()) if d["a"].std() > 0 and d["b"].std() > 0
        else np.nan, include_groups=False)
    out["encoder"] = {
        "enc_alone": {"mrr": round(float(ea["rr"].mean()), 4),
                      "top1": round(float(ea["top1"].mean()), 4)},
        "spearman_within_list_mean": round(float(np.nanmean(sp)), 4),
        "pearson_pooled_z": round(float(np.corrcoef(z_enc, z_fwd)[0, 1]), 4),
        "both_top1_same_candidate": round(float(np.mean(
            pd.Series(r_enc == 1).groupby(te["g"]).transform("any").to_numpy()[
                (r_enc == 1) & (r_fwd == 1)].size / len(groups))), 4)}
    zsum = z_enc + z_fwd
    za = L.per_group(te, L.list_rank(te, zsum), groups)
    out["encoder"]["enc+fwd_zsum_alone"] = {"mrr": round(float(za["rr"].mean()), 4),
                                            "top1": round(float(za["top1"].mean()), 4)}
    for arm in ("a", "b"):
        out["encoder"][f"rrf3_k10_{arm}"] = summ(L.per_group(
            te, L.fuse(te, [r_fwd, r_enc], 10.0, arm), groups), 300)
        out["encoder"][f"rrf_enc_only_k10_{arm}"] = summ(L.per_group(
            te, L.fuse(te, [r_enc], 10.0, arm), groups), 300)
    return out


def cmd_report(args: argparse.Namespace) -> None:
    data = args.data
    out: dict = {"scores": str(args.scores)}
    iso = pd.read_parquet(data / "eval_iso.parquet")
    r8 = pd.read_parquet(data / "eval_r8.parquet")
    si = pd.read_parquet(args.scores / "scores_iso.parquet")
    sr = pd.read_parquet(args.scores / "scores_r8.parquet")
    fwd_cols = [c for c in si.columns if c.startswith("fwd_")]
    if len(si) != len(iso) or not (si["molecule_id"].to_numpy() == iso["molecule_id"].to_numpy()).all():
        raise SystemExit("scores_iso does not match eval_iso")
    iso = pd.concat([iso.reset_index(drop=True), si[fwd_cols]], axis=1)
    r8 = pd.concat([r8.reset_index(drop=True), sr[[c for c in sr.columns if c.startswith("fwd_")]]],
                   axis=1)
    out["iso"] = iso_report(iso, fwd_cols)
    ho = pd.read_csv(paths.SPLITS / "holdout_v2.csv", usecols=["mkey", "w_obs"])
    w_obs = ho.groupby("mkey")["w_obs"].first()
    meas = [c for c in fwd_cols if c.startswith("fwd_measured_")] or fwd_cols
    # main score column: best mean isomer AUC over the two sets (a 4-way choice of sigma)
    main_col = args.main or max(meas, key=lambda c: np.mean(
        [out["iso"][s][c]["auc"] for s in out["iso"]]))
    out["main_col"] = main_col
    out["r8"] = r8_report(r8, main_col, w_obs)
    out["listfuse"] = listfuse_report(r8, main_col)
    out["r8_by_col_c2np"] = {}
    for c in fwd_cols:
        d = r8[r8["cell"] == "C2-NP"]
        rr = {}
        for s, g in d.groupby("set"):
            base = list_ranks(g.reset_index(drop=True), -g["rank"].to_numpy(np.float64))
            f = g[c].to_numpy(np.float64)
            r = list_ranks(g.reset_index(drop=True), np.where(np.isfinite(f), f, -np.inf))
            rr[s] = {"fwd_alone_mrr": float(mrr25(r["rank"]).mean()),
                     "fwd_alone_top1": float((r["rank"] == 1).mean()),
                     "base_top1": float((base["rank"] == 1).mean())}
        out["r8_by_col_c2np"][c] = rr
    dest = args.out or (args.scores / "report.json")
    Path(dest).write_text(json.dumps(out, indent=1, default=float))
    print_report(out)
    log.info("wrote %s", dest)


def print_report(rep: dict) -> None:
    print("\n== isomer panel: AUC / top-1 (truth vs same-formula decoys) ==")
    for s, rows in rep["iso"].items():
        print(f"-- {s}")
        for c, v in rows.items():
            print(f"  {c:40s} AUC {v['auc']:.3f}  top1 {v['top1']:.3f}  n {v['n']}")
    print(f"\n== R8 lists (main score {rep['main_col']}) ==")
    for cell, v in rep["r8"].items():
        print(f"-- {cell}: n {v['n']} base MRR {v['base_mrr']:.4f} top1 {v['base_top1']:.3f}"
              f"  w_by_fold {v['w_by_fold']}")
        for k in ("fwd_alone", "rrf", "rrf_lock1", "r8+w*z_cf"):
            x = v[k]
            print(f"  {k:12s} MRR {x['mrr']:.4f} top1 {x['top1']:.3f} dMRR {x['d_mrr']:+.4f} "
                  f"[{x['d_mrr_ci90'][0]:+.4f}, {x['d_mrr_ci90'][1]:+.4f}] changed "
                  f"{x['leaders_changed']} right {x['changed_right']} lost {x['changed_lost_truth']}"
                  f" prec {x['changed_precision']:.2f}")
    lf = rep.get("listfuse")
    if lf:
        print(f"\n== X1 harness lists (eval_listfuse: R8 OOF C1 + C2-NP top 25), {lf['n_lists']} "
              f"lists, coverage {lf['coverage']:.3f} ==")
        for name, v in lf["scorer_alone"].items():
            b = lf["base"][name]
            print(f"  {name:16s} fwd alone MRR {v['mrr']:.4f} top1 {v['top1']:.4f} | base MRR "
                  f"{b['mrr']:.4f} top1 {b['top1']:.4f}")
        for key in [k for k in lf if k.startswith(("k", "w"))]:
            r = lf[key]
            print(f"  {key:8s} all {r['all']['gain']:+.4f} {r['all']['gain_ci90']} prec "
                  f"{r['all']['prec_wl']} chg {r['all']['r1_changed']:.3f} | C1 "
                  f"{r['C1']['gain']:+.4f} | C2-NP {r['C2-NP']['gain']:+.4f} prec "
                  f"{r['C2-NP']['prec_wl']}")
        enc = lf.get("encoder", {})
        if "enc_alone" in enc:
            print(f"  encoder alone {enc['enc_alone']} | enc+fwd z-sum alone "
                  f"{enc['enc+fwd_zsum_alone']} | within-list Spearman(enc, fwd) "
                  f"{enc['spearman_within_list_mean']} pooled Pearson {enc['pearson_pooled_z']}"
                  f" | same top-1 share {enc['both_top1_same_candidate']}")
            for key in [k for k in enc if k.startswith("rrf")]:
                r = enc[key]
                print(f"  {key:22s} all {r['all']['gain']:+.4f} {r['all']['gain_ci90']} prec "
                      f"{r['all']['prec_wl']} | C1 {r['C1']['gain']:+.4f} | C2-NP "
                      f"{r['C2-NP']['gain']:+.4f}")
        elif enc:
            print("  encoder:", enc)
    print("\n== C2-NP in-list fwd alone by score column ==")
    for c, v in rep["r8_by_col_c2np"].items():
        print("  " + c + "  " + "  ".join(f"{s}: MRR {x['fwd_alone_mrr']:.3f} top1 "
                                           f"{x['fwd_alone_top1']:.3f} (base {x['base_top1']:.3f})"
                                           for s, x in v.items()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--model", type=Path, required=True)
    s.add_argument("--data", type=Path, default=paths.PROCESSED / "fwd")
    s.add_argument("--bundle", type=Path, default=paths.PROCESSED / "encoder" / "bundle_v3")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--device", default="auto")
    s.add_argument("--sigmas", default="0,0.005,0.01,0.02")
    s.add_argument("--inst", default="measured,qtof")
    s.add_argument("--tables", default="iso,r8")
    s.add_argument("--batch", type=int, default=4096)
    s.add_argument("--limit-molecules", type=int, default=0, help="per set (smoke tests)")
    r = sub.add_parser("report")
    r.add_argument("--scores", type=Path, required=True)
    r.add_argument("--data", type=Path, default=paths.PROCESSED / "fwd")
    r.add_argument("--main", default=None, help="score column for the R8 fusion tables")
    r.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    {"score": cmd_score, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
