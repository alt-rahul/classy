# Round 19 - mitmpack: the walk-oracle kill test as a fleet pydriver profile for 4-vCPU CPU kernels

Agent: mitmpack (Opus). Work dir: research/round19/mitmpack/. Nothing outside this directory was changed. No git
writes, 0 Kaggle API calls, no submissions or kernel pushes. Local compute: about 1.5 CPU-h, at most 2 processes,
nice 10.

## Summary

- **Ready to launch:** two pydriver kernels (`mitmwalk_a`, `mitmwalk_b`) of 20 puzzles each. The 40 puzzles are
  today's records of 200-300 instructions with the most cuts of 6+. Each kernel has an 11 h budget and runs 4 workers
  x 1 engine thread.
- **Per kernel:** first the oracle on every record as it is (variant `rec`). Then plateau walks give 17 at-record
  variants each, with exact depth 5 on every cut of 6+ and depth 4 on cuts of 5. 3 walks per puzzle are planned, i.e.
  52 variants per puzzle and 1,040 per kernel (2,080 for the kill test). More walks (seeds 4-12) run while time
  remains.
- **Measured here** (this container, 1 engine thread, other agents' jobs running alongside): 36-65 CPU-s per variant
  on 200-244-instruction records and 87-109 s on the two older planted programs (236-260). A fitted model gives
  47.8 CPU-s (kernel A) and 50.1 CPU-s (kernel B) per variant for the two lists. A walk costs about 16 CPU-s per 17
  variants.
- **Projected on Kaggle** (a vCPU with all 4 busy = 1/1.45 of a core here, range 1.28-1.75, from round 16 sccap):
  about 2,100-2,200 variants per kernel in 10.75 h (range 1,700-2,450). The planned 1,040 are done after about
  5.2-5.4 h (4.6-6.5 h). Both kernels together give about 4,200 variants, twice the 2,000 of moves' kill test.
- **Tested** through `kaggle/runner.py` in pydriver mode:
  - with the exact CONFIG that `fleet.kernel_text` produces for the profile;
  - with a flat dataset built by the fleet's own naming rules (80 existing engine files plus 9 new ones, no
    duplicate basename);
  - runs: an end-to-end run (20 min), a planted-find run, a SIGTERM run, two final regressions and 4
    fault-injection cases.
  - All passed. Every find went through the referee into the kernel store and on to improved.csv.
- **Launch caveat:** `launch()` drops puzzles that another running kernel holds. The gpudeep slot elf-gd1 holds 39 of
  the 40 as soon as it runs (tasks_gpudeep_scan covers the random-like records of 150-259; it was pushed at 02:33
  UTC and still queued at 03:40 UTC, so if it starts it holds them for 5 h). Run `scripts/shardcheck.py` just before switching slots (step 5).

## What a kernel does

The runner rebuilds the tree in `/tmp/elfrepo`, then:

- copies `mw_common.py` -> `src/common.py`, `mw_validate.py` -> `src/validate.py`, and the rest -> `mitmwalk/`;
- builds `mw_mitm`, `mw_sched` and `mw_twdump` with `g++ -O3 -march=native -std=c++17` (8 s here);
- writes the start programs to `store/best.json`;
- runs `python3 mitmdrv.py k 4 ids_kshard.txt --budget 38700 ...` in `mitmwalk/`.

`mitmdrv.py` (the driver) dispatches work units (puzzle, seed) as subprocesses of itself, 4 at a time. Order is
seed-major: every puzzle gets seed 1 before any puzzle gets seed 2. A unit:

1. reads the puzzle's current best from the kernel store, so a later seed starts from an earlier find;
2. seed 1 only: runs the oracle on that program itself (`rec`), and on a find walks from the shorter program;
3. walks with `mw_twdump`, the round 11 xcone `tw_dump`: stock triwalk moves, up-move probability 2e-5, cap 0. It
   dumps 18 value sets at cost == best, 2,000 accepted moves apart (about 15 CPU-s). The first dump is skipped
   because it is one move from the start program, which `rec` already covers. A strictly shorter program from the walk
   itself is a `walk` find;
