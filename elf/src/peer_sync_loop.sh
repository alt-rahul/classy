#!/bin/bash
# Two controller sessions share programs through git (8 Dec 2026). Hourly: merge the peer branch's store into ours
# (src/sync_peer.py re-validates every program), then commit and push our own store so the peer can read it.
# usage: bash src/peer_sync_loop.sh <peer-branch> <own-branch> <session-url>     stop: touch src/STOP_PEER_SYNC
cd "$(dirname "$0")/.." || exit 1
PEER=$1; OWN=$2; SESS=$3; LOG=store/logs/peer_sync.log
while true; do
  [ -f src/STOP_PEER_SYNC ] && { echo "$(date -u +%FT%TZ) STOP_PEER_SYNC found, exiting" >> $LOG; exit 0; }
  python3 src/sync_peer.py "$PEER" >> $LOG 2>&1
  if ! git diff --quiet -- store/best.json; then
    git add store/best.json && git commit -q -m "Store sync (automatic, hourly)" \
      -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Claude-Session: $SESS" >> $LOG 2>&1
    for i in 1 2 3 4; do git push -q origin "$OWN" >> $LOG 2>&1 && break; sleep $((2 ** i)); done
  fi
  sleep 3600
done
