# Round 19 - vsapack: should moranzavdi's vsa get idle Kaggle CPU slots?

Agent: vsapack. Work dir `research/round19/vsapack/`. Nothing outside it is changed. No git writes, no submissions,
no kernel pushes, 0 Kaggle API calls. Local compute: 1 process at a time, nice 10.

## 0. Plan and kill tests (written before any run)

### Starts (`data/starts.json`, built by `scripts/mkstarts.py`, every start program passes `common.check`)

| start | puzzle | start len | known shorter | class | today's record | source |
|---|---|---:|---:|---|---:|---|
| c0217_206 | scored_0217 | 206 | 205 | 200+ | 203 | store 23 Dec 16:18; round 18 K3 start (vsa 205 in 1 run; slowcool 1 of 12 T 300 s runs) |
| c0661_212 | scored_0661 | 212 | 211 | 200+ | 209 | controls.json class A c000 (13 Dec) |
| c0036_215 | scored_0036 | 215 | 214 | 200+ | 214 | store event 22 Dec 16:18 (ozertuu) |
| c0594_197 | scored_0594 | 197 | 196 | 150-199 | 196 | controls.json class A c002 (22 Dec) |
| c0725_191 | scored_0725 | 191 | 190 | 150-199 | 190 | controls.json class A c003 (23 Dec) |
| c0257_166 | scored_0257 | 166 | 165 | 150-199 | 165 | controls.json class A c004 (24 Dec) |
| c0508_176 | scored_0508 | 176 | 174 | 150-199 | 173 | store event 23 Dec 16:18 - found by moranzavdi's vsa (a vsa-friendly control) |
| c0965_176 | scored_0965 | 176 | 174 | 150-199 | 174 | store event 23 Dec 15:19 - found by our slowcool fleet (a slowcool-friendly control) |
| t0634_154 | scored_0634 | 154 | (153) | today | 154 | today's record, lowered by goodpjw 25 Dec 22:19 (fresh) |
| t0508_173 | scored_0508 | 173 | (172) | today | 173 | today's record, moranzavdi's vsa 25 Dec 15:18 (fresh) |
| t0217_203 | scored_0217 | 203 | (202) | today | 203 | today's record, goodpjw 24 Dec 09:22 (200+) |

Only 5 class A controls are recent (the other 61 are November programs 15-100 instructions above today's
record, i.e. far easier than any start a kernel sees), so the control set is completed from the store history the
moves agent extracted (`research/round19/moves/runs/events.jsonl`): real store records of 22-23 Dec that the public
lowered within 1-2 days.

### Protocol (same start, same CPU for both engines)

- Budget per start and engine: 600 CPU-s of search, then stop. Stop earlier at the first verified program strictly
  shorter than the start (time to first find). One process at a time, nice 10, CPU time (not wall) on both clocks:
  vsa uses CLOCK_PROCESS_CPUTIME_ID itself; slowcool gets `--cpu 1` (thread CPU clock).
- vsa (Apache 2.0, moranzavdi v44, source from round 18 `x/moran_src/`): one run of 600 s, the author's settings
  (hot 1.0, cold 0.1, rebuild share 0.4, age 10, `-DWW` by set size). Every `V` set below the start is handed at once
  to `sched.cpp` (vsa paused with SIGSTOP meanwhile), 10 CPU-s per new set; scheduler CPU is counted in vsa's total.
  Time to first find = vsa CPU at the `V` line + scheduler CPU so far.
