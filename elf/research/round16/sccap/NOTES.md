# Round 16 - more useful CPU time for the slow-cooling annealer (direction "sccap")

Written under `research/round16/sccap/` only. Nothing deployed, pushed, submitted or committed; no Kaggle API call.
Kernel outputs and the teammate's config were read with `git show FETCH_HEAD:...` from `origin/claude/teammate-fleet`
(copies in `data/`). Local compute: about 3.5 CPU-hours, nice 10, at most 4 processes of mine.

**Caveat on every local number:** the container (4 cores, Intel Xeon "Sapphire Rapids" 2.1 GHz, AVX-512, 1 thread per
core, 15 GB) was shared with another agent's 4 annealer processes for the whole session, so 8 processes ran on 4 cores.
I therefore measured CPU time for fixed work (the engine's own test mode) instead of wall time, and interleaved the
variants. The container has no hyperthreads, so the hyperthread question was answered from the Kaggle logs instead.

## 0. Summary

| # | change | kind | gain | basis | confidence |
|---|---|---|---|---|---|
| A1 | TPU slot: slowcool profile, 224 workers, 49 puzzles, 65-minute session | config + 1 new profile | one session = about one whole fleet round (49 puzzle passes); about 3 sessions a week = **+20% passes** | hw blocks, planner, 3 cut sessions | medium (session count and g++ 14 untested) |
| A2 | GPU quota (30 h/week, shared by g11 and g12): slowcool on g11, drop g12 | config + 1 new profile | 2.6 kernel-rounds a week = **+3.5% passes**; AVX-512 build there is about 1.25x | hw blocks, state file, local build bench | medium-high |
| B1 | compiler: add clang++ as a candidate and pick the faster binary by a 10 s fixed-work run in the kernel | build script + ~15 driver lines | +5-10% moves/s if clang++ is on the image (locally 1.08x and 1.12x); x86-64-v3 is otherwise the best g++ choice, PGO adds nothing | local, shared machine, other CPU | low-medium |
| B2 | keep 4 processes per CPU kernel | none | 4 processes give 1.2-1.3x the work of 2 (range 1.0-1.4) | round-1 tail in all 5 kernels | medium; no case for a change |
| C1 | reheat every finished result, not only those 1-3 above the record (`reheat_lo: -99`) | config only | 0 to 1 per round; free (idle slots only). Measured: 0 of 9 reheats of below-record results improved | round 1 + 9 local reheats | medium that it is small |
| C2 | skip the B phase when all 8 seeds agree at the cut | ~4 driver lines | 3.6% of round-1 CPU, more on the smaller puzzles that come next | round 1 | medium-high |
| C3 | probe phase: 8 short coolings (0.1 T) first, full pass only if the seeds disagree | ~60 driver lines | about 30% less CPU on the remaining 419 puzzles (all under 128 instructions) than C2 alone. Locally: agreed puzzles reach the same value in a tenth of the cooling (7 of 8 seeds); unconverged ones are clearly worse at a quarter, so no blanket short T | round 1 + 6 puzzles locally | low-medium |
| C4 | second-pass queue (`repeat` switch) so that added capacity has work when the first pass ends (in about 4.5 days) | 2 lines in queues.py + queue file | second pass worth roughly 0.3-0.5x a first pass, concentrated in a third of the puzzles | bootstrap on round 1 | low |

Not worth changing: build time (30 s) and smoke test (8 s) are 0.1% of a session; PGO, -O2, -funroll-loops, static
linking, -march=broadwell / znver3 are all within the noise of the plain x86-64-v3 build; a longer budget than 11 h
buys under 1%.

The honest limit: the first-pass queue is finite. Round 1 took the 45 best puzzles (17 merged). By the queue's own
yield score the remaining 464 puzzles hold about 2.5 times the first 45, i.e. **about 42 more instructions at the
round-1 calibration**, and the CPU fleet alone finishes them in about 10 rounds (4.7 days). Extra capacity mostly brings
those 42 forward unless second passes (C4) pay. Expected extra merged instructions per week from A1 + A2: **+5 to +15**
(low confidence), against about 1 per week from the current accelerator profiles (TPU site 4 merged / 716 CPU-h, GPU
site 2 / 196 CPU-h in total so far).

## 1. Accelerator slots

### What the kernels get (stats.json `hw`, every kernel output on the branch; `scripts/hw.py`)

| slot | CPU | logical CPUs | cores x threads | RAM | AVX-512 | g++ | session as run |
|---|---|---:|---|---:|---|---|---|
| c01-c05 (56 of 60 sessions) | Intel Xeon 2.20 GHz | 4 | 2 x 2 | 31.3 GB | no (runner chose x86-64-v3) | 13.3 | 10.4-11.0 h |
| c01-c05 (4 of 60 sessions) | AMD EPYC 7B12 | 4 | 2 x 2 | 31.3 GB | no | 13.3 | 11.0 h |
| g11, g12 (8 sessions) | Intel Xeon 2.00 GHz | 4 | 2 x 2 | 31.3 GB | yes by model (Skylake); not logged | 13.3 | up to 9.0 h, never cut |
| t01 (3 sessions) | AMD EPYC 7B13 | **224** | 2 sockets x 56 x 2 | **377.8 GB** | no | 14.2 (Debian) | **cut after 70-80 min, 3 of 3** |

- The GPU kernels have the same 4 vCPUs as a CPU kernel (slightly slower clock, but AVX-512). The TPU kernel is a
  different machine: 224 logical CPUs. One 70-minute TPU session logged 234-242 CPU-hours, more than a whole 11-hour
  round of all five CPU kernels (201.6).
- The slowcool engine needs 8-10 MB of resident memory per process (measured here), so memory is no limit anywhere.
- GPU quota is **30 h per week for the account, not per slot**: `store/kaggle_state_teammate.json` has
  `accel_quota.gpu = {allowed_h: 30.0, used_h: 28.2}` and `fleet.launch_accel` charges both g slots to the same
  accelerator. So g11 + g12 together are 29 kernel-hours a week = 116 vCPU-hours, not 2 x 29. TPU: allowed 20 h, a cut
  session costs about 1.3 h of it, so the quota allows about 15 sessions a week; the limit is the queue.
- TPU queue waits so far: 13 h (v2), 52 h (v3), about 35-59 h (v4), v5 queued since 18 Dec 11:46. About 3 sessions a
  week. A queued kernel cannot be cancelled; v5 will still run the old profile.
- The TPU cut: in all three sessions the last log line is the progress line at 70.2 minutes and the 80.2-minute line
  never came; status `cancelAcknowledged`; `stats.json` (written every 10 minutes) and `improved.csv` survived and
  were harvested. So output written before the cut is kept, and the usable window is 70 minutes.

### A1 - TPU: slowcool with 224 workers in a 65-minute session

The driver needs no new mode for this:
- `run_slowcool` takes `workers` from the config; `"workers": "auto"` becomes `os.cpu_count()` = 224 in `main`.
- `sc_fit` already shortens the cooling T until the planned makespan fits the budget (`cool_s_min`), so a "short
  cooling mode" is a config value, not code.
- At the deadline (`budget_s - end_margin_s`) every running cooling is killed and finished from its checkpoint
  (`--finish 1`, 0.3 s each in round 1), and gains are written to `improved.csv` within 5 s of being found. So a
  session planned to end before the cut loses nothing, and a cut that came early would lose only the coolings in
  flight.
- Checkpoints do not carry over to the next session (they live in the kernel's temp dir, and a cut gives no warning).
  Carrying them would need harvest -> dataset -> next kernel plumbing; not worth it for a 65-minute session whose
  coolings all finish inside it.

Planner (`scripts/plan.py`, same logic as `runner.sc_plan`), 224 workers, 3,700 s available, 8 seeds, cut 40%, keep 2:

| T (s) | puzzles | makespan (s) | cooling CPU-h | share of 224 x 3,700 s |
|---:|---:|---:|---:|---:|
| 1,200 | 114 | 3,644 | 167 | 73% |
| 1,800 | 64 | 3,424 | 141 | 61% |
| **2,400** | **49** | 3,502 | 144 | 62% |
| 3,000 | 28 | 3,100 | 103 | 45% |
| 3,600 | 28 | 3,700 | 123 | 54% |

T = 2,400 s with 49 puzzles (28 in the first wave, 21 in the second on the slots freed at the cut) is the choice:
an EPYC 7B13 (Zen 3) thread is by general knowledge 1.4-1.6 times a Xeon 2.2 GHz (Broadwell) thread, so 2,400 s there
is about the 3,600 s the CPU kernels use. That is an assumption, not a measurement; the first session's `runs` list
(add events per second) will tell. About 38% of the slots are idle in this plan (the wave structure); reheats fill
part of it for free, which is one more reason for C1.

One session = 49 puzzle passes; one fleet round = 45. At 3 sessions a week: +147 passes on the fleet's about 690 a
week (5 kernels x 2.18 rounds a day x 9 x 7), **+21%**.

Profile to add (copy of `tasks_slowcool`; only the differing keys shown):

```json
"tasks_slowcool_tpu": {
  "mode": "tasks", "accelerator": "tpu", "workers": "auto", "budget_s": 3900, "write_every_s": 60,
  "min_len": 0, "min_task_s": 60, "fresh_share": 0, "skip_classes": [],
  "slowcool": {"queue_file": "kaggle/slowcool/queue.json", "exclude_file": "kaggle/slowcool/exclude.json",
               "per_kernel": 49, "engine": "slowcool"},
  "engines": [{"name": "slowcool", "...": "as in tasks_slowcool", "cool_s_max": 2700, "cool_s_min": 1500,
               "reheat_s": 300, "reheat_lo": -99, "end_margin_s": 150}],
  "big_rand": {"share": 0}, "hot_rand": {"share": 0}, "mid_rand": {"share": 0}
}
```
and in `accel_slots` for `elf-t`: `"profile": "tasks_slowcool_tpu", "budget_s": 3900, "min_budget_s": 3900`.

Timeline of such a session: build + smoke test about 45 s, coolings end at about 59 min, hard deadline 62.5 min, kernel
ends at about 63 min; the cut has never come before 70.2 min. `write_every_s: 60` makes the next cut time known to the
minute.

Open points, in order of risk:
1. **g++ 14.2 on the TPU image has never compiled this engine** (the CPU image has 13.3; here g++ 13.3 and clang 18
   compile it). The runner's smoke test catches a bad binary and ends the session, but that would waste a 2-day queue
   wait. No way to test it here (no g++ 14 installed, no downloads allowed).
2. **Puzzles are held while the kernel is queued** (13-59 h): `queues.slowcool_running` keeps them away from c01-c05.
   With the head of the queue this delays the 49 best remaining puzzles by up to 2.5 days. Either give the TPU a
   second-pass list (C4) or let it skip the first N eligible queue items (`skip_first`, 2 lines, in C4).
3. Kernel text size: 9 starts are 90 KB, so 49 are about 0.5 MB. `sc.py dryrun` prints `text_kb`; check it against
   what Kaggle accepted for the old TPU kernels.
4. The reason for the 70-minute cut is unknown (it hit `tasks_tpu`, which never uses the TPU either).

### A2 - GPU quota: slowcool on g11

`tasks_gpu` is already "CPU engines on a GPU session": 2 merged in 196 CPU-h over all sessions. `tasks_gpud2` (the
only profile that uses the GPU): 1 merged in 9.4 kernel-hours over 2 sessions, with 3 of the 4 vCPUs idle.

Change: a profile `tasks_slowcool_gpu` = `tasks_slowcool` plus `"accelerator": "gpu"`; in `accel_slots` set g11 to
`"profile": "tasks_slowcool_gpu", "budget_s": 39600` and remove the g12 entry (same quota; two slots only spend it
faster). 29 h a week = two 11-hour sessions and one of about 6 h, about 23 puzzle passes a week, +3.5% on the fleet.
The runner picks the AVX-512 build there (`sc_avx512`); locally that build does the same work in 0.80 of the CPU time
(section 2), so the 2.0 GHz clock is more than made up, if the Skylake host does not throttle under AVX-512 (B1's
in-kernel pick would settle it).

Per kernel-hour, at round-1 yield slowcool gives 0.084 x 4 x 0.95 = 0.32 merged; at the lower yield expected for the
rest of the queue (a quarter of that) 0.08. gpud2's 0.11 rests on a single gain. If the user wants to keep gpud2, the
cheap compromise is slowcool with 3 workers beside it in one session, which is a mixed-mode change in the runner and
not in this list.

### Expected extra merged instructions per week

- Capacity added: TPU about 3 sessions = 3.3 fleet rounds of passes, GPU 0.5; the fleet does 15.3 rounds a week. +23%.
- Yield per fleet round: 17 in round 1 (the 45 best puzzles: sum of the queue score E = 90.7, so 0.19 merged per unit
  of E). Remaining queue: 464 puzzles, E = 225, so about 42 merged over about 10 rounds = 4 per round. Second passes:
  3-8 per round on the best third (section 4, low confidence).
- So 3.8 extra rounds a week at 2-4 merged each: **+5 to +15 a week**, of which the TPU is nine tenths. If the TPU
  gets 1 session instead of 3, a third of that.

## 2. Throughput per kernel

### Method
The engine has a test mode (`GC_DET=<adds>`, in `gcg.cpp`): one cooling scheduled by the number of add
events instead of by time, with rebuild moves at a fixed 0.18 per add. In timed production-style runs here the ratio
was 0.16 and 0.22, so the mix is representative (shrinks, about 3% of the time, are off in this mode). The same job
and seed give identical add / remove / rebuild counters in every build (checked for all 11), so CPU time per run
compares builds on exactly the same work. `scripts/det.py`, `scripts/build_variants.sh`, `scripts/pgo.sh`.

### Build flags (2 queue puzzles, 3,000,000 adds, 2 repetitions each, CPU seconds)

Run 1, all 11 builds, 2 repetitions (heavier load on the machine; `bench/variants.tsv`):

| build | scored_0027 (s) | scored_0980 (s) | speed vs v3 |
|---|---:|---:|---:|
| g++ -O3 -march=native (AVX-512) | 16.8 | 23.8 | 1.29 |
| g++ -O3 -march=x86-64-v4 + PGO | 15.5 | 25.9 | 1.28 |
| g++ -O3 -march=x86-64-v4 (AVX-512 path) | 16.7 | 25.2 | 1.25 |
| clang++ 18 -O3 -march=x86-64-v3 | 19.2 | 29.5 | 1.08 |
| g++ -O3 -march=broadwell | 20.0 | 31.1 | 1.03 |
| g++ -O3 -march=x86-64-v3 -static | 18.9 | 33.0 | 1.03 |
| g++ -O3 -march=znver3 | 20.1 | 31.8 | 1.02 |
| g++ -O3 -march=x86-64-v3 -funroll-loops | 19.5 | 32.9 | 1.01 |
| g++ -O2 -march=x86-64-v3 | 20.6 | 31.8 | 1.01 |
| **g++ -O3 -march=x86-64-v3 (what the CPU kernels run)** | 20.5 | 32.2 | 1.00 |
| g++ -O3 -march=x86-64-v3 + PGO | 20.5 | 33.8 | 0.98 |

Run 2, the five that matter, 3 repetitions (lighter load; `bench/variants2.tsv`):

| build | scored_0027 (s), 3 runs | scored_0980 (s), 3 runs | speed vs v3 |
|---|---|---|---:|
| g++ x86-64-v4 | 14.0 15.1 14.3 | 21.4 22.1 22.4 | 1.28 |
| clang++ x86-64-v3 | 16.1 17.3 17.3 | 25.1 24.5 24.6 | 1.12 |
| g++ broadwell | 17.2 18.3 17.4 | 26.3 26.1 26.8 | 1.06 |
| g++ x86-64-v3 + PGO | 17.2 18.1 18.2 | 25.7 27.4 26.7 | 1.05 |
| g++ x86-64-v3 | 17.3 19.2 20.4 | 28.9 25.5 27.6 | 1.00 |

Reading, with the repetition scatter of 5-10% on this shared machine in mind:
- **The x86-64-v3 build is the right g++ build for a host without AVX-512.** -march=broadwell or znver3, -O2,
  -funroll-loops, static linking and PGO (90 s training cooling on a third puzzle; 140 s extra build time) are all
  within 0-6% of it and not separable from the noise. PGO is not worth its build time.
- **AVX-512 (x86-64-v4) is 1.25-1.28x** on this Sapphire Rapids core. The runner already picks it when the host has
  it. The CPU kernels' Xeon 2.20 GHz does not (round 1 logged `march: x86-64-v3` on all five); the GPU kernels' Xeon
  2.00 GHz should. Older AVX-512 hosts lower their clock under AVX-512, so expect less than 1.25x there.
- **clang++ 18 with the same flags is 1.08x and 1.12x in the two runs** (3% above g++'s best repetition, 11% above
  its mean). Probably real, about +5-10%, but measured on a different CPU than Kaggle's, and I do not know whether
  the Kaggle image has clang++ (the kernels log only the g++ version).

### 2 or 3 or 4 processes on 2 cores x 2 hyperthreads
Not measurable here (no hyperthreads, shared machine). Round 1 contains a natural experiment instead
(`scripts/ht_tail.py`): in every kernel the last puzzle's two B coolings ran while the other two slots were idle;
all other B coolings ran with 4 busy slots. The engine logs add events per run; I normalised each
puzzle's Kaggle rate by its own rate measured locally on the B phase's range (`bench/bphase.cfg`, s = 0.158 -> 0.01,
1,500,000 adds, `bench/local_rate_bphase.tsv`).

| kernel | Kaggle / local speed with 4 busy slots (median of 8 puzzles, min-max) | last puzzle, 2 busy slots | per-process speed-up |
|---|---|---:|---:|
| c01 v14 | 0.78 (0.66-0.85) | 0.92 | 1.17 |
| c02 v13 | 0.75 (0.63-0.85) | 1.18 | 1.58 |
| c03 v13 | 0.57 (0.54-0.69) | 0.92 | 1.60 |
| c04 v13 | 0.67 (0.57-0.77) | 1.03 | 1.54 |
| c05 v13 | 0.68 (0.45-0.83) | 1.56 | 2.29 |

(From the kernel logs: in all five kernels the last B window had exactly 2 engine processes; a third one ran for 361
of its 2,160 s in c02 and c03 only.)

- A process runs 1.2x to 2.3x faster when it has a core to itself: median 1.58, mean 1.64, standard error 0.18. The
  scatter is the normalisation (one puzzle against the median of eight; single puzzles scatter by about +-20%).
- So **4 processes do about 1.2-1.3x the work of 2** (4 / (2 x 1.6)); the plausible range is 1.0x to 1.4x.
  Hyperthreading buys this engine a little on the Kaggle Xeon. 3 processes were never run; they would land between.
- Consequence: **keep 4 processes.** Going to 2 or 3 gains nothing in the best case and loses up to a quarter.
- Two by-products. A fleet "CPU-hour" is about 0.6 core-hours. And a Kaggle hyperthread with all 4 busy is 0.57-0.78
  of this container's core, so 1 local CPU-second is about 1.45 Kaggle seconds (used in section 3).
- Cheap way to settle it for good: at the start of one kernel run the fixed-work job twice and four times in parallel
  (20 s each) and log both rates into `stats.json` `hw` (the idea of the existing `ht_check`, log only).

### B1 - pick the binary in the kernel
Both open points (is clang++ there and faster on the Kaggle CPU; is x86-64-v4 really faster on the GPU host) are
answered by the same small step, which also protects against a slower choice:
- `slowcool_build.sh`: honour `CXX` (default g++), so the runner can ask for a second binary.
- `run_slowcool`, after the smoke test: if `shutil.which('clang++')`, build a second binary with it; run the smoke
  job once per candidate with `GC_DET=1000000` (10-15 s each on a Kaggle thread, prints `DET <id> <seconds> s`), keep
  the faster one, smoke-test it, log both times into `stats.json` (`slowcool.build`). On an AVX-512 host add the v3
  build as a third candidate. About 15 lines; cost about 70 s per session (0.2%).
- In the same place, for one round only: the same job 2x and 4x in parallel, logged (the hyperthread question).
Expected: +5-10% moves per second on the CPU kernels if clang++ is present and the local result carries over; zero
loss otherwise.

## 3. The driver (`run_slowcool`)

Round 1, all five kernels (`scripts/sc_round.py`): T = 3,600 s, 9 puzzles, every pass completed.

| where the session's 4 x 43,200 slot-seconds went | share |
|---|---:|
| engine processes (A 72%, B 27%, reheats 1.7%) | 83-85% |
| unused between the kernel's end (10.4-10.6 h) and the 12 h limit | 12-13% |
| idle slots inside the run (tail: 2 slots idle during the last B phase) | 3.3-4.8% of the run |
| build 30 s + smoke test 8 s + finish steps (0.3 s each) | 0.1% |

- Build, validation, the 2 s polling, the cut landing on the 60 s checkpoint grid: nothing to gain (0.1%).
- No seed finishes early: every A run was cut at exactly 1,440 s, every B run ended at 2,160 s.
- The unused 12-13% is not a loss in steady state: kernels are relaunched at the hourly check-in, and what counts is
  the 11-hour cycle. In that cycle the engine was busy 92% of the time; the rest is the gap between the kernel's end
  and the next check-in (21-33 minutes, 3-5%) and the idle tail (3-5%). A longer budget amortises the gap a little
  (under 1%) and risks missing a check-in; not recommended.
- What is left to gain inside the session is therefore not idle time but **what the busy time is spent on**:

### C1 - reheat results at or below the record too
The fleet reheats a finished result only when it is 1-3 above the record (`reheat_lo: 1`). Round 1: 21 reheats of
600 s (3.5 CPU-h, 1.7% of the CPU), 4 of them improved their result by 1, none got below the record, so **0 merged**.
The 9 results below the record and the 10 ties got no reheat, although an improvement there would count directly.

Measured here (`scripts/reheat_exp.py`, `bench/reheat/`): one reheat with `reheat.cfg` for each of the 9 improved
programs of round 1 (from the kernels' `improved.csv`), 420 CPU-seconds each, which is about 610 Kaggle seconds.
**0 of 9 improved** (all 9 results valid under `common.check`). With 0 of 9 the improvement rate is below 28% at 95%
confidence; it may be zero. So this is not the lever I hoped for when I saw the 4 of 21.

Still worth setting, because it costs nothing: reheats only run in slots that are idle at the end of the session
(`next_job` hands them out only after every puzzle's seeds have started), the driver keeps the input program if the
reheat finds nothing, and the tail has room for about 14 reheats per kernel against the 1-6 used. Config only:
`"reheat_lo": -99`. Expected gain: 0 to 1 instruction per fleet round.

### C2 - no B phase when all 8 seeds agree at the cut
In 6 of 45 puzzles all 8 seeds had the same length at the cut (0517, 0007, 0477, 0016, 0731, 0791; 5 of them in c05,
whose puzzles are the shortest, 113-127). Their 12 B runs changed nothing. Skipping B when max = min of the 8 values
at the cut saves 1.2 T of 4.4 T for those puzzles: 7.2 of 201.6 CPU-h (3.6%) in round 1, with no gain lost. The next
kernels hold shorter puzzles (queue positions 90-225: mean record 82-96), where agreement will be more frequent.
Change in `SlowCool.done`, kind A, after `order` is computed: if every value is equal, set `it['kept'] = []`,
`it['state'] = 'done'`, `it['t1']`, and queue nothing (4 lines; `sc_plan` then overestimates, which only leaves slack
that C1's reheats use).

### C3 - shorter cooling where seeds converge early
From round 3 on every remaining queue puzzle is shorter than 128 instructions (419 puzzles: 216 under 100, 203 of
100-127). Round 1 had 9 puzzles of that kind (all in c05, 113-127): in 5 all 8 seeds agreed at the cut, in 2 more at
least 3 seeds were already at the final value. So most of the coming CPU time will go to puzzles that are finished
long before the cut.

Measured here (`scripts/short_cool.py`, `bench/short/`; full coolings, no cut, CPU seconds; 1 local CPU-second is
about 1.45 Kaggle seconds):

| puzzle (record) | Kaggle, T = 3,600 s: 8 values at the cut -> final | local, 240 CPU-s (a tenth of T), 2 seeds | local, 620 CPU-s (a quarter of T), 2 seeds |
|---|---|---|---|
| scored_0016 (120) | 8 x 120 -> 120 | 120, 120 | |
| scored_0731 (119) | 8 x 119 -> 119 | 119, 119 | |
| scored_0007 (127) | 8 x 127 -> 127 | 127, 127 | |
| scored_0791 (117) | 8 x 117 -> 117 | 117, 118 | |
| scored_0193 (113) | 113 114 115 115 115 116 118 119 -> 113 | | 116, 122 |
| scored_0528 (122) | 121 121 122 122 123 123 123 123 -> 121 | | 122, 125 |

- Where the Kaggle seeds agreed, **a cooling of a tenth of the length gives the same value** (7 of 8 seeds, the
  eighth 1 above). The full pass on these (4.4 T, or 3.2 T with C2) buys nothing.
- Where they did not agree, **a quarter of the length is clearly worse** (scored_0193: 116 and 122 against 113-119
  at the cut; scored_0528: 122 and 125 against 121-123). So do **not** take the config-only shortcut of a short T for all small puzzles (a higher `per_kernel`
  makes `sc_fit` do exactly that): it would cost the gains on the puzzles that still have some.
- What fits both facts is a probe: before a puzzle's A phase, run its 8 seeds as full coolings of 0.1 T (cost 0.8 T,
  18% of a pass); if at least 6 of the 8 end on the same, lowest value, the puzzle is done; otherwise the normal
  pass follows. With 55-65% of the puzzles converged (the round-1 share for this length class) a pass costs on average
  about 2.6 T instead of 3.7 T (C2 only) or 4.4 T (now): **about 30% less CPU for the rest of the first-pass queue
  than C2 alone, 40% less than now**, i.e. the remaining 419 puzzles in about 5.5 rounds instead of 9.3.
- This is not a small change: the session can no longer be planned for a fixed number of puzzles. It needs a probe
  phase in `SlowCool` (a `run_P` like `run_A` without checkpoint and cut), T fixed at `cool_s_max` instead of fitted, a
  longer task list per kernel (`per_kernel` about 16), and `next_job` opening a new puzzle only while a whole pass
  still fits (the present guard asks for T, a pass on 4 slots needs 1.4 T). About 60 lines. Unstarted puzzles go back
  to the queue as they do now.
- Evidence is thin: 4 converged and 2 unconverged puzzles, 2 seeds each, on another CPU. I would apply C2 first and
  decide on the probe after round 2 and 3 show how often all 8 seeds agree on the shorter puzzles (it is in
  `stats.json` `slowcool.puzzles[*].a`).

### C4 - second passes
`queues.build_slowcool` skips every puzzle that a harvested kernel completed, so when the queue is empty the fleet has
nothing to run, and a TPU kernel cannot be given already-tried puzzles. A second pass uses new seeds (the kernel seed
is random per launch) on the same start.

Value, by bootstrap over round 1 (`scripts/second_pass.py`: resample the 8 cut values, keep 2, add a B-phase change
drawn from the 90 observed ones, compare with the new bar): **8.7 expected for a second pass over the same 45
puzzles against 17 for the first**, and 7.5 of the 8.7 sit in 15 puzzles. The model is crude (it treats seeds that
all agree as if they could still move, and cannot go below the best observed cut value), so read it as "a second pass
on the best third costs a third and may yield 0.3-0.5x of a first pass". B-phase changes in round 1: 64 of 90 kept
seeds did not move, 15 gained 1, 11 gained 2-6.

Change: in `build_slowcool`, `done = set() if sc.get('repeat') else set(slowcool_done())`, and
`if sc.get('skip_first')`: pass over that many eligible items before taking any. A second-pass queue file in the
format of `queue.json` is written by `scripts/pass2_queue.py` (prototype: puzzles whose pass ended at most 1 above
the record and whose seeds did not all agree; 22 of the 45 of round 1, `data/queue_pass2.json`).

## 4. Change list for an implementation agent (minimal, in order)

1. **Config only, today**: `tasks_slowcool` engine `"reheat_lo": -99` (C1).
2. **Config only**: profile `tasks_slowcool_gpu` (= `tasks_slowcool` + `"accelerator": "gpu"`), accel slot g11 ->
   that profile with `budget_s` 39600, remove the g12 accel slot (A2). Takes effect at the quota reset, 19 Dec 00:00 UTC.
3. **Config only**: profile `tasks_slowcool_tpu` as in section 1, accel slot t -> that profile, `budget_s` 3900,
   `min_budget_s` 3900 (A1). Takes effect after the queued v5. Before the first launch: `sc.py dryrun` for the text
   size; accept that g++ 14 is untested.
4. `kaggle/queues.py` `build_slowcool`: `repeat` and `skip_first` (C4); give the TPU profile `skip_first` about 180
   (two days of CPU-fleet consumption) or the second-pass file with `repeat`.
5. `kaggle/runner.py` `SlowCool.done`: skip B when all seeds agree (C2).
   Later, after rounds 2-3 confirm the agreement rate on short puzzles: the probe phase (C3).
6. `slowcool_build.sh` + `run_slowcool`: candidate binaries picked by a fixed-work run (B1), with the one-off 2x / 4x
   parallel timing.

## 5. Files

- `NOTES.md` - this file.
- `scripts/hw.py` (hardware and arms of every kernel output), `scripts/sc_round.py` (round-1 utilisation and results),
  `scripts/plan.py` (session planner, copy of `sc_plan`), `scripts/ht_tail.py` (hyperthread estimate),
  `scripts/second_pass.py`, `scripts/pass2_queue.py`.
- `scripts/build_variants.sh`, `scripts/pgo.sh`, `scripts/det.py`, `scripts/variants_report.py` (build bench),
  `scripts/bench_det.py` (wall-time version, unused after the machine turned out to be shared),
  `scripts/reheat_exp.py`, `scripts/short_cool.py`, `scripts/mkjobs.py`.
- `data/kout/` (stats.json and kernel_log.json of all 71 kernel outputs), `data/improved/` (round-1 improved.csv),
  `data/TEAMMATE_LOG.md`, `data/kaggle_compute.md`, `data/queue_pass2.json`.
- `bench/` - `variants.tsv`, `local_rate_bphase.tsv`, `reheat/`, `short/`, logs. `bin/` - the built binaries.
