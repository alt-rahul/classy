# Pause state (2026-11-28 ~01:00 UTC, paused at the user's request)

The full progress record, lessons and next steps are in `docs/PROGRESS.md` (read it first). This file only lists per-package resume points.

| Package | State when stopped | How to resume |
|---|---|---|
| R8 ranker (R5 + R8) | v1 shipped (casmi-inference v4, #5, board 0.346 vs P(A) 0.483). Encoder join measured (+0.0096), decided ON. Full-panel feature build shard 1 was running on Kaggle (ETA about 03:15 UTC). | See EXPERIMENTS.md "R8 state at pause". First re-evaluate under P(A0) (PROGRESS.md section 3), then retrain with encoder + full panel, package casmi-inference v5. |
| R13 virtual-analog tier | Tier built. Windows kernels `casmi-va-build-win-0..3` were pushed at about 00:10 UTC with a 10.5 h budget. | See R13_VA.md "State at pause": fetch the windows, run `pools` and `evalpools`, then have R8 score VA rows on C3h/C3e. |
| A2 fork merge | Kernels v4 ("b, else a") and v5 ("a", rank 2 at p >= 0.2) of `casmi26-a2-fork-merge`. v5 was building at pause time; per the RUNBOOK rule it is the one to submit. | Check SUBMISSIONS.md for whether v5 went in. Re-run `scripts/sim_fork_merge.py --source r8` without the C2-PC cell before any further merge choice. |
| R4 encoder | Done (E1, tta). e2 dropped. Scores are in `data/processed/encoder/`. Checkpoint is in Kaggle dataset casmi-encoder-models (109 MB, not in git). | Nothing to resume. |
| R2 external libraries | Done, OFF (no proxy gain). Dataset casmi-extlib v1. | Nothing to resume; switch on via configs/r2_extlib.yaml if a board test is wanted. |
| R1 validation | C2-PC cell shown not to transfer (PROGRESS.md section 3). | Build P(A0) or an NP-like C2-PC cell (top priority). |
