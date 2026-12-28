# Kaggle compute fleet log

Private Kaggle script kernels (user ograhulrajkumar, free CPU sessions, 4 vCPUs each) run program-improvement
engines on shards of our store; a local loop harvests their outputs and merges them through `offer` + `save_store`
(every program re-validated locally), then relaunches the slot with a fresh shard. The submit daemon picks gains up.

## Operate / resume
- Start (or resume after a container restart): `cd /home/user/classy/elf && setsid nohup python3 kaggle/fleet.py loop >> store/logs/kaggle_fleet.out 2>&1 &`
  (one copy only: `pgrep -f "fleet.py loop"`). All state is on disk (`store/kaggle_state.json`); kernels keep
  running on Kaggle while the loop is down and are harvested on the next poll.
- Status: `python3 kaggle/fleet.py status` (slots, merged gain, gain per CPU-hour per engine).
- One cycle by hand: `python3 kaggle/fleet.py poll`. Re-upload the dataset now: `python3 kaggle/fleet.py dataset --force`.
- Stop launching new kernels: `touch kaggle/STOP_LAUNCH` (loop keeps harvesting). Stop the loop: `touch kaggle/STOP`.
- Config (read every cycle): `kaggle/fleet_config.json` - `max_kernels` (concurrent slots), `budget_s` (engine time
  per session, Kaggle caps sessions at 12 h), `puzzles_per_kernel`, `min_len`, `len_power` (priority ~ len^p),
  `engines` (list, see kaggle/ENGINES.md). Changing engine sources or runner.py triggers a dataset re-version.
- Slot allocation: `slot_profiles` maps each slot (elf-c01..c05) to a profile in `profiles`: `public` (top-level
  engines/budget/band) or `leverB_g` / `leverB_j` (research lever B, runner mode `pydriver`: the kernel rebuilds the
  src/ + research/round4/beyond/ tree with a kernel-local store and runs grun.py resp. jrun.py on 40 puzzles for
  3.5 h; `then` chains grun -> jrun -> public when a pool is exhausted). Per-mode done lists (with the program length
  at completion, so changed programs become eligible for another pass) are in the state file under `lever_done`.
  Lever B sources are a frozen copy in kaggle/engines/leverB; refresh after research changes with
  `python3 kaggle/fleet.py snapshot-leverb` (compile-checks, then the next poll re-versions the dataset).
  A profile whose last two kernels died within 10 CPU-minutes is skipped (falls back to public) until a healthy harvest.
- Files: kaggle/runner.py (runs inside the kernel), kaggle/fleet.py (local controller), kaggle/kapi.py (REST via curl,
  credential injected by the proxy), kaggle/engines/ (public Apache-2.0 engine sources), kaggle/build/ (generated).
  Raw kernel outputs: store/kaggle_out/<slot>_v<version>/ (improved.csv, stats.json, kernel_log.json).

