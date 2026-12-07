"""Shared GPU-slot check for all agents (Kaggle allows us about 2 concurrent GPU sessions).

Usage:
    python scripts/gpu_slots.py            # list our casmi kernels that are RUNNING or QUEUED
    python scripts/gpu_slots.py --free     # exit 0 if fewer than 2 are RUNNING/QUEUED, else exit 1

Protocol (docs/AGENT_RULES.md, "GPU leases"):
- Before pushing a GPU kernel, run `python scripts/gpu_slots.py --free`. If it exits 1, wait (poll at most
  every 180 s) instead of pushing; never delete another agent's kernel.
- Also write logs/gpu_lease/<slug> with one line "<agent> <push time UTC> <expected minutes>" before the push
  and delete it when the kernel is COMPLETE/ERROR. The lease files are a courtesy log; Kaggle's status is truth.
- Never list, touch or count elf-* kernels (another project).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402

MAX_SLOTS = 2


def busy_kernels(own: str, page_size: int = 40) -> dict[str, str]:
    ks = kc.rpc("kernels.KernelsApiService", "ListKernels",
                {"group": "PROFILE", "user": own, "pageSize": page_size,
                 "sortBy": "DATE_RUN"}).get("kernels", [])
    out: dict[str, str] = {}
    for k in ks:
        slug = (k.get("ref") or "").split("/")[-1]
        if not slug or slug.startswith("elf-") or not slug.startswith("casmi"):
            continue
        try:
            st = kc.kernel_status(own, slug)[0] or "QUEUED"
        except kc.KaggleError as exc:  # deleted kernels etc.
            msg = str(exc)
            if "404" in msg:  # deleted or never ran: not busy
                continue
            # fail safe (12-07 17:45): a 429 / 5xx / timeout leaves the status unknown; a kernel we cannot read
            # counts as busy, so a rate limit never makes a busy slot look free
            st = f"UNKNOWN ({msg[:40]})"
            out[slug] = st
            continue
        if st.upper() in ("RUNNING", "QUEUED"):
            out[slug] = st
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--free", action="store_true")
    ap.add_argument("--page-size", type=int, default=25)
    a = ap.parse_args()
    own = kc.owner()
    busy = busy_kernels(own, a.page_size)
    for s, st in busy.items():
        print(f"{st:8s} {s}")
    leases = sorted(p.name for p in (Path(__file__).resolve().parent.parent / "logs/gpu_lease").glob("*"))
    print(f"busy {len(busy)}/{MAX_SLOTS}; leases: {', '.join(leases) or '-'}")
    if a.free:
        return 0 if len(busy) < MAX_SLOTS else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
