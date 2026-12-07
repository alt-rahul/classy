# Paused (2026-11-20 22:05 UTC)

State at pause: store and submissions/submission.csv at 133,862 (validated, invalid 0); best Kaggle score 133,862 (ref 58636021).

Stopped: the Kaggle compute agent, both round-5 research agents (research/round5/constructor, research/round5/structured), the submit daemon (src/submit_daemon.sh), the hourly public refresh (src/refresh_loop.sh), the Kaggle fleet controller (kaggle/fleet.py loop) and all local compute jobs.

Still on Kaggle: 5 private notebook sessions launched before the pause (slots elf-c01..c05 in store/kaggle_state.json; 4 x lever-B group rebuild with 3.5 h budgets, 1 x public LNS with 2.5 h). They end on their own by about 01:30 UTC; nothing new is launched while the controller is stopped. Their outputs stay on Kaggle and are harvested by the controller on resume.

Resume:
  cd /home/user/classy/elf
  nohup bash src/submit_daemon.sh > /dev/null 2>&1 &
  nohup bash src/refresh_loop.sh > /dev/null 2>&1 &
  nohup python3 kaggle/fleet.py loop --every 300 >> store/logs/kaggle_fleet.out 2>&1 &
Research notes to pick up from: research/round5/constructor/NOTES.md, research/round5/structured/NOTES.md.

## Resumed 2026-11-27 18:15 UTC
- Public merge (refresh_public.py) took the store from 133,862 to 127,239 (public frontier). Not submitted: the submission of a plain public merge was refused by the permission classifier, and the user asked for no trivial submissions. Submissions only when our own gains on top of the public frontier are substantial.
- submit_daemon.sh is NOT restarted (no automatic submissions). refresh_loop.sh (hourly merge) is running.
- Kaggle fleet: kaggle/STOP_LAUNCH present; last week's sessions harvested (lever B 0.6 per CPU-h, public engines 0): both retired.

## Paused again 2026-11-28 ~00:50 UTC (user: wrap up, session usage too high)
- Store 127,086 (public frontier via hourly merges; our own gains on top: 0). Nothing submitted since 20 Nov (133,862).
- Stopped: compute agent, local fleet loop and runner, refresh_loop.sh, all local experiments. Submit daemon stays off.
- Still on Kaggle (private, harvest on resume): elf-c01 v6 and elf-c02 v3 (CPU, 4.5 h, end ~04:00-04:20 UTC);
  elf-t01 (TPU, 7.83 h, queued for capacity since 22:53 UTC).
- Full state, history, failures, lessons and next steps: PROGRESS.md. Resume commands: PROGRESS.md section 2.

## Check-in 2026-12-07 ~02:00-02:30 UTC
- Harvested the 28 Nov kernels (50 merged over 445 CPU-h), public merge +1,955 -> store 125,081 (= public frontier).
- Leaderboard #10 123,642 (gap ~1,440). Fleet re-weighted to triwalk annealing + spare annealing; elf-t01 v2 (TPU)
  pushed and queued at 02:07 UTC; CPU slots blocked by casmi. Stop files set again. Details: PROGRESS.md sections 1, 7.