4. for each distinct variant: value set -> derivation DAG -> every cut of 5+ -> `mw_mitm` at depth min(|cut| - 1, 5)
   -> splice, prune, 48-register schedule (`mw_sched`) -> referee (`src/validate.py`). A valid program shorter than
   the unit's start program is a strict find. It is written to `mw_finds_k/` at once.

The driver merges every find into `store/best.json` with `common.offer` + `save_store` (validated, strictly shorter
only). The runner re-validates each store program and exports it as improved.csv.

Time control:

- The driver must have exited `--budget` seconds after it starts. The profile sets 38,700 s = budget_s 39,600 minus
  900 s for the build and a margin.
- No unit starts unless a walk plus 1.5 x the median variant wall still fits before budget - 60 s. A unit stops
  starting variants on the same rule.
- Every child process has a timeout that ends 30 s before the deadline.
- On SIGTERM (the runner's stop at budget_s) the driver stops its units, writes its final files and exits within
  about 1 s.

Outputs, all in the runner's outdir (/kaggle/working):

- `driver.log`: one line per variant (length, queries, cut sizes, statuses, lookups, wall, CPU, finds), one per unit
  (walk stats), one per find, a progress summary every 5 min, and FINAL plus per-puzzle lines at the end.
- `mw_variants_k.jsonl` (one row per variant), `mw_units_k.jsonl` (one row per unit), `mw_finds_k.jsonl` and
  `mw_finds_k/` (every find with its program and provenance), `mw_summary_k.json` (totals and per puzzle).
- `mw_logs_k/`: engine stderr, about 10 KB per variant, so about 20 MB per kernel.
- From the driver's cwd, copied by the runner: `runs_k.jsonl` and `improved_k.jsonl`.

`runs_k.jsonl` has one line per puzzle, written when the puzzle is closed (at the end of the run, or after its last
possible seed): `[id, start_len, final_len, summary, seconds]`. run_pydriver reads `r[0]` (id) and `float(r[4])`
(seconds, always a number). `fleet.lever_done` reads `int(r[2])`. A puzzle with no completed variant gets no line,
so the fleet would offer it again. Because lines are written at close, the runner's progress shows "0 finished"
until the end; that is expected.

## Files

Shipped, to be copied to `kaggle/engines/mitmwalk/` (from `package/kaggle/engines/mitmwalk/`):

| file | what | source / licence |
|---|---|---|
| `mitmdrv.py` | the driver (dispatch, units, merge, accounting, outputs) | ours (this round) |
| `mw_lib.py` | Dag / SetDag, queries, engine runner, splice, topo, schedule, try_chain, walker I/O | ours; the logic of research/round19/mitm/scripts/{progdag,rebuild,variants,mkin}.py in one module |
| `mw_mitm.cpp` | exact meet-in-the-middle single-target engine | research/round19/mitm/src/mitm.cpp unchanged (ours) |
| `mw_sched.cpp` | 48-register scheduler | research/round19/mitm/src/sched.cpp unchanged (ours); renamed because leverB has a sched.cpp |
| `mw_twdump.cpp` | plateau walker with value-set dumps | research/round11/xcone/src/tw_dump.cpp unchanged: goodpjw2008's triwalk (Apache 2.0) as modified by us (speed-up ideas from johntaylorai's triwalk2.cpp, CC0) |
| `mw_common.py`, `mw_validate.py` | copies of src/common.py and src/validate.py (byte-identical today), mapped back to src/ in the kernel tree, so the profile does not depend on leverB's copies | ours |
| `mw_ids_a.txt`, `mw_ids_b.txt` | the two 20-puzzle lists (the profiles' `id_lists`) | |

Every basename is unique against all 80 files now in kaggle/engines/ and against the dataset's own names
(programs.csv, runner.py, NOTICE.md, NOTICE_wj.md, variants.csv, lineage_pool.jsonl, fresh_queue.json).
`scripts/mkkernel.py` checks this the way `fleet.build_dataset_dir` does.

Not shipped:

- `profile_mitmwalk.json`: the two profiles (below).
- `data/ids40.json`: the 40 with lengths, cut counts and the split.
- `data/plant_*.json`: the old git programs used as planted controls.
- `scripts/`:
  - `pick40.py`: the 40 and the split;
  - `mkkernel.py`: kernel CONFIG via fleet.kernel_text, dataset mimic, choose_lever_shard check;
  - `faulttest.sh` + `fakewalk.py`: fault injection;
  - `cost.py`: per-variant cost model and projection;
  - `report.py`: kill-test report from harvested outputs;
  - `shardcheck.py`: the shard a launch would get now.
- `runs/` (git-excluded): all test outputs.

### The 40 puzzles and the split

Today's records of 200-300 (120 of them), ranked by cuts of 6+, then cuts of 5, length and id; the 40th and 41st both
have 6. The split is a snake order on expected oracle cost (cuts of 6+ x length^2), so the two kernels cost about the
same.

- **Kernel A (`mitmwalk_a`, lengths 200-259, mean 237; cuts of 6+ 6-12, mean 7.5):** scored_0146, 0729, 0771, 0255,
  0511, 0450, 0060, 0788, 0698, 0279, 0051, 0774, 0405, 0067, 0682, 0690, 0612, 0163, 0403, 0159.
- **Kernel B (`mitmwalk_b`, 208-260, mean 240; cuts of 6+ 6-10, mean 7.3):** scored_0218, 0129, 0470, 0848, 0107,
  0786, 0370, 0762, 0069, 0536, 0581, 0269, 0258, 0610, 0306, 0780, 0249, 0493, 0446, 0781.

### Profile (`profile_mitmwalk.json`; `mitmwalk_b` is the same with `mw_ids_b.txt`)

```json
"mitmwalk_a": {"mode": "pydriver", "budget_s": 39600, "puzzles_per_kernel": 20, "workers": 4,
  "tree": {"mw_common.py": "src/common.py", "mw_validate.py": "src/validate.py", "mitmdrv.py": "mitmwalk/mitmdrv.py",
           "mw_lib.py": "mitmwalk/mw_lib.py", "mw_mitm.cpp": "mitmwalk/mw_mitm.cpp",
           "mw_sched.cpp": "mitmwalk/mw_sched.cpp", "mw_twdump.cpp": "mitmwalk/mw_twdump.cpp"},
  "builds": [["g++","-O3","-march=native","-std=c++17","-pthread","-o","mitmwalk/mw_mitm","mitmwalk/mw_mitm.cpp"],
             ["g++","-O3","-march=native","-std=c++17","-o","mitmwalk/mw_sched","mitmwalk/mw_sched.cpp"],
             ["g++","-O3","-march=native","-std=c++17","-o","mitmwalk/mw_twdump","mitmwalk/mw_twdump.cpp"]],
  "driver": {"cwd": "mitmwalk", "script": "mitmdrv.py", "name": "mitmwalk",
             "args": ["{tag}","{workers}","{idsfile}","--budget","38700","--threads","1","--seeds","3",
                      "--max-seeds","12","--dmax","18","--gap","2000","--walk-time","150","--mincut","5",
                      "--maxk","5","--skip-dump0","1"]},
  "lever_key": "mitmwalk", "id_lists": ["kaggle/engines/mitmwalk/mw_ids_a.txt"], "skip_runs": []}
```

There is no `then` on purpose. A `then` must not name a tasks-mode profile: launch() would build a broken kernel
from it.

Worker count: 4 workers x 1 engine thread. Reasons:

- Round 16 measured 4 processes on Kaggle's 2 cores x 2 hyperthreads doing about 1.2-1.3x the work of 2.
- The engine's table build and phase-B bookkeeping are single-threaded, so 2 threads per engine leave a vCPU idle
  part of the time. Here, 1 thread took 47 CPU-s per variant against 93 CPU-s (2 threads x wall) in the mitm
  agent's walk1 run.
- Memory: 0.4 GB (n = 200) to 0.8 GB (n = 244) per engine, so under 4 GB for all 4 out of about 30 GB.

## Local tests (all through kaggle/runner.py, pydriver mode, nice 10, 2 workers unless noted)

Each runner test used `scripts/mkkernel.py`:

- it merges the profile into an in-memory copy of fleet_config.json;
- `fleet.profile_cfg` + `fleet.kernel_text` produce the kernel script, and its CONFIG is decoded;
- overrides: ids, budget_s, workers, write_every_s, the driver's `--budget`, and `repo_root` (set under runs/ so
  that nothing is written to /tmp/elfrepo);
