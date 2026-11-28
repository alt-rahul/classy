"""Build and evaluate the class 3 virtual-analog (VA) tier (ROADMAP R13; casmi.va).

Stages::

    # 1. local: seeds, train keys and holdout keys for the Kaggle jobs (data/processed/va_inputs)
    python scripts/build_va.py inputs

    # 2. Kaggle CPU kernels (scripts/kaggle_job.py), one per seed shard (seed_id % n_shards):
    python scripts/build_va.py build --inputs $DS_CASMI_VA_INPUTS --pubchem-dir $DS_CASMI_DB_PUBCHEM \\
        --shard 0 --n-shards 4 --out $WORK/va_part --n-jobs 4 --budget-h 10.5

    # 3. merge the shard outputs into data/processed/db/va (Kaggle kernel or local)
    python scripts/build_va.py merge --parts P0 P1 P2 P3 --inputs DIR --out data/processed/db/va

    # 4. reach of VA (+ GEN) on the C3h / C3e holdout cells
    python scripts/build_va.py reach --cells C3h,C3e [--gen] [--panel fast|full] [--max-mol N]

    # local end-to-end dry run on a seed sample (all stages, small)
    python scripts/build_va.py dryrun --n-seeds 1500

    # push the 4 build kernels and the merge kernel (wraps scripts/kaggle_job.py)
    python scripts/build_va.py jobs --n-shards 4 [--merge]

Outputs: ``data/processed/db/va/mass_XXXX.parquet`` + ``seeds.parquet`` + ``_index.json``
(dataset ``casmi-db-va``), ``data/processed/validation/va_holdout_hits.parquet`` (seeds that
produce holdout structures, for the C3h / C3e masks), ``data/processed/validation/
va_reach_<tag>.parquet`` and ``va_reach_<tag>.json``.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from casmi import paths, va  # noqa: E402
from casmi.config import Config, load_config  # noqa: E402

log = logging.getLogger("build_va")
INPUTS = paths.PROCESSED / "va_inputs"
HITS = paths.PROCESSED / "validation" / "va_holdout_hits.parquet"
SCRIPTS = Path(__file__).resolve().parent


def _sha256(p: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with p.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def _git() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short=12", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.strip() or "unknown"
    except OSError:
        return "unknown"


# --------------------------------------------------------------------------------------
# inputs
# --------------------------------------------------------------------------------------

def stage_inputs(args: argparse.Namespace, cfg: Config) -> dict:
    from casmi import db as cdb
    from casmi.splits import load_holdout_v2
    from casmi.validation import skeleton_key, validation_dir

    out = paths.ensure_dir(args.out or INPUTS)
    t0 = time.time()
    np_path = cdb.np_dir() / "np.parquet"
    np_df = pd.read_parquet(np_path, columns=["ik14", "smiles", "formula", "mono_mass",
                                              "coconut_np_likeness", "pubmed_count", "sid_count"])
    st = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet",
                         columns=["ik14", "smiles", "formula", "mono_mass", "libs", "n_spectra",
                                  "rdkit_ok", "np_score", "pmid_count"])
    seeds = va.seed_table(np_df, st, cfg, all_train=bool(getattr(args, "all_train", False)))
    if args.max_seeds:
        seeds = seeds[seeds["seed_id"] < args.max_seeds].reset_index(drop=True)
    pq.write_table(pa.Table.from_pandas(seeds, preserve_index=False), out / "seeds.parquet",
                   compression="zstd")
    pq.write_table(pa.table({"ik14": pa.array(sorted(st["ik14"].astype(str).unique()))}),
                   out / "train_ik14.parquet", compression="zstd")
    ho = load_holdout_v2()
    rows = [(str(a), str(b)) for a, b in zip(ho["ik14"], ho["mkey"])]
    tk_p = validation_dir() / "truth_keys.parquet"
    if tk_p.exists():
        tk = pd.read_parquet(tk_p)
        for mk, v in zip(tk["mkey"], tk["db_ik14"]):
            for k in (str(v).split(";") if isinstance(v, str) and v else []):
                rows.append((k, str(mk)))
    hik = pd.DataFrame(rows, columns=["ik14", "mkey"]).drop_duplicates("ik14", keep="first")
    hik = hik.sort_values("ik14", kind="mergesort").reset_index(drop=True)
    hik.to_parquet(out / "holdout_ik14.parquet", index=False)
    smi = dict(zip(st["ik14"].astype(str), st["smiles"]))
    prim = ho[ho["primary"].astype(bool)] if "primary" in ho.columns else ho
    prim = prim.drop_duplicates("mkey")
    hm = pd.DataFrame({"mkey": prim["mkey"].astype(str).to_numpy(), "ik14": prim["ik14"].astype(str).to_numpy(),
                       "formula": prim["formula"].astype(str).to_numpy()})
    hm["smiles"] = [smi.get(k) for k in hm["ik14"]]
    hm["skeleton"] = [skeleton_key(s) if isinstance(s, str) else None for s in hm["smiles"]]
    hm = hm.sort_values("mkey", kind="mergesort").reset_index(drop=True)
    hm.to_parquet(out / "holdout_mols.parquet", index=False)
    info = {"built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git": _git(),
            "np_parquet_sha256": _sha256(np_path), "n_seeds": int(len(seeds)),
            "n_seeds_np": int((seeds["source"] == "np").sum()),
            "n_seeds_train": int((seeds["source"] == "train").sum()),
            "n_seeds_train_x": int((seeds["source"] == "train_x").sum()),
            "n_rules": len(va.va_rules()), "n_base_rules": va.n_base_rules(),
            "n_seeds_with_spectra": int((seeds["n_spectra"] > 0).sum()),
            "n_train_ik14": int(st["ik14"].nunique()), "n_holdout_ik14": int(len(hik)),
            "n_holdout_mols": int(len(hm)), "n_holdout_skeletons": int(hm["skeleton"].notna().sum()),
            "exclude_libs": list(cfg.va_exclude_libs), "seconds": round(time.time() - t0, 1)}
    (out / "inputs_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("inputs: %s", info)
    return info


# --------------------------------------------------------------------------------------
# build (one seed shard)
# --------------------------------------------------------------------------------------

def known_key_files(inputs: Path, pubchem_dir: Path | None, key_dir: Path,
                    seeds: pd.DataFrame) -> dict[str, Path]:
    key_dir = paths.ensure_dir(key_dir)
    files = {}
    t0 = time.time()
    if pubchem_dir is not None:
        shards = sorted(Path(pubchem_dir).rglob("mass_*.parquet"))
        if not shards:
            raise FileNotFoundError(f"no PubChem shards under {pubchem_dir}")
        k = va.keys_from_parquet(shards)
        np.save(key_dir / "pubchem.npy", k)
        files["pubchem"] = key_dir / "pubchem.npy"
        log.info("PubChem keys: %d from %d shards in %.0f s", len(k), len(shards), time.time() - t0)
        del k
    npk = va.sorted_keys(va.ik14_keys(pa.array(seeds.loc[seeds["source"] == "np", "ik14"].astype(str).tolist())))
    np.save(key_dir / "np.npy", npk)
    files["np"] = key_dir / "np.npy"
    trk = va.keys_from_parquet([inputs / "train_ik14.parquet"])
    np.save(key_dir / "train.npy", trk)
    files["train"] = key_dir / "train.npy"
    log.info("known keys: np %d, train %d", len(npk), len(trk))
    return files


def stage_build(args: argparse.Namespace, cfg: Config) -> dict:
    inputs = Path(args.inputs or INPUTS)
    t0 = time.time()
    seeds = pd.read_parquet(inputs / "seeds.parquet", columns=["seed_id", "ik14", "smiles", "source", "pri"])
    key_dir = Path(args.key_dir) if args.key_dir else Path(os.environ.get("TMPDIR", "/tmp")) / "va_keys"
    kf = known_key_files(inputs, Path(args.pubchem_dir) if args.pubchem_dir else None, key_dir, seeds)
    hold = va.holdout_lookup(pd.read_parquet(inputs / "holdout_ik14.parquet"),
                             pd.read_parquet(inputs / "holdout_mols.parquet"))
    sel = seeds[(seeds["seed_id"].to_numpy() % args.n_shards) == args.shard]
    if args.sample:
        rng = np.random.default_rng(cfg.seed + args.shard)
        sel = sel.iloc[np.sort(rng.choice(len(sel), min(args.sample, len(sel)), replace=False))]
    if args.max_seeds:
        sel = sel.iloc[:args.max_seeds]
    sel = sel.reset_index(drop=True)
    t_keys = time.time() - t0
    log.info("shard %d/%d: %d seeds (keys %.0f s)", args.shard, args.n_shards, len(sel), t_keys)
    info = va.build_products(sel, kf, hold, args.out, cfg, n_jobs=va.worker_count(args.n_jobs),
                             chunk=args.chunk, budget_s=args.budget_h * 3600 if args.budget_h else None)
    info.update({"shard": args.shard, "n_shards": args.n_shards, "keys_seconds": round(t_keys, 1),
                 "total_seconds": round(time.time() - t0, 1), "git": _git(),
                 "n_known": {k: int(np.load(v, mmap_mode="r").shape[0]) for k, v in kf.items()}})
    out = Path(args.out)
    (out / "build_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("shard %d done: %d seeds, %d products, %d unique novel, %d holdout hits, %.0f s",
             args.shard, info["n_seeds_done"], info["n_products"], info["n_unique_novel"],
             info["n_hits"], info["total_seconds"])
    if not args.keep_keys:
        shutil.rmtree(key_dir, ignore_errors=True)
    return info


# --------------------------------------------------------------------------------------
# merge
# --------------------------------------------------------------------------------------

def _part_dirs(specs: list[str]) -> list[Path]:
    out = []
    for s in specs:
        p = Path(s)
        hits = sorted({q.parent for q in p.rglob("build_info.json")}) if p.is_dir() else []
        if not hits:
            raise FileNotFoundError(f"no build_info.json under {p}")
        out.extend(hits)
    return sorted(dict.fromkeys(out))


def stage_merge(args: argparse.Namespace, cfg: Config) -> dict:
    t0 = time.time()
    parts = _part_dirs(args.parts)
    out = paths.ensure_dir(args.out or va.va_dir())
    for old in out.glob("mass_*.parquet"):
        old.unlink()
    infos = [json.loads((p / "build_info.json").read_text()) for p in parts]
    filt = None
    inputs = Path(args.inputs or INPUTS)
    rule_ids = {r.id: i for i, r in enumerate(va.va_rules())}
    if args.min_n_seeds > 1 or args.drop_rules or args.drop_sources:
        drop = {rule_ids[r] for r in args.drop_rules}
        src = pd.read_parquet(inputs / "seeds.parquet", columns=["seed_id", "source"])
        bad_seed = np.zeros(int(src["seed_id"].max()) + 1, bool)
        bad_seed[src.loc[src["source"].isin(set(args.drop_sources)), "seed_id"].to_numpy()] = True

        def filt(t: pa.Table) -> np.ndarray:  # noqa: F811
            ok = t.column("n_seeds").to_numpy() >= args.min_n_seeds
            if drop:
                ok &= ~np.isin(t.column("rule").to_numpy(), list(drop))
            if args.drop_sources:  # provenance is the preferred seed: dropped only if no other source made it
                ok &= ~bad_seed[t.column("seed_id").to_numpy()]
            return ok
    res = va.merge_parts(parts, out, row_filter=filt)
    shutil.copyfile(inputs / "seeds.parquet", out / "seeds.parquet")
    hit_tabs = [pq.read_table(p / "holdout_hits.parquet") for p in parts if (p / "holdout_hits.parquet").exists()]
    hits_out = Path(args.hits_out) if args.hits_out else (out.parent / "va_holdout_hits.parquet")
    if hit_tabs:
        ht = pa.concat_tables(hit_tabs).to_pandas()
        ht = ht.sort_values(["mkey", "ik14", "seed_id", "rule"], kind="mergesort").reset_index(drop=True)
        paths.ensure_dir(hits_out.parent)
        ht.to_parquet(hits_out, index=False)
    names = [r.id for r in va.va_rules()]
    stats = {}
    for k in ("n_raw", "n_products", "n_np", "n_pubchem", "n_train", "n_novel"):
        stats[k] = [int(sum(i["rule_stats"][k][j] for i in infos)) for j in range(len(names))]
    n_rows = res["n_rows"]
    ns = []
    for p in sorted(out.glob("mass_*.parquet")):
        ns.append(pq.read_table(p, columns=["n_seeds"]).column("n_seeds").to_numpy())
    ns = np.concatenate(ns) if ns else np.zeros(0, np.int32)
    inp_info = json.loads((inputs / "inputs_info.json").read_text()) if (inputs / "inputs_info.json").exists() else {}
    shards = sorted(out.glob("mass_*.parquet"))
    index = {
        "description": "class 3 virtual-analog tier: novel one-edit products of NP-tier and NP-like "
                       "train structures (casmi.va, ROADMAP R13)",
        "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git": _git(),
        "schema": list(va.VA_COLUMNS), "bin_da": va.SHARD_DA, "sort": ["mono_mass", "ik14"],
        "mass_min": cfg.va_mass_min, "mass_max": cfg.va_mass_max, "n_rows": int(n_rows),
        "n_rows_before_merge": res["n_rows_before_merge"], "total_bytes": res["bytes"],
        "n_shards": len(shards), "shards": {p.name: res["rows_per_bucket"].get(int(p.stem.split("_")[1]), 0)
                                            for p in shards},
        "filter": {"min_n_seeds": args.min_n_seeds, "drop_rules": list(args.drop_rules),
                   "drop_sources": list(args.drop_sources)},
        "n_seeds_hist": {str(k): int(v) for k, v in zip(*np.unique(np.minimum(ns, 10), return_counts=True))},
        "rules": [{"code": i, "id": r.id, "family": r.family, "delta": r.delta_formula}
                  for i, r in enumerate(va.va_rules())],
        "rule_stats": stats,
        "builds": [{k: i.get(k) for k in ("shard", "n_shards", "n_seeds_input", "n_seeds_done", "n_seeds_failed",
                                          "n_seeds_cut", "n_products", "n_unique_novel", "n_hits", "wall_seconds",
                                          "worker_seconds", "total_seconds", "budget_stopped", "n_jobs", "git")}
                   for i in infos],
        "inputs": inp_info, "merge_seconds": round(time.time() - t0, 1),
    }
    (out / "_index.json").write_text(json.dumps(index, indent=1) + "\n")
    log.info("merge: %d rows (%d before), %.2f GB in %d shards, %.0f s", n_rows, res["n_rows_before_merge"],
             res["bytes"] / 1e9, len(shards), time.time() - t0)
    return index


# --------------------------------------------------------------------------------------
# reach
# --------------------------------------------------------------------------------------

def _analog_seeds(files: list[Path], keep: set[str]) -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = {}
    for f in files:
        if not f.exists():
            log.warning("analog hits %s missing", f)
            continue
        h = pd.read_parquet(f, columns=["molecule_id", "hit_rank", "ik14", "smiles"])
        h = h[h["molecule_id"].astype(str).isin(keep)]
        h = h.sort_values(["molecule_id", "hit_rank"], kind="mergesort")
        for mid, g in h.groupby("molecule_id", sort=True):
            out[str(mid)] = list(zip(g["ik14"].astype(str), g["smiles"].astype(str)))
    return out


# Codes of va_rules() that cover the 45 public derive.py transforms (docs/R13_VA.md): the
# public-recipe reach is measured on hits made by these rules from COCONUT / LOTUS / train seeds.
PUBLIC_EQUIV = (
    "hydroxylation_arom", "hydroxylation_aliph", "x_hydroxylation_CH2CH3_ext", "x_hydroxylation_CH_ext",
    "O_methylation", "x_O_methylation_ext", "N_methylation", "x_N_methylation_ext", "C_methylation",
    "x_methoxylation_arom", "O_acetylation", "x_O_acetylation_ext", "N_acetylation", "x_N_acetylation_ext",
    "malonylation", "x_malonylation_ext", "O_hexosylation", "x_O_hexosylation_ext", "O_pentosylation",
    "x_O_pentosylation_ext", "O_deoxyhexosylation", "x_O_deoxyhexosylation_ext", "O_glucuronidation",
    "x_O_glucuronidation_ext", "C_hexosylation", "sulfation", "x_sulfation_ext", "C_prenylation",
    "O_prenylation", "x_O_prenylation_aliph", "x_O_ethylation", "hydrogenation_CC", "hydrogenation_CO",
    "x_hydrogenation_CO_ext", "dehydrogenation_CC", "x_dehydrogenation_CC_ext", "dehydrogenation_CO",
    "x_dehydrogenation_CO_ext", "carboxylation", "x_CH3_to_COOH", "x_amination_arom", "x_chlorination_arom",
    "coumaroylation", "x_coumaroylation_ext", "x_feruloylation", "caffeoylation", "x_caffeoylation_ext",
    "x_galloylation", "benzoylation", "x_benzoylation_ext", "O_demethylation", "N_demethylation",
    "dehydroxylation", "x_dehydroxylation_ext", "deacetylation", "dehexosylation", "depentosylation",
    "dedeoxyhexosylation", "demalonylation", "desulfation", "deprenylation", "decarboxylation",
    "x_demethoxylation_arom",
)


def _hit_variants(hits: pd.DataFrame, seeds_p: Path) -> dict[str, pd.DataFrame]:
    """Hit tables of the reach variants: all; no train_x seeds; base rules (generate.RULES)
    only; the public recipe (PUBLIC_EQUIV rules on train + COCONUT + LOTUS seeds)."""
    from casmi import db as cdb

    rid = {r.id: i for i, r in enumerate(va.va_rules())}
    pub = {rid[x] for x in PUBLIC_EQUIV}
    nb = va.n_base_rules()
    sd = pd.read_parquet(seeds_p, columns=["seed_id", "source", "np_row"])
    src = dict(zip(sd["seed_id"].astype(int), sd["source"].astype(str)))
    npt = pd.read_parquet(cdb.np_dir() / "np.parquet", columns=["in_coconut", "in_lotus"])
    col_lotus = (npt["in_coconut"].fillna(False).astype(bool) | npt["in_lotus"].fillna(False).astype(bool)).to_numpy()
    pub_seed = {int(a) for a, s_, r in zip(sd["seed_id"], sd["source"], sd["np_row"])
                if s_ != "np" or (0 <= int(r) < len(col_lotus) and col_lotus[int(r)])}
    rules = [set(map(int, str(x).split(";"))) if isinstance(x, str) and x else {int(y)}
             for x, y in zip(hits.get("rules", pd.Series([None] * len(hits))), hits["rule"])]
    sid = hits["seed_id"].astype(int).to_numpy()
    def m(v: list) -> np.ndarray:
        return np.asarray(v, dtype=bool).reshape(len(hits))

    out = {"all": hits,
           "no_train_x": hits[m([src.get(int(x)) != "train_x" for x in sid])],
           "base_rules": hits[m([min(r) < nb for r in rules])],
           "public_recipe": hits[m([bool(r & pub) and int(x) in pub_seed for r, x in zip(rules, sid)])],
           "public_rules_our_seeds": hits[m([bool(r & pub) for r in rules])]}
    return {k: v.reset_index(drop=True) for k, v in out.items()}


def stage_reach(args: argparse.Namespace, cfg: Config) -> dict:
    from casmi import validation as V
    from casmi.io import mass_tables
    from casmi.splits import load_holdout_v2

    t0 = time.time()
    val_dir = V.validation_dir()
    hits_p = Path(args.hits) if args.hits else HITS
    seeds_p = Path(args.seeds) if args.seeds else (Path(args.va_dir or va.va_dir()) / "seeds.parquet")
    hits = pd.read_parquet(hits_p)
    seeds = pd.read_parquet(seeds_p, columns=["seed_id", "ik14", "pri", "source"])
    ho2 = load_holdout_v2()
    attrs = V.v2_attributes(ho2)
    tier = va.VATier(args.va_dir) if args.va_dir or va.va_dir().is_dir() else None
    sets = [s.strip() for s in args.sets.split(",") if s.strip()]
    cells = [c.strip() for c in args.cells.split(",") if c.strip()]
    tabs, summary = [], {"cells": {}, "hits_file": str(hits_p), "n_hits": int(len(hits)),
                         "gen": bool(args.gen), "panel": args.panel}
    variants = _hit_variants(hits, seeds_p) if args.variants else {"all": hits}
    gen_tab = pd.read_parquet(args.gen_table) if args.gen_table else None
    for s in sets:
        qy, t = V.load_queries(s, val_dir)
        if args.max_mol:
            t = t.sort_values("molecule_id", kind="mergesort").iloc[:args.max_mol]
        mt = mass_tables(qy[qy["molecule_id"].isin(set(t["molecule_id"]))], cfg)[0]
        qmass = dict(zip(mt["molecule_id"].astype(str), mt["M"].astype(float)))
        masks = {c: V.cell_mask(t, attrs, c, args.panel) for c in cells}
        used = t[np.logical_or.reduce(list(masks.values()))].reset_index(drop=True)
        if not len(used):
            continue
        keys = V.truth_keys(used, cfg, n_jobs=1, cache_path=val_dir / "truth_keys.parquet")
        near = V.c3h_neighbours(used, cfg, n_jobs=1, cache_path=val_dir / "c3h_neighbours.parquet") \
            if "C3h" in cells else None
        gen_seeds = None
        if args.gen and gen_tab is None:
            files = [Path(f) for f in args.analog_hits] if args.analog_hits else \
                [paths.PROCESSED / "analogs" / f"hits_v1_{V.set_slug(s)}_C2.parquet"]
            gen_seeds = _analog_seeds(files, set(used["molecule_id"].astype(str)))
        win = None
        if tier is not None and tier.available():
            win = dict(zip(used["molecule_id"].astype(str),
                           va.window_counts(tier, used["mono_mass"].to_numpy(np.float64), cfg)))
        for c in cells:
            tc = t[masks[c]].reset_index(drop=True)
            if not len(tc):
                continue
            excl = V.exclusions_v2(tc, c, keys, near if c == "C3h" else None)
            ex = {m: e.db_ik14 | e.group for m, e in excl.items()}
            tk = {m: e.truth for m, e in excl.items()}
            gs = None
            if gen_seeds is not None:
                gs = {m: gen_seeds.get(m, []) for m in tc["molecule_id"].astype(str)}
            tab = va.reach_table(tc, ex, variants["all"], seeds, gen_seeds=gs, truth_ik14=tk, cfg=cfg,
                                 n_jobs=va.worker_count(args.n_jobs) if args.n_jobs != 1 else 1,
                                 query_mass=None if args.oracle_formula else qmass)
            for vname, vh in variants.items():
                if vname == "all":
                    continue
                vt = va.reach_table(tc, ex, vh, seeds, truth_ik14=tk, cfg=cfg)
                tab[f"va_reach_{vname}"] = vt["va_reach"].to_numpy()
            if gen_tab is not None:
                g = gen_tab[gen_tab["cell"] == c].set_index("molecule_id")
                for col in ("gen_reach", "gen_n_products", "gen_n_seeds", "gen_edits"):
                    tab[col] = g.reindex(tab["molecule_id"])[col].to_numpy() if col in g else tab[col]
                tab["gen_reach"] = tab["gen_reach"].fillna(False).astype(bool)
                tab["reach"] = tab["va_reach"] | tab["gen_reach"]
            tab["query_mass"] = [qmass.get(m, np.nan) for m in tab["molecule_id"]]
            tab.insert(0, "cell", c)
            tab.insert(1, "set", s)
            tab["mkey"] = tc["mkey"].astype(str).to_numpy()
            tab["n_excluded"] = [len(ex[m]) for m in tab["molecule_id"]]
            if gen_seeds is not None:
                tab["n_analog_hits"] = [len(gen_seeds.get(m, [])) for m in tab["molecule_id"]]
            if win is not None:
                tab["va_window"] = [int(win.get(m, 0)) for m in tab["molecule_id"]]
            tabs.append(tab)
            log.info("reach %s %s: %s", s, c, va.summarize_reach(tab))
    tab = pd.concat(tabs, ignore_index=True) if tabs else pd.DataFrame()
    for c in cells:
        sub = tab[tab["cell"] == c] if len(tab) else tab
        summary["cells"][c] = va.summarize_reach(sub)
        summary["cells"][c]["by_set"] = {s: va.summarize_reach(sub[sub["set"] == s]) for s in sets} if len(sub) else {}
    summary["seconds"] = round(time.time() - t0, 1)
    if tier is not None and tier.available():
        summary["tier_rows"] = tier.index().get("n_rows")
    tag = args.tag
    out_p = val_dir / f"va_reach_{tag}.parquet"
    if len(tab):
        tab.to_parquet(out_p, index=False)
    (val_dir / f"va_reach_{tag}.json").write_text(json.dumps(summary, indent=1) + "\n")
    log.info("reach summary (%s): %s", tag, json.dumps(summary["cells"]))
    return summary


# --------------------------------------------------------------------------------------
# valpack (local), windows (Kaggle): scored candidate windows of the validation molecules
# --------------------------------------------------------------------------------------

VALPACK = paths.PROCESSED / "va" / "valpack"
N_ANALOGS = 20
WIN_COLUMNS_DB = ("ik14", "smiles", "formula", "mono_mass", "ppm_err", "tier", "in_np", "in_pubchem",
                  "np_row", "pmid_count", "pubmed_count", "sid_count", "n_cids", "synonym_count",
                  "n_vendors", "coconut_np_likeness")


def stage_valpack(args: argparse.Namespace, cfg: Config) -> dict:
    """Molecules, queries and analog lists for the windows kernels (dataset casmi-va-val).
    scope "all" (tiers np, pubchem, va): the fast-panel NP-TIMS + NP-OTHER molecules;
    scope "va" (tier va only): the other NP-OTHER molecules and the fast SYN-TIMS ones."""
    from casmi import validation as V
    from casmi.splits import load_holdout_v2

    out = paths.ensure_dir(args.out or VALPACK)
    attrs = V.v2_attributes(load_holdout_v2())
    tk = pd.read_parquet(V.validation_dir() / "truth_keys.parquet")
    tk = dict(zip(tk["mkey"].astype(str), tk["db_ik14"].fillna("").astype(str)))
    mols, info = [], {}
    for s in ("NP-TIMS", "NP-OTHER", "SYN-TIMS"):
        q, t = V.load_queries(s)
        a = attrs.reindex(t["mkey"].astype(str))
        fast = a["fast"].fillna(False).astype(bool).to_numpy()
        if s == "SYN-TIMS":
            keep = fast
        else:
            keep = np.ones(len(t), bool)
        t = t[keep].copy()
        t["fast"] = fast[keep]
        t["scope"] = np.where(t["fast"] & (s != "SYN-TIMS"), "all", "va")
        t["truth_ik14"] = [";".join(sorted(set(str(g).split(";")) | set(x for x in tk.get(str(m), "").split(";") if x)))
                           for g, m in zip(t["ik14_group"], t["mkey"])]
        cols = ["molecule_id", "set", "fold", "mkey", "ik14", "ik14_group", "truth_ik14", "smiles", "formula",
                "mono_mass", "fast", "scope", "pubmed_count", "in_np", "in_pubchem"]
        mols.append(t[cols])
        slug = V.set_slug(s)
        q[q["molecule_id"].isin(set(t["molecule_id"]))].to_parquet(out / f"queries_{slug}.parquet", index=False)
        hf = paths.PROCESSED / "analogs" / f"hits_v1_{slug}_C2.parquet"
        if hf.exists():
            h = pd.read_parquet(hf, columns=["molecule_id", "hit_rank", "ik14", "smiles", "sim", "n_matched"])
            h = h[h["molecule_id"].isin(set(t["molecule_id"])) & (h["hit_rank"] <= N_ANALOGS)]
            h.sort_values(["molecule_id", "hit_rank"], kind="mergesort").to_parquet(out / f"analogs_{slug}.parquet",
                                                                                   index=False)
        info[s] = {"n": int(len(t)), "all": int((t["scope"] == "all").sum())}
    m = pd.concat(mols, ignore_index=True)
    m.to_parquet(out / "molecules.parquet", index=False)
    (out / "valpack_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("valpack: %s", info)
    return info


def _shortlist(df: pd.DataFrame, keep: int) -> np.ndarray:
    """Rows of a molecule window that pass the shortlist (union of top lists, chosen without
    looking at the truth; docs/R13_VA.md). Ties broken by enc_con."""
    n = len(df)
    sel = np.zeros(n, bool)
    va_ = (df["tier"].astype(str) == "va").to_numpy()
    db_ = ~va_
    con = df["enc_con"].to_numpy(np.float64)
    con = np.where(np.isfinite(con), con, -1e9)

    def top(score: np.ndarray, mask: np.ndarray, k: int) -> None:
        idx = np.flatnonzero(mask & np.isfinite(score))
        if len(idx):
            o = np.lexsort((-con[idx], -score[idx]))
            sel[idx[o[:k]]] = True

    for c, k in (("enc_con", keep), ("enc_fpcos", keep), ("enc_bern", keep * 2 // 3)):
        sc = df[c].to_numpy(np.float64)
        top(sc, np.ones(n, bool), k)
        top(sc, va_, keep * 2 // 3)
    top(pd.to_numeric(df["va_n_seeds"], errors="coerce").to_numpy(np.float64), va_, keep)
    top(pd.to_numeric(df["pmid_count"], errors="coerce").to_numpy(np.float64), db_, 50)
    return sel


def stage_windows(args: argparse.Namespace, cfg: Config) -> dict:
    """Scored candidate windows (Kaggle CPU kernel; module docstring of docs/R13_VA.md):
    per validation molecule, every candidate within cfg.mass_tol_ppm of the query mass M
    (tiers by scope), plus truth structures that an allowed seed makes (hit table), with
    encoder scores (con, fpcos, bern), Tanimoto to the truth and to the top analogs, then a
    shortlist. Writes windows_<shard>.parquet and windows_mols_<shard>.parquet."""
    from casmi import chem, db as cdb, encoder as enc
    from casmi.io import mass_tables
    from casmi.validation import set_slug

    t0 = time.time()
    vp = Path(args.valpack or VALPACK)
    out = paths.ensure_dir(args.out)
    mols = pd.read_parquet(vp / "molecules.parquet")
    mols = mols.sort_values(["set", "molecule_id"], kind="mergesort").reset_index(drop=True)
    mols = mols[(np.arange(len(mols)) % args.n_shards) == args.shard]
    if args.scope:
        mols = mols[mols["scope"].isin(args.scope.split(","))]
    if args.max_mol:
        mols = mols.iloc[:args.max_mol]
    hits = pd.read_parquet(args.hits)
    hits_by_mkey = {k: g for k, g in hits.groupby(hits["mkey"].astype(str))}
    dbh = cdb.CandidateDB(np_path=Path(args.np_dir) / "np.parquet" if args.np_dir else None,
                          pubchem_dir=Path(args.pubchem_dir) if args.pubchem_dir else None, cfg=cfg)
    dbh.va_path = Path(args.va_dir)
    model = enc.EncoderModel.load(args.encoder, "cpu")
    import torch

    torch.set_num_threads(max(1, va.worker_count(args.n_jobs)))
    fp_cache: dict[str, np.ndarray] = {}

    def fps_of(smiles: list[str]) -> tuple[np.ndarray, np.ndarray]:
        todo = sorted({s for s in smiles if s not in fp_cache})
        if todo:
            if len(fp_cache) > 3_000_000:
                fp_cache.clear()
            f, ok = chem.morgan_fps(todo, cfg, n_jobs=va.worker_count(args.n_jobs))
            for s_, row, o in zip(todo, f, ok):
                fp_cache[s_] = row if o else None
        packed = np.zeros((len(smiles), 512), np.uint8)
        ok = np.zeros(len(smiles), bool)
        for i, s_ in enumerate(smiles):
            v = fp_cache.get(s_)
            if v is not None:
                packed[i] = v
                ok[i] = True
        return packed, ok

    parts, mstats = [], []
    n_done = 0
    for set_name, ms in mols.groupby("set", sort=True):
        slug = set_slug(set_name)
        q = pd.read_parquet(vp / f"queries_{slug}.parquet")
        q = q[q["molecule_id"].isin(set(ms["molecule_id"]))].reset_index(drop=True)
        mt = mass_tables(q, cfg)[0]
        M = dict(zip(mt["molecule_id"].astype(str), mt["M"].astype(float)))
        e = model.encode_frame(q, cfg, mt)
        erow = {m: i for i, m in enumerate(e["molecule_id"])}
        an_p = vp / f"analogs_{slug}.parquet"
        an = {k: g for k, g in pd.read_parquet(an_p).groupby("molecule_id")} if an_p.exists() else {}
        ms = ms.assign(M=[M.get(str(m), np.nan) for m in ms["molecule_id"]]).sort_values("M", kind="mergesort")
        for scope, mss in ms.groupby("scope", sort=True):
            tiers = ("np", "pubchem", "va") if scope == "all" else ("va",)
            for a0 in range(0, len(mss), args.batch):
                b = mss.iloc[a0:a0 + args.batch]
                b = b[np.isfinite(b["M"].to_numpy())]
                if not len(b):
                    continue
                r = dbh.lookup_batch(b["M"].to_numpy(np.float64), tol_ppm=cfg.mass_tol_ppm, tiers=tiers,
                                     keys=list(b["molecule_id"].astype(str)))
                for row in b.itertuples(index=False):
                    mid = str(row.molecule_id)
                    w = r[r["query"].astype(str) == mid].reset_index(drop=True)
                    truth = set(str(row.truth_ik14).split(";")) | {str(row.ik14)}
                    h = hits_by_mkey.get(str(row.mkey))
                    hit_seeds: dict[str, list[int]] = {}
                    extra = []
                    if h is not None:
                        for ik, g in h.groupby(h["ik14"].astype(str)):
                            hit_seeds[ik] = sorted(set(int(x) for x in g["seed_id"]))
                            truth.add(ik)
                            if not (w["ik14"].astype(str) == ik).any():
                                extra.append({"ik14": ik, "smiles": str(g["smiles"].iloc[0]), "tier": "va",
                                              "formula": row.formula, "mono_mass": float(row.mono_mass)})
                    if extra:
                        ex = pd.DataFrame(extra)
                        ex["ppm_err"] = (ex["mono_mass"] - row.M) / row.M * 1e6
                        w = pd.concat([w, ex], ignore_index=True)
                    w["from_hit"] = np.r_[np.zeros(len(w) - len(extra), bool), np.ones(len(extra), bool)]
                    if not len(w):
                        mstats.append({"molecule_id": mid, "set": set_name, "scope": scope, "M": row.M, "n_window": 0})
                        continue
                    w["is_truth"] = w["ik14"].astype(str).isin(truth).to_numpy()
                    w["hit_seeds"] = [";".join(map(str, hit_seeds.get(str(k), []))) for k in w["ik14"]]
                    tier = w["tier"].astype(str).to_numpy()
                    packed = np.zeros((len(w), 512), np.uint8)
                    ok = np.zeros(len(w), bool)
                    npr = pd.to_numeric(w.get("np_row"), errors="coerce").fillna(-1).to_numpy(np.int64) \
                        if "np_row" in w else np.full(len(w), -1)
                    has = (npr >= 0) & (tier == "np")
                    if has.any():
                        packed[has] = dbh.np_fingerprints(npr[has])
                        ok[has] = True
                    if (~has).any():
                        f, o = fps_of(w.loc[~has, "smiles"].astype(str).tolist())
                        packed[~has] = f
                        ok[~has] = o
                    i = erow.get(mid)
                    if i is None:
                        continue
                    emb = model.embed_candidates(packed)
                    sc = model.score(e["z"][i], e["proba"][i], packed, cfg, emb)
                    for k_ in ("con", "fpcos", "bern"):
                        v = np.asarray(sc.get(k_, np.full(len(w), np.nan)), np.float64)
                        v[~ok] = np.nan
                        w[f"enc_{k_}"] = v
                    tf, tok = fps_of([str(row.smiles)])
                    w["tan_truth"] = chem.tanimoto(tf[0], packed) if tok[0] else np.nan
                    ag = an.get(mid)
                    if ag is not None and len(ag):
                        af, aok = fps_of(ag["smiles"].astype(str).tolist())
                        T = np.stack([chem.tanimoto(af[j], packed) if aok[j] else np.zeros(len(w), np.float32)
                                      for j in range(len(ag))], axis=1)
                        w["an_tan"] = list(np.round(T * 250).astype(np.uint8))   # Tanimoto = value / 250
                    else:
                        w["an_tan"] = [np.zeros(0, np.uint8)] * len(w)
                    w["fp_ok"] = ok
                    for k_ in ("con", "fpcos", "bern"):
                        v = w[f"enc_{k_}"].to_numpy(np.float64)
                        w[f"enc_{k_}_rank_all"] = pd.Series(-v).rank(method="min").to_numpy()
                        vv = np.where(tier == "va", v, np.nan)
                        w[f"enc_{k_}_rank_va"] = pd.Series(-vv).rank(method="min").to_numpy()
                    narrow = (w["ppm_err"].to_numpy(np.float64) >= -3.0) & (w["ppm_err"].to_numpy(np.float64) <= 4.6)
                    st = {"molecule_id": mid, "set": set_name, "scope": scope, "M": row.M, "n_window": int(len(w)),
                          "truth_ppm": float((row.mono_mass - row.M) / row.M * 1e6)}
                    for tname in ("np", "pubchem", "va"):
                        st[f"n_{tname}"] = int((tier == tname).sum())
                        st[f"n_{tname}_narrow"] = int(((tier == tname) & narrow).sum())
                    st["n_truth_rows"] = int(w["is_truth"].sum())
                    w["in_short"] = _shortlist(w, args.keep)
                    keep = w["in_short"].to_numpy(bool) | w["is_truth"].to_numpy(bool)
                    st["n_truth_short"] = int((w["in_short"] & w["is_truth"]).sum())
                    cols = [c for c in (*WIN_COLUMNS_DB, *va.LOOKUP_COLUMNS) if c in w.columns]
                    sw = w.loc[keep, cols + ["from_hit", "is_truth", "in_short", "hit_seeds", "fp_ok", "enc_con", "enc_fpcos",
                                             "enc_bern", "enc_con_rank_all", "enc_fpcos_rank_all", "enc_bern_rank_all",
                                             "enc_con_rank_va", "enc_fpcos_rank_va", "enc_bern_rank_va",
                                             "tan_truth", "an_tan"]].copy()
                    sw.insert(0, "molecule_id", mid)
                    sw.insert(0, "set", set_name)
                    sw.insert(2, "scope", scope)
                    sw.insert(3, "query_mass", row.M)
                    parts.append(sw)
                    mstats.append(st)
                    n_done += 1
                dbh.release()
                log.info("windows: %d/%d molecules, %d rows kept, fp cache %d, %.0f s", n_done, len(mols),
                         sum(len(x) for x in parts), len(fp_cache), time.time() - t0)
                if args.budget_h and time.time() - t0 > args.budget_h * 3600:
                    break
    W = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    for c in W.columns:
        if W[c].dtype == object and c not in ("an_tan",):
            W[c] = W[c].astype("string")
    tbl = pa.Table.from_pandas(W, preserve_index=False)
    pq.write_table(tbl, out / f"windows_{args.shard}.parquet", compression="zstd")
    pd.DataFrame(mstats).to_parquet(out / f"windows_mols_{args.shard}.parquet", index=False)
    info = {"shard": args.shard, "n_shards": args.n_shards, "n_molecules": n_done, "n_rows": int(len(W)),
            "seconds": round(time.time() - t0, 1)}
    (out / f"windows_info_{args.shard}.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("windows done: %s", info)
    return info


POOL_DIR = paths.PROCESSED / "va"
POOL_CELLS = ("C3h", "C3e", "C2")


def _cell_exclusions(mols: pd.DataFrame, cell: str) -> dict[str, frozenset]:
    """molecule_id -> ik14 removed from every tier and from the seeds in ``cell``: C3e the
    truth keys, C3h also every train / NP / PubChem structure with Tanimoto >= 0.75
    (validation.c3h_neighbours cache), C2 nothing."""
    from casmi import validation as V

    if cell in ("C2", "C2f"):
        return {str(m): frozenset() for m in mols["molecule_id"]}
    near = {}
    if cell == "C3h":
        nb = pd.read_parquet(V.validation_dir() / "c3h_neighbours.parquet")
        for mk, v in zip(nb["mkey"].astype(str), nb["ik14"]):
            if isinstance(v, str) and v:
                near.setdefault(mk, set()).update(v.split(";"))
    out = {}
    for r in mols.itertuples(index=False):
        e = set(str(r.truth_ik14).split(";")) | {str(r.ik14)}
        e |= near.get(str(r.mkey), set())
        out[str(r.molecule_id)] = frozenset(x for x in e if x)
    return out


def _seed_info(seeds_p: Path) -> pd.DataFrame:
    s = pd.read_parquet(seeds_p)
    return s.set_index("seed_id", drop=False)


def cell_pool(W: pd.DataFrame, mols: pd.DataFrame, analogs: pd.DataFrame, seeds: pd.DataFrame,
              hits: pd.DataFrame, rule_rate: np.ndarray, cell: str, cfg: Config) -> pd.DataFrame:
    """Candidate pool of one cell from the scored windows (docs/R13_VA.md): exclusions,
    seed masks, truth rows with the best allowed seed, analog features under the cell's mask."""
    excl = _cell_exclusions(mols, cell)
    tier = W["tier"].astype(str).to_numpy()
    mid = W["molecule_id"].astype(str).to_numpy()
    ik = W["ik14"].astype(str).to_numpy()
    is_va = tier == "va"
    is_truth = W["is_truth"].to_numpy(bool)
    from_hit = W["from_hit"].to_numpy(bool)
    ex_row = np.fromiter((k in excl.get(m, ()) for m, k in zip(mid, ik)), bool, len(W))
    keep = np.ones(len(W), bool)
    if "in_short" in W.columns:                # truth rows outside the truth-blind shortlist: not retrieved
        keep &= W["in_short"].astype("boolean").fillna(True).to_numpy(bool)
    if cell == "C2":
        keep &= is_va                          # VA distractors (and novel truth tautomers) for C1/C2 groups
        keep &= ~from_hit                      # the truth itself is a DB structure in C2
    elif cell == "C2f":
        keep &= ~from_hit                      # full window (all tiers), truth in the DB tiers
        keep &= (W["scope"].astype(str) == "all").to_numpy()
    else:
        keep &= ~(ex_row & ~is_va)             # DB rows: truth keys (+ neighbours)
        tan = W["tan_truth"].to_numpy(np.float64)
        if cell == "C3h":
            keep &= ~((tan >= float(cfg.val_v2_c3h_tanimoto) - 1e-9) & ~is_truth)
        seed_ik = W["va_seed_ik14"].astype("string").fillna("").to_numpy(object)
        nseed = pd.to_numeric(W["va_n_seeds"], errors="coerce").fillna(0).to_numpy(np.int64)
        seed_ex = np.fromiter((k in excl.get(m, ()) for m, k in zip(mid, seed_ik)), bool, len(W))
        keep &= ~(is_va & ~is_truth & seed_ex & (nseed <= 1))
    P = W[keep].copy()
    # truth VA rows: allowed hit seeds, provenance of the preferred one
    sid2ik = dict(zip(seeds["seed_id"].astype(int), seeds["ik14"].astype(str)))
    sid2pri = dict(zip(seeds["seed_id"].astype(int), seeds["pri"].astype(int)))
    hrule = {(int(a), str(b)): int(c) for a, b, c in zip(hits["seed_id"], hits["ik14"], hits["rule"])}
    tv = np.flatnonzero((P["tier"].astype(str) == "va").to_numpy() & P["is_truth"].to_numpy(bool))
    drop = []
    names = [r.id for r in va.va_rules()]
    for j in tv:
        r = P.iloc[j]
        hs = [int(x) for x in str(r["hit_seeds"]).split(";") if x]
        if not hs:          # a truth tautomer in the tier with no hit row: keep its own provenance
            continue
        ok = [x for x in hs if sid2ik.get(x, "") not in excl.get(str(r["molecule_id"]), ())]
        if not ok:
            drop.append(P.index[j])
            continue
        best = min(ok, key=lambda x: (sid2pri.get(x, x), x))
        if bool(r["from_hit"]) or cell not in ("C2", "C2f"):
            sd = seeds.loc[best]
            rl = hrule.get((best, str(r["ik14"])), -1)
            P.loc[P.index[j], ["va_seed_id", "va_rule", "va_n_seeds", "va_n_pairs"]] = [best, rl, len(ok), len(ok)]
            P.loc[P.index[j], "va_rule_name"] = names[rl] if 0 <= rl < len(names) else pd.NA
            P.loc[P.index[j], "va_rule_np_rate"] = float(rule_rate[rl]) if 0 <= rl < len(rule_rate) else np.nan
            P.loc[P.index[j], "va_seed_tier"] = str(sd["source"])
            P.loc[P.index[j], "va_seed_ik14"] = str(sd["ik14"])
            P.loc[P.index[j], "va_seed_np_row"] = int(sd["np_row"])
            P.loc[P.index[j], "va_seed_mass"] = float(sd["mono_mass"])
            P.loc[P.index[j], "va_seed_in_train"] = bool(sd["in_train"])
            P.loc[P.index[j], "va_seed_n_spectra"] = int(sd["n_spectra"])
            P.loc[P.index[j], "va_seed_sid_count"] = int(sd["sid_count"]) if int(sd["sid_count"]) >= 0 else pd.NA
            P.loc[P.index[j], "va_seed_pubmed_count"] = (int(sd["pubmed_count"]) if int(sd["pubmed_count"]) >= 0
                                                         else pd.NA)
            P.loc[P.index[j], "va_seed_np_likeness"] = float(sd["np_likeness"])
    if drop:
        P = P.drop(index=drop)
    # analog features under the cell's mask (an_tan: Tanimoto x 250 to the molecule's top analogs)
    an = {k: g for k, g in analogs.groupby("molecule_id")}
    f_max, f_sum, f_top, s_sim, s_rank, a_best = [], [], [], [], [], []
    for m, arr, sk in zip(P["molecule_id"].astype(str), P["an_tan"], P["va_seed_ik14"].astype("string").fillna("")):
        g = an.get(m)
        if g is None or not len(g):
            f_max.append(np.nan); f_sum.append(np.nan); f_top.append(np.nan); s_sim.append(0.0)
            s_rank.append(np.nan); a_best.append(np.nan)
            continue
        okm = ~g["ik14"].astype(str).isin(excl.get(m, ())).to_numpy()
        sim = g["sim"].to_numpy(np.float64)
        T = np.asarray(arr, np.float64)[:len(g)] / 250.0 if arr is not None and len(arr) else np.zeros(len(g))
        if len(T) < len(g):
            T = np.r_[T, np.zeros(len(g) - len(T))]
        w = (sim ** 3) * okm
        f_max.append(float((w * T).max()) if okm.any() else 0.0)
        f_sum.append(float((w * T).sum()))
        f_top.append(float(T[np.flatnonzero(okm)[0]]) if okm.any() else 0.0)
        a_best.append(float(sim[okm].max()) if okm.any() else 0.0)
        hit = np.flatnonzero(okm & (g["ik14"].astype(str).to_numpy() == str(sk)))
        s_sim.append(float(sim[hit].max()) if len(hit) else 0.0)
        s_rank.append(float(g["hit_rank"].to_numpy()[hit].min()) if len(hit) else np.nan)
    P["an_tan_max"] = f_max
    P["an_tan_sum"] = f_sum
    P["an_tan_top1"] = f_top
    P["an_best_sim"] = a_best
    P["va_seed_sim"] = np.where(P["tier"].astype(str) == "va", s_sim, np.nan)
    P["va_seed_hit_rank"] = np.where(P["tier"].astype(str) == "va", s_rank, np.nan)
    P = P.drop(columns=["an_tan", "hit_seeds"])
    P.insert(1, "cell", cell)
    return P.reset_index(drop=True)