## Events
- 2026-11-20 19:01:01 UTC dataset created ograhulrajkumar/elf-compute with store total 133966 (23 files)
- 2026-11-20 19:01:31 UTC launched elf-c01 v1: 8 puzzles (len 273..277, 2198 instr), budget 0.2 h, engines elfopt,wj_anneal,wj_incremental,wj_compact_rotate,wj_anneal_seeded
- 2026-11-20 19:03:30 UTC launched elf-c01 v2: 8 puzzles (len 273..277, 2198 instr), budget 0.2 h, engines elfopt,wj_anneal,wj_incremental,wj_compact_rotate,wj_anneal_seeded
- 2026-11-20 19:14:26 UTC harvested elf-c01 v2 (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 0.6 CPU-h, store now 133966
- 2026-11-20 19:15:13 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133966 (24 files)
- 2026-11-20 19:15:15 UTC launched elf-c01 v3: 30 puzzles (len 252..273, 7846 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:15:16 UTC launched elf-c02 v1: 30 puzzles (len 230..251, 7236 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:15:18 UTC launched elf-c03 v1: 30 puzzles (len 223..230, 6802 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:15:20 UTC launched elf-c04 v1: 30 puzzles (len 215..223, 6557 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:15:22 UTC launched elf-c05 v1: 30 puzzles (len 209..215, 6348 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:15:23 UTC push elf-c06 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 19:15:24 UTC push elf-c07 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 19:15:25 UTC push elf-c08 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 19:15:26 UTC push elf-c09 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 19:15:27 UTC push elf-c10 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 19:15:37 UTC account limit found: 'Maximum batch CPU session count of 5 reached' -> max_kernels set to 5
- 2026-11-20 19:15:56 UTC fleet loop started (pid 15372)
- 2026-11-20 19:20:57 UTC elf-c01 v3 ended with status error: 
- 2026-11-20 19:20:58 UTC harvested elf-c01 v3 (error): kernel gain ?, merged gain 0 on 0 puzzles (0 rejected), 0.0 CPU-h, store now 133964
- 2026-11-20 19:20:58 UTC   elf-c01 produced no stats.json (files: []); see /home/user/classy/elf/store/kaggle_out/elf-c01_v3
- 2026-11-20 19:21:17 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133964 (24 files)
- 2026-11-20 19:21:18 UTC launched elf-c01 v4: 30 puzzles (len 252..273, 7846 instr), budget 2.5 h, engines elfopt,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet
- 2026-11-20 19:26:38 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133960 (24 files)
- 2026-11-20 19:29:13 UTC fixed runner compile race (c01 v3 died on it; c02-c05 and c01 v4 survived), added recomb engine (elfopt LNS + CP-SAT recombination), adaptive band weights; next wave samples programs of 80-180 instructions
- 2026-11-20 19:29:28 UTC fleet loop started (pid 16470)
- 2026-11-20 19:34:29 UTC fleet code changed, re-exec
- 2026-11-20 19:34:29 UTC fleet loop started (pid 16470)
- 2026-11-20 19:47:55 UTC added wj_anneal_div / wj_incremental_div (donor-seeded crossover with diversity-preserving archive, our implementation of royalacecat's idea)
- 2026-11-20 19:49:52 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133941 (26 files)
- 2026-11-20 20:20:19 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133923 (27 files)
- 2026-11-20 20:22:14 UTC elfopt/recomb now use elfopt_v (emits equal-length plateau programs); the runner keeps up to 8 value-distinct donors per puzzle for the seeded/diverse WJ engines
- 2026-11-20 20:25:40 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133923 (27 files)
- 2026-11-20 20:52:55 UTC lever B sources snapshot into kaggle/engines/leverB (16 files)
- 2026-11-20 20:55:45 UTC fleet code changed, re-exec
- 2026-11-20 20:55:45 UTC fleet loop started (pid 16470)
- 2026-11-20 20:56:16 UTC dataset versioned ograhulrajkumar/elf-compute with store total 133862 (43 files)
- 2026-11-20 20:59:25 UTC coordinator request: lever B deep group rebuild (research/round4/beyond, FLEET_SPEC.md) added as runner mode 'pydriver' (kernel rebuilds src/ + beyond/ tree, kernel-local store, grun.py 8 4 ids 8 10, then jrun.py on 60-bit; skips puzzles in runs_g50/g60 resp. runs_j60). Sources frozen in kaggle/engines/leverB (refresh: python3 kaggle/fleet.py snapshot-leverb). Slots from the next launches: c01-c04 leverB_g (40 puzzles, 3.5 h), c05 public engines on the 80-180 band. Local pydriver test: scored_0001 229 -> 228 in 5 min on 1 core.
- 2026-11-20 21:01:16 UTC fleet code changed, re-exec
- 2026-11-20 21:01:16 UTC fleet loop started (pid 16470)
- 2026-11-20 21:46:26 UTC harvested elf-c02 v1 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 133862
- 2026-11-20 21:46:27 UTC harvested elf-c03 v1 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 133862
- 2026-11-20 21:46:28 UTC harvested elf-c04 v1 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 133862
- 2026-11-20 21:46:29 UTC harvested elf-c05 v1 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 133862
- 2026-11-20 21:46:31 UTC launched elf-c02 v2 [leverB_g]: 40 puzzles (len 229..276, 9854 instr), budget 3.5 h, engines leverB_grun
- 2026-11-20 21:46:32 UTC launched elf-c03 v2 [leverB_g]: 40 puzzles (len 218..229, 8952 instr), budget 3.5 h, engines leverB_grun
- 2026-11-20 21:46:34 UTC launched elf-c04 v2 [leverB_g]: 40 puzzles (len 209..217, 8520 instr), budget 3.5 h, engines leverB_grun
- 2026-11-20 21:46:36 UTC launched elf-c05 v2 [public]: 30 puzzles (len 175..180, 5327 instr), budget 2.5 h, engines elfopt,recomb,wj_anneal,wj_anneal_seeded,wj_incremental,wj_incremental_seeded,wj_compact_rotate,wj_quartet,wj_anneal_div,wj_incremental_div
- 2026-11-20 21:47 UTC WAVE 1 RESULT (public engines, c02-c05, 2.5 h each, 120 puzzles of 209-252 instructions, start = store
  at 19:15): 0 instructions in 39.9 CPU-h (4,654 engine runs: elfopt LNS+kicks 1,572 runs / 19.6 CPU-h, WJ anneal /
  anneal_seeded / incremental / incremental_seeded / compact_rotate / quartet 507 / 511 / 513 / 488 / 534 / 529 runs,
  21 CPU-h together). Public engines yield nothing on the long random-like puzzles, as the research agent predicted.
  Decision: c01-c04 -> lever B (grun), c05 stays on public engines for the 80-180 band (where public notes report
  their gains) as the running comparison; reallocate by merged gain per CPU-hour when lever B results are in.
- 2026-11-20 21:56:38 UTC harvested elf-c01 v4 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 133862
- 2026-11-20 21:56:40 UTC push elf-c01 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-20 22:01:42 UTC launched elf-c01 v5 [leverB_g]: 40 puzzles (len 206..273, 9913 instr), budget 3.5 h, engines leverB_grun
- 2026-11-27 18:20:15 UTC harvested elf-c01 v5 [leverB_g] (complete): kernel gain 4, merged gain 0 on 0 puzzles (0 rejected), 12.8 CPU-h, store now 127239
- 2026-11-27 18:20:17 UTC harvested elf-c02 v2 [leverB_g] (complete): kernel gain 6, merged gain 0 on 0 puzzles (0 rejected), 12.6 CPU-h, store now 127239
- 2026-11-27 18:20:18 UTC harvested elf-c03 v2 [leverB_g] (complete): kernel gain 13, merged gain 0 on 0 puzzles (0 rejected), 10.0 CPU-h, store now 127239
- 2026-11-27 18:20:19 UTC harvested elf-c04 v2 [leverB_g] (complete): kernel gain 4, merged gain 0 on 0 puzzles (0 rejected), 8.7 CPU-h, store now 127239
- 2026-11-27 18:20:20 UTC harvested elf-c05 v2 [public] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 9.9 CPU-h, store now 127239
- 2026-11-27 18:20:52 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127239 (43 files)
- 2026-11-27 18:57:01 UTC lineage pool: 1478 added from gp_20nov,gp_22nov,gp_frontier,gp_ours,rw_prev,rw_snap,rw_best,own_133862; pool now 1478 lineages on 875 puzzles
- 2026-11-27 18:57:07 UTC fresh queue seeded: 30 puzzles differ from public_frontier.csv; fresh queue now 30
- 2026-11-27 19:02:59 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127211 (49 files)
- 2026-11-27 19:03:53 UTC fleet loop started (pid 3864)
- 2026-11-27 19:03:54 UTC push elf-c01 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-27 19:03:55 UTC push elf-c02 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-27 19:03:57 UTC push elf-c03 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-27 19:03:58 UTC push elf-c04 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-27 19:03:59 UTC push elf-c05 FAILED: Maximum batch CPU session count of 5 reached.
- 2026-11-27 19:04:47 UTC launches held (kaggle/STOP_LAUNCH): the account's batch session cap is full with another project's kernels (casmi-*, 7 running since 18:32-18:49); asked the coordinator how to share the slots
- 2026-11-27 19:08:59 UTC fleet code changed, re-exec
- 2026-11-27 19:08:59 UTC fleet loop started (pid 3864)
- 2026-11-27 19:08:59 UTC launched local-01 (local, 2 cores, pid 4169) [tasks_local]: 32 tasks on 21 puzzles, budget 3.00 h, 11 fresh; arms {"rw_sa30@conv_mul": 1, "rw_sa30@fresh": 7, "rw_setwalk30@conv_mul": 3, "rw_setwalk30@fresh": 7, "tw_spare@conv_mul": 6, "tw_spare@fresh": 8}
- 2026-11-27 19:29:00 UTC fleet code changed, re-exec
- 2026-11-27 19:29:00 UTC fleet loop started (pid 3864)
- 2026-11-27 19:29:18 UTC user decision (via coordinator): Santa capped at 2 Kaggle batch CPU slots (max_kernels 2), launched only when the whole account has a free batch session (account_cpu_sessions counts every running/queued CPU kernel of the account, ours and casmi's); casmi kernels are never touched; TPU only after asking. STOP_LAUNCH removed. Local slot (2 cores) keeps running tw_spare / rw_setwalk30 / rw_sa30 on fresh + conv_mul.
- 2026-11-27 19:34:00 UTC fleet code changed, re-exec
- 2026-11-27 19:34:00 UTC fleet loop started (pid 3864)
- 2026-11-27 19:34:06 UTC account batch CPU sessions 5/5 in use (casmi-enc-win-0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 19:39:12 UTC account batch CPU sessions 5/5 in use (casmi-enc-win-0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 19:44:18 UTC account batch CPU sessions 5/5 in use (casmi-enc-win-0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 19:49:18 UTC fleet code changed, re-exec
- 2026-11-27 19:49:18 UTC fleet loop started (pid 3864)
- 2026-11-27 19:49:18 UTC fresh: 6 puzzles changed since last look (scored_0178,scored_0276,scored_0374,scored_0383,scored_0609,scored_0649); fresh queue now 24
- 2026-11-27 19:49:24 UTC account batch CPU sessions 5/5 in use (casmi-enc-win-0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 19:54:24 UTC fleet code changed, re-exec
- 2026-11-27 19:54:24 UTC fleet loop started (pid 3864)
- 2026-11-27 20:05:02 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127204 (49 files)
- 2026-11-27 20:50:20 UTC fresh: 12 puzzles changed since last look (scored_0118,scored_0245,scored_0341,scored_0533,scored_0543,scored_0547,scored_0549,scored_0592,scored_0652,scored_0670,scored_0679,scored_0925); fresh queue now 36
- 2026-11-27 20:50:22 UTC account batch CPU sessions 5/5 in use (casmi-r5-full2-s0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 21:05:26 UTC fleet code changed, re-exec
- 2026-11-27 21:05:26 UTC fleet loop started (pid 3864)
- 2026-11-27 21:06:01 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127191 (49 files)
- 2026-11-27 21:51:21 UTC fresh: 9 puzzles changed since last look (scored_0290,scored_0533,scored_0543,scored_0691,scored_0696,scored_0710,scored_0743,scored_0753,scored_0775); fresh queue now 43
- 2026-11-27 21:51:23 UTC account batch CPU sessions 5/5 in use (casmi-r5-full2-s0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 22:07:02 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127181 (49 files)
- 2026-11-27 22:12:05 UTC harvested local-01 v1795806539 [tasks_local] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.0 CPU-h, store now 127181; arms rw_sa30@conv_mul 0/0.3h, rw_sa30@fresh 0/1.8h, rw_setwalk30@conv_mul 0/0.3h, rw_setwalk30@fresh 0/1.8h, tw_spare@conv_mul 0/0.6h, tw_spare@fresh 0/1.3h

#### Arms at 2026-11-27 22:12:05 UTC (store 127181), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

- 2026-11-27 22:12:05 UTC launched local-01 (local, 2 cores, pid 13619) [tasks_local]: 71 tasks on 59 puzzles, budget 3.00 h, 11 fresh; arms {"rw_sa30@conv_mul": 1, "rw_sa30@fresh": 6, "rw_setwalk30@fresh": 9, "rw_setwalk30@lin": 3, "tw_polish@lin": 45, "tw_spare@fresh": 7}
- 2026-11-27 22:32:16 UTC fleet code changed, re-exec
- 2026-11-27 22:32:16 UTC fleet loop started (pid 3864)
- 2026-11-27 22:32:52 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127181 (51 files)
- 2026-11-27 22:34:23 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127181 (56 files)
- 2026-11-27 22:37:54 UTC fleet code changed, re-exec
- 2026-11-27 22:37:54 UTC fleet loop started (pid 3864)
- 2026-11-27 22:42:58 UTC push elf-t01 FAILED: Maximum batch TPU session count of 1 reached.
- 2026-11-27 22:48:00 UTC fleet code changed, re-exec
- 2026-11-27 22:48:00 UTC fleet loop started (pid 3864)
- 2026-11-27 22:48:00 UTC fresh: 11 puzzles changed since last look (scored_0153,scored_0297,scored_0319,scored_0704,scored_0710,scored_0715,scored_0772,scored_0801,scored_0812,scored_0889,scored_0898); fresh queue now 42
- 2026-11-27 22:48:01 UTC push elf-probe-tpu FAILED: Maximum batch TPU session count of 1 reached.
- 2026-11-27 22:50:46 UTC TPU: user approved all of the account's TPU hours for host-CPU work. The queued 1-minute probe held the account's only TPU batch session (push refused: 'Maximum batch TPU session count of 1'), so it was deleted (our kernel elf-probe-tpu, never ran; DeleteKernel RPC). Quota (GET /kernels/quota): TPU 0 of 72,000 s used, GPU 27,042 of 108,000 s; weekly refresh 2026-11-28 00:00 UTC. Work kernel elf-t01 [tasks_tpu] goes next: 7.8 h, portfolio A 40% (rw_sa30L / tw_spareL 40 min: fresh, lineages, z) / B 30% (cons7 build + 22 min triwalk polish, mixed+multiplicative 3:1 independent; near-best builds become lineages) / C 30% (triwalk 30 min, z order); workers = nproc (halved if hyperthreads add < 5%).
- 2026-11-27 22:53:03 UTC fleet code changed, re-exec
- 2026-11-27 22:53:03 UTC fleet loop started (pid 3864)
- 2026-11-27 22:53:06 UTC launched elf-t01 v1 [tasks_tpu/tpu]: 3543 tasks on 966 puzzles + 1135 lineages, budget 7.83 h, 38 fresh; arms {"build_tw@build": 1453, "rw_sa30L@fresh": 38, "rw_sa30L@lin": 568, "tw_live@conv": 762, "tw_live@mul": 117, "tw_spareL@fresh": 38, "tw_spareL@lin": 567} (112 KB)
- 2026-11-27 22:53:08 UTC account batch CPU sessions 5/5 in use (casmi-r5-full2-s0,casmi-va-build-0,casmi-va-build-1,casmi-va-build-2,casmi-va-build-3); our slots 0/2; waiting
- 2026-11-27 22:58:08 UTC fleet code changed, re-exec
- 2026-11-27 22:58:08 UTC fleet loop started (pid 3864)
- 2026-11-27 23:05:04 UTC coordinator: arm B (cons7 build + triwalk polish) measured locally +3..+16.5% over the frontier on top-z multiplicative/mixed puzzles (research/round7/sweep1.log); local arm-B pilot cancelled (local slot stays on tasks_local). elf-t01 keeps its embedded mix (tasks cannot be changed without losing the queued TPU slot); the next TPU sessions use A 60% / B 10% (top-z diversity probe) / C 30%.
- 2026-11-27 23:06:24 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127167 (57 files)
- 2026-11-27 23:08:13 UTC fleet code changed, re-exec
- 2026-11-27 23:08:13 UTC fleet loop started (pid 3864)

#### Arms at 2026-11-27 23:13:16 UTC (store 127167), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

- 2026-11-27 23:33:29 UTC launched elf-c01 v6 [tasks]: 202 tasks on 186 puzzles + 202 lineages, budget 4.50 h, 0 fresh; arms {"rw_setwalk30@lin": 7, "tw_anneal@lin": 13, "tw_polish@lin": 158, "tw_spare@lin": 24} (375 KB)
- 2026-11-27 23:48:36 UTC fresh: 6 puzzles changed since last look (scored_0193,scored_0226,scored_0297,scored_0476,scored_0609,scored_0738); fresh queue now 10
- 2026-11-27 23:48:41 UTC launched elf-c02 v3 [tasks]: 12 tasks on 6 puzzles + 0 lineages, budget 4.50 h, 6 fresh; arms {"rw_sa30@fresh": 3, "rw_setwalk30@fresh": 4, "tw_anneal@fresh": 4, "tw_spare@fresh": 1} (58 KB)
- 2026-11-27 23:53:41 UTC fleet code changed, re-exec
- 2026-11-27 23:53:41 UTC fleet loop started (pid 3864)
- 2026-11-28 00:09:24 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127160 (57 files)

#### Arms at 2026-11-28 00:14:24 UTC (store 127160), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6.0 | 0.0 | 0.00 | | |

- 2026-11-28 00:24:25 UTC fleet code changed, re-exec
- 2026-11-28 00:24:25 UTC fleet loop started (pid 3864)
- 2026-11-28 00:49:29 UTC fresh: 46 puzzles changed since last look (scored_0031,scored_0055,scored_0076,scored_0094,scored_0138,scored_0159,scored_0160,scored_0170,scored_0193,scored_0208,scored_0220,scored_0226...); fresh queue now 50
- 2026-11-28 00:58:28 UTC harvested local-01 v1795817525 [tasks_local] (ended): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 15 updated (+0), 5.2 CPU-h, store now 127086; arms rw_sa30@fresh 0/1.5h, rw_setwalk30@fresh 0/2.3h, tw_polish@lin 0/0.3h, tw_spare@fresh 0/1.2h

#### Arms at 2026-11-28 00:58:28 UTC (store 127086), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 11.2 | 0.0 | 0.00 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 11.2 | 0.0 | 0.00 | | |


## Session end 2026-11-28 01:05 UTC (user ended the session)

**Measured so far: 0 merged instructions in 11.2 CPU-h**, all local, 2 full cores. No Kaggle kernel of this fleet has been harvested yet. The store is 127,086; it moved only through public refreshes.

| engine | queue | CPU-h | merged |
|---|---|---|---|
| rw_sa30 (900 s) | fresh / conv_mul | 3.3 / 0.3 | 0 / 0 |
| rw_setwalk30 (900 s) | fresh / conv_mul | 4.0 / 0.3 | 0 / 0 |
| tw_spare (600 s) | fresh / conv_mul | 2.5 / 0.6 | 0 / 0 |
| tw_polish (60 s) | lin | 0.3 | 0 (15 lineages walked to equal-length variants) |

No arm has 20 CPU-h yet, so none is dropped. Coordinator, local arm B (cons7 build + triwalk polish): +3% to +16.5% over the frontier on top-z puzzles (research/round7/sweep1.log).

**State on Kaggle.** Everything is private and internet is off. Nothing was launched after 23:49.
- elf-c01 v6 [tasks], CPU: running since 23:33, 4.5 h budget, ends about 04:15. 202 lineage tasks (tw_polish / tw_spare / tw_anneal / rw_setwalk30 @lin), cycled until the budget ends.
- elf-c02 v3 [tasks], CPU: running since 23:48, ends about 04:30. 6 fresh puzzles x 12 tasks, cycled.
- elf-t01 v1 [tasks_tpu], TpuV5E8: queued for TPU capacity since 22:53. Runs 7.83 h once started, with the portfolio A 40 / B 30 / C 30 as pushed. TPU quota is 0 of 20 h used; next refresh 2026-12-05 00:00 UTC.
- Local: fleet loop stopped; shard 2 stopped and harvested. STOP, STOP_LAUNCH, STOP_LOCAL and STOP_ACCEL are set in kaggle/.

**Harvest later.** Harvest only; the STOP_* files block all launches:
    cd /home/user/classy/elf && python3 kaggle/fleet.py poll && python3 kaggle/fleet.py arms
Run this after about 04:30 for elf-c01/c02, and after elf-t01 completes. Check its status with
    python3 -c "import sys; sys.path.insert(0,'kaggle'); import kapi; print(kapi.kernel_status('elf-t01'))"
Restart the fleet:
    rm -f kaggle/STOP kaggle/STOP_LAUNCH kaggle/STOP_LOCAL kaggle/STOP_ACCEL
    nohup python3 kaggle/fleet.py loop --every 300 >> store/logs/kaggle_fleet.out 2>&1 &
Keep kaggle/STOP_ACCEL if no new TPU session should be pushed after elf-t01. Keep kaggle/STOP_LOCAL to keep local cores free.

**Open issues.**
- casmi contention: the user's casmi project held all 5 batch CPU sessions from 18:30 to 23:30. The rule is max 2 Santa slots, only into free account room (account_cpu_sessions); casmi kernels are never touched.
- Local cores: the 4-core local config (tasks_local workers 4, nice 10) was blocked by the permission classifier. Local stays at 2 workers unless the user approves it directly.
- TPU: only 1 TPU batch session is allowed. The 1-minute probe was deleted to make room (DeleteKernel RPC; the API exposes no session id to cancel). elf-t01 had been queued about 2 h at the end of the session, so its nproc is still unknown. It is logged in its stats.json `hw` field at harvest.
- A kernel queued for more than 15 min no longer holds its puzzles. Next TPU sessions also pick up the dataset's current fresh_queue.json at start; elf-t01 predates this.

**Next steps.**
1. Harvest elf-c01/c02/t01 and judge the arms on the TPU per-arm numbers. Drop arms below 0.3/CPU-h after 20 CPU-h.
2. Give CPU slots the fresh queue (50 waiting, including 46 from goodpjw2008's 00:43 update) and the lineages.
3. Next TPU portfolio is A 60 / B 10 / C 30 (already in fleet_config.json).
4. Add new public programs that tie or nearly tie (not only strictly shorter ones) from the hourly refresh to the lineage pool.
- 2026-12-07 02:03:57 UTC harvested elf-c01 v6 [tasks] (complete): kernel gain 5, merged gain 5 on 2 puzzles (0 rejected), lineages 120 updated (+232), 18.0 CPU-h, store now 127081; arms rw_setwalk30@lin 0/2.3h, tw_anneal@lin 5/6.0h, tw_polish@lin 0/4.2h, tw_spare@lin 0/5.6h; scored_0547 101->99 tw_anneal@lin, scored_0716 110->107 tw_anneal@lin
- 2026-12-07 02:03:59 UTC harvested elf-c02 v3 [tasks] (complete): kernel gain 3, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 17.9 CPU-h, store now 127079; arms rw_sa30@fresh 0/4.4h, rw_setwalk30@fresh 0/6.0h, tw_anneal@fresh 3/6.6h, tw_spare@fresh 0/1.0h; scored_0226 111->109 tw_anneal@fresh
- 2026-12-07 02:03:59 UTC elf-t01 v1 ended with status cancelAcknowledged: 
- 2026-12-07 02:04:01 UTC   elf-t01: 98 new lineages from fresh builds added to the pool (now 1576)
- 2026-12-07 02:04:01 UTC harvested elf-t01 v1 [tasks_tpu] (cancelAcknowledged): kernel gain 53, merged gain 43 on 25 puzzles (0 rejected), lineages 81 updated (+51), 398.0 CPU-h, store now 127036; arms build_tw@build 4/103.6h, rw_sa30L@fresh 0/25.3h, rw_sa30L@lin 0/52.0h, tw_live@build 0/1.3h, tw_live@conv 30/113.0h, tw_live@mul 3/13.5h, tw_spareL@fresh 9/28.0h, tw_spareL@lin 7/61.3h; scored_0812 95->94 tw_spareL@fresh, scored_0429 103->101 tw_live@mul, scored_0713 94->91 tw_live@mul, scored_0547 99->97 tw_spareL@fresh, scored_0329 113->112 tw_spareL@fresh, scored_0071 106->103 tw_spareL@fresh, scored_0131 88->87 build_tw@build, scored_0835 100->99 tw_live@conv, scored_0686 86->85 build_tw@build, scored_0833 108->106 tw_live@conv, scored_0205 122->121 tw_live@conv, scored_0105 144->142 tw_live@conv, scored_0081 115->113 tw_live@conv, scored_0895 112->110 tw_live@conv, scored_0441 167->166 tw_live@conv
- 2026-12-07 02:04:01 UTC fresh: 26 puzzles changed since last look (scored_0048,scored_0071,scored_0081,scored_0105,scored_0131,scored_0205,scored_0220,scored_0226,scored_0329,scored_0372,scored_0429,scored_0441...); fresh queue now 73

#### Arms at 2026-12-07 02:04:01 UTC (store 127036), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 1 | 6.0 | 5.0 | 0.83 | 5 | 23 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 5.6 | 0.0 | 0.00 | 0 | 25 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 445.1 | 50.0 | 0.11 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 1 | 6.0 | 5.0 | 0.83 | 5 | 23 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 5.6 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 35.9 | 7.0 | 0.19 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 11.2 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 398.0 | 43.0 | 0.11 | | |

- 2026-12-07 02:04:43 UTC dataset versioned ograhulrajkumar/elf-compute with store total 127036 (57 files)
- 2026-12-07 02:07:21 UTC fresh: 497 puzzles changed since last look (scored_0002,scored_0003,scored_0004,scored_0010,scored_0013,scored_0015,scored_0020,scored_0021,scored_0023,scored_0026,scored_0030,scored_0031...); fresh queue now 517
- 2026-12-07 02:07:24 UTC launched elf-t01 v2 [tasks_tpu/tpu]: 2272 tasks on 976 puzzles + 1296 lineages, budget 7.83 h, 517 fresh; arms {"tw_live@conv": 348, "tw_live@lin": 904, "tw_live@mul": 111, "tw_spareL@fresh": 517, "tw_spareL@lin": 392} (454 KB)
- 2026-12-07 02:35:35 UTC fleet loop started (pid 728)
- 2026-12-07 02:35:40 UTC launched elf-c01 v7 [tasks]: 228 tasks on 198 puzzles + 153 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv": 8, "tw_anneal@conv_mul": 21, "tw_anneal@lin": 151, "tw_spare@conv": 20, "tw_spare@conv_mul": 26, "tw_spare@lin": 2} (199 KB)
- 2026-12-07 02:35:42 UTC launched elf-c02 v4 [tasks]: 229 tasks on 200 puzzles + 144 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv": 12, "tw_anneal@conv_mul": 27, "tw_anneal@lin": 140, "tw_spare@conv": 18, "tw_spare@conv_mul": 28, "tw_spare@lin": 4} (214 KB)
- 2026-12-07 02:40:43 UTC fresh: 1 puzzles changed since last look (scored_0757); fresh queue now 1
- 2026-12-07 02:45:43 UTC fleet code changed, re-exec
- 2026-12-07 02:45:43 UTC fleet loop started (pid 728)
- 2026-12-07 02:46:23 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125080 (57 files)
- 2026-12-07 02:46:23 UTC launched local-01 (local, 2 cores, pid 2722) [tasks_local]: 29 tasks on 28 puzzles, budget 3.00 h, 1 fresh; arms {"tw_anneal@conv": 2, "tw_anneal@conv_mul": 3, "tw_anneal@fresh": 1, "tw_anneal@lin": 16, "tw_spare@conv_mul": 4, "tw_spare@fresh": 1, "tw_spare@lin": 2}
- 2026-12-07 03:01:25 UTC fleet code changed, re-exec
- 2026-12-07 03:01:25 UTC fleet loop started (pid 728)
- 2026-12-07 03:12:12 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125080 (57 files)
- 2026-12-07 03:17:13 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 03:22:14 UTC fresh: 2 puzzles changed since last look (scored_0238,scored_0342); fresh queue now 2
- 2026-12-07 03:22:58 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125078 (57 files)
- 2026-12-07 03:27:58 UTC fleet code changed, re-exec
- 2026-12-07 03:27:58 UTC fleet loop started (pid 728)
- 2026-12-07 03:27:59 UTC harvested local-01 v1796611583 [tasks_local] (ended): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 2 updated (+3), 1.1 CPU-h, store now 125078; arms tw_anneal@conv_mul 0/0.3h, tw_anneal@fresh 0/0.3h, tw_anneal@lin 0/0.3h, tw_spare@fresh 0/0.2h, tw_spare@lin 0/0.2h

#### Arms at 2026-12-07 03:28:00 UTC (store 125078), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 2 | 6.3 | 5.0 | 0.80 | 5 | 24 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 5.7 | 0.0 | 0.00 | 0 | 27 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 446.1 | 50.0 | 0.11 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 1 | 6.0 | 5.0 | 0.83 | 5 | 23 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 5.6 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 35.9 | 7.0 | 0.19 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 1 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 0.2 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 12.2 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 398.0 | 43.0 | 0.11 | | |

- 2026-12-07 03:38:02 UTC fresh: 2 puzzles changed since last look (scored_0059,scored_0878); fresh queue now 4
- 2026-12-07 03:43:02 UTC fleet code changed, re-exec
- 2026-12-07 03:43:02 UTC fleet loop started (pid 728)
- 2026-12-07 03:43:45 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125076 (57 files)
- 2026-12-07 03:43:45 UTC STOP file found, fleet loop exits
- 2026-12-07 03:46:24 UTC push elf-t01 FAILED: Maximum batch TPU session count of 1 reached.
- 2026-12-07 03:46:39 UTC fleet loop started (pid 16084)
- 2026-12-07 04:11:44 UTC fleet code changed, re-exec
- 2026-12-07 04:11:44 UTC fleet loop started (pid 16084)
- 2026-12-07 04:12:30 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125076 (57 files)
- 2026-12-07 04:33:19 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125076 (57 files)
- 2026-12-07 04:38:20 UTC fresh: 2 puzzles changed since last look (scored_0380,scored_0632); fresh queue now 6
- 2026-12-07 05:34:12 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125074 (57 files)
- 2026-12-07 05:39:13 UTC fresh: 1 puzzles changed since last look (scored_0332); fresh queue now 7
- 2026-12-07 06:19:19 UTC fleet code changed, re-exec
- 2026-12-07 06:19:19 UTC fleet loop started (pid 16084)
- 2026-12-07 06:20:03 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125071 (58 files)
- 2026-12-07 06:40:06 UTC fresh: 3 puzzles changed since last look (scored_0688,scored_0700,scored_0885); fresh queue now 10
- 2026-12-07 07:20:53 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125068 (58 files)
- 2026-12-07 07:40:55 UTC fresh: 3 puzzles changed since last look (scored_0531,scored_0920,scored_0990); fresh queue now 13
- 2026-12-07 08:10:59 UTC fleet code changed, re-exec
- 2026-12-07 08:10:59 UTC fleet loop started (pid 16084)
- 2026-12-07 08:12:17 UTC fleet loop started (pid 217)
- 2026-12-07 08:12:28 UTC launched local-01 (local, 2 cores, pid 241) [tasks_local]: 48 tasks on 47 puzzles, budget 3.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 2, "tw_anneal@lin": 1, "tw_anneal_s@conv_pure": 15, "tw_anneal_s@lin": 20, "tw_rex@conv_pure": 5, "tw_rex@lin": 3, "tw_spare@conv_pure": 2}
- 2026-12-07 08:17:29 UTC fresh: 1 puzzles changed since last look (scored_0990); fresh queue now 13
- 2026-12-07 08:23:11 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125064 (58 files)
- 2026-12-07 09:18:20 UTC fresh: 2 puzzles changed since last look (scored_0920,scored_0983); fresh queue now 14
- 2026-12-07 09:24:02 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125062 (58 files)
- 2026-12-07 11:14:21 UTC harvested local-01 v1796631148 [tasks_local] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 19 updated (+0), 5.9 CPU-h, store now 125062; arms tw_anneal@conv_pure 0/0.5h, tw_anneal@lin 0/0.3h, tw_anneal_s@conv_pure 0/0.8h, tw_anneal_s@lin 0/0.8h, tw_rex@conv_pure 0/1.9h, tw_rex@lin 0/1.5h, tw_spare@conv_pure 0/0.3h

#### Arms at 2026-12-07 11:14:21 UTC (store 125062), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 3 | 6.5 | 5.0 | 0.77 | 5 | 24 |
| tw_anneal_s | conv_pure | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 5.7 | 0.0 | 0.00 | 0 | 27 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 452.1 | 50.0 | 0.11 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 1 | 6.0 | 5.0 | 0.83 | 5 | 23 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 5.6 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 35.9 | 7.0 | 0.19 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 0.5 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_pure | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 0.2 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 18.2 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 398.0 | 43.0 | 0.11 | | |

- 2026-12-07 11:14:22 UTC launched local-01 (local, 2 cores, pid 10505) [tasks_local]: 66 tasks on 59 puzzles, budget 3.00 h, 1 fresh; arms {"tw_anneal@conv_mul": 3, "tw_anneal@conv_pure": 1, "tw_anneal@lin": 3, "tw_anneal_s@conv_pure": 10, "tw_anneal_s@fresh": 1, "tw_anneal_s@lin": 35, "tw_rex@conv_mul": 1, "tw_rex@lin": 1, "tw_spare@conv_mul": 6, "tw_spare@conv_pure": 4, "tw_spare@fresh": 1}
- 2026-12-07 11:19:22 UTC fresh: 2 puzzles changed since last look (scored_0774,scored_0799); fresh queue now 15
- 2026-12-07 11:20:06 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125060 (58 files)
- 2026-12-07 11:35:08 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 11:35:09 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 11:35:09 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 11:40:10 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:00:13 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:00:13 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:00:13 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:05:14 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:05:14 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:05:14 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:10:14 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:10:15 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:10:15 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:15:15 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:15:16 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:15:16 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:20:16 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:20:16 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:20:17 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 12:20:17 UTC fresh: 1 puzzles changed since last look (scored_0935); fresh queue now 16
- 2026-12-07 12:21:01 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125059 (58 files)
- 2026-12-07 13:21:13 UTC fresh: 2 puzzles changed since last look (scored_0540,scored_0699); fresh queue now 18
- 2026-12-07 13:21:57 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125057 (58 files)
- 2026-12-07 13:37:01 UTC harvested elf-c01 v7 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 108 updated (+28), 44.0 CPU-h, store now 125057; arms tw_anneal@conv 0/1.5h, tw_anneal@conv_mul 0/3.7h, tw_anneal@lin 0/33.1h, tw_spare@conv 0/2.3h, tw_spare@conv_mul 0/3.0h, tw_spare@lin 0/0.3h
- 2026-12-07 13:37:03 UTC harvested elf-c02 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 71 updated (+88), 44.0 CPU-h, store now 125057; arms tw_anneal@conv 0/2.0h, tw_anneal@conv_mul 0/4.0h, tw_anneal@lin 0/32.7h, tw_spare@conv 0/1.7h, tw_spare@conv_mul 0/3.3h, tw_spare@lin 0/0.3h

#### Arms at 2026-12-07 13:37:03 UTC (store 125057), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 7.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 5 | 72.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_pure | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 3 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 4 | 6.4 | 0.0 | 0.00 | 0 | 27 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 540.0 | 50.0 | 0.09 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 3 | 71.8 | 5.0 | 0.07 | 5 | 139 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 6.2 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 123.8 | 7.0 | 0.06 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 0.5 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_pure | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 1 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 0.2 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 18.2 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 398.0 | 43.0 | 0.11 | | |

- 2026-12-07 13:37:11 UTC launched elf-c01 v8 [tasks]: 436 tasks on 355 puzzles + 87 lineages, budget 11.00 h, 1 fresh; arms {"tw_anneal@conv_pure": 36, "tw_anneal_s@conv_mul": 94, "tw_anneal_s@conv_pure": 135, "tw_anneal_s@fresh": 1, "tw_anneal_s@lin": 70, "tw_rex@conv_mul": 13, "tw_rex@conv_pure": 13, "tw_rex@lin": 11, "tw_spare@conv_pure": 56, "tw_spare@fresh": 1, "tw_spare@lin": 6} (250 KB)
- 2026-12-07 13:37:14 UTC launched elf-c02 v5 [tasks]: 91 tasks on 44 puzzles + 47 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 7, "tw_anneal_s@conv_pure": 16, "tw_anneal_s@lin": 42, "tw_rex@conv_pure": 3, "tw_rex@lin": 5, "tw_spare@conv_pure": 18} (99 KB)
- 2026-12-07 14:02:18 UTC elf-t01 is 11.9 h past push and still queued
- 2026-12-07 19:05:02 UTC fleet loop started (pid 7788)
- 2026-12-07 19:05:03 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:05:03 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:05:03 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:05:05 UTC harvested local-01 v1796642062 [tasks_local] (ended): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 38 updated (+0), 5.6 CPU-h, store now 125057; arms tw_anneal@conv_mul 0/0.8h, tw_anneal@conv_pure 0/0.3h, tw_anneal@lin 0/0.8h, tw_anneal_s@conv_pure 0/0.3h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/1.8h, tw_rex@conv_mul 0/0.5h, tw_spare@conv_mul 0/0.7h, tw_spare@conv_pure 0/0.5h, tw_spare@fresh 0/0.2h

#### Arms at 2026-12-07 19:05:05 UTC (store 125057), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 4 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 6 | 73.0 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_pure | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 5 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 4 | 6.4 | 0.0 | 0.00 | 0 | 27 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 545.6 | 50.0 | 0.09 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 3 | 71.8 | 5.0 | 0.07 | 5 | 139 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 6.2 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 123.8 | 7.0 | 0.06 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 3 | 1.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_pure | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_mul | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 2.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 0.2 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 23.8 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 7.0 | 0.25 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 398.0 | 43.0 | 0.11 | | |

- 2026-12-07 19:05:52 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125057 (58 files)
- 2026-12-07 19:06:21 UTC account batch CPU sessions 17/5 in use (casmi-vapc-enum-0,casmi-vapc-enum-1,casmi-vapc-enum-2,casmi-vapc-vt,elf-c01,elf-c02,w1-glgate-cpu-drug1,w1-glgate-cpu-drug2,w1-glgate-cpu-drug3,w1-glgate-cpu-np,w1-glgate-ft-cpu,w1-glgate-ft0-cpu,w13-dreams-window-both,w2-hjcell-cpu,w2-hjpool-cpu,w6-negl-bank-cpu,w8-iceft-np-cpu); our slots 2/5; waiting
- 2026-12-07 19:11:22 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:11:22 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:11:22 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:11:22 UTC fresh: 7 puzzles changed since last look (scored_0179,scored_0215,scored_0262,scored_0303,scored_0540,scored_0594,scored_0799); fresh queue now 22
- 2026-12-07 19:16:27 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:16:27 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:16:27 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:21:32 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:21:33 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:21:33 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:26:38 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:26:38 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:26:38 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:31:43 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:31:43 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:31:43 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:36:47 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:36:47 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:36:47 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:41:52 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:41:52 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:41:52 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:46:57 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:46:57 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:46:57 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:52:02 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:52:02 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:52:02 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:52:44 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125048 (58 files)
- 2026-12-07 19:57:48 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:57:48 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 19:57:49 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:02:53 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:02:53 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:02:53 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:07:58 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:07:58 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:07:58 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:07:58 UTC fresh: 1 puzzles changed since last look (scored_0328); fresh queue now 23
- 2026-12-07 20:08:03 UTC account batch CPU sessions 17/5 in use (casmi-vapc-enum-0,casmi-vapc-enum-1,casmi-vapc-enum-2,casmi-vapc-vt,elf-c01,elf-c02,w1-glgate-cpu-drug1,w1-glgate-cpu-drug2,w1-glgate-cpu-drug3,w1-glgate-cpu-np,w1-glgate-ft-cpu,w1-glgate-ft0-cpu,w13-dreams-window-both,w2-hjcell-cpu,w2-hjpool-cpu,w6-negl-bank-cpu,w8-iceft-np-cpu); our slots 2/5; waiting
- 2026-12-07 20:13:04 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:13:04 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:13:04 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:18:09 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:18:09 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:18:09 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:23:14 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:23:14 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:23:14 UTC status elf-t01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-07 20:28:19 UTC elf-t01 v2 ended with status cancelAcknowledged: 
- 2026-12-07 20:28:21 UTC harvested elf-t01 v2 [tasks_tpu] (cancelAcknowledged): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 227 updated (+664), 228.0 CPU-h, store now 125046; arms tw_live@lin 1/184.0h, tw_spareL@fresh 0/44.0h; scored_0898 75->74 tw_live@lin
- 2026-12-07 20:28:21 UTC fresh: 1 puzzles changed since last look (scored_0898); fresh queue now 24

#### Arms at 2026-12-07 20:28:21 UTC (store 125046), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 4 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 6 | 73.0 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_pure | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | lin | 1 | 184.0 | 1.0 | 0.01 | 1 | 664 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 5 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 4 | 6.4 | 0.0 | 0.00 | 0 | 27 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 773.7 | 51.0 | 0.07 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 3 | 71.8 | 5.0 | 0.07 | 5 | 139 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 6.2 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 123.8 | 7.0 | 0.06 | | |

Site local:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 2 | 3.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 3 | 1.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_pure | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 2.5 | 0.0 | 0.00 | 0 | 0 |
| tw_polish | lin | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_mul | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 1.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 2.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 1 | 0.2 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 23.8 | 0.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 4.0 | 0.04 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | lin | 1 | 184.0 | 1.0 | 0.01 | 1 | 664 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 626.0 | 44.0 | 0.07 | | |

- 2026-12-07 20:28:24 UTC launched elf-t01 v3 [tasks_tpu/tpu]: 411 tasks on 93 puzzles + 317 lineages, budget 7.83 h, 0 fresh; arms {"build_tw@build": 11, "tw_live@big_rand": 57, "tw_live@conv_pure": 10, "tw_live@lin": 22, "tw_live@mul": 6, "tw_live@replay_180": 200, "tw_live@replay_3600": 10, "tw_live@replay_600": 60, "tw_rex@conv_pure": 3, "tw_rex@lin": 8, "tw_rex@mul": 2, "tw_rex@replay_3600": 10, "tw_spareL@conv_pure": 3, "tw_spareL@lin": 7, "tw_spareL@mul": 2} (58 KB)
- 2026-12-07 20:28:34 UTC launched elf-c03 v3 [tasks]: 12 tasks on 12 puzzles + 0 lineages, budget 4.00 h, 0 fresh; arms {"tw_anneal@big_rand": 12} (68 KB)
- 2026-12-07 20:54:36 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125046 (58 files)
- 2026-12-07 21:09:52 UTC fresh: 1 puzzles changed since last look (scored_0516); fresh queue now 25
- 2026-12-07 21:09:56 UTC account batch CPU sessions 5/5 in use (elf-c01,elf-c02,elf-c03,w13-dreams-window-both,w2-hjbank-cpu); our slots 3/5; waiting
- 2026-12-07 21:20:10 UTC launched elf-c04 v3 [tasks]: 67 tasks on 38 puzzles + 29 lineages, budget 4.00 h, 0 fresh; arms {"tw_anneal@big_rand": 12, "tw_anneal@conv_pure": 5, "tw_anneal@lin": 2, "tw_anneal_s@conv_mul": 8, "tw_anneal_s@conv_pure": 1, "tw_anneal_s@lin": 10, "tw_rex@conv_mul": 2, "tw_rex@conv_pure": 4, "tw_rex@lin": 11, "tw_spare@conv_pure": 6, "tw_spare@lin": 6} (94 KB)
- 2026-12-07 21:56:27 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125044 (58 files)
- 2026-12-07 22:11:44 UTC fresh: 2 puzzles changed since last look (scored_0026,scored_0516); fresh queue now 26
- 2026-12-07 22:11:48 UTC account batch CPU sessions 5/5 in use (elf-c01,elf-c02,elf-c03,elf-c04,w13-dreams-window-both); our slots 4/5; waiting
- 2026-12-07 22:58:16 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125042 (58 files)
- 2026-12-07 23:13:30 UTC fresh: 2 puzzles changed since last look (scored_0026,scored_0900); fresh queue now 27
- 2026-12-07 23:13:33 UTC account batch CPU sessions 5/5 in use (elf-c01,elf-c02,elf-c03,elf-c04,w13-dreams-window-both); our slots 4/5; waiting
- 2026-12-08 00:11:18 UTC fleet loop started (pid 479)
- 2026-12-08 00:12:03 UTC dataset created Preeth980/elf-compute with store total 125040 (52 files)
- 2026-12-08 00:12:05 UTC launched elf-t01 v1 [tasks_tpu/tpu]: 2110 tasks on 545 puzzles + 883 lineages, budget 7.83 h, 0 fresh; arms {"build_tw@build": 158, "tw_live@big_rand": 792, "tw_live@conv_pure": 155, "tw_live@lin": 362, "tw_live@mul": 11, "tw_live@replay_180": 200, "tw_live@replay_3600": 10, "tw_live@replay_600": 60, "tw_rex@conv_pure": 54, "tw_rex@lin": 121, "tw_rex@mul": 1, "tw_rex@replay_3600": 10, "tw_spareL@conv_pure": 51, "tw_spareL@lin": 120, "tw_spareL@mul": 5} (76 KB)
- 2026-12-08 00:12:08 UTC launched elf-c01 v1 [tasks]: 141 tasks on 141 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_mul": 15, "tw_anneal@conv_pure": 5, "tw_anneal_s@conv_mul": 51, "tw_anneal_s@conv_pure": 21, "tw_rex@conv_mul": 14, "tw_rex@conv_pure": 3, "tw_spare@conv_mul": 20, "tw_spare@conv_pure": 12} (107 KB)
- 2026-12-08 00:17:10 UTC elf-c01 v1 ended with status error: 
- 2026-12-08 00:17:11 UTC   elf-c01 kernel died fast (0 CPU-s); profile tasks fail count 1
- 2026-12-08 00:17:11 UTC harvested elf-c01 v1 [tasks] (error): kernel gain ?, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 0.0 CPU-h, store now 125040; arms 
- 2026-12-08 00:17:11 UTC   elf-c01 produced no stats.json (files: []); see /home/user/classy/elf/store/kaggle_out/elf-c01_v1
- 2026-12-08 00:17:14 UTC launched elf-c01 v2 [tasks]: 141 tasks on 141 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_mul": 9, "tw_anneal@conv_pure": 6, "tw_anneal_s@conv_mul": 70, "tw_anneal_s@conv_pure": 25, "tw_rex@conv_mul": 13, "tw_rex@conv_pure": 3, "tw_spare@conv_mul": 8, "tw_spare@conv_pure": 7} (107 KB)
- 2026-12-08 00:27:22 UTC launched elf-c02 v1 [tasks]: 277 tasks on 207 puzzles + 106 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 1, "tw_anneal@conv_pure": 16, "tw_anneal@lin": 11, "tw_anneal_s@conv_mul": 9, "tw_anneal_s@conv_pure": 80, "tw_anneal_s@lin": 45, "tw_rex@conv_mul": 1, "tw_rex@conv_pure": 12, "tw_rex@lin": 16, "tw_spare@conv_mul": 6, "tw_spare@conv_pure": 14, "tw_spare@lin": 34} (230 KB)
- 2026-12-08 00:27:24 UTC launched elf-c03 v1 [tasks]: 258 tasks on 164 puzzles + 104 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 17, "tw_anneal@lin": 10, "tw_anneal_s@conv_pure": 55, "tw_anneal_s@lin": 60, "tw_rex@conv_pure": 18, "tw_rex@lin": 14, "tw_spare@conv_pure": 32, "tw_spare@lin": 20} (210 KB)
- 2026-12-08 00:27:26 UTC launched elf-c04 v1 [tasks]: 50 tasks on 48 puzzles + 2 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 1, "tw_anneal_s@conv_pure": 10, "tw_rex@conv_pure": 1, "tw_spare@conv_pure": 4, "tw_spare@lin": 2} (97 KB)
- 2026-12-08 00:27:29 UTC launched elf-c05 v1 [tasks]: 32 tasks on 32 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32} (85 KB)
- 2026-12-08 00:32:29 UTC fleet code changed, re-exec
- 2026-12-08 00:32:29 UTC fleet loop started (pid 479)
- 2026-12-08 01:30:38 UTC fleet loop started (pid 198)
- 2026-12-08 01:30:39 UTC fresh: 3 puzzles changed since last look (scored_0062,scored_0621,scored_0758); fresh queue now 3
- 2026-12-08 01:31:17 UTC dataset versioned Preeth980/elf-compute with store total 125037 (52 files)
- 2026-12-08 01:36:17 UTC fleet code changed, re-exec
- 2026-12-08 01:36:17 UTC fleet loop started (pid 198)
- 2026-12-08 01:36:21 UTC launched elf-g11 v1 [tasks_gpu/gpu]: 4 tasks on 3 puzzles + 0 lineages, budget 7.83 h, 1 fresh; arms {"tw_anneal@big_rand": 2, "tw_anneal@fresh": 1, "tw_spare@fresh": 1} (57 KB)
- 2026-12-08 01:41:21 UTC fleet code changed, re-exec
- 2026-12-08 01:41:21 UTC fleet loop started (pid 198)
- 2026-12-08 01:45:06 UTC fleet loop started (pid 310)
- 2026-12-08 01:45:07 UTC fresh: 2 puzzles changed since last look (scored_0026,scored_0885); fresh queue now 4
- 2026-12-08 02:46:12 UTC dataset versioned Preeth980/elf-compute with store total 125033 (52 files)
- 2026-12-08 05:45:46 UTC fresh: 3 puzzles changed since last look (scored_0154,scored_0231,scored_0849); fresh queue now 30
- 2026-12-08 05:46:23 UTC dataset versioned Preeth980/elf-compute with store total 125030 (52 files)
- 2026-12-08 06:46:00 UTC fresh: 3 puzzles changed since last look (scored_0344,scored_0411,scored_0935); fresh queue now 32
- 2026-12-08 07:46:15 UTC dataset versioned Preeth980/elf-compute with store total 125026 (52 files)
- 2026-12-08 08:45:47 UTC fresh: 1 puzzles changed since last look (scored_0170); fresh queue now 33
- 2026-12-08 09:45:30 UTC fresh: 3 puzzles changed since last look (scored_0318,scored_0411,scored_0422); fresh queue now 35
- 2026-12-08 09:46:06 UTC dataset versioned Preeth980/elf-compute with store total 125022 (52 files)
- 2026-12-08 10:45:37 UTC harvested elf-g11 v1 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 31.3 CPU-h, store now 125021; arms tw_anneal@big_rand 0/22.1h, tw_anneal@fresh 0/5.5h, tw_spare@fresh 0/3.7h
- 2026-12-08 10:45:37 UTC fresh: 1 puzzles changed since last look (scored_0412); fresh queue now 36

#### Arms at 2026-12-08 10:45:37 UTC (store 125021), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| all | all | | 0.0 | 0.0 | 0.00 | | |

- 2026-12-08 10:45:39 UTC launched elf-g11 v2 [tasks_gpu/gpu]: 30 tasks on 28 puzzles + 2 lineages, budget 7.83 h, 0 fresh; arms {"tw_anneal@big_rand": 4, "tw_anneal@mid_rand": 23, "tw_anneal_s@conv_pure": 1, "tw_rex@lin": 1, "tw_spare@lin": 1} (79 KB)
- 2026-12-08 11:35:34 UTC harvested elf-c01 v2 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 125020; arms tw_anneal@conv_mul 0/4.6h, tw_anneal@conv_pure 0/4.5h, tw_anneal_s@conv_mul 0/7.8h, tw_anneal_s@conv_pure 0/3.3h, tw_rex@conv_mul 0/13.5h, tw_rex@conv_pure 0/4.4h, tw_spare@conv_mul 0/2.7h, tw_spare@conv_pure 0/3.3h
- 2026-12-08 11:35:36 UTC harvested elf-c02 v1 [tasks] (complete): kernel gain 2, merged gain 2 on 2 puzzles (0 rejected), lineages 72 updated (+8), 44.0 CPU-h, store now 125018; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/0.3h, tw_anneal@conv_pure 0/2.8h, tw_anneal@lin 0/1.9h, tw_anneal_s@conv_mul 0/0.5h, tw_anneal_s@conv_pure 0/3.3h, tw_anneal_s@lin 0/1.8h, tw_rex@conv_mul 0/0.5h, tw_rex@conv_pure 0/3.3h, tw_rex@lin 1/8.5h, tw_spare@conv_mul 1/1.2h, tw_spare@conv_pure 0/1.0h, tw_spare@lin 0/3.0h; scored_0891 101->100 tw_spare@conv_mul, scored_0737 101->100 tw_rex@lin
- 2026-12-08 11:35:38 UTC harvested elf-c03 v1 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 64 updated (+9), 44.0 CPU-h, store now 125017; arms tw_anneal@big_rand 1/16.5h, tw_anneal@conv_pure 0/2.7h, tw_anneal@lin 0/1.8h, tw_anneal_s@conv_pure 0/1.8h, tw_anneal_s@lin 0/2.0h, tw_rex@conv_pure 0/5.5h, tw_rex@lin 0/7.4h, tw_spare@conv_pure 0/4.3h, tw_spare@lin 0/2.0h; scored_0087 232->231 tw_anneal@big_rand
- 2026-12-08 11:35:41 UTC harvested elf-c04 v1 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 2 updated (+0), 43.9 CPU-h, store now 125016; arms tw_anneal@big_rand 1/39.4h, tw_anneal@conv_pure 0/0.5h, tw_anneal_s@conv_pure 0/1.0h, tw_rex@conv_pure 0/1.0h, tw_spare@conv_pure 0/1.3h, tw_spare@lin 0/0.7h; scored_0552 208->207 tw_anneal@big_rand
- 2026-12-08 11:35:43 UTC harvested elf-c05 v1 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 125016; arms tw_anneal@big_rand 0/44.0h
- 2026-12-08 11:35:43 UTC fresh: 5 puzzles changed since last look (scored_0087,scored_0552,scored_0688,scored_0737,scored_0891); fresh queue now 40
- 2026-12-08 11:36:20 UTC dataset versioned Preeth980/elf-compute with store total 125016 (52 files)
- 2026-12-08 11:36:22 UTC launched elf-g12 v1 [tasks_gpu/gpu]: 195 tasks on 156 puzzles + 77 lineages, budget 7.83 h, 2 fresh; arms {"tw_anneal@big_rand": 23, "tw_anneal@conv_mul": 1, "tw_anneal@conv_pure": 2, "tw_anneal@lin": 14, "tw_anneal@mid_rand": 23, "tw_anneal_s@conv_mul": 10, "tw_anneal_s@conv_pure": 10, "tw_anneal_s@fresh": 2, "tw_anneal_s@lin": 50, "tw_rex@conv_pure": 1, "tw_rex@fresh": 2, "tw_rex@lin": 5, "tw_spare@conv_mul": 40, "tw_spare@conv_pure": 4, "tw_spare@lin": 8} (175 KB)
- 2026-12-08 11:36:26 UTC launched elf-c01 v3 [tasks]: 286 tasks on 227 puzzles + 123 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 2, "tw_anneal@conv_pure": 6, "tw_anneal@lin": 14, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 5, "tw_anneal_s@conv_pure": 20, "tw_anneal_s@lin": 85, "tw_rex@conv_mul": 1, "tw_rex@conv_pure": 2, "tw_rex@lin": 6, "tw_spare@conv_mul": 57, "tw_spare@conv_pure": 6, "tw_spare@lin": 18} (243 KB)
- 2026-12-08 11:36:28 UTC launched elf-c02 v2 [tasks]: 279 tasks on 221 puzzles + 182 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 6, "tw_anneal@lin": 43, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 15, "tw_anneal_s@lin": 110, "tw_rex@conv_pure": 6, "tw_rex@lin": 5, "tw_spare@conv_pure": 6, "tw_spare@lin": 24} (277 KB)
- 2026-12-08 11:36:31 UTC launched elf-c03 v2 [tasks_hot]: 305 tasks on 222 puzzles + 42 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 19, "tw_anneal@hot_rand": 81, "tw_anneal@lin": 8, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 90, "tw_anneal_s@lin": 27, "tw_rex@conv_pure": 11, "tw_rex@lin": 1, "tw_spare@conv_pure": 30, "tw_spare@lin": 6} (199 KB)
- 2026-12-08 11:36:33 UTC launched elf-c04 v2 [tasks_hot]: 179 tasks on 125 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 5, "tw_anneal@hot_rand": 81, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 40, "tw_rex@conv_pure": 7, "tw_spare@conv_pure": 14} (131 KB)
- 2026-12-08 11:36:35 UTC launched elf-c05 v2 [tasks]: 64 tasks on 64 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@mid_rand": 32} (106 KB)
- 2026-12-08 11:45:48 UTC fresh: 8 puzzles changed since last look (scored_0013,scored_0139,scored_0232,scored_0248,scored_0526,scored_0708,scored_0765,scored_0877); fresh queue now 46

#### Arms at 2026-12-08 11:45:48 UTC (store 125008), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 5 | 138.0 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 251.0 | 4.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 4 | 115.9 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 219.7 | 4.0 | 0.02 | | |

- 2026-12-08 12:45:55 UTC elf-t01 is 12.6 h past push and still queued
- 2026-12-08 12:46:33 UTC dataset versioned Preeth980/elf-compute with store total 125008 (52 files)
- 2026-12-08 13:45:52 UTC fresh: 3 puzzles changed since last look (scored_0062,scored_0489,scored_0740); fresh queue now 48
- 2026-12-08 14:45:52 UTC elf-t01 v1 ended with status error: 
- 2026-12-08 14:45:53 UTC harvested elf-t01 v1 [tasks_tpu] (error): kernel gain 53, merged gain 0 on 0 puzzles (0 rejected), lineages 7 updated (+0), 398.0 CPU-h, store now 124998; arms build_tw@build 4/103.6h, rw_sa30L@fresh 0/25.3h, rw_sa30L@lin 0/52.0h, tw_live@build 0/1.3h, tw_live@conv 30/113.0h, tw_live@mul 3/13.5h, tw_spareL@fresh 9/28.0h, tw_spareL@lin 7/61.3h
- 2026-12-08 14:45:53 UTC fresh: 5 puzzles changed since last look (scored_0010,scored_0048,scored_0122,scored_0135,scored_0422); fresh queue now 52

#### Arms at 2026-12-08 14:45:53 UTC (store 124998), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 0.0 | 0.00 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_anneal | big_rand | 5 | 138.0 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 0.0 | 0.00 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 0.0 | 0.00 | 3 | 0 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | fresh | 1 | 28.0 | 0.0 | 0.00 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 0.0 | 0.00 | 7 | 44 |
| all | all | | 649.0 | 4.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 4 | 115.9 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 219.7 | 4.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 103.6 | 0.0 | 0.00 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 0.0 | 0.00 | 30 | 0 |
| tw_live | mul | 1 | 13.5 | 0.0 | 0.00 | 3 | 0 |
| tw_spareL | fresh | 1 | 28.0 | 0.0 | 0.00 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 0.0 | 0.00 | 7 | 44 |
| all | all | | 398.0 | 0.0 | 0.00 | | |

- 2026-12-08 14:46:32 UTC dataset versioned Preeth980/elf-compute with store total 124998 (52 files)
- 2026-12-08 14:46:34 UTC launched elf-t01 v2 [tasks_tpu/tpu]: 803 tasks on 171 puzzles + 393 lineages, budget 7.83 h, 2 fresh; arms {"build_tw@build": 43, "tw_live@big_rand": 180, "tw_live@conv_pure": 9, "tw_live@fresh": 6, "tw_live@lin": 68, "tw_live@mid_rand": 108, "tw_live@mul": 32, "tw_live@replay_180": 200, "tw_live@replay_3600": 10, "tw_live@replay_600": 60, "tw_rex@conv_pure": 4, "tw_rex@fresh": 2, "tw_rex@lin": 23, "tw_rex@mul": 10, "tw_rex@replay_3600": 10, "tw_spareL@conv_pure": 5, "tw_spareL@fresh": 2, "tw_spareL@lin": 22, "tw_spareL@mul": 9} (62 KB)
- 2026-12-08 15:45:45 UTC fresh: 5 puzzles changed since last look (scored_0352,scored_0357,scored_0626,scored_0649,scored_0885); fresh queue now 54
- 2026-12-08 16:45:38 UTC fresh: 2 puzzles changed since last look (scored_0157,scored_0164); fresh queue now 56

#### Arms at 2026-12-08 16:45:38 UTC (store 124989), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 5 | 138.0 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 251.0 | 4.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 4 | 115.9 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal | conv_mul | 2 | 4.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 10.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 2 | 3.7 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal_s | conv_mul | 2 | 8.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 3.8 | 0.0 | 0.00 | 0 | 7 |
| tw_rex | conv_mul | 2 | 14.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 15.9 | 1.0 | 0.06 | 1 | 7 |
| tw_spare | conv_mul | 2 | 3.8 | 1.0 | 0.26 | 1 | 0 |
| tw_spare | conv_pure | 4 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 5.6 | 0.0 | 0.00 | 0 | 2 |
| all | all | | 219.7 | 4.0 | 0.02 | | |

- 2026-12-08 16:46:17 UTC dataset versioned Preeth980/elf-compute with store total 124989 (52 files)
- 2026-12-08 17:45:31 UTC fresh: 5 puzzles changed since last look (scored_0322,scored_0334,scored_0507,scored_0540,scored_0847); fresh queue now 60
- 2026-12-08 18:45:51 UTC fresh: 13 puzzles changed since last look (scored_0013,scored_0115,scored_0139,scored_0140,scored_0248,scored_0313,scored_0317,scored_0460,scored_0507,scored_0634,scored_0678,scored_0739...); fresh queue now 69
- 2026-12-08 18:46:30 UTC dataset versioned Preeth980/elf-compute with store total 124965 (52 files)
- 2026-12-08 19:45:40 UTC fresh: 6 puzzles changed since last look (scored_0013,scored_0232,scored_0460,scored_0748,scored_0829,scored_0969); fresh queue now 71
- 2026-12-08 20:45:50 UTC fresh: 4 puzzles changed since last look (scored_0281,scored_0290,scored_0380,scored_0689); fresh queue now 74
- 2026-12-08 20:46:28 UTC dataset versioned Preeth980/elf-compute with store total 124954 (52 files)
- 2026-12-08 21:45:47 UTC fresh: 3 puzzles changed since last look (scored_0838,scored_0900,scored_0935); fresh queue now 75
- 2026-12-08 22:45:35 UTC harvested elf-c01 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 79 updated (+8), 43.9 CPU-h, store now 124950; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/0.5h, tw_anneal@conv_pure 0/0.8h, tw_anneal@lin 0/1.8h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/0.3h, tw_anneal_s@conv_pure 0/0.2h, tw_anneal_s@lin 0/3.6h, tw_rex@conv_mul 0/0.5h, tw_rex@lin 0/0.7h, tw_spare@conv_mul 0/9.5h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/1.5h
- 2026-12-08 22:45:37 UTC harvested elf-c02 v2 [tasks] (complete): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 104 updated (+11), 43.9 CPU-h, store now 124950; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_pure 0/0.5h, tw_anneal@lin 1/9.5h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/0.5h, tw_anneal_s@lin 0/3.4h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 0/1.6h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/2.3h
- 2026-12-08 22:45:39 UTC harvested elf-c03 v2 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 36 updated (+3), 43.9 CPU-h, store now 124950; arms tw_anneal@conv_pure 0/2.3h, tw_anneal@hot_rand 0/20.3h, tw_anneal@lin 0/2.3h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/2.8h, tw_anneal_s@lin 0/1.4h, tw_rex@conv_pure 0/1.1h, tw_rex@lin 0/1.0h, tw_spare@conv_pure 0/4.0h, tw_spare@lin 0/1.0h
- 2026-12-08 22:45:41 UTC harvested elf-c04 v2 [tasks_hot] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124948; arms tw_anneal@conv_pure 0/1.3h, tw_anneal@hot_rand 0/26.6h, tw_anneal@mid_rand 2/8.3h, tw_anneal_s@conv_pure 0/2.0h, tw_rex@conv_pure 0/3.5h, tw_spare@conv_pure 0/2.3h; scored_0407 149->147 tw_anneal@mid_rand
- 2026-12-08 22:45:42 UTC harvested elf-c05 v2 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124948; arms tw_anneal@big_rand 0/32.0h, tw_anneal@mid_rand 0/11.9h
- 2026-12-08 22:45:43 UTC elf-g11 is 12.0 h past push and still running
- 2026-12-08 22:45:43 UTC fresh: 2 puzzles changed since last look (scored_0407,scored_0832); fresh queue now 77

#### Arms at 2026-12-08 22:45:43 UTC (store 124948), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 8 | 202.0 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 3 | 5.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 8 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 2 | 46.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 5 | 17.2 | 0.0 | 0.00 | 1 | 12 |
| tw_anneal | mid_rand | 5 | 44.2 | 2.0 | 0.05 | 2 | 0 |
| tw_anneal_s | conv_mul | 3 | 8.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 8 | 14.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 12.1 | 0.0 | 0.00 | 0 | 16 |
| tw_rex | conv_mul | 3 | 14.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 7 | 20.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 5 | 19.2 | 1.0 | 0.05 | 1 | 8 |
| tw_spare | conv_mul | 3 | 13.3 | 1.0 | 0.07 | 1 | 0 |
| tw_spare | conv_pure | 8 | 17.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 10.5 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 470.8 | 6.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 1 | 22.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 31.3 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 7 | 179.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 3 | 5.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 8 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 2 | 46.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 5 | 17.2 | 0.0 | 0.00 | 1 | 12 |
| tw_anneal | mid_rand | 5 | 44.2 | 2.0 | 0.05 | 2 | 0 |
| tw_anneal_s | conv_mul | 3 | 8.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 8 | 14.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 12.1 | 0.0 | 0.00 | 0 | 16 |
| tw_rex | conv_mul | 3 | 14.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 7 | 20.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 5 | 19.2 | 1.0 | 0.05 | 1 | 8 |
| tw_spare | conv_mul | 3 | 13.3 | 1.0 | 0.07 | 1 | 0 |
| tw_spare | conv_pure | 8 | 17.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 10.5 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 439.5 | 6.0 | 0.01 | | |

- 2026-12-08 22:46:19 UTC dataset versioned Preeth980/elf-compute with store total 124948 (52 files)
- 2026-12-08 22:47:03 UTC launched elf-c01 v4 [tasks]: 246 tasks on 195 puzzles + 87 lineages, budget 11.00 h, 2 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 14, "tw_anneal@conv_pure": 5, "tw_anneal@lin": 7, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 25, "tw_anneal_s@conv_pure": 10, "tw_anneal_s@fresh": 2, "tw_anneal_s@lin": 50, "tw_rex@conv_mul": 2, "tw_rex@conv_pure": 7, "tw_rex@fresh": 1, "tw_rex@lin": 10, "tw_spare@conv_mul": 24, "tw_spare@conv_pure": 4, "tw_spare@fresh": 1, "tw_spare@lin": 20} (212 KB)
- 2026-12-08 22:47:05 UTC launched elf-c02 v3 [tasks]: 283 tasks on 225 puzzles + 108 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 8, "tw_anneal@lin": 7, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 85, "tw_anneal_s@lin": 55, "tw_rex@conv_pure": 3, "tw_rex@lin": 20, "tw_spare@conv_mul": 1, "tw_spare@conv_pure": 14, "tw_spare@lin": 26} (240 KB)
- 2026-12-08 22:47:07 UTC launched elf-c03 v3 [tasks_hot]: 231 tasks on 131 puzzles + 42 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 4, "tw_anneal@hot_rand": 148, "tw_anneal@lin": 3, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 5, "tw_anneal_s@lin": 20, "tw_rex@lin": 5, "tw_spare@lin": 14} (163 KB)
- 2026-12-08 22:47:09 UTC launched elf-c04 v3 [tasks_hot]: 225 tasks on 127 puzzles + 32 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 3, "tw_anneal@hot_rand": 148, "tw_anneal@lin": 1, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 5, "tw_anneal_s@lin": 15, "tw_rex@conv_pure": 1, "tw_rex@lin": 6, "tw_spare@conv_pure": 4, "tw_spare@lin": 10} (153 KB)
- 2026-12-08 22:47:11 UTC launched elf-c05 v3 [tasks]: 216 tasks on 186 puzzles + 30 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 16, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 88, "tw_anneal_s@lin": 20, "tw_rex@conv_pure": 8, "tw_rex@lin": 5, "tw_spare@conv_pure": 10, "tw_spare@lin": 5} (180 KB)
- 2026-12-08 23:45:51 UTC elf-g12 is 12.2 h past push and still running
- 2026-12-08 23:45:51 UTC fresh: 3 puzzles changed since last look (scored_0023,scored_0297,scored_0832); fresh queue now 77
- 2026-12-09 00:45:46 UTC fresh: 1 puzzles changed since last look (scored_0248); fresh queue now 77
- 2026-12-09 00:46:23 UTC dataset versioned Preeth980/elf-compute with store total 124943 (52 files)
- 2026-12-09 01:45:50 UTC fresh: 3 puzzles changed since last look (scored_0023,scored_0363,scored_0412); fresh queue now 78
- 2026-12-09 02:45:41 UTC elf-t01 is 12.0 h past push and still queued
- 2026-12-09 02:45:42 UTC fresh: 2 puzzles changed since last look (scored_0726,scored_0836); fresh queue now 80
- 2026-12-09 02:46:18 UTC dataset versioned Preeth980/elf-compute with store total 124938 (52 files)
- 2026-12-09 03:45:50 UTC harvested elf-g11 v2 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 2 updated (+0), 31.3 CPU-h, store now 124936; arms tw_anneal@big_rand 0/8.0h, tw_anneal@mid_rand 0/21.1h, tw_anneal_s@conv_pure 0/0.2h, tw_rex@lin 0/1.5h, tw_spare@lin 0/0.5h
- 2026-12-09 03:45:52 UTC harvested elf-g12 v1 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 53 updated (+2), 31.3 CPU-h, store now 124936; arms tw_anneal@big_rand 0/11.5h, tw_anneal@conv_pure 0/0.2h, tw_anneal@lin 0/2.7h, tw_anneal@mid_rand 0/5.8h, tw_anneal_s@conv_mul 0/0.3h, tw_anneal_s@conv_pure 0/0.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/1.6h, tw_rex@fresh 0/1.0h, tw_rex@lin 0/1.5h, tw_spare@conv_mul 0/4.3h, tw_spare@conv_pure 0/0.3h, tw_spare@lin 0/1.5h
- 2026-12-09 03:45:52 UTC fresh: 2 puzzles changed since last look (scored_0734,scored_0797); fresh queue now 82

