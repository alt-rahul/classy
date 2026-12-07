"""Wait for bank v1 LOCALLY (no Kaggle API): exits 0 once main's single fetcher has landed the output.

Main runs the only Kaggle poller for casmi26-0527-bank-v1 (make_rrf_bank.py wait --fetch, every 180 s), which
fetches into dist/kaggle/output/casmi26-0527-bank-v1_v1 and then appends "--- wait exited rc=<n>" to
logs/rrf_push_bank_v1.log. Agents must NOT poll bank-v1 through the API (12-07 18:00 429 storm); run this instead:

    python scripts/wait_bank_local.py [--every 120] [--max-h 12]

Exit 0: output landed (rc=0). Exit 2: the fetcher exited non-zero (read the log). Exit 3: timed out.
"""
import argparse
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "logs/rrf_push_bank_v1.log"
OUT = ROOT / "dist/kaggle/output/casmi26-0527-bank-v1_v1"

ap = argparse.ArgumentParser()
ap.add_argument("--every", type=float, default=120.0)
ap.add_argument("--max-h", type=float, default=12.0)
a = ap.parse_args()
t0 = time.time()
while time.time() - t0 < a.max_h * 3600:
    txt = LOG.read_text(errors="replace") if LOG.exists() else ""
    m = re.findall(r"--- wait exited rc=(\d+)", txt)
    if m:
        rc = int(m[-1])
        print(f"bank-v1 fetcher exited rc={rc}; output dir exists: {OUT.exists()}", flush=True)
        sys.exit(0 if rc == 0 and OUT.exists() else 2)
    time.sleep(a.every)
print("timed out waiting for bank-v1", flush=True)
sys.exit(3)