def add_gen_rows(P: pd.DataFrame, G: pd.DataFrame) -> pd.DataFrame:
    """Append GEN candidates of the pool's molecules: a product already in the pool marks that
    row (``in_gen``, ``gen_n_edits``, ``gen_seed_sim``); the others become tier "gen" rows."""
    G = G[G["molecule_id"].isin(set(P["molecule_id"]))].copy()
    G = G.sort_values(["molecule_id", "n_edits", "seed_rank", "ik14"], kind="mergesort")
    G = G.drop_duplicates(["molecule_id", "ik14"], keep="first")
    key = P["molecule_id"].astype(str) + "|" + P["ik14"].astype(str)
    gk = G["molecule_id"].astype(str) + "|" + G["ik14"].astype(str)
    gi = dict(zip(gk, range(len(G))))
    idx = np.array([gi.get(k, -1) for k in key])
    hit = idx >= 0
    P["in_gen"] = hit
    for c_src, c_dst in (("n_edits", "gen_n_edits"), ("gen_seed_sim", "gen_seed_sim"), ("n_paths", "gen_n_paths"),
                         ("gen_seed_hit_rank", "gen_seed_hit_rank")):
        v = np.full(len(P), np.nan)
        v[hit] = G[c_src].to_numpy(np.float64)[idx[hit]]
        P[c_dst] = v
    new = G[~gk.isin(set(key))].copy()
    if len(new):
        add = pd.DataFrame({"set": new["set"].to_numpy(), "cell": new["cell"].to_numpy(),
                            "molecule_id": new["molecule_id"].to_numpy(), "ik14": new["ik14"].to_numpy(),
                            "smiles": new["smiles"].to_numpy(), "formula": new["formula"].to_numpy(),
                            "mono_mass": new["mono_mass"].to_numpy(), "ppm_err": new["ppm_err"].to_numpy(),
                            "query_mass": new["query_mass"].to_numpy(), "tier": "gen",
                            "is_truth": new["is_truth"].to_numpy(bool), "from_hit": False, "fp_ok": True,
                            "enc_con": new["enc_con"].to_numpy(), "enc_fpcos": new["enc_fpcos"].to_numpy(),
                            "enc_bern": new["enc_bern"].to_numpy(), "tan_truth": new["tan_truth"].to_numpy(),
                            "in_gen": True, "gen_n_edits": new["n_edits"].to_numpy(np.float64),
                            "gen_seed_sim": new["gen_seed_sim"].to_numpy(np.float64),
                            "gen_n_paths": new["n_paths"].to_numpy(np.float64),
                            "gen_seed_hit_rank": new["gen_seed_hit_rank"].to_numpy(np.float64)})
        sc = P[["molecule_id", "scope"]].drop_duplicates("molecule_id")
        add = add.merge(sc, on="molecule_id", how="left")
        P = pd.concat([P, add], ignore_index=True)
    return P