#### Arms at 2026-12-09 03:45:52 UTC (store 124936), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 10 | 221.5 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 3 | 5.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 9 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 2 | 46.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 6 | 19.9 | 0.0 | 0.00 | 1 | 12 |
| tw_anneal | mid_rand | 7 | 71.1 | 2.0 | 0.03 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 8.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 10 | 15.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 6 | 13.7 | 0.0 | 0.00 | 0 | 17 |
| tw_rex | conv_mul | 3 | 14.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 7 | 20.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 7 | 22.2 | 1.0 | 0.04 | 1 | 8 |
| tw_spare | conv_mul | 4 | 17.7 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 9 | 18.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 12.5 | 0.0 | 0.00 | 0 | 4 |
| all | all | | 533.3 | 6.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 3 | 41.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 2 | 26.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 1 | 1.6 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 2 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 1 | 4.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 93.9 | 0.0 | 0.00 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 7 | 179.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 3 | 5.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 8 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 2 | 46.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 5 | 17.2 | 0.0 | 0.00 | 1 | 12 |
| tw_anneal | mid_rand | 5 | 44.2 | 2.0 | 0.05 | 2 | 0 |
| tw_anneal_s | conv_mul | 3 | 8.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 8 | 14.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 12.1 | 0.0 | 0.00 | 0 | 16 |
| tw_rex | conv_mul | 3 | 14.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 7 | 20.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 5 | 19.2 | 1.0 | 0.05 | 1 | 8 |
| tw_spare | conv_mul | 3 | 13.3 | 1.0 | 0.07 | 1 | 0 |
| tw_spare | conv_pure | 8 | 17.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 10.5 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 439.5 | 6.0 | 0.01 | | |

- 2026-12-09 03:45:54 UTC launched elf-g11 v3 [tasks_gpu/gpu]: 25 tasks on 22 puzzles + 2 lineages, budget 4.47 h, 1 fresh; arms {"tw_anneal@big_rand": 7, "tw_anneal@conv_pure": 1, "tw_anneal@mid_rand": 13, "tw_anneal_s@fresh": 1, "tw_anneal_s@lin": 1, "tw_rex@fresh": 1, "tw_rex@lin": 1} (73 KB)
- 2026-12-13 18:16:23 UTC harvested elf-c01 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 62 updated (+3), 43.9 CPU-h, store now 124933; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/1.1h, tw_anneal@conv_pure 0/0.8h, tw_anneal@lin 0/1.5h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/1.0h, tw_anneal_s@conv_pure 0/0.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/2.3h, tw_rex@conv_mul 0/1.0h, tw_rex@conv_pure 0/2.0h, tw_rex@fresh 0/0.5h, tw_rex@lin 0/4.0h, tw_spare@conv_mul 0/2.7h, tw_spare@conv_pure 0/0.3h, tw_spare@fresh 0/0.2h, tw_spare@lin 0/2.0h
- 2026-12-13 18:16:25 UTC harvested elf-c02 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 77 updated (+0), 43.9 CPU-h, store now 124933; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_pure 0/1.5h, tw_anneal@lin 0/0.8h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/3.3h, tw_anneal_s@lin 0/2.3h, tw_rex@conv_pure 0/1.0h, tw_rex@lin 0/5.5h, tw_spare@conv_mul 0/0.2h, tw_spare@conv_pure 0/2.0h, tw_spare@lin 0/3.5h
- 2026-12-13 18:16:27 UTC harvested elf-c03 v3 [tasks_hot] (complete): kernel gain 2, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124933; arms tw_anneal@hot_rand 2/37.5h, tw_anneal@mid_rand 0/6.4h
- 2026-12-13 18:16:28 UTC harvested elf-c04 v3 [tasks_hot] (complete): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124933; arms tw_anneal@hot_rand 1/37.3h, tw_anneal@mid_rand 0/6.7h
- 2026-12-13 18:16:30 UTC harvested elf-c05 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 29 updated (+2), 43.9 CPU-h, store now 124933; arms tw_anneal@big_rand 0/17.0h, tw_anneal@conv_pure 0/4.0h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/4.4h, tw_anneal_s@lin 0/1.1h, tw_rex@conv_pure 0/4.0h, tw_rex@lin 0/3.0h, tw_spare@conv_pure 0/1.7h, tw_spare@lin 0/0.8h
- 2026-12-13 18:16:32 UTC harvested elf-g11 v3 [tasks_gpu] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 1 updated (+2), 17.8 CPU-h, store now 124932; arms tw_anneal@big_rand 0/8.4h, tw_anneal@conv_pure 0/0.5h, tw_anneal@mid_rand 0/6.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/0.1h, tw_rex@fresh 0/1.0h, tw_rex@lin 1/1.2h; scored_0758 96->95 tw_rex@lin
- 2026-12-13 18:16:32 UTC elf-t01 v2 ended with status cancelAcknowledged: 
- 2026-12-13 18:16:34 UTC   elf-t01: 30 new lineages from fresh builds added to the pool (now 3636)
- 2026-12-13 18:16:34 UTC harvested elf-t01 v2 [tasks_tpu] (cancelAcknowledged): kernel gain 4, merged gain 4 on 2 puzzles (0 rejected), lineages 371 updated (+247), 234.1 CPU-h, store now 124928; arms build_tw@build 0/25.0h, tw_live@big_rand 0/55.3h, tw_live@conv_pure 0/3.0h, tw_live@fresh 1/2.2h, tw_live@lin 1/25.0h, tw_live@mid_rand 0/33.2h, tw_live@mul 0/7.7h, tw_live@replay_180 0/10.0h, tw_live@replay_3600 0/10.0h, tw_live@replay_600 0/10.0h, tw_rex@conv_pure 0/2.0h, tw_rex@fresh 2/2.5h, tw_rex@lin 0/17.5h, tw_rex@mul 0/5.0h, tw_rex@replay_3600 0/10.0h, tw_spareL@conv_pure 0/1.5h, tw_spareL@fresh 0/1.0h, tw_spareL@lin 0/11.0h, tw_spareL@mul 0/2.3h; scored_0740 115->112 tw_rex@fresh, scored_0078 98->97 tw_live@lin
- 2026-12-13 18:16:35 UTC fresh: 5 puzzles changed since last look (scored_0078,scored_0234,scored_0526,scored_0740,scored_0758); fresh queue now 85

#### Arms at 2026-12-13 18:16:35 UTC (store 124928), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 14 | 279.0 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 13 | 22.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 4 | 121.6 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 8 | 22.2 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 13 | 114.7 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal_s | conv_mul | 5 | 9.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 13 | 23.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 19.4 | 0.0 | 0.00 | 0 | 19 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 11 | 29.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 5.0 | 2.0 | 0.40 | 2 | 0 |
| tw_rex | lin | 12 | 53.5 | 2.0 | 0.04 | 2 | 21 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 6 | 20.5 | 1.0 | 0.05 | 1 | 0 |
| tw_spare | conv_pure | 12 | 22.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 18.8 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1005.0 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 4 | 50.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 3 | 33.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 2 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | fresh | 2 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 1 | 4.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 111.7 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 10 | 228.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 11 | 21.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 4 | 121.6 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 7 | 19.5 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 10 | 81.3 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 11 | 22.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 8 | 17.7 | 0.0 | 0.00 | 0 | 18 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 10 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 8 | 31.7 | 1.0 | 0.03 | 1 | 10 |
| tw_spare | conv_mul | 5 | 16.2 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 11 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 9 | 16.8 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 659.2 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-13 18:17:11 UTC dataset versioned Preeth980/elf-compute with store total 124928 (52 files)
- 2026-12-13 18:17:54 UTC launched elf-t01 v3 [tasks_tpu/tpu]: 2283 tasks on 756 puzzles + 633 lineages, budget 7.83 h, 3 fresh; arms {"build_tw@build": 188, "tw_live@big_rand": 786, "tw_live@conv_pure": 113, "tw_live@fresh": 9, "tw_live@lin": 380, "tw_live@mid_rand": 471, "tw_live@mul": 1, "tw_rex@conv_pure": 36, "tw_rex@fresh": 3, "tw_rex@lin": 127, "tw_rex@mul": 2, "tw_spareL@conv_pure": 37, "tw_spareL@fresh": 3, "tw_spareL@lin": 126, "tw_spareL@mul": 1} (79 KB)
- 2026-12-13 18:17:56 UTC launched elf-g11 v4 [tasks_gpu/gpu]: 225 tasks on 225 puzzles + 0 lineages, budget 7.83 h, 0 fresh; arms {"tw_anneal@conv_mul": 18, "tw_anneal@conv_pure": 8, "tw_anneal_s@conv_mul": 50, "tw_anneal_s@conv_pure": 60, "tw_rex@conv_mul": 4, "tw_rex@conv_pure": 9, "tw_spare@conv_mul": 40, "tw_spare@conv_pure": 36} (143 KB)
- 2026-12-13 18:18:01 UTC launched elf-c03 v4 [tasks_hot]: 6 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@hot_rand": 6} (56 KB)
- 2026-12-13 18:18:03 UTC launched elf-c04 v4 [tasks_hot]: 6 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@hot_rand": 6} (56 KB)
- 2026-12-13 18:21:51 UTC dataset versioned Preeth980/elf-compute with store total 124475 (52 files)
- 2026-12-13 18:22:32 UTC fresh: 253 puzzles changed since last look (scored_0001,scored_0002,scored_0004,scored_0010,scored_0020,scored_0028,scored_0030,scored_0033,scored_0034,scored_0037,scored_0043,scored_0048...); fresh queue now 304
- 2026-12-13 18:22:34 UTC launched elf-g12 v2 [tasks_gpu/gpu]: 62 tasks on 54 puzzles + 0 lineages, budget 7.83 h, 8 fresh; arms {"tw_anneal@big_rand": 23, "tw_anneal@fresh": 4, "tw_anneal@mid_rand": 23, "tw_anneal_s@fresh": 5, "tw_rex@fresh": 7} (102 KB)
- 2026-12-13 18:22:38 UTC launched elf-c01 v5 [tasks]: 64 tasks on 64 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@mid_rand": 32} (113 KB)
- 2026-12-13 18:22:40 UTC launched elf-c02 v4 [tasks]: 57 tasks on 57 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 25, "tw_anneal@mid_rand": 32} (101 KB)
- 2026-12-13 18:22:42 UTC launched elf-c05 v4 [tasks]: 29 tasks on 29 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 29} (77 KB)
- 2026-12-13 20:46:37 UTC fresh: 1 puzzles changed since last look (scored_0139); fresh queue now 296
- 2026-12-13 20:47:12 UTC dataset versioned Preeth980/elf-compute with store total 124474 (52 files)
- 2026-12-13 21:52:15 UTC dataset versioned Preeth980/elf-compute with store total 124474 (55 files)
- 2026-12-13 23:46:32 UTC fresh: 2 puzzles changed since last look (scored_0633,scored_0747); fresh queue now 296
- 2026-12-13 23:47:09 UTC dataset versioned Preeth980/elf-compute with store total 124472 (55 files)
- 2026-12-14 00:46:28 UTC fresh: 1 puzzles changed since last look (scored_0689); fresh queue now 296
- 2026-12-14 01:46:30 UTC fresh: 2 puzzles changed since last look (scored_0294,scored_0606); fresh queue now 297
- 2026-12-14 01:47:07 UTC dataset versioned Preeth980/elf-compute with store total 124469 (55 files)
- 2026-12-14 02:46:44 UTC harvested elf-g12 v2 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 31.3 CPU-h, store now 124465; arms tw_anneal@big_rand 0/20.8h, tw_anneal@fresh 0/1.0h, tw_anneal@mid_rand 0/5.8h, tw_anneal_s@fresh 0/0.3h, tw_rex@fresh 0/3.5h
- 2026-12-14 02:46:44 UTC fresh: 4 puzzles changed since last look (scored_0120,scored_0268,scored_0638,scored_0774); fresh queue now 298

#### Arms at 2026-12-14 02:46:44 UTC (store 124465), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 15 | 299.7 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 13 | 22.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 4 | 121.6 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 8 | 22.2 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 14 | 120.5 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal_s | conv_mul | 5 | 9.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 13 | 23.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 19.4 | 0.0 | 0.00 | 0 | 19 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 11 | 29.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 12 | 53.5 | 2.0 | 0.04 | 2 | 21 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 6 | 20.5 | 1.0 | 0.05 | 1 | 0 |
| tw_spare | conv_pure | 12 | 22.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 18.8 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1036.3 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 1 | 4.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 143.0 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 10 | 228.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 11 | 21.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 4 | 121.6 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 7 | 19.5 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 10 | 81.3 | 2.0 | 0.02 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 11 | 22.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 8 | 17.7 | 0.0 | 0.00 | 0 | 18 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 10 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 8 | 31.7 | 1.0 | 0.03 | 1 | 10 |
| tw_spare | conv_mul | 5 | 16.2 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 11 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 9 | 16.8 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 659.2 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-14 02:46:46 UTC launched elf-g12 v3 [tasks_gpud2/gpu]: 12 tasks on 12 puzzles + 0 lineages, budget 0.42 h, 0 fresh; arms {"gpud2@mid_rand": 12} (65 KB)
- 2026-12-14 03:25:45 UTC elf-g12 v3 ended with status error: 
- 2026-12-14 03:25:46 UTC harvested elf-g12 v3 [tasks_gpud2] (error): kernel gain ?, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 0.0 CPU-h, store now 124464; arms 
- 2026-12-14 03:25:46 UTC   elf-g12 produced no stats.json (files: []); see /home/user/classy/elf/store/kaggle_out_Preeth980/elf-g12_v3
- 2026-12-14 03:25:46 UTC fresh: 1 puzzles changed since last look (scored_0415); fresh queue now 298
- 2026-12-14 03:26:23 UTC dataset versioned Preeth980/elf-compute with store total 124464 (55 files)
- 2026-12-14 03:30:53 UTC dataset versioned Preeth980/elf-compute with store total 124464 (55 files)
- 2026-12-14 03:31:36 UTC launched elf-g12 v4 [tasks_gpud2/gpu]: 12 tasks on 12 puzzles + 0 lineages, budget 0.42 h, 0 fresh; arms {"gpud2@mid_rand": 12} (65 KB)
- 2026-12-14 05:46:38 UTC harvested elf-c01 v5 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124462; arms tw_anneal@big_rand 0/32.0h, tw_anneal@mid_rand 0/11.9h
- 2026-12-14 05:46:40 UTC harvested elf-c02 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124462; arms tw_anneal@big_rand 0/27.9h, tw_anneal@mid_rand 0/16.0h
- 2026-12-14 05:46:42 UTC harvested elf-c03 v4 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124462; arms tw_anneal@hot_rand 0/43.9h
- 2026-12-14 05:46:43 UTC harvested elf-c04 v4 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 124462; arms tw_anneal@hot_rand 0/44.0h
- 2026-12-14 05:46:44 UTC harvested elf-c05 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124462; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-14 05:46:45 UTC fresh: 2 puzzles changed since last look (scored_0139,scored_0415); fresh queue now 298

#### Arms at 2026-12-14 05:46:45 UTC (store 124462), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 17 | 359.7 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 13 | 22.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 8 | 22.2 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 17 | 192.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 5 | 9.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 13 | 23.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 19.4 | 0.0 | 0.00 | 0 | 19 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 11 | 29.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 12 | 53.5 | 2.0 | 0.04 | 2 | 21 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 6 | 20.5 | 1.0 | 0.05 | 1 | 0 |
| tw_spare | conv_pure | 12 | 22.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 18.8 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1256.0 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 2 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 1 | 4.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 143.0 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 12 | 288.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 11 | 21.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 7 | 19.5 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 13 | 153.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 11 | 22.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 8 | 17.7 | 0.0 | 0.00 | 0 | 18 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 10 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 8 | 31.7 | 1.0 | 0.03 | 1 | 10 |
| tw_spare | conv_mul | 5 | 16.2 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 11 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 9 | 16.8 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 879.0 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-14 05:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124462 (55 files)
- 2026-12-14 05:48:04 UTC launched elf-c01 v6 [tasks]: 269 tasks on 200 puzzles + 94 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 1, "tw_anneal@conv_pure": 17, "tw_anneal@lin": 13, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 60, "tw_anneal_s@lin": 45, "tw_rex@conv_pure": 3, "tw_rex@lin": 10, "tw_spare@conv_mul": 4, "tw_spare@conv_pure": 26, "tw_spare@lin": 26} (231 KB)
- 2026-12-14 05:48:06 UTC launched elf-c02 v5 [tasks]: 239 tasks on 148 puzzles + 91 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 6, "tw_anneal@lin": 6, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 48, "tw_anneal_s@lin": 53, "tw_rex@conv_pure": 4, "tw_rex@lin": 8, "tw_spare@conv_pure": 26, "tw_spare@lin": 24} (205 KB)
- 2026-12-14 05:48:09 UTC launched elf-c03 v5 [tasks_hot]: 180 tasks on 180 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@hot_rand": 148, "tw_anneal@mid_rand": 32} (202 KB)
- 2026-12-14 05:48:11 UTC launched elf-c04 v5 [tasks_hot]: 180 tasks on 180 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@hot_rand": 148, "tw_anneal@mid_rand": 32} (204 KB)
- 2026-12-14 05:48:13 UTC launched elf-c05 v5 [tasks]: 63 tasks on 63 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 31, "tw_anneal@mid_rand": 32} (110 KB)
- 2026-12-14 06:46:32 UTC harvested elf-g11 v4 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 31.3 CPU-h, store now 124461; arms tw_anneal@conv_mul 0/4.5h, tw_anneal@conv_pure 0/2.0h, tw_anneal_s@conv_mul 0/2.6h, tw_anneal_s@conv_pure 0/3.0h, tw_rex@conv_mul 0/2.0h, tw_rex@conv_pure 0/4.5h, tw_spare@conv_mul 0/6.7h, tw_spare@conv_pure 0/6.0h
- 2026-12-14 06:46:32 UTC elf-t01 is 12.5 h past push and still queued
- 2026-12-14 06:46:32 UTC fresh: 1 puzzles changed since last look (scored_0319); fresh queue now 298

#### Arms at 2026-12-14 07:46:39 UTC (store 124461), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 17 | 359.7 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 5 | 10.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 14 | 24.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 8 | 22.2 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 17 | 192.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 6 | 12.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 14 | 26.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 19.4 | 0.0 | 0.00 | 0 | 19 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 5 | 17.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 12 | 33.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 12 | 53.5 | 2.0 | 0.04 | 2 | 21 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 7 | 27.2 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 13 | 28.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 18.8 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1287.3 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 174.3 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 12 | 288.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 11 | 21.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 7 | 19.5 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 13 | 153.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 11 | 22.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 8 | 17.7 | 0.0 | 0.00 | 0 | 18 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 10 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 8 | 31.7 | 1.0 | 0.03 | 1 | 10 |
| tw_spare | conv_mul | 5 | 16.2 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 11 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 9 | 16.8 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 879.0 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-14 07:47:16 UTC dataset versioned Preeth980/elf-compute with store total 124461 (55 files)
- 2026-12-14 08:46:39 UTC harvested elf-g12 v4 [tasks_gpud2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 0.4 CPU-h, store now 124458; arms gpud2@mid_rand 0/0.4h
- 2026-12-14 08:46:39 UTC fresh: 2 puzzles changed since last look (scored_0319,scored_0864); fresh queue now 299
- 2026-12-14 08:47:02 UTC fresh: 1 puzzles changed since last look (scored_0857); fresh queue now 299

#### Arms at 2026-12-14 08:47:02 UTC (store 124457), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| gpud2 | mid_rand | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 17 | 359.7 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 5 | 10.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 14 | 24.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 8 | 22.2 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 17 | 192.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 6 | 12.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 14 | 26.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 19.4 | 0.0 | 0.00 | 0 | 19 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 5 | 17.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 12 | 33.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 12 | 53.5 | 2.0 | 0.04 | 2 | 21 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 7 | 27.2 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 13 | 28.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 18.8 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1287.7 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 174.7 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 12 | 288.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 4 | 6.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 11 | 21.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 6 | 209.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 7 | 19.5 | 0.0 | 0.00 | 1 | 13 |
| tw_anneal | mid_rand | 13 | 153.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 11 | 22.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 8 | 17.7 | 0.0 | 0.00 | 0 | 18 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 10 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 8 | 31.7 | 1.0 | 0.03 | 1 | 10 |
| tw_spare | conv_mul | 5 | 16.2 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 11 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 9 | 16.8 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 879.0 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-14 08:47:04 UTC launched elf-g12 v5 [tasks_gpud2/gpu]: 9 tasks on 9 puzzles + 0 lineages, budget 9.00 h, 0 fresh; arms {"gpud2@mid_rand": 9} (63 KB)
- 2026-12-14 09:47:22 UTC dataset versioned Preeth980/elf-compute with store total 124457 (55 files)
- 2026-12-14 14:46:32 UTC fresh: 1 puzzles changed since last look (scored_0744); fresh queue now 299
- 2026-12-14 14:47:10 UTC dataset versioned Preeth980/elf-compute with store total 124456 (55 files)
- 2026-12-14 17:46:31 UTC harvested elf-c01 v6 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 59 updated (+1), 43.9 CPU-h, store now 124455; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/0.3h, tw_anneal@conv_pure 0/2.3h, tw_anneal@lin 0/1.8h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/2.2h, tw_anneal_s@lin 0/1.8h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 0/3.9h, tw_spare@conv_mul 0/0.7h, tw_spare@conv_pure 0/3.3h, tw_spare@lin 0/2.3h
- 2026-12-14 17:46:33 UTC harvested elf-c02 v5 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 71 updated (+3), 43.9 CPU-h, store now 124455; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_pure 0/1.5h, tw_anneal@lin 0/1.4h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/2.3h, tw_anneal_s@lin 0/2.6h, tw_rex@conv_pure 0/2.0h, tw_rex@lin 0/2.6h, tw_spare@conv_pure 0/4.3h, tw_spare@lin 0/3.3h
- 2026-12-14 17:46:34 UTC harvested elf-c03 v5 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124455; arms tw_anneal@hot_rand 0/37.0h, tw_anneal@mid_rand 0/6.9h
- 2026-12-14 17:46:36 UTC harvested elf-c04 v5 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 124455; arms tw_anneal@hot_rand 0/37.0h, tw_anneal@mid_rand 0/6.9h
- 2026-12-14 17:46:38 UTC harvested elf-c05 v5 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 124455; arms tw_anneal@big_rand 0/31.0h, tw_anneal@mid_rand 0/13.0h
- 2026-12-14 17:46:38 UTC fresh: 1 puzzles changed since last look (scored_0096); fresh queue now 299

#### Arms at 2026-12-14 17:46:38 UTC (store 124455), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| gpud2 | mid_rand | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 20 | 422.7 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 6 | 11.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 16 | 28.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 8 | 283.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 10 | 25.3 | 0.0 | 0.00 | 1 | 14 |
| tw_anneal | mid_rand | 22 | 235.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 6 | 12.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 16 | 31.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 12 | 23.7 | 0.0 | 0.00 | 0 | 21 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 5 | 17.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 14 | 37.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 14 | 60.0 | 2.0 | 0.03 | 2 | 22 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 8 | 27.8 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 15 | 35.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 13 | 24.5 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1507.5 | 11.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 174.7 | 1.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 15 | 351.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 5 | 6.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 13 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 8 | 283.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 9 | 22.6 | 0.0 | 0.00 | 1 | 14 |
| tw_anneal | mid_rand | 18 | 196.1 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 13 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 22.1 | 0.0 | 0.00 | 0 | 20 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 12 | 30.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 10 | 38.2 | 1.0 | 0.03 | 1 | 11 |
| tw_spare | conv_mul | 6 | 16.8 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 13 | 29.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 22.5 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 1098.7 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-14 17:47:17 UTC dataset versioned Preeth980/elf-compute with store total 124455 (55 files)
- 2026-12-14 17:48:00 UTC launched elf-c01 v7 [tasks]: 278 tasks on 227 puzzles + 83 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 11, "tw_anneal@conv_pure": 6, "tw_anneal@lin": 2, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 40, "tw_anneal_s@conv_pure": 25, "tw_anneal_s@lin": 65, "tw_rex@conv_mul": 5, "tw_rex@conv_pure": 6, "tw_rex@lin": 10, "tw_spare@conv_mul": 30, "tw_spare@conv_pure": 8, "tw_spare@lin": 6} (214 KB)
- 2026-12-14 17:48:03 UTC launched elf-c02 v6 [tasks]: 284 tasks on 214 puzzles + 124 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 1, "tw_anneal@conv_pure": 13, "tw_anneal@lin": 10, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 25, "tw_anneal_s@conv_pure": 40, "tw_anneal_s@lin": 75, "tw_rex@conv_mul": 1, "tw_rex@conv_pure": 4, "tw_rex@lin": 15, "tw_spare@conv_mul": 4, "tw_spare@conv_pure": 8, "tw_spare@lin": 24} (235 KB)
- 2026-12-14 17:48:05 UTC launched elf-c03 v6 [tasks_hot]: 231 tasks on 217 puzzles + 40 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 5, "tw_anneal@hot_rand": 148, "tw_anneal@lin": 4, "tw_anneal@mid_rand": 32, "tw_anneal_s@lin": 25, "tw_rex@lin": 5, "tw_spare@conv_pure": 6, "tw_spare@lin": 6} (239 KB)
- 2026-12-14 17:48:07 UTC launched elf-c04 v6 [tasks_hot]: 238 tasks on 227 puzzles + 46 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 5, "tw_anneal@hot_rand": 148, "tw_anneal@lin": 5, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 5, "tw_anneal_s@lin": 30, "tw_rex@conv_pure": 2, "tw_rex@lin": 3, "tw_spare@lin": 8} (251 KB)
- 2026-12-14 17:48:10 UTC launched elf-c05 v6 [tasks]: 248 tasks on 204 puzzles + 85 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 16, "tw_anneal@lin": 9, "tw_anneal@mid_rand": 25, "tw_anneal_s@conv_pure": 50, "tw_anneal_s@lin": 47, "tw_rex@conv_pure": 16, "tw_rex@lin": 9, "tw_spare@conv_pure": 24, "tw_spare@lin": 20} (222 KB)
- 2026-12-14 18:46:36 UTC fresh: 1 puzzles changed since last look (scored_0502); fresh queue now 300
- 2026-12-14 19:46:30 UTC fresh: 1 puzzles changed since last look (scored_0408); fresh queue now 300
- 2026-12-14 19:47:18 UTC dataset versioned Preeth980/elf-compute with store total 124453 (55 files)
- 2026-12-14 22:46:37 UTC elf-g12 is 14.0 h past push and still running
- 2026-12-14 23:46:29 UTC fresh: 1 puzzles changed since last look (scored_0344); fresh queue now 300
- 2026-12-14 23:47:06 UTC dataset versioned Preeth980/elf-compute with store total 124452 (55 files)
- 2026-12-15 04:46:35 UTC harvested elf-g12 v5 [tasks_gpud2] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 9.0 CPU-h, store now 124450; arms gpud2@mid_rand 1/9.0h; scored_0010 167->166 gpud2@mid_rand
- 2026-12-15 04:46:36 UTC fresh: 2 puzzles changed since last look (scored_0010,scored_0977); fresh queue now 301

