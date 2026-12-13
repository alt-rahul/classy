# gpud2 trial: one Kaggle GPU kill test (request for the teammate operator)

The user approved ONE trial of the GPU engine `gpud2`: a smoke session (about 25 min), then one 9 h kill-test
session, on one GPU slot of the teammate fleet. Nothing else changes. Do not run a second 9 h session, change the
engine flags or widen the profile without the user's go-ahead.

`gpud2` is Nagi's public CUDA depth-2 oracle walk (nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190,
Apache 2.0, built on goodpjw2008's triwalk), adapted by us to the elf protocol. Each 150 s run takes one puzzle and
walks it with 4 OpenMP chains that share one T4/P100 oracle. Every program is replayed exactly in the engine
(at most 48 registers, value limits, all targets) before it counts, and the runner and the fleet validate it again.
Details: `kaggle/engines/NOTICE_engines.md`, `research/round14/frontier/NOTES.md` section 5.3, local tests in
`research/round14/gpud2/`.

## 1. Prerequisites

- Merge into the teammate branch: `kaggle/engines/gpud2/` (`gpud2.cu`, `gpud2_engine.hpp`, `gpud2_build.sh`),
  `kaggle/runner.py` (an opt-in `log_engine` helper, used only by engines that set `log_tag`; no other engine sets it),
  `kaggle/engines/NOTICE_engines.md`, `THIRD_PARTY.md`.
- The next poll sees a new engine fingerprint and re-versions the dataset, then waits for it to be ready. Launches
  wait if the log says `dataset not ready after 10 min; Kaggle launches wait for the next cycle`.
- Existing profiles are unaffected: a kernel compiles only its own profile's `engines`, so no CPU, TPU or other GPU
  kernel ever builds gpud2.

## 2. Profile

Add this under `"profiles"` in `kaggle/fleet_config.teammate.json` (same text as
`research/round14/gpud2/profile_tasks_gpud2.json`). Keep it there until the 9 h session is harvested.

```json
"tasks_gpud2": {
 "mode": "tasks",
 "accelerator": "gpu",
 "budget_s": 32400,
 "workers": 1,
 "min_len": 0,
 "min_task_s": 60,
 "fresh_share": 0,
 "parity": null,
 "skip_classes": [],
 "max_tasks": 400,
 "overfill": 1.2,
 "engines": [
  {
   "name": "gpud2",
   "kind": "elf",
   "main": "gpud2.cu",
   "includes": ["gpud2_engine.hpp", "gpud2_build.sh"],
   "bin": "gpud2",
   "compile": ["bash", "{src}/gpud2_build.sh", "gpu", "{exe}", "{src}"],
   "secs": 150,
   "args": ["--chains", "4", "--horner", "1"],
   "log_tag": "[GPUD2]",
   "queues": []
  }
 ],
 "big_rand": {"share": 0},
 "hot_rand": {"share": 0},
 "mid_rand": {"min_len": 150, "max_len": 180, "share": 1.0, "engine": "gpud2", "secs": 150}
}
```

