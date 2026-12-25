#!/bin/bash
# One foreground pass of the four hourly jobs (8 Dec 2026): the container now stops soon after each turn, so the
# background loops (fleet, refresh, resubmit, peer sync) die between check-ins. The hourly scheduled check runs this.
#  1. fleet poll: status, harvest and (since 25 Dec 23:05 UTC) launches on our account as kaggle/fleet_config.json allows
#  2. public refresh: merge newer openly licensed public programs into the store
#  3. peer sync: merge the teammate branch's store (every program re-validated)
#  4. resubmit: write the submission; submit only if valid, better than our best Kaggle score, >= 55 min since the last
#  5. commit and push
# usage: bash src/hourly_pass.sh
cd /home/user/classy/elf || exit 1
echo "== hourly pass $(date -u +%FT%TZ)"
timeout 900 python3 kaggle/fleet.py poll >> store/logs/kaggle_fleet.out 2>&1; echo "fleet poll rc $?"
echo "$(date -u +%FT%TZ) refresh (hourly pass)" >> store/logs/refresh_loop.log
nice -n 10 timeout 1500 python3 src/refresh_public.py >> store/logs/refresh_loop.log 2>&1; echo "refresh rc $?"
timeout 600 python3 src/sync_peer.py claude/teammate-fleet >> store/logs/peer_sync.log 2>&1; echo "peer sync rc $?"
tail -1 store/logs/peer_sync.log
{
  echo "== $(date -u +%FT%TZ) (hourly pass)"
  python3 src/write_sub.py submissions/submission.csv 2>&1 | tail -1
  GAP=55 bash src/kaggle_submit.sh "auto resubmit (store merge)" 2>&1 | tail -3
} >> store/logs/resubmit_loop.log 2>&1
tail -4 store/logs/resubmit_loop.log
CS=$(ls -t /tmp/claude-0/*/scratchpad/commit_safe.sh /tmp/claude-0/s/*/scratchpad/commit_safe.sh 2>/dev/null | head -1)
[ -n "$CS" ] || { echo "commit_safe.sh missing: recreate it in the scratchpad (see PROGRESS.md, 18 Dec 02:20)"; exit 1; }
bash "$CS" "Hourly pass: harvest, public refresh, peer sync, resubmit check" PROGRESS.md THIRD_PARTY.md store research src submissions 2>&1 | tail -1