- slowcool (fleongg, Apache 2.0, `kaggle/engines/slowcool`, built by `slowcool_build.sh`): short mode as
  `profile_tasks_slowcool_bigshort.json` (bigreg's recommendation for 200+): seeds of T 300 s, `big.cfg`, `--rb 0.5`,
  `--repair 120`, no B phase; 2 seeds per start (second skipped after a find). Its end repair is counted too.
- Every program goes through `common.check` (src/common.py) before it counts.
- Metrics per engine and class: starts hit, verified programs below the start (and at or below the known shorter
  length), CPU-s, finds per CPU-h, time to first find.

### Kill tests

- **K0 (harness).** Both engines must return a valid, `check`-verified program on a smoke start, and vsa must load
  every start set (no `BAD`). Any invalid program that reaches the referee check is reported; a harness that
  produces one is fixed before anything counts.
- **K1 (vsa works on these starts).** vsa must hit (verified program shorter than the start) on at least 2 of the
  8 control starts. Fewer: vsa gets no slots, no package.
- **K2 (vsa clearly beats slowcool on a class).** In some class (200+: c0217, c0661, c0036, t0217; fresh 150-199:
  the other seven), vsa must hit on at least 2 more starts than slowcool and have at least twice its finds per CPU-h.
  Pass on a class -> package vsa for that class. Fail everywhere -> no package, verdict "no slots for vsa" unless
  K3 below makes the idle-slot case on its own.
- **K3 (idle-slot case, only if K2 fails).** The slots are idle, so the bar for "better than nothing" is lower than
  K2, but it needs evidence on the class where slowcool is known to be dead: if vsa hits on at least 2 of the 4 200+
  starts while slowcool hits on 0 of them, vsa is packaged for 200+ only, with a strict kernel kill rule.
- Positive control for any negative claim: c0217_206 (both engines have hit it before) and c0508_176 / c0965_176
  (each found by one of the two engines in the field).
- Sample size: 11 starts and one 600 s budget each cannot resolve rate differences under about 3x; the verdict
  will say so if the counts are close.

### Phase 2 kill test (added after phase 1, before running it)

Phase 1 (600 CPU-s per engine and start) ended with the same 2 hits for both engines (c0594, c0725) and 0 for both on
all four 200+ starts. The only evidence for vsa at 200+ is one run of the author's standard length (round 18 K3:
2,546 s on c0217_206, 25 sets of 205, one scheduled). So phase 2 tests run length on a second 200+ start with a known
single rebuild: c0661_212, one vsa run of the standard 600 x (212/100)^2 = 2,697 CPU-s against slowcool 9 seeds of
T 300 s (2,700 CPU-s) on the same start. **K4:** vsa long runs count as a 200+ advantage only if vsa returns a
verified 211 and slowcool does not; anything else (both, neither, slowcool only) = no advantage shown.

## 1. Phase 1 results: same start, 600 CPU-s each (`data/bench.jsonl`, `scripts/bench.py`, `scripts/summ.py`)

K0 passed: both engines built (vsa `-O3 -march=native -DWW=3..5`, slowcool by `slowcool_build.sh`, x86-64-v4),
every start loaded, the vsa -> sched path returned a verified program on a smoke start, and every program counted
below passed `common.check` (0 invalid). Runs: 23:34 to 02:52 UTC, one process, nice 10 (load average 4-5 on 4
cores; both budgets are CPU clocks, so sharing does not change the CPU given).

| start | class | start | known | vsa (600 s): result, first find | vsa sets below start / smallest shrunk set | slowcool (2 x T 300 s): seed end lengths, result |
|---|---|---:|---:|---|---|---|
| c0217_206 | 200+ | 206 | 205 | none | 0 / 206 | 207, 207 - none |
| c0661_212 | 200+ | 212 | 211 | none | 0 / 212 | 221, 219 - none |
| c0036_215 | 200+ | 215 | 214 | none | 0 / 215 | 218, 219 - none |
| t0217_203 | 200+, today | 203 | (202) | none | 0 / 203 | 206, 206 - none |
| c0594_197 | 150-199 | 197 | 196 | **196 at 1 CPU-s** | 1 / 196, fitted in 0.0 s | **196** (seed 1, 300 s) |
| c0725_191 | 150-199 | 191 | 190 | **190 at 232 CPU-s** | 1 / 190, fitted in 0.0 s | **190** (seed 1, 300 s) |
| c0257_166 | 150-199 | 166 | 165 | none | 0 / 166 | 170, 168 - none |
| c0508_176 | 150-199 | 176 | 174 | none | 0 / 176 | 183, 180 - none |
| c0965_176 | 150-199 | 176 | 174 | none | 0 / 176 | 176, 178 - none |
| t0634_154 | today | 154 | (153) | none | 0 / 154 | 157, 157 - none |
| t0508_173 | today | 173 | (172) | none | 0 / 173 | 173, 180 - none |

