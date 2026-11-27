"""Encoder evaluation under protocol v2 (ROADMAP 2 and R4 gates) and the encoder score cache.

Stages (``--stage``; outputs under ``--work``, default ``PROCESSED/encoder/eval``)::

    # molecule encodings of the bundle's query packs on a panel (one npz per model and token)
    python scripts/eval_encoder.py encode --model e1_fc=PATH --inst tta --panel fast
    # NP-tier pools of the packs: R4 gate (NP-TIMS C2), NP-OTHER, C2-NP weighted by w_obs
    python scripts/eval_encoder.py packs --model e1_fc=PATH --inst tta --inst measured
    # every row of the stored pools of an evaluate.py run (default b1_library_prior)
    python scripts/eval_encoder.py pools --model e1_fc=PATH --inst tta
    # b1 + w x f(encoder), one weight tuned on one half of the molecules, tested on the other
    python scripts/eval_encoder.py blend --score e1_fc@tta
    # full NP + PubChem + train windows per molecule (Kaggle CPU job, sharded), then the cache
    python scripts/eval_encoder.py windows --model e1_fc=PATH ... --primary e1_fc --shard 0 --n-shards 5 --out DIR
    python scripts/eval_encoder.py cache --windows DIR [DIR ...]

Queries are the bundle's eval packs (``eval_np_tims``, ``eval_np_other``, ``pc_syn_tims``:
cleaned like the test with ``fpmodel.spectra_from_frame``; positive-mode Enveda spectra
lowered by ``enc_pos_mz_offset_da`` because the hidden test is corrected). Every encoder was
trained without the holdout_v2 molecules (bundle exclusion), so the scores of a molecule do
not depend on the cell; cells only decide which molecules and candidates count
(``validation.cell_mask``). ``--inst``: instrument token at inference ("measured", a family
name or "tta"; see ``encoder.infer_inst_codes``).

The cache (stage ``cache``) is ``PROCESSED/encoder/scores_<cell>.parquet`` with columns
molecule_id, cell, ik14, enc_cos, enc_ll plus enc_con, enc_fpcos, set, src (np / pubchem /
train), is_truth and the window-level ranks; schema in docs/ARTEFACTS.md ("R4").
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "src" / "casmi").is_dir():
    sys.path.insert(0, str(ROOT / "src"))

from casmi import paths  # noqa: E402
from casmi.config import Config  # noqa: E402
from casmi.log import get_logger, log_run  # noqa: E402

PACK_DIRS = {"NP-TIMS": "eval_np_tims", "NP-OTHER": "eval_np_other", "SYN-TIMS": "pc_syn_tims"}
SCORES = ("con", "fpcos", "bern")
CACHE_CELLS = ("C1", "C2-NP", "C2-PC", "C3h")
log = None


# --------------------------------------------------------------------------------------
# shared helpers
# --------------------------------------------------------------------------------------

def _models(specs: list[str]) -> dict[str, str]:
    out = {}
    for s in specs:
        name, _, path = s.partition("=")
        if not path:
            raise SystemExit(f"--model expects NAME=PATH, got {s!r}")
        out[name] = path
    return out


def _inst_cfg(cfg: Config, inst: str) -> Config:
    return cfg.replace(enc_infer_instrument="" if inst == "measured" else inst)


def _attrs(holdout: Path):
    from casmi.splits import load_holdout_v2
    from casmi.validation import v2_attributes

    return v2_attributes(load_holdout_v2(holdout))


def build_truth_keys(val_dir: Path) -> pd.DataFrame:
    """(set, molecule_id, mkey, keys) for the v1 sets: the ik14 group, the primary ik14 and
    the same-mkey DB keys (as the bundle's eval packs and the stored pools)."""
    from casmi.splits import SETS
    from casmi.validation import set_slug

    tk = pd.read_parquet(val_dir / "truth_keys.parquet")
    by_mkey: dict[str, set] = {}
    for mk, ks in zip(tk["mkey"].astype(str), tk["db_ik14"].astype(str)):
        by_mkey.setdefault(mk, set()).update(k for k in ks.split(";") if k)
    rows = []
    for s in SETS:
        t = pd.read_parquet(val_dir / f"truth_{set_slug(s)}.parquet")
        for mid, mk, ik, g in zip(t["molecule_id"].astype(str), t["mkey"].astype(str), t["ik14"].astype(str),
                                  t["ik14_group"]):
            keys = set(g.split(";")) if isinstance(g, str) else set(map(str, g))
            keys |= {ik} | by_mkey.get(mk, set())
            rows.append({"set": s, "molecule_id": mid, "mkey": mk, "keys": ";".join(sorted(k for k in keys if k))})
    return pd.DataFrame(rows)


def load_packs(bundle: Path, attrs: pd.DataFrame, panel: str, sets=None) -> dict:
    """Bundle query packs restricted to the panel's molecules (and to v2 cells)."""
    from casmi import encoder as E

    out = {}
    for s, d in PACK_DIRS.items():
        if sets and s not in sets:
            continue
        pk = E.EvalPack.load(bundle / d, s)
        a = attrs.reindex(pk.mol["mkey"].astype(str))
        keep = a["set"].notna().to_numpy().copy()
        if panel == "fast":
            keep = keep & a["fast"].fillna(False).astype(bool).to_numpy()
        if s == "SYN-TIMS":
            keep = keep & (a["c2_cell"].astype(str) == "PC").to_numpy()
        out[s] = pk.take(np.flatnonzero(keep))
    return out


def encode_pack(model, pack, cfg: Config, inst_codes) -> tuple[np.ndarray, np.ndarray]:
    """Molecule-level (z, logits) of a pack (query mode ``cfg.enc_query_mode``)."""
    from casmi import encoder as E

    q = pack.q
    qs = E.build_queries(q["q_mol"], q["q_pol"], q["q_add"], np.diff(q["q_off"]), model.spec.max_members,
                         q["q_ce"])
    meta = {"prec": q["q_prec"], "ce": q["q_ce"], "ne": q["q_ne"], "add": q["q_add"], "pol": q["q_pol"],
            "inst": q["q_inst"]}
    z, lg = model.encode_store(q["q_mz"], q["q_int"].astype(np.float32), q["q_off"], meta, qs,
                               pack.mol["M"].to_numpy(np.float64), cfg.enc_batch_queries, inst_codes)
    return model.aggregate(z, lg, qs, len(pack.mol), cfg.enc_query_mode)


def enc_path(work: Path, name: str, inst: str, panel: str) -> Path:
    return work / f"enc_{name}@{inst}_{panel}.npz"


def get_encodings(work: Path, name: str, path: str, inst: str, panel: str, bundle: Path,
                  attrs: pd.DataFrame, cfg: Config, threads: int) -> dict:
    """{molecule_id, set, mkey, M, z, proba} for the panel's pack molecules (cached npz)."""
    p = enc_path(work, name, inst, panel)
    if p.exists():
        d = np.load(p, allow_pickle=True)
        return {k: d[k] for k in d.files}
    import torch

    from casmi import encoder as E

    torch.set_num_threads(threads)
    model = E.EncoderModel.load(path, "cpu")
    codes = E.infer_inst_codes(_inst_cfg(cfg, inst))
    parts = {k: [] for k in ("molecule_id", "set", "mkey", "M", "z", "logits")}
    t0 = time.time()
    for s, pk in load_packs(bundle, attrs, panel).items():
        ze, le = encode_pack(model, pk, cfg, codes)
        parts["molecule_id"].append(pk.mol["molecule_id"].astype(str).to_numpy(object))
        parts["set"].append(np.full(len(pk.mol), s, dtype=object))
        parts["mkey"].append(pk.mol["mkey"].astype(str).to_numpy(object))
        parts["M"].append(pk.mol["M"].to_numpy(np.float64))
        parts["z"].append(ze)
        parts["logits"].append(le)
        log.info("encoded %s %s: %d molecules (%.0f s)", name, s, len(pk.mol), time.time() - t0)
    d = {k: np.concatenate(v) for k, v in parts.items()}
    p.parent.mkdir(parents=True, exist_ok=True)
    np.savez(p, **{k: (v.astype(str) if v.dtype == object else v) for k, v in d.items()})
    d = {k: (v.astype(str) if v.dtype == object else v) for k, v in d.items()}
    return d


def _proba(logits: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.asarray(logits, np.float64)))