def stage_pools(args: argparse.Namespace, cfg: Config) -> dict:
    """Local: cell pools from the fetched windows outputs (``--parts`` directories) into
    data/processed/va/pools_<cell>.parquet, window statistics into window_stats.parquet."""
    t0 = time.time()
    vp = Path(args.valpack or VALPACK)
    files = sorted(f for d in args.parts for f in Path(d).rglob("windows_[0-9]*.parquet"))
    mfiles = sorted(f for d in args.parts for f in Path(d).rglob("windows_mols_*.parquet"))
    W = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    MS = pd.concat([pd.read_parquet(f) for f in mfiles], ignore_index=True)
    W = W.drop_duplicates(["molecule_id", "ik14"], keep="first").reset_index(drop=True)
    mols = pd.read_parquet(vp / "molecules.parquet")
    analogs = pd.concat([pd.read_parquet(f) for f in sorted(vp.glob("analogs_*.parquet"))], ignore_index=True)
    va_d = Path(args.va_dir) if args.va_dir else va.va_dir()
    seeds = _seed_info(Path(args.seeds) if args.seeds else (INPUTS / "seeds.parquet"))
    hits = pd.read_parquet(Path(args.hits) if args.hits else HITS)
    rule_rate = va.VATier(va_d).rule_np_rate() if (va_d / "_index.json").exists() else np.zeros(0)
    out = paths.ensure_dir(args.out or POOL_DIR)
    info = {"n_window_rows": int(len(W)), "cells": {}}
    MS = MS.merge(mols[["molecule_id", "set", "fold", "mkey", "fast"]], on=["molecule_id", "set"], how="left")
    MS.to_parquet(out / "window_stats.parquet", index=False)
    for cell in args.cells.split(","):
        cell = cell.strip()
        sub = W if cell in ("C2", "C2f") else W[W["set"].astype(str).isin(("NP-TIMS", "NP-OTHER"))]
        P = cell_pool(sub, mols, analogs, seeds, hits, rule_rate, cell, cfg)
        gp = out / f"gen_{cell}.parquet"
        if cell in ("C3h", "C3e", "C2f") and gp.exists():   # GEN rows (stage gen) as tier "gen"
            P = add_gen_rows(P, pd.read_parquet(gp))
        P = P.merge(mols[["molecule_id", "fold", "mkey", "fast"]], on="molecule_id", how="left")
        P.to_parquet(out / f"pools_{cell}.parquet", index=False)
        tv = P[(P["tier"].astype(str) == "va") & P["is_truth"].astype(bool)]
        info["cells"][cell] = {"rows": int(len(P)), "molecules": int(P["molecule_id"].nunique()),
                               "truth_va_molecules": int(tv["molecule_id"].nunique())}
        log.info("pools %s: %s", cell, info["cells"][cell])
    info["seconds"] = round(time.time() - t0, 1)
    (out / "pools_info.json").write_text(json.dumps(info, indent=1) + "\n")
    return info