| class | engine | starts hit | CPU-h | hits per CPU-h | time to first find |
|---|---|---:|---:|---:|---|
| 150-199 (7 starts) | vsa | 2 | 0.90 | 2.2 | 1 s, 232 s |
| 150-199 (7 starts) | slowcool | 2 | 1.00 | 2.0 | 300 s, 300 s (end of the first seed) |
| 200+ (4 starts) | vsa | 0 | 0.67 | 0 | - |
| 200+ (4 starts) | slowcool | 0 | 0.67 | 0 | - |
| today's records (3) | both | 0 | 0.50 each | 0 | - |

Reading:
- **The two engines hit exactly the same two starts and miss the same nine.** vsa is faster to the first find
  on both (1 s and 232 s against slowcool's 300 s, which only reports at the end of a seed), so it gets slightly
  more hits per CPU-h when runs stop at the first find, but that is a property of early stopping, not of reach.
- Both hits are easy. c0594's 197 record was not value-minimal: vsa's first shrink (before any annealing) dropped
  one value and `sched.cpp` placed the 196 set at once. c0725's 190 needed 232 s of annealing (vsa) or one seed
  (slowcool).
- At 200+ vsa never produced a set below the start in 600 s (its smallest shrunk set stayed at the start length on
  all four), while slowcool's short coolings ended 1 to 9 above the start. Neither engine is near a find there at
  this budget. On c0661 the known improvement is a single depth-5 rebuild of one target on the record as it is
  (controls.json c000): exactly what vsa's rebuild move searches for, and it did not find it in 600 s.
- c0508_176 is the start that moranzavdi's own vsa improved in the field (176 -> 174, 23 Dec): no set below 176 in
  600 s here. Their finds come from many runs (and starts from other lineages, which this bench does not use).
- K1 passes at its minimum (2 of 8 controls). **K2 fails in both classes** (equal hits). K3 fails (0 of 4 at 200+).
  The sample can only resolve a large difference: slowcool's fleet rate on fresh loose records is ~0.06 merged per CPU-h
  (round 18 bigtheory; about 0.01 estimated at 200+), so 1.6 CPU-h per engine expects about 0.1 finds on real records; only the controls with known slack produce
  counts at all.


## 2. Phase 2 results: author-standard run length at 200+ (c0661_212, kill test K4 above)

| engine | runs | CPU-s used | result | time to first find |
|---|---|---:|---|---:|
| vsa, one run of 2,697 s (600 x 2.12^2), author settings, sched 10 s per set | 1 | 2,244 (stopped at the find) | **211**, verified | 2,244 CPU-s (vsa printed the one 211 set at 2,244 s; `sched.cpp` fitted it in 0.1 s) |
| slowcool, T 300 s seeds, `big.cfg`, end repair 120 s (budget 9 seeds) | 4 | 1,201 (stopped at the find) | **211**, verified (seeds 1-3 ended 213, seed 4 211) | 1,201 CPU-s |

- **K4 fails: both engines found the 211.** slowcool got there in about half the CPU. With the round 18 numbers on
  the other 200+ control (c0217 from 206: vsa one 2,546 s run -> 205; slowcool 1 of 12 T 300 s seeds = 1 hit in
  3,600 CPU-s, 0 of 2 here), the CPU per 200+ control hit is about 1,200 to 3,600 s for **both** engines.
- Both 211s contain the known depth-5 rebuild of the one target (all 5 witness values present, all 5 values it
  removes absent) and also reshuffle about 40 other values (vsa: 47 dropped, 46 added against the start; slowcool:
  44 dropped, 43 added). The two engines found the same improvement; neither found anything beyond it.
- Neither 211 beats today's record (209), so nothing goes to `finds/`. **No program in this work is shorter than a
  store record** (24 benchmark runs; every program re-checked with `common.check` at the end).
- Run length matters for vsa at 200+: 0 sets below the start in 600 s on four 200+ starts, a hit at 2,244 s here and
  at ~2,500 s in round 18. It needs the full standard length; a fleet profile would use 3,000 s tasks.

## 3. Verdict

**No slots for vsa.** Kill tests as written before the runs: K0 pass (harness), K1 pass at its minimum (2 of 8
controls), **K2 fail** (vsa hits the same starts as slowcool in both classes: 2 = 2 at 150-199, 0 = 0 at 200+ in
600 s), **K3 fail** (0 of 4 at 200+ in 600 s), **K4 fail** (at standard length both find the c0661 211; slowcool in
1,201 CPU-s, vsa in 2,244 CPU-s). On 13 start/budget pairs the two engines hit exactly the same 3 starts and miss
the same 10. There is no class where vsa beats slowcool, and no sign of complementarity (no start that only vsa
solves). The sample (3 hits per engine) cannot exclude a difference smaller than about 3x either way.

Positive controls worked as controls: c0594, c0725 (600 s) and c0661 (standard length) were found by both, so the
harness and both engines can find known slack; c0217_206 (hit by both in round 18 at longer budgets) and c0508_176 /
c0965_176 (field finds of vsa and slowcool) were missed by both at 600 s, so they show the 600 s budget is short, not
that one engine is broken.

What this means for the 9 idle slots: vsa adds nothing measurable over more slowcool (already packaged, in the
fleet as `tasks_slowcool_shortall` / `_bigshort`, same measured reach, half the CPU per hit on c0661). If the
coordinator still wants a second engine for diversity on slots that would otherwise stay idle, the package below is
built and tested; it is not recommended over slowcool on this evidence.

## 4. Package (built and tested; not recommended - see verdict)

Everything under `package/`, mirroring repo paths. **No change to `kaggle/runner.py` or `kaggle/queues.py`**
(the runner diff is empty): `vsa_elf.py` speaks the existing "elf" engine protocol, so the runner's tasks mode runs
it as it is (stdin `enc_elf`, argv `--time --seed`, stdout an `R` block, stderr a `VSA` log line copied by
`log_tag`).

| file | what |
|---|---|
| `package/kaggle/engines/vsa/vsa.cpp` | moranzavdi's value-set annealer, notebook v44, unchanged |
| `package/kaggle/engines/vsa/vsa_sched.cpp` | moranzavdi's `sched.cpp`, unchanged, renamed (the dataset is flat and leverB has a `sched.cpp`) |
| `package/kaggle/engines/vsa/LICENSE_vsa` | Apache 2.0 text (renamed: slowcool has a `LICENSE`) |
| `package/kaggle/engines/vsa/NOTICE_vsa.md` | attribution, what is unchanged, what is ours |
| `package/kaggle/engines/vsa/vsa_build.sh` | ours: builds EXE_w3..EXE_w6 (`-DWW`) and EXE_sched (`-march=native`, falls back to x86-64-v3, then generic), runs vsa's own self-test, installs the wrapper as EXE; `VSA_BUILD_SERIAL=1` builds one at a time |
| `package/kaggle/engines/vsa/vsa_elf.py` | ours: wrapper. vsa runs 0.9 T CPU-s with the author's settings (hot 1.0, cold 0.1, rebuild 0.4, age 10), width by set size; every new set below the best goes to the scheduler (vsa paused by SIGSTOP), 20 s per set, at most 0.1 T in all; exact referee before output; watchdog at 1.5 T + 30 s wall; engines die with the wrapper (PR_SET_PDEATHSIG) |
| `package/kaggle/vsa/profile_tasks_vsa.json` | profile `tasks_vsa`: tasks mode, 4 workers, 39,600 s, one engine kind "elf", 3,000 s tasks; queues `hot_rand` (records changed in the last 48 h, min 200, share 0.25, 2 rounds) and `big_rand` (200-224, least covered first); `mid_rand` off, `fresh_share` 0, `min_len` 0 so it never takes the shared fresh queue |
| `package/kaggle/NOTICE_engines.diff` | unified diff adding the vsa entry to `kaggle/engines/NOTICE_engines.md` |

All 6 engine file names are unique against `kaggle/engines/**` (checked; `fleet.build_dataset_dir` stops on
duplicates). To activate: copy `package/kaggle/engines/vsa/` to `kaggle/engines/vsa/` (new dataset version), add the
`tasks_vsa` object from the profile JSON to `fleet_config.json` `profiles`, map slots in `slot_profiles`, apply the
NOTICE diff. With today's store `queues.build_tasks` gives 62 tasks (60 big_rand over the 61 puzzles of 200-224, 2
hot_rand) = 186,000 CPU-s against 158,400 per kernel, so one kernel covers about 85% of the band once.

