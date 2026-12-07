"""Inputs of the forward MS/MS model (casmi.fwdmodel, FABLE_INTEL_1207 X3), built locally.

    nice -n 10 python scripts/build_fwd_data.py --n-jobs 2

Writes ``data/processed/fwd/`` (published as the private Kaggle dataset ``casmi-fwd-data``):

- ``train_struct.npz``: ``fwdmodel.StructFeats`` of the encoder bundle's structures, row i =
  row i of ``bundle_v3/structures.parquet`` (label SMILES of the representative ik14 from
  ``train/structures.parquet``, ``chem.fp_mol``); ``in_np`` (bool) and ``ik14`` (str) arrays
  are stored with it. Rows of holdout molecules (``splits.training_exclusion``, holdout_v2,
  by ik14, every mkey-group alias and mkey) are set ``ok`` False so training never samples
  them (the bundle already excludes holdout_v1 = holdout_v2 for train structures; this is a
  second check).
- ``eval_iso.parquet``: the same-formula isomer panel. Fast-panel C2-NP feature tables
  (``features/fast_enc/np_tims__C2-NP``, ``np_other__C2-NP``): per molecule the candidates
  with the truth's formula (truth included), with MetFrag-lite ``frag_score``, encoder
  ``enc_cos`` / ``enc_ll`` and the base ``score`` for comparison.
- ``eval_r8.parquet``: R8 out-of-fold lists (``ranker/val_preds_<cell>.parquet``, top 50).
- ``eval_struct.npz`` + ``eval_smiles.parquet``: structure features of every unique SMILES
  of the two tables (``srow`` column in both tables points into it).
- ``info.json``: counts and sha256 of every file.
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
sys.path.insert(0, str(ROOT / "src"))

from casmi import fwdmodel as F  # noqa: E402
from casmi import paths, splits  # noqa: E402
from casmi.config import Config, load_config  # noqa: E402
from casmi.log import get_logger  # noqa: E402

log = get_logger("build_fwd_data")

ISO_SOURCES = {"NP-TIMS": "np_tims__C2-NP", "NP-OTHER": "np_other__C2-NP"}
ISO_COLS = ["set", "molecule_id", "ik14", "smiles", "formula", "source", "frag_score",
            "enc_cos", "enc_ll", "score", "is_truth", "pool_rank"]
R8_CELLS = ("C1", "C2-NP", "C2-PC")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def iso_panel(feat_dir: Path) -> pd.DataFrame:
    parts = []
    for name, stem in ISO_SOURCES.items():
        d = pd.read_parquet(feat_dir / f"{stem}.parquet", columns=ISO_COLS)
        tf = d[d["is_truth"]].groupby("molecule_id")["formula"].first()
        d = d[d["formula"].to_numpy(object) == d["molecule_id"].map(tf).to_numpy(object)]
        d = d.copy()
        d["set"] = name
        parts.append(d)
        log.info("iso %s: %d molecules, %d same-formula rows", name, d["molecule_id"].nunique(),
                 len(d))
    return pd.concat(parts, ignore_index=True)


def r8_lists(ranker_dir: Path) -> pd.DataFrame:
    parts = []
    for cell in R8_CELLS:
        d = pd.read_parquet(ranker_dir / f"val_preds_{cell}.parquet")
        d["cell"] = cell
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", type=Path, default=None)
    ap.add_argument("--bundle", type=Path, default=paths.PROCESSED / "encoder" / "bundle_v3")
    ap.add_argument("--features", type=Path, default=paths.PROCESSED / "features" / "fast_enc")
    ap.add_argument("--ranker", type=Path, default=paths.PROCESSED / "ranker")
    ap.add_argument("--out", type=Path, default=paths.PROCESSED / "fwd")
    ap.add_argument("--n-jobs", type=int, default=2)
    ap.add_argument("--skip-train", action="store_true", help="only the evaluation tables")
    args = ap.parse_args()
    cfg = load_config(args.config) if args.config else Config()
    out = paths.ensure_dir(args.out)
    t0 = time.time()
    info: dict = {"created": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
                  "fp_bits": cfg.fwd_fp_bits, "fp_radius": cfg.fwd_fp_radius}

    # ---- evaluation tables
    iso = iso_panel(args.features)
    r8 = r8_lists(args.ranker)
    smiles = pd.Index(sorted(set(iso["smiles"].astype(str)) | set(r8["smiles"].astype(str))))
    iso["srow"] = smiles.get_indexer(iso["smiles"].astype(str))
    r8["srow"] = smiles.get_indexer(r8["smiles"].astype(str))
    log.info("eval: %d unique SMILES; featurising", len(smiles))
    sf = F.struct_features(list(smiles), cfg, n_jobs=args.n_jobs)
    sf.save(out / "eval_struct.npz")
    pd.DataFrame({"smiles": smiles}).to_parquet(out / "eval_smiles.parquet", index=False)
    iso.to_parquet(out / "eval_iso.parquet", index=False)
    r8.to_parquet(out / "eval_r8.parquet", index=False)
    info["eval"] = {"smiles": len(smiles), "ok": int(sf.ok.sum()), "iso_rows": len(iso),
                    "iso_molecules": iso.groupby("set")["molecule_id"].nunique().to_dict(),
                    "r8_rows": len(r8),
                    "r8_molecules": r8.groupby("cell")["molecule_id"].nunique().to_dict(),
                    "seconds": round(time.time() - t0, 1)}
    log.info("eval done in %.0f s", time.time() - t0)

    # ---- training structures (bundle order)
    if not args.skip_train:
        st = pd.read_parquet(args.bundle / "structures.parquet")
        tr = pd.read_parquet(paths.PROCESSED / "train" / "structures.parquet",
                             columns=["ik14", "smiles"])
        smi = st["ik14"].map(tr.set_index("ik14")["smiles"])
        if smi.isna().any():
            raise SystemExit(f"{int(smi.isna().sum())} bundle structures without SMILES")
        t1 = time.time()
        tsf = F.struct_features(smi.astype(str).tolist(), cfg, n_jobs=args.n_jobs)
        excl = splits.training_exclusion()
        leak = excl.mask(st["ik14"].to_numpy(object), st["mkey"].to_numpy(object))
        alias = st["aliases"].astype(str).str.split(";")
        leak |= alias.map(lambda a: any(x in excl.ik14 for x in a)).to_numpy(bool)
        tsf.ok &= ~leak
        tsf.save(out / "train_struct.npz", in_np=st["in_np"].to_numpy(bool),
                 ik14=st["ik14"].astype(str).to_numpy("U14"))
        info["train"] = {"structures": len(st), "ok": int(tsf.ok.sum()),
                         "holdout_rows_disabled": int(leak.sum()),
                         "nnz_mean": float(np.diff(tsf.off).mean()),
                         "seconds": round(time.time() - t1, 1),
                         "bundle_info_sha256": sha256(args.bundle / "info.json")}
        log.info("train structures: %d (ok %d, holdout disabled %d) in %.0f s", len(st),
                 int(tsf.ok.sum()), int(leak.sum()), time.time() - t1)
    info["files"] = {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                     for p in sorted(out.glob("*")) if p.is_file() and p.name != "info.json"}
    (out / "info.json").write_text(json.dumps(info, indent=1))
    log.info("wrote %s (%.0f s)", out, time.time() - t0)


if __name__ == "__main__":
    main()
