#!/bin/bash
# User-approved (7 Dec 2026): resubmit the merged store whenever it beats our best Kaggle score.
# Every hour: write the submission from the store, then src/kaggle_submit.sh submits only if it is valid,
# strictly better than our best Kaggle score, nothing is pending, and >= GAP minutes (300) since the last submission.
# Stop: touch src/STOP_RESUBMIT
cd /home/user/classy/elf
LOG=store/logs/resubmit_loop.log
while true; do
  [ -f src/STOP_RESUBMIT ] && { echo "$(date -u +%FT%TZ) STOP_RESUBMIT found, exiting" >> $LOG; exit 0; }
  {
    echo "== $(date -u +%FT%TZ)"
    python3 src/write_sub.py submissions/submission.csv 2>&1 | tail -1
    GAP=300 bash src/kaggle_submit.sh "auto resubmit (store merge)" 2>&1 | tail -3
  } >> $LOG 2>&1
  sleep 3600
done