# --------------------------------------------------------------------------------------
# stage packs: NP-tier pools (R4 gate)
# --------------------------------------------------------------------------------------

def stage_packs(args, cfg: Config) -> dict:
    import torch

    from casmi import encoder as E
    from casmi.splits import load_holdout_v2_meta, w_obs_weights

    torch.set_num_threads(args.threads)
    attrs = _attrs(args.holdout)
    alpha = float(load_holdout_v2_meta(args.holdout).get("alpha", {}).get("A", 0.0))
    np_fp = np.load(args.np_fp, mmap_mode="r")
    packs = load_packs(args.bundle, attrs, args.panel, sets=("NP-TIMS", "NP-OTHER"))
    res: dict = {"panel": args.panel, "alpha_A": alpha, "models": {}}
    for name, path in _models(args.model).items():
        model = E.EncoderModel.load(path, "cpu")
        for inst in args.inst:
            enc = get_encodings(args.work, name, path, inst, args.panel, args.bundle, attrs, cfg, args.threads)
            row_of = {m: i for i, m in enumerate(enc["molecule_id"])}
            out: dict = {}
            rr_all, w_all = {k: [] for k in SCORES + ("con+fpcos",)}, []
            for s, pk in packs.items():
                uniq, inv = np.unique(pk.pool_idx, return_inverse=True)
                cand = np.asarray(np_fp[uniq])
                emb = model.embed_candidates(cand)
                off = pk.pool_off
                sc = {k: np.full(len(pk.pool_idx), np.nan) for k in SCORES + ("con+fpcos",)}
                for i, mid in enumerate(pk.mol["molecule_id"].astype(str)):
                    a, b = int(off[i]), int(off[i + 1])
                    if a == b:
                        continue
                    j = row_of[mid]
                    r = model.score(enc["z"][j], _proba(enc["logits"][j]), cand[inv[a:b]], cfg,
                                    None if emb is None else emb[inv[a:b]])
                    for k, v in r.items():
                        sc[k][a:b] = v
                    if "con" in r:
                        zz = lambda x: (x - x.mean()) / (x.std() + 1e-12)  # noqa: E731
                        sc["con+fpcos"][a:b] = zz(r["con"]) + zz(r["fpcos"])
                w = w_obs_weights(attrs.reindex(pk.mol["mkey"].astype(str))["pmid_count"].fillna(0)
                                  .to_numpy(np.float64), alpha)
                w_all.append(w)
                for k, v in sc.items():
                    if np.isnan(v).all():
                        continue
                    m = E.rank_metrics(v, pk.pool_pos, off)
                    rank = m.pop("rank")
                    rr = np.where((rank > 0) & (rank <= 25), 1.0 / np.maximum(rank, 1), 0.0)
                    m["mrr_w_obs"] = float((rr * w).sum() / w.sum())
                    out[f"{s}:{k}"] = {kk: round(float(vv), 4) for kk, vv in m.items()}
                    rr_all[k].append(rr)
                out[f"{s}:median_pool"] = float(np.median(np.diff(off)))
            ww = np.concatenate(w_all)
            for k, parts in rr_all.items():
                if len(parts) == len(packs):
                    rr = np.concatenate(parts)
                    out[f"C2-NP:{k}"] = {"n": int(len(rr)), "mrr": round(float(rr.mean()), 4),
                                         "mrr_w_obs": round(float((rr * ww).sum() / ww.sum()), 4)}
            res["models"][f"{name}@{inst}"] = out
            log.info("%s@%s: %s", name, inst, json.dumps({k: (v["mrr"], v.get("mrr_w_obs")) for k, v in out.items()
                                                          if isinstance(v, dict)}))
    p = args.work / f"packs_{args.panel}.json"
    old = json.loads(p.read_text()) if p.exists() else {"models": {}}
    old["models"].update(res["models"])
    old.update({k: v for k, v in res.items() if k != "models"})
    p.write_text(json.dumps(old, indent=1))
    return res


# --------------------------------------------------------------------------------------
# stage pools: score the stored pools of an evaluate.py run
# --------------------------------------------------------------------------------------

def pool_fps(pools: pd.DataFrame, np_fp: np.ndarray, cache: Path, n_jobs: int) -> np.ndarray:
    """Packed fingerprints of pool rows (NP rows from np_fp, others by SMILES; cached)."""
    from casmi.chem import morgan_fps

    nr = pd.to_numeric(pools["np_row"], errors="coerce").fillna(-1).to_numpy(np.int64)
    out = np.zeros((len(pools), 512), np.uint8)
    out[nr >= 0] = np.asarray(np_fp[nr[nr >= 0]])
    smi = pools["smiles"].astype(object).to_numpy(object)
    need = sorted({x for x, r in zip(smi, nr) if r < 0 and isinstance(x, str)})
    known: dict[str, int] = {}
    fps = np.zeros((0, 512), np.uint8)
    if cache.exists():
        d = np.load(cache, allow_pickle=True)
        known = {s: i for i, s in enumerate(d["smiles"].tolist())}
        fps = d["fps"]
    todo = [x for x in need if x not in known]
    if todo:
        t0 = time.time()
        new, _ = morgan_fps(todo, n_jobs=n_jobs)
        log.info("fingerprints of %d SMILES in %.0f s (%d jobs)", len(todo), time.time() - t0, n_jobs)
        base = len(known)
        known.update({s: base + i for i, s in enumerate(todo)})
        fps = np.concatenate([fps, new])
        np.savez(cache, smiles=np.array(list(known), dtype=object), fps=fps)
    for i in np.flatnonzero(nr < 0):
        x = smi[i]
        if isinstance(x, str):
            out[i] = fps[known[x]]
    return out


def stage_pools(args, cfg: Config) -> Path:
    import torch

    from casmi import encoder as E
    from casmi.validation import load_pools

    torch.set_num_threads(args.threads)
    attrs = _attrs(args.holdout)
    models = _models(args.model)
    for name, path in models.items():          # encodings first (cached), before the pools load
        for inst in args.inst:
            get_encodings(args.work, name, path, inst, args.panel, args.bundle, attrs, cfg, args.threads)
    import gc

    gc.collect()
    cols_needed = ["set", "cell", "molecule_id", "ik14", "smiles", "np_row", "is_truth"]
    pools = pd.concat([pd.read_parquet(f, columns=cols_needed)
                       for f in sorted((args.val_dir / "pools" / args.run).glob("*__*.parquet"))],
                      ignore_index=True)
    keep = ["set", "cell", "molecule_id", "ik14", "is_truth"]
    log.info("pools of %s: %d rows, %d groups", args.run, len(pools),
             pools.groupby(["set", "cell", "molecule_id"]).ngroups)
    np_fp = np.load(args.np_fp, mmap_mode="r")
    fps = pool_fps(pools, np_fp, args.work / f"pool_fps_{args.run}.npz", args.n_jobs)
    out = pools[keep].copy()
    p = args.work / f"pool_scores_{args.run}.parquet"
    if p.exists():
        old = pd.read_parquet(p)
        if len(old) == len(out) and (old["ik14"].astype(str).to_numpy() == out["ik14"].astype(str).to_numpy()).all():
            out = old
    mids = (pools["set"].astype(str) + "|" + pools["molecule_id"].astype(str)).to_numpy(object)
    groups = pd.Series(np.arange(len(pools))).groupby(mids, sort=True).indices
    for name, path in models.items():
        model = E.EncoderModel.load(path, "cpu")
        for inst in args.inst:
            tag = f"{name}@{inst}"
            if f"{tag}:fpcos" in out.columns:
                continue
            enc = get_encodings(args.work, name, path, inst, args.panel, args.bundle, attrs, cfg, args.threads)
            row_of = {f"{s}|{m}": i for i, (s, m) in enumerate(zip(enc["set"], enc["molecule_id"]))}
            cols = {k: np.full(len(pools), np.nan, np.float32) for k in SCORES}
            t0 = time.time()
            for g, rows in groups.items():
                j = row_of.get(g)
                if j is None:
                    continue
                rows = np.asarray(rows)
                r = model.score(enc["z"][j], _proba(enc["logits"][j]), fps[rows], cfg)
                for k, v in r.items():
                    cols[k][rows] = v
            for k, v in cols.items():
                if np.isfinite(v).any():
                    out[f"{tag}:{k}"] = v
            out.to_parquet(p, index=False)          # after every model, so a stop loses little
            log.info("scored pools with %s in %.0f s", tag, time.time() - t0)
    out.to_parquet(p, index=False)
    return p