EVAL_FEATURES = (
    "enc_con", "enc_fpcos", "enc_bern", "z_con", "z_fpcos", "z_bern", "r_con", "r_fpcos", "r_bern",
    "is_va", "is_np", "in_pubchem_f", "log_pmid", "log_sid", "log_pubmed", "np_like", "abs_ppm",
    "va_n_seeds_f", "log_va_n_pairs", "va_rule_np_rate_f", "va_rule_f", "va_seed_n_spectra_f",
    "log_va_seed_pubmed", "log_va_seed_sid", "va_seed_np_likeness_f", "va_seed_tier_f", "va_seed_sim_f",
    "va_seed_hit_rank_f", "an_tan_max", "an_tan_sum", "an_tan_top1", "an_best_sim",
    "g_n", "g_max_con_db", "g_max_con_va", "g_gap_con", "g_max_fpcos_db", "g_max_fpcos_va", "g_n_famous",
    "is_gen", "in_gen_f", "gen_n_edits_f", "gen_seed_sim_f", "gen_n_paths_f", "g_n_gen",
)


def eval_features(P: pd.DataFrame) -> pd.DataFrame:
    """Features of the R13 evaluation ranker (a stand-in for R8 on the VA pools; no library
    features). Group = (cell, molecule_id)."""
    f = pd.DataFrame(index=P.index)
    g = P["cell"].astype(str) + "|" + P["molecule_id"].astype(str)
    num = lambda c: pd.to_numeric(P[c], errors="coerce").astype(np.float64) if c in P else pd.Series(np.nan, P.index)  # noqa: E731
    for k in ("con", "fpcos", "bern"):
        v = num(f"enc_{k}")
        f[f"enc_{k}"] = v
        gm = v.groupby(g).transform("mean")
        gs = v.groupby(g).transform("std").fillna(1.0).replace(0, 1.0)
        f[f"z_{k}"] = (v - gm) / gs
        f[f"r_{k}"] = (-v).groupby(g).rank(method="min")
    tier = P["tier"].astype(str)
    f["is_va"] = (tier == "va").astype(float)
    f["is_np"] = (tier == "np").astype(float)
    f["in_pubchem_f"] = P["in_pubchem"].astype("boolean").fillna(False).astype(float) if "in_pubchem" in P else 0.0
    f["log_pmid"] = np.log1p(num("pmid_count").fillna(-1).clip(lower=-1) + 1)
    f["log_sid"] = np.log1p(num("sid_count").fillna(-1).clip(lower=-1) + 1)
    f["log_pubmed"] = np.log1p(num("pubmed_count").fillna(-1).clip(lower=-1) + 1)
    f["np_like"] = num("coconut_np_likeness")
    f["abs_ppm"] = num("ppm_err").abs()
    f["va_n_seeds_f"] = num("va_n_seeds")
    f["log_va_n_pairs"] = np.log1p(num("va_n_pairs"))
    f["va_rule_np_rate_f"] = num("va_rule_np_rate")
    f["va_rule_f"] = num("va_rule")
    f["va_seed_n_spectra_f"] = num("va_seed_n_spectra")
    f["log_va_seed_pubmed"] = np.log1p(num("va_seed_pubmed_count"))
    f["log_va_seed_sid"] = np.log1p(num("va_seed_sid_count"))
    f["va_seed_np_likeness_f"] = num("va_seed_np_likeness")
    f["va_seed_tier_f"] = P["va_seed_tier"].astype("string").map({"np": 0.0, "train": 1.0, "train_x": 2.0}).astype(float)
    f["va_seed_sim_f"] = num("va_seed_sim")
    f["va_seed_hit_rank_f"] = num("va_seed_hit_rank")
    for c in ("an_tan_max", "an_tan_sum", "an_tan_top1", "an_best_sim"):
        f[c] = num(c)
    f["g_n"] = g.map(g.value_counts()).astype(float)
    con = f["enc_con"]
    fpc = f["enc_fpcos"]
    dbm = tier != "va"
    f["g_max_con_db"] = con.where(dbm).groupby(g).transform("max")
    f["g_max_con_va"] = con.where(~dbm).groupby(g).transform("max")
    f["g_gap_con"] = f["g_max_con_va"] - f["g_max_con_db"]
    f["g_max_fpcos_db"] = fpc.where(dbm).groupby(g).transform("max")
    f["g_max_fpcos_va"] = fpc.where(~dbm).groupby(g).transform("max")
    f["g_n_famous"] = (num("pmid_count").fillna(0) > 0).groupby(g).transform("sum").astype(float)
    f["is_gen"] = (tier == "gen").astype(float)
    f["in_gen_f"] = P["in_gen"].astype("boolean").fillna(False).astype(float) if "in_gen" in P else 0.0
    f["gen_n_edits_f"] = num("gen_n_edits")
    f["gen_seed_sim_f"] = num("gen_seed_sim")
    f["gen_n_paths_f"] = num("gen_n_paths")
    f["g_n_gen"] = f["in_gen_f"].groupby(g).transform("sum")
    return f[list(EVAL_FEATURES)]


