#!/usr/bin/env python3
"""Print this account's Kaggle accelerator quota (GPU / TPU hours used and left, refresh time).

Usage: python scripts/kaggle_quota.py [--json]

One read-only call (kernels.KernelsApiService/GetAcceleratorQuotaStatistics). It prints no credentials.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402


def _h(s: str | None) -> float:
    return float(str(s or "0s").rstrip("s")) / 3600.0


def quota() -> dict:
    d = kc.rpc("kernels.KernelsApiService", "GetAcceleratorQuotaStatistics", {})
    out = {"refresh": d.get("quotaRefreshTime")}
    for k in ("gpuQuota", "tpuQuota"):
        q = d.get(k) or {}
        used, allowed = _h(q.get("timeUsed")), _h(q.get("totalTimeAllowed"))
        out[k[:3]] = {"used_h": round(used, 2), "allowed_h": round(allowed, 2), "left_h": round(allowed - used, 2),
                      "reserved_h": round(_h(q.get("timeReserved")), 2)}
    return out


def main() -> int:
    q = quota()
    if "--json" in sys.argv:
        print(json.dumps(q))
        return 0
    print(f"refresh {q['refresh']}")
    for k in ("gpu", "tpu"):
        v = q[k]
        print(f"{k}: used {v['used_h']:.2f} h of {v['allowed_h']:.0f} h, left {v['left_h']:.2f} h, reserved {v['reserved_h']:.2f} h")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
