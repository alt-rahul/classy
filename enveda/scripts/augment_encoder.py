"""Add R4 encoder features (casmi.features.encoder_scores, fp_mol fingerprints) to stored R5 tables.

For feature tables whose molecules have no R4 score cache (the full-panel shards: the cache covers
the fast panel only). Scores the stored (shortlisted) rows with the same formulas as stage r5_pool
(enc_cos = fpcos, enc_ll = bern, tta queries), recomputes the within-molecule z / rank / gap and
ctx_enc_gap12; fr_enc (full-window rank) stays NaN and the shortlist is not re-drawn (no enc:300
rows), so these groups are training data, not a cell to report.

    nice -n 10 python scripts/augment_encoder.py --src DIR --out DIR --config configs/r5_features_v2.yaml
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from casmi import paths
from casmi.config import load_config
from casmi.log import get_logger, log_run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--config", type=Path, default=paths.ROOT / "configs" / "r5_features_v2.yaml")
    ap.add_argument("--val-dir", type=Path, default=paths.PROCESSED / "validation")
    ap.add_argument("--chunk", type=int, default=150, help="molecules per scoring chunk")
    ap.add_argument("--n-jobs", type=int, default=None, help="fp_mol worker processes (Config.n_jobs)")
    ap.add_argument("--skip-molecules-of", type=Path, default=None,
                    help="feature dir whose molecules are skipped (rows dropped), e.g. the fast panel")
    args = ap.parse_args(argv)
    lg = get_logger("augment_encoder")
    log_run(lg, args)
    cfg = load_config(args.config)
    if args.n_jobs is not None:
        cfg = cfg.replace(n_jobs=args.n_jobs)
    from casmi import db as cdb, io
    from casmi.encoder import candidate_fps
    from casmi.features import ENC_COLUMNS, encoder_scores, within_group
    from casmi.validation import load_queries

    dbh = cdb.get_db(cfg)
    out = paths.ensure_dir(args.out)
    skip = set()
    if args.skip_molecules_of is not None:
        for p in args.skip_molecules_of.glob("*__results.parquet"):
            r = pd.read_parquet(p, columns=["set", "cell", "molecule_id"])
            skip |= set(zip(r["set"].astype(str), r["cell"].astype(str), r["molecule_id"].astype(str)))
    queries: dict = {}
    fp_cache: dict = {}
    for f in sorted(args.src.glob("*__*.parquet")):
        if f.stem.endswith(("__results", "__pools")):
            shutil.copy(f, out / f.name)
            continue
        t = pd.read_parquet(f)
        if skip:
            k = list(zip(t["set"].astype(str), t["cell"].astype(str), t["molecule_id"].astype(str)))
            t = t[~np.array([x in skip for x in k], bool)].reset_index(drop=True)
        s = str(t["set"].iloc[0]) if len(t) else ""
        if s and s not in queries:
            queries[s] = load_queries(s, args.val_dir)[0]
        enc = {c: np.full(len(t), np.nan) for c in ENC_COLUMNS}
        mids = t["molecule_id"].astype(str).to_numpy(object)
        uniq = sorted(set(mids))
        for a in range(0, len(uniq), args.chunk):
            ch = set(uniq[a:a + args.chunk])
            rows = np.flatnonzero(np.isin(mids, list(ch)))
            sub = t.iloc[rows]
            q = queries[s][queries[s]["molecule_id"].astype(str).isin(ch)].reset_index(drop=True)
            mols, _ = io.mass_tables(q, cfg)
            packed = candidate_fps(sub, cfg, dbh, fp_cache)
            sc = encoder_scores(q, mols, mids[rows], packed, cfg)
            for c in ENC_COLUMNS:
                enc[c][rows] = sc[c]
            if len(fp_cache) > 3_000_000:
                fp_cache.clear()
            lg.info("%s: %d / %d molecules", f.name, min(a + args.chunk, len(uniq)), len(uniq))
        for c in ENC_COLUMNS:
            t[c] = enc[c].astype(np.float32)
            z, r, gap = within_group(enc[c], mids)
            t[f"{c}_z"] = z.astype(np.float32)
            t[f"{c}_rank"] = r.astype(np.float32)
            t[f"{c}_gap"] = gap.astype(np.float32)
        t["fr_enc"] = np.float32(np.nan)
        v = pd.Series(enc["enc_cos"])
        top2 = v.groupby(mids).apply(lambda x: np.sort(x.dropna().to_numpy())[-2:])
        g12 = {k: (float(x[1] - x[0]) if len(x) == 2 else (0.0 if len(x) else np.nan)) for k, x in top2.items()}
        t["ctx_enc_gap12"] = pd.Series(mids).map(g12).to_numpy(np.float32)
        t.to_parquet(out / f.name, index=False)
        lg.info("%s: %d rows, enc coverage %.4f", f.name, len(t), float(np.isfinite(enc["enc_cos"]).mean()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