def _mrr(P: pd.DataFrame, score: np.ndarray, k: int = 25) -> pd.DataFrame:
    """Rank of the first truth row per (cell, molecule) under ``score`` (ties by ik14)."""
    d = P[["cell", "molecule_id", "ik14", "is_truth"]].copy()
    d["s"] = score
    d = d.sort_values(["cell", "molecule_id", "s", "ik14"], ascending=[True, True, False, True], kind="mergesort")
    d["pos"] = d.groupby(["cell", "molecule_id"]).cumcount() + 1
    t = d[d["is_truth"].astype(bool)].groupby(["cell", "molecule_id"])["pos"].min()
    allg = d.groupby(["cell", "molecule_id"]).size().index
    r = t.reindex(allg)
    out = pd.DataFrame({"rank": r.to_numpy()}, index=allg).reset_index()
    out["rr"] = np.where(out["rank"].notna() & (out["rank"] <= k), 1.0 / out["rank"].fillna(1e9), 0.0)
    out["top1"] = (out["rank"] == 1).astype(float)
    return out


def stage_evalpools(args: argparse.Namespace, cfg: Config) -> dict:
    """Stand-in ranker on the fast-panel pools (docs/R13_VA.md): LightGBM lambdarank, 5-fold
    by ``fold``, trained on C2f (truth in the DB tiers, VA distractors present) and C3h groups
    with mix A weights (0.62 / 0.38); reports C3h and C2f MRR with VA and the C2f MRR of the
    same ranker without VA rows. VA-only C3h MRR by encoder score for reference."""
    import lightgbm as lgb

    d = Path(args.out or POOL_DIR)
    pools = []
    for cell in ("C2f", "C3h", "C3e"):
        p = d / f"pools_{cell}.parquet"
        if p.exists():
            x = pd.read_parquet(p)
            pools.append(x[x["scope"].astype(str) == "all"])
    P = pd.concat(pools, ignore_index=True)
    P["is_truth"] = P["is_truth"].astype(bool)
    F = eval_features(P)
    cellw = {"C2f": 0.62, "C3h": 0.38, "C3e": 0.0}
    res = {}
    tier = P["tier"].astype(str)
    for name, use in (("with_va", tier.isin(("np", "pubchem", "va")).to_numpy()),
                      ("with_gen", tier.isin(("np", "pubchem", "gen")).to_numpy()),
                      ("with_va_gen", np.ones(len(P), bool)),
                      ("no_va", tier.isin(("np", "pubchem")).to_numpy())):
        Q = P[use].reset_index(drop=True)
        X = F[use].reset_index(drop=True)
        pred = np.full(len(Q), np.nan)
        for fold in sorted(Q["fold"].dropna().unique()):
            tr = (Q["fold"] != fold).to_numpy() & Q["cell"].isin(["C2f", "C3h"]).to_numpy()
            te = (Q["fold"] == fold).to_numpy()
            if name == "no_va":
                tr &= (Q["cell"] == "C2f").to_numpy()
            Qt = Q[tr]
            key = Qt["cell"].astype(str) + "|" + Qt["molecule_id"].astype(str)
            order = np.argsort(key.to_numpy(), kind="mergesort")
            Qt, Xt, key = Qt.iloc[order], X[tr].iloc[order], key.iloc[order]
            grp = key.groupby(key, sort=False).size()
            has_pos = Qt.groupby(key, sort=False)["is_truth"].any().reindex(grp.index)
            n_c = Qt.groupby(key, sort=False)["cell"].first().reindex(grp.index)
            cnt = n_c.value_counts()
            gw = np.array([cellw[c] / cnt[c] for c in n_c]) * len(grp)
            keepg = has_pos.to_numpy()
            rowkeep = np.repeat(keepg, grp.to_numpy())
            ds = lgb.Dataset(Xt[rowkeep], label=Qt["is_truth"].astype(int).to_numpy()[rowkeep],
                             group=grp.to_numpy()[keepg])
            ds.set_weight(None)
            params = {"objective": "lambdarank", "metric": "ndcg", "eval_at": [25], "learning_rate": 0.05,
                      "num_leaves": 31, "min_data_in_leaf": 50, "feature_fraction": 0.8, "bagging_fraction": 0.8,
                      "bagging_freq": 1, "lambdarank_truncation_level": 25, "verbose": -1, "seed": cfg.seed,
                      "num_threads": 1, "deterministic": True}
            ds.set_group(grp.to_numpy()[keepg])
            # group weights (mix A) through per-row weights constant inside a group
            ds.set_weight(np.repeat(gw[keepg], grp.to_numpy()[keepg]))
            bst = lgb.train(params, ds, num_boost_round=300)
            pred[te] = bst.predict(X[te], num_threads=1)
        r = _mrr(Q, pred)
        res[name] = {c: {"n": int((r["cell"] == c).sum()), "mrr": round(float(r.loc[r["cell"] == c, "rr"].mean()), 4),
                         "top1": round(float(r.loc[r["cell"] == c, "top1"].mean()), 4)}
                     for c in sorted(r["cell"].unique())}
        r.to_parquet(d / f"eval_ranks_{name}.parquet", index=False)
    n3 = int(P.loc[P["cell"] == "C3h", "molecule_id"].nunique())
    for name, tiers in (("va_only", ("va",)), ("gen_only", ("gen",)), ("va_gen_only", ("va", "gen"))):
        vo = P[(P["cell"] == "C3h") & P["tier"].astype(str).isin(tiers)]
        if not len(vo):
            continue
        for sc in ("enc_con", "enc_fpcos", "enc_bern"):
            r = _mrr(vo, pd.to_numeric(vo[sc], errors="coerce").fillna(-1e9).to_numpy())
            res[f"C3h_{name}_{sc}"] = round(float(r["rr"].sum()) / max(n3, 1), 4)
    # LB-proxy gain under mix A from the class-3 cell and the C2-like cells (C1 + C2-NP + C2-PC)
    n = res["no_va"]
    for k in ("with_va", "with_gen", "with_va_gen"):
        w = res[k]
        res[f"dP_A_{k}"] = round(0.38 * (w["C3h"]["mrr"] - n.get("C3h", {"mrr": 0.0})["mrr"])
                                 + 0.62 * (w["C2f"]["mrr"] - n["C2f"]["mrr"]), 4)
    (d / "eval_summary.json").write_text(json.dumps(res, indent=1) + "\n")
    log.info("evalpools: %s", json.dumps(res))
    return res