#### Arms at 2026-12-15 04:46:36 UTC (store 124450), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 20 | 422.7 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 6 | 11.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 16 | 28.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 8 | 283.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 10 | 25.3 | 0.0 | 0.00 | 1 | 14 |
| tw_anneal | mid_rand | 22 | 235.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 6 | 12.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 16 | 31.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 12 | 23.7 | 0.0 | 0.00 | 0 | 21 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 5 | 17.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 14 | 37.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 14 | 60.0 | 2.0 | 0.03 | 2 | 22 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 8 | 27.8 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 15 | 35.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 13 | 24.5 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1516.5 | 12.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 15 | 351.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 5 | 6.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 13 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 8 | 283.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 9 | 22.6 | 0.0 | 0.00 | 1 | 14 |
| tw_anneal | mid_rand | 18 | 196.1 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 4 | 9.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 13 | 27.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 10 | 22.1 | 0.0 | 0.00 | 0 | 20 |
| tw_rex | conv_mul | 4 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 12 | 30.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 10 | 38.2 | 1.0 | 0.03 | 1 | 11 |
| tw_spare | conv_mul | 6 | 16.8 | 1.0 | 0.06 | 1 | 0 |
| tw_spare | conv_pure | 13 | 29.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 11 | 22.5 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 1098.7 | 6.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-15 04:47:13 UTC dataset versioned Preeth980/elf-compute with store total 124450 (55 files)
- 2026-12-15 05:00:26 UTC harvested elf-c01 v7 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 61 updated (+4), 43.9 CPU-h, store now 124450; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/2.0h, tw_anneal@conv_pure 0/1.3h, tw_anneal@lin 0/0.5h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/1.3h, tw_anneal_s@conv_pure 0/0.6h, tw_anneal_s@lin 0/2.7h, tw_rex@conv_mul 0/1.3h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 0/4.5h, tw_spare@conv_mul 0/3.0h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/0.7h
- 2026-12-15 05:00:27 UTC harvested elf-c02 v6 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 62 updated (+7), 43.9 CPU-h, store now 124450; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/0.3h, tw_anneal@conv_pure 0/2.3h, tw_anneal@lin 0/1.3h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/1.3h, tw_anneal_s@conv_pure 0/1.3h, tw_anneal_s@lin 0/2.2h, tw_rex@conv_mul 0/0.5h, tw_rex@conv_pure 0/0.5h, tw_rex@lin 0/6.3h, tw_spare@conv_mul 0/0.7h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/2.9h
- 2026-12-15 05:00:29 UTC harvested elf-c03 v6 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124450; arms tw_anneal@hot_rand 0/37.0h, tw_anneal@mid_rand 0/6.9h
- 2026-12-15 05:00:30 UTC harvested elf-c04 v6 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124450; arms tw_anneal@hot_rand 0/37.0h, tw_anneal@mid_rand 0/6.9h
- 2026-12-15 05:00:31 UTC harvested elf-c05 v6 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 75 updated (+0), 43.9 CPU-h, store now 124450; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_pure 0/2.0h, tw_anneal@lin 0/2.3h, tw_anneal@mid_rand 0/6.3h, tw_anneal_s@conv_pure 0/1.5h, tw_anneal_s@lin 0/2.4h, tw_rex@conv_pure 0/3.4h, tw_rex@lin 0/4.5h, tw_spare@conv_pure 0/2.3h, tw_spare@lin 0/3.3h
- 2026-12-15 05:00:34 UTC launched elf-c01 v8 [tasks]: 320 tasks on 255 puzzles + 87 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 8, "tw_anneal@conv_pure": 6, "tw_anneal@lin": 11, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 65, "tw_anneal_s@conv_pure": 50, "tw_anneal_s@lin": 50, "tw_rex@conv_mul": 2, "tw_rex@conv_pure": 4, "tw_rex@lin": 4, "tw_spare@conv_mul": 22, "tw_spare@conv_pure": 12, "tw_spare@lin": 22} (227 KB)
- 2026-12-15 05:00:36 UTC launched elf-c02 v7 [tasks]: 262 tasks on 181 puzzles + 119 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 1, "tw_anneal@conv_pure": 7, "tw_anneal@lin": 11, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 10, "tw_anneal_s@conv_pure": 35, "tw_anneal_s@lin": 70, "tw_rex@conv_pure": 5, "tw_rex@lin": 18, "tw_spare@conv_mul": 9, "tw_spare@conv_pure": 12, "tw_spare@lin": 20} (220 KB)
- 2026-12-15 05:00:39 UTC launched elf-c03 v7 [tasks_hot]: 317 tasks on 193 puzzles + 143 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 11, "tw_anneal@hot_rand": 36, "tw_anneal@lin": 16, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 75, "tw_anneal_s@lin": 70, "tw_rex@conv_pure": 4, "tw_rex@lin": 23, "tw_spare@conv_pure": 16, "tw_spare@lin": 34} (230 KB)
- 2026-12-15 05:00:41 UTC launched elf-c04 v7 [tasks_hot]: 147 tasks on 108 puzzles + 15 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 9, "tw_anneal@hot_rand": 36, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 30, "tw_anneal_s@lin": 10, "tw_rex@conv_pure": 11, "tw_rex@lin": 5, "tw_spare@conv_pure": 14} (127 KB)
- 2026-12-15 05:00:43 UTC launched elf-c05 v7 [tasks]: 64 tasks on 64 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@mid_rand": 32} (112 KB)

#### Arms at 2026-12-15 05:46:38 UTC (store 124450), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 23 | 470.7 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 8 | 13.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 19 | 33.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 10 | 357.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 13 | 29.3 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 27 | 271.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 8 | 14.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 19 | 34.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 15 | 30.9 | 0.0 | 0.00 | 0 | 27 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 7 | 19.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 17 | 42.7 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 17 | 75.3 | 2.0 | 0.03 | 2 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 10 | 31.5 | 1.0 | 0.03 | 1 | 0 |
| tw_spare | conv_pure | 18 | 39.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 16 | 31.3 | 0.0 | 0.00 | 0 | 4 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1736.2 | 12.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 18 | 399.9 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal | conv_mul | 7 | 8.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 16 | 30.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 10 | 357.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 12 | 26.6 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 23 | 232.2 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 6 | 11.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 16 | 30.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 13 | 29.2 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | conv_mul | 6 | 17.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 15 | 36.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 13 | 53.6 | 1.0 | 0.02 | 1 | 15 |
| tw_spare | conv_mul | 8 | 20.5 | 1.0 | 0.05 | 1 | 0 |
| tw_spare | conv_pure | 16 | 33.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 14 | 29.3 | 0.0 | 0.00 | 0 | 3 |
| all | all | | 1318.4 | 6.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-15 07:46:36 UTC fresh: 1 puzzles changed since last look (scored_0460); fresh queue now 301
- 2026-12-15 07:47:14 UTC dataset versioned Preeth980/elf-compute with store total 124449 (55 files)
- 2026-12-15 11:46:33 UTC fresh: 1 puzzles changed since last look (scored_0551); fresh queue now 301
- 2026-12-15 11:47:12 UTC dataset versioned Preeth980/elf-compute with store total 124448 (55 files)
- 2026-12-15 14:46:34 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 302
- 2026-12-15 14:47:12 UTC dataset versioned Preeth980/elf-compute with store total 124447 (55 files)
- 2026-12-15 15:46:33 UTC fresh: 2 puzzles changed since last look (scored_0238,scored_0433); fresh queue now 304
- 2026-12-15 16:46:38 UTC harvested elf-c01 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 41 updated (+6), 43.9 CPU-h, store now 124445; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/1.8h, tw_anneal@conv_pure 0/1.3h, tw_anneal@lin 0/2.0h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/2.5h, tw_anneal_s@conv_pure 0/1.8h, tw_anneal_s@lin 0/1.7h, tw_rex@conv_mul 0/0.5h, tw_rex@conv_pure 0/0.5h, tw_rex@lin 0/1.2h, tw_spare@conv_mul 0/2.1h, tw_spare@conv_pure 0/1.0h, tw_spare@lin 0/3.7h
- 2026-12-15 16:46:40 UTC harvested elf-c02 v7 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 69 updated (+3), 43.9 CPU-h, store now 124444; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/0.3h, tw_anneal@conv_pure 0/1.3h, tw_anneal@lin 0/1.5h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/0.5h, tw_anneal_s@conv_pure 0/0.7h, tw_anneal_s@lin 0/2.8h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 1/7.5h, tw_spare@conv_mul 0/1.5h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/1.7h; scored_0821 89->88 tw_rex@lin
- 2026-12-15 16:46:42 UTC harvested elf-c03 v7 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 99 updated (+1), 43.9 CPU-h, store now 124444; arms tw_anneal@conv_pure 0/2.5h, tw_anneal@hot_rand 0/9.0h, tw_anneal@lin 0/3.3h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/2.8h, tw_anneal_s@lin 0/2.8h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 0/7.5h, tw_spare@conv_pure 0/2.7h, tw_spare@lin 0/4.0h
- 2026-12-15 16:46:44 UTC harvested elf-c04 v7 [tasks_hot] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 14 updated (+6), 43.9 CPU-h, store now 124444; arms tw_anneal@conv_pure 0/2.3h, tw_anneal@hot_rand 0/18.0h, tw_anneal@mid_rand 0/9.3h, tw_anneal_s@conv_pure 0/1.5h, tw_anneal_s@lin 0/0.6h, tw_rex@conv_pure 0/5.5h, tw_rex@lin 0/4.5h, tw_spare@conv_pure 0/2.3h
- 2026-12-15 16:46:46 UTC harvested elf-c05 v7 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 124444; arms tw_anneal@big_rand 0/32.0h, tw_anneal@mid_rand 0/12.0h
- 2026-12-15 16:46:46 UTC fresh: 1 puzzles changed since last look (scored_0821); fresh queue now 305

#### Arms at 2026-12-15 16:46:46 UTC (store 124444), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 26 | 534.7 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 10 | 15.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 23 | 40.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 16 | 36.1 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 32 | 316.6 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 10 | 17.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 23 | 41.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 19 | 38.7 | 0.0 | 0.00 | 0 | 33 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 8 | 19.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 21 | 51.7 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 5 | 8.5 | 2.0 | 0.24 | 2 | 0 |
| tw_rex | lin | 21 | 96.1 | 3.0 | 0.03 | 3 | 34 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 12 | 35.1 | 1.0 | 0.03 | 1 | 0 |
| tw_spare | conv_pure | 22 | 45.9 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 19 | 40.7 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1955.9 | 13.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 21 | 463.9 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 9 | 10.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 20 | 38.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 15 | 33.4 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 28 | 277.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 8 | 14.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 20 | 37.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 17 | 37.1 | 0.0 | 0.00 | 0 | 32 |
| tw_rex | conv_mul | 7 | 17.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 19 | 45.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 17 | 74.3 | 2.0 | 0.03 | 2 | 23 |
| tw_spare | conv_mul | 10 | 24.1 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 20 | 39.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 17 | 38.7 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 1538.2 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 1 | 25.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | big_rand | 1 | 55.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 1 | 2.2 | 1.0 | 0.46 | 1 | 0 |
| tw_live | lin | 1 | 25.0 | 1.0 | 0.04 | 1 | 16 |
| tw_live | mid_rand | 1 | 33.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 2.5 | 2.0 | 0.80 | 2 | 0 |
| tw_rex | lin | 1 | 17.5 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 1 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 234.1 | 4.0 | 0.02 | | |

- 2026-12-15 16:47:25 UTC dataset versioned Preeth980/elf-compute with store total 124444 (55 files)
- 2026-12-15 16:48:08 UTC launched elf-c01 v9 [tasks]: 236 tasks on 192 puzzles + 58 lineages, budget 11.00 h, 2 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 12, "tw_anneal@conv_pure": 5, "tw_anneal@lin": 7, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 30, "tw_anneal_s@conv_pure": 25, "tw_anneal_s@fresh": 2, "tw_anneal_s@lin": 30, "tw_rex@conv_mul": 7, "tw_rex@conv_pure": 3, "tw_rex@fresh": 1, "tw_rex@lin": 15, "tw_spare@conv_mul": 24, "tw_spare@conv_pure": 4, "tw_spare@fresh": 1, "tw_spare@lin": 6} (189 KB)
- 2026-12-15 16:48:10 UTC launched elf-c02 v8 [tasks]: 218 tasks on 176 puzzles + 65 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 5, "tw_anneal@conv_pure": 8, "tw_anneal@lin": 5, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_mul": 11, "tw_anneal_s@conv_pure": 25, "tw_anneal_s@lin": 30, "tw_rex@conv_mul": 9, "tw_rex@conv_pure": 5, "tw_rex@lin": 14, "tw_spare@conv_mul": 18, "tw_spare@conv_pure": 8, "tw_spare@lin": 16} (187 KB)
- 2026-12-15 16:48:13 UTC launched elf-c03 v8 [tasks]: 226 tasks on 168 puzzles + 81 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_pure": 8, "tw_anneal@lin": 14, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 45, "tw_anneal_s@lin": 30, "tw_rex@conv_pure": 8, "tw_rex@lin": 19, "tw_spare@conv_pure": 20, "tw_spare@lin": 18} (198 KB)
- 2026-12-15 16:48:15 UTC launched elf-c04 v8 [tasks]: 235 tasks on 164 puzzles + 100 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 27, "tw_anneal@conv_pure": 7, "tw_anneal@lin": 16, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 45, "tw_anneal_s@lin": 35, "tw_rex@conv_pure": 6, "tw_rex@lin": 23, "tw_spare@conv_pure": 18, "tw_spare@lin": 26} (208 KB)
- 2026-12-15 16:48:17 UTC launched elf-c05 v8 [tasks]: 132 tasks on 92 puzzles + 40 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 10, "tw_anneal@lin": 5, "tw_anneal@mid_rand": 32, "tw_anneal_s@conv_pure": 35, "tw_anneal_s@lin": 13, "tw_rex@conv_pure": 4, "tw_rex@lin": 14, "tw_spare@conv_pure": 11, "tw_spare@lin": 8} (130 KB)
- 2026-12-15 21:46:46 UTC fresh: 2 puzzles changed since last look (scored_0144,scored_0606); fresh queue now 304
- 2026-12-15 21:47:24 UTC dataset versioned Preeth980/elf-compute with store total 124442 (55 files)
- 2026-12-15 23:46:39 UTC elf-t01 v3 ended with status cancelAcknowledged: 
- 2026-12-15 23:46:40 UTC   elf-t01: 40 new lineages from fresh builds added to the pool (now 3676)
- 2026-12-15 23:46:41 UTC harvested elf-t01 v3 [tasks_tpu] (cancelAcknowledged): kernel gain 2, merged gain 0 on 0 puzzles (0 rejected), lineages 291 updated (+31), 241.6 CPU-h, store now 124442; arms build_tw@build 1/31.7h, tw_live@big_rand 1/67.0h, tw_live@build 0/0.4h, tw_live@fresh 0/1.5h, tw_live@lin 0/44.5h, tw_live@mid_rand 0/40.0h, tw_rex@fresh 0/1.5h, tw_rex@lin 0/35.0h, tw_spareL@fresh 0/0.8h, tw_spareL@lin 0/19.3h

#### Arms at 2026-12-15 23:46:41 UTC (store 124442), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 26 | 534.7 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 10 | 15.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 23 | 40.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 16 | 36.1 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 32 | 316.6 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 10 | 17.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 23 | 41.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 4 | 0.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 19 | 38.7 | 0.0 | 0.00 | 0 | 33 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 8 | 19.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 21 | 51.7 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 6 | 10.0 | 2.0 | 0.20 | 2 | 0 |
| tw_rex | lin | 22 | 131.1 | 3.0 | 0.02 | 3 | 51 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 12 | 35.1 | 1.0 | 0.03 | 1 | 0 |
| tw_spare | conv_pure | 22 | 45.9 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 3.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 19 | 40.7 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2197.5 | 13.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 21 | 463.9 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 9 | 10.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 20 | 38.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 15 | 33.4 | 0.0 | 0.00 | 1 | 15 |
| tw_anneal | mid_rand | 28 | 277.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 8 | 14.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 20 | 37.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 17 | 37.1 | 0.0 | 0.00 | 0 | 32 |
| tw_rex | conv_mul | 7 | 17.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 19 | 45.2 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 17 | 74.3 | 2.0 | 0.03 | 2 | 23 |
| tw_spare | conv_mul | 10 | 24.1 | 1.0 | 0.04 | 1 | 0 |
| tw_spare | conv_pure | 20 | 39.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 17 | 38.7 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 1538.2 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-15 23:46:43 UTC launched elf-t01 v4 [tasks_tpu/tpu]: 11 tasks on 5 puzzles + 2 lineages, budget 7.83 h, 1 fresh; arms {"tw_live@fresh": 3, "tw_live@lin": 1, "tw_live@mid_rand": 4, "tw_rex@fresh": 1, "tw_rex@lin": 1, "tw_spareL@fresh": 1} (56 KB)
- 2026-12-16 00:46:31 UTC fresh: 1 puzzles changed since last look (scored_0155); fresh queue now 303
- 2026-12-16 00:47:09 UTC dataset versioned Preeth980/elf-compute with store total 124441 (55 files)
- 2026-12-16 02:46:36 UTC fresh: 1 puzzles changed since last look (scored_0248); fresh queue now 303
- 2026-12-16 02:47:13 UTC dataset versioned Preeth980/elf-compute with store total 124440 (55 files)
- 2026-12-16 03:46:33 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 304
- 2026-12-16 04:46:33 UTC harvested elf-c01 v9 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 14 updated (+2), 43.9 CPU-h, store now 124438; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/2.0h, tw_anneal@conv_pure 0/0.7h, tw_anneal@lin 0/0.4h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/1.0h, tw_anneal_s@conv_pure 0/0.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/0.5h, tw_rex@conv_mul 0/2.7h, tw_rex@conv_pure 0/1.5h, tw_rex@fresh 0/0.5h, tw_rex@lin 0/7.5h, tw_spare@conv_mul 0/2.0h, tw_spare@conv_pure 0/0.3h, tw_spare@fresh 0/0.2h
- 2026-12-16 04:46:35 UTC harvested elf-c02 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 24 updated (+1), 43.9 CPU-h, store now 124438; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_mul 0/1.3h, tw_anneal@conv_pure 0/1.0h, tw_anneal@lin 0/0.3h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_mul 0/0.6h, tw_anneal_s@conv_pure 0/0.3h, tw_anneal_s@lin 0/1.1h, tw_rex@conv_mul 0/4.5h, tw_rex@conv_pure 0/1.0h, tw_rex@lin 0/4.5h, tw_spare@conv_mul 0/3.0h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/1.9h
- 2026-12-16 04:46:37 UTC harvested elf-c03 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 53 updated (+2), 43.9 CPU-h, store now 124438; arms tw_anneal@big_rand 0/16.0h, tw_anneal@conv_pure 0/1.0h, tw_anneal@lin 0/2.8h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/1.5h, tw_anneal_s@lin 0/1.0h, tw_rex@conv_pure 0/1.7h, tw_rex@lin 0/6.8h, tw_spare@conv_pure 0/2.2h, tw_spare@lin 0/3.0h
- 2026-12-16 04:46:38 UTC harvested elf-c04 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 56 updated (+4), 43.9 CPU-h, store now 124438; arms tw_anneal@big_rand 0/13.5h, tw_anneal@conv_pure 0/1.3h, tw_anneal@lin 0/2.8h, tw_anneal@mid_rand 0/8.0h, tw_anneal_s@conv_pure 0/1.3h, tw_anneal_s@lin 0/1.3h, tw_rex@conv_pure 0/1.5h, tw_rex@lin 0/10.1h, tw_spare@conv_pure 0/2.0h, tw_spare@lin 0/2.3h
- 2026-12-16 04:46:40 UTC harvested elf-c05 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 36 updated (+1), 43.9 CPU-h, store now 124438; arms tw_anneal@conv_pure 0/3.0h, tw_anneal@lin 0/1.8h, tw_anneal@mid_rand 0/16.0h, tw_anneal_s@conv_pure 0/2.0h, tw_anneal_s@lin 0/0.9h, tw_rex@conv_pure 0/2.5h, tw_rex@lin 0/12.7h, tw_spare@conv_pure 0/2.5h, tw_spare@lin 0/2.6h
- 2026-12-16 04:46:41 UTC fresh: 1 puzzles changed since last look (scored_0248); fresh queue now 304

#### Arms at 2026-12-16 04:46:41 UTC (store 124438), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 30 | 596.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 12 | 18.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 28 | 47.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 21 | 44.0 | 0.0 | 0.00 | 1 | 17 |
| tw_anneal | mid_rand | 37 | 364.6 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 12 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 28 | 46.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 5 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 24 | 43.4 | 0.0 | 0.00 | 0 | 34 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 10 | 27.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 59.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 7 | 10.5 | 2.0 | 0.19 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 14 | 40.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 27 | 53.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 23 | 50.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2417.3 | 13.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 11 | 14.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 25 | 45.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 20 | 41.3 | 0.0 | 0.00 | 1 | 17 |
| tw_anneal | mid_rand | 33 | 325.4 | 2.0 | 0.01 | 2 | 0 |
| tw_anneal_s | conv_mul | 10 | 16.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 25 | 43.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 2 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 22 | 41.8 | 0.0 | 0.00 | 0 | 33 |
| tw_rex | conv_mul | 9 | 25.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 24 | 53.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 12 | 29.1 | 1.0 | 0.03 | 1 | 0 |
| tw_spare | conv_pure | 25 | 47.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 21 | 48.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 1757.9 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-16 04:47:18 UTC dataset versioned Preeth980/elf-compute with store total 124438 (55 files)
- 2026-12-16 04:48:02 UTC launched elf-c01 v10 [tasks]: 411 tasks on 292 puzzles + 133 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_mul": 12, "tw_anneal@conv_pure": 15, "tw_anneal@lin": 11, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_mul": 50, "tw_anneal_s@conv_pure": 95, "tw_anneal_s@lin": 90, "tw_rex@conv_mul": 10, "tw_rex@conv_pure": 11, "tw_spare@conv_mul": 45, "tw_spare@conv_pure": 18, "tw_spare@lin": 32} (240 KB)
- 2026-12-16 04:48:04 UTC launched elf-c02 v9 [tasks]: 376 tasks on 184 puzzles + 192 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 22, "tw_anneal@lin": 12, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_pure": 105, "tw_anneal_s@lin": 150, "tw_rex@conv_pure": 13, "tw_spare@conv_pure": 22, "tw_spare@lin": 30} (246 KB)
- 2026-12-16 04:48:06 UTC launched elf-c03 v9 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (70 KB)
- 2026-12-16 04:48:08 UTC launched elf-c04 v9 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (70 KB)
- 2026-12-16 04:48:10 UTC launched elf-c05 v9 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (71 KB)
- 2026-12-16 06:46:29 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 304
- 2026-12-16 06:47:07 UTC dataset versioned Preeth980/elf-compute with store total 124437 (55 files)
- 2026-12-16 07:46:39 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 304
- 2026-12-16 08:46:29 UTC fresh: 5 puzzles changed since last look (scored_0324,scored_0452,scored_0592,scored_0677,scored_0796); fresh queue now 307
- 2026-12-16 08:47:07 UTC dataset versioned Preeth980/elf-compute with store total 124430 (55 files)
- 2026-12-16 09:46:38 UTC fresh: 1 puzzles changed since last look (scored_0337); fresh queue now 308
- 2026-12-16 10:47:15 UTC dataset versioned Preeth980/elf-compute with store total 124429 (55 files)
- 2026-12-16 11:46:33 UTC elf-t01 is 12.0 h past push and still queued
- 2026-12-16 14:46:32 UTC fresh: 1 puzzles changed since last look (scored_0670); fresh queue now 308
- 2026-12-16 14:47:11 UTC dataset versioned Preeth980/elf-compute with store total 124428 (55 files)
- 2026-12-16 15:46:29 UTC fresh: 2 puzzles changed since last look (scored_0235,scored_0269); fresh queue now 309
- 2026-12-16 16:46:30 UTC harvested elf-c01 v10 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 82 updated (+1), 43.9 CPU-h, store now 124426; arms tw_anneal@conv_mul 0/3.0h, tw_anneal@conv_pure 0/2.8h, tw_anneal@lin 0/1.8h, tw_anneal@mid_rand 0/5.5h, tw_anneal_s@conv_mul 0/2.5h, tw_anneal_s@conv_pure 0/3.2h, tw_anneal_s@lin 0/3.6h, tw_rex@conv_mul 0/5.0h, tw_rex@conv_pure 0/2.5h, tw_spare@conv_mul 0/7.5h, tw_spare@conv_pure 0/2.3h, tw_spare@lin 0/4.3h
- 2026-12-16 16:46:32 UTC harvested elf-c02 v9 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 174 updated (+1), 43.9 CPU-h, store now 124426; arms tw_anneal@conv_pure 0/5.5h, tw_anneal@lin 0/3.0h, tw_anneal@mid_rand 0/7.5h, tw_anneal_s@conv_pure 0/5.3h, tw_anneal_s@lin 0/7.6h, tw_rex@conv_pure 0/6.5h, tw_spare@conv_pure 0/3.7h, tw_spare@lin 0/5.0h
- 2026-12-16 16:46:34 UTC harvested elf-c03 v9 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124426; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-16 16:46:36 UTC harvested elf-c04 v9 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124426; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-16 16:46:38 UTC harvested elf-c05 v9 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124426; arms tw_anneal@mid_rand 0/43.9h

#### Arms at 2026-12-16 16:46:38 UTC (store 124426), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 30 | 596.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 13 | 21.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 30 | 56.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 23 | 48.7 | 0.0 | 0.00 | 1 | 17 |
| tw_anneal | mid_rand | 42 | 509.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 13 | 21.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 30 | 55.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 5 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 26 | 54.5 | 0.0 | 0.00 | 0 | 36 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 11 | 32.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 7 | 10.5 | 2.0 | 0.19 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 15 | 47.6 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 29 | 59.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 25 | 59.8 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2637.0 | 13.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 12 | 17.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 27 | 53.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 22 | 46.0 | 0.0 | 0.00 | 1 | 17 |
| tw_anneal | mid_rand | 38 | 470.3 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 11 | 19.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 27 | 51.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 2 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 24 | 52.9 | 0.0 | 0.00 | 0 | 35 |
| tw_rex | conv_mul | 10 | 30.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 13 | 36.6 | 1.0 | 0.03 | 1 | 0 |
| tw_spare | conv_pure | 27 | 53.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 23 | 57.8 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 1977.7 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-16 16:47:18 UTC dataset versioned Preeth980/elf-compute with store total 124426 (55 files)
- 2026-12-16 16:48:01 UTC launched elf-c01 v11 [tasks]: 150 tasks on 139 puzzles + 25 lineages, budget 11.00 h, 1 fresh; arms {"tw_anneal@conv_mul": 2, "tw_anneal@conv_pure": 2, "tw_anneal@lin": 1, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_mul": 45, "tw_anneal_s@conv_pure": 25, "tw_anneal_s@fresh": 1, "tw_anneal_s@lin": 12, "tw_rex@conv_mul": 7, "tw_rex@fresh": 1, "tw_spare@conv_mul": 20, "tw_spare@lin": 12} (129 KB)
- 2026-12-16 16:48:03 UTC launched elf-c02 v10 [tasks]: 150 tasks on 109 puzzles + 54 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_mul": 4, "tw_anneal@conv_pure": 3, "tw_anneal@lin": 5, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_mul": 20, "tw_anneal_s@conv_pure": 22, "tw_anneal_s@lin": 45, "tw_rex@conv_mul": 3, "tw_spare@conv_mul": 16, "tw_spare@conv_pure": 6, "tw_spare@lin": 4} (132 KB)
- 2026-12-16 16:48:06 UTC launched elf-c03 v10 [tasks]: 150 tasks on 101 puzzles + 64 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 8, "tw_anneal@lin": 7, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_pure": 40, "tw_anneal_s@lin": 31, "tw_spare@conv_pure": 16, "tw_spare@lin": 26} (138 KB)
- 2026-12-16 16:48:08 UTC launched elf-c04 v10 [tasks]: 150 tasks on 114 puzzles + 54 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 7, "tw_anneal@lin": 6, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_pure": 55, "tw_anneal_s@lin": 30, "tw_spare@conv_pure": 12, "tw_spare@lin": 18} (140 KB)
- 2026-12-16 16:48:10 UTC launched elf-c05 v10 [tasks]: 150 tasks on 102 puzzles + 59 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_pure": 7, "tw_anneal@lin": 11, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_pure": 60, "tw_anneal_s@lin": 40, "tw_spare@conv_pure": 2, "tw_spare@lin": 8} (141 KB)
- 2026-12-16 19:46:35 UTC fresh: 3 puzzles changed since last look (scored_0745,scored_0803,scored_0936); fresh queue now 311
- 2026-12-16 19:47:15 UTC dataset versioned Preeth980/elf-compute with store total 124423 (55 files)
- 2026-12-17 03:46:29 UTC fresh: 1 puzzles changed since last look (scored_0744); fresh queue now 311
- 2026-12-17 03:47:09 UTC dataset versioned Preeth980/elf-compute with store total 124422 (55 files)
- 2026-12-17 04:46:35 UTC harvested elf-c01 v11 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 13 updated (+2), 44.0 CPU-h, store now 124422; arms tw_anneal@conv_mul 0/1.0h, tw_anneal@conv_pure 0/1.0h, tw_anneal@lin 0/0.5h, tw_anneal@mid_rand 0/14.4h, tw_anneal_s@conv_mul 0/4.5h, tw_anneal_s@conv_pure 0/2.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/1.3h, tw_rex@conv_mul 0/7.0h, tw_rex@fresh 0/1.0h, tw_spare@conv_mul 0/6.7h, tw_spare@lin 0/4.0h
- 2026-12-17 04:46:37 UTC harvested elf-c02 v10 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 41 updated (+0), 43.9 CPU-h, store now 124422; arms tw_anneal@conv_mul 0/2.1h, tw_anneal@conv_pure 0/1.5h, tw_anneal@lin 0/2.5h, tw_anneal@mid_rand 0/16.5h, tw_anneal_s@conv_mul 0/2.5h, tw_anneal_s@conv_pure 0/2.2h, tw_anneal_s@lin 0/4.5h, tw_rex@conv_mul 0/3.1h, tw_spare@conv_mul 0/5.8h, tw_spare@conv_pure 0/2.0h, tw_spare@lin 0/1.3h
- 2026-12-17 04:46:39 UTC harvested elf-c03 v10 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 56 updated (+2), 43.9 CPU-h, store now 124422; arms tw_anneal@conv_pure 0/4.0h, tw_anneal@lin 0/3.8h, tw_anneal@mid_rand 0/15.0h, tw_anneal_s@conv_pure 0/4.0h, tw_anneal_s@lin 0/3.2h, tw_spare@conv_pure 0/5.3h, tw_spare@lin 0/8.7h
- 2026-12-17 04:46:40 UTC harvested elf-c04 v10 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 45 updated (+3), 43.9 CPU-h, store now 124422; arms tw_anneal@conv_pure 0/3.8h, tw_anneal@lin 0/3.8h, tw_anneal@mid_rand 0/16.5h, tw_anneal_s@conv_pure 0/5.5h, tw_anneal_s@lin 0/3.1h, tw_spare@conv_pure 0/4.3h, tw_spare@lin 0/7.0h
- 2026-12-17 04:46:42 UTC harvested elf-c05 v10 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 55 updated (+0), 43.9 CPU-h, store now 124422; arms tw_anneal@conv_pure 0/4.6h, tw_anneal@lin 0/6.8h, tw_anneal@mid_rand 0/16.5h, tw_anneal_s@conv_pure 0/7.3h, tw_anneal_s@lin 0/4.5h, tw_spare@conv_pure 0/0.7h, tw_spare@lin 0/3.7h