Tests (all passed):
- Build: `vsa_build.sh` into `runs/pkgbin/` (serial): all 5 binaries native, self-test "removable ok | useless 107
  wrong 0 | pairs 903 23".
- Wrapper alone (`scripts/wraptest.py`, elf protocol as the runner sends it): stale start (0102 from a 198 November
  program) -> R block 150, valid, 43 of 43 scheduled sets fitted; invalid start -> no output, "invalid start"; too
  large (`--maxw 3` on a 203) -> no output, "too large (252 values)"; today's 0217 record for 30 s -> no output, log
  line with `best -` (no `None` formatting crash).
- End to end (`scripts/runnertest_vsa.py e2e 420 45 stale few`): profile -> `queues.build_tasks` -> kernel config
  as `fleet.kernel_text` builds it -> repo `kaggle/runner.py` unchanged, on a flat dataset dir. Build in 0.4 min;
  8 runs; no-find path (0217, `VSA ... best -`), 5 GAIN lines on the stale start 201 -> 192 -> 188 -> 187 -> 186 ->
  185 (each re-queued hot), cycle 1 reached after the list ran out, final stats written, `invalid 0`,
  `improved.csv` row 201 -> 185 passes `common.check`, no Traceback / engine error / INVALID.

## 5. Kernel recommendation

