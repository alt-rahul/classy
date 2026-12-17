# slowcool trial: fleongg's slow-cooling annealer on the CPU fleet (request for the teammate operator)

Run fleongg's open-source slow-cooling annealer ("slowcool") on the five CPU slots `elf-c01` to `elf-c05`, starting
with the relaunch after the current kernels finish (about 04:50 UTC on 18 Dec). One kill test after the first full
round; if it passes, keep going on the untried puzzle list for at most 5 days, then stop. Do not change the recipe,
widen the profile or use other slots without the user's go-ahead.

What it is: fleongg's grand-canonical annealer `gcg.cpp` (Kaggle dataset
fleongg/santa-2026-slow-cooling-engine-and-programs v2, Apache 2.0), unchanged, run with their published recipe:
one slow cooling per seed from a rough start program, 8 seeds per puzzle, all but the best 2 stopped at 40%, the best
2 finished. Their own rate was 1.15 instructions per puzzle-pass on untried puzzles of 3.9-5 instructions per target
(research/round15/jump/NOTES.md sections 2, 4, 5). The rough starts are older programs of our own git history
(mostly the late-November store that the local bench used, and our own constructor's file), never the record.

## 1. Files (from the main branch)

Wait for the main session's message that `claude/focused-maxwell-je3f5i` is pushed. Then, on the teammate branch:

```bash
git fetch origin claude/focused-maxwell-je3f5i
# runner.py / queues.py / fleet.py must not differ except for the slowcool additions:
git diff HEAD origin/claude/focused-maxwell-je3f5i --stat -- elf/kaggle/runner.py elf/kaggle/queues.py elf/kaggle/fleet.py
git diff HEAD origin/claude/focused-maxwell-je3f5i -- elf/kaggle/runner.py elf/kaggle/queues.py | grep '^-[^-]'
git checkout origin/claude/focused-maxwell-je3f5i -- \
  elf/kaggle/engines/slowcool elf/kaggle/engines/NOTICE_engines.md elf/kaggle/ENGINES.md \
  elf/kaggle/runner.py elf/kaggle/queues.py elf/kaggle/slowcool elf/kaggle/requests/slowcool_trial.md \
  elf/research/round15/jump/data elf/research/round15/jump/NOTES.md
```

- `sc.py exclude` and `sc.py build` read `research/round15/jump/data/` (fleongg_tried.json, untried_zone_3.9-5.json).
- Do NOT run `sc.py build` on the teammate branch: it rebuilds queue.json from the git history of store/best.json,
  which a shallow clone lacks (it now refuses with fewer than 50 store versions). Use the committed queue.json.

- The `grep` line must print exactly one line, the old `-import csv, glob, json, ...` line of runner.py (the
  slowcool code is additive). `fleet.py` must show no difference. If anything else differs, the teammate branch has its own changes
  to these files: stop and ask the main session instead of overwriting them.
- `elf/kaggle/engines/slowcool/`: the vendored engine (14 files incl. `LICENSE`, unchanged) and our `slowcool_build.sh`.
- `elf/kaggle/slowcool/`: `sc.py` (operator tool), `queue.json` (509 puzzles with their start programs, best first),
  `exclude.json` (fleongg's puzzles), `profile_tasks_slowcool.json` (the profile of section 2).
- Existing profiles are unaffected: the slowcool path of runner.py runs only for an engine of kind `slowcool`, and
  `queues.build_tasks` branches only for a profile with a `slowcool` key.
- The next poll sees a new engine fingerprint (runner.py and the new engine files) and re-versions the dataset.
  Kernels that are already running keep their version. Launches wait while the log says
  `dataset not ready after 10 min; Kaggle launches wait for the next cycle`.

## 2. Profile and slot change

Add the profile under `"profiles"` in `elf/kaggle/fleet_config.teammate.json`, copied from
`elf/kaggle/slowcool/profile_tasks_slowcool.json` (the object `"tasks_slowcool": {...}`). Then set:

```json
"slot_profiles": {"elf-c01": "tasks_slowcool", "elf-c02": "tasks_slowcool", "elf-c03": "tasks_slowcool",
                  "elf-c04": "tasks_slowcool", "elf-c05": "tasks_slowcool"},
```

- This can be done any time before 04:50: `slot_profiles` is read at launch, so the running `tasks` kernels are
  harvested as usual and each slot relaunches on `tasks_slowcool` at the first poll after its harvest.
- Keep `budget_min_s` = `budget_max_s` = 39600 (11 h). The kernel fits the cooling time to its own budget.
- No other entry changes. GPU, TPU and local slots keep their profiles.

What the profile does: each kernel takes the next 9 puzzles of `queue.json` that are not excluded, not passed in a
harvested slowcool kernel and not held by a running slowcool kernel (so c01-c05 never overlap and later sessions
continue down the list). The kernel compiles `gcg.cpp` with `-march=x86-64-v4` if the CPU has AVX-512 (else
`x86-64-v3`), runs an 8 s self-checked smoke test (`GC_CHECK=1`; on failure it rebuilds with v3), and then per
puzzle: 8 seeds cooling for T seconds from the start program (4 processes at a time), each stopped at its first
checkpoint after 40% of T and ranked by `--finish 1`; the best 2 resume from their checkpoints to the end of T;
one 600 s reheat (`reheat.cfg`) for a result 1 to 3 above the record when time is left at the end. T is the longest
cooling in [2400, 3750] s whose planned schedule fits the budget: 3600 s for 9 puzzles in 11 h, i.e. 25
desktop-minutes x 2.4 (the 2.5 of NOTES section 4 would fit 8 puzzles). Every program is checked by the runner's
referee before it counts; `improved.csv` holds only valid programs strictly shorter than the record the kernel
started from, the shortest per puzzle, written as soon as found.

## 3. Refresh the exclusion before each launch round

fleongg publishes new puzzles over time; ishankarnick's `sources.csv` credits them. Before 04:50 and before each
later relaunch round (about every 11.3 h), from `elf/`:

```bash
python3 -I kaggle/slowcool/sc.py exclude      # one Kaggle API call (plain curl; the proxy adds the credential)
```

- It refuses to run between minutes :14 and :26 (the hourly job uses the API then); `--force` overrides. On HTTP
  429 it prints the Retry-After wait and leaves `exclude.json` unchanged: wait that long, then run it again.
- Without API access: download `sources.csv` (or the dataset zip) of ishankarnick/santa-2026-frontier-programs by
  hand and run `python3 -I kaggle/slowcool/sc.py exclude --zip <path>`.
- It prints the puzzles newly credited to fleongg and which of them were still in the queue. The change takes
  effect at the next launch (`exclude.json` is read at launch); a running kernel keeps its puzzles.
- To skip a puzzle by hand, add it to `"manual"` in `exclude.json`.

## 4. Launch checks

After `launched elf-c0N v<M> [tasks_slowcool]: 9 tasks on 9 puzzles ...` the kernel log
(`store/kaggle_out_<owner>/elf-c0N_v<M>/kernel_log.json` after harvest) should show:

- `built engines ['slowcool']`, then
  `[SC] smoke test (x86-64-v4 build): ok, exit 0, 1 programs (0 invalid): ... miss 0 ...` (v3 on AMD hosts).
- `[SC] 9 puzzles, 4 workers, cooling T = 3600 s (2.40 x 25 desktop-min), cut at 40%, keep 2 of 8 seeds; planned 9
  puzzles in 10.69 h of 10.87 h left; ...`
- Per seed `[SC] <puzzle> A seed <s>: cut at 1440 s (ck 1440 s) -> <len>`, per puzzle
  `[SC] <puzzle> at 40%: seeds [...] -> kept [...]`, then `B seed ... end after 2160 s -> <len>`, and
  `GAIN <puzzle> slowcool@slowcool <record> -> <len>` whenever a result is strictly below the record.
- At the end: `[SC] done: gain G on P puzzles; passes done 9, partial 0, not started 0; ...`.

Failure looks like `compile slowcool failed, engine dropped: ... SLOWCOOL BUILD FAILED: <reason>` followed by
`no engine could be built`, or `[SC] smoke test (...): FAILED, ...` and then
`[SC] smoke test after the AVX2 rebuild: FAILED, ...` (the kernel stops with `slowcool engine unusable on this
host`). The fleet then harvests a kernel with no work. Report the log excerpt to the main session. If every kernel
of the round fails, set the slots back to `"tasks"`; if only one host type fails (for example the AMD EPYC hosts,
which have no AVX-512), leave the others running.

## 5. Harvest and status

Harvest is the normal `fleet.py poll`: the kernel writes the usual tasks-mode `improved.csv`
(`id,len,base_len,engine,credits,program`, engine `slowcool@slowcool`) and `stats.json` (mode `tasks`, arm
`slowcool@slowcool`, plus a `slowcool` section with the per-puzzle seeds, kept seeds, end lengths and the lists
`done` / `partial` / `not_started`). Every program is validated again and merged through `offer` as usual, and the
output directory (committed as usual) is what tells later launches which puzzles are done.

```bash
FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json \
  python3 kaggle/slowcool/sc.py status
```

prints the queue (done / running / left), each harvested slowcool kernel (merged gain, kernel gain, CPU-h, T,
passes), the kill-test verdict and the next 9 puzzles. `sc.py dryrun --slots 5` shows the next kernels' puzzles,
starts and T without pushing anything (same environment variables; it writes only under `kaggle/build/`).

## 6. Kill test and stop

- **Round 1** = the first 5 harvested `tasks_slowcool` kernels (one 11 h session on each of c01-c05, 45 puzzle
  passes, all in the 3.9-5 zone). Gross merged gain = the sum of `gain_store` of those 5 harvests (instructions
  strictly below the store at harvest time). `sc.py status` prints `KILL` or `CONTINUE`.
- **Kill if the gross merged gain is 5 or fewer**: set `slot_profiles` c01-c05 back to `"tasks"` (running slowcool
  kernels finish and are harvested normally) and report the status output to the main session.
- **Otherwise continue** on the queue for at most 5 days from the first launch (until about 04:50 UTC on 23 Dec),
  refreshing the exclusion before each round, then set the slots back to `"tasks"`. Stop earlier if the queue is
  exhausted (`sc.py status` shows `left 0`; launches then return no tasks and the slots sit idle) or if fleongg or a
  follower publishes most of the remaining puzzles (section 3 shows them).
- Throughput: 5 kernels x 9 puzzles per 11.3 h, about 95 passes per day; the 96 puzzles of tier 1 (3.9-5 zone)
  take about one day, the 509 of the queue about 5.4 days.