#### Arms at 2026-12-17 04:46:42 UTC (store 124422), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 30 | 596.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 15 | 24.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 47 | 588.3 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 28.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 13 | 42.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 8 | 11.5 | 2.0 | 0.17 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2856.7 | 13.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 14 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 43 | 549.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 13 | 26.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 12 | 40.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2197.4 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-17 04:46:45 UTC launched elf-c01 v12 [tasks]: 141 tasks on 140 puzzles + 0 lineages, budget 11.00 h, 1 fresh; arms {"tw_anneal@conv_mul": 14, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_mul": 93, "tw_rex@conv_mul": 10, "tw_rex@fresh": 1, "tw_spare@fresh": 1} (116 KB)
- 2026-12-17 04:46:47 UTC launched elf-c02 v11 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (72 KB)
- 2026-12-17 04:46:48 UTC launched elf-c03 v11 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (72 KB)
- 2026-12-17 04:46:50 UTC launched elf-c04 v11 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (71 KB)
- 2026-12-17 04:46:52 UTC launched elf-c05 v11 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (73 KB)
- 2026-12-17 07:46:39 UTC fresh: 2 puzzles changed since last look (scored_0234,scored_0606); fresh queue now 310
- 2026-12-17 07:47:19 UTC dataset versioned Preeth980/elf-compute with store total 124420 (55 files)
- 2026-12-17 09:46:28 UTC fresh: 1 puzzles changed since last look (scored_0680); fresh queue now 310
- 2026-12-17 09:47:08 UTC dataset versioned Preeth980/elf-compute with store total 124419 (55 files)
- 2026-12-17 12:46:23 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0206); fresh queue now 312
- 2026-12-17 12:47:05 UTC dataset versioned Preeth980/elf-compute with store total 124417 (55 files)
- 2026-12-17 13:46:34 UTC fresh: 1 puzzles changed since last look (scored_0206); fresh queue now 312
- 2026-12-17 14:47:08 UTC dataset versioned Preeth980/elf-compute with store total 124416 (55 files)
- 2026-12-17 16:46:36 UTC harvested elf-c01 v12 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124415; arms tw_anneal@conv_mul 0/7.0h, tw_anneal@mid_rand 0/16.3h, tw_anneal_s@conv_mul 0/9.3h, tw_rex@conv_mul 0/10.0h, tw_rex@fresh 0/1.0h, tw_spare@fresh 0/0.4h
- 2026-12-17 16:46:38 UTC harvested elf-c02 v11 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124415; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-17 16:46:40 UTC harvested elf-c03 v11 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124415; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-17 16:46:42 UTC harvested elf-c04 v11 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124415; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-17 16:46:44 UTC harvested elf-c05 v11 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124415; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-17 16:46:44 UTC fresh: 1 puzzles changed since last look (scored_0773); fresh queue now 313

#### Arms at 2026-12-17 16:46:44 UTC (store 124415), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 30 | 596.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 31.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 52 | 780.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 16 | 38.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 14 | 52.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 9 | 12.5 | 2.0 | 0.16 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3076.5 | 13.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 5 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 4 | 39.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 183.6 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 15 | 27.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 48 | 741.3 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 14 | 35.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 13 | 50.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2417.1 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-17 16:47:29 UTC dataset versioned Preeth980/elf-compute with store total 124415 (55 files)
- 2026-12-17 16:48:12 UTC launched elf-c01 v13 [tasks]: 139 tasks on 139 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@conv_mul": 18, "tw_anneal@mid_rand": 22, "tw_anneal_s@conv_mul": 80, "tw_rex@conv_mul": 19} (115 KB)
- 2026-12-17 16:48:14 UTC launched elf-c02 v12 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (71 KB)
- 2026-12-17 16:48:16 UTC launched elf-c03 v12 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (68 KB)
- 2026-12-17 16:48:18 UTC launched elf-c04 v12 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (72 KB)
- 2026-12-17 16:48:20 UTC launched elf-c05 v12 [tasks]: 22 tasks on 22 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@mid_rand": 22} (71 KB)
- 2026-12-17 19:43:11 UTC fresh: 2 puzzles changed since last look (scored_0450,scored_0672); fresh queue now 314
- 2026-12-17 19:43:51 UTC dataset versioned Preeth980/elf-compute with store total 124413 (55 files)
- 2026-12-17 19:44:34 UTC launched elf-g11 v5 [tasks_gpu/gpu]: 20 tasks on 20 puzzles + 0 lineages, budget 3.19 h, 0 fresh; arms {"tw_anneal@big_rand": 10, "tw_anneal@mid_rand": 10} (74 KB)
- 2026-12-17 20:46:35 UTC fresh: 56 puzzles changed since last look (scored_0003,scored_0012,scored_0039,scored_0045,scored_0054,scored_0055,scored_0059,scored_0076,scored_0080,scored_0098,scored_0105,scored_0116...); fresh queue now 349
- 2026-12-17 20:47:15 UTC dataset versioned Preeth980/elf-compute with store total 124325 (55 files)
- 2026-12-17 21:46:23 UTC fresh: 1 puzzles changed since last look (scored_0551); fresh queue now 349
- 2026-12-17 22:46:24 UTC fresh: 2 puzzles changed since last look (scored_0069,scored_0573); fresh queue now 350
- 2026-12-17 22:47:16 UTC dataset versioned Preeth980/elf-compute with store total 124321 (70 files)
- 2026-12-17 23:46:30 UTC harvested elf-g11 v5 [tasks_gpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 12.7 CPU-h, store now 124319; arms tw_anneal@big_rand 0/9.8h, tw_anneal@mid_rand 0/2.8h
- 2026-12-17 23:46:30 UTC fresh: 2 puzzles changed since last look (scored_0161,scored_0292); fresh queue now 351

#### Arms at 2026-12-17 23:46:30 UTC (store 124319), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 31.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 783.2 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 16 | 38.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 14 | 52.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 9 | 12.5 | 2.0 | 0.16 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3089.2 | 13.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 196.3 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 15 | 27.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 48 | 741.3 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 14 | 35.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 13 | 50.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2417.1 | 7.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-18 00:47:28 UTC dataset versioned Preeth980/elf-compute with store total 124319 (70 files)
- 2026-12-18 01:46:30 UTC fresh: 2 puzzles changed since last look (scored_0430,scored_0483); fresh queue now 352
- 2026-12-18 02:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124317 (70 files)
- 2026-12-18 03:46:35 UTC fresh: 1 puzzles changed since last look (scored_0911); fresh queue now 353
- 2026-12-18 04:46:45 UTC harvested elf-c01 v13 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124315; arms tw_anneal@conv_mul 1/8.6h, tw_anneal@mid_rand 0/11.0h, tw_anneal_s@conv_mul 0/7.9h, tw_rex@conv_mul 0/16.4h; scored_0085 85->84 tw_anneal@conv_mul
- 2026-12-18 04:46:46 UTC harvested elf-c02 v12 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124315; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-18 04:46:48 UTC harvested elf-c03 v12 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124315; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-18 04:46:49 UTC harvested elf-c04 v12 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.9 CPU-h, store now 124315; arms tw_anneal@mid_rand 0/43.9h
- 2026-12-18 04:46:51 UTC harvested elf-c05 v12 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 124315; arms tw_anneal@mid_rand 0/44.0h
- 2026-12-18 04:46:51 UTC fresh: 1 puzzles changed since last look (scored_0085); fresh queue now 354

#### Arms at 2026-12-18 04:46:51 UTC (store 124315), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 9 | 12.5 | 2.0 | 0.16 | 2 | 0 |
| tw_rex | lin | 27 | 172.7 | 3.0 | 0.02 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3308.9 | 14.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 196.3 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2636.9 | 8.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 2 | 3.7 | 1.0 | 0.27 | 1 | 0 |
| tw_live | lin | 2 | 69.5 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 2 | 73.2 | 0.0 | 0.00 | 0 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 2 | 4.0 | 2.0 | 0.50 | 2 | 0 |
| tw_rex | lin | 2 | 52.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 1.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 475.7 | 4.0 | 0.01 | | |

- 2026-12-18 04:47:41 UTC dataset versioned Preeth980/elf-compute with store total 124315 (70 files)
- 2026-12-18 04:48:23 UTC launched elf-c01 v14 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (92 KB)
- 2026-12-18 04:48:25 UTC launched elf-c02 v13 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (92 KB)
- 2026-12-18 04:48:27 UTC launched elf-c03 v13 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (91 KB)
- 2026-12-18 04:48:29 UTC launched elf-c04 v13 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (91 KB)
- 2026-12-18 04:48:30 UTC launched elf-c05 v13 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (90 KB)
- 2026-12-18 05:46:27 UTC fresh: 1 puzzles changed since last look (scored_0215); fresh queue now 354
- 2026-12-18 06:47:23 UTC dataset versioned Preeth980/elf-compute with store total 124314 (70 files)
- 2026-12-18 07:46:27 UTC fresh: 1 puzzles changed since last look (scored_0476); fresh queue now 354
- 2026-12-18 08:46:37 UTC fresh: 1 puzzles changed since last look (scored_0040); fresh queue now 354
- 2026-12-18 08:47:27 UTC dataset versioned Preeth980/elf-compute with store total 124312 (70 files)
- 2026-12-18 09:46:41 UTC fresh: 2 puzzles changed since last look (scored_0279,scored_0708); fresh queue now 355
- 2026-12-18 10:47:29 UTC dataset versioned Preeth980/elf-compute with store total 124309 (70 files)
- 2026-12-18 11:46:40 UTC elf-t01 v4 ended with status cancelAcknowledged: 
- 2026-12-18 11:46:41 UTC harvested elf-t01 v4 [tasks_tpu] (cancelAcknowledged): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 2 updated (+0), 240.1 CPU-h, store now 124309; arms tw_live@fresh 0/52.5h, tw_live@lin 0/17.3h, tw_live@mid_rand 1/70.0h, tw_rex@fresh 0/38.5h, tw_rex@lin 0/38.0h, tw_spareL@fresh 0/23.8h

#### Arms at 2026-12-18 11:46:42 UTC (store 124309), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3549.0 | 14.0 | 0.00 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 196.3 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2636.9 | 8.0 | 0.00 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-18 11:46:44 UTC launched elf-t01 v5 [tasks_tpu/tpu]: 2143 tasks on 680 puzzles + 638 lineages, budget 7.83 h, 18 fresh; arms {"build_tw@build": 177, "tw_live@big_rand": 738, "tw_live@conv_pure": 35, "tw_live@fresh": 54, "tw_live@lin": 383, "tw_live@mid_rand": 442, "tw_rex@conv_pure": 11, "tw_rex@fresh": 18, "tw_rex@lin": 128, "tw_spareL@conv_pure": 12, "tw_spareL@fresh": 18, "tw_spareL@lin": 127} (110 KB)
- 2026-12-18 13:46:29 UTC fresh: 1 puzzles changed since last look (scored_0765); fresh queue now 337
- 2026-12-18 13:47:19 UTC dataset versioned Preeth980/elf-compute with store total 124308 (70 files)
- 2026-12-18 15:46:36 UTC harvested elf-c01 v14 [tasks_slowcool] (complete): kernel gain 8, merged gain 8 on 4 puzzles (0 rejected), lineages 0 updated (+0), 40.3 CPU-h, store now 124299; arms slowcool@slowcool 8/40.3h; scored_0605 148->146 slowcool@slowcool, scored_0861 147->146 slowcool@slowcool, scored_0194 146->144 slowcool@slowcool, scored_0157 144->141 slowcool@slowcool
- 2026-12-18 15:46:37 UTC harvested elf-c02 v13 [tasks_slowcool] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 40.6 CPU-h, store now 124299; arms slowcool@slowcool 0/40.6h
- 2026-12-18 15:46:39 UTC harvested elf-c03 v13 [tasks_slowcool] (complete): kernel gain 6, merged gain 6 on 2 puzzles (0 rejected), lineages 0 updated (+0), 40.6 CPU-h, store now 124293; arms slowcool@slowcool 6/40.6h; scored_0934 134->130 slowcool@slowcool, scored_0843 133->131 slowcool@slowcool
- 2026-12-18 15:46:41 UTC harvested elf-c04 v13 [tasks_slowcool] (complete): kernel gain 2, merged gain 2 on 2 puzzles (0 rejected), lineages 0 updated (+0), 40.3 CPU-h, store now 124291; arms slowcool@slowcool 2/40.3h; scored_0644 131->130 slowcool@slowcool, scored_0838 130->129 slowcool@slowcool
- 2026-12-18 15:46:42 UTC harvested elf-c05 v13 [tasks_slowcool] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 39.8 CPU-h, store now 124290; arms slowcool@slowcool 1/39.8h; scored_0528 122->121 slowcool@slowcool
- 2026-12-18 15:46:43 UTC fresh: 10 puzzles changed since last look (scored_0157,scored_0194,scored_0359,scored_0528,scored_0605,scored_0644,scored_0838,scored_0843,scored_0861,scored_0934); fresh queue now 342

#### Arms at 2026-12-18 15:46:43 UTC (store 124290), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 5 | 201.6 | 17.0 | 0.08 | 17 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3750.6 | 31.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 196.3 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 5 | 201.6 | 17.0 | 0.08 | 17 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 2838.4 | 25.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-18 15:47:33 UTC dataset versioned Preeth980/elf-compute with store total 124290 (70 files)
- 2026-12-18 15:48:17 UTC launched elf-c01 v15 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (90 KB)
- 2026-12-18 15:48:19 UTC launched elf-c02 v14 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (90 KB)
- 2026-12-18 15:48:20 UTC launched elf-c03 v14 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (91 KB)
- 2026-12-18 15:48:22 UTC launched elf-c04 v14 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (87 KB)
- 2026-12-18 15:48:24 UTC launched elf-c05 v14 [tasks_slowcool]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (92 KB)
- 2026-12-18 18:42:40 UTC fresh: 1 puzzles changed since last look (scored_0105); fresh queue now 342
- 2026-12-18 18:43:30 UTC dataset versioned Preeth980/elf-compute with store total 124289 (70 files)
- 2026-12-18 18:44:12 UTC push elf-t02 FAILED: Maximum batch TPU session count of 1 reached.
- 2026-12-18 19:46:27 UTC fresh: 2 puzzles changed since last look (scored_0576,scored_0760); fresh queue now 343
- 2026-12-18 19:47:19 UTC dataset versioned Preeth980/elf-compute with store total 124287 (70 files)
- 2026-12-18 21:46:24 UTC fresh: 1 puzzles changed since last look (scored_0055); fresh queue now 343
- 2026-12-18 21:47:19 UTC dataset versioned Preeth980/elf-compute with store total 124285 (70 files)
- 2026-12-18 22:46:36 UTC fresh: 1 puzzles changed since last look (scored_0045); fresh queue now 343
- 2026-12-18 23:46:28 UTC elf-t01 is 12.0 h past push and still queued
- 2026-12-18 23:47:18 UTC dataset versioned Preeth980/elf-compute with store total 124284 (70 files)
- 2026-12-19 00:01:33 UTC launched elf-g11 v6 [tasks_slowcool_gpu/gpu]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 9} (93 KB)
- 2026-12-19 01:46:41 UTC fresh: 1 puzzles changed since last look (scored_0491); fresh queue now 343
- 2026-12-19 01:47:29 UTC dataset versioned Preeth980/elf-compute with store total 124283 (70 files)
- 2026-12-19 02:47:07 UTC harvested elf-c01 v15 [tasks_slowcool] (complete): kernel gain 7, merged gain 7 on 4 puzzles (0 rejected), lineages 0 updated (+0), 39.9 CPU-h, store now 124276; arms slowcool@slowcool 7/39.9h; scored_0940 112->111 slowcool@slowcool, scored_0291 153->151 slowcool@slowcool, scored_0378 78->76 slowcool@slowcool, scored_0898 74->72 slowcool@slowcool
- 2026-12-19 02:47:09 UTC harvested elf-c02 v14 [tasks_slowcool] (complete): kernel gain 3, merged gain 3 on 2 puzzles (0 rejected), lineages 0 updated (+0), 39.9 CPU-h, store now 124273; arms slowcool@slowcool 3/39.9h; scored_0336 140->139 slowcool@slowcool, scored_0726 137->135 slowcool@slowcool
- 2026-12-19 02:47:10 UTC harvested elf-c03 v14 [tasks_slowcool] (complete): kernel gain 4, merged gain 4 on 3 puzzles (0 rejected), lineages 0 updated (+0), 40.1 CPU-h, store now 124269; arms slowcool@slowcool 4/40.1h; scored_0546 136->134 slowcool@slowcool, scored_0274 129->128 slowcool@slowcool, scored_0079 128->127 slowcool@slowcool
- 2026-12-19 02:47:12 UTC harvested elf-c04 v14 [tasks_slowcool] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 39.9 CPU-h, store now 124268; arms slowcool@slowcool 1/39.9h; scored_0350 50->49 slowcool@slowcool
- 2026-12-19 02:47:13 UTC harvested elf-c05 v14 [tasks_slowcool] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 40.1 CPU-h, store now 124268; arms slowcool@slowcool 0/40.1h
- 2026-12-19 02:47:13 UTC fresh: 10 puzzles changed since last look (scored_0079,scored_0274,scored_0291,scored_0336,scored_0350,scored_0378,scored_0546,scored_0726,scored_0898,scored_0940); fresh queue now 348

#### Arms at 2026-12-19 02:47:13 UTC (store 124268), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 10 | 401.6 | 32.0 | 0.08 | 32 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3950.6 | 46.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 196.3 | 2.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 10 | 401.6 | 32.0 | 0.08 | 32 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3038.5 | 40.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 02:47:16 UTC launched elf-c01 v16 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (113 KB)
- 2026-12-19 02:47:17 UTC launched elf-c02 v15 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (106 KB)
- 2026-12-19 02:47:19 UTC launched elf-c03 v15 [tasks_slowcool_l3]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (115 KB)
- 2026-12-19 02:47:21 UTC launched elf-c04 v15 [tasks_slowcool_l3]: 27 tasks on 27 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 27} (105 KB)
- 2026-12-19 02:47:22 UTC launched elf-c05 v15 [tasks_slowcool_l3ctl]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (95 KB)
- 2026-12-19 03:46:27 UTC fresh: 1 puzzles changed since last look (scored_0744); fresh queue now 348
- 2026-12-19 03:47:15 UTC dataset versioned Preeth980/elf-compute with store total 124267 (70 files)
- 2026-12-19 04:46:33 UTC fresh: 41 puzzles changed since last look (scored_0034,scored_0040,scored_0049,scored_0062,scored_0105,scored_0111,scored_0133,scored_0140,scored_0150,scored_0157,scored_0193,scored_0194...); fresh queue now 363
- 2026-12-19 05:47:31 UTC dataset versioned Preeth980/elf-compute with store total 124200 (70 files)
- 2026-12-19 06:46:28 UTC fresh: 3 puzzles changed since last look (scored_0059,scored_0276,scored_0345); fresh queue now 363
- 2026-12-19 07:46:22 UTC fresh: 2 puzzles changed since last look (scored_0049,scored_0206); fresh queue now 363
- 2026-12-19 07:47:12 UTC dataset versioned Preeth980/elf-compute with store total 124195 (70 files)
- 2026-12-19 08:46:52 UTC fresh: 2 puzzles changed since last look (scored_0059,scored_0238); fresh queue now 363
- 2026-12-19 09:46:32 UTC harvested elf-g11 v6 [tasks_slowcool_gpu] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 124191; arms slowcool@slowcool 1/36.0h; scored_0259 98->97 slowcool@slowcool
- 2026-12-19 09:46:33 UTC fresh: 2 puzzles changed since last look (scored_0259,scored_0733); fresh queue now 364

#### Arms at 2026-12-19 09:46:33 UTC (store 124191), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 11 | 437.6 | 33.0 | 0.08 | 33 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 3986.6 | 47.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 1 | 36.0 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 232.3 | 3.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 10 | 401.6 | 32.0 | 0.08 | 32 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3038.5 | 40.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 09:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124191 (70 files)
- 2026-12-19 09:48:03 UTC launched elf-g11 v7 [tasks_slowcool_gpu/gpu]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (108 KB)
- 2026-12-19 10:46:55 UTC fresh: 1 puzzles changed since last look (scored_0332); fresh queue now 364
- 2026-12-19 11:46:32 UTC fresh: 2 puzzles changed since last look (scored_0157,scored_0206); fresh queue now 364
- 2026-12-19 11:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124187 (70 files)
- 2026-12-19 12:46:43 UTC harvested elf-c04 v15 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 38.4 CPU-h, store now 124186; arms slowcool@slowcool 0/38.4h
- 2026-12-19 12:46:43 UTC fresh: 1 puzzles changed since last look (scored_0206); fresh queue now 364

#### Arms at 2026-12-19 12:46:43 UTC (store 124186), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 12 | 476.0 | 33.0 | 0.07 | 33 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4025.1 | 47.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 1 | 36.0 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 232.3 | 3.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 11 | 440.0 | 32.0 | 0.07 | 32 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3076.9 | 40.0 | 0.01 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 12:46:49 UTC launched elf-c04 v16 [tasks_slowcool_l3]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (102 KB)
- 2026-12-19 13:46:36 UTC harvested elf-c01 v16 [tasks_slowcool_l12] (complete): kernel gain 3, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 39.6 CPU-h, store now 124183; arms slowcool@slowcool 3/39.6h; scored_0861 146->144 slowcool@slowcool
- 2026-12-19 13:46:37 UTC harvested elf-c02 v15 [tasks_slowcool_l12] (complete): kernel gain 7, merged gain 5 on 3 puzzles (0 rejected), lineages 0 updated (+0), 38.6 CPU-h, store now 124178; arms slowcool@slowcool 7/38.6h; scored_0644 130->127 slowcool@slowcool, scored_0838 129->128 slowcool@slowcool, scored_0528 121->120 slowcool@slowcool
- 2026-12-19 13:46:39 UTC harvested elf-c03 v15 [tasks_slowcool_l3] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 43.1 CPU-h, store now 124177; arms slowcool@slowcool 1/43.1h; scored_0879 96->95 slowcool@slowcool
- 2026-12-19 13:46:41 UTC harvested elf-c05 v15 [tasks_slowcool_l3ctl] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 42.2 CPU-h, store now 124176; arms slowcool@slowcool 1/42.2h; scored_0949 78->77 slowcool@slowcool
- 2026-12-19 13:46:41 UTC fresh: 7 puzzles changed since last look (scored_0040,scored_0528,scored_0644,scored_0838,scored_0861,scored_0879,scored_0949); fresh queue now 366
- 2026-12-19 13:47:32 UTC dataset versioned Preeth980/elf-compute with store total 124176 (70 files)
- 2026-12-19 13:48:15 UTC launched elf-c01 v17 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (103 KB)
- 2026-12-19 13:48:17 UTC launched elf-c02 v16 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (104 KB)
- 2026-12-19 13:48:19 UTC launched elf-c03 v16 [tasks_slowcool_l3]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (113 KB)
- 2026-12-19 13:48:20 UTC launched elf-c05 v16 [tasks_slowcool_l3ctl]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (100 KB)

#### Arms at 2026-12-19 14:46:42 UTC (store 124176), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 16 | 639.6 | 42.0 | 0.07 | 45 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4188.6 | 56.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 1 | 36.0 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 232.3 | 3.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 15 | 603.6 | 41.0 | 0.07 | 44 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3240.4 | 49.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 15:46:36 UTC fresh: 2 puzzles changed since last look (scored_0350,scored_0694); fresh queue now 366
- 2026-12-19 15:47:27 UTC dataset versioned Preeth980/elf-compute with store total 124174 (70 files)
- 2026-12-19 17:46:31 UTC fresh: 2 puzzles changed since last look (scored_0400,scored_0677); fresh queue now 367
- 2026-12-19 17:47:22 UTC dataset versioned Preeth980/elf-compute with store total 124171 (70 files)
- 2026-12-19 19:46:41 UTC fresh: 1 puzzles changed since last look (scored_0658); fresh queue now 368
- 2026-12-19 19:47:30 UTC dataset versioned Preeth980/elf-compute with store total 124170 (70 files)
- 2026-12-19 21:04:52 UTC harvested elf-g11 v7 [tasks_slowcool_gpu] (complete): kernel gain 2, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 42.1 CPU-h, store now 124169; arms slowcool@slowcool 2/42.1h; scored_0336 139->138 slowcool@slowcool
- 2026-12-19 21:04:52 UTC fresh: 1 puzzles changed since last look (scored_0336); fresh queue now 368

#### Arms at 2026-12-19 21:04:52 UTC (store 124169), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 17 | 681.7 | 43.0 | 0.06 | 47 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4230.7 | 57.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 2 | 78.1 | 2.0 | 0.03 | 3 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 274.5 | 4.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 15 | 603.6 | 41.0 | 0.07 | 44 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3240.4 | 49.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 21:05:41 UTC dataset versioned Preeth980/elf-compute with store total 124169 (70 files)
- 2026-12-19 21:06:23 UTC launched elf-g11 v8 [tasks_slowcool_gpu/gpu]: 14 tasks on 14 puzzles + 0 lineages, budget 7.91 h, 0 fresh; arms {"slowcool@slowcool": 14} (104 KB)
- 2026-12-19 21:46:29 UTC fresh: 1 puzzles changed since last look (scored_0202); fresh queue now 369
- 2026-12-19 22:46:36 UTC harvested elf-c01 v17 [tasks_slowcool_l12] (complete): kernel gain 3, merged gain 3 on 2 puzzles (0 rejected), lineages 0 updated (+0), 33.4 CPU-h, store now 124163; arms slowcool@slowcool 3/33.4h; scored_0080 135->133 slowcool@slowcool, scored_0629 140->139 slowcool@slowcool
- 2026-12-19 22:46:37 UTC harvested elf-c02 v16 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 33.4 CPU-h, store now 124163; arms slowcool@slowcool 0/33.4h
- 2026-12-19 22:46:37 UTC fresh: 4 puzzles changed since last look (scored_0034,scored_0080,scored_0629,scored_0694); fresh queue now 369

#### Arms at 2026-12-19 22:46:37 UTC (store 124163), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 19 | 748.5 | 46.0 | 0.06 | 50 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4297.5 | 60.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 2 | 78.1 | 2.0 | 0.03 | 3 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 274.5 | 4.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 17 | 670.4 | 44.0 | 0.07 | 47 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3307.3 | 52.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 22:47:27 UTC dataset versioned Preeth980/elf-compute with store total 124163 (70 files)
- 2026-12-19 22:48:12 UTC launched elf-c01 v18 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (102 KB)
- 2026-12-19 22:48:14 UTC launched elf-c02 v17 [tasks_slowcool_l12]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (95 KB)
- 2026-12-19 23:46:43 UTC harvested elf-c04 v16 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 42.5 CPU-h, store now 124163; arms slowcool@slowcool 0/42.5h

#### Arms at 2026-12-19 23:46:43 UTC (store 124163), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 20 | 791.1 | 46.0 | 0.06 | 50 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4340.1 | 60.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 2 | 78.1 | 2.0 | 0.03 | 3 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 274.5 | 4.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 18 | 712.9 | 44.0 | 0.06 | 47 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3349.8 | 52.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-19 23:46:48 UTC launched elf-c04 v17 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (100 KB)
- 2026-12-20 00:46:55 UTC harvested elf-c03 v16 [tasks_slowcool_l3] (complete): kernel gain 2, merged gain 2 on 2 puzzles (0 rejected), lineages 0 updated (+0), 43.4 CPU-h, store now 124161; arms slowcool@slowcool 2/43.4h; scored_0625 86->85 slowcool@slowcool, scored_0503 76->75 slowcool@slowcool
- 2026-12-20 00:46:56 UTC harvested elf-c05 v16 [tasks_slowcool_l3ctl] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 41.6 CPU-h, store now 124159; arms slowcool@slowcool 2/41.6h; scored_0672 50->48 slowcool@slowcool
- 2026-12-20 00:46:57 UTC fresh: 3 puzzles changed since last look (scored_0503,scored_0625,scored_0672); fresh queue now 371

#### Arms at 2026-12-20 00:46:57 UTC (store 124159), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 22 | 876.1 | 50.0 | 0.06 | 54 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4425.1 | 64.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 2 | 78.1 | 2.0 | 0.03 | 3 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 274.5 | 4.0 | 0.01 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 20 | 798.0 | 48.0 | 0.06 | 51 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3434.8 | 56.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-20 00:47:45 UTC dataset versioned Preeth980/elf-compute with store total 124159 (70 files)
- 2026-12-20 00:48:28 UTC launched elf-c03 v17 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (99 KB)
- 2026-12-20 00:48:30 UTC launched elf-c05 v17 [tasks_slowcool_l3ctl]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (106 KB)
- 2026-12-20 01:46:49 UTC fresh: 1 puzzles changed since last look (scored_0549); fresh queue now 372
- 2026-12-20 02:46:34 UTC fresh: 1 puzzles changed since last look (scored_0206); fresh queue now 372
- 2026-12-20 02:47:24 UTC dataset versioned Preeth980/elf-compute with store total 124157 (70 files)
- 2026-12-20 03:46:24 UTC fresh: 2 puzzles changed since last look (scored_0229,scored_0739); fresh queue now 372
- 2026-12-20 04:57:57 UTC harvested elf-g11 v8 [tasks_slowcool_gpu] (complete): kernel gain 4, merged gain 4 on 4 puzzles (0 rejected), lineages 0 updated (+0), 30.0 CPU-h, store now 124147; arms slowcool@slowcool 4/30.0h; scored_0861 144->143 slowcool@slowcool, scored_0528 120->119 slowcool@slowcool, scored_0879 95->94 slowcool@slowcool, scored_0078 97->96 slowcool@slowcool
- 2026-12-20 04:57:57 UTC fresh: 8 puzzles changed since last look (scored_0078,scored_0287,scored_0290,scored_0341,scored_0528,scored_0673,scored_0861,scored_0879); fresh queue now 375

#### Arms at 2026-12-20 04:57:57 UTC (store 124147), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 23 | 906.1 | 54.0 | 0.06 | 58 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4455.1 | 68.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 20 | 798.0 | 48.0 | 0.06 | 51 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3434.8 | 56.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-20 04:58:47 UTC dataset versioned Preeth980/elf-compute with store total 124147 (70 files)
- 2026-12-20 06:46:41 UTC fresh: 1 puzzles changed since last look (scored_0829); fresh queue now 375
- 2026-12-20 06:47:31 UTC dataset versioned Preeth980/elf-compute with store total 124146 (70 files)
- 2026-12-20 08:46:39 UTC fresh: 1 puzzles changed since last look (scored_0012); fresh queue now 375
- 2026-12-20 08:47:30 UTC dataset versioned Preeth980/elf-compute with store total 124144 (70 files)
- 2026-12-20 09:46:42 UTC harvested elf-c01 v18 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.6 CPU-h, store now 124142; arms slowcool@slowcool 0/43.6h
- 2026-12-20 09:46:44 UTC harvested elf-c02 v17 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 42.4 CPU-h, store now 124142; arms slowcool@slowcool 0/42.4h
- 2026-12-20 09:46:44 UTC fresh: 2 puzzles changed since last look (scored_0291,scored_0544); fresh queue now 375

#### Arms at 2026-12-20 09:46:44 UTC (store 124142), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 25 | 992.2 | 54.0 | 0.05 | 58 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4541.2 | 68.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 22 | 884.0 | 48.0 | 0.05 | 51 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3520.9 | 56.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-20 09:46:49 UTC launched elf-c01 v19 [tasks_slowcool_l12]: 11 tasks on 11 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 11} (99 KB)
- 2026-12-20 09:46:51 UTC launched elf-c02 v18 [tasks_slowcool_l12]: 11 tasks on 11 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 11} (96 KB)
- 2026-12-20 10:47:03 UTC harvested elf-c04 v17 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 42.9 CPU-h, store now 124140; arms slowcool@slowcool 0/42.9h
- 2026-12-20 10:47:04 UTC fresh: 1 puzzles changed since last look (scored_0038); fresh queue now 376

#### Arms at 2026-12-20 10:47:04 UTC (store 124140), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 26 | 1035.0 | 54.0 | 0.05 | 58 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4584.1 | 68.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 23 | 926.9 | 48.0 | 0.05 | 51 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3563.8 | 56.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-20 10:47:55 UTC dataset versioned Preeth980/elf-compute with store total 124140 (70 files)
- 2026-12-20 10:48:39 UTC launched elf-c04 v18 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (114 KB)
- 2026-12-20 11:46:51 UTC harvested elf-c03 v17 [tasks_slowcool_l3] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 42.1 CPU-h, store now 124139; arms slowcool@slowcool 1/42.1h; scored_0093 96->95 slowcool@slowcool
- 2026-12-20 11:46:53 UTC harvested elf-c05 v17 [tasks_slowcool_l3ctl] (complete): kernel gain 3, merged gain 3 on 1 puzzles (0 rejected), lineages 0 updated (+0), 39.6 CPU-h, store now 124136; arms slowcool@slowcool 3/39.6h; scored_0588 125->122 slowcool@slowcool
- 2026-12-20 11:46:54 UTC fresh: 2 puzzles changed since last look (scored_0093,scored_0588); fresh queue now 377
- 2026-12-20 11:46:57 UTC launched elf-c03 v18 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (106 KB)
- 2026-12-20 11:46:59 UTC launched elf-c05 v18 [tasks_slowcool_l3ctl]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (103 KB)
- 2026-12-20 12:46:46 UTC fresh: 2 puzzles changed since last look (scored_0154,scored_0826); fresh queue now 377