**0 slots for vsa.** Profile `tasks_vsa` is ready but should not be launched on this evidence.

If it is launched anyway (only on slots that would otherwise be idle, never in place of slowcool): 1 slot, profile
`tasks_vsa` as packaged (puzzles: records of 200-224 instructions, least covered first, plus 200+ records changed in
the last 48 h), one 11 h run. Kill rule: stop after that run if it merged 0 records; stop at once if stats.json shows any invalid program or
more than 10% of the `VSA` log lines end in `vsa exit` or `watchdog`. Expected yield at
slowcool's estimated 200+ rate (0.01 per CPU-h, round 18 bigtheory): 0.4 records per 44 CPU-h, so a single run cannot
show a rate difference; extend only if it finds at least 1.

## 6. Compute, files, sources

- CPU used: benchmark 4.19 CPU-h (24 runs: phase 1 3.24, phase 2 0.95), tests and builds about 0.2 CPU-h, total
  about **4.4 CPU-h**, one process at a time, nice 10. 0 Kaggle API calls, no downloads.
- Scripts: `scripts/mkstarts.py` (starts), `scripts/bench.py` (head-to-head harness), `scripts/summ.py` (tables),
  `scripts/wraptest.py` (wrapper tests), `scripts/runnertest_vsa.py` (end-to-end runner test). Data:
  `data/starts.json`, `data/bench.jsonl` (every run, with programs of finds). Logs: `runs/logs/`, `runs/plan.log`,
  `runs/phase2.log`, `runs/rt_e2e/`.
- `finds/`: none (no verified program below a store record).
- Sources and licences: `vsa.cpp`, `sched.cpp` - moranzavdi, Kaggle notebook moranzavdi/santa-2026-o-engine-log
  v44, Apache 2.0 (copies from round 18 newpub `x/moran_src/`, identical to `bench/`); slowcool (`gcg.cpp` and
  headers) - fleongg dataset santa-2026-slow-cooling-engine-and-programs v2, Apache 2.0, repo copy in
  `kaggle/engines/slowcool/`; control programs from our store history and `research/round19/moves/data/controls.json`.
