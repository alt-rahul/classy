"""Kaggle GPU job of the forward MS/MS model (FABLE_INTEL_1207 X3): push locally, run in the kernel.

Local (publishes nothing itself; publish code and data first with scripts/kaggle_job.py code and
scripts/kaggle_publish.py)::

    python scripts/kaggle_fwd.py push -- --slug casmi-fwd-train --code casmi-fwd-code \\
        --dataset casmi-encoder-bundle --dataset casmi-fwd-data --gpu --timeout-hours 3 \\
        --cmd 'python "$CODE/scripts/kaggle_fwd.py" run --arms base,big --minutes 40'

``push`` forwards every argument after ``--`` to ``scripts/kaggle_job.py push`` and only adds
``machineShape = NvidiaTeslaT4`` (T4 x2) to GPU SaveKernel requests (kaggle_job.py does not
expose the machine shape). Kernels stay PRIVATE with internet off (kaggle_job.py defaults).

In the kernel, ``run`` trains each arm with scripts/train_fwdmodel.py (arm i on GPU i mod
n_gpus, arms on different GPUs in parallel) and then scores the evaluation tables with
scripts/eval_fwdmodel.py score; outputs land in ``$WORK/fwd/<arm>/`` (fwd_model.npz,
train_log.csv, summary.json, scores/) with logs in ``$WORK/fwd/<arm>.log``.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _gpus() -> int:
    try:
        r = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=60)
        return sum(1 for ln in r.stdout.splitlines() if ln.startswith("GPU"))
    except (OSError, subprocess.SubprocessError):
        return 0


def _launch(cmds: list[tuple[str, list[str], Path]]) -> list[int]:
    procs = []
    for gpu, cmd, logp in cmds:
        env = dict(os.environ)
        if gpu != "":
            env["CUDA_VISIBLE_DEVICES"] = gpu
        logp.parent.mkdir(parents=True, exist_ok=True)
        fh = open(logp, "a", buffering=1)
        print(f"$ CUDA_VISIBLE_DEVICES={gpu} {' '.join(cmd)}  > {logp}", flush=True)
        procs.append((subprocess.Popen(cmd, env=env, stdout=fh, stderr=subprocess.STDOUT), fh))
    rcs = []
    for p, fh in procs:
        rcs.append(p.wait())
        fh.close()
    return rcs


def cmd_run(args: argparse.Namespace) -> int:
    work = Path(os.environ.get("WORK", "/kaggle/working"))
    bundle = Path(os.environ["DS_CASMI_ENCODER_BUNDLE"])
    data = Path(os.environ["DS_CASMI_FWD_DATA"])
    arms = [a for a in args.arms.split(",") if a]
    n = _gpus()
    print("gpus", n, "arms", arms, flush=True)
    dev = "cuda" if n > 0 else "cpu"
    py = sys.executable
    t0 = time.time()
    waves = [arms[i:i + max(n, 1)] for i in range(0, len(arms), max(n, 1))]
    rc_all = 0
    for wave in waves:
        cmds = []
        for i, arm in enumerate(wave):
            out = work / "fwd" / arm
            cmd = [py, str(HERE / "train_fwdmodel.py"), "--arm", arm, "--bundle", str(bundle),
                   "--data", str(data), "--out", str(out), "--device", dev,
                   "--minutes", str(args.minutes)]
            cmds.append((str(i) if n > 0 else "", cmd, work / "fwd" / f"{arm}.log"))
        rcs = _launch(cmds)
        print(f"[{(time.time() - t0) / 60:.1f} min] train {wave} -> {rcs}", flush=True)
        cmds = []
        for i, (arm, rc) in enumerate(zip(wave, rcs)):
            model = work / "fwd" / arm / "fwd_model.npz"
            if rc != 0 or not model.exists():
                rc_all = 1
                continue
            cmd = [py, str(HERE / "eval_fwdmodel.py"), "score", "--model", str(model),
                   "--data", str(data), "--bundle", str(bundle),
                   "--out", str(work / "fwd" / arm / "scores"), "--device", dev,
                   "--sigmas", args.sigmas, "--inst", args.inst]
            cmds.append((str(i) if n > 0 else "", cmd, work / "fwd" / f"{arm}.log"))
        rcs2 = _launch(cmds)
        rc_all |= int(any(rcs2))
        print(f"[{(time.time() - t0) / 60:.1f} min] score {wave} -> {rcs2}", flush=True)
    for arm in arms:
        logp = work / "fwd" / f"{arm}.log"
        if logp.exists():
            print(f"---- tail {logp.name}")
            print("".join(logp.read_text(errors="replace").splitlines(True)[-25:]))
    return rc_all


def cmd_push(rest: list[str]) -> int:
    sys.path.insert(0, str(HERE))
    import kaggle_common as kc  # noqa: PLC0415
    import kaggle_job as kj  # noqa: PLC0415

    orig = kc.rpc

    def rpc(service, method, body, *a, **kw):  # noqa: ANN001
        if method == "SaveKernel" and body.get("enableGpu"):
            body = dict(body, machineShape="NvidiaTeslaT4")
        return orig(service, method, body, *a, **kw)

    kc.rpc = rpc
    return kj.main(["push"] + rest)


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "push":
        rest = sys.argv[2:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        return cmd_push(rest)
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arms", default="base,big")
    r.add_argument("--minutes", type=float, default=40.0)
    r.add_argument("--sigmas", default="0,0.005,0.01,0.02")
    r.add_argument("--inst", default="measured,qtof")
    sub.add_parser("push")
    args = ap.parse_args()
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