#### Arms at 2026-12-20 12:46:46 UTC (store 124133), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 28 | 1116.8 | 58.0 | 0.05 | 62 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 10 | 51.0 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 28 | 210.7 | 3.0 | 0.01 | 3 | 65 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4665.8 | 72.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 25 | 1008.6 | 52.0 | 0.05 | 55 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3645.5 | 60.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 56.7 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 2 | 122.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 3 | 56.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 3 | 86.8 | 1.0 | 0.01 | 1 | 36 |
| tw_live | mid_rand | 3 | 143.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 42.5 | 2.0 | 0.05 | 2 | 0 |
| tw_rex | lin | 3 | 90.5 | 0.0 | 0.00 | 0 | 26 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 3 | 25.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 2 | 30.3 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 715.8 | 4.0 | 0.01 | | |

- 2026-12-20 12:47:37 UTC dataset versioned Preeth980/elf-compute with store total 124133 (70 files)
- 2026-12-20 18:46:35 UTC elf-t01 v5 ended with status cancelAcknowledged: 
- 2026-12-20 18:46:36 UTC   elf-t01: 35 new lineages from fresh builds added to the pool (now 3711)
- 2026-12-20 18:46:36 UTC harvested elf-t01 v5 [tasks_tpu] (cancelAcknowledged): kernel gain 2, merged gain 0 on 0 puzzles (0 rejected), lineages 228 updated (+20), 239.9 CPU-h, store now 124133; arms build_tw@build 0/32.5h, tw_live@big_rand 0/68.5h, tw_live@fresh 0/9.0h, tw_live@lin 1/36.0h, tw_live@mid_rand 0/41.2h, tw_rex@fresh 0/9.0h, tw_rex@lin 1/23.5h, tw_spareL@fresh 0/4.5h, tw_spareL@lin 0/15.8h

#### Arms at 2026-12-20 18:46:36 UTC (store 124133), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 28 | 1116.8 | 58.0 | 0.05 | 62 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4905.8 | 72.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 25 | 1008.6 | 52.0 | 0.05 | 55 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3645.5 | 60.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-20 18:46:39 UTC launched elf-t01 v6 [tasks_slowcool_tpu/tpu]: 70 tasks on 70 puzzles + 0 lineages, budget 1.08 h, 0 fresh; arms {"slowcool@slowcool": 70} (149 KB)
- 2026-12-20 19:46:35 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 377
- 2026-12-20 19:47:24 UTC dataset versioned Preeth980/elf-compute with store total 124132 (70 files)
- 2026-12-20 20:46:45 UTC harvested elf-c01 v19 [tasks_slowcool_l12] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 39.4 CPU-h, store now 124129; arms slowcool@slowcool 2/39.4h; scored_0336 138->136 slowcool@slowcool
- 2026-12-20 20:46:46 UTC harvested elf-c02 v18 [tasks_slowcool_l12] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 40.4 CPU-h, store now 124128; arms slowcool@slowcool 1/40.4h; scored_0193 112->111 slowcool@slowcool
- 2026-12-20 20:46:46 UTC fresh: 3 puzzles changed since last look (scored_0193,scored_0291,scored_0336); fresh queue now 377

#### Arms at 2026-12-20 20:46:46 UTC (store 124128), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 30 | 1196.6 | 61.0 | 0.05 | 65 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 4985.6 | 75.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 27 | 1088.5 | 55.0 | 0.05 | 58 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3725.3 | 63.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-20 20:46:50 UTC launched elf-c01 v20 [tasks_slowcool_l12]: 11 tasks on 11 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 11} (105 KB)
- 2026-12-20 20:46:52 UTC launched elf-c02 v19 [tasks_slowcool_l12]: 11 tasks on 11 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 11} (96 KB)
- 2026-12-20 21:46:38 UTC harvested elf-c04 v18 [tasks_slowcool_l3] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 43.2 CPU-h, store now 124127; arms slowcool@slowcool 1/43.2h; scored_0872 97->96 slowcool@slowcool
- 2026-12-20 21:46:40 UTC harvested elf-c05 v18 [tasks_slowcool_l3ctl] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.8 CPU-h, store now 124127; arms slowcool@slowcool 0/35.8h
- 2026-12-20 21:46:40 UTC fresh: 1 puzzles changed since last look (scored_0872); fresh queue now 378
- 2026-12-20 21:47:27 UTC dataset versioned Preeth980/elf-compute with store total 124127 (70 files)
- 2026-12-20 21:48:11 UTC launched elf-c04 v19 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (109 KB)
- 2026-12-20 21:48:13 UTC launched elf-c05 v19 [tasks_slowcool_l3ctl]: 14 tasks on 14 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 14} (106 KB)
- 2026-12-20 22:46:51 UTC harvested elf-c03 v18 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 42.1 CPU-h, store now 124127; arms slowcool@slowcool 0/42.1h

#### Arms at 2026-12-20 22:46:51 UTC (store 124127), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 33 | 1317.7 | 62.0 | 0.05 | 66 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5106.7 | 76.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 30 | 1209.6 | 56.0 | 0.05 | 59 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3846.5 | 64.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-20 22:46:55 UTC launched elf-c03 v19 [tasks_slowcool_l3]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (103 KB)
- 2026-12-20 23:46:31 UTC fresh: 2 puzzles changed since last look (scored_0293,scored_0764); fresh queue now 379
- 2026-12-20 23:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124125 (70 files)
- 2026-12-21 00:01:21 UTC elf-t01 is 5.2 h past push and still queued
- 2026-12-21 00:01:21 UTC fresh: 1 puzzles changed since last look (scored_0451); fresh queue now 380
- 2026-12-21 01:46:28 UTC fresh: 1 puzzles changed since last look (scored_0353); fresh queue now 380
- 2026-12-21 01:47:17 UTC dataset versioned Preeth980/elf-compute with store total 124123 (70 files)
- 2026-12-21 04:46:39 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0384); fresh queue now 380
- 2026-12-21 04:47:28 UTC dataset versioned Preeth980/elf-compute with store total 124121 (70 files)
- 2026-12-21 05:46:42 UTC harvested elf-c01 v20 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 33.0 CPU-h, store now 124121; arms slowcool@slowcool 0/33.0h

#### Arms at 2026-12-21 05:46:42 UTC (store 124121), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 34 | 1350.8 | 62.0 | 0.05 | 66 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5139.7 | 76.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 31 | 1242.6 | 56.0 | 0.05 | 59 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3879.5 | 64.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 05:46:45 UTC launched elf-c01 v21 [tasks_slowcool_rep16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (90 KB)
- 2026-12-21 06:46:43 UTC harvested elf-c05 v19 [tasks_slowcool_l3ctl] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 30.8 CPU-h, store now 124118; arms slowcool@slowcool 1/30.8h; scored_0193 111->110 slowcool@slowcool
- 2026-12-21 06:46:44 UTC fresh: 3 puzzles changed since last look (scored_0193,scored_0408,scored_0973); fresh queue now 381

#### Arms at 2026-12-21 06:46:44 UTC (store 124118), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 35 | 1381.6 | 63.0 | 0.05 | 67 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5170.5 | 77.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 32 | 1273.4 | 57.0 | 0.04 | 60 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3910.3 | 65.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 06:47:33 UTC dataset versioned Preeth980/elf-compute with store total 124118 (70 files)
- 2026-12-21 06:48:17 UTC launched elf-c05 v20 [tasks_slowcool_rep16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (91 KB)
- 2026-12-21 07:46:30 UTC harvested elf-c02 v19 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 38.4 CPU-h, store now 124118; arms slowcool@slowcool 0/38.4h
- 2026-12-21 07:46:34 UTC launched elf-c02 v20 [tasks_slowcool_l12]: 11 tasks on 11 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 11} (104 KB)
- 2026-12-21 08:46:47 UTC harvested elf-c04 v19 [tasks_slowcool_l3] (complete): kernel gain 3, merged gain 3 on 2 puzzles (0 rejected), lineages 0 updated (+0), 42.6 CPU-h, store now 124115; arms slowcool@slowcool 3/42.6h; scored_0141 113->112 slowcool@slowcool, scored_0236 100->98 slowcool@slowcool
- 2026-12-21 08:46:48 UTC fresh: 2 puzzles changed since last look (scored_0141,scored_0236); fresh queue now 383

#### Arms at 2026-12-21 08:46:48 UTC (store 124115), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 37 | 1462.6 | 66.0 | 0.05 | 70 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5251.5 | 80.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 34 | 1354.4 | 60.0 | 0.04 | 63 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 3991.3 | 68.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 08:47:37 UTC dataset versioned Preeth980/elf-compute with store total 124115 (70 files)
- 2026-12-21 08:48:21 UTC launched elf-c04 v20 [tasks_slowcool_l3]: 16 tasks on 16 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 16} (106 KB)
- 2026-12-21 09:46:31 UTC harvested elf-c03 v19 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 43.6 CPU-h, store now 124115; arms slowcool@slowcool 0/43.6h
- 2026-12-21 09:46:37 UTC launched elf-c03 v20 [tasks_slowcool_l3]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (90 KB)
- 2026-12-21 10:46:33 UTC fresh: 1 puzzles changed since last look (scored_0408); fresh queue now 383

#### Arms at 2026-12-21 10:46:33 UTC (store 124114), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 38 | 1506.2 | 66.0 | 0.04 | 70 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5295.2 | 80.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 35 | 1398.0 | 60.0 | 0.04 | 63 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4034.9 | 68.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 10:47:23 UTC dataset versioned Preeth980/elf-compute with store total 124114 (70 files)
- 2026-12-21 11:46:36 UTC fresh: 2 puzzles changed since last look (scored_0415,scored_0483); fresh queue now 383
- 2026-12-21 12:47:28 UTC dataset versioned Preeth980/elf-compute with store total 124112 (70 files)
- 2026-12-21 14:46:32 UTC harvested elf-c03 v20 [tasks_slowcool_l3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 14.7 CPU-h, store now 124112; arms slowcool@slowcool 0/14.7h

#### Arms at 2026-12-21 14:46:32 UTC (store 124112), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 39 | 1520.9 | 66.0 | 0.04 | 70 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5309.8 | 80.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 36 | 1412.7 | 60.0 | 0.04 | 63 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4049.6 | 68.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 14:48:48 UTC fresh: 2 puzzles changed since last look (scored_0468,scored_0608); fresh queue now 384
- 2026-12-21 14:49:39 UTC dataset versioned Preeth980/elf-compute with store total 124110 (70 files)
- 2026-12-21 14:50:22 UTC launched elf-c03 v21 [tasks_slowcool_rep16]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-21 15:46:31 UTC harvested elf-c02 v20 [tasks_slowcool_l12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 30.4 CPU-h, store now 124110; arms slowcool@slowcool 0/30.4h
- 2026-12-21 15:46:32 UTC harvested elf-c04 v20 [tasks_slowcool_l3] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 26.4 CPU-h, store now 124109; arms slowcool@slowcool 1/26.4h; scored_0360 114->113 slowcool@slowcool
- 2026-12-21 15:46:34 UTC harvested elf-c05 v20 [tasks_slowcool_rep16] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 32.0 CPU-h, store now 124108; arms slowcool@slowcool 1/32.0h; scored_0588 122->121 slowcool@slowcool
- 2026-12-21 15:46:34 UTC fresh: 2 puzzles changed since last look (scored_0360,scored_0588); fresh queue now 385

#### Arms at 2026-12-21 15:46:34 UTC (store 124108), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 42 | 1609.7 | 68.0 | 0.04 | 72 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5398.7 | 82.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 39 | 1501.5 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4138.4 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 16:07:58 UTC harvested elf-c01 v21 [tasks_slowcool_rep16] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 38.0 CPU-h, store now 124105; arms slowcool@slowcool 0/38.0h
- 2026-12-21 16:07:59 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0708); fresh queue now 385
- 2026-12-21 16:08:51 UTC dataset versioned Preeth980/elf-compute with store total 124105 (70 files)
- 2026-12-21 16:09:34 UTC launched elf-c02 v21 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-21 16:09:36 UTC launched elf-c04 v21 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (85 KB)
- 2026-12-21 16:09:38 UTC launched elf-c05 v21 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-21 16:10:58 UTC launched elf-c01 v22 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-21 16:46:44 UTC harvested elf-c02 v21 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 1.6 CPU-h, store now 124105; arms slowcool@slowcool 0/1.6h

#### Arms at 2026-12-21 16:46:45 UTC (store 124105), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 44 | 1649.3 | 68.0 | 0.04 | 72 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5438.3 | 82.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 41 | 1541.2 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4178.0 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 16:46:48 UTC launched elf-c02 v22 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (85 KB)
- 2026-12-21 17:46:41 UTC fresh: 1 puzzles changed since last look (scored_0839); fresh queue now 385
- 2026-12-21 17:47:32 UTC dataset versioned Preeth980/elf-compute with store total 124104 (70 files)
- 2026-12-21 19:46:40 UTC harvested elf-c03 v21 [tasks_slowcool_rep16] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 124104; arms slowcool@slowcool 0/15.2h

#### Arms at 2026-12-21 19:46:41 UTC (store 124104), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 45 | 1664.5 | 68.0 | 0.04 | 72 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5453.5 | 82.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 42 | 1556.4 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4193.2 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-21 19:46:44 UTC launched elf-c03 v22 [tasks_slowcool_rep64]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-21 22:46:44 UTC fresh: 3 puzzles changed since last look (scored_0257,scored_0860,scored_0875); fresh queue now 387
- 2026-12-21 22:46:44 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-21 23:46:43 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-21 23:46:43 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-21 23:46:43 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-21 23:46:44 UTC fresh: 1 puzzles changed since last look (scored_0660); fresh queue now 388
- 2026-12-21 23:46:44 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 00:32:04 UTC harvested elf-c01 v22 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 124096; arms slowcool@slowcool 0/28.0h
- 2026-12-22 00:32:05 UTC harvested elf-c02 v22 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 124096; arms slowcool@slowcool 0/28.0h
- 2026-12-22 00:32:06 UTC harvested elf-c04 v21 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 124096; arms slowcool@slowcool 0/28.0h
- 2026-12-22 00:32:07 UTC harvested elf-c05 v21 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 124096; arms slowcool@slowcool 0/28.0h
- 2026-12-22 00:32:08 UTC fresh: 3 puzzles changed since last look (scored_0860,scored_0878,scored_0900); fresh queue now 388

#### Arms at 2026-12-22 00:32:08 UTC (store 124096), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 49 | 1776.6 | 68.0 | 0.04 | 72 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5565.5 | 82.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 46 | 1668.4 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4305.3 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-22 00:32:47 UTC dataset update failed: POST /datasets/create/version/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"Too many requests"}
- 2026-12-22 00:32:47 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 00:35:02 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 00:35:02 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 00:37:21 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 00:37:21 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 00:47:18 UTC dataset update failed: POST /datasets/create/version/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"Too many requests"}
- 2026-12-22 00:47:18 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 00:52:22 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 00:52:22 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 01:30:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 01:30:29 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 01:35:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 01:35:39 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 01:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 01:46:32 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 01:51:36 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 01:51:36 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 02:48:33 UTC harvested elf-c03 v22 [tasks_slowcool_rep64] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 124096; arms slowcool@slowcool 0/28.0h

#### Arms at 2026-12-22 02:48:33 UTC (store 124096), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 50 | 1804.6 | 68.0 | 0.04 | 72 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5593.5 | 82.0 | 0.01 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 47 | 1696.4 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4333.3 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 955.7 | 4.0 | 0.00 | | |

