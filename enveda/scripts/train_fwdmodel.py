"""Train the forward MS/MS model (casmi.fwdmodel, FABLE_INTEL_1207 X3) on a GPU.

    # Kaggle (scripts/kaggle_job.py push --gpu ...; two arms on T4 x2 in parallel):
    CUDA_VISIBLE_DEVICES=0 python scripts/train_fwdmodel.py --arm base \\
        --bundle $DS_CASMI_ENCODER_BUNDLE --data $DS_CASMI_FWD_DATA --out $WORK/fwd/base

    # local smoke test on a synthetic bundle (CPU, seconds):
    python scripts/train_fwdmodel.py --synthetic --device cpu --max-steps 50 --out /tmp/x

Inputs: the contrastive-encoder bundle (``casmi-encoder-bundle``, built by
scripts/build_encoder_bundle.py: cleaned train spectra, positive-mode Enveda m/z corrected,
holdout_v1 molecules excluded) and ``casmi-fwd-data`` (scripts/build_fwd_data.py:
``train_struct.npz`` = structure features of the bundle's structures, holdout rows disabled).
Monitoring split: structures with hash(ik14) % ``fwd_val_mod`` == 0 are never sampled; up to
8,192 of their spectra give the validation loss in ``train_log.csv``.
Output (``--out``): ``fwd_model.npz`` (float16 weights + spec_json), ``train_log.csv``,
``summary.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from casmi import fwdmodel as F  # noqa: E402
from casmi.config import Config, load_config  # noqa: E402
from casmi.log import get_logger  # noqa: E402

log = get_logger("train_fwdmodel")

# Arms: Config overrides (a T4 x2 kernel trains two arms in parallel, one per GPU).
ARMS: dict[str, dict] = {
    "base": {},
    "big": {"fwd_hidden": 2048, "fwd_blocks": 6, "fwd_dropout": 0.25},
    "tiny": {"fwd_hidden": 64, "fwd_blocks": 1, "fwd_n_bins": 400, "fwd_fp_bits": 1024,
             "fwd_train_batch": 32, "fwd_train_warmup": 5, "fwd_train_threads": 1},
    # Kaggle CPU kernel (4 vCPU, no GPU minutes): smaller net, smaller batches
    "cpu": {"fwd_hidden": 768, "fwd_blocks": 3, "fwd_meta_hidden": 64, "fwd_dropout": 0.1,
            "fwd_train_batch": 512, "fwd_train_warmup": 500, "fwd_train_max_steps": 200000},
}
SPEC_ARRAYS = ("spec_mz", "spec_int", "spec_off", "spec_prec", "spec_ce", "spec_ne", "spec_add",
               "spec_pol", "spec_inst", "spec_lib", "spec_struct")


def load_bundle(d: Path) -> tuple[dict, list[str]]:
    arrays = {k: np.load(d / f"{k}.npy") for k in SPEC_ARRAYS}
    info = json.loads((d / "info.json").read_text())
    return arrays, list(info["libs"])


def synthetic(cfg: Config, n_struct: int = 40, per: int = 6, seed: int = 0):
    """Small random training set with a structure -> spectrum dependency (for tests)."""
    rng = np.random.default_rng(seed)
    smiles = ["C" * (k % 6 + 2) + "O" + "c1ccccc1" * (k % 2) + "N" * (k % 3)
              for k in range(n_struct)]
    sf = F.struct_features(smiles, cfg)
    mass = sf.desc[:, 14] * 1000.0
    mz, it, off = [], [], [0]
    meta = {k: [] for k in ("prec", "ce", "ne", "add", "pol", "inst", "lib", "struct")}
    for s in range(n_struct):
        frag = np.sort(rng.uniform(30, max(40.0, mass[s] - 5), size=8))
        for _ in range(per):
            ce = float(rng.choice([20.0, 40.0, 60.0]))
            w = np.exp(-frag / (ce * 5)) + 0.05
            mz.extend(frag + rng.normal(0, 0.001, len(frag)))
            it.extend(w / w.max())
            off.append(len(mz))
            meta["prec"].append(mass[s] + 1.00728)
            meta["ce"].append(ce)
            meta["ne"].append(1)
            meta["add"].append(0)
            meta["pol"].append(1)
            meta["inst"].append(int(rng.integers(0, 2)))
            meta["lib"].append(int(rng.integers(0, 2)))
            meta["struct"].append(s)
    arrays = {"spec_mz": np.array(mz, np.float32), "spec_int": np.array(it, np.float16),
              "spec_off": np.array(off, np.int64), "spec_prec": np.array(meta["prec"]),
              "spec_ce": np.array(meta["ce"], np.float32), "spec_ne": np.array(meta["ne"], np.int8),
              "spec_add": np.array(meta["add"], np.int8), "spec_pol": np.array(meta["pol"], np.int8),
              "spec_inst": np.array(meta["inst"], np.int8), "spec_lib": np.array(meta["lib"], np.int8),
              "spec_struct": np.array(meta["struct"], np.int32)}
    ik14 = np.array([f"S{k:013d}" for k in range(n_struct)])
    return arrays, ["enveda-180", "gnps"], sf, np.zeros(n_struct, bool), ik14


def main(argv: list[str] | None = None) -> Path:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", type=Path, default=None)
    ap.add_argument("--arm", default="base", choices=sorted(ARMS))
    ap.add_argument("--bundle", type=Path, default=None)
    ap.add_argument("--data", type=Path, default=None, help="casmi-fwd-data directory")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--max-steps", type=int, default=None)
    ap.add_argument("--synthetic", action="store_true", help="tiny synthetic data (tests)")
    args = ap.parse_args(argv)
    cfg = load_config(args.config) if args.config else Config()
    cfg = cfg.replace(**ARMS[args.arm])
    t0 = time.time()
    if args.synthetic:
        arrays, libs, sf, in_np, ik14 = synthetic(cfg)
    else:
        arrays, libs = load_bundle(args.bundle)
        z = np.load(args.data / "train_struct.npz", allow_pickle=False)
        sf = F.StructFeats(z["off"].astype(np.int64), z["idx"].astype(np.int32),
                           z["val"].astype(np.float32), z["desc"].astype(np.float32),
                           z["ok"].astype(bool))
        in_np, ik14 = z["in_np"].astype(bool), z["ik14"].astype(str)
        import pandas as pd  # noqa: PLC0415

        bik = pd.read_parquet(args.bundle / "structures.parquet", columns=["ik14"])["ik14"]
        if len(bik) != len(ik14) or not (bik.astype(str).to_numpy() == ik14).all():
            raise SystemExit("train_struct.npz rows do not match the bundle's structures "
                             "(wrong bundle version?)")
    if len(sf) <= int(arrays["spec_struct"].max()):
        raise SystemExit("structure features do not cover the bundle structures")
    st = arrays["spec_struct"].astype(np.int64)
    val_struct = F._hash_mod(list(ik14), cfg.fwd_val_mod) == 0
    if args.synthetic:
        val_struct = np.arange(len(sf)) % 5 == 0
    train_mask = sf.ok[st] & ~val_struct[st]
    vrows = np.flatnonzero(sf.ok[st] & val_struct[st])
    if len(vrows) > 8192:
        vrows = vrows[np.linspace(0, len(vrows) - 1, 8192).astype(np.int64)]
    w = F.sampling_weights(arrays["spec_lib"], st, libs, in_np, cfg)
    share = {lib: float(w[(arrays["spec_lib"] == i) & train_mask].sum()) for i, lib in
             enumerate(libs)}
    log.info("arm %s: %d spectra, %d sampleable, %d val spectra (%d val structures); "
             "load %.0f s; shares %s", args.arm, len(st), int(train_mask.sum()), len(vrows),
             int(val_struct.sum()), time.time() - t0,
             {k: round(v, 3) for k, v in share.items()})
    spec = F.FwdSpec.from_config(cfg)
    info = {"arm": args.arm, "n_spectra": int(len(st)), "n_train_spectra": int(train_mask.sum()),
            "n_val_spectra": int(len(vrows)), "n_val_structures": int(val_struct.sum()),
            "lib_shares_effective": share, "bundle": str(args.bundle), "data": str(args.data)}
    path = F.train(arrays, sf, train_mask, vrows, w, args.out, cfg, spec, args.device,
                   args.minutes, args.max_steps, info)
    log.info("wrote %s (%.1f min)", path, (time.time() - t0) / 60)
    return path


if __name__ == "__main__":
    main()