What it does: one worker (the engine runs its own 4 threads and the GPU), every task goes to random-like puzzles of
150 to 179 instructions, both parities; fresh, hot_rand, big_rand and lineage work are off (`min_len` 0 keeps the
fresh queue untouched). With the teammate config and our current store this plans 138 tasks on 138 puzzles; over 9 h
the runner cycles the list about 1.6 times, and a puzzle that gains is re-queued hot. 150 s per task matches the
run length behind the 9-15 expectation (goodpjw's 1.7% per-run yield on 150-179) and keeps the start-up cost
(CUDA init, 512 MB Bloom filter) under about 2% of a run. The profile `budget_s` is not used for accel slots; the
accel entry's `budget_s` sets the session length.

## 3. Smoke session (about 25 min)

In `accel_slots`, change the existing GPU entry to keep only `elf-g11`, and add a smoke entry for `elf-g12`:

```json
{"prefix": "elf-g", "slots": ["elf-g11"], "max": 1, "accelerator": "gpu", "profile": "tasks_gpu", "weekly_hours": 29, "reserve_hours": 0.5, "budget_s": 28200, "min_budget_s": 7200},
{"prefix": "elf-g", "slots": ["elf-g12"], "max": 1, "accelerator": "gpu", "profile": "tasks_gpud2", "weekly_hours": 29, "reserve_hours": 0.5, "budget_s": 1500, "min_budget_s": 1800}
```

- If `elf-g12` is busy with a `tasks_gpu` session, it finishes and is harvested as usual; the smoke session launches
  on the first poll after that.
- Wait for `launched elf-g12 v<N> [tasks_gpud2/gpu]: ...` in the fleet log, then delete the smoke entry at once, so
  it does not launch again. Never leave an entry with `"slots": []`: an empty list falls back to prefix names
  (`elf-g01`, `elf-g02`).

## 4. Smoke checks

After `harvested elf-g12 v<N> [tasks_gpud2] ...`, open
`store/kaggle_out_<owner>/elf-g12_v<N>/kernel_log.json` (`store/kaggle_out/` for the main account) and check:

- `built engines ['gpud2']`.
- One line per run, for example (from the local CPU test):
  `[GPUD2] scored_0508 180 -> 178 vset 178 dev=cpu-oracle chains=4 calls=211 acc=17 drop=10 kinds=3/2/2/4/1/5 qms=228.6 strong=0/0 invalid=0 minJ=0.687 dt=40.9s`.
  On Kaggle, `dev=` must name the GPU (`Tesla_T4_cc7.5` or `Tesla_P100-PCIE-16GB_cc6.0`). This line is the proof
  that the GPU is in use: the GPU build has no CPU fallback.
- `qms` (mean ms per oracle query) in the tens (upstream measured 20-35 ms on a T4; ours adds the Horner kernel),
  `calls` in the hundreds or more per 150 s run, `dt` close to 150 s.
- `kinds=a/b/c/d/e/h`: accepted rebuilds per probe shape; the last one (Horner) should be non-zero on some runs.
- `invalid=0` on every line. Any non-zero value: stop and report (the bad program is dropped, but it means a bug).
- No `[GPUD2] <puzzle>: exit ...` or `[GPUD2] <puzzle>: timeout` lines.
- About 8 runs (25 min minus the nvcc build of 1 to 2 min). A gain is not expected in the smoke run.

Failure looks like `compile gpud2 failed, engine dropped: ... GPUD2 BUILD FAILED: <reason>` and then
`no engine could be built`. The excerpt shows the nvcc version, the `nvidia-smi:` line and the gencode flags. Reasons:
`nvcc not found`, `nvcc compile`, or `GPU self-test` (no GPU attached, or a driver older than the image's nvcc).
Report the excerpt to the user; do not go on to the 9 h session.

## 5. Kill-test session (9 h)

Only after a clean smoke run, add:

```json
{"prefix": "elf-g", "slots": ["elf-g12"], "max": 1, "accelerator": "gpu", "profile": "tasks_gpud2", "weekly_hours": 29, "reserve_hours": 0.5, "budget_s": 32400, "min_budget_s": 33300}
```

- It launches only when 9.25 h of weekly GPU quota are left after the 0.5 h reserve and the rest of any running GPU
  session. If not, the fleet skips it without a log line; `accel_quota` in the fleet state shows the quota.
- After `launched elf-g12 v<N> [tasks_gpud2/gpu]: ... budget 9.00 h`, delete this entry and restore the original:
  `{"prefix": "elf-g", "slots": ["elf-g11", "elf-g12"], "max": 2, ...}` with `tasks_gpu`. The running session is
  still polled and harvested; `elf-g12` goes back to `tasks_gpu` after the harvest.
- During the session its 138 puzzles are busy for other kernels.

## 6. Kill rule

Read `kernel gain G` on the line `harvested elf-g12 v<N> [tasks_gpud2] (<status>): kernel gain G, merged gain M ...`
(the same number is `gain` in the kernel stats and `engine_totals.gpud2.gain_kernel` in the state).

- G <= 3: kill. Remove the profile and report.
- G in 4 to 8: report and wait for the user.
- G >= 9: in the expected 9-15 range; report and wait for the user. Do not launch a second session yourself.

Report: G, M, number of runs, total `invalid`, median `qms`, the sum of Horner hits (last `kinds` number), the GPU
name, and the kernel log path.