- 2026-12-22 02:49:22 UTC dataset versioned Preeth980/elf-compute with store total 124096 (70 files)
- 2026-12-22 02:50:07 UTC launched elf-c01 v23 [tasks_slowcool_p16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (92 KB)
- 2026-12-22 02:50:09 UTC launched elf-c02 v23 [tasks_slowcool_p16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (92 KB)
- 2026-12-22 02:50:11 UTC launched elf-c04 v22 [tasks_slowcool_p16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (94 KB)
- 2026-12-22 02:50:13 UTC launched elf-c05 v22 [tasks_slowcool_p16]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (92 KB)
- 2026-12-22 02:51:21 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 02:53:56 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 02:56:32 UTC launched elf-c03 v23 [tasks_slowcool_p16]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (89 KB)
- 2026-12-22 04:46:34 UTC fresh: 5 puzzles changed since last look (scored_0098,scored_0154,scored_0299,scored_0829,scored_0885); fresh queue now 389
- 2026-12-22 04:46:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:46:37 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:46:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:49:28 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:49:28 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:52:09 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:52:10 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:54:51 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 05:54:52 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 06:46:34 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 06:46:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 06:50:40 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 06:50:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 07:46:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 07:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 08:46:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 08:46:32 UTC fresh: 6 puzzles changed since last look (scored_0224,scored_0257,scored_0504,scored_0860,scored_0900,scored_0989); fresh queue now 390
- 2026-12-22 08:46:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 09:46:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 09:46:31 UTC fresh: 1 puzzles changed since last look (scored_0502); fresh queue now 390
- 2026-12-22 09:46:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 10:46:23 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 10:46:24 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 10:46:24 UTC fresh: 1 puzzles changed since last look (scored_0660); fresh queue now 390
- 2026-12-22 10:46:24 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 11:46:27 UTC harvested elf-c03 v23 [tasks_slowcool_p16] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 27.4 CPU-h, store now 124081; arms slowcool@slowcool 0/27.4h
- 2026-12-22 11:46:30 UTC harvested elf-t01 v6 [tasks_slowcool_tpu] (complete): kernel gain 4, merged gain 4 on 3 puzzles (0 rejected), lineages 0 updated (+0), 93.0 CPU-h, store now 124077; arms slowcool@slowcool 4/93.0h; scored_0871 99->98 slowcool@slowcool, scored_0618 97->95 slowcool@slowcool, scored_0812 92->91 slowcool@slowcool
- 2026-12-22 11:46:30 UTC fresh: 4 puzzles changed since last look (scored_0081,scored_0618,scored_0812,scored_0871); fresh queue now 394

#### Arms at 2026-12-22 11:46:30 UTC (store 124077), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 52 | 1925.0 | 72.0 | 0.04 | 76 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5714.0 | 86.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 48 | 1723.8 | 62.0 | 0.04 | 65 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4360.7 | 70.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-22 11:47:21 UTC dataset versioned Preeth980/elf-compute with store total 124077 (70 files)
- 2026-12-22 11:58:15 UTC fresh: 1 puzzles changed since last look (scored_0299); fresh queue now 394
- 2026-12-22 11:58:17 UTC launched elf-t01 v7 [tasks_slowcool_tpu/tpu]: 100 tasks on 100 puzzles + 0 lineages, budget 1.08 h, 0 fresh; arms {"slowcool@slowcool": 100} (203 KB)
- 2026-12-22 12:46:32 UTC harvested elf-c04 v22 [tasks_slowcool_p16] (complete): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.2 CPU-h, store now 124076; arms slowcool@slowcool 1/36.2h
- 2026-12-22 12:46:34 UTC harvested elf-c05 v22 [tasks_slowcool_p16] (complete): kernel gain 2, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 36.8 CPU-h, store now 124075; arms slowcool@slowcool 2/36.8h; scored_0408 141->140 slowcool@slowcool
- 2026-12-22 12:46:34 UTC fresh: 1 puzzles changed since last look (scored_0408); fresh queue now 394

#### Arms at 2026-12-22 12:46:34 UTC (store 124075), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 54 | 1998.1 | 73.0 | 0.04 | 79 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5787.0 | 87.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 50 | 1796.8 | 63.0 | 0.04 | 68 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4433.7 | 71.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-22 13:46:33 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:46:33 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:46:34 UTC fresh: 3 puzzles changed since last look (scored_0176,scored_0224,scored_0839); fresh queue now 395
- 2026-12-22 13:46:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:46:34 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 13:51:09 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:51:09 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:51:10 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 13:51:10 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 14:30:28 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:30:28 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:30:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:30:29 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 14:35:32 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:35:33 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:35:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:35:34 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 14:36:59 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:36:59 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:36:59 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:37:00 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 14:46:35 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:46:35 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:46:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:46:36 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 14:50:36 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:50:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:50:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 14:50:38 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 15:20:26 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:20:27 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:20:27 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:20:27 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 15:24:28 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:24:29 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:24:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 15:24:29 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 15:46:34 UTC harvested elf-c01 v23 [tasks_slowcool_p16] (complete): kernel gain 8, merged gain 7 on 2 puzzles (0 rejected), lineages 0 updated (+0), 38.0 CPU-h, store now 124065; arms slowcool@slowcool 8/38.0h; scored_0468 142->138 slowcool@slowcool, scored_0038 134->131 slowcool@slowcool
- 2026-12-22 15:46:36 UTC harvested elf-c02 v23 [tasks_slowcool_p16] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 37.4 CPU-h, store now 124065; arms slowcool@slowcool 0/37.4h
- 2026-12-22 15:46:36 UTC fresh: 2 puzzles changed since last look (scored_0038,scored_0468); fresh queue now 395

#### Arms at 2026-12-22 15:46:36 UTC (store 124065), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 56 | 2073.5 | 80.0 | 0.04 | 87 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5862.4 | 94.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 52 | 1872.3 | 70.0 | 0.04 | 76 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4509.1 | 78.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-22 15:47:29 UTC dataset versioned Preeth980/elf-compute with store total 124065 (70 files)
- 2026-12-22 15:48:12 UTC launched elf-c01 v24 [tasks_slowcool_rep9]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (87 KB)
- 2026-12-22 15:48:13 UTC launched elf-c02 v24 [tasks_slowcool_rep9]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (87 KB)
- 2026-12-22 15:48:15 UTC launched elf-c03 v24 [tasks_slowcool_rep9]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (86 KB)
- 2026-12-22 15:48:17 UTC launched elf-c04 v23 [tasks_slowcool_rep9]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-22 15:51:18 UTC launched elf-c05 v23 [tasks_slowcool_rep9]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (87 KB)
- 2026-12-22 16:46:35 UTC fresh: 7 puzzles changed since last look (scored_0036,scored_0049,scored_0215,scored_0373,scored_0609,scored_0757,scored_0965); fresh queue now 399
- 2026-12-22 18:01:30 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:01:31 UTC elf-t01 is 6.1 h past push and still queued
- 2026-12-22 18:01:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:04:52 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:04:53 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:35:41 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:35:41 UTC fresh: 100 puzzles changed since last look (scored_0001,scored_0002,scored_0003,scored_0031,scored_0058,scored_0060,scored_0067,scored_0069,scored_0074,scored_0087,scored_0094,scored_0104...); fresh queue now 425
- 2026-12-22 18:35:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:39:33 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:39:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:46:37 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:46:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:50:30 UTC harvested elf-c04 v23 [tasks_slowcool_rep9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123957; arms slowcool@slowcool 0/7.6h

#### Arms at 2026-12-22 18:50:30 UTC (store 123957), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 57 | 2081.1 | 80.0 | 0.04 | 87 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5870.0 | 94.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 53 | 1879.9 | 70.0 | 0.04 | 76 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4516.7 | 78.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-22 18:51:22 UTC dataset versioned Preeth980/elf-compute with store total 123957 (70 files)
- 2026-12-22 18:52:02 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 18:52:03 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 18:55:33 UTC launched elf-c04 v24 [tasks_slowcool_p8]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (98 KB)
- 2026-12-22 19:55:53 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 19:55:53 UTC fresh: 71 puzzles changed since last look (scored_0033,scored_0037,scored_0047,scored_0051,scored_0074,scored_0090,scored_0111,scored_0119,scored_0146,scored_0148,scored_0163,scored_0204...); fresh queue now 432
- 2026-12-22 19:55:54 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:02:43 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:02:43 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:02:44 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:02:44 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:02:45 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:07:58 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:07:58 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:07:58 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:07:59 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:07:59 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:35:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:35:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:35:32 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:35:32 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:35:32 UTC fresh: 1 puzzles changed since last look (scored_0594); fresh queue now 432
- 2026-12-22 20:35:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:39:23 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:39:24 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:39:24 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:39:24 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:39:25 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:46:36 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:46:36 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:46:37 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:46:37 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:46:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:50:29 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:50:29 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:50:29 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:50:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 20:50:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:20:34 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:20:34 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:20:35 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:20:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:20:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:24:26 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:24:27 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:24:27 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:24:27 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:24:28 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:46:32 UTC harvested elf-c01 v24 [tasks_slowcool_rep9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 123855; arms slowcool@slowcool 0/15.2h
- 2026-12-22 21:46:34 UTC harvested elf-c02 v24 [tasks_slowcool_rep9] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 14.6 CPU-h, store now 123854; arms slowcool@slowcool 1/14.6h; scored_0871 98->97 slowcool@slowcool
- 2026-12-22 21:46:35 UTC harvested elf-c03 v24 [tasks_slowcool_rep9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 123854; arms slowcool@slowcool 0/15.2h
- 2026-12-22 21:46:37 UTC harvested elf-c05 v23 [tasks_slowcool_rep9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 13.4 CPU-h, store now 123854; arms slowcool@slowcool 0/13.4h
- 2026-12-22 21:46:37 UTC fresh: 1 puzzles changed since last look (scored_0871); fresh queue now 432

#### Arms at 2026-12-22 21:46:37 UTC (store 123854), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 61 | 2139.5 | 81.0 | 0.04 | 88 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5928.4 | 95.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 57 | 1938.3 | 71.0 | 0.04 | 77 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4575.2 | 79.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-22 21:47:29 UTC dataset versioned Preeth980/elf-compute with store total 123854 (70 files)
- 2026-12-22 21:48:10 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-22 21:48:10 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 21:52:01 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 21:55:08 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-22 21:58:12 UTC launched elf-c01 v25 [tasks_slowcool_p8b]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (102 KB)
- 2026-12-22 21:58:14 UTC launched elf-c02 v25 [tasks_slowcool_p8b]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (103 KB)
- 2026-12-22 21:58:16 UTC launched elf-c03 v25 [tasks_slowcool_p8b]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (103 KB)
- 2026-12-22 21:58:18 UTC launched elf-c05 v24 [tasks_slowcool_rep9]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-22 22:46:29 UTC fresh: 2 puzzles changed since last look (scored_0049,scored_0380); fresh queue now 432
- 2026-12-22 23:46:38 UTC fresh: 4 puzzles changed since last look (scored_0062,scored_0242,scored_0380,scored_0433); fresh queue now 433
- 2026-12-22 23:47:30 UTC dataset versioned Preeth980/elf-compute with store total 123848 (70 files)
- 2026-12-23 00:30:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 00:34:27 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 00:46:29 UTC harvested elf-c05 v24 [tasks_slowcool_rep9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123848; arms slowcool@slowcool 0/7.6h

#### Arms at 2026-12-23 00:46:29 UTC (store 123848), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 62 | 2147.1 | 81.0 | 0.04 | 88 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5936.1 | 95.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 58 | 1945.9 | 71.0 | 0.04 | 77 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4582.8 | 79.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-23 00:48:14 UTC launched elf-c05 v25 [tasks_slowcool_p8c]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (101 KB)
- 2026-12-23 03:46:42 UTC harvested elf-c04 v24 [tasks_slowcool_p8] (complete): kernel gain 3, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 31.0 CPU-h, store now 123846; arms slowcool@slowcool 3/31.0h; scored_0885 143->141 slowcool@slowcool
- 2026-12-23 03:46:42 UTC fresh: 1 puzzles changed since last look (scored_0885); fresh queue now 433

#### Arms at 2026-12-23 03:46:42 UTC (store 123846), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 63 | 2178.1 | 83.0 | 0.04 | 91 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 5967.1 | 97.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 59 | 1976.9 | 73.0 | 0.04 | 80 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4613.8 | 81.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-23 03:47:34 UTC dataset versioned Preeth980/elf-compute with store total 123846 (70 files)
- 2026-12-23 03:50:23 UTC launched elf-c04 v25 [tasks_slowcool_p8d]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (102 KB)
- 2026-12-23 04:46:31 UTC fresh: 5 puzzles changed since last look (scored_0426,scored_0541,scored_0725,scored_0756,scored_0878); fresh queue now 435
- 2026-12-23 05:46:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 05:46:32 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 05:46:32 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 05:46:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 06:20:50 UTC harvested elf-c01 v25 [tasks_slowcool_p8b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.6 CPU-h, store now 123838; arms slowcool@slowcool 0/28.6h
- 2026-12-23 06:20:52 UTC harvested elf-c02 v25 [tasks_slowcool_p8b] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 123837; arms slowcool@slowcool 1/28.0h; scored_0349 158->157 slowcool@slowcool
- 2026-12-23 06:20:54 UTC harvested elf-c03 v25 [tasks_slowcool_p8b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 28.1 CPU-h, store now 123837; arms slowcool@slowcool 0/28.1h
- 2026-12-23 06:20:54 UTC fresh: 3 puzzles changed since last look (scored_0035,scored_0349,scored_0426); fresh queue now 436

#### Arms at 2026-12-23 06:20:54 UTC (store 123837), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 66 | 2262.8 | 84.0 | 0.04 | 92 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6051.8 | 98.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 62 | 2061.6 | 74.0 | 0.04 | 81 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4698.5 | 82.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-23 06:20:54 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 06:20:55 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 06:24:46 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 06:24:46 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 06:32:16 UTC dataset versioned Preeth980/elf-compute with store total 123837 (70 files)
- 2026-12-23 06:32:56 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 06:32:57 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 06:36:18 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 06:39:42 UTC launched elf-c01 v26 [tasks_slowcool_r9cpu]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (95 KB)
- 2026-12-23 06:39:44 UTC launched elf-c02 v26 [tasks_slowcool_r9cpu]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (89 KB)
- 2026-12-23 06:39:46 UTC launched elf-c03 v26 [tasks_slowcool_r9cpu]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (86 KB)
- 2026-12-23 07:46:34 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 07:46:34 UTC fresh: 3 puzzles changed since last look (scored_0363,scored_0679,scored_0756); fresh queue now 437
- 2026-12-23 07:46:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 07:50:26 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 07:50:27 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:20:46 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:20:47 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:24:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:24:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:46:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:46:38 UTC fresh: 1 puzzles changed since last look (scored_0756); fresh queue now 437
- 2026-12-23 08:46:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:50:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 08:50:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:20:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:20:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:24:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:24:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:46:41 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:46:41 UTC fresh: 1 puzzles changed since last look (scored_0363); fresh queue now 437
- 2026-12-23 09:46:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:50:33 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 09:50:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:20:42 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:20:43 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:24:34 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:24:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:46:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:46:39 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:46:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:50:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:50:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 10:50:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:20:42 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:20:42 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:20:43 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:24:34 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:24:35 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:24:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:46:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:46:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:46:31 UTC fresh: 1 puzzles changed since last look (scored_0458); fresh queue now 437
- 2026-12-23 11:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:50:23 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:50:23 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 11:50:23 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:20:42 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:20:42 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:20:43 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:20:43 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:24:35 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:24:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:24:35 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:24:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:46:30 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:46:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:46:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:50:22 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:50:23 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:50:23 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 12:50:23 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:20:42 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:20:42 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:20:42 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:20:43 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:24:34 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:24:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:24:35 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:24:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:46:41 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:46:41 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:46:42 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:46:42 UTC fresh: 1 puzzles changed since last look (scored_0083); fresh queue now 437
- 2026-12-23 13:46:42 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:50:34 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:50:34 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:50:34 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 13:50:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 14:20:31 UTC harvested elf-c04 v25 [tasks_slowcool_p8d] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 31.0 CPU-h, store now 123826; arms slowcool@slowcool 2/31.0h; scored_0965 176->174 slowcool@slowcool
- 2026-12-23 14:20:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 14:20:32 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 14:20:32 UTC fresh: 2 puzzles changed since last look (scored_0073,scored_0965); fresh queue now 438

#### Arms at 2026-12-23 14:20:32 UTC (store 123826), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 67 | 2293.9 | 86.0 | 0.04 | 94 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6082.8 | 100.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 63 | 2092.6 | 76.0 | 0.04 | 83 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4729.5 | 84.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 1 | 93.0 | 4.0 | 0.04 | 4 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1048.8 | 8.0 | 0.01 | | |

- 2026-12-23 14:20:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 14:20:33 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 14:24:26 UTC harvested elf-c05 v25 [tasks_slowcool_p8c] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 26.8 CPU-h, store now 123825; arms slowcool@slowcool 1/26.8h; scored_0062 133->132 slowcool@slowcool
- 2026-12-23 14:24:28 UTC harvested elf-t01 v7 [tasks_slowcool_tpu] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 146.5 CPU-h, store now 123824; arms slowcool@slowcool 1/146.5h; scored_0604 104->103 slowcool@slowcool
- 2026-12-23 14:24:28 UTC fresh: 2 puzzles changed since last look (scored_0062,scored_0604); fresh queue now 439
- 2026-12-23 14:25:13 UTC dataset update failed: POST /datasets/create/version/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"Too many requests"}
- 2026-12-23 14:25:15 UTC launched elf-t01 v8 [tasks_slowcool_tpu/tpu]: 23 tasks on 23 puzzles + 0 lineages, budget 1.08 h, 0 fresh; arms {"slowcool@slowcool": 23} (89 KB)
- 2026-12-23 14:25:15 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 14:29:17 UTC dataset versioned Preeth980/elf-compute with store total 123824 (70 files)
- 2026-12-23 14:30:02 UTC launched elf-c04 v26 [tasks_slowcool_fill]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (101 KB)
- 2026-12-23 14:32:12 UTC account batch CPU sessions 5/5 in use (elf-c01,elf-c02,elf-c03,elf-c04,elf-t01); our slots 4/5; waiting
- 2026-12-23 14:32:40 UTC push elf-c05 FAILED: An error occurred while saving the entity changes. See the inner exception for details.
- 2026-12-23 15:05:39 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 15:08:40 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-23 15:12:08 UTC launched elf-c05 v26 [tasks_slowcool_fill]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (105 KB)
- 2026-12-23 15:46:40 UTC harvested elf-c01 v26 [tasks_slowcool_r9cpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 32.2 CPU-h, store now 123822; arms slowcool@slowcool 0/32.2h
- 2026-12-23 15:46:41 UTC fresh: 2 puzzles changed since last look (scored_0054,scored_0642); fresh queue now 440

#### Arms at 2026-12-23 15:46:41 UTC (store 123822), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 70 | 2499.4 | 88.0 | 0.04 | 96 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6288.3 | 102.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 65 | 2151.7 | 77.0 | 0.04 | 84 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4788.5 | 85.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 15:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123822 (70 files)
- 2026-12-23 15:54:00 UTC harvested elf-c02 v26 [tasks_slowcool_r9cpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.2 CPU-h, store now 123822; arms slowcool@slowcool 0/35.2h
- 2026-12-23 15:54:02 UTC harvested elf-c03 v26 [tasks_slowcool_r9cpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.2 CPU-h, store now 123822; arms slowcool@slowcool 0/35.2h
- 2026-12-23 15:55:46 UTC launched elf-c01 v27 [tasks_slowcool_fill2]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (92 KB)
- 2026-12-23 15:55:47 UTC launched elf-c02 v27 [tasks_slowcool_fill2]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (94 KB)
- 2026-12-23 15:55:49 UTC launched elf-c03 v27 [tasks_slowcool_fill2]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (94 KB)
- 2026-12-23 16:46:42 UTC fresh: 6 puzzles changed since last look (scored_0458,scored_0508,scored_0609,scored_0673,scored_0825,scored_0875); fresh queue now 441

#### Arms at 2026-12-23 16:46:42 UTC (store 123815), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 72 | 2569.8 | 88.0 | 0.03 | 96 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6358.8 | 102.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 67 | 2222.1 | 77.0 | 0.03 | 84 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4859.0 | 85.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 17:46:41 UTC fresh: 1 puzzles changed since last look (scored_0089); fresh queue now 442
- 2026-12-23 17:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123814 (70 files)
- 2026-12-23 18:46:38 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:38 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:38 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:39 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:39 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:39 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 18:46:39 UTC fresh: 1 puzzles changed since last look (scored_0117); fresh queue now 442
- 2026-12-23 19:46:42 UTC harvested elf-c03 v27 [tasks_slowcool_fill2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 14.1 CPU-h, store now 123810; arms slowcool@slowcool 0/14.1h
- 2026-12-23 19:46:43 UTC elf-t01 is 5.4 h past push and still queued

#### Arms at 2026-12-23 19:46:43 UTC (store 123810), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 73 | 2583.9 | 88.0 | 0.03 | 96 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6372.9 | 102.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 68 | 2236.2 | 77.0 | 0.03 | 84 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4873.1 | 85.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 19:47:36 UTC dataset versioned Preeth980/elf-compute with store total 123810 (70 files)
- 2026-12-23 20:01:24 UTC harvested elf-c02 v27 [tasks_slowcool_fill2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 14.8 CPU-h, store now 123810; arms slowcool@slowcool 0/14.8h
- 2026-12-23 20:04:46 UTC launched elf-c02 v28 [tasks_slowcool_gap]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (90 KB)
- 2026-12-23 20:04:48 UTC launched elf-c03 v28 [tasks_slowcool_gap]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (90 KB)
- 2026-12-23 20:46:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 20:46:39 UTC fresh: 3 puzzles changed since last look (scored_0117,scored_0268,scored_0363); fresh queue now 442
- 2026-12-23 20:50:30 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}

#### Arms at 2026-12-23 20:50:30 UTC (store 123807), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 74 | 2598.7 | 88.0 | 0.03 | 96 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6387.6 | 102.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 69 | 2251.0 | 77.0 | 0.03 | 84 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4887.8 | 85.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 20:50:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-23 21:20:49 UTC harvested elf-c01 v27 [tasks_slowcool_fill2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 123807; arms slowcool@slowcool 0/15.2h
- 2026-12-23 21:21:41 UTC dataset versioned Preeth980/elf-compute with store total 123807 (70 files)
- 2026-12-23 21:22:25 UTC launched elf-c01 v28 [tasks_slowcool_gap]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (92 KB)
- 2026-12-23 21:46:41 UTC harvested elf-c04 v26 [tasks_slowcool_fill] (complete): kernel gain 3, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 28.0 CPU-h, store now 123806; arms slowcool@slowcool 3/28.0h; scored_0363 138->137 slowcool@slowcool
- 2026-12-23 21:46:42 UTC fresh: 1 puzzles changed since last look (scored_0363); fresh queue now 442
- 2026-12-23 21:46:45 UTC launched elf-c04 v27 [tasks_slowcool_gap]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (91 KB)
- 2026-12-23 22:46:40 UTC fresh: 3 puzzles changed since last look (scored_0426,scored_0520,scored_0628); fresh queue now 444

#### Arms at 2026-12-23 22:46:40 UTC (store 123802), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 76 | 2641.9 | 89.0 | 0.03 | 99 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6430.9 | 103.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 71 | 2294.2 | 78.0 | 0.03 | 87 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4931.1 | 86.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 22:47:33 UTC dataset versioned Preeth980/elf-compute with store total 123802 (70 files)
- 2026-12-23 23:17:27 UTC harvested elf-c05 v26 [tasks_slowcool_fill] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 30.0 CPU-h, store now 123802; arms slowcool@slowcool 0/30.0h
- 2026-12-23 23:17:30 UTC launched elf-c05 v27 [tasks_slowcool_gap]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (90 KB)
- 2026-12-23 23:46:50 UTC harvested elf-c02 v28 [tasks_slowcool_gap] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 14.0 CPU-h, store now 123798; arms slowcool@slowcool 1/14.0h; scored_0756 135->134 slowcool@slowcool
- 2026-12-23 23:46:52 UTC harvested elf-c03 v28 [tasks_slowcool_gap] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 12.8 CPU-h, store now 123798; arms slowcool@slowcool 0/12.8h
- 2026-12-23 23:46:53 UTC fresh: 4 puzzles changed since last look (scored_0407,scored_0520,scored_0710,scored_0756); fresh queue now 445

#### Arms at 2026-12-23 23:46:53 UTC (store 123798), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 79 | 2698.7 | 90.0 | 0.03 | 100 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6487.7 | 104.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 74 | 2351.0 | 79.0 | 0.03 | 88 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 4987.9 | 87.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-23 23:50:10 UTC dataset versioned Preeth980/elf-compute with store total 123798 (70 files)
- 2026-12-23 23:50:53 UTC launched elf-c02 v29 [tasks_slowcool_p9]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (91 KB)
- 2026-12-23 23:50:55 UTC launched elf-c03 v29 [tasks_slowcool_short]: 24 tasks on 24 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 24} (141 KB)
- 2026-12-24 00:46:32 UTC fresh: 2 puzzles changed since last look (scored_0606,scored_0991); fresh queue now 445
- 2026-12-24 01:46:41 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:46:42 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:46:42 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:46:42 UTC fresh: 2 puzzles changed since last look (scored_0332,scored_0363); fresh queue now 445
- 2026-12-24 01:46:42 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:50:33 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:50:34 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:50:34 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:50:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:52:20 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:52:21 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:52:21 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:52:21 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:55:42 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:55:43 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:55:43 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 01:55:44 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 02:20:41 UTC harvested elf-c01 v28 [tasks_slowcool_gap] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 123790; arms slowcool@slowcool 2/15.2h; scored_0117 176->174 slowcool@slowcool
- 2026-12-24 02:20:43 UTC harvested elf-c04 v27 [tasks_slowcool_gap] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 12.8 CPU-h, store now 123790; arms slowcool@slowcool 0/12.8h
- 2026-12-24 02:20:44 UTC harvested elf-c05 v27 [tasks_slowcool_gap] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 9.6 CPU-h, store now 123790; arms slowcool@slowcool 0/9.6h
- 2026-12-24 02:20:44 UTC fresh: 3 puzzles changed since last look (scored_0117,scored_0257,scored_0609); fresh queue now 445

#### Arms at 2026-12-24 02:20:44 UTC (store 123790), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 82 | 2736.4 | 92.0 | 0.03 | 102 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6525.3 | 106.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 77 | 2388.6 | 81.0 | 0.03 | 90 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5025.5 | 89.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-24 02:21:35 UTC dataset versioned Preeth980/elf-compute with store total 123790 (70 files)
- 2026-12-24 02:22:19 UTC launched elf-c01 v29 [tasks_slowcool_p10]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (90 KB)
- 2026-12-24 02:22:21 UTC launched elf-c04 v28 [tasks_slowcool_short2]: 20 tasks on 20 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 20} (132 KB)
- 2026-12-24 02:22:22 UTC launched elf-c05 v28 [tasks_slowcool_short2]: 19 tasks on 19 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 19} (128 KB)
- 2026-12-24 03:46:37 UTC harvested elf-c02 v29 [tasks_slowcool_p9] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 12.8 CPU-h, store now 123789; arms slowcool@slowcool 0/12.8h
- 2026-12-24 03:46:38 UTC fresh: 1 puzzles changed since last look (scored_0273); fresh queue now 446

#### Arms at 2026-12-24 03:46:38 UTC (store 123789), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 83 | 2749.2 | 92.0 | 0.03 | 102 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6538.1 | 106.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 78 | 2401.5 | 81.0 | 0.03 | 90 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5038.3 | 89.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-24 03:47:28 UTC dataset versioned Preeth980/elf-compute with store total 123789 (70 files)
- 2026-12-24 03:49:50 UTC launched elf-c02 v30 [tasks_slowcool_p11]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (89 KB)
- 2026-12-24 04:46:36 UTC fresh: 2 puzzles changed since last look (scored_0275,scored_0609); fresh queue now 447
- 2026-12-24 05:46:39 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 05:46:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 05:46:40 UTC fresh: 2 puzzles changed since last look (scored_0217,scored_0257); fresh queue now 447
- 2026-12-24 05:46:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 05:50:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 05:50:31 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 05:50:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:20:28 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:20:28 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:20:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:24:20 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:24:20 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:24:21 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:24:21 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:36 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:36 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:36 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:37 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:37 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:46:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:29 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:29 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:29 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:29 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:30 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 06:50:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:50 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:50 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:50 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:50 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:51 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:20:51 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:42 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:42 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:42 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:43 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:43 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:24:43 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:44 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:44 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:45 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:45 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:45 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:46:46 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:37 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:37 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:38 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 07:50:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:07 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:07 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:07 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:07 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:08 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:21:08 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:24:59 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:24:59 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:25:00 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:25:00 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:25:00 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:25:01 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:39 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:39 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:46:40 UTC fresh: 1 puzzles changed since last look (scored_0716); fresh queue now 448
- 2026-12-24 08:46:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:31 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:32 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:32 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 08:50:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:32 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:32 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:32 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:32 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:20:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:24 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:24 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:25 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:25 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:25 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:24:26 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:38 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:39 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:46:40 UTC fresh: 6 puzzles changed since last look (scored_0098,scored_0217,scored_0242,scored_0546,scored_0629,scored_0815); fresh queue now 448
- 2026-12-24 09:46:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:31 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:32 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:32 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 09:50:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:38 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:38 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:38 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:20:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:30 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:31 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:31 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:32 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:24:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:35 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:36 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:36 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:36 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:37 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:46:37 UTC fresh: 2 puzzles changed since last look (scored_0083,scored_0434); fresh queue now 449
- 2026-12-24 10:46:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:28 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:28 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:29 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:29 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:29 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 10:50:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:45 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:46 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:46 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:46 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:46 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:20:47 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:38 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:39 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:24:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:34 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:34 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:35 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:35 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:46:35 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:27 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:27 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:27 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:27 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:28 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 11:50:28 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:45 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:46 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:46 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:46 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:47 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:20:47 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:38 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:39 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:39 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:24:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:27 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:28 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:28 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:28 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:28 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:46:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:20 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:20 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:21 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:21 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:21 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 12:50:22 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:39 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:39 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:40 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:40 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:46:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:32 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:32 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:32 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:33 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 13:50:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-24 14:46:29 UTC harvested elf-c01 v29 [tasks_slowcool_p10] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 12.8 CPU-h, store now 123773; arms slowcool@slowcool 0/12.8h
- 2026-12-24 14:46:31 UTC harvested elf-c02 v30 [tasks_slowcool_p11] (complete): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 10.2 CPU-h, store now 123773; arms slowcool@slowcool 1/10.2h
- 2026-12-24 14:46:32 UTC harvested elf-c03 v29 [tasks_slowcool_short] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 19.7 CPU-h, store now 123773; arms slowcool@slowcool 0/19.7h
- 2026-12-24 14:46:33 UTC harvested elf-c04 v28 [tasks_slowcool_short2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 16.0 CPU-h, store now 123773; arms slowcool@slowcool 0/16.0h
- 2026-12-24 14:46:35 UTC harvested elf-c05 v28 [tasks_slowcool_short2] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 15.7 CPU-h, store now 123772; arms slowcool@slowcool 1/15.7h; scored_0481 172->171 slowcool@slowcool
- 2026-12-24 14:46:35 UTC fresh: 1 puzzles changed since last look (scored_0481); fresh queue now 450

#### Arms at 2026-12-24 14:46:35 UTC (store 123772), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 88 | 2823.6 | 93.0 | 0.03 | 104 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6612.6 | 107.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 83 | 2475.9 | 82.0 | 0.03 | 92 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5112.8 | 90.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-24 14:47:26 UTC dataset versioned Preeth980/elf-compute with store total 123772 (70 files)
- 2026-12-24 14:51:44 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-24 14:55:47 UTC launched elf-c01 v30 [tasks_slowcool_p12]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (90 KB)
- 2026-12-24 14:55:49 UTC launched elf-c02 v31 [tasks_slowcool_p12]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (92 KB)
- 2026-12-24 14:55:51 UTC launched elf-c03 v30 [tasks_slowcool_p12]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (90 KB)
- 2026-12-24 14:55:52 UTC launched elf-c04 v29 [tasks_slowcool_nm]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (95 KB)
- 2026-12-24 14:55:54 UTC launched elf-c05 v29 [tasks_slowcool_nm]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (96 KB)
- 2026-12-24 15:46:37 UTC fresh: 2 puzzles changed since last look (scored_0083,scored_0629); fresh queue now 450
- 2026-12-24 16:47:53 UTC dataset versioned Preeth980/elf-compute with store total 123770 (70 files)
- 2026-12-24 17:46:39 UTC fresh: 1 puzzles changed since last look (scored_0242); fresh queue now 450
- 2026-12-24 18:46:42 UTC harvested elf-c02 v31 [tasks_slowcool_p12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 14.0 CPU-h, store now 123765; arms slowcool@slowcool 0/14.0h
- 2026-12-24 18:46:44 UTC harvested elf-c03 v30 [tasks_slowcool_p12] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 10.2 CPU-h, store now 123765; arms slowcool@slowcool 0/10.2h
- 2026-12-24 18:46:44 UTC fresh: 3 puzzles changed since last look (scored_0071,scored_0242,scored_0608); fresh queue now 451

#### Arms at 2026-12-24 18:46:44 UTC (store 123765), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 90 | 2847.8 | 93.0 | 0.03 | 104 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6636.8 | 107.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 85 | 2500.1 | 82.0 | 0.03 | 92 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5137.0 | 90.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-24 18:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123765 (70 files)
- 2026-12-24 18:52:19 UTC launched elf-c02 v32 [tasks_slowcool_p13]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (93 KB)
- 2026-12-24 18:52:21 UTC launched elf-c03 v31 [tasks_slowcool_p13]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (96 KB)
- 2026-12-24 19:46:41 UTC harvested elf-c01 v30 [tasks_slowcool_p12] (complete): kernel gain 3, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 14.6 CPU-h, store now 123764; arms slowcool@slowcool 3/14.6h; scored_0275 133->132 slowcool@slowcool
- 2026-12-24 19:46:42 UTC fresh: 1 puzzles changed since last look (scored_0275); fresh queue now 451

#### Arms at 2026-12-24 19:49:04 UTC (store 123764), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 91 | 2862.4 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6651.4 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 86 | 2514.7 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5151.6 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 2 | 239.6 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1195.3 | 9.0 | 0.01 | | |

- 2026-12-24 19:49:55 UTC dataset versioned Preeth980/elf-compute with store total 123764 (70 files)
- 2026-12-24 19:50:38 UTC launched elf-c01 v31 [tasks_slowcool_p14]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (93 KB)
- 2026-12-24 20:46:46 UTC harvested elf-t01 v8 [tasks_slowcool_tpu] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 33.3 CPU-h, store now 123764; arms slowcool@slowcool 0/33.3h

#### Arms at 2026-12-24 20:49:09 UTC (store 123764), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 92 | 2895.8 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6684.7 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 86 | 2514.7 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5151.6 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-24 20:49:39 UTC launched elf-t01 v9 [tasks_slowcool_tpu2/tpu]: 34 tasks on 34 puzzles + 0 lineages, budget 1.08 h, 0 fresh; arms {"slowcool@slowcool": 34} (176 KB)
- 2026-12-24 21:46:26 UTC fresh: 2 puzzles changed since last look (scored_0411,scored_0671); fresh queue now 451
- 2026-12-24 21:47:15 UTC dataset versioned Preeth980/elf-compute with store total 123761 (70 files)
- 2026-12-24 22:46:36 UTC harvested elf-c03 v31 [tasks_slowcool_p13] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 13.2 CPU-h, store now 123761; arms slowcool@slowcool 0/13.2h

#### Arms at 2026-12-24 22:46:37 UTC (store 123761), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 93 | 2909.0 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6698.0 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 87 | 2527.9 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5164.8 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-24 22:49:18 UTC launched elf-c03 v32 [tasks_slowcool_nm2]: 8 tasks on 8 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 8} (96 KB)
- 2026-12-24 23:46:38 UTC harvested elf-c01 v31 [tasks_slowcool_p14] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 13.0 CPU-h, store now 123761; arms slowcool@slowcool 0/13.0h
- 2026-12-24 23:46:39 UTC harvested elf-c02 v32 [tasks_slowcool_p13] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.2 CPU-h, store now 123761; arms slowcool@slowcool 0/15.2h

#### Arms at 2026-12-24 23:46:39 UTC (store 123761), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 95 | 2937.2 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6726.2 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 89 | 2556.1 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5193.0 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-24 23:48:32 UTC launched elf-c01 v32 [tasks_slowcool_nm3]: 5 tasks on 5 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 5} (90 KB)
- 2026-12-24 23:48:34 UTC launched elf-c02 v33 [tasks_slowcool_nm3]: 4 tasks on 4 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 4} (89 KB)
- 2026-12-25 00:46:40 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 00:46:40 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 00:50:45 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 00:50:45 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 01:20:40 UTC harvested elf-c04 v29 [tasks_slowcool_nm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 34.6 CPU-h, store now 123761; arms slowcool@slowcool 0/34.6h
- 2026-12-25 01:20:41 UTC harvested elf-c05 v29 [tasks_slowcool_nm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.2 CPU-h, store now 123761; arms slowcool@slowcool 0/35.2h

#### Arms at 2026-12-25 01:20:41 UTC (store 123761), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 97 | 3007.0 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6796.0 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 91 | 2625.9 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5262.8 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 02:46:41 UTC elf-t01 is 6.0 h past push and still queued
- 2026-12-25 02:46:41 UTC fresh: 2 puzzles changed since last look (scored_0224,scored_0379); fresh queue now 452
- 2026-12-25 02:47:30 UTC dataset versioned Preeth980/elf-compute with store total 123759 (70 files)
- 2026-12-25 03:46:51 UTC harvested elf-c02 v33 [tasks_slowcool_nm3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 14.6 CPU-h, store now 123759; arms slowcool@slowcool 0/14.6h

#### Arms at 2026-12-25 03:46:51 UTC (store 123759), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 98 | 3021.6 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6810.6 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 92 | 2640.5 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5277.4 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 04:46:43 UTC harvested elf-c01 v32 [tasks_slowcool_nm3] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 17.8 CPU-h, store now 123759; arms slowcool@slowcool 0/17.8h

#### Arms at 2026-12-25 05:46:45 UTC (store 123759), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 99 | 3039.4 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6828.4 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 93 | 2658.4 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5295.2 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 06:46:39 UTC launched elf-g11 v9 [tasks_gpud2b/gpu]: 95 tasks on 95 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpud2@mid_rand": 95} (141 KB)
- 2026-12-25 06:46:39 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 07:46:30 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 07:46:31 UTC fresh: 3 puzzles changed since last look (scored_0224,scored_0258,scored_0787); fresh queue now 453
- 2026-12-25 07:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 07:46:31 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 07:50:35 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 07:50:36 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 07:50:36 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 08:20:38 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:20:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:20:39 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 08:23:35 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:23:36 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:23:36 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 08:27:37 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:27:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:27:37 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 08:46:39 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:46:40 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:46:40 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 08:50:41 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:50:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 08:50:41 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 09:20:49 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:20:49 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:20:49 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 09:46:31 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:46:31 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:46:31 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 09:50:32 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:50:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 09:50:33 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 10:46:29 UTC harvested elf-c03 v32 [tasks_slowcool_nm2] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 34.0 CPU-h, store now 123755; arms slowcool@slowcool 0/34.0h
- 2026-12-25 10:46:30 UTC fresh: 1 puzzles changed since last look (scored_0265); fresh queue now 453

#### Arms at 2026-12-25 10:46:30 UTC (store 123755), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 100 | 3073.4 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6862.4 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 94 | 2692.4 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5329.2 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 10:47:21 UTC dataset versioned Preeth980/elf-compute with store total 123755 (70 files)
- 2026-12-25 10:48:06 UTC launched elf-c01 v33 [tasks_slowcool_p15]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-25 12:46:29 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 12:46:30 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 12:50:31 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 12:50:31 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 13:20:32 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 13:20:32 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 13:46:33 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 13:46:33 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 13:50:35 UTC harvested elf-c01 v33 [tasks_slowcool_p15] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 4.4 CPU-h, store now 123755; arms slowcool@slowcool 0/4.4h

#### Arms at 2026-12-25 13:50:35 UTC (store 123755), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 101 | 3077.8 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6866.8 | 108.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 2 | 9.4 | 1.0 | 0.11 | 1 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 304.5 | 8.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 95 | 2696.8 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5333.6 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 14:46:34 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 15:46:28 UTC fresh: 1 puzzles changed since last look (scored_0508); fresh queue now 453
- 2026-12-25 15:47:18 UTC dataset versioned Preeth980/elf-compute with store total 123754 (70 files)
- 2026-12-25 16:20:41 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:20:41 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:20:41 UTC fresh: 1 puzzles changed since last look (scored_0648); fresh queue now 454
- 2026-12-25 16:20:43 UTC launched elf-c01 v34 [tasks_slowcool_p16]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-25 16:24:44 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:24:44 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:24:44 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:46:26 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:46:27 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:46:27 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:50:34 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:50:34 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:50:34 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 16:51:23 UTC dataset versioned Preeth980/elf-compute with store total 123753 (70 files)
- 2026-12-25 17:46:36 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 17:46:36 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 17:46:37 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 17:50:37 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 17:50:38 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 17:50:38 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 18:20:40 UTC harvested elf-c01 v34 [tasks_slowcool_p16] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 4.4 CPU-h, store now 123752; arms slowcool@slowcool 0/4.4h
- 2026-12-25 18:20:42 UTC harvested elf-g11 v9 [tasks_gpud2b] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123751; arms gpud2@mid_rand 1/11.0h; scored_0242 145->144 gpud2@mid_rand
- 2026-12-25 18:20:42 UTC fresh: 2 puzzles changed since last look (scored_0242,scored_0979); fresh queue now 454

#### Arms at 2026-12-25 18:20:42 UTC (store 123751), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 102 | 3082.2 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6882.2 | 109.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 315.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 96 | 2701.2 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5338.0 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 18:21:21 UTC dataset update failed: POST /datasets/create/version/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"Too many requests"}
- 2026-12-25 18:21:22 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 18:47:16 UTC dataset versioned Preeth980/elf-compute with store total 123751 (70 files)
- 2026-12-25 19:29:02 UTC fresh: 1 puzzles changed since last look (scored_0131); fresh queue now 455
- 2026-12-25 19:29:53 UTC dataset versioned Preeth980/elf-compute with store total 123750 (71 files)
- 2026-12-25 19:30:36 UTC launched elf-c02 v34 [tasks_slowcool_bigshort]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (184 KB)
- 2026-12-25 20:46:38 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-25 21:46:27 UTC harvested elf-c02 v34 [tasks_slowcool_bigshort] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 4.0 CPU-h, store now 123750; arms slowcool@slowcool 0/4.0h

#### Arms at 2026-12-25 21:46:27 UTC (store 123750), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 103 | 3086.3 | 94.0 | 0.03 | 107 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6886.2 | 109.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 315.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 97 | 2705.2 | 83.0 | 0.03 | 95 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5342.1 | 91.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-25 21:46:29 UTC launched elf-c02 v35 [tasks_slowcool_bigshort]: 32 tasks on 32 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 32} (173 KB)
- 2026-12-25 22:21:48 UTC fresh: 6 puzzles changed since last look (scored_0049,scored_0105,scored_0238,scored_0291,scored_0629,scored_0634); fresh queue now 455
- 2026-12-25 22:22:37 UTC dataset versioned Preeth980/elf-compute with store total 123744 (71 files)
- 2026-12-25 22:23:20 UTC launched elf-c01 v35 [tasks_slowcool_p17]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (90 KB)
- 2026-12-25 22:23:22 UTC launched elf-c03 v33 [tasks_slowcool_p17]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-26 00:05:39 UTC harvested elf-c02 v35 [tasks_slowcool_bigshort] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 4.0 CPU-h, store now 123743; arms slowcool@slowcool 1/4.0h; scored_0273 165->164 slowcool@slowcool
- 2026-12-26 00:05:40 UTC harvested elf-c03 v33 [tasks_slowcool_p17] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123743; arms slowcool@slowcool 0/6.4h
- 2026-12-26 00:05:41 UTC fresh: 1 puzzles changed since last look (scored_0273); fresh queue now 455

#### Arms at 2026-12-26 00:05:41 UTC (store 123743), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 105 | 3096.7 | 95.0 | 0.03 | 108 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6896.6 | 110.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 315.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 99 | 2715.6 | 84.0 | 0.03 | 96 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5352.5 | 92.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-26 00:06:30 UTC dataset versioned Preeth980/elf-compute with store total 123743 (71 files)
- 2026-12-26 00:07:13 UTC launched elf-g11 v10 [tasks_gpud2b/gpu]: 92 tasks on 92 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpud2@mid_rand": 92} (141 KB)
- 2026-12-26 00:07:36 UTC launched elf-c02 v36 [tasks_slowcool_bigshort]: 28 tasks on 28 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 28} (165 KB)
- 2026-12-26 00:46:27 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:46:27 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:46:27 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:46:28 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:46:28 UTC fresh: 3 puzzles changed since last look (scored_0336,scored_0346,scored_0417); fresh queue now 456
- 2026-12-26 00:46:28 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-26 00:50:33 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:50:33 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:50:34 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 00:50:34 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:20:50 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:20:50 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:20:50 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:20:50 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:20:50 UTC fresh: 9 puzzles changed since last look (scored_0012,scored_0114,scored_0179,scored_0691,scored_0734,scored_0815,scored_0847,scored_0884,scored_0951); fresh queue now 460
- 2026-12-26 01:21:40 UTC dataset versioned Preeth980/elf-compute with store total 123728 (71 files)
- 2026-12-26 01:22:22 UTC launched elf-c04 v30 [tasks_slowcool_p18]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (91 KB)
- 2026-12-26 01:22:24 UTC launched elf-c05 v30 [tasks_slowcool_p18]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-26 01:46:29 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:46:29 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:46:29 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:46:29 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:46:29 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:46:29 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:50:32 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-26 02:46:35 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:35 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:35 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:35 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:35 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:36 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:46:36 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-26 02:50:36 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:50:36 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:50:36 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:50:36 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:50:36 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:50:37 UTC status elf-t01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:42:03 UTC harvested elf-c01 v35 [tasks_slowcool_p17] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 9.6 CPU-h, store now 123728; arms slowcool@slowcool 0/9.6h

#### Arms at 2026-12-26 03:42:04 UTC (store 123728), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 106 | 3106.3 | 95.0 | 0.03 | 108 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 6906.2 | 110.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 3 | 20.4 | 2.0 | 0.10 | 2 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 315.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 100 | 2725.2 | 84.0 | 0.03 | 96 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5362.1 | 92.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 3 | 272.9 | 5.0 | 0.02 | 5 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1228.6 | 9.0 | 0.01 | | |

- 2026-12-26 03:42:59 UTC dataset versioned Preeth980/elf-compute with store total 123728 (80 files)
- 2026-12-26 03:43:42 UTC launched elf-c03 v34 [mitmwalk_a]: 16 puzzles (len 227..259, 3940 instr), budget 11.0 h, engines mitmwalk
- 2026-12-26 03:43:54 UTC launched elf-c01 v36 [mitmwalk_b]: 19 puzzles (len 224..260, 4590 instr), budget 11.0 h, engines mitmwalk
- 2026-12-26 04:46:31 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:46:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:46:32 UTC fresh: 4 puzzles changed since last look (scored_0058,scored_0067,scored_0146,scored_0148); fresh queue now 460
- 2026-12-26 04:46:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:50:33 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:50:33 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:50:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:20:43 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:20:43 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:20:44 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:46:41 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:46:41 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:46:42 UTC fresh: 8 puzzles changed since last look (scored_0098,scored_0105,scored_0114,scored_0179,scored_0265,scored_0403,scored_0493,scored_0857); fresh queue now 460
- 2026-12-26 05:46:42 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:50:43 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:50:43 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:50:44 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:46:31 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:46:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:46:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:50:33 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:50:33 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:50:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:46:29 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:46:29 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:46:29 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:46:30 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:46:30 UTC fresh: 1 puzzles changed since last look (scored_0417); fresh queue now 460
- 2026-12-26 07:46:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:50:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:50:31 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:50:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:50:31 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:50:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:46:25 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:46:25 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:46:25 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:46:26 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:46:26 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:50:27 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:50:28 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:50:28 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:50:28 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:50:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:46:31 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:46:31 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:46:31 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:46:32 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:46:32 UTC fresh: 5 puzzles changed since last look (scored_0375,scored_0459,scored_0481,scored_0621,scored_0964); fresh queue now 462
- 2026-12-26 09:46:32 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:50:33 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:50:33 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:50:33 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:50:33 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:50:34 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:46:26 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:46:26 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:46:26 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:46:27 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:46:27 UTC fresh: 4 puzzles changed since last look (scored_0502,scored_0606,scored_0836,scored_0861); fresh queue now 462
- 2026-12-26 10:46:27 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:50:28 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:50:28 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:50:28 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:50:29 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:50:29 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:35 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:36 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:36 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:36 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:36 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:46:36 UTC fresh: 4 puzzles changed since last look (scored_0161,scored_0441,scored_0747,scored_0964); fresh queue now 462
- 2026-12-26 11:46:37 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:38 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:38 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:38 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:50:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:35 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:35 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:36 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:36 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:36 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:46:36 UTC fresh: 1 puzzles changed since last look (scored_0161); fresh queue now 462
- 2026-12-26 12:46:36 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:37 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:38 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:38 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:50:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:35 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:35 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:35 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:36 UTC output download elf-g11 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:36 UTC output download elf-t01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-t01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:46:36 UTC fresh: 2 puzzles changed since last look (scored_0747,scored_0756); fresh queue now 462
- 2026-12-26 13:46:36 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:50:38 UTC harvested elf-c02 v36 [tasks_slowcool_bigshort] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 28.2 CPU-h, store now 123694; arms slowcool@slowcool 1/28.2h; scored_0552 205->204 slowcool@slowcool
- 2026-12-26 13:50:39 UTC harvested elf-c04 v30 [tasks_slowcool_p18] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 10.2 CPU-h, store now 123694; arms slowcool@slowcool 0/10.2h
- 2026-12-26 13:50:40 UTC harvested elf-c05 v30 [tasks_slowcool_p18] (complete): kernel gain 2, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 8.8 CPU-h, store now 123693; arms slowcool@slowcool 2/8.8h; scored_0336 135->134 slowcool@slowcool
- 2026-12-26 13:50:42 UTC harvested elf-g11 v10 [tasks_gpud2b] (complete): kernel gain 2, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123693; arms gpud2@mid_rand 2/11.0h
- 2026-12-26 13:50:43 UTC harvested elf-t01 v9 [tasks_slowcool_tpu2] (complete): kernel gain 1, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 76.3 CPU-h, store now 123693; arms slowcool@slowcool 1/76.3h
- 2026-12-26 13:50:43 UTC fresh: 2 puzzles changed since last look (scored_0336,scored_0552); fresh queue now 462

#### Arms at 2026-12-26 13:50:43 UTC (store 123693), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 110 | 3229.7 | 97.0 | 0.03 | 112 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7040.6 | 112.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 326.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 103 | 2772.4 | 86.0 | 0.03 | 99 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5409.3 | 94.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-26 13:51:39 UTC dataset versioned Preeth980/elf-compute with store total 123693 (80 files)
- 2026-12-26 14:46:38 UTC harvested elf-c01 v36 [mitmwalk_b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 42.8 CPU-h, store now 123691
- 2026-12-26 14:46:42 UTC harvested elf-c03 v34 [mitmwalk_a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), 42.8 CPU-h, store now 123691
- 2026-12-26 14:46:42 UTC fresh: 2 puzzles changed since last look (scored_0204,scored_0261); fresh queue now 462
- 2026-12-26 14:51:36 UTC launched elf-g11 v11 [tasks_gpud2c/gpu]: 132 tasks on 132 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpud2@mid_rand": 132} (195 KB)
- 2026-12-26 14:51:39 UTC launched elf-c01 v37 [tasks_slowcool_r21b]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 14:51:40 UTC launched elf-c02 v37 [tasks_slowcool_r21b]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 14:51:42 UTC launched elf-c03 v35 [tasks_slowcool_r21b]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (101 KB)
- 2026-12-26 14:51:44 UTC launched elf-c04 v31 [tasks_slowcool_r21b]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (95 KB)
- 2026-12-26 14:51:45 UTC launched elf-c05 v31 [tasks_slowcool_r21b]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (101 KB)
- 2026-12-26 15:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123691 (80 files)
- 2026-12-26 15:48:16 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:46:41 UTC fresh: 1 puzzles changed since last look (scored_0827); fresh queue now 462
- 2026-12-26 18:47:24 UTC dataset update failed: POST /datasets/create/version/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"Too many requests"}
- 2026-12-26 18:51:25 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:25 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:25 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:25 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:25 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:25 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 18:51:26 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:26 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:27 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:27 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:27 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:27 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:46:27 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:47:23 UTC dataset versioned Preeth980/elf-compute with store total 123690 (80 files)
- 2026-12-26 19:52:04 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:52:04 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:52:04 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:52:04 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:52:04 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:52:05 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 20:46:35 UTC harvested elf-c01 v37 [tasks_slowcool_r21b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123689; arms slowcool@slowcool 0/22.4h
- 2026-12-26 20:46:37 UTC harvested elf-c03 v35 [tasks_slowcool_r21b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123689; arms slowcool@slowcool 0/22.4h
- 2026-12-26 20:46:37 UTC fresh: 1 puzzles changed since last look (scored_0458); fresh queue now 462

#### Arms at 2026-12-26 20:46:37 UTC (store 123689), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 112 | 3274.5 | 97.0 | 0.03 | 112 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7085.5 | 112.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 326.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 105 | 2817.2 | 86.0 | 0.03 | 99 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5454.1 | 94.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-26 21:22:25 UTC harvested elf-c02 v37 [tasks_slowcool_r21b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123687; arms slowcool@slowcool 0/23.6h
- 2026-12-26 21:22:27 UTC harvested elf-c05 v31 [tasks_slowcool_r21b] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 23.0 CPU-h, store now 123685; arms slowcool@slowcool 2/23.0h; scored_0666 136->134 slowcool@slowcool
- 2026-12-26 21:22:27 UTC fresh: 3 puzzles changed since last look (scored_0489,scored_0605,scored_0666); fresh queue now 462
- 2026-12-26 21:23:21 UTC dataset versioned Preeth980/elf-compute with store total 123685 (80 files)
- 2026-12-26 21:24:04 UTC launched elf-c01 v38 [tasks_slowcool_r22big]: 35 tasks on 35 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 35} (208 KB)
- 2026-12-26 21:24:06 UTC launched elf-c02 v38 [tasks_slowcool_r22big]: 35 tasks on 35 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 35} (206 KB)
- 2026-12-26 21:24:08 UTC launched elf-c03 v36 [tasks_slowcool_r22big]: 35 tasks on 35 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 35} (193 KB)
- 2026-12-26 21:46:26 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 21:46:27 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-26 21:50:28 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}

#### Arms at 2026-12-26 21:50:28 UTC (store 123685), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 114 | 3321.2 | 99.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7132.1 | 114.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 326.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 107 | 2863.8 | 88.0 | 0.03 | 101 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5500.7 | 96.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-26 21:50:28 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-26 22:22:12 UTC harvested elf-c04 v31 [tasks_slowcool_r21b] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 26.0 CPU-h, store now 123680; arms slowcool@slowcool 0/26.0h
- 2026-12-26 22:22:12 UTC fresh: 3 puzzles changed since last look (scored_0489,scored_0587,scored_0935); fresh queue now 462
- 2026-12-26 22:22:16 UTC launched elf-c04 v32 [tasks_slowcool_r21cb]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-26 22:22:18 UTC launched elf-c05 v32 [tasks_slowcool_r21cb]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (102 KB)
- 2026-12-26 22:47:23 UTC dataset versioned Preeth980/elf-compute with store total 123680 (80 files)
- 2026-12-26 23:46:23 UTC fresh: 9 puzzles changed since last look (scored_0037,scored_0122,scored_0261,scored_0389,scored_0579,scored_0605,scored_0634,scored_0670,scored_0703); fresh queue now 464

#### Arms at 2026-12-26 23:46:23 UTC (store 123665), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 115 | 3347.2 | 99.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7158.1 | 114.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 326.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 108 | 2889.8 | 88.0 | 0.03 | 101 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5526.7 | 96.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 00:46:28 UTC fresh: 3 puzzles changed since last look (scored_0345,scored_0634,scored_0836); fresh queue now 464
- 2026-12-27 00:47:24 UTC dataset versioned Preeth980/elf-compute with store total 123661 (80 files)
- 2026-12-27 01:46:29 UTC fresh: 3 puzzles changed since last look (scored_0345,scored_0726,scored_0920); fresh queue now 464
- 2026-12-27 02:46:29 UTC fresh: 3 puzzles changed since last look (scored_0497,scored_0579,scored_0621); fresh queue now 464
- 2026-12-27 02:47:24 UTC dataset versioned Preeth980/elf-compute with store total 123651 (80 files)
- 2026-12-27 04:46:38 UTC harvested elf-c04 v32 [tasks_slowcool_r21cb] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.0 CPU-h, store now 123651; arms slowcool@slowcool 0/23.0h
- 2026-12-27 04:46:39 UTC harvested elf-c05 v32 [tasks_slowcool_r21cb] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123651; arms slowcool@slowcool 0/23.6h

#### Arms at 2026-12-27 04:46:40 UTC (store 123651), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 117 | 3393.8 | 99.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7204.7 | 114.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 4 | 31.4 | 2.0 | 0.06 | 4 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 326.5 | 9.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 110 | 2936.5 | 88.0 | 0.03 | 101 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5573.4 | 96.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 04:47:46 UTC launched elf-c04 v33 [tasks_slowcool_r23fb]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-27 04:47:47 UTC launched elf-c05 v33 [tasks_slowcool_r23fb]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (101 KB)
- 2026-12-27 05:46:39 UTC harvested elf-g11 v11 [tasks_gpud2c] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123638; arms gpud2@mid_rand 1/11.0h; scored_0632 169->168 gpud2@mid_rand
- 2026-12-27 05:46:39 UTC fresh: 10 puzzles changed since last look (scored_0013,scored_0422,scored_0442,scored_0507,scored_0576,scored_0632,scored_0658,scored_0876,scored_0915,scored_0936); fresh queue now 464
- 2026-12-27 05:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123638 (80 files)

#### Arms at 2026-12-27 05:50:32 UTC (store 123638), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 117 | 3393.8 | 99.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7215.7 | 115.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 337.5 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 110 | 2936.5 | 88.0 | 0.03 | 101 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5573.4 | 96.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 05:50:34 UTC launched elf-g11 v12 [tasks_gpud2d/gpu]: 76 tasks on 76 puzzles + 0 lineages, budget 6.26 h, 0 fresh; arms {"gpud2@mid_rand": 76} (151 KB)
- 2026-12-27 06:46:31 UTC harvested elf-c01 v38 [tasks_slowcool_r22big] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.3 CPU-h, store now 123636; arms slowcool@slowcool 0/36.3h
- 2026-12-27 06:46:32 UTC harvested elf-c02 v38 [tasks_slowcool_r22big] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.9 CPU-h, store now 123636; arms slowcool@slowcool 0/35.9h
- 2026-12-27 06:46:34 UTC harvested elf-c03 v36 [tasks_slowcool_r22big] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 35.3 CPU-h, store now 123636; arms slowcool@slowcool 0/35.3h
- 2026-12-27 06:46:34 UTC fresh: 2 puzzles changed since last look (scored_0080,scored_0576); fresh queue now 464
- 2026-12-27 06:49:40 UTC dataset versioned Preeth980/elf-compute with store total 123636 (80 files)
- 2026-12-27 06:50:23 UTC launched elf-c01 v39 [tasks_slowcool_r23fc]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (91 KB)
- 2026-12-27 06:50:25 UTC launched elf-c02 v39 [tasks_slowcool_r23fc]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (91 KB)
- 2026-12-27 06:50:27 UTC launched elf-c03 v37 [tasks_slowcool_r23fc]: 3 tasks on 3 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 3} (91 KB)
- 2026-12-27 07:46:25 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:25 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:26 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:26 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:26 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:26 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:46:26 UTC fresh: 2 puzzles changed since last look (scored_0658,scored_0876); fresh queue now 464

#### Arms at 2026-12-27 07:46:26 UTC (store 123634), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 120 | 3501.3 | 99.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7323.2 | 115.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 337.5 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 113 | 3044.0 | 88.0 | 0.03 | 101 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5680.9 | 96.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 07:50:31 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:50:31 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:50:31 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:50:31 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:50:31 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:50:31 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:51:27 UTC dataset versioned Preeth980/elf-compute with store total 123634 (80 files)
- 2026-12-27 08:46:34 UTC fresh: 3 puzzles changed since last look (scored_0311,scored_0634,scored_0965); fresh queue now 465
- 2026-12-27 09:46:36 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:46:36 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:46:37 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:46:37 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:46:37 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:46:37 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123631 (80 files)
- 2026-12-27 09:52:19 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:52:19 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:52:19 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:52:19 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:52:19 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 09:52:19 UTC status elf-g11 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 10:23:33 UTC harvested elf-c01 v39 [tasks_slowcool_r23fc] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 9.6 CPU-h, store now 123630; arms slowcool@slowcool 0/9.6h
- 2026-12-27 10:23:35 UTC harvested elf-c02 v39 [tasks_slowcool_r23fc] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 9.6 CPU-h, store now 123630; arms slowcool@slowcool 0/9.6h
- 2026-12-27 10:23:37 UTC harvested elf-c03 v37 [tasks_slowcool_r23fc] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 10.8 CPU-h, store now 123628; arms slowcool@slowcool 2/10.8h; scored_0915 166->164 slowcool@slowcool
- 2026-12-27 10:23:38 UTC fresh: 2 puzzles changed since last look (scored_0293,scored_0915); fresh queue now 465

#### Arms at 2026-12-27 10:23:38 UTC (store 123628), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 123 | 3531.3 | 101.0 | 0.03 | 116 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7353.3 | 117.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 337.5 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 116 | 3074.0 | 90.0 | 0.03 | 103 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5710.9 | 98.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 10:46:25 UTC harvested elf-c04 v33 [tasks_slowcool_r23fb] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123628; arms slowcool@slowcool 0/22.4h
- 2026-12-27 11:21:57 UTC harvested elf-c05 v33 [tasks_slowcool_r23fb] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123625; arms slowcool@slowcool 0/23.6h
- 2026-12-27 11:21:57 UTC fresh: 3 puzzles changed since last look (scored_0207,scored_0836,scored_0986); fresh queue now 466
- 2026-12-27 11:22:53 UTC dataset versioned Preeth980/elf-compute with store total 123625 (80 files)
- 2026-12-27 11:23:35 UTC launched elf-c01 v40 [tasks_slowcool_r23fd]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-27 11:23:37 UTC launched elf-c02 v40 [tasks_slowcool_r23fd]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (88 KB)

#### Arms at 2026-12-27 11:46:23 UTC (store 123625), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 125 | 3577.4 | 101.0 | 0.03 | 116 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7399.3 | 117.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 337.5 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 118 | 3120.0 | 90.0 | 0.03 | 103 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5756.9 | 98.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 12:34:13 UTC harvested elf-c01 v40 [tasks_slowcool_r23fd] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123623; arms slowcool@slowcool 0/3.2h
- 2026-12-27 12:34:14 UTC harvested elf-c02 v40 [tasks_slowcool_r23fd] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123623; arms slowcool@slowcool 0/3.2h
- 2026-12-27 12:34:14 UTC fresh: 2 puzzles changed since last look (scored_0965,scored_0986); fresh queue now 466
- 2026-12-27 12:35:13 UTC dataset versioned Preeth980/elf-compute with store total 123623 (80 files)
- 2026-12-27 12:35:55 UTC launched elf-c01 v41 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 12:35:57 UTC launched elf-c02 v41 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 12:35:59 UTC launched elf-c03 v38 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 12:36:00 UTC launched elf-c04 v34 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 12:36:02 UTC launched elf-c05 v34 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)

#### Arms at 2026-12-27 12:46:29 UTC (store 123623), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 127 | 3583.8 | 101.0 | 0.03 | 116 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7405.7 | 117.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 5 | 42.4 | 3.0 | 0.07 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 337.5 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 120 | 3126.5 | 90.0 | 0.03 | 103 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5763.3 | 98.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 13:46:38 UTC harvested elf-g11 v12 [tasks_gpud2d] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.2 CPU-h, store now 123621; arms gpud2@mid_rand 0/6.2h
- 2026-12-27 13:46:38 UTC fresh: 2 puzzles changed since last look (scored_0236,scored_0239); fresh queue now 467

#### Arms at 2026-12-27 13:46:38 UTC (store 123621), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 127 | 3583.8 | 101.0 | 0.03 | 116 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7412.0 | 117.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 120 | 3126.5 | 90.0 | 0.03 | 103 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5763.3 | 98.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 13:47:35 UTC dataset versioned Preeth980/elf-compute with store total 123621 (80 files)
- 2026-12-27 14:46:39 UTC harvested elf-c02 v41 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123619; arms slowcool@slowcool 0/6.4h
- 2026-12-27 14:46:41 UTC harvested elf-c03 v38 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123619; arms slowcool@slowcool 0/6.4h
- 2026-12-27 14:46:42 UTC harvested elf-c04 v34 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123619; arms slowcool@slowcool 0/6.4h
- 2026-12-27 14:46:44 UTC harvested elf-c05 v34 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123619; arms slowcool@slowcool 0/6.4h
- 2026-12-27 14:46:44 UTC fresh: 1 puzzles changed since last look (scored_0318); fresh queue now 467

#### Arms at 2026-12-27 14:46:44 UTC (store 123619), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 131 | 3609.4 | 101.0 | 0.03 | 116 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7437.6 | 117.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 124 | 3152.1 | 90.0 | 0.03 | 103 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5788.9 | 98.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 14:46:48 UTC launched elf-c02 v42 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 14:46:49 UTC launched elf-c03 v39 [tasks_slowcool_r24tm]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (86 KB)
- 2026-12-27 15:20:28 UTC harvested elf-c01 v41 [tasks_slowcool_r24tm] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123618; arms slowcool@slowcool 1/7.0h; scored_0666 134->133 slowcool@slowcool
- 2026-12-27 15:20:29 UTC fresh: 1 puzzles changed since last look (scored_0666); fresh queue now 467
- 2026-12-27 15:21:27 UTC dataset versioned Preeth980/elf-compute with store total 123618 (80 files)
- 2026-12-27 15:22:11 UTC launched elf-c01 v42 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 15:22:13 UTC launched elf-c04 v35 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 15:22:15 UTC launched elf-c05 v35 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-27 15:46:34 UTC harvested elf-c03 v39 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123618; arms slowcool@slowcool 0/3.2h
- 2026-12-27 16:20:40 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:20:40 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:20:40 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:20:40 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:20:40 UTC fresh: 6 puzzles changed since last look (scored_0318,scored_0335,scored_0386,scored_0571,scored_0670,scored_0849); fresh queue now 467

#### Arms at 2026-12-27 16:20:40 UTC (store 123580), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 133 | 3619.6 | 102.0 | 0.03 | 117 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7447.8 | 118.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 126 | 3162.3 | 91.0 | 0.03 | 104 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5799.2 | 99.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 16:20:43 UTC launched elf-c03 v40 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 16:46:29 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:46:29 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:46:30 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:46:30 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:46:30 UTC status elf-c05 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:47:26 UTC dataset versioned Preeth980/elf-compute with store total 123580 (80 files)
- 2026-12-27 16:52:15 UTC harvested elf-c02 v42 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123580; arms slowcool@slowcool 0/6.4h
- 2026-12-27 16:52:18 UTC launched elf-c02 v43 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 17:46:28 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 17:46:28 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 17:46:28 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}

#### Arms at 2026-12-27 17:46:29 UTC (store 123580), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 134 | 3626.0 | 102.0 | 0.03 | 117 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7454.2 | 118.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 127 | 3168.7 | 91.0 | 0.03 | 104 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5805.6 | 99.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 18:46:36 UTC harvested elf-c01 v42 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123578; arms slowcool@slowcool 0/7.0h
- 2026-12-27 18:46:38 UTC harvested elf-c03 v40 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123578; arms slowcool@slowcool 0/6.4h
- 2026-12-27 18:46:40 UTC harvested elf-c04 v35 [tasks_slowcool_r24tm] (complete): kernel gain 5, merged gain 5 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123573; arms slowcool@slowcool 5/7.6h; scored_0345 182->177 slowcool@slowcool
- 2026-12-27 18:46:41 UTC harvested elf-c05 v35 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123573; arms slowcool@slowcool 0/6.4h
- 2026-12-27 18:46:41 UTC fresh: 2 puzzles changed since last look (scored_0345,scored_0530); fresh queue now 467

#### Arms at 2026-12-27 18:46:41 UTC (store 123573), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 138 | 3653.4 | 107.0 | 0.03 | 122 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7481.6 | 123.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 131 | 3196.1 | 96.0 | 0.03 | 109 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5833.0 | 104.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 18:47:39 UTC dataset versioned Preeth980/elf-compute with store total 123573 (80 files)
- 2026-12-27 18:50:54 UTC launched elf-c01 v43 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 18:50:56 UTC launched elf-c03 v41 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 18:50:58 UTC launched elf-c04 v36 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 18:50:59 UTC launched elf-c05 v36 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 19:46:35 UTC harvested elf-c02 v43 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123569; arms slowcool@slowcool 0/7.6h
- 2026-12-27 19:46:35 UTC fresh: 3 puzzles changed since last look (scored_0229,scored_0293,scored_0530); fresh queue now 467

#### Arms at 2026-12-27 19:47:21 UTC (store 123569), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 139 | 3661.0 | 107.0 | 0.03 | 122 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7489.2 | 123.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 132 | 3203.7 | 96.0 | 0.03 | 109 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5840.6 | 104.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 19:47:24 UTC launched elf-c02 v44 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 20:46:32 UTC harvested elf-c01 v43 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123569; arms slowcool@slowcool 0/6.4h
- 2026-12-27 20:46:33 UTC harvested elf-c04 v36 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123569; arms slowcool@slowcool 0/6.4h
- 2026-12-27 20:46:35 UTC harvested elf-c05 v36 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123569; arms slowcool@slowcool 0/6.4h
- 2026-12-27 20:47:33 UTC dataset versioned Preeth980/elf-compute with store total 123569 (80 files)

#### Arms at 2026-12-27 20:49:04 UTC (store 123569), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 142 | 3680.3 | 107.0 | 0.03 | 122 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7508.4 | 123.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 135 | 3222.9 | 96.0 | 0.03 | 109 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5859.8 | 104.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 20:49:06 UTC launched elf-c01 v44 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 21:46:40 UTC harvested elf-c03 v41 [tasks_slowcool_r24tm] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123567; arms slowcool@slowcool 1/7.0h; scored_0442 157->156 slowcool@slowcool
- 2026-12-27 21:46:40 UTC fresh: 2 puzzles changed since last look (scored_0037,scored_0442); fresh queue now 467
- 2026-12-27 21:49:12 UTC dataset versioned Preeth980/elf-compute with store total 123567 (80 files)
- 2026-12-27 21:49:54 UTC launched elf-c03 v42 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 22:21:05 UTC harvested elf-c02 v44 [tasks_slowcool_r24tm] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123564; arms slowcool@slowcool 2/7.0h; scored_0530 143->141 slowcool@slowcool
- 2026-12-27 22:21:05 UTC fresh: 2 puzzles changed since last look (scored_0318,scored_0530); fresh queue now 467

#### Arms at 2026-12-27 22:21:05 UTC (store 123564), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 144 | 3694.3 | 110.0 | 0.03 | 125 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7522.4 | 126.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 137 | 3236.9 | 99.0 | 0.03 | 112 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5873.8 | 107.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 22:21:08 UTC launched elf-c02 v45 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 22:21:10 UTC launched elf-c04 v37 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 22:22:28 UTC launched elf-c05 v37 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 22:46:29 UTC harvested elf-c01 v44 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123564; arms slowcool@slowcool 0/6.4h
- 2026-12-27 22:47:20 UTC launched elf-c01 v45 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 23:46:34 UTC harvested elf-c03 v42 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123564; arms slowcool@slowcool 0/6.4h

#### Arms at 2026-12-27 23:46:34 UTC (store 123564), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 146 | 3707.1 | 110.0 | 0.03 | 125 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7535.3 | 126.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 139 | 3249.8 | 99.0 | 0.03 | 112 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5886.6 | 107.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-27 23:47:30 UTC dataset versioned Preeth980/elf-compute with store total 123564 (80 files)
- 2026-12-28 00:46:39 UTC harvested elf-c02 v45 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123564; arms slowcool@slowcool 0/7.0h
- 2026-12-28 00:46:40 UTC harvested elf-c04 v37 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123564; arms slowcool@slowcool 0/7.6h
- 2026-12-28 00:46:41 UTC harvested elf-c05 v37 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123564; arms slowcool@slowcool 0/6.4h

#### Arms at 2026-12-28 00:46:41 UTC (store 123564), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 149 | 3728.2 | 110.0 | 0.03 | 125 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7556.3 | 126.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 142 | 3270.8 | 99.0 | 0.03 | 112 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5907.7 | 107.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 01:00:46 UTC launched elf-c02 v46 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 01:00:48 UTC launched elf-c03 v43 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 01:00:50 UTC launched elf-c04 v38 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 01:46:38 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 01:46:39 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 02:46:25 UTC harvested elf-c01 v45 [tasks_slowcool_r24tm] (complete): kernel gain 2, merged gain 2 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123561; arms slowcool@slowcool 2/7.0h; scored_0876 181->179 slowcool@slowcool
- 2026-12-28 02:46:26 UTC harvested elf-c03 v43 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123561; arms slowcool@slowcool 0/6.4h
- 2026-12-28 02:46:27 UTC harvested elf-c04 v38 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123561; arms slowcool@slowcool 0/6.4h
- 2026-12-28 02:46:28 UTC fresh: 2 puzzles changed since last look (scored_0382,scored_0876); fresh queue now 467

#### Arms at 2026-12-28 02:46:28 UTC (store 123561), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 152 | 3748.0 | 112.0 | 0.03 | 127 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7576.1 | 128.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 145 | 3290.6 | 101.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5927.5 | 109.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 02:47:24 UTC dataset versioned Preeth980/elf-compute with store total 123561 (80 files)
- 2026-12-28 02:48:08 UTC launched elf-c01 v46 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 02:48:09 UTC launched elf-c03 v44 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 02:48:11 UTC launched elf-c04 v39 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 03:46:36 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 03:46:37 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 04:46:40 UTC harvested elf-c01 v46 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123561; arms slowcool@slowcool 0/6.4h
- 2026-12-28 04:46:41 UTC harvested elf-c02 v46 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123561; arms slowcool@slowcool 0/7.0h
- 2026-12-28 04:46:42 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}

#### Arms at 2026-12-28 04:46:42 UTC (store 123561), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 154 | 3761.4 | 112.0 | 0.03 | 127 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7589.5 | 128.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 147 | 3304.0 | 101.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5940.9 | 109.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 04:46:42 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 05:46:29 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 05:46:29 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 05:46:30 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 06:46:41 UTC harvested elf-c03 v44 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123560; arms slowcool@slowcool 0/7.6h
- 2026-12-28 06:46:42 UTC harvested elf-c04 v39 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123560; arms slowcool@slowcool 0/6.4h
- 2026-12-28 06:46:42 UTC fresh: 1 puzzles changed since last look (scored_0382); fresh queue now 467

#### Arms at 2026-12-28 06:46:42 UTC (store 123560), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 156 | 3775.4 | 112.0 | 0.03 | 127 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7603.5 | 128.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 149 | 3318.0 | 101.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5954.9 | 109.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 06:47:38 UTC dataset versioned Preeth980/elf-compute with store total 123560 (80 files)
- 2026-12-28 06:48:21 UTC launched elf-c01 v47 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 06:48:22 UTC launched elf-c02 v47 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (91 KB)
- 2026-12-28 06:48:24 UTC launched elf-c03 v45 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (91 KB)
- 2026-12-28 06:48:26 UTC launched elf-c04 v40 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 07:46:52 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 08:46:30 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 08:46:31 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 09:46:38 UTC harvested elf-c01 v47 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 8.2 CPU-h, store now 123557; arms slowcool@slowcool 0/8.2h
- 2026-12-28 09:46:39 UTC harvested elf-c02 v47 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 8.2 CPU-h, store now 123557; arms slowcool@slowcool 0/8.2h
- 2026-12-28 09:46:41 UTC harvested elf-c03 v45 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123557; arms slowcool@slowcool 0/6.4h
- 2026-12-28 09:46:42 UTC harvested elf-c04 v40 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123557; arms slowcool@slowcool 0/7.0h
- 2026-12-28 09:46:42 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 467

#### Arms at 2026-12-28 09:46:42 UTC (store 123557), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 160 | 3805.2 | 112.0 | 0.03 | 127 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7633.4 | 128.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 153 | 3347.9 | 101.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 5984.7 | 109.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 09:47:40 UTC dataset versioned Preeth980/elf-compute with store total 123557 (80 files)
- 2026-12-28 09:48:22 UTC launched elf-c01 v48 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 09:48:24 UTC launched elf-c02 v48 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 09:48:26 UTC launched elf-c03 v46 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 09:48:27 UTC launched elf-c04 v41 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 11:46:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:46:37 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:46:38 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 12:46:31 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:46:31 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:46:31 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:46:31 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:46:31 UTC fresh: 1 puzzles changed since last look (scored_0293); fresh queue now 467
- 2026-12-28 12:47:29 UTC dataset versioned Preeth980/elf-compute with store total 123556 (80 files)
- 2026-12-28 13:46:38 UTC status elf-c01 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:46:38 UTC status elf-c02 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:46:38 UTC status elf-c03 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:46:38 UTC status elf-c04 failed: GET /kernels/status?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:29 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:29 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:30 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:30 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:30 UTC fresh: 1 puzzles changed since last look (scored_0876); fresh queue now 467
- 2026-12-28 14:46:30 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 14:46:31 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 15:46:40 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 15:46:40 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 15:46:40 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 15:46:41 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 15:46:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 15:46:42 UTC account session count failed (GET /kernels/list?user=Preeth980&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 16:46:34 UTC harvested elf-c01 v48 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 8.3 CPU-h, store now 123555; arms slowcool@slowcool 0/8.3h
- 2026-12-28 16:46:36 UTC harvested elf-c02 v48 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123555; arms slowcool@slowcool 0/6.4h
- 2026-12-28 16:46:38 UTC harvested elf-c03 v46 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.5 CPU-h, store now 123555; arms slowcool@slowcool 0/6.5h
- 2026-12-28 16:46:39 UTC harvested elf-c04 v41 [tasks_slowcool_r24tm] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 8.8 CPU-h, store now 123555; arms slowcool@slowcool 0/8.8h

#### Arms at 2026-12-28 16:46:40 UTC (store 123555), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 164 | 3835.2 | 112.0 | 0.03 | 127 | 0 |
| tw_anneal | big_rand | 31 | 606.1 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 17 | 40.3 | 1.0 | 0.02 | 1 | 0 |
| tw_anneal | conv_pure | 35 | 70.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 28 | 66.1 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 58 | 970.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 17 | 46.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 35 | 76.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 6 | 0.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 31 | 71.1 | 0.0 | 0.00 | 0 | 41 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_mul | 15 | 68.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 28 | 68.9 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 11 | 60.0 | 2.0 | 0.03 | 2 | 0 |
| tw_rex | lin | 29 | 234.2 | 3.0 | 0.01 | 4 | 75 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spare | conv_mul | 17 | 60.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 33 | 72.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 4 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 30 | 84.5 | 0.0 | 0.00 | 0 | 6 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 7663.4 | 128.0 | 0.02 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 6 | 48.6 | 3.0 | 0.06 | 5 | 0 |
| slowcool | slowcool | 3 | 108.2 | 6.0 | 0.06 | 7 | 0 |
| tw_anneal | big_rand | 6 | 80.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | lin | 1 | 2.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | mid_rand | 5 | 42.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_mul | 2 | 2.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 2 | 1.7 | 0.0 | 0.00 | 0 | 1 |
| tw_rex | conv_mul | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 3 | 5.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 4.2 | 1.0 | 0.24 | 1 | 2 |
| tw_spare | conv_mul | 2 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 3.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 2 | 2.0 | 0.0 | 0.00 | 0 | 1 |
| all | all | | 343.7 | 10.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| slowcool | slowcool | 157 | 3377.9 | 101.0 | 0.03 | 114 | 0 |
| tw_anneal | big_rand | 25 | 525.4 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal | conv_mul | 16 | 35.8 | 1.0 | 0.03 | 1 | 0 |
| tw_anneal | conv_pure | 32 | 68.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | hot_rand | 12 | 384.5 | 0.0 | 0.00 | 3 | 0 |
| tw_anneal | lin | 27 | 63.3 | 0.0 | 0.00 | 1 | 19 |
| tw_anneal | mid_rand | 53 | 928.0 | 2.0 | 0.00 | 2 | 0 |
| tw_anneal_s | conv_mul | 15 | 43.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 32 | 72.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | fresh | 3 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 29 | 69.4 | 0.0 | 0.00 | 0 | 40 |
| tw_rex | conv_mul | 14 | 66.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 26 | 62.4 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 22 | 115.9 | 2.0 | 0.02 | 2 | 37 |
| tw_spare | conv_mul | 15 | 49.1 | 1.0 | 0.02 | 1 | 0 |
| tw_spare | conv_pure | 31 | 65.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 3 | 0.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 28 | 82.5 | 0.0 | 0.00 | 0 | 5 |
| all | all | | 6014.8 | 109.0 | 0.02 | | |

Site tpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 3 | 89.2 | 0.0 | 0.00 | 1 | 0 |
| slowcool | slowcool | 4 | 349.2 | 5.0 | 0.01 | 6 | 0 |
| tw_live | big_rand | 3 | 190.9 | 0.0 | 0.00 | 1 | 0 |
| tw_live | build | 1 | 0.4 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv_pure | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| tw_live | fresh | 4 | 65.2 | 1.0 | 0.02 | 1 | 0 |
| tw_live | lin | 4 | 122.8 | 1.0 | 0.01 | 2 | 46 |
| tw_live | mid_rand | 4 | 184.3 | 0.0 | 0.00 | 1 | 0 |
| tw_live | mul | 1 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 83 |
| tw_live | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 41 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 2.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 4 | 51.5 | 2.0 | 0.04 | 2 | 0 |
| tw_rex | lin | 4 | 114.0 | 0.0 | 0.00 | 1 | 36 |
| tw_rex | mul | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 31 |
| tw_spareL | conv_pure | 1 | 1.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 4 | 30.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | lin | 3 | 46.0 | 0.0 | 0.00 | 0 | 2 |
| tw_spareL | mul | 1 | 2.3 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1304.9 | 9.0 | 0.01 | | |

- 2026-12-28 16:47:39 UTC dataset versioned Preeth980/elf-compute with store total 123555 (80 files)
- 2026-12-28 16:48:22 UTC launched elf-c01 v49 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 16:48:24 UTC launched elf-c02 v49 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 16:48:26 UTC launched elf-c03 v47 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 16:48:27 UTC launched elf-c04 v42 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 17:21:23 UTC fresh: 3 puzzles changed since last look (scored_0062,scored_0885,scored_0900); fresh queue now 467
- 2026-12-28 17:21:28 UTC launched elf-c05 v38 [tasks_slowcool_r24tm]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 18:46:32 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 18:46:32 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 18:46:32 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 18:46:33 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:43 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:44 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:44 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:44 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:44 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:46:45 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:37 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:38 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:38 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:38 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:38 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:46:39 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:36 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:37 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:37 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:37 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:37 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:46:37 UTC fresh: 1 puzzles changed since last look (scored_0468); fresh queue now 467
- 2026-12-28 21:46:38 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:26 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:26 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:27 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:27 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:27 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:46:27 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:39 UTC output download elf-c01 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:40 UTC output download elf-c02 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:40 UTC output download elf-c03 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:40 UTC output download elf-c04 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:40 UTC output download elf-c05 failed: GET /kernels/output?userName=Preeth980&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:46:41 UTC dataset update failed: GET /datasets/status/Preeth980/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
