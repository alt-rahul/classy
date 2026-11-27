"""R5 feature store: candidate tables per (set, cell) with every ranker feature (casmi.features).

Runs the protocol-v2 cells with the R5 stages (``configs/r5_features.yaml``) and writes
``data/processed/features/<panel>[/<tag>]/<set_slug>__<cell>.parquet`` (shortlisted candidates,
``is_truth``), ``<set_slug>__<cell>__pools.parquet`` (full-window and shortlist sizes per
molecule) and ``base_results.parquet`` (the build run's v2 result table: b1 fusion on the
shortlist, ``in_pool_main`` = truth in the full window). C3h / C3e have no generator stage yet,
so they are structural zeros and not built.

Usage:
    nice -n 10 python scripts/build_features.py --config configs/r5_features.yaml --panel fast
    python scripts/build_features.py --config configs/r5_features.yaml --max-molecules 20 --tag smoke
    nice -n 10 python scripts/build_features.py --config configs/r5_features.yaml --panel full \\
        --shard 0 4 --tag full_s0          # one of 4 parallel or Kaggle shards
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from casmi import paths
from casmi.config import load_config
from casmi.log import get_logger, log_run, peak_rss_mb


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=paths.ROOT / "configs" / "r5_features.yaml")
    ap.add_argument("--panel", choices=["fast", "full"], default="fast")
    ap.add_argument("--cells", nargs="+", default=["C1", "C2-NP", "C2-PC"])
    ap.add_argument("--sets", nargs="+", default=None)
    ap.add_argument("--tag", default="", help="sub-directory of the panel directory")
    ap.add_argument("--out", type=Path, default=None, help="output directory (overrides panel/tag)")
    ap.add_argument("--holdout-v2", type=Path, default=paths.SPLITS / "holdout_v2.csv")
    ap.add_argument("--val-dir", type=Path, default=paths.PROCESSED / "validation")
    ap.add_argument("--train-dir", type=Path, default=paths.PROCESSED / "train")
    ap.add_argument("--library", type=Path, default=paths.PROCESSED / "library")
    ap.add_argument("--batch", type=int, default=None)
    ap.add_argument("--n-jobs", type=int, default=None)
    ap.add_argument("--max-molecules", type=int, default=None)
    ap.add_argument("--shard", nargs=2, type=int, default=None, metavar=("I", "N"))
    ap.add_argument("--blind", action="store_true", help="spectrum-blind audit tables (constant spectra)")
    args = ap.parse_args(argv)
    lg = get_logger("build_features")
    log_run(lg, args)
    cfg = load_config(args.config)
    if args.n_jobs is not None:
        cfg = cfg.replace(n_jobs=args.n_jobs)
    from casmi.features import build_tables, features_dir
    from casmi.library import Library

    out = args.out or (features_dir(args.panel) / args.tag if args.tag else features_dir(args.panel))
    lib = Library.load(args.library, cfg)
    lg.info("library %s: %d spectra, %d structures", args.library, lib.n_spectra, lib.n_structures)
    table, written = build_tables(cfg, panel=args.panel, cells=args.cells, sets=args.sets, out_dir=out,
                                  holdout=args.holdout_v2, val_dir=args.val_dir, library=lib,
                                  train_dir=args.train_dir, batch=args.batch, n_jobs=cfg.n_jobs,
                                  max_molecules=args.max_molecules,
                                  shard=tuple(args.shard) if args.shard else None, blind=args.blind)
    info = {"config": str(args.config), "panel": args.panel, "blind": args.blind, "cells": args.cells, "sets": args.sets,
            "shard": args.shard, "max_molecules": args.max_molecules,
            "files": [p.name for p in written], "peak_rss_mb": peak_rss_mb()}
    import pandas as pd

    for p in written:
        df = pd.read_parquet(p, columns=["molecule_id", "is_truth"])
        g = df.groupby("molecule_id")["is_truth"].any()
        st = out / (p.stem + "__pools.parquet")
        sizes = pd.read_parquet(st) if st.exists() else None
        info[p.stem] = {"rows": int(len(df)), "molecules": int(len(g)),
                        "truth_in_shortlist": float(g.mean()) if len(g) else None,
                        "n_full_median": float(sizes["n_full"].median()) if sizes is not None else None,
                        "n_kept_median": float(sizes["n_kept"].median()) if sizes is not None else None}
        lg.info("%s: %s", p.name, info[p.stem])
    t = table[table["in_cell"].astype(bool) & ~table["structural"].astype(bool)]
    for (s, c), g in t.groupby(["set", "cell"]):
        lg.info("%s %s: n %d, truth in full window %.4f, b1-on-shortlist MRR %.4f", s, c, len(g),
                g["in_pool_main"].astype(bool).mean(), g["rr"].astype(float).mean())
    (Path(out) / "build_info.json").write_text(json.dumps(info, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