def stage_gen(args: argparse.Namespace, cfg: Config) -> dict:
    """GEN candidates of the C3 cells (local, 1 core): per molecule, ``generate`` with up to
    two edits from the best ``cfg.va_gen_n_seeds`` allowed analog hits, at every formula they
    reach inside the 10 ppm window of M (no oracle formula); encoder scores and Tanimoto to the
    truth. Writes data/processed/va/gen_<cell>.parquet."""
    from casmi import chem, encoder as enc
    from casmi import validation as V
    from casmi.generate import generate
    from casmi.io import mass_tables
    from casmi.metric import mkey_mol
    from casmi.splits import load_holdout_v2

    t0 = time.time()
    out = paths.ensure_dir(args.out or POOL_DIR)
    val_dir = V.validation_dir()
    attrs = V.v2_attributes(load_holdout_v2())
    model = enc.EncoderModel.load(args.encoder, "cpu") if args.encoder else None
    if model is not None:
        import torch

        torch.set_num_threads(1)
    cells = [c.strip() for c in args.cells.split(",") if c.strip()]
    frames = {c: [] for c in cells}
    for s in [x.strip() for x in args.sets.split(",") if x.strip()]:
        qy, t = V.load_queries(s, val_dir)
        if args.max_mol:
            t = t.sort_values("molecule_id", kind="mergesort").iloc[:args.max_mol]
        masks = {c: V.cell_mask(t, attrs, "C3e" if c == "C2f" else c, args.panel) for c in cells}
        used = t[np.logical_or.reduce(list(masks.values()))].reset_index(drop=True)
        q = qy[qy["molecule_id"].isin(set(used["molecule_id"]))].reset_index(drop=True)
        mt = mass_tables(q, cfg)[0]
        qmass = dict(zip(mt["molecule_id"].astype(str), mt["M"].astype(float)))
        e = model.encode_frame(q, cfg, mt) if model is not None else None
        erow = {m: i for i, m in enumerate(e["molecule_id"])} if e is not None else {}
        keys = V.truth_keys(used, cfg, n_jobs=1, cache_path=val_dir / "truth_keys.parquet")
        near = V.c3h_neighbours(used, cfg, n_jobs=1, cache_path=val_dir / "c3h_neighbours.parquet") \
            if "C3h" in cells else None
        hf = paths.PROCESSED / "analogs" / f"hits_v1_{V.set_slug(s)}_C2.parquet"
        h = pd.read_parquet(hf, columns=["molecule_id", "hit_rank", "ik14", "smiles", "sim"])
        h = h[h["molecule_id"].isin(set(used["molecule_id"]))].sort_values(["molecule_id", "hit_rank"],
                                                                         kind="mergesort")
        hs = {k: g for k, g in h.groupby("molecule_id", sort=True)}
        for c in cells:
            tc = t[masks[c]].reset_index(drop=True)
            excl = V.exclusions_v2(tc, "C2-NP" if c == "C2f" else c, keys, near if c == "C3h" else None)
            for r in tc.itertuples(index=False):
                mid = str(r.molecule_id)
                ex = excl[mid].db_ik14 | excl[mid].group
                truth = set(excl[mid].truth) | set(str(r.ik14_group).split(";")) | {str(r.ik14)}
                g = hs.get(mid)
                if g is None or not len(g):
                    continue
                g = g[~g["ik14"].astype(str).isin(ex)].iloc[:int(cfg.va_gen_n_seeds)]
                M = qmass.get(mid, np.nan)
                if not len(g) or not np.isfinite(M):
                    continue
                seeds = g["smiles"].astype(str).tolist()
                targets = va.window_formulas(seeds, M, cfg, 2)
                if not targets:
                    continue
                gd = generate(seeds, targets, cfg, max_edits=2)
                if not len(gd):
                    continue
                gd = gd[~gd["ik14"].astype(str).isin(ex - truth)].reset_index(drop=True)
                if not len(gd):
                    continue
                skel = V.skeleton_key(r.smiles)
                is_t = gd["ik14"].astype(str).isin(truth).to_numpy().copy()
                for i in np.flatnonzero(~is_t & (gd["formula"].astype(str) == str(r.formula)).to_numpy()):
                    m = chem.mol_from_smiles(gd["smiles"].iloc[i])
                    if m is not None and va._skeleton(m) == skel and mkey_mol(m) == str(r.mkey):
                        is_t[i] = True
                gd["is_truth"] = is_t
                si = gd["seed_idx"].to_numpy(np.int64)
                gd["gen_seed_ik14"] = g["ik14"].astype(str).to_numpy()[si]
                gd["gen_seed_sim"] = g["sim"].to_numpy(np.float64)[si]
                gd["gen_seed_hit_rank"] = g["hit_rank"].to_numpy(np.int64)[si]
                fps, ok = chem.morgan_fps(gd["smiles"].astype(str).tolist(), cfg)
                tf, tok = chem.morgan_fps([str(r.smiles)], cfg)
                gd["tan_truth"] = chem.tanimoto(tf[0], fps) if tok[0] else np.nan
                if c == "C3h":
                    gd = gd[~((gd["tan_truth"].to_numpy() >= cfg.val_v2_c3h_tanimoto - 1e-9) & ~gd["is_truth"])]
                    fps, ok = fps[gd.index.to_numpy()], ok[gd.index.to_numpy()]
                    gd = gd.reset_index(drop=True)
                if e is not None and mid in erow and len(gd):
                    sc = model.score(e["z"][erow[mid]], e["proba"][erow[mid]], fps, cfg)
                    for k_ in ("con", "fpcos", "bern"):
                        v = np.asarray(sc.get(k_, np.full(len(gd), np.nan)), np.float64)
                        v[~ok] = np.nan
                        gd[f"enc_{k_}"] = v
                gd.insert(0, "molecule_id", mid)
                gd.insert(0, "set", s)
                gd.insert(0, "cell", c)
                gd["mkey"] = str(r.mkey)
                gd["fold"] = r.fold
                gd["query_mass"] = M
                gd["ppm_err"] = (gd["mono_mass"].to_numpy(np.float64) - M) / M * 1e6
                gd["tier"] = "gen"
                if len(gd):
                    frames[c].append(gd)
            log.info("gen %s %s: %d molecules with products, %.0f s", s, c,
                     len({str(f["molecule_id"].iloc[0]) for f in frames[c] if str(f["set"].iloc[0]) == s}),
                     time.time() - t0)
    info = {}
    for c, fr in frames.items():
        G = pd.concat(fr, ignore_index=True) if fr else pd.DataFrame()
        G.to_parquet(out / f"gen_{c}.parquet", index=False)
        info[c] = {"rows": int(len(G)), "molecules": int(G["molecule_id"].nunique()) if len(G) else 0,
                   "truth_molecules": int(G.loc[G["is_truth"], "molecule_id"].nunique()) if len(G) else 0}
    info["seconds"] = round(time.time() - t0, 1)
    (out / "gen_info.json").write_text(json.dumps(info, indent=1) + "\n")
    log.info("gen: %s", info)
    return info