# --------------------------------------------------------------------------------------
# stage blend: b1 + w x f(encoder), cross-fitted on two halves
# --------------------------------------------------------------------------------------

def _group_z(values: np.ndarray, grp: np.ndarray) -> np.ndarray:
    from casmi.encoder import within_rank_z

    return np.nan_to_num(within_rank_z(values, grp)[1], nan=0.0)


def _fast_ranks(score: np.ndarray, tb: np.ndarray, truth: np.ndarray, gcode: np.ndarray,
                n_groups: int) -> np.ndarray:
    """Rank of the first truth row per group under (score desc, tie-break asc); 0 = absent."""
    order = np.lexsort((tb, -score, gcode))
    g = gcode[order]
    start = np.r_[0, np.flatnonzero(g[1:] != g[:-1]) + 1]
    pos = np.arange(len(order)) - np.repeat(start, np.diff(np.r_[start, len(order)]))
    t = truth[order]
    rank = np.zeros(n_groups, np.int64)
    first = np.full(n_groups, np.iinfo(np.int64).max)
    np.minimum.at(first, g[t], pos[t])
    ok = first < np.iinfo(np.int64).max
    rank[ok] = first[ok] + 1
    return rank


def stage_blend(args, cfg: Config) -> dict:
    from casmi import fusion
    from casmi.splits import load_holdout_v2_meta
    from casmi.validation import (load_pool_keys, load_pools, paired_report, proxy_report,
                                  ranks_from_pools, rescore_table, save_pool_keys)

    attrs = _attrs(args.holdout)
    meta = load_holdout_v2_meta(args.holdout)
    base = pd.read_parquet(args.val_dir / f"results_v2_{args.run}.parquet")
    pools = load_pools(args.val_dir / "pools" / args.run)
    sc = pd.read_parquet(args.work / f"pool_scores_{args.run}.parquet")
    assert (sc["ik14"].astype(str).to_numpy() == pools["ik14"].astype(str).to_numpy()).all()
    pools = fusion.add_base_features(pools, cfg) if "source_rank" not in pools.columns else pools
    grp = (pools["set"].astype(str) + "|" + pools["cell"].astype(str) + "|" +
           pools["molecule_id"].astype(str)).to_numpy(object)
    gcode, guniq = pd.factorize(pd.Series(grp), sort=True)
    gcode = np.asarray(gcode)
    # tie-break of fusion.sort_pool: source_rank, |ppm|, ik14
    tb_order = np.lexsort((pools["ik14"].astype(str).to_numpy(), pools["abs_ppm_err"].fillna(np.inf).to_numpy(),
                           pools["source_rank"].to_numpy(), gcode))
    tb = np.empty(len(pools), np.int64)
    tb[tb_order] = np.arange(len(pools))
    truth = pools["is_truth"].astype(bool).to_numpy()
    b1 = pools["score"].to_numpy(np.float64)
    g_set = np.array([x.split("|")[0] for x in guniq], dtype=object)
    g_cell = np.array([x.split("|")[1] for x in guniq], dtype=object)
    g_mid = np.array([x.split("|", 2)[2] for x in guniq], dtype=object)
    # halves: by molecule (mkey), stratified by set through a seeded hash
    mk = base.drop_duplicates(["set", "molecule_id"]).set_index(["set", "molecule_id"])["mkey"].astype(str)
    g_mkey = np.array([mk.get((s, m), "") for s, m in zip(g_set, g_mid)], dtype=object)
    half_of_mkey = {k: int(hashlib.sha1(f"{cfg.seed}|r4half|{k}".encode()).hexdigest(), 16) % 2
                    for k in sorted(set(base["mkey"].astype(str)))}
    base_half = base["mkey"].astype(str).map(half_of_mkey).to_numpy()
    in_pool = np.zeros(len(guniq), bool)
    in_pool[gcode[truth]] = True

    def table_for(score: np.ndarray) -> pd.DataFrame:
        rank = _fast_ranks(score, tb, truth, gcode, len(guniq))
        rr = np.where((rank > 0) & (rank <= cfg.top_k), 1.0 / np.maximum(rank, 1), 0.0)
        r = pd.DataFrame({"set": g_set, "cell": g_cell, "molecule_id": g_mid, "rr": rr, "rank": rank,
                          "top1": rank == 1, "top5": (rank > 0) & (rank <= 5), "top25": (rank > 0) & (rank <= 25)})
        return rescore_table(base, r[in_pool])

    def P(table: pd.DataFrame, half: int | None, mix: str = "A") -> float:
        t = table if half is None else table[base_half == half]
        return float(proxy_report(t, attrs, cfg, panel=args.panel, mixes=[mix], meta=meta, n_boot=0)["mixes"][mix]["P"])

    feats: dict[str, np.ndarray] = {}
    for spec in args.score:
        parts = spec.split("+")
        z = np.zeros(len(pools))
        for part in parts:
            tag, _, kind = part.rpartition(":") if ":" in part else (part, "", "fpcos")
            if not kind:
                kind = "fpcos"
            col = f"{tag}:{kind}"
            v = sc[col].to_numpy(np.float64)
            z += _group_z(v, gcode)
        feats[spec] = z
    grid = [0.0] + [float(x) for x in np.round(np.geomspace(0.02, 3.0, 26), 4)]
    res: dict = {"run": args.run, "panel": args.panel, "grid": grid, "variants": {}}
    b1_table = table_for(b1)
    res["b1"] = {"P_A": P(b1_table, None), "P_A_half0": P(b1_table, 0), "P_A_half1": P(b1_table, 1)}
    log.info("b1 (fast ranks): P(A) %.4f (halves %.4f / %.4f)", res["b1"]["P_A"], res["b1"]["P_A_half0"],
             res["b1"]["P_A_half1"])
    best = {}
    for spec, f in feats.items():
        curve = {0: [], 1: []}
        for w in grid:
            t = table_for(b1 + w * f)
            curve[0].append(P(t, 0))
            curve[1].append(P(t, 1))
        w0 = grid[int(np.argmax(curve[0]))]
        w1 = grid[int(np.argmax(curve[1]))]
        res["variants"][spec] = {"curve_half0": curve[0], "curve_half1": curve[1], "w_best_half0": w0,
                                 "w_best_half1": w1}
        best[spec] = (max(curve[0]), max(curve[1]))
        log.info("%s: best w half0 %.3f (P %.4f), half1 %.3f (P %.4f)", spec, w0, max(curve[0]), w1, max(curve[1]))
    # cross-fit: the variant and its weight are chosen on one half, applied to the other
    pick0 = max(best, key=lambda k: best[k][0])     # chosen on half 0 -> applied to half 1
    pick1 = max(best, key=lambda k: best[k][1])     # chosen on half 1 -> applied to half 0
    w_for_half1 = res["variants"][pick0]["w_best_half0"]
    w_for_half0 = res["variants"][pick1]["w_best_half1"]
    g_half = np.array([half_of_mkey.get(k, 0) for k in g_mkey])
    row_half = g_half[gcode]
    final = np.where(row_half == 1, b1 + w_for_half1 * feats[pick0], b1 + w_for_half0 * feats[pick1])
    res["crossfit"] = {"half1_from_half0": {"variant": pick0, "w": w_for_half1},
                       "half0_from_half1": {"variant": pick1, "w": w_for_half0}}
    # official numbers: exact mkey ranks of validation.ranks_from_pools, bootstrap intervals
    pools2 = pools.assign(_enc_blend=final)
    kc = load_pool_keys(args.val_dir / "pools" / args.run)
    n0 = len(kc)
    ranks = ranks_from_pools(pools2, cfg, "_enc_blend", exact=True, n_jobs=args.n_jobs, fallback=base, key_cache=kc)
    if len(kc) > n0:
        save_pool_keys(args.val_dir / "pools" / args.run, kc)
    table = rescore_table(base, ranks)
    tag = args.tag or f"{args.run}_enc"
    table.to_parquet(args.val_dir / f"results_v2_{tag}.parquet", index=False)
    rep = proxy_report(table, attrs, cfg, panel=args.panel, meta=meta)
    cmp = paired_report(base, table, attrs, cfg, panel=args.panel, meta=meta)
    res["report"] = rep
    res["compare_vs_b1"] = cmp
    (args.val_dir / f"summary_v2_{tag}.json").write_text(json.dumps(rep, indent=2, default=float))
    (args.work / f"blend_{tag}.json").write_text(json.dumps(res, indent=1, default=float))
    a = cmp["mixes"]["A"]
    log.info("cross-fitted b1 + encoder: P(A) %.4f -> %.4f, diff %+.4f [%+.4f, %+.4f]; cells %s", a["P_a"], a["P_b"],
             a["diff"], a["ci"][0], a["ci"][1],
             {c: round(v["diff"], 4) for c, v in a["cells"].items()})
    return res


