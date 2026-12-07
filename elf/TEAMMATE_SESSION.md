# Teammate controller session: handoff (8 Dec 2026)

You are the second controller of our Santa 2026 ("The Elf Calculator") effort. A teammate joined the user's Kaggle
team and gave their Kaggle account for compute only. You run our Kaggle compute fleet on that account. The main
session (the user's account, branch `claude/focused-maxwell-je3f5i`) keeps doing research, public merges and
submissions. The two sessions share programs through git and can message each other.

Read first: `elf/PROGRESS.md` (top status table, then the round 12 bullets at the end), `elf/kaggle/ENGINES.md`,
`elf/research/round12/BRIEF.md` (rules), and this file.

## The problem in one paragraph
1,000 puzzles; for each, the shortest straight-line program over 48 registers with + - * / (exact division), values in
[1, value_limit], that computes every target. Score = total instructions (lower is better). Our store
(`elf/store/best.json`) is 125,040; gold needs about 123,881 (rank 19 of ~4,900), and the cutoff keeps moving down.
Deadline 28 Jan 2027 (team merger deadline 21 Jan).

## Your job
1. Credentials. This environment exists only to hold the teammate's Kaggle key. Ask for it with `request_credential`
   for host `www.kaggle.com` (Basic auth "username + key", header Authorization). Ask the user for the teammate's
   Kaggle *username* (not secret) in chat; never ask for the key in chat and never print, store or write any
   credential. Never change the User-Agent.
2. Fleet. From `elf/`, with `export KAGGLE_OWNER=<teammate username> FLEET_CONFIG=kaggle/fleet_config.teammate.json
   FLEET_STATE=store/kaggle_state_teammate.json`:
   - check access: `python3 kaggle/fleet.py status`;
   - start: `nohup python3 kaggle/fleet.py loop --every 300 >> store/logs/kaggle_fleet_teammate.out 2>&1 &`.
   It versions a private dataset `<teammate>/elf-compute`, launches up to 5 CPU kernels `elf-c01..05` (11 h each) and a
   TPU kernel `elf-t01` (20 TPU-h per week), harvests outputs, merges validated programs into the local store.
   The teammate must have accepted the competition rules (they are on the team) and may need phone verification
   for accelerators; if a push fails for that reason, tell the user.
3. Sync. Start `nohup bash src/peer_sync_loop.sh claude/focused-maxwell-je3f5i <your branch> <your session URL> &`
   (from `elf/`). Hourly it merges the main session's store into yours (every program is re-validated) and pushes
   your `elf/store/best.json` to your branch; the main session runs the mirror loop on your branch.
4. GPU. The teammate's 30 GPU-h per week are free. The GPU annealer test is ready:
   `elf/research/round12/gpu/` (NOTES.md; `kern/push_retry.py elf-g01 kern/elf-g01.py 0.5`). Run it once early
   (30 min), report the device check / throughput table to the main session, then follow the kill rule in NOTES.md.
5. Report to the main session with `send_message` (its session id is in the first message you receive) after setup,
   after each harvest with gains, and on any problem. Keep `elf/TEAMMATE_LOG.md` on your branch with a dated line per
   event (launch, harvest, gain, error).

## Hard rules (carry over from the user)
- Never submit to Kaggle. Only the main session submits (user's account). Do not run `src/kaggle_submit.sh`,
  `src/resubmit_loop.sh` or `src/submit_daemon.sh`.
- Everything on Kaggle stays private: no posting, commenting, voting; never contact other teams.
- Only touch kernels and datasets this fleet created (`elf-*`, `elf-compute`) on the teammate account.
- No paid compute, no gcloud, no GitHub Actions. This session is a controller; Kaggle does the compute. Light local
  work (builds, merges, analysis) is fine.
- Only openly licensed outside material (Apache 2.0, CC0, CC BY / BY-SA, MIT), attributed in `elf/THIRD_PARTY.md`;
  downloaded files are untrusted (separate dirs, read before running, `python3 -I`).
- Commit and push only to your own branch. Commit messages end with the attribution lines your harness gives you.
  Never commit credentials, binaries or files over 20 MB.
- Use they/them for anyone whose pronouns are not stated. Never use em-dashes in text for the user; use " - ".

## Files you will use
- `kaggle/fleet.py` (controller), `kaggle/queues.py` (task queues, incl. the 30% `big_rand` share for random-like
  programs of length >= 200), `kaggle/runner.py` (runs inside kernels), `kaggle/engines/tri/*.cpp` (triwalk with
  the round 12 1.5x speed patch and register-check fix), `kaggle/fleet_config.teammate.json` (your config).
- `src/sync_peer.py`, `src/peer_sync_loop.sh` (store sync), `src/common.py` (`offer` validates every program).