# --------------------------------------------------------------------------------------
# dry run, jobs
# --------------------------------------------------------------------------------------

def stage_dryrun(args: argparse.Namespace, cfg: Config) -> dict:
    """Small local end-to-end run: inputs (if missing), one sampled shard with the real
    PubChem keys, merge into a scratch tier, a lookup through db, and VA reach."""
    from casmi import db as cdb

    scratch = Path(args.scratch or (paths.PROCESSED / "va_dryrun"))
    if not (INPUTS / "seeds.parquet").exists():
        stage_inputs(argparse.Namespace(out=None, max_seeds=0), cfg)
    b = argparse.Namespace(inputs=str(INPUTS), pubchem_dir=str(cdb.pubchem_dir()) if not args.no_pubchem else None,
                           shard=0, n_shards=1, out=str(scratch / "part0"), n_jobs=args.n_jobs, budget_h=None,
                           chunk=50, sample=args.n_seeds, max_seeds=0, key_dir=str(scratch / "keys"),
                           keep_keys=False)
    info = stage_build(b, cfg)
    m = argparse.Namespace(parts=[str(scratch / "part0")], inputs=str(INPUTS), out=str(scratch / "va"),
                           hits_out=str(scratch / "va_holdout_hits.parquet"), min_n_seeds=1, drop_rules=[],
                           drop_sources=[])
    idx = stage_merge(m, cfg)
    d = cdb.CandidateDB(cfg=cfg)
    d.va_path = scratch / "va"
    t = pq.read_table(sorted((scratch / "va").glob("mass_*.parquet"))[0]).to_pandas()
    look = d.lookup(float(t["mono_mass"].iloc[0]), tiers=("np", "va"))
    log.info("dry-run lookup at %.4f: %d rows, tiers %s", t["mono_mass"].iloc[0], len(look),
             look["tier"].value_counts().to_dict())
    return {"build": {k: info[k] for k in ("n_seeds_done", "n_products", "n_unique_novel", "n_hits",
                                           "wall_seconds", "worker_seconds")},
            "merge_rows": idx["n_rows"], "bytes": idx["total_bytes"]}