- the input is the flat dataset mimic plus a "competition" dir with puzzles.csv;
- `fleet.choose_lever_shard` on each list returns exactly its 20 ids.

| test | setup | result |
|---|---|---|
| smoke | scored_0004 planted from its 238-instruction program (git 2f2eadf) + scored_0788; runner budget 7 min | build OK; `rec` oracle find 238 -> 236 (cut 7, k = 5) merged; improved.csv `scored_0004,236,238`; stats.json and runs lines written. (The walk was skipped by the time guard: the budget was too short.) |
| 1 end-to-end | scored_0146 (244) + scored_0698 (200), production args, runner budget 20 min, driver 16 min | 34 variants, 574 queries, all "none"; driver stopped on its own at 14.2 min, runner exit 0 at 14.5 min; stats.json, improved.csv (empty) and 2 runs lines written. 46.8 CPU-s per variant. |
| 2 planted | scored_0004 from 238 and scored_0001 from 265 (git 2f2eadf; today 199 and 213), production args, runner 15 min, driver 12 min | 10 finds over all three paths (detailed below), 13 instructions in all. improved.csv `scored_0004,234,238` and `scored_0001,256,265`. A repeat find not shorter than the store (`merged False`) was also hit. |
| 3 SIGTERM | scored_0493 + scored_0781, driver budget 50 min > runner budget 6 min | runner sent SIGTERM at 6.0 min; the driver stopped its units, wrote FINAL and runs lines, exit 0 in the same second; no processes left. 16 variants, 38.6 CPU-s each. |
| 4 faults (driver run directly in a kernel tree) | (a) mw_mitm always exits 1, plus an unknown id; (b) driver budget 60 s with the time guard off; (c) fake walker with an R block (today's 199) and a non-closed dump; (d) fake walker kills its unit | (a) error rows, driver goes on, id dropped, no runs line, exit 0. (b) engine killed at deadline - 30 s, row counted as "killed", exit 0 at 30 s. (c) walk find 238 -> 199 merged; `setdag: set not closed` row; oracle find on the walk dump (236) not merged because the store already had 199. (d) "ended without a unit row (exit -9)", driver goes on, exit 0. |
| 5, 6 final regressions | final package; scored_0004 planted + scored_0403 / scored_0781 | 5: driver exit 0 at 7.2 of 8 min, improved.csv `scored_0004,234,238`; no unit was dispatched without time for a variant. 6 (final files, after the last edit, budget 8 min, driver 6.3 min): both `rec` variants, then the guard correctly started no walk; `rec` find 238 -> 236 merged; improved.csv `scored_0004,236,238`; runs lines, `mw_finds_k.jsonl` and stats.json written; runner exit 0 at 2.0 min. |

The three find paths in test 2:

- oracle on the start program: 238 -> 236, 265 -> 262;
- the walk itself: -> 235, -> 259, -> 257;
- oracle on real walk variants: 235 -> 234 on variant b1_1 (X = 773194100617748, the same rebuild as the mitm
  agent's git control), 259 -> 258, 257 -> 256.

Every log line was checked for None-formatting: every `%d` in the package takes a value that is always an int, and
fields that may be None (newlen, X, vlen) are printed with `%s`. Python syntax was checked on 3.11, 3.12 and 3.13
(Kaggle CPU kernels report 3.13 in our stats.json, the TPU host 3.12).

## Cost per variant and projection (`scripts/cost.py`)

Measured on this container, 1 engine thread, 76 variants. q5 = queries at depth 5 (cuts of 6+), q4 = at depth 4
(cuts of 5):

| puzzle | length | variants | q5 | q4 | CPU-s per variant |
|---|---:|---:|---:|---:|---:|
| scored_0698 | 200 | 21 | 10.0 | 4.5 | 36.1 |
| scored_0788 | 200 | 1 | 11.0 | 5.0 | 41.6 |
| scored_0403 | 203 | 9 | 7.3 | 6.3 | 36.8 |
| scored_0493 | 208 | 8 | 7.4 | 5.8 | 40.1 |
| scored_0781 | 224 | 8 | 5.8 | 5.8 | 37.1 |
| scored_0146 | 244 | 13 | 11.0 | 9.7 | 64.2 |
| scored_0004 (old program, 234-238) | 236 | 11 | 14.5 | 10.5 | 87.2 |
| scored_0001 (old program, 256-264) | 260 | 5 | 15.0 | 10.0 | 109.0 |

- Fit: CPU-s = 4.68 x q5 x (n / 240)^2 + 2.14 x q4 - 3.0 (rms residual 6.6 s).
- On the two lists, using each record's own cut counts: 47.8 CPU-s per variant (A) and 50.1 (B). Add 16 CPU-s per
  walk (about 1 s per variant) and the Python overhead.
- All queries in the runs on today's records were exhaustive "none"; the per-query time limit (600 s) was never
  reached.

Kaggle projection: 4 workers x 38,700 s, at 1.45 Kaggle-seconds per local CPU-second (range 1.28-1.75).

| kernel | variants in 10.75 h | planned 1,040 done after |
|---|---|---|
| A | 2,170 (1,800-2,460) | 5.2 h (4.6-6.2) |
| B | 2,070 (1,720-2,350) | 5.4 h (4.8-6.5) |

The factor was measured on slowcool, which is compute-bound. The engine here is bound by memory latency, so on
hyperthreads it may do somewhat better. The kernel's FINAL line gives the real number.

## Steps for the coordinator

1. **Copy the files.**
   `cp -r research/round19/mitmpack/package/kaggle/engines/mitmwalk kaggle/engines/` (9 files).
2. **Add a notice entry** to `kaggle/engines/NOTICE_engines.md`. Suggested text:
   "- `mw_twdump.cpp` (from kaggle/engines/mitmwalk; run only by the pydriver profiles `mitmwalk_a` / `mitmwalk_b`):
   research/round11/xcone/src/tw_dump.cpp unchanged and renamed, i.e. goodpjw2008's triwalk (Apache 2.0) with our
   value-set dump option and the speed-ups credited for `triwalk.cpp`. `mw_mitm.cpp`, `mw_sched.cpp`, `mitmdrv.py`,
   `mw_lib.py` are ours (round 19 mitm engine and its driver); `mw_common.py` / `mw_validate.py` are copies of our
   src/common.py and src/validate.py."
3. **Add the profiles and set two slots.** This preserves the file's formatting byte for byte; a dry run here showed
   only added lines:

   ```
   python3 - <<'EOF'
   import json
   p = 'kaggle/fleet_config.json'
   c = json.load(open(p))
   c['profiles'].update(json.load(open('research/round19/mitmpack/profile_mitmwalk.json'))['profiles'])
   c['slot_profiles']['elf-c04'] = 'mitmwalk_a'; c['slot_profiles']['elf-c05'] = 'mitmwalk_b'
   open(p, 'w').write(json.dumps(c, indent=1) + '\n')
   EOF
   ```

   If you use the teammate account instead, do the same in kaggle/fleet_config.teammate.json with its slot names.
4. **Dataset.** The next `fleet.py poll` sees the new engine fingerprint, re-versions the dataset and waits until it
   is ready before it launches (`python3 kaggle/fleet.py dataset` does it at once). The teammate controller
   re-versions its own dataset the same way.
5. **Slots.**
   - Our account's 5 CPU slots all run tasks_slowcool_shortall until 11:09 UTC 26 Dec (pushed 00:09, 11 h).
     elf-c04 and elf-c05 take the new profiles when they free up; the teammate account works too if it has slots
     free sooner.
   - Run `python3 -B research/round19/mitmpack/scripts/shardcheck.py` just before they free up. It must say
     "20 of 20" for both.
   - If elf-gd1 (gpudeep scan) or a gpudeep walk is running on the same records, the launch drops every puzzle it
     holds (39 of the 40 today, all but scored_0218). Then wait for its harvest, or the kernel spends 11 h on 0-1
     puzzles.
6. **After both kernels are pushed** (fleet log: "launched elf-c04 vN [mitmwalk_a]: 20 puzzles (len 200..259 ...)"),
   set the two slot_profiles back to tasks_slowcool_shortall.
   - slot_profiles is read only at launch, so the running kernels are not affected; harvest uses the profile saved
     with the slot.
   - Without this, the slot stays idle once its 20 puzzles are finished (no `then`). Or, if a public merge changed
     one of those records meanwhile, it relaunches an 11 h kernel on just those few puzzles.
7. **Harvest** is normal: improved.csv goes through `offer`, and runs_k.jsonl feeds spent_s and lever_done.
8. **Read the kill test:**
   `python3 -B research/round19/mitmpack/scripts/report.py store/kaggle_out/elf-c04_vN store/kaggle_out/elf-c05_vN`.
   - It gives variants, queries, statuses, cut sizes and CPU per variant, separately for the planned seeds 1-3 and
     the extra seeds.
   - It counts strict oracle finds both raw (variants) and distinct (puzzle, X); walk finds are counted separately.
   - It re-checks every find with the referee and compares it with today's store.
   - The kernels' own driver.log FINAL lines carry the same totals.

## Kill rule and how to count

moves' kill test 3:

- expected 2-20 strict finds over about 2,000 at-record variants at 0.1-1% per variant; kill the walk-oracle line at
  0-1;
- apply it to the planned seeds 1-3 (2,080 variants including the 40 `rec` variants);
- the extra seeds (another ~2,000) only add power: at 0.1% per variant they add about 2 expected finds.

How to count:

- Count distinct (puzzle, X) oracle finds. Neighbouring variants of one walk repeat the same rebuild; test 2 found
  X 778807483726460 on two consecutive variants.
- `rec` finds are one-shot finds on the record itself. The mitm agent's K3 found 0 on 8 of these records, so any
  `rec` find is worth noting separately.
- `walk` finds (the walk alone reaching a shorter program) are not oracle credit. At cap 0 and up-move probability
  2e-5 on at-record programs they should be rare.
- Any find is merged by the harvest through `offer`. report.py marks finds below today's store as "BELOW TODAY".

## Caveats

- Coverage is the mitm engine's:
  - exact for trees of cost <= 5 over the pool;
  - not DAG sharing, sub-cuts or another derivation's cut (the 8 of 99 control misses in the mitm notes);
  - variants are value sets whose derivations are chosen in closure order (SetDag), as in the mitm agent's walk1 and
    walk2.
- The Kaggle speed factor is borrowed from slowcool. If Kaggle is slower than 1.75x, the planned 1,040 still fit
  (6.5 h at 1.75x; the budget allows up to about 2.3x).
- The time guard ends the run up to 1.5 median variant walls (about 2-3 min) before the driver's budget; the runner
  margin adds about 14 min. So about 2.5% of the 11 h is unused, on purpose.
- Records change: the kernel gets today's store programs at push time. The 40 ids were chosen on the store of 26 Dec
  02:45 UTC (total 123,728); a record lowered later is still a 200-300 record with many cuts.

## CPU used

About 1.5 CPU-h, at most 2 processes at a time, nice 10:

- smoke 0.05;
- test 1 0.5;
- test 2 0.33;
- test 3 0.2;
- test 4 twice 0.1;
- tests 5 and 6 0.2 and 0.05;
- builds, list and model 0.05.

No Kaggle API calls, no GPU or TPU time.