# --------------------------------------------------------------------------------------
# stage windows (Kaggle job): full NP + PubChem + train windows per molecule
# --------------------------------------------------------------------------------------

def _fp_chunk(smiles: list) -> np.ndarray:
    from casmi.chem import morgan_fps

    return morgan_fps(smiles)[0]


def stage_windows(args, cfg: Config) -> None:
    """One shard of molecules: encodings (every model x --inst, saved), full windows (NP +
    PubChem tiers by ``db.lookup`` plus train-library structures of the bundle universe that
    are in neither tier), truth ranks of every model x inst x score over the window and over
    its NP-tier rows, and per-row scores of the --primary models at the first --inst."""
    import torch

    from casmi import encoder as E
    from casmi.chem import mp_context
    from casmi.db import CandidateDB

    torch.set_num_threads(args.threads)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    attrs = _attrs(args.holdout)
    tkf = pd.read_parquet(args.truth_keys or (args.work / "truth_keys_v2.parquet"))
    keys_of = {(s, m): set(k.split(";")) for s, m, k in zip(tkf["set"], tkf["molecule_id"], tkf["keys"])}
    packs = load_packs(args.bundle, attrs, args.panel)
    bundle = E.Bundle.load(args.bundle, mmap=True)
    n_np = bundle.n_np
    st_uni = np.asarray(bundle.st["st_uni"], np.int64)
    extra = st_uni >= n_np
    tr_mass = np.asarray(bundle.st["st_mass"], np.float64)[extra]
    tr_fp = np.asarray(bundle.uni_extra_fp)[st_uni[extra] - n_np]
    tr_ik = bundle.structures["ik14"].astype(str).to_numpy(object)[extra]
    o = np.argsort(tr_mass, kind="mergesort")
    tr_mass, tr_fp, tr_ik = tr_mass[o], tr_fp[o], tr_ik[o]
    np_fp = np.load(Path(args.np_dir) / "np_fp.npy", mmap_mode="r")
    dbh = CandidateDB(np_path=Path(args.np_dir) / "np.parquet", pubchem_dir=args.pubchem_dir, cfg=cfg)
    # molecules of this shard, in mass order (neighbouring windows share fingerprints)
    mols = []
    for s, pk in packs.items():
        for i, (mid, mk, M) in enumerate(zip(pk.mol["molecule_id"].astype(str), pk.mol["mkey"].astype(str),
                                             pk.mol["M"].to_numpy(np.float64))):
            mols.append((float(M), s, i, mid, mk))
    mols.sort()
    mols = [m for j, m in enumerate(mols) if (j // args.block) % args.n_shards == args.shard]
    if args.max_mol:
        mols = mols[:args.max_mol]
    log.info("shard %d / %d: %d molecules", args.shard, args.n_shards, len(mols))
    models = {n: E.EncoderModel.load(p, args.device) for n, p in _models(args.model).items()}
    primaries = [x for x in args.primary if x in models]
    combos = [(n, inst) for n in models for inst in args.inst]
    enc: dict = {}
    t0 = time.time()
    by_set: dict = {}
    for M, s, i, mid, mk in mols:
        by_set.setdefault(s, []).append(i)
    save: dict = {}
    for n, inst in combos:
        codes = E.infer_inst_codes(_inst_cfg(cfg, inst))
        parts = {k: [] for k in ("molecule_id", "set", "mkey", "M", "z", "logits")}
        for s, idx in sorted(by_set.items()):
            sub = packs[s].take(np.asarray(idx))
            ze, le = encode_pack(models[n], sub, cfg, codes)
            for j, mid in enumerate(sub.mol["molecule_id"].astype(str)):
                enc[(n, inst, s, mid)] = (ze[j], _proba(le[j]))
            parts["molecule_id"].append(sub.mol["molecule_id"].astype(str).to_numpy())
            parts["set"].append(np.full(len(sub.mol), s))
            parts["mkey"].append(sub.mol["mkey"].astype(str).to_numpy())
            parts["M"].append(sub.mol["M"].to_numpy(np.float64))
            parts["z"].append(ze.astype(np.float32))
            parts["logits"].append(le.astype(np.float16))
        save[f"{n}@{inst}"] = {k: (np.concatenate(v).astype("U") if k in ("molecule_id", "set", "mkey")
                                   else np.concatenate(v)) for k, v in parts.items()}   # no object arrays (no pickle)
        log.info("encoded %d molecules with %s@%s (%.0f s)", len(mols), n, inst, time.time() - t0)
    tag = f"{args.shard:02d}of{args.n_shards:02d}"
    for key, d in save.items():
        np.savez(out / f"enc_{key}_{args.panel}_{tag}.npz", **d)
    fp_cache: dict[str, np.ndarray] = {}
    rows_out, ranks_out = [], []
    ctx = mp_context()
    t_start = time.time()
    with ctx.Pool(max(1, args.n_jobs)) as workers:
        for k, (M, s, i, mid, mk) in enumerate(mols):
            if args.budget_min and time.time() - t_start > args.budget_min * 60:
                log.info("time budget reached after %d molecules", k)
                break
            pl = dbh.lookup(M, tiers=("np", "pubchem"))
            nr = pl["np_row"].to_numpy(np.int64) if len(pl) else np.zeros(0, np.int64)
            ik = pl["ik14"].astype(str).to_numpy(object) if len(pl) else np.zeros(0, object)
            smi = pl["smiles"].astype(object).to_numpy(object) if len(pl) else np.zeros(0, object)
            fps = np.zeros((len(pl), E.N_BYTES), np.uint8)
            if (nr >= 0).any():
                fps[nr >= 0] = np.asarray(np_fp[nr[nr >= 0]])
            need = [j for j in np.flatnonzero(nr < 0) if ik[j] not in fp_cache and isinstance(smi[j], str)]
            if need:
                lst = [smi[j] for j in need]
                chunks = [lst[a:a + 500] for a in range(0, len(lst), 500)]
                new = np.concatenate(list(workers.imap(_fp_chunk, chunks)))
                for j, f in zip(need, new):
                    fp_cache[ik[j]] = f
            for j in np.flatnonzero(nr < 0):
                f = fp_cache.get(ik[j])
                if f is not None:
                    fps[j] = f
            src = np.where(nr >= 0, "np", "pubchem").astype(object)
            tol = max(M * cfg.mass_tol_ppm * 1e-6, cfg.mass_tol_min_da)
            a, b = np.searchsorted(tr_mass, M - tol), np.searchsorted(tr_mass, M + tol, side="right")
            have = set(ik.tolist())
            tj = [t for t in range(a, b) if tr_ik[t] not in have]
            if tj:
                ik = np.concatenate([ik, tr_ik[tj]])
                fps = np.concatenate([fps, tr_fp[tj]])
                src = np.concatenate([src, np.full(len(tj), "train", dtype=object)])
            pos = np.isin(ik, list(keys_of.get((s, mid), set())))
            npm = src == "np"
            rec = {"molecule_id": mid, "set": s, "mkey": mk, "M": M, "n_pool": int(len(ik)),
                   "n_pos": int(pos.sum()), "n_np": int(npm.sum()), "n_pubchem": int((src == "pubchem").sum()),
                   "n_train": int((src == "train").sum()), "n_pos_np": int((pos & npm).sum())}
            emb_cache = {n: (m.embed_candidates(fps) if m.net.tower is not None else None) for n, m in models.items()}
            prim_cols: dict = {}
            for n, inst in combos:
                z, pr = enc[(n, inst, s, mid)]
                r = models[n].score(z, pr, fps, cfg, emb_cache[n])
                if "con" in r:
                    zz = lambda x: (x - x.mean()) / (x.std() + 1e-12)  # noqa: E731
                    r["con+fpcos"] = zz(r["con"]) + zz(r["fpcos"])
                for key, v in r.items():
                    v = np.nan_to_num(v, nan=-np.inf)
                    col = f"{n}@{inst}:{key}"
                    rec[col] = (1 + int(((v >= v[pos].max()) & ~pos).sum())) if pos.any() else 0
                    rec[col + ":np"] = ((1 + int(((v >= v[pos & npm].max()) & ~pos & npm).sum()))
                                        if (pos & npm).any() else 0)
                if n in primaries:      # first --inst as NAME:key, the others as NAME@INST:key
                    pre = n if inst == args.inst[0] else f"{n}@{inst}"
                    for key in ("con", "fpcos", "bern"):
                        if key in r:
                            prim_cols[f"{pre}:{key}"] = r[key].astype(np.float32)
            ranks_out.append(rec)
            if prim_cols:
                d = pd.DataFrame({"molecule_id": mid, "set": s, "ik14": ik, "src": src, "is_truth": pos, **prim_cols})
                rows_out.append(d)
            if (k + 1) % 10 == 0 or k + 1 == len(mols):
                el = time.time() - t_start
                log.info("%d / %d molecules, %.0f s (%.1f s per molecule), fp cache %d", k + 1, len(mols), el,
                         el / (k + 1), len(fp_cache))
            if len(fp_cache) > 3_000_000:
                fp_cache.clear()
            dbh.release()
    pd.DataFrame(ranks_out).to_parquet(out / f"ranks_{tag}.parquet", index=False)
    if rows_out:
        pd.concat(rows_out, ignore_index=True).to_parquet(out / f"windows_{tag}.parquet", index=False,
                                                         compression="zstd")
    (out / f"windows_{tag}.json").write_text(json.dumps({
        "shard": args.shard, "n_shards": args.n_shards, "molecules": len(ranks_out), "primary": primaries,
        "models": _models(args.model), "inst": args.inst, "panel": args.panel,
        "seconds": round(time.time() - t0, 1)}, indent=1))
    log.info("shard %s done: %d molecules in %.0f s", tag, len(ranks_out), time.time() - t0)


# --------------------------------------------------------------------------------------
# stage cache: scores_<cell>.parquet and the full-window gate metrics
# --------------------------------------------------------------------------------------

def _metrics(rank: np.ndarray, w: np.ndarray | None = None) -> dict:
    rank = np.asarray(rank, np.int64)
    ok = rank > 0
    rr = np.where(ok & (rank <= 25), 1.0 / np.maximum(rank, 1), 0.0)
    n = len(rank)
    out = {"n": int(n), "mrr": round(float(rr.mean()), 4) if n else None,
           "top1": round(float((ok & (rank == 1)).mean()), 4) if n else None,
           "top25": round(float((ok & (rank <= 25)).mean()), 4) if n else None,
           "top200": round(float((ok & (rank <= 200)).mean()), 4) if n else None,
           "recall": round(float(ok.mean()), 4) if n else None}
    if w is not None and n:
        out["mrr_w_obs"] = round(float((rr * w).sum() / w.sum()), 4)
    return out


def stage_cache(args, cfg: Config) -> dict:
    from casmi.encoder import within_rank_z
    from casmi.splits import load_holdout_v2_meta, w_obs_weights
    from casmi.validation import cell_mask

    attrs = _attrs(args.holdout)
    alpha = float(load_holdout_v2_meta(args.holdout).get("alpha", {}).get("A", 0.0))
    dirs = [Path(d) for d in args.windows]
    ranks = pd.concat([pd.read_parquet(p) for d in dirs for p in sorted(d.glob("ranks_*.parquet"))],
                      ignore_index=True).drop_duplicates(["set", "molecule_id"])
    a = attrs.reindex(ranks["mkey"].astype(str))
    w = w_obs_weights(a["pmid_count"].fillna(0).to_numpy(np.float64), alpha)
    gates: dict = {"n_molecules": int(len(ranks)), "alpha_A": alpha, "cells": {}}
    truth_like = pd.DataFrame({"mkey": ranks["mkey"].astype(str), "set": ranks["set"].astype(str),
                               "eligible_c1": a["eligible_c1"].fillna(False).astype(bool).to_numpy()})
    cells = {}
    for c in CACHE_CELLS:
        cells[c] = cell_mask(truth_like, attrs, c, args.panel)
    rank_cols = [c for c in ranks.columns if ":" in c]
    for c, m in cells.items():
        if not m.any():
            continue
        d = {"n": int(m.sum()), "median_pool": float(ranks.loc[m, "n_pool"].median())}
        for col in rank_cols:
            d[col] = _metrics(ranks.loc[m, col].fillna(0).to_numpy(), w[m] if c in ("C1", "C2-NP") else None)
        gates["cells"][c] = d
    (args.work / f"windows_gates_{args.panel}.json").write_text(json.dumps(gates, indent=1))
    log.info("full-window gates: %s", json.dumps({c: {k: v.get("mrr") for k, v in d.items() if isinstance(v, dict)
                                                      and k.startswith(args.primary_hint) and not k.endswith(":np")}
                                                  for c, d in gates["cells"].items()}))
    # merged encodings of every model@inst (for stages packs / pools / blend)
    encs: dict = {}
    for d in (dirs if args.merge_enc else []):
        for f in sorted(d.glob(f"enc_*_{args.panel}_*of*.npz")):
            key = f.name[len("enc_"):].rsplit(f"_{args.panel}_", 1)[0]
            encs.setdefault(key, []).append(dict(np.load(f)))
    for key, parts in encs.items():
        m = {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}
        m["logits"] = m["logits"].astype(np.float32)
        dst = args.work / f"enc_{key}_{args.panel}.npz"
        if dst.exists() and len(np.load(dst)["molecule_id"]) >= len(m["molecule_id"]):
            continue                      # never replace a complete local encoding by fewer shards
        np.savez(dst, **m)
        log.info("merged encodings %s: %d molecules", key, len(m["molecule_id"]))
    files = [p for d in dirs for p in sorted(d.glob("windows_*.parquet"))]
    if not files:
        return gates
    gates["cache"] = _cache_rows_streamed(files, ranks, cells, args, cfg)
    gates["cache_model"] = args.primary[0] if args.primary else None
    (args.work / f"windows_gates_{args.panel}.json").write_text(json.dumps(gates, indent=1))
    return gates


CACHE_COLS = ("molecule_id", "cell", "ik14", "enc_cos", "enc_ll", "enc_con", "enc_fpcos", "enc_cos_wrank",
              "enc_ll_wrank", "enc_cos_wz", "enc_ll_wz", "enc_cos_tims", "enc_ll_tims", "enc_con_tims",
              "enc_fpcos_tims", "set", "src", "is_truth")


def _cache_rows_streamed(files: list[Path], ranks: pd.DataFrame, cells: dict, args, cfg: Config) -> dict:
    """scores_<cell>.parquet from window shard files, one shard at a time (memory: one shard).
    Measured-token columns come from the shard (``<prim>@measured:*``) or, failing that, from
    the stored b1 pool rows (``pool_scores_<run>``); NaN elsewhere."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    from casmi.encoder import within_rank_z

    prim = args.primary[0] if args.primary else "e1_fc"
    tims = f"{prim}@measured"
    mol_cell = {c: set(zip(ranks.loc[m, "set"].astype(str), ranks.loc[m, "molecule_id"].astype(str)))
                for c, m in cells.items()}
    meas = None
    extra_rows = None          # stored-pool rows that are in no window (LIB rows of structures in neither tier)
    ps = args.work / f"pool_scores_{args.run}.parquet"
    tta = f"{prim}@tta"
    if ps.exists():
        sc = pd.read_parquet(ps)
        sc = sc.drop_duplicates(["set", "molecule_id", "ik14"])
        if f"{tims}:fpcos" in sc.columns:
            meas = pd.DataFrame({"set": sc["set"].astype(str), "molecule_id": sc["molecule_id"].astype(str),
                                 "ik14": sc["ik14"].astype(str),
                                 "m_con": sc[f"{tims}:con"].astype(np.float32) if f"{tims}:con" in sc.columns else np.nan,
                                 "m_fpcos": sc[f"{tims}:fpcos"].astype(np.float32),
                                 "m_ll": sc[f"{tims}:bern"].astype(np.float32)})
        if f"{tta}:fpcos" in sc.columns:
            extra_rows = pd.DataFrame({"set": sc["set"].astype(str), "molecule_id": sc["molecule_id"].astype(str),
                                       "ik14": sc["ik14"].astype(str), "is_truth": sc["is_truth"].astype(bool),
                                       "enc_con": sc[f"{tta}:con"].astype(np.float32) if f"{tta}:con" in sc.columns else np.nan,
                                       "enc_fpcos": sc[f"{tta}:fpcos"].astype(np.float32),
                                       "enc_ll": sc[f"{tta}:bern"].astype(np.float32)})
        del sc
    schema = pa.schema([("molecule_id", pa.string()), ("cell", pa.string()), ("ik14", pa.string())]
                       + [(c, pa.float32()) for c in CACHE_COLS if c.startswith("enc_")]
                       + [("set", pa.string()), ("src", pa.string()), ("is_truth", pa.bool_())])
    out_dir = paths.PROCESSED / "encoder" if args.cache_dir is None else Path(args.cache_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    writers = {c: pq.ParquetWriter(out_dir / f"scores_{c}.tmp.parquet", schema, compression="zstd")
               for c in mol_cell}
    stats = {c: {"rows": 0, "molecules": set(), "tims_rows": 0} for c in mol_cell}
    seen: set = set()
    for f in files:
        cols = ["molecule_id", "set", "ik14", "src", "is_truth", f"{prim}:con", f"{prim}:fpcos", f"{prim}:bern"]
        have = pq.read_schema(f).names
        mcols = [c for c in (f"{tims}:con", f"{tims}:fpcos", f"{tims}:bern") if c in have]
        w = pd.read_parquet(f, columns=[c for c in cols if c in have] + mcols)
        w["molecule_id"] = w["molecule_id"].astype(str)
        w["set"] = w["set"].astype(str)
        keys = set(zip(w["set"], w["molecule_id"]))
        dup = keys & seen
        if dup:                                   # a molecule in two shards: keep the first
            w = w[[k not in dup for k in zip(w["set"], w["molecule_id"])]]
        seen |= keys
        w = w.drop_duplicates(["set", "molecule_id", "ik14"]).reset_index(drop=True)
        d = pd.DataFrame({"molecule_id": w["molecule_id"], "ik14": w["ik14"].astype(str), "set": w["set"],
                          "src": w["src"].astype(str), "is_truth": w["is_truth"].astype(bool)})
        d["enc_con"] = w[f"{prim}:con"].astype(np.float32) if f"{prim}:con" in w.columns else np.float32(np.nan)
        d["enc_fpcos"] = w[f"{prim}:fpcos"].astype(np.float32)
        d["enc_ll"] = w[f"{prim}:bern"].astype(np.float32)
        d["enc_cos"] = d["enc_con"] if cfg.enc_cos_score == "con" else d["enc_fpcos"]
        if mcols:
            d["enc_con_tims"] = w[f"{tims}:con"].astype(np.float32) if f"{tims}:con" in w.columns else np.float32(np.nan)
            d["enc_fpcos_tims"] = w[f"{tims}:fpcos"].astype(np.float32)
            d["enc_ll_tims"] = w[f"{tims}:bern"].astype(np.float32)
        elif meas is not None:
            d = d.merge(meas, on=["set", "molecule_id", "ik14"], how="left")
            d = d.rename(columns={"m_con": "enc_con_tims", "m_fpcos": "enc_fpcos_tims", "m_ll": "enc_ll_tims"})
        else:
            for c in ("enc_con_tims", "enc_fpcos_tims", "enc_ll_tims"):
                d[c] = np.float32(np.nan)
        d["enc_cos_tims"] = d["enc_con_tims"] if cfg.enc_cos_score == "con" else d["enc_fpcos_tims"]
        del w
        gkey = (d["set"] + "|" + d["molecule_id"]).to_numpy(object)
        for col in ("enc_cos", "enc_ll"):
            r, z = within_rank_z(d[col].to_numpy(np.float64), gkey, d["ik14"].to_numpy(object))
            d[f"{col}_wrank"] = r.astype(np.float32)
            d[f"{col}_wz"] = z.astype(np.float32)
        if extra_rows is not None:          # append stored-pool rows the windows lack (src "lib")
            mine = extra_rows[[k in keys for k in zip(extra_rows["set"], extra_rows["molecule_id"])]]
            have_k = set(zip(d["molecule_id"], d["ik14"]))
            add = mine[[k not in have_k for k in zip(mine["molecule_id"], mine["ik14"])]].copy()
            if len(add):
                add["src"] = "lib"
                add["enc_cos"] = add["enc_con"] if cfg.enc_cos_score == "con" else add["enc_fpcos"]
                if meas is not None:
                    add = add.merge(meas, on=["set", "molecule_id", "ik14"], how="left").rename(
                        columns={"m_con": "enc_con_tims", "m_fpcos": "enc_fpcos_tims", "m_ll": "enc_ll_tims"})
                    add["enc_cos_tims"] = add["enc_con_tims"] if cfg.enc_cos_score == "con" else add["enc_fpcos_tims"]
                for c in CACHE_COLS:
                    if c not in add.columns and c != "cell":
                        add[c] = np.float32(np.nan)
                d = pd.concat([d, add[[c for c in d.columns]]], ignore_index=True)
        sm = list(zip(d["set"], d["molecule_id"]))
        for c, ms in mol_cell.items():
            sel = np.fromiter((x in ms for x in sm), bool, len(sm))
            x = d.loc[sel]
            if c in ("C1", "C3h") and args.keep_pubchem > 0:   # NP-tier, train and truth rows + top PubChem
                x = x[(x["src"] != "pubchem") | x["is_truth"] | (x["enc_cos_wrank"] <= args.keep_pubchem)]
            x = x.assign(cell=c).sort_values(["set", "molecule_id", "enc_cos_wrank", "ik14"], kind="mergesort")
            x = x[list(CACHE_COLS)]
            writers[c].write_table(pa.Table.from_pandas(x, schema=schema, preserve_index=False))
            stats[c]["rows"] += len(x)
            stats[c]["molecules"] |= set(x["molecule_id"])
            stats[c]["tims_rows"] += int(x["enc_cos_tims"].notna().sum())
        log.info("cache: %s done (%d rows)", f.name, len(d))
        del d
    written = {}
    for c, wr in writers.items():
        wr.close()
        tmp = out_dir / f"scores_{c}.tmp.parquet"
        dst = out_dir / f"scores_{c}.parquet"
        tmp.replace(dst)
        written[c] = {"path": str(dst), "rows": stats[c]["rows"], "molecules": len(stats[c]["molecules"]),
                      "rows_with_tims": stats[c]["tims_rows"], "bytes": int(dst.stat().st_size)}
        log.info("wrote %s: %d rows, %d molecules, %.1f MB", dst, stats[c]["rows"], len(stats[c]["molecules"]),
                 dst.stat().st_size / 1e6)
    return written


def _write_cell_files(win: pd.DataFrame, mol_cell: dict, args, extra_cols: list[str]) -> dict:
    cols = ["molecule_id", "cell", "ik14", "enc_cos", "enc_ll", "enc_con", "enc_fpcos", "enc_cos_wrank",
            "enc_ll_wrank", "enc_cos_wz", "enc_ll_wz", *extra_cols, "set", "src", "is_truth"]
    written = {}
    sm = list(zip(win["set"].astype(str), win["molecule_id"].astype(str)))
    for c, ms in mol_cell.items():
        sel = np.fromiter((x in ms for x in sm), bool, len(sm))
        d = win.loc[sel].copy()
        if c in ("C1", "C3h") and args.keep_pubchem > 0:     # NP-tier, train and truth rows + top PubChem
            keep = (d["src"] != "pubchem") | d["is_truth"] | (d["enc_cos_wrank"] <= args.keep_pubchem)
            d = d[keep]
        d["cell"] = c
        d = d[cols].sort_values(["set", "molecule_id", "enc_cos_wrank", "ik14"], kind="mergesort")
        for k in ("cell", "set", "src", "molecule_id"):
            d[k] = d[k].astype("category")
        for k in [x for x in cols if x.startswith("enc_")]:
            d[k] = d[k].astype(np.float32)
        p = (paths.PROCESSED / "encoder" if args.cache_dir is None else Path(args.cache_dir)) / f"scores_{c}.parquet"
        p.parent.mkdir(parents=True, exist_ok=True)
        d.to_parquet(p, index=False, compression="zstd")
        written[c] = {"path": str(p), "rows": int(len(d)), "molecules": int(d["molecule_id"].nunique()),
                      "bytes": int(p.stat().st_size)}
        log.info("wrote %s: %d rows, %d molecules, %.1f MB", p, len(d), d["molecule_id"].nunique(),
                 p.stat().st_size / 1e6)
    return written


def stage_cache_pools(args, cfg: Config) -> dict:
    """Interim cache from the stored pools of ``--run`` (rows: NP-tier, LIB, truth and the top
    ``val_v2_store_keep`` PubChem rows by b1): primary model at tta (enc_*) and at the measured
    token (enc_*_tims); window ranks are ranks within these rows. C3h = the NP sets' C2-NP rows."""
    from casmi.encoder import within_rank_z

    prim = args.primary[0] if args.primary else "e1_fc"
    sc = pd.read_parquet(args.work / f"pool_scores_{args.run}.parquet")
    tier = pd.concat([pd.read_parquet(f, columns=["tier", "np_row"])
                      for f in sorted((args.val_dir / "pools" / args.run).glob("*__*.parquet"))], ignore_index=True)
    sc["src"] = np.where(tier["tier"].astype(str) == "pubchem", "pubchem",
                         np.where(pd.to_numeric(tier["np_row"], errors="coerce").fillna(-1) >= 0, "np", "train"))
    out = {}
    for suffix, inst in (("", "tta"), ("_tims", "measured")):
        t = f"{prim}@{inst}"
        if f"{t}:fpcos" not in sc.columns:
            continue
        out[f"enc_con{suffix}"] = sc[f"{t}:con"] if f"{t}:con" in sc.columns else np.nan
        out[f"enc_fpcos{suffix}"] = sc[f"{t}:fpcos"]
        out[f"enc_ll{suffix}"] = sc[f"{t}:bern"]
        out[f"enc_cos{suffix}"] = out[f"enc_con{suffix}"] if cfg.enc_cos_score == "con" else out[f"enc_fpcos{suffix}"]
    for k, v in out.items():
        sc[k] = v
    parts = []
    for c in ("C1", "C2-NP", "C2-PC"):
        parts.append(sc[sc["cell"] == c])
    c3 = sc[(sc["cell"] == "C2-NP")].copy()
    c3["cell"] = "C3h"
    parts.append(c3)
    win = pd.concat(parts, ignore_index=True)
    gkey = (win["cell"].astype(str) + "|" + win["set"].astype(str) + "|" + win["molecule_id"].astype(str)).to_numpy(object)
    for col in ("enc_cos", "enc_ll"):
        r, z = within_rank_z(win[col].to_numpy(np.float64), gkey, win["ik14"].astype(str).to_numpy(object))
        win[f"{col}_wrank"] = r
        win[f"{col}_wz"] = z
    extra = [c for c in ("enc_cos_tims", "enc_ll_tims", "enc_con_tims", "enc_fpcos_tims") if c in win.columns]
    written = {}
    for c in ("C1", "C2-NP", "C2-PC", "C3h"):
        sub = win[win["cell"] == c]
        ms = {c: set(zip(sub["set"].astype(str), sub["molecule_id"].astype(str)))}
        a = argparse.Namespace(**{**vars(args), "keep_pubchem": 0})
        written.update(_write_cell_files(sub, ms, a, extra))
    info = {"source": f"stored pools of {args.run}", "model": prim, "written": written}
    (args.work / "cache_info.json").write_text(json.dumps(info, indent=1))
    return info


# --------------------------------------------------------------------------------------
# stage fullpc: the b1 + encoder blend on C2-PC over full windows (stored pools are truncated)
# --------------------------------------------------------------------------------------

def stage_fullpc(args, cfg: Config) -> dict:
    """C2-PC of the cross-fitted blend (``blend_<tag>.json``) over full windows: candidates =
    window rows (stage windows, primary model, first inst) plus stored-pool rows; b1 score
    from the stored pool, and for PubChem rows outside it the lowest stored PubChem b1 score
    (an upper bound, so the truth's rank is pessimistic); encoder features z-scored over the
    union; ties count against the truth. Also encoder alone over the same union."""
    from casmi.encoder import within_rank_z

    res = json.loads((args.work / f"blend_{args.tag}.json").read_text())
    cf = res["crossfit"]
    half_w = {1: (cf["half1_from_half0"]["variant"], cf["half1_from_half0"]["w"]),
              0: (cf["half0_from_half1"]["variant"], cf["half0_from_half1"]["w"])}
    pools = pd.read_parquet(args.val_dir / "pools" / args.run / "syn_tims__C2-PC.parquet",
                            columns=["molecule_id", "ik14", "score", "is_truth", "tier", "in_np", "is_lib"])
    allsc = pd.read_parquet(args.work / f"pool_scores_{args.run}.parquet")
    allsc = allsc[(allsc["set"] == "SYN-TIMS") & (allsc["cell"] == "C2-PC")].reset_index(drop=True)
    assert (allsc["ik14"].to_numpy() == pools["ik14"].to_numpy()).all()
    files = [p for d in args.windows for p in sorted(Path(d).glob("windows_*.parquet"))]
    win = pd.concat([pd.read_parquet(p, filters=[("set", "==", "SYN-TIMS")]) for p in files], ignore_index=True)
    win = win.drop_duplicates(["molecule_id", "ik14"])
    base = pd.read_parquet(args.val_dir / f"results_v2_{args.run}.parquet")
    mk = base.drop_duplicates(["set", "molecule_id"]).set_index(["set", "molecule_id"])["mkey"].astype(str)
    out = []
    for mid, w in win.groupby("molecule_id", sort=True):
        st = pools["molecule_id"] == mid
        if not st.any():
            continue
        sp = pools[st]
        ss = allsc[st]
        key = mk.get(("SYN-TIMS", mid), "")
        half = int(hashlib.sha1(f"{cfg.seed}|r4half|{key}".encode()).hexdigest(), 16) % 2
        variant, wt = half_w[half]
        comps = variant.split("+")
        u = pd.DataFrame({"ik14": pd.concat([w["ik14"], sp["ik14"]]).drop_duplicates().to_numpy()})
        u = u.merge(sp[["ik14", "score", "is_truth", "tier"]], on="ik14", how="left")
        u = u.merge(w[["ik14", "is_truth"]].rename(columns={"is_truth": "t_w"}), on="ik14", how="left")
        u["truth"] = u["is_truth"].fillna(False).astype(bool) | u["t_w"].fillna(False).astype(bool)
        pc_min = sp.loc[sp["tier"] == "pubchem", "score"].min() if (sp["tier"] == "pubchem").any() else 0.0
        b1 = u["score"].fillna(pc_min).to_numpy(np.float64)
        feat = np.zeros(len(u))
        alone = np.zeros(len(u))
        for c in comps:
            tag, _, kind = c.rpartition(":")
            name = tag.split("@")[0]
            raw_w = w.set_index("ik14")[f"{name}:{kind}"] if f"{name}:{kind}" in w.columns else None
            raw_s = pd.Series(ss[f"{tag}:{kind}"].to_numpy(), index=sp["ik14"].to_numpy())
            v = u["ik14"].map(raw_w) if raw_w is not None else pd.Series(np.nan, index=u.index)
            v = v.fillna(u["ik14"].map(raw_s)).to_numpy(np.float64)
            z = np.nan_to_num(within_rank_z(v, np.zeros(len(v)))[1], nan=-5.0)
            feat += z
            alone += z
        final = b1 + wt * feat
        t = u["truth"].to_numpy()

        def rank(x):
            if not t.any():
                return 0
            best = x[t].max()
            return 1 + int(((x >= best) & ~t).sum())

        out.append({"molecule_id": mid, "half": half, "n_union": len(u), "n_stored": int(st.sum()),
                    "rank_blend_full": rank(final), "rank_enc_full": rank(alone)})
    r = pd.DataFrame(out)
    m_b = _metrics(r["rank_blend_full"].to_numpy())
    m_e = _metrics(r["rank_enc_full"].to_numpy())
    stored = pd.read_parquet(args.val_dir / f"results_v2_{args.tag}.parquet")
    stored = stored[(stored["cell"] == "C2-PC") & stored["molecule_id"].isin(set(r["molecule_id"]))]
    rep = {"tag": args.tag, "n": int(len(r)), "median_union": float(r["n_union"].median()) if len(r) else None,
           "blend_full_window": m_b, "encoder_alone_full_window": m_e,
           "blend_stored_pool_same_molecules": round(float(stored["rr"].mean()), 4) if len(stored) else None}
    (args.work / f"fullpc_{args.tag}.json").write_text(json.dumps(rep, indent=1))
    r.to_parquet(args.work / f"fullpc_{args.tag}.parquet", index=False)
    log.info("C2-PC full windows (%d molecules): blend %s, encoder alone %s, stored-pool blend %s", len(r),
             m_b, m_e, rep["blend_stored_pool_same_molecules"])
    return rep


# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    global log
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=("keys", "encode", "packs", "pools", "blend", "windows", "cache", "cache-pools",
                                      "fullpc"))
    p.add_argument("--model", action="append", default=[], metavar="NAME=PATH")
    p.add_argument("--inst", action="append", default=None, help="measured | qtof | orbitrap | other | tta")
    p.add_argument("--panel", default="fast", choices=("fast", "full"))
    p.add_argument("--bundle", type=Path, default=paths.PROCESSED / "encoder" / "bundle_v3")
    p.add_argument("--np-fp", type=Path, default=paths.PROCESSED / "db" / "np" / "np_fp.npy")
    p.add_argument("--np-dir", default=str(paths.PROCESSED / "db" / "np"))
    p.add_argument("--pubchem-dir", default=str(paths.PROCESSED / "db" / "pubchem"))
    p.add_argument("--holdout", type=Path, default=paths.SPLITS / "holdout_v2.csv")
    p.add_argument("--truth-keys", type=Path, default=None,
                   help="windows: truth keys per molecule (stage keys; default <work>/truth_keys_v2.parquet)")
    p.add_argument("--val-dir", type=Path, default=paths.PROCESSED / "validation")
    p.add_argument("--work", type=Path, default=paths.PROCESSED / "encoder" / "eval")
    p.add_argument("--run", default="b1_library_prior", help="pools/blend: stored pools of this evaluate.py tag")
    p.add_argument("--score", action="append", default=[],
                   help="blend: encoder feature NAME@INST[:con|fpcos|bern][+...] (z-scored per pool; summed)")
    p.add_argument("--tag", default=None, help="blend: results_v2 tag (default <run>_enc)")
    p.add_argument("--primary", action="append", default=[],
                   help="windows: models whose per-row scores are written; cache: the one that fills enc_*")
    p.add_argument("--primary-hint", default="", help="cache: log metrics of columns starting with this")
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--n-shards", type=int, default=1)
    p.add_argument("--block", type=int, default=8, help="windows: molecules per mass block (shards interleave blocks)")
    p.add_argument("--max-mol", type=int, default=0)
    p.add_argument("--budget-min", type=float, default=0.0)
    p.add_argument("--device", default="cpu")
    p.add_argument("--out", default=None, help="windows: output directory")
    p.add_argument("--windows", nargs="+", default=[], help="cache: window output directories")
    p.add_argument("--cache-dir", default=None, help="cache: where scores_<cell>.parquet go (default PROCESSED/encoder)")
    p.add_argument("--keep-pubchem", type=int, default=0,
                   help="cache: C1 and C3h files keep PubChem-only rows down to this window rank (0 = all)")
    p.add_argument("--merge-enc", action="store_true",
                   help="cache: also merge the shard encodings into <work>/enc_<model>@<inst>_<panel>.npz (all shards present)")
    p.add_argument("--n-jobs", type=int, default=2)
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args(argv)
    args.inst = args.inst or ["tta"]
    log = get_logger(f"eval_encoder_{args.stage}")
    log_run(log, args)
    args.work.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    if args.stage == "keys":
        tk = build_truth_keys(args.val_dir)
        tk.to_parquet(args.work / "truth_keys_v2.parquet", index=False)
        log.info("truth keys: %d molecules -> %s", len(tk), args.work / "truth_keys_v2.parquet")
    elif args.stage == "encode":
        attrs = _attrs(args.holdout)
        for name, path in _models(args.model).items():
            for inst in args.inst:
                get_encodings(args.work, name, path, inst, args.panel, args.bundle, attrs, cfg, args.threads)
    elif args.stage == "packs":
        stage_packs(args, cfg)
    elif args.stage == "pools":
        stage_pools(args, cfg)
    elif args.stage == "blend":
        stage_blend(args, cfg)
    elif args.stage == "windows":
        if not args.out or not args.primary:
            raise SystemExit("windows needs --out and --primary")
        stage_windows(args, cfg)
    elif args.stage == "cache":
        stage_cache(args, cfg)
    elif args.stage == "fullpc":
        stage_fullpc(args, cfg)
    elif args.stage == "cache-pools":
        stage_cache_pools(args, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