def stage_jobs(args: argparse.Namespace, cfg: Config) -> int:
    import kaggle_job  # noqa: F401  (scripts/ is on sys.path below)

    code = args.code
    base = ["--code", code, "--dataset", "casmi-va-inputs", "--timeout-hours", str(args.timeout_hours)]
    rc = 0
    if args.windows:   # scored validation windows (needs the merge kernel's output)
        ms = f"{args.slug_prefix}-merge"
        ks = "KS_" + ms.upper().replace("-", "_")
        for i in range(args.n_shards):
            if args.only_shards and i not in args.only_shards:
                continue
            cmd = ('python "$CODE/scripts/build_va.py" windows --valpack "$DS_CASMI_VA_VAL" '
                   f'--va-dir "${ks}/va" --hits "${ks}/va_holdout_hits.parquet" '
                   '--np-dir "$DS_CASMI_DB_NP" --pubchem-dir "$DS_CASMI_DB_PUBCHEM" '
                   '--encoder "$KS_CASMI_ENCODER_E1/encoder/focal_con/encoder_focal_con.pt" '
                   f'--shard {i} --n-shards {args.n_shards} --out "$WORK/windows" --n-jobs 4 '
                   f'--budget-h {args.budget_h}')
            rc |= kaggle_job.main(["push", "--slug", f"{args.slug_prefix}-win-{i}", "--code", code,
                                   "--timeout-hours", str(args.timeout_hours), "--dataset", "casmi-va-val",
                                   "--dataset", "casmi-db-np", "--dataset", "casmi-db-pubchem",
                                   "--kernel-source", ms, "--kernel-source", "casmi-encoder-e1", "--cmd", cmd])
        return rc
    if not args.merge:
        for i in range(args.n_shards):
            cmd = ('python "$CODE/scripts/build_va.py" build --inputs "$DS_CASMI_VA_INPUTS" '
                   f'--pubchem-dir "$DS_CASMI_DB_PUBCHEM" --shard {i} --n-shards {args.n_shards} '
                   f'--out "$WORK/va_part" --n-jobs 4 --budget-h {args.budget_h} --chunk {args.chunk}')
            rc |= kaggle_job.main(["push", "--slug", f"{args.slug_prefix}-{i}", *base,
                                   "--dataset", "casmi-db-pubchem", "--cmd", cmd])
        return rc
    srcs = []
    parts = []
    for i in range(args.n_shards):
        s = f"{args.slug_prefix}-{i}"
        srcs += ["--kernel-source", s]
        parts.append(f'"$KS_{s.upper().replace("-", "_")}"')
    cmd = ('python "$CODE/scripts/build_va.py" merge --parts ' + " ".join(parts) +
           ' --inputs "$DS_CASMI_VA_INPUTS" --out "$WORK/va" --hits-out "$WORK/va_holdout_hits.parquet"'
           + (f" --min-n-seeds {args.min_n_seeds}" if args.min_n_seeds > 1 else "")
           + (" --drop-sources " + " ".join(args.drop_sources) if args.drop_sources else ""))
    return kaggle_job.main(["push", "--slug", f"{args.slug_prefix}-merge", *base, *srcs, "--cmd", cmd])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=("inputs", "build", "merge", "reach", "dryrun", "jobs", "valpack", "windows",
                                     "pools", "evalpools", "gen"))
    p.add_argument("--config", default=None, help="configs/<name>.yaml (default: Config defaults)")
    p.add_argument("--out", default=None)
    p.add_argument("--inputs", default=None, help="va_inputs directory (default data/processed/va_inputs)")
    p.add_argument("--pubchem-dir", default=None)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--n-shards", type=int, default=4)
    p.add_argument("--n-jobs", type=int, default=1, help="processes (0 = all CPUs)")
    p.add_argument("--chunk", type=int, default=200, help="seeds per worker task")
    p.add_argument("--budget-h", type=float, default=None, help="stop scheduling seeds after this many hours")
    p.add_argument("--sample", type=int, default=0, help="build: random sample of the shard's seeds")
    p.add_argument("--max-seeds", type=int, default=0)
    p.add_argument("--key-dir", default=None)
    p.add_argument("--keep-keys", action="store_true")
    p.add_argument("--parts", nargs="+", default=[])
    p.add_argument("--hits-out", default=None)
    p.add_argument("--min-n-seeds", type=int, default=1, help="merge: plausibility filter on n_seeds")
    p.add_argument("--drop-rules", nargs="*", default=[], help="merge: rule ids to leave out")
    p.add_argument("--drop-sources", nargs="*", default=[],
                   help="merge: leave out rows whose preferred seed has this source (e.g. train_x)")
    p.add_argument("--all-train", action="store_true", help="inputs: also seed every other train structure")
    p.add_argument("--cells", default="C3h,C3e")
    p.add_argument("--sets", default="NP-TIMS,NP-OTHER")
    p.add_argument("--panel", default="full", choices=("fast", "full"))
    p.add_argument("--max-mol", type=int, default=0)
    p.add_argument("--gen", action="store_true", help="reach: also run GEN (two edits) from analog seeds")
    p.add_argument("--analog-hits", nargs="*", default=[])
    p.add_argument("--hits", default=None)
    p.add_argument("--seeds", default=None)
    p.add_argument("--va-dir", default=None)
    p.add_argument("--tag", default="v1")
    p.add_argument("--variants", action="store_true", help="reach: also the rule / seed-source variants")
    p.add_argument("--gen-table", default=None, help="reach: GEN columns from an earlier reach table")
    p.add_argument("--oracle-formula", action="store_true", help="reach: GEN at the true formula (old behaviour)")
    p.add_argument("--n-seeds", type=int, default=1500, help="dryrun: sampled seeds")
    p.add_argument("--no-pubchem", action="store_true", help="dryrun: skip the PubChem key set")
    p.add_argument("--scratch", default=None)
    p.add_argument("--code", default="casmi-job-code", help="jobs: code dataset slug")
    p.add_argument("--slug-prefix", default="casmi-va-build")
    p.add_argument("--timeout-hours", type=float, default=12.0)
    p.add_argument("--merge", action="store_true", help="jobs: push the merge kernel instead")
    p.add_argument("--windows", action="store_true", help="jobs: push the windows kernels instead")
    p.add_argument("--only-shards", type=int, nargs="*", default=[], help="jobs --windows: push only these shards")
    p.add_argument("--valpack", default=None, help="windows: valpack directory")
    p.add_argument("--np-dir", default=None, help="windows: NP tier directory (np.parquet, np_fp.npy)")
    p.add_argument("--encoder", default=None, help="windows: encoder checkpoint (.pt)")
    p.add_argument("--scope", default="", help="windows: only these scopes (all, va)")
    p.add_argument("--batch", type=int, default=20, help="windows: molecules per lookup batch")
    p.add_argument("--keep", type=int, default=150, help="windows: shortlist depth per score")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config) if args.config else Config()
    if args.stage == "inputs":
        stage_inputs(args, cfg)
    elif args.stage == "build":
        if args.budget_h is None:
            args.budget_h = 0
        stage_build(args, cfg)
    elif args.stage == "merge":
        stage_merge(args, cfg)
    elif args.stage == "reach":
        stage_reach(args, cfg)
    elif args.stage == "valpack":
        stage_valpack(args, cfg)
    elif args.stage == "windows":
        stage_windows(args, cfg)
    elif args.stage == "pools":
        stage_pools(args, cfg)
    elif args.stage == "gen":
        stage_gen(args, cfg)
    elif args.stage == "evalpools":
        print(json.dumps(stage_evalpools(args, cfg), indent=1))
    elif args.stage == "dryrun":
        print(json.dumps(stage_dryrun(args, cfg), indent=1))
    elif args.stage == "jobs":
        sys.path.insert(0, str(SCRIPTS))
        if args.budget_h is None:
            args.budget_h = 10.5
        return stage_jobs(args, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
