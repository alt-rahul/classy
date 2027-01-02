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
- 2026-12-07 23:59:13 UTC fleet code changed, re-exec
- 2026-12-07 23:59:13 UTC fleet loop started (pid 7788)
- 2026-12-07 23:59:58 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125040 (58 files)
- 2026-12-08 00:10:08 UTC fresh: 2 puzzles changed since last look (scored_0062,scored_0621); fresh queue now 29
- 2026-12-08 00:15:18 UTC account batch CPU sessions 5/5 in use (elf-c01,elf-c02,elf-c03,elf-c04,w13-dreams-window-both); our slots 4/5; waiting
- 2026-12-08 00:30:29 UTC fleet code changed, re-exec
- 2026-12-08 00:30:29 UTC fleet loop started (pid 7788)
- 2026-12-08 00:30:32 UTC harvested elf-c03 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 16.0 CPU-h, store now 125038; arms tw_anneal@big_rand 0/16.0h

#### Arms at 2026-12-08 00:30:32 UTC (store 125038), all sites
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
| tw_anneal | big_rand | 1 | 16.0 | 0.0 | 0.00 | 0 | 0 |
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
| all | all | | 789.6 | 51.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 1 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 3 | 71.8 | 5.0 | 0.07 | 5 | 139 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 1 | 1.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 3 | 6.2 | 0.0 | 0.00 | 0 | 25 |
| all | all | | 139.8 | 7.0 | 0.05 | | |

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

- 2026-12-08 00:30:39 UTC launched elf-c03 v4 [tasks]: 12 tasks on 12 puzzles + 0 lineages, budget 4.00 h, 0 fresh; arms {"tw_anneal@big_rand": 12} (69 KB)
- 2026-12-08 00:35:48 UTC launched elf-c05 v3 [tasks]: 12 tasks on 12 puzzles + 0 lineages, budget 4.00 h, 0 fresh; arms {"tw_anneal@big_rand": 12} (68 KB)
- 2026-12-08 00:40:51 UTC harvested elf-c01 v8 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 83 updated (+3), 44.0 CPU-h, store now 125038; arms tw_anneal@conv_pure 0/7.5h, tw_anneal_s@conv_mul 0/4.0h, tw_anneal_s@conv_pure 0/5.5h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/3.6h, tw_rex@conv_mul 0/5.5h, tw_rex@conv_pure 0/6.0h, tw_rex@lin 0/4.0h, tw_spare@conv_pure 0/6.7h, tw_spare@fresh 0/0.2h, tw_spare@lin 0/1.0h
- 2026-12-08 00:40:54 UTC harvested elf-c02 v5 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 44 updated (+13), 44.0 CPU-h, store now 125037; arms tw_anneal@conv_pure 0/6.0h, tw_anneal_s@conv_pure 1/3.0h, tw_anneal_s@lin 0/8.4h, tw_rex@conv_pure 0/4.8h, tw_rex@lin 0/10.5h, tw_spare@conv_pure 0/11.3h; scored_0758 97->96 tw_anneal_s@conv_pure
- 2026-12-08 00:40:54 UTC fresh: 1 puzzles changed since last look (scored_0758); fresh queue now 30
- 2026-12-08 00:41:02 UTC launched elf-c01 v9 [tasks]: 337 tasks on 209 puzzles + 127 lineages, budget 11.00 h, 1 fresh; arms {"tw_anneal@big_rand": 32, "tw_anneal@conv_mul": 4, "tw_anneal@conv_pure": 5, "tw_anneal@lin": 14, "tw_anneal_s@conv_mul": 30, "tw_anneal_s@conv_pure": 116, "tw_anneal_s@fresh": 1, "tw_anneal_s@lin": 55, "tw_rex@conv_mul": 9, "tw_rex@conv_pure": 5, "tw_rex@fresh": 1, "tw_rex@lin": 8, "tw_spare@conv_mul": 5, "tw_spare@conv_pure": 2, "tw_spare@lin": 50} (226 KB)
- 2026-12-08 00:41:04 UTC launched elf-c02 v6 [tasks]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"tw_anneal@big_rand": 7} (62 KB)
- 2026-12-08 01:01:55 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125037 (58 files)
- 2026-12-08 01:11:58 UTC fresh: 2 puzzles changed since last look (scored_0026,scored_0885); fresh queue now 29
- 2026-12-08 01:22:03 UTC harvested elf-c04 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 17 updated (+1), 15.9 CPU-h, store now 125034; arms tw_anneal@big_rand 0/6.0h, tw_anneal@conv_pure 0/1.3h, tw_anneal@lin 0/0.3h, tw_anneal_s@conv_mul 0/0.4h, tw_anneal_s@conv_pure 0/0.1h, tw_anneal_s@lin 0/0.3h, tw_rex@conv_mul 0/1.0h, tw_rex@conv_pure 0/2.0h, tw_rex@lin 0/2.8h, tw_spare@conv_pure 0/1.0h, tw_spare@lin 0/0.9h
- 2026-12-08 01:22:13 UTC launched elf-c04 v4 [tasks]: 41 tasks on 19 puzzles + 22 lineages, budget 4.00 h, 0 fresh; arms {"tw_anneal@big_rand": 6, "tw_anneal@lin": 4, "tw_anneal_s@conv_mul": 5, "tw_anneal_s@conv_pure": 7, "tw_anneal_s@lin": 14, "tw_spare@conv_mul": 1, "tw_spare@lin": 4} (78 KB)

#### Arms at 2026-12-08 01:32:16 UTC (store 125034), all sites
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
| tw_anneal | big_rand | 2 | 22.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 4 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 5 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 7 | 73.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 2 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 9.5 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.7 | 0.0 | 0.00 | 0 | 13 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | lin | 1 | 184.0 | 1.0 | 0.01 | 1 | 664 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.6 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 18.8 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 5 | 19.9 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 8.3 | 0.0 | 0.00 | 0 | 28 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 893.5 | 52.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 2 | 22.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 14.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 4 | 72.0 | 5.0 | 0.07 | 5 | 139 |
| tw_anneal_s | conv_mul | 2 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 8.5 | 1.0 | 0.12 | 1 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 3 | 12.2 | 0.0 | 0.00 | 0 | 13 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 3 | 12.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 17.3 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 3 | 19.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 5 | 8.2 | 0.0 | 0.00 | 0 | 26 |
| all | all | | 243.6 | 8.0 | 0.03 | | |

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

- 2026-12-08 01:42:39 UTC fleet loop started (pid 198)
- 2026-12-08 01:47:45 UTC fleet code changed, re-exec
- 2026-12-08 01:47:45 UTC fleet loop started (pid 198)
- 2026-12-08 01:47:46 UTC fresh: 1 puzzles changed since last look (scored_0885); fresh queue now 29
- 2026-12-08 02:03:33 UTC dataset versioned ograhulrajkumar/elf-compute with store total 125033 (58 files)
- 2026-12-08 02:53:43 UTC fleet code changed, re-exec
- 2026-12-08 02:53:43 UTC fleet loop started (pid 198)
- 2026-12-08 03:28:51 UTC fleet code changed, re-exec
- 2026-12-08 03:28:51 UTC fleet loop started (pid 198)
- 2026-12-08 03:48:57 UTC fresh: 3 puzzles changed since last look (scored_0154,scored_0231,scored_0849); fresh queue now 32
- 2026-12-08 04:34:08 UTC harvested elf-c03 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.9 CPU-h, store now 125030; arms tw_anneal@big_rand 0/15.9h

#### Arms at 2026-12-08 04:34:08 UTC (store 125030), all sites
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
| tw_anneal | big_rand | 3 | 37.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 4 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 5 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 7 | 73.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 2 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 9.5 | 1.0 | 0.11 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.7 | 0.0 | 0.00 | 0 | 13 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | lin | 1 | 184.0 | 1.0 | 0.01 | 1 | 664 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.6 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 18.8 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 5 | 19.9 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 8.3 | 0.0 | 0.00 | 0 | 28 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 909.4 | 52.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 3 | 37.9 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 14.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 4 | 72.0 | 5.0 | 0.07 | 5 | 139 |
| tw_anneal_s | conv_mul | 2 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 3 | 8.5 | 1.0 | 0.12 | 1 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 3 | 12.2 | 0.0 | 0.00 | 0 | 13 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 3 | 12.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 17.3 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 2 | 6.3 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 3 | 19.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 5 | 8.2 | 0.0 | 0.00 | 0 | 26 |
| all | all | | 259.6 | 8.0 | 0.03 | | |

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

- 2026-12-08 04:39:11 UTC harvested elf-c05 v3 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 15.9 CPU-h, store now 125030; arms tw_anneal@big_rand 0/15.9h
- 2026-12-08 04:49:13 UTC fresh: 3 puzzles changed since last look (scored_0344,scored_0411,scored_0935); fresh queue now 34
- 2026-12-08 05:17:33 UTC fleet loop started (pid 297)
- 2026-12-08 06:18:05 UTC harvested elf-c04 v4 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 18 updated (+2), 15.9 CPU-h, store now 125026; arms tw_anneal@big_rand 0/8.7h, tw_anneal@lin 0/2.3h, tw_anneal_s@conv_mul 0/0.8h, tw_anneal_s@conv_pure 0/1.1h, tw_anneal_s@lin 0/1.5h, tw_spare@conv_mul 0/0.4h, tw_spare@lin 0/1.4h

#### Arms at 2026-12-08 06:18:05 UTC (store 125026), all sites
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
| tw_anneal | big_rand | 5 | 62.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 4 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 5 | 15.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 3 | 5.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 6 | 10.6 | 1.0 | 0.09 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 6 | 16.2 | 0.0 | 0.00 | 0 | 14 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | lin | 1 | 184.0 | 1.0 | 0.01 | 1 | 664 |
| tw_live | mul | 1 | 13.5 | 3.0 | 0.22 | 3 | 0 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 14.6 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 18.8 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 5 | 8.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 5 | 19.9 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 9.7 | 0.0 | 0.00 | 0 | 28 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 1 | 61.3 | 7.0 | 0.11 | 7 | 44 |
| all | all | | 941.3 | 52.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 5 | 62.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 2 | 7.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 3 | 14.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 3 | 5.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 4 | 9.6 | 1.0 | 0.10 | 1 | 0 |
| tw_anneal_s | fresh | 1 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 4 | 13.7 | 0.0 | 0.00 | 0 | 14 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 2 | 6.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 3 | 12.8 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 3 | 17.3 | 0.0 | 0.00 | 0 | 3 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 3 | 6.7 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 3 | 19.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 6 | 9.5 | 0.0 | 0.00 | 0 | 26 |
| all | all | | 291.5 | 8.0 | 0.03 | | |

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

- 2026-12-08 08:17:30 UTC fresh: 1 puzzles changed since last look (scored_0170); fresh queue now 35
- 2026-12-08 09:17:37 UTC elf-t01 is 12.8 h past push and still queued
- 2026-12-08 09:17:37 UTC fresh: 3 puzzles changed since last look (scored_0318,scored_0411,scored_0422); fresh queue now 37
- 2026-12-08 10:17:28 UTC fresh: 1 puzzles changed since last look (scored_0412); fresh queue now 38
- 2026-12-08 11:17:46 UTC fresh: 1 puzzles changed since last look (scored_0688); fresh queue now 38
- 2026-12-08 12:17:51 UTC harvested elf-c01 v9 [tasks] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 51 updated (+7), 43.9 CPU-h, store now 125011; arms tw_anneal@big_rand 1/16.5h, tw_anneal@conv_mul 0/0.9h, tw_anneal@conv_pure 0/1.3h, tw_anneal_s@conv_mul 0/1.5h, tw_anneal_s@conv_pure 0/5.8h, tw_anneal_s@fresh 0/0.1h, tw_anneal_s@lin 0/1.2h, tw_rex@conv_mul 0/4.5h, tw_rex@conv_pure 0/2.5h, tw_rex@fresh 0/0.5h, tw_rex@lin 0/3.5h, tw_spare@conv_mul 0/0.8h, tw_spare@conv_pure 0/0.3h, tw_spare@lin 0/4.6h; scored_0552 208->207 tw_anneal@big_rand
- 2026-12-08 12:17:53 UTC harvested elf-c02 v6 [tasks] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 44.0 CPU-h, store now 125011; arms tw_anneal@big_rand 0/44.0h
- 2026-12-08 12:17:53 UTC elf-t01 v3 ended with status cancelAcknowledged: 
- 2026-12-08 12:17:54 UTC   elf-t01: 27 new lineages from fresh builds added to the pool (now 3633)
- 2026-12-08 12:17:55 UTC harvested elf-t01 v3 [tasks_tpu] (cancelAcknowledged): kernel gain 3, merged gain 3 on 2 puzzles (0 rejected), lineages 313 updated (+229), 232.8 CPU-h, store now 125008; arms build_tw@build 0/24.6h, tw_live@big_rand 1/67.8h, tw_live@conv_pure 0/11.7h, tw_live@lin 0/28.7h, tw_live@mul 0/7.0h, tw_live@replay_180 0/10.0h, tw_live@replay_3600 2/10.0h, tw_live@replay_600 0/10.0h, tw_rex@conv_pure 0/7.0h, tw_rex@lin 0/22.0h, tw_rex@mul 0/4.0h, tw_rex@replay_3600 0/10.0h, tw_spareL@conv_pure 0/4.5h, tw_spareL@lin 0/12.5h, tw_spareL@mul 0/3.0h; scored_0740 117->115 tw_live@replay_3600, scored_0087 232->231 tw_live@big_rand
- 2026-12-08 12:17:55 UTC fresh: 11 puzzles changed since last look (scored_0013,scored_0087,scored_0139,scored_0232,scored_0248,scored_0526,scored_0552,scored_0708,scored_0740,scored_0765,scored_0877); fresh queue now 49

#### Arms at 2026-12-08 12:17:55 UTC (store 125008), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1262.0 | 56.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 379.4 | 9.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-08 13:17:39 UTC fresh: 4 puzzles changed since last look (scored_0062,scored_0489,scored_0737,scored_0891); fresh queue now 52
- 2026-12-08 14:17:31 UTC fresh: 5 puzzles changed since last look (scored_0010,scored_0048,scored_0122,scored_0135,scored_0422); fresh queue now 56
- 2026-12-08 15:17:44 UTC fresh: 5 puzzles changed since last look (scored_0352,scored_0357,scored_0626,scored_0649,scored_0885); fresh queue now 60
- 2026-12-08 16:17:28 UTC fresh: 2 puzzles changed since last look (scored_0157,scored_0164); fresh queue now 62
- 2026-12-08 17:17:46 UTC fresh: 5 puzzles changed since last look (scored_0322,scored_0334,scored_0507,scored_0540,scored_0847); fresh queue now 66
- 2026-12-08 18:17:48 UTC fresh: 13 puzzles changed since last look (scored_0013,scored_0115,scored_0139,scored_0140,scored_0248,scored_0313,scored_0317,scored_0460,scored_0507,scored_0634,scored_0678,scored_0739...); fresh queue now 75
- 2026-12-08 19:17:38 UTC fresh: 6 puzzles changed since last look (scored_0013,scored_0232,scored_0460,scored_0748,scored_0829,scored_0969); fresh queue now 77
- 2026-12-08 20:17:37 UTC fresh: 4 puzzles changed since last look (scored_0281,scored_0290,scored_0380,scored_0689); fresh queue now 80
- 2026-12-08 21:17:41 UTC fresh: 3 puzzles changed since last look (scored_0838,scored_0900,scored_0935); fresh queue now 81
- 2026-12-08 22:17:37 UTC fresh: 1 puzzles changed since last look (scored_0832); fresh queue now 82
- 2026-12-08 23:17:37 UTC fresh: 3 puzzles changed since last look (scored_0023,scored_0297,scored_0832); fresh queue now 84
- 2026-12-09 00:17:35 UTC fresh: 2 puzzles changed since last look (scored_0248,scored_0407); fresh queue now 85
- 2026-12-09 01:17:43 UTC fresh: 3 puzzles changed since last look (scored_0023,scored_0363,scored_0412); fresh queue now 86
- 2026-12-09 02:17:50 UTC fresh: 2 puzzles changed since last look (scored_0726,scored_0836); fresh queue now 88
- 2026-12-09 03:17:32 UTC fresh: 2 puzzles changed since last look (scored_0734,scored_0797); fresh queue now 90
- 2026-12-09 04:17:37 UTC fresh: 2 puzzles changed since last look (scored_0234,scored_0526); fresh queue now 91
- 2026-12-13 18:16:32 UTC fresh: 3 puzzles changed since last look (scored_0048,scored_0666,scored_0712); fresh queue now 93
- 2026-12-13 18:22:08 UTC fresh: 252 puzzles changed since last look (scored_0001,scored_0002,scored_0004,scored_0010,scored_0020,scored_0028,scored_0030,scored_0033,scored_0034,scored_0037,scored_0043,scored_0054...); fresh queue now 311
- 2026-12-13 19:17:29 UTC fresh: 3 puzzles changed since last look (scored_0078,scored_0740,scored_0758); fresh queue now 313
- 2026-12-13 20:17:48 UTC fresh: 1 puzzles changed since last look (scored_0139); fresh queue now 313
- 2026-12-13 22:18:15 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124474 (61 files)
- 2026-12-13 23:17:41 UTC fresh: 2 puzzles changed since last look (scored_0633,scored_0747); fresh queue now 313
- 2026-12-14 00:17:30 UTC fresh: 1 puzzles changed since last look (scored_0689); fresh queue now 313
- 2026-12-14 01:17:46 UTC fresh: 2 puzzles changed since last look (scored_0294,scored_0606); fresh queue now 314
- 2026-12-14 02:17:35 UTC fresh: 4 puzzles changed since last look (scored_0120,scored_0268,scored_0638,scored_0774); fresh queue now 315
- 2026-12-14 03:17:30 UTC fresh: 1 puzzles changed since last look (scored_0415); fresh queue now 315
- 2026-12-14 04:18:12 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124464 (61 files)
- 2026-12-14 05:17:40 UTC fresh: 2 puzzles changed since last look (scored_0139,scored_0415); fresh queue now 315
- 2026-12-14 06:17:35 UTC fresh: 1 puzzles changed since last look (scored_0319); fresh queue now 315
- 2026-12-14 08:17:33 UTC fresh: 2 puzzles changed since last look (scored_0319,scored_0864); fresh queue now 316
- 2026-12-14 09:17:40 UTC fresh: 1 puzzles changed since last look (scored_0857); fresh queue now 316
- 2026-12-14 14:17:40 UTC fresh: 1 puzzles changed since last look (scored_0744); fresh queue now 316
- 2026-12-14 17:17:37 UTC fresh: 1 puzzles changed since last look (scored_0096); fresh queue now 316
- 2026-12-14 18:17:42 UTC fresh: 1 puzzles changed since last look (scored_0502); fresh queue now 317
- 2026-12-14 19:17:48 UTC fresh: 1 puzzles changed since last look (scored_0408); fresh queue now 317
- 2026-12-14 23:17:30 UTC fresh: 1 puzzles changed since last look (scored_0344); fresh queue now 317
- 2026-12-15 04:17:33 UTC fresh: 1 puzzles changed since last look (scored_0977); fresh queue now 318
- 2026-12-15 05:17:41 UTC fresh: 1 puzzles changed since last look (scored_0010); fresh queue now 318
- 2026-12-15 07:17:40 UTC fresh: 1 puzzles changed since last look (scored_0460); fresh queue now 318
- 2026-12-15 11:17:32 UTC fresh: 1 puzzles changed since last look (scored_0551); fresh queue now 318
- 2026-12-15 14:17:50 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 319
- 2026-12-15 15:17:33 UTC fresh: 2 puzzles changed since last look (scored_0238,scored_0433); fresh queue now 320
- 2026-12-15 17:17:38 UTC fresh: 1 puzzles changed since last look (scored_0821); fresh queue now 321
- 2026-12-15 21:17:42 UTC fresh: 2 puzzles changed since last look (scored_0144,scored_0606); fresh queue now 322
- 2026-12-16 00:17:40 UTC fresh: 1 puzzles changed since last look (scored_0155); fresh queue now 322
- 2026-12-16 02:17:38 UTC fresh: 1 puzzles changed since last look (scored_0248); fresh queue now 322
- 2026-12-16 03:17:39 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 323
- 2026-12-16 04:17:37 UTC fresh: 1 puzzles changed since last look (scored_0248); fresh queue now 323
- 2026-12-16 06:17:37 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 323
- 2026-12-16 07:17:42 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 323
- 2026-12-16 08:17:45 UTC fresh: 5 puzzles changed since last look (scored_0324,scored_0452,scored_0592,scored_0677,scored_0796); fresh queue now 326
- 2026-12-16 09:17:44 UTC fresh: 1 puzzles changed since last look (scored_0337); fresh queue now 327
- 2026-12-16 14:17:36 UTC fresh: 1 puzzles changed since last look (scored_0670); fresh queue now 327
- 2026-12-16 15:17:46 UTC fresh: 2 puzzles changed since last look (scored_0235,scored_0269); fresh queue now 328
- 2026-12-16 19:17:39 UTC fresh: 3 puzzles changed since last look (scored_0745,scored_0803,scored_0936); fresh queue now 331
- 2026-12-17 03:18:37 UTC fresh: 1 puzzles changed since last look (scored_0744); fresh queue now 331
- 2026-12-17 07:17:39 UTC fresh: 2 puzzles changed since last look (scored_0234,scored_0606); fresh queue now 331
- 2026-12-17 09:17:36 UTC fresh: 1 puzzles changed since last look (scored_0680); fresh queue now 331
- 2026-12-17 12:17:41 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0206); fresh queue now 333
- 2026-12-17 13:17:41 UTC fresh: 1 puzzles changed since last look (scored_0206); fresh queue now 333
- 2026-12-17 16:17:37 UTC fresh: 1 puzzles changed since last look (scored_0773); fresh queue now 334
- 2026-12-17 19:17:42 UTC fresh: 2 puzzles changed since last look (scored_0450,scored_0672); fresh queue now 335
- 2026-12-17 20:17:50 UTC fresh: 56 puzzles changed since last look (scored_0003,scored_0012,scored_0039,scored_0045,scored_0054,scored_0055,scored_0059,scored_0076,scored_0080,scored_0098,scored_0105,scored_0116...); fresh queue now 369
- 2026-12-17 21:17:29 UTC fresh: 1 puzzles changed since last look (scored_0551); fresh queue now 369
- 2026-12-17 22:17:48 UTC fresh: 2 puzzles changed since last look (scored_0069,scored_0573); fresh queue now 370
- 2026-12-17 22:18:40 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124321 (76 files)
- 2026-12-17 23:17:45 UTC fresh: 2 puzzles changed since last look (scored_0161,scored_0292); fresh queue now 371
- 2026-12-17 23:18:37 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124319 (76 files)
- 2026-12-18 01:17:50 UTC fresh: 2 puzzles changed since last look (scored_0430,scored_0483); fresh queue now 372
- 2026-12-18 02:19:18 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124317 (70 files)
- 2026-12-18 03:17:35 UTC fresh: 1 puzzles changed since last look (scored_0911); fresh queue now 373
- 2026-12-18 05:17:46 UTC fresh: 1 puzzles changed since last look (scored_0215); fresh queue now 373
- 2026-12-18 06:17:44 UTC fresh: 1 puzzles changed since last look (scored_0085); fresh queue now 374
- 2026-12-18 07:18:50 UTC fresh: 1 puzzles changed since last look (scored_0476); fresh queue now 374
- 2026-12-18 08:17:30 UTC fresh: 1 puzzles changed since last look (scored_0040); fresh queue now 374
- 2026-12-18 09:17:38 UTC fresh: 2 puzzles changed since last look (scored_0279,scored_0708); fresh queue now 375
- 2026-12-18 13:17:33 UTC fresh: 1 puzzles changed since last look (scored_0765); fresh queue now 375
- 2026-12-18 15:17:36 UTC fresh: 1 puzzles changed since last look (scored_0359); fresh queue now 376
- 2026-12-18 16:17:33 UTC fresh: 9 puzzles changed since last look (scored_0157,scored_0194,scored_0528,scored_0605,scored_0644,scored_0838,scored_0843,scored_0861,scored_0934); fresh queue now 380
- 2026-12-18 18:17:43 UTC fresh: 1 puzzles changed since last look (scored_0105); fresh queue now 380
- 2026-12-18 18:18:34 UTC dataset versioned ograhulrajkumar/elf-compute with store total 124289 (70 files)
- 2026-12-18 19:17:40 UTC fresh: 2 puzzles changed since last look (scored_0576,scored_0760); fresh queue now 381
- 2026-12-18 21:17:42 UTC fresh: 1 puzzles changed since last look (scored_0055); fresh queue now 381
- 2026-12-18 22:17:33 UTC fresh: 1 puzzles changed since last look (scored_0045); fresh queue now 381
- 2026-12-19 01:17:34 UTC fresh: 1 puzzles changed since last look (scored_0491); fresh queue now 381
- 2026-12-19 03:17:35 UTC fresh: 11 puzzles changed since last look (scored_0079,scored_0274,scored_0291,scored_0336,scored_0350,scored_0378,scored_0546,scored_0726,scored_0744,scored_0898,scored_0940); fresh queue now 386
- 2026-12-19 04:17:36 UTC fresh: 41 puzzles changed since last look (scored_0034,scored_0040,scored_0049,scored_0062,scored_0105,scored_0111,scored_0133,scored_0140,scored_0150,scored_0157,scored_0193,scored_0194...); fresh queue now 401
- 2026-12-19 06:17:40 UTC fresh: 3 puzzles changed since last look (scored_0059,scored_0276,scored_0345); fresh queue now 401
- 2026-12-19 07:17:36 UTC fresh: 2 puzzles changed since last look (scored_0049,scored_0206); fresh queue now 401
- 2026-12-19 08:17:41 UTC fresh: 2 puzzles changed since last look (scored_0059,scored_0238); fresh queue now 401
- 2026-12-19 09:17:36 UTC fresh: 1 puzzles changed since last look (scored_0733); fresh queue now 401
- 2026-12-19 10:17:37 UTC fresh: 1 puzzles changed since last look (scored_0332); fresh queue now 401
- 2026-12-19 11:17:39 UTC fresh: 3 puzzles changed since last look (scored_0157,scored_0206,scored_0259); fresh queue now 402
- 2026-12-19 12:17:37 UTC fresh: 1 puzzles changed since last look (scored_0206); fresh queue now 402
- 2026-12-19 13:17:30 UTC fresh: 1 puzzles changed since last look (scored_0040); fresh queue now 402
- 2026-12-19 14:17:47 UTC fresh: 6 puzzles changed since last look (scored_0528,scored_0644,scored_0838,scored_0861,scored_0879,scored_0949); fresh queue now 404
- 2026-12-19 15:17:38 UTC fresh: 2 puzzles changed since last look (scored_0350,scored_0694); fresh queue now 404
- 2026-12-19 17:17:35 UTC fresh: 2 puzzles changed since last look (scored_0400,scored_0677); fresh queue now 405
- 2026-12-19 19:17:36 UTC fresh: 1 puzzles changed since last look (scored_0658); fresh queue now 406
- 2026-12-19 21:17:29 UTC fresh: 1 puzzles changed since last look (scored_0202); fresh queue now 407
- 2026-12-19 22:17:38 UTC fresh: 3 puzzles changed since last look (scored_0034,scored_0336,scored_0694); fresh queue now 407
- 2026-12-19 23:17:37 UTC fresh: 2 puzzles changed since last look (scored_0080,scored_0629); fresh queue now 407
- 2026-12-20 01:17:37 UTC fresh: 1 puzzles changed since last look (scored_0549); fresh queue now 407
- 2026-12-20 02:17:39 UTC fresh: 4 puzzles changed since last look (scored_0206,scored_0503,scored_0625,scored_0672); fresh queue now 409
- 2026-12-20 03:17:37 UTC fresh: 2 puzzles changed since last look (scored_0229,scored_0739); fresh queue now 409
- 2026-12-20 04:17:40 UTC fresh: 4 puzzles changed since last look (scored_0287,scored_0290,scored_0341,scored_0673); fresh queue now 411
- 2026-12-20 05:17:41 UTC fresh: 4 puzzles changed since last look (scored_0078,scored_0528,scored_0861,scored_0879); fresh queue now 411
- 2026-12-20 06:17:32 UTC fresh: 1 puzzles changed since last look (scored_0829); fresh queue now 411
- 2026-12-20 08:17:42 UTC fresh: 1 puzzles changed since last look (scored_0012); fresh queue now 411
- 2026-12-20 09:17:43 UTC fresh: 2 puzzles changed since last look (scored_0291,scored_0544); fresh queue now 411
- 2026-12-20 10:17:34 UTC fresh: 1 puzzles changed since last look (scored_0038); fresh queue now 412
- 2026-12-20 12:17:33 UTC fresh: 2 puzzles changed since last look (scored_0154,scored_0826); fresh queue now 412
- 2026-12-20 13:17:40 UTC fresh: 2 puzzles changed since last look (scored_0093,scored_0588); fresh queue now 413
- 2026-12-20 19:17:36 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 413
- 2026-12-20 20:17:42 UTC fresh: 1 puzzles changed since last look (scored_0291); fresh queue now 413
- 2026-12-20 22:17:39 UTC fresh: 2 puzzles changed since last look (scored_0193,scored_0336); fresh queue now 413
- 2026-12-20 23:17:32 UTC fresh: 3 puzzles changed since last look (scored_0293,scored_0764,scored_0872); fresh queue now 415
- 2026-12-21 00:17:41 UTC fresh: 1 puzzles changed since last look (scored_0451); fresh queue now 416
- 2026-12-21 01:17:39 UTC fresh: 1 puzzles changed since last look (scored_0353); fresh queue now 416
- 2026-12-21 04:17:31 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0384); fresh queue now 416
- 2026-12-21 06:17:37 UTC fresh: 2 puzzles changed since last look (scored_0408,scored_0973); fresh queue now 417
- 2026-12-21 08:17:35 UTC fresh: 1 puzzles changed since last look (scored_0193); fresh queue now 417
- 2026-12-21 10:18:33 UTC fresh: 3 puzzles changed since last look (scored_0141,scored_0236,scored_0408); fresh queue now 419
- 2026-12-21 11:17:32 UTC fresh: 2 puzzles changed since last look (scored_0415,scored_0483); fresh queue now 419
- 2026-12-21 15:17:34 UTC fresh: 2 puzzles changed since last look (scored_0468,scored_0608); fresh queue now 420
- 2026-12-21 16:17:32 UTC fresh: 2 puzzles changed since last look (scored_0040,scored_0708); fresh queue now 420
- 2026-12-21 17:17:40 UTC fresh: 3 puzzles changed since last look (scored_0360,scored_0588,scored_0839); fresh queue now 421
- 2026-12-21 22:17:44 UTC fresh: 3 puzzles changed since last look (scored_0257,scored_0860,scored_0875); fresh queue now 423
- 2026-12-21 23:17:36 UTC fresh: 1 puzzles changed since last look (scored_0660); fresh queue now 424
- 2026-12-22 00:17:43 UTC fresh: 3 puzzles changed since last look (scored_0860,scored_0878,scored_0900); fresh queue now 424
- 2026-12-22 04:17:39 UTC fresh: 5 puzzles changed since last look (scored_0098,scored_0154,scored_0299,scored_0829,scored_0885); fresh queue now 425
- 2026-12-22 08:17:44 UTC fresh: 6 puzzles changed since last look (scored_0224,scored_0257,scored_0504,scored_0860,scored_0900,scored_0989); fresh queue now 426
- 2026-12-22 09:17:32 UTC fresh: 1 puzzles changed since last look (scored_0502); fresh queue now 426
- 2026-12-22 10:17:42 UTC fresh: 1 puzzles changed since last look (scored_0660); fresh queue now 426
- 2026-12-22 11:17:38 UTC fresh: 1 puzzles changed since last look (scored_0081); fresh queue now 427
- 2026-12-22 12:17:40 UTC fresh: 1 puzzles changed since last look (scored_0299); fresh queue now 427
- 2026-12-22 13:17:36 UTC fresh: 6 puzzles changed since last look (scored_0176,scored_0224,scored_0618,scored_0812,scored_0839,scored_0871); fresh queue now 431
- 2026-12-22 14:17:36 UTC fresh: 1 puzzles changed since last look (scored_0408); fresh queue now 431
- 2026-12-22 17:17:38 UTC fresh: 9 puzzles changed since last look (scored_0036,scored_0038,scored_0049,scored_0215,scored_0373,scored_0468,scored_0609,scored_0757,scored_0965); fresh queue now 435
- 2026-12-22 19:17:41 UTC fresh: 100 puzzles changed since last look (scored_0001,scored_0002,scored_0003,scored_0031,scored_0058,scored_0060,scored_0067,scored_0069,scored_0074,scored_0087,scored_0094,scored_0104...); fresh queue now 461
- 2026-12-22 20:17:36 UTC fresh: 71 puzzles changed since last look (scored_0033,scored_0037,scored_0047,scored_0051,scored_0074,scored_0090,scored_0111,scored_0119,scored_0146,scored_0148,scored_0163,scored_0204...); fresh queue now 468
- 2026-12-22 21:17:43 UTC fresh: 1 puzzles changed since last look (scored_0594); fresh queue now 468
- 2026-12-22 23:17:37 UTC fresh: 3 puzzles changed since last look (scored_0049,scored_0380,scored_0871); fresh queue now 468
- 2026-12-23 00:17:39 UTC fresh: 4 puzzles changed since last look (scored_0062,scored_0242,scored_0380,scored_0433); fresh queue now 468
- 2026-12-23 05:17:39 UTC fresh: 6 puzzles changed since last look (scored_0426,scored_0541,scored_0725,scored_0756,scored_0878,scored_0885); fresh queue now 470
- 2026-12-23 07:17:34 UTC fresh: 2 puzzles changed since last look (scored_0035,scored_0426); fresh queue now 471
- 2026-12-23 08:17:37 UTC fresh: 4 puzzles changed since last look (scored_0349,scored_0363,scored_0679,scored_0756); fresh queue now 472
- 2026-12-23 09:17:37 UTC fresh: 1 puzzles changed since last look (scored_0756); fresh queue now 472
- 2026-12-23 10:17:40 UTC fresh: 1 puzzles changed since last look (scored_0363); fresh queue now 472
- 2026-12-23 12:17:34 UTC fresh: 1 puzzles changed since last look (scored_0458); fresh queue now 472
- 2026-12-23 14:17:38 UTC fresh: 1 puzzles changed since last look (scored_0083); fresh queue now 472
- 2026-12-23 15:17:43 UTC fresh: 1 puzzles changed since last look (scored_0073); fresh queue now 473
- 2026-12-23 16:17:39 UTC fresh: 5 puzzles changed since last look (scored_0054,scored_0062,scored_0604,scored_0642,scored_0965); fresh queue now 475
- 2026-12-23 17:17:39 UTC fresh: 6 puzzles changed since last look (scored_0458,scored_0508,scored_0609,scored_0673,scored_0825,scored_0875); fresh queue now 476
- 2026-12-23 18:17:40 UTC fresh: 1 puzzles changed since last look (scored_0089); fresh queue now 477
- 2026-12-23 19:17:36 UTC fresh: 1 puzzles changed since last look (scored_0117); fresh queue now 477
- 2026-12-23 21:17:37 UTC fresh: 3 puzzles changed since last look (scored_0117,scored_0268,scored_0363); fresh queue now 477
- 2026-12-23 23:17:41 UTC fresh: 4 puzzles changed since last look (scored_0363,scored_0426,scored_0520,scored_0628); fresh queue now 479
- 2026-12-24 00:17:34 UTC fresh: 3 puzzles changed since last look (scored_0407,scored_0520,scored_0710); fresh queue now 480
- 2026-12-24 01:17:34 UTC fresh: 3 puzzles changed since last look (scored_0606,scored_0756,scored_0991); fresh queue now 480
- 2026-12-24 02:17:44 UTC fresh: 2 puzzles changed since last look (scored_0332,scored_0363); fresh queue now 480
- 2026-12-24 03:17:42 UTC fresh: 2 puzzles changed since last look (scored_0257,scored_0609); fresh queue now 480
- 2026-12-24 04:17:34 UTC fresh: 2 puzzles changed since last look (scored_0117,scored_0273); fresh queue now 481
- 2026-12-24 05:18:01 UTC fresh: 2 puzzles changed since last look (scored_0275,scored_0609); fresh queue now 482
- 2026-12-24 06:17:40 UTC fresh: 2 puzzles changed since last look (scored_0217,scored_0257); fresh queue now 482
- 2026-12-24 09:17:43 UTC fresh: 1 puzzles changed since last look (scored_0716); fresh queue now 483
- 2026-12-24 10:17:43 UTC fresh: 6 puzzles changed since last look (scored_0098,scored_0217,scored_0242,scored_0546,scored_0629,scored_0815); fresh queue now 483
- 2026-12-24 11:17:35 UTC fresh: 2 puzzles changed since last look (scored_0083,scored_0434); fresh queue now 484
- 2026-12-24 16:17:39 UTC fresh: 3 puzzles changed since last look (scored_0083,scored_0481,scored_0629); fresh queue now 485
- 2026-12-24 18:17:46 UTC fresh: 1 puzzles changed since last look (scored_0242); fresh queue now 485
- 2026-12-24 19:17:45 UTC fresh: 3 puzzles changed since last look (scored_0071,scored_0242,scored_0608); fresh queue now 486
- 2026-12-24 21:17:49 UTC fresh: 1 puzzles changed since last look (scored_0275); fresh queue now 486
- 2026-12-24 22:17:44 UTC fresh: 2 puzzles changed since last look (scored_0411,scored_0671); fresh queue now 486
- 2026-12-25 03:17:53 UTC fresh: 2 puzzles changed since last look (scored_0224,scored_0379); fresh queue now 487
- 2026-12-25 08:17:45 UTC fresh: 3 puzzles changed since last look (scored_0224,scored_0258,scored_0787); fresh queue now 488
- 2026-12-25 11:17:35 UTC fresh: 1 puzzles changed since last look (scored_0265); fresh queue now 488
- 2026-12-25 16:17:45 UTC fresh: 1 puzzles changed since last look (scored_0508); fresh queue now 488
- 2026-12-25 17:17:41 UTC fresh: 1 puzzles changed since last look (scored_0648); fresh queue now 489
- 2026-12-25 19:17:32 UTC fresh: 1 puzzles changed since last look (scored_0979); fresh queue now 489
- 2026-12-25 20:17:43 UTC fresh: 2 puzzles changed since last look (scored_0131,scored_0242); fresh queue now 490
- 2026-12-25 20:17:43 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-25 21:18:21 UTC dataset versioned ograhulrajkumar/elf-compute with store total 123750 (71 files)
- 2026-12-25 22:18:24 UTC dataset versioned ograhulrajkumar/elf-compute with store total 123750 (71 files)
- 2026-12-25 23:17:34 UTC fresh: 6 puzzles changed since last look (scored_0049,scored_0105,scored_0238,scored_0291,scored_0629,scored_0634); fresh queue now 490
- 2026-12-25 23:17:37 UTC launched elf-g11 v1 [tasks_gpud2c/gpu]: 132 tasks on 132 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpud2@mid_rand": 132} (192 KB)
- 2026-12-26 00:09:04 UTC launched elf-c01 v10 [tasks_slowcool_shortall]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (170 KB)
- 2026-12-26 00:09:06 UTC launched elf-c02 v7 [tasks_slowcool_shortall]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (179 KB)
- 2026-12-26 00:09:08 UTC launched elf-c03 v5 [tasks_slowcool_shortall]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (157 KB)
- 2026-12-26 00:09:10 UTC launched elf-c04 v5 [tasks_slowcool_shortall]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (160 KB)
- 2026-12-26 00:09:12 UTC launched elf-c05 v4 [tasks_slowcool_shortall]: 36 tasks on 36 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 36} (170 KB)
- 2026-12-26 01:17:42 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:42 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:42 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:42 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:43 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:43 UTC status elf-g11 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 01:17:43 UTC fresh: 4 puzzles changed since last look (scored_0273,scored_0336,scored_0346,scored_0417); fresh queue now 491
- 2026-12-26 02:32:11 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:11 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:11 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:11 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:11 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:11 UTC status elf-g11 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:32:12 UTC fresh: 9 puzzles changed since last look (scored_0012,scored_0114,scored_0179,scored_0691,scored_0734,scored_0815,scored_0847,scored_0884,scored_0951); fresh queue now 495
- 2026-12-26 02:33:03 UTC dataset versioned ograhulrajkumar/elf-compute with store total 123728 (76 files)
- 2026-12-26 02:33:46 UTC launched elf-gd1 v1 [tasks_gpudeep_scan/gpu]: 160 tasks on 160 puzzles + 0 lineages, budget 5.00 h, 0 fresh; arms {"gpudeep@mid_rand": 160} (242 KB)
- 2026-12-26 02:34:41 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:41 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:41 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:42 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:42 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:42 UTC status elf-g11 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 02:34:42 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-g11 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 03:17:34 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 04:17:46 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 05:17:41 UTC fresh: 4 puzzles changed since last look (scored_0058,scored_0067,scored_0146,scored_0148); fresh queue now 495
- 2026-12-26 05:17:41 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 06:17:37 UTC fresh: 8 puzzles changed since last look (scored_0098,scored_0105,scored_0114,scored_0179,scored_0265,scored_0403,scored_0493,scored_0857); fresh queue now 495
- 2026-12-26 06:17:37 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 07:17:48 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:17:41 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 08:17:41 UTC fresh: 1 puzzles changed since last look (scored_0417); fresh queue now 495
- 2026-12-26 08:17:41 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:45 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:45 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:45 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:45 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:45 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:46 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 09:17:46 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:41 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:41 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:42 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:42 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:42 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:42 UTC output download elf-g11 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:42 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 10:17:43 UTC fresh: 5 puzzles changed since last look (scored_0375,scored_0459,scored_0481,scored_0621,scored_0964); fresh queue now 497
- 2026-12-26 10:17:43 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:44 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:44 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:44 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:44 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:45 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:45 UTC output download elf-g11 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:45 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 11:17:45 UTC fresh: 4 puzzles changed since last look (scored_0502,scored_0606,scored_0836,scored_0861); fresh queue now 497
- 2026-12-26 11:17:45 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:44 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:44 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:44 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:45 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:45 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:45 UTC output download elf-g11 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:45 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 12:17:45 UTC fresh: 4 puzzles changed since last look (scored_0161,scored_0441,scored_0747,scored_0964); fresh queue now 497
- 2026-12-26 12:17:46 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:36 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:36 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:36 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:37 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:37 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:37 UTC output download elf-g11 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:37 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:17:37 UTC fresh: 1 puzzles changed since last look (scored_0161); fresh queue now 497
- 2026-12-26 13:17:38 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:09 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:10 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:10 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:10 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:10 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:10 UTC output download elf-g11 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-g11 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:11 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 13:53:11 UTC fresh: 2 puzzles changed since last look (scored_0747,scored_0756); fresh queue now 497
- 2026-12-26 13:53:11 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 14:17:37 UTC harvested elf-c01 v10 [tasks_slowcool_shortall] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 123693; arms slowcool@slowcool 0/36.0h
- 2026-12-26 14:17:39 UTC harvested elf-c02 v7 [tasks_slowcool_shortall] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 123693; arms slowcool@slowcool 0/36.0h
- 2026-12-26 14:17:40 UTC harvested elf-c03 v5 [tasks_slowcool_shortall] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 123693; arms slowcool@slowcool 0/36.0h
- 2026-12-26 14:17:42 UTC harvested elf-c04 v5 [tasks_slowcool_shortall] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 123693; arms slowcool@slowcool 0/36.0h
- 2026-12-26 14:17:43 UTC harvested elf-c05 v4 [tasks_slowcool_shortall] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 36.0 CPU-h, store now 123692; arms slowcool@slowcool 1/36.0h; scored_0261 158->157 slowcool@slowcool
- 2026-12-26 14:17:45 UTC harvested elf-g11 v1 [tasks_gpud2c] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123691; arms gpud2@mid_rand 1/11.0h; scored_0204 188->187 gpud2@mid_rand
- 2026-12-26 14:17:46 UTC output download elf-gd1 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 14:17:46 UTC fresh: 4 puzzles changed since last look (scored_0204,scored_0261,scored_0336,scored_0552); fresh queue now 497

#### Arms at 2026-12-26 14:17:46 UTC (store 123691), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 5 | 180.1 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1453.1 | 58.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| all | all | | 11.0 | 1.0 | 0.09 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 5 | 180.1 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 559.5 | 10.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-26 14:17:46 UTC dataset update failed: GET /datasets/status/ograhulrajkumar/elf-compute -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 14:48:54 UTC harvested elf-gd1 v1 [tasks_gpudeep_scan] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 5.0 CPU-h, store now 123691; arms gpudeep@mid_rand 0/5.0h
- 2026-12-26 14:49:52 UTC dataset versioned ograhulrajkumar/elf-compute with store total 123691 (85 files)
- 2026-12-26 14:50:34 UTC launched elf-c01 v11 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 14:50:36 UTC launched elf-c02 v8 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-26 14:50:37 UTC launched elf-c03 v6 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 14:50:39 UTC launched elf-c04 v6 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (96 KB)
- 2026-12-26 14:50:40 UTC launched elf-c05 v5 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (102 KB)
- 2026-12-26 14:51:04 UTC launched elf-gd1 v2 [tasks_gpudeep_a/gpu]: 80 tasks on 80 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpudeep@mid_rand": 80} (155 KB)

#### Arms at 2026-12-26 16:17:43 UTC (store 123691), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 5 | 180.1 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1458.1 | 58.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 16.0 | 1.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 5 | 180.1 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 559.5 | 10.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-26 19:17:45 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:45 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:46 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:46 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:46 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:46 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-26 19:17:46 UTC fresh: 1 puzzles changed since last look (scored_0827); fresh queue now 497
- 2026-12-26 21:17:44 UTC harvested elf-c01 v11 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.0 CPU-h, store now 123689; arms slowcool@slowcool 0/23.0h
- 2026-12-26 21:17:45 UTC harvested elf-c02 v8 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123689; arms slowcool@slowcool 0/22.4h
- 2026-12-26 21:17:46 UTC harvested elf-c03 v6 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 24.3 CPU-h, store now 123689; arms slowcool@slowcool 0/24.3h
- 2026-12-26 21:17:46 UTC fresh: 1 puzzles changed since last look (scored_0458); fresh queue now 497

#### Arms at 2026-12-26 21:17:46 UTC (store 123689), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 8 | 249.8 | 1.0 | 0.00 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1527.8 | 58.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 16.0 | 1.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 8 | 249.8 | 1.0 | 0.00 | 1 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 629.2 | 10.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-26 21:17:50 UTC launched elf-c01 v12 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 21:17:52 UTC launched elf-c02 v9 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-26 21:17:54 UTC launched elf-c03 v7 [tasks_slowcool_r21a]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-26 22:17:44 UTC harvested elf-c04 v6 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 27.2 CPU-h, store now 123687; arms slowcool@slowcool 0/27.2h
- 2026-12-26 22:17:46 UTC harvested elf-c05 v5 [tasks_slowcool_r21a] (complete): kernel gain 4, merged gain 4 on 2 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123683; arms slowcool@slowcool 4/23.6h; scored_0587 137->136 slowcool@slowcool, scored_0935 153->150 slowcool@slowcool
- 2026-12-26 22:17:46 UTC fresh: 4 puzzles changed since last look (scored_0489,scored_0587,scored_0605,scored_0935); fresh queue now 497
- 2026-12-26 22:21:00 UTC fresh: 2 puzzles changed since last look (scored_0489,scored_0666); fresh queue now 497

#### Arms at 2026-12-26 22:21:00 UTC (store 123680), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 10 | 300.6 | 5.0 | 0.02 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1578.6 | 62.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 16.0 | 1.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 10 | 300.6 | 5.0 | 0.02 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 680.0 | 14.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-26 22:21:04 UTC launched elf-c04 v7 [tasks_slowcool_r21ca]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-26 22:21:06 UTC launched elf-c05 v6 [tasks_slowcool_r21ca]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (101 KB)
- 2026-12-27 00:17:35 UTC fresh: 9 puzzles changed since last look (scored_0037,scored_0122,scored_0261,scored_0389,scored_0579,scored_0605,scored_0634,scored_0670,scored_0703); fresh queue now 499
- 2026-12-27 01:17:38 UTC fresh: 3 puzzles changed since last look (scored_0345,scored_0634,scored_0836); fresh queue now 499
- 2026-12-27 02:17:42 UTC fresh: 3 puzzles changed since last look (scored_0345,scored_0726,scored_0920); fresh queue now 499
- 2026-12-27 03:17:36 UTC harvested elf-c02 v9 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123651; arms slowcool@slowcool 0/22.4h
- 2026-12-27 03:17:36 UTC fresh: 3 puzzles changed since last look (scored_0497,scored_0579,scored_0621); fresh queue now 499

#### Arms at 2026-12-27 03:17:36 UTC (store 123651), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 11 | 323.0 | 5.0 | 0.02 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1601.0 | 62.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 16.0 | 1.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 11 | 323.0 | 5.0 | 0.02 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 702.4 | 14.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 03:17:40 UTC launched elf-c02 v10 [tasks_slowcool_r21ca]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (100 KB)
- 2026-12-27 04:17:39 UTC harvested elf-c01 v12 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.0 CPU-h, store now 123651; arms slowcool@slowcool 0/23.0h
- 2026-12-27 04:17:41 UTC harvested elf-c03 v7 [tasks_slowcool_r21a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123651; arms slowcool@slowcool 0/23.6h
- 2026-12-27 04:17:42 UTC harvested elf-c05 v6 [tasks_slowcool_r21ca] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123651; arms slowcool@slowcool 0/22.4h

#### Arms at 2026-12-27 04:17:42 UTC (store 123651), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 14 | 392.1 | 5.0 | 0.01 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1670.1 | 62.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 1 | 5.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 16.0 | 1.0 | 0.06 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 14 | 392.1 | 5.0 | 0.01 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 771.5 | 14.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 04:17:45 UTC launched elf-c01 v13 [tasks_slowcool_r21ca]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (98 KB)
- 2026-12-27 04:17:47 UTC launched elf-c03 v8 [tasks_slowcool_r21ca]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (98 KB)
- 2026-12-27 04:20:53 UTC launched elf-c05 v7 [tasks_slowcool_r23f]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-27 05:17:36 UTC harvested elf-c04 v7 [tasks_slowcool_r21ca] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.7 CPU-h, store now 123651; arms slowcool@slowcool 0/23.7h
- 2026-12-27 05:17:38 UTC harvested elf-gd1 v2 [tasks_gpudeep_a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123651; arms gpudeep@mid_rand 0/11.0h
- 2026-12-27 05:17:40 UTC launched elf-gd1 v3 [tasks_gpudeep_a/gpu]: 80 tasks on 80 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"gpudeep@mid_rand": 80} (157 KB)
- 2026-12-27 05:17:44 UTC launched elf-c04 v8 [tasks_slowcool_r23f]: 7 tasks on 7 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 7} (99 KB)
- 2026-12-27 06:17:35 UTC fresh: 9 puzzles changed since last look (scored_0013,scored_0422,scored_0442,scored_0507,scored_0576,scored_0658,scored_0876,scored_0915,scored_0936); fresh queue now 499

#### Arms at 2026-12-27 06:17:35 UTC (store 123639), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 15 | 415.8 | 5.0 | 0.01 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1704.7 | 62.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 15 | 415.8 | 5.0 | 0.01 | 5 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 795.2 | 14.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 07:17:36 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:36 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:36 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:37 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:37 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:37 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 07:17:37 UTC fresh: 3 puzzles changed since last look (scored_0080,scored_0576,scored_0632); fresh queue now 499
- 2026-12-27 08:17:38 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:38 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:38 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:38 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:39 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:39 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 08:17:39 UTC fresh: 2 puzzles changed since last look (scored_0658,scored_0876); fresh queue now 499
- 2026-12-27 09:17:35 UTC fresh: 3 puzzles changed since last look (scored_0311,scored_0634,scored_0965); fresh queue now 500
- 2026-12-27 10:17:39 UTC harvested elf-c02 v10 [tasks_slowcool_r21ca] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 24.2 CPU-h, store now 123630; arms slowcool@slowcool 1/24.2h; scored_0293 174->173 slowcool@slowcool
- 2026-12-27 10:17:41 UTC harvested elf-c03 v8 [tasks_slowcool_r21ca] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123630; arms slowcool@slowcool 0/22.4h
- 2026-12-27 10:17:41 UTC fresh: 1 puzzles changed since last look (scored_0293); fresh queue now 500

#### Arms at 2026-12-27 10:17:41 UTC (store 123630), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 17 | 462.4 | 6.0 | 0.01 | 6 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1751.4 | 63.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 17 | 462.4 | 6.0 | 0.01 | 6 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 841.8 | 15.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 10:17:45 UTC launched elf-c02 v11 [tasks_slowcool_r23f]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (88 KB)
- 2026-12-27 11:17:48 UTC harvested elf-c01 v13 [tasks_slowcool_r21ca] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123630; arms slowcool@slowcool 0/23.6h
- 2026-12-27 11:17:49 UTC harvested elf-c04 v8 [tasks_slowcool_r23f] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 22.4 CPU-h, store now 123630; arms slowcool@slowcool 0/22.4h
- 2026-12-27 11:17:50 UTC harvested elf-c05 v7 [tasks_slowcool_r23f] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 23.6 CPU-h, store now 123629; arms slowcool@slowcool 1/23.6h; scored_0836 169->168 slowcool@slowcool
- 2026-12-27 11:17:51 UTC fresh: 1 puzzles changed since last look (scored_0836); fresh queue now 500

#### Arms at 2026-12-27 11:17:51 UTC (store 123629), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 20 | 532.1 | 7.0 | 0.01 | 7 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1821.0 | 64.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 20 | 532.1 | 7.0 | 0.01 | 7 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 911.4 | 16.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 11:21:33 UTC fresh: 3 puzzles changed since last look (scored_0207,scored_0915,scored_0986); fresh queue now 501
- 2026-12-27 11:21:36 UTC launched elf-c01 v14 [tasks_slowcool_r23f]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-27 11:21:37 UTC launched elf-c03 v9 [tasks_slowcool_r23f]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-27 12:17:39 UTC harvested elf-c02 v11 [tasks_slowcool_r23f] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 4.4 CPU-h, store now 123624; arms slowcool@slowcool 1/4.4h; scored_0965 173->172 slowcool@slowcool
- 2026-12-27 12:17:40 UTC harvested elf-c03 v9 [tasks_slowcool_r23f] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123624; arms slowcool@slowcool 0/3.2h
- 2026-12-27 12:17:40 UTC fresh: 1 puzzles changed since last look (scored_0965); fresh queue now 501
- 2026-12-27 12:17:43 UTC launched elf-c02 v12 [tasks_slowcool_r23f]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-27 12:33:12 UTC fresh: 1 puzzles changed since last look (scored_0986); fresh queue now 501

#### Arms at 2026-12-27 12:33:12 UTC (store 123623), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 22 | 539.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1828.6 | 65.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 22 | 539.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 919.0 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 12:33:15 UTC launched elf-c03 v10 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 12:33:17 UTC launched elf-c04 v9 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 12:33:18 UTC launched elf-c05 v8 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 13:17:41 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 13:17:41 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 13:17:42 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 13:17:42 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 13:17:42 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 13:17:42 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 14:17:48 UTC harvested elf-c01 v14 [tasks_slowcool_r23f] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.8 CPU-h, store now 123621; arms slowcool@slowcool 0/3.8h
- 2026-12-27 14:17:50 UTC harvested elf-c02 v12 [tasks_slowcool_r23f] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123621; arms slowcool@slowcool 0/3.2h
- 2026-12-27 14:17:50 UTC fresh: 2 puzzles changed since last look (scored_0236,scored_0239); fresh queue now 502

#### Arms at 2026-12-27 14:17:50 UTC (store 123621), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 24 | 546.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1835.6 | 65.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 24 | 546.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 926.0 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 14:17:54 UTC launched elf-c01 v15 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 14:17:56 UTC launched elf-c02 v13 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 15:17:35 UTC harvested elf-c03 v10 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123619; arms slowcool@slowcool 0/7.0h
- 2026-12-27 15:17:37 UTC harvested elf-c04 v9 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123619; arms slowcool@slowcool 0/7.0h
- 2026-12-27 15:17:38 UTC harvested elf-c05 v8 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123619; arms slowcool@slowcool 0/7.0h
- 2026-12-27 15:17:38 UTC fresh: 1 puzzles changed since last look (scored_0318); fresh queue now 502
- 2026-12-27 15:17:41 UTC launched elf-c03 v11 [tasks_slowcool_r24]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (88 KB)

#### Arms at 2026-12-27 15:19:29 UTC (store 123619), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 27 | 567.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1856.6 | 65.0 | 0.04 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 27 | 567.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 947.1 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 15:19:32 UTC launched elf-c04 v10 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 15:19:34 UTC launched elf-c05 v9 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 16:17:41 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:17:41 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:17:41 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:17:41 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:17:42 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 16:17:42 UTC status elf-gd1 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-gd1 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-27 17:17:40 UTC harvested elf-c01 v15 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123580; arms slowcool@slowcool 0/6.4h
- 2026-12-27 17:17:41 UTC harvested elf-c02 v13 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123580; arms slowcool@slowcool 0/6.4h
- 2026-12-27 17:17:42 UTC harvested elf-c03 v11 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123580; arms slowcool@slowcool 0/3.2h
- 2026-12-27 17:17:43 UTC harvested elf-c04 v10 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123580; arms slowcool@slowcool 0/6.4h
- 2026-12-27 17:17:45 UTC harvested elf-c05 v9 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123580; arms slowcool@slowcool 0/6.4h
- 2026-12-27 17:17:45 UTC fresh: 7 puzzles changed since last look (scored_0318,scored_0335,scored_0386,scored_0571,scored_0666,scored_0670,scored_0849); fresh queue now 502

#### Arms at 2026-12-27 17:17:45 UTC (store 123580), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 32 | 596.5 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1885.5 | 65.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 2 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 27.0 | 1.0 | 0.04 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 32 | 596.5 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 975.9 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 17:17:45 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-27 18:17:45 UTC harvested elf-gd1 v3 [tasks_gpudeep_a] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 11.0 CPU-h, store now 123580; arms gpudeep@mid_rand 0/11.0h
- 2026-12-27 18:17:45 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-27 19:17:39 UTC fresh: 2 puzzles changed since last look (scored_0345,scored_0530); fresh queue now 502

#### Arms at 2026-12-27 19:17:39 UTC (store 123573), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 32 | 596.5 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1896.4 | 65.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 32 | 596.5 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 975.9 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 19:17:42 UTC launched elf-c01 v16 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 19:17:43 UTC launched elf-c02 v14 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 19:17:45 UTC launched elf-c03 v12 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 19:17:47 UTC launched elf-c04 v11 [tasks_slowcool_r24]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (88 KB)
- 2026-12-27 20:17:45 UTC harvested elf-c04 v11 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123569; arms slowcool@slowcool 0/3.2h
- 2026-12-27 20:17:45 UTC fresh: 3 puzzles changed since last look (scored_0229,scored_0293,scored_0530); fresh queue now 502

#### Arms at 2026-12-27 20:17:45 UTC (store 123569), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 33 | 599.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1899.6 | 65.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 33 | 599.7 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 979.1 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 20:17:49 UTC launched elf-c04 v12 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 21:17:45 UTC harvested elf-c03 v12 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123569; arms slowcool@slowcool 0/6.4h

#### Arms at 2026-12-27 21:17:45 UTC (store 123569), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 34 | 606.1 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1906.0 | 65.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 34 | 606.1 | 8.0 | 0.01 | 8 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 985.5 | 17.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 22:17:44 UTC harvested elf-c01 v16 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123567; arms slowcool@slowcool 0/7.0h
- 2026-12-27 22:17:45 UTC harvested elf-c02 v14 [tasks_slowcool_r24] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123566; arms slowcool@slowcool 1/7.6h; scored_0318 161->160 slowcool@slowcool
- 2026-12-27 22:17:46 UTC fresh: 3 puzzles changed since last look (scored_0037,scored_0318,scored_0442); fresh queue now 502

#### Arms at 2026-12-27 22:17:46 UTC (store 123566), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 36 | 620.7 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1920.6 | 66.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 36 | 620.7 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1000.1 | 18.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-27 23:17:44 UTC harvested elf-c04 v12 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123564; arms slowcool@slowcool 0/7.6h
- 2026-12-27 23:17:45 UTC fresh: 1 puzzles changed since last look (scored_0530); fresh queue now 502
- 2026-12-27 23:17:47 UTC launched elf-c01 v17 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-27 23:17:48 UTC launched elf-c02 v15 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-27 23:17:50 UTC launched elf-c03 v13 [tasks_slowcool_r24]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-28 00:17:44 UTC harvested elf-c03 v13 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123564; arms slowcool@slowcool 0/3.2h

#### Arms at 2026-12-28 00:17:44 UTC (store 123564), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 38 | 631.5 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1931.5 | 66.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 38 | 631.5 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1010.9 | 18.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 00:17:47 UTC launched elf-c03 v14 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 01:17:34 UTC harvested elf-c01 v17 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123564; arms slowcool@slowcool 0/6.4h
- 2026-12-28 01:17:38 UTC launched elf-c01 v18 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 01:17:39 UTC launched elf-c04 v13 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 01:17:41 UTC launched elf-c05 v10 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (91 KB)
- 2026-12-28 02:17:36 UTC harvested elf-c02 v15 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123564; arms slowcool@slowcool 0/7.6h

#### Arms at 2026-12-28 02:17:37 UTC (store 123564), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 40 | 645.5 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1945.5 | 66.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 40 | 645.5 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1024.9 | 18.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 02:17:37 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-28 03:17:41 UTC harvested elf-c03 v14 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123561; arms slowcool@slowcool 0/7.6h
- 2026-12-28 03:17:42 UTC harvested elf-c04 v13 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123561; arms slowcool@slowcool 0/6.4h
- 2026-12-28 03:17:43 UTC harvested elf-c05 v10 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123561; arms slowcool@slowcool 0/6.4h
- 2026-12-28 03:17:43 UTC fresh: 2 puzzles changed since last look (scored_0382,scored_0876); fresh queue now 502

#### Arms at 2026-12-28 03:17:43 UTC (store 123561), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 43 | 665.9 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1965.9 | 66.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 43 | 665.9 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1045.3 | 18.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 03:17:46 UTC launched elf-c02 v16 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 03:17:47 UTC launched elf-c03 v15 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 03:17:49 UTC launched elf-c04 v14 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-28 03:17:51 UTC launched elf-c05 v11 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 04:17:38 UTC harvested elf-c01 v18 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123561; arms slowcool@slowcool 0/7.0h
- 2026-12-28 04:17:43 UTC launched elf-c01 v19 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 05:17:43 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}

#### Arms at 2026-12-28 05:17:43 UTC (store 123561), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 44 | 672.9 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 1972.9 | 66.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 44 | 672.9 | 9.0 | 0.01 | 9 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1052.3 | 18.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 06:17:44 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 06:17:44 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 06:17:45 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 06:17:45 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:37 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:38 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:38 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:38 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:38 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 07:17:38 UTC fresh: 1 puzzles changed since last look (scored_0382); fresh queue now 502
- 2026-12-28 08:17:42 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 08:17:42 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 08:17:42 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 08:17:43 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 08:17:43 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 09:17:40 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 09:17:40 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 09:17:40 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 09:17:40 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 09:17:40 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:37 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:37 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:37 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:37 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:38 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 10:17:38 UTC fresh: 1 puzzles changed since last look (scored_0150); fresh queue now 502
- 2026-12-28 11:17:37 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:17:37 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:17:37 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:17:38 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 11:17:38 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:17:45 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:17:45 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:17:45 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:17:45 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 12:17:46 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:49 UTC status elf-c01 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:49 UTC status elf-c02 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:49 UTC status elf-c03 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:50 UTC status elf-c04 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:50 UTC status elf-c05 failed: GET /kernels/status?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 13:17:50 UTC fresh: 1 puzzles changed since last look (scored_0293); fresh queue now 502
- 2026-12-28 14:17:46 UTC harvested elf-c01 v19 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123556; arms slowcool@slowcool 0/7.6h
- 2026-12-28 14:17:48 UTC harvested elf-c02 v16 [tasks_slowcool_r24] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123555; arms slowcool@slowcool 1/7.6h; scored_0876 179->178 slowcool@slowcool
- 2026-12-28 14:17:49 UTC harvested elf-c03 v15 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123555; arms slowcool@slowcool 0/6.4h
- 2026-12-28 14:17:50 UTC harvested elf-c04 v14 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123555; arms slowcool@slowcool 0/7.6h
- 2026-12-28 14:17:52 UTC harvested elf-c05 v11 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123555; arms slowcool@slowcool 0/7.6h
- 2026-12-28 14:17:52 UTC fresh: 1 puzzles changed since last look (scored_0876); fresh queue now 502

#### Arms at 2026-12-28 14:17:52 UTC (store 123555), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 49 | 709.8 | 10.0 | 0.01 | 10 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2009.7 | 67.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 49 | 709.8 | 10.0 | 0.01 | 10 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1089.1 | 19.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 14:17:54 UTC launched elf-c01 v20 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 14:17:56 UTC launched elf-c02 v17 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-28 14:17:57 UTC launched elf-c03 v16 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 14:17:59 UTC launched elf-c04 v15 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 14:18:01 UTC launched elf-c05 v12 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-28 16:17:45 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 16:17:45 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 17:17:48 UTC harvested elf-c01 v20 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123555; arms slowcool@slowcool 0/7.0h
- 2026-12-28 17:17:50 UTC harvested elf-c02 v17 [tasks_slowcool_r24] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123554; arms slowcool@slowcool 1/7.0h; scored_0062 132->131 slowcool@slowcool
- 2026-12-28 17:17:51 UTC harvested elf-c03 v16 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123554; arms slowcool@slowcool 0/6.4h
- 2026-12-28 17:17:53 UTC harvested elf-c04 v15 [tasks_slowcool_r24] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.6 CPU-h, store now 123553; arms slowcool@slowcool 1/7.6h; scored_0885 141->140 slowcool@slowcool
- 2026-12-28 17:17:54 UTC harvested elf-c05 v12 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123553; arms slowcool@slowcool 0/6.4h
- 2026-12-28 17:17:54 UTC fresh: 2 puzzles changed since last look (scored_0062,scored_0885); fresh queue now 502

#### Arms at 2026-12-28 17:17:54 UTC (store 123553), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 54 | 744.2 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2044.1 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 54 | 744.2 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1123.6 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-28 17:17:57 UTC launched elf-c01 v21 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-28 17:17:58 UTC launched elf-c02 v18 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-28 17:18:00 UTC launched elf-c03 v17 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-28 17:18:02 UTC launched elf-c04 v16 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-28 17:18:04 UTC launched elf-c05 v13 [tasks_slowcool_r24]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-28 18:17:39 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 18:17:39 UTC fresh: 1 puzzles changed since last look (scored_0900); fresh queue now 502
- 2026-12-28 19:17:47 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:17:47 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:17:47 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:17:48 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 19:17:48 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:17:41 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:17:42 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:17:42 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:17:42 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 20:17:42 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:17:35 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:17:35 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:17:35 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:17:35 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 21:17:35 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:49 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:49 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:49 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:50 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:50 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 22:17:50 UTC fresh: 1 puzzles changed since last look (scored_0468); fresh queue now 502
- 2026-12-28 23:17:35 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:17:35 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:17:35 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:17:36 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-28 23:17:36 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 00:17:43 UTC output download elf-c01 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c01 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 00:17:43 UTC output download elf-c02 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c02 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 00:17:43 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 00:17:44 UTC output download elf-c04 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c04 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 00:17:44 UTC output download elf-c05 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c05 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 01:17:40 UTC harvested elf-c01 v21 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 01:17:41 UTC harvested elf-c02 v18 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 01:17:42 UTC harvested elf-c03 v17 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 01:17:43 UTC harvested elf-c04 v16 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 01:17:45 UTC harvested elf-c05 v13 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123547; arms slowcool@slowcool 0/3.2h
- 2026-12-29 01:17:45 UTC fresh: 2 puzzles changed since last look (scored_0062,scored_0615); fresh queue now 503

#### Arms at 2026-12-29 01:17:45 UTC (store 123547), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 59 | 773.0 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2072.9 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 59 | 773.0 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1152.4 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-29 01:17:47 UTC launched elf-c01 v22 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-29 01:17:49 UTC launched elf-c02 v19 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-29 01:17:50 UTC launched elf-c03 v18 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (88 KB)
- 2026-12-29 01:17:52 UTC launched elf-c04 v17 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-29 01:17:54 UTC launched elf-c05 v14 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-29 03:17:35 UTC harvested elf-c01 v22 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 03:17:36 UTC harvested elf-c02 v19 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 03:17:37 UTC harvested elf-c04 v17 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 03:17:39 UTC harvested elf-c05 v14 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h

#### Arms at 2026-12-29 03:17:39 UTC (store 123547), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 63 | 798.6 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2098.5 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 63 | 798.6 | 12.0 | 0.02 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1178.0 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-29 03:17:41 UTC launched elf-c01 v23 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-29 03:17:43 UTC launched elf-c02 v20 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-29 04:17:43 UTC output download elf-c03 failed: GET /kernels/output?userName=ograhulrajkumar&kernelSlug=elf-c03 -> HTTP 429: {"code":429,"message":"TooManyRequests"}
- 2026-12-29 04:17:43 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-29 05:17:44 UTC harvested elf-c01 v23 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123547; arms slowcool@slowcool 0/6.4h
- 2026-12-29 05:17:45 UTC harvested elf-c03 v18 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123547; arms slowcool@slowcool 0/7.0h

#### Arms at 2026-12-29 05:17:45 UTC (store 123547), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 65 | 812.0 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2112.0 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 65 | 812.0 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1191.4 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-29 06:17:35 UTC harvested elf-c02 v20 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 8.8 CPU-h, store now 123547; arms slowcool@slowcool 0/8.8h

#### Arms at 2026-12-29 07:17:50 UTC (store 123547), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 66 | 820.8 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2120.8 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 66 | 820.8 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1200.2 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-29 08:17:44 UTC fresh: 1 puzzles changed since last look (scored_0827); fresh queue now 503
- 2026-12-29 11:17:48 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-29 13:17:38 UTC fresh: 1 puzzles changed since last look (scored_0516); fresh queue now 503
- 2026-12-29 13:17:39 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-29 15:17:44 UTC fresh: 1 puzzles changed since last look (scored_0398); fresh queue now 503
- 2026-12-29 16:17:43 UTC fresh: 1 puzzles changed since last look (scored_0442); fresh queue now 503
- 2026-12-29 17:17:36 UTC account session count failed (GET /kernels/list?user=ograhulrajkumar&pageSize=100 -> HTTP 429: {"code":429,"message":"TooManyRequests"}); no launch this cycle
- 2026-12-29 20:17:44 UTC fresh: 5 puzzles changed since last look (scored_0413,scored_0692,scored_0708,scored_0739,scored_0860); fresh queue now 504
- 2026-12-29 22:17:41 UTC fresh: 1 puzzles changed since last look (scored_0708); fresh queue now 504
- 2026-12-29 23:17:42 UTC fresh: 1 puzzles changed since last look (scored_0413); fresh queue now 504
- 2026-12-29 23:17:45 UTC launched elf-c01 v24 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (89 KB)
- 2026-12-29 23:17:46 UTC launched elf-c02 v21 [tasks_slowcool_r24]: 1 tasks on 1 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 1} (87 KB)
- 2026-12-30 00:17:47 UTC harvested elf-c02 v21 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 3.2 CPU-h, store now 123533; arms slowcool@slowcool 0/3.2h

#### Arms at 2026-12-30 00:17:47 UTC (store 123533), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 67 | 824.0 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2124.0 | 69.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 67 | 824.0 | 12.0 | 0.01 | 12 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1203.4 | 21.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-30 02:17:36 UTC harvested elf-c01 v24 [tasks_slowcool_r24] (complete): kernel gain 1, merged gain 1 on 1 puzzles (0 rejected), lineages 0 updated (+0), 7.0 CPU-h, store now 123532; arms slowcool@slowcool 1/7.0h; scored_0739 133->132 slowcool@slowcool
- 2026-12-30 02:17:36 UTC fresh: 1 puzzles changed since last look (scored_0739); fresh queue now 504

#### Arms at 2026-12-30 02:17:36 UTC (store 123532), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 68 | 831.0 | 13.0 | 0.02 | 13 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2131.0 | 70.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 68 | 831.0 | 13.0 | 0.02 | 13 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1210.4 | 22.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-30 05:17:36 UTC fresh: 1 puzzles changed since last look (scored_0953); fresh queue now 504
- 2026-12-30 07:17:45 UTC fresh: 3 puzzles changed since last look (scored_0013,scored_0117,scored_0157); fresh queue now 504
- 2026-12-30 09:17:41 UTC fresh: 1 puzzles changed since last look (scored_0037); fresh queue now 504
- 2026-12-30 11:17:46 UTC fresh: 3 puzzles changed since last look (scored_0173,scored_0413,scored_0671); fresh queue now 505
- 2026-12-30 13:17:48 UTC fresh: 1 puzzles changed since last look (scored_0671); fresh queue now 505
- 2026-12-30 15:17:41 UTC fresh: 2 puzzles changed since last look (scored_0381,scored_0671); fresh queue now 505
- 2026-12-30 18:20:08 UTC fresh: 11 puzzles changed since last look (scored_0047,scored_0133,scored_0173,scored_0257,scored_0397,scored_0475,scored_0482,scored_0491,scored_0508,scored_0622,scored_0662); fresh queue now 505
- 2026-12-30 18:20:10 UTC launched elf-c01 v25 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-30 18:20:12 UTC launched elf-c02 v22 [tasks_slowcool_r24]: 2 tasks on 2 puzzles + 0 lineages, budget 11.00 h, 0 fresh; arms {"slowcool@slowcool": 2} (90 KB)
- 2026-12-30 20:17:40 UTC harvested elf-c01 v25 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123492; arms slowcool@slowcool 0/6.4h
- 2026-12-30 20:17:41 UTC harvested elf-c02 v22 [tasks_slowcool_r24] (complete): kernel gain 0, merged gain 0 on 0 puzzles (0 rejected), lineages 0 updated (+0), 6.4 CPU-h, store now 123492; arms slowcool@slowcool 0/6.4h

#### Arms at 2026-12-30 20:17:41 UTC (store 123492), all sites
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30 | fresh | 3 | 7.7 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| rw_setwalk30 | conv_mul | 1 | 0.3 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 3 | 10.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 70 | 843.8 | 13.0 | 0.02 | 13 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 5 | 9.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 6 | 16.8 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 2 | 6.8 | 2.0 | 0.29 | 3 | 0 |
| tw_anneal | lin | 8 | 75.5 | 5.0 | 0.07 | 5 | 141 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 7 | 16.4 | 1.0 | 0.06 | 1 | 0 |
| tw_anneal_s | fresh | 3 | 0.2 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 7 | 17.3 | 0.0 | 0.00 | 0 | 17 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_polish | lin | 2 | 4.4 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 4 | 11.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 6 | 24.1 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 6 | 44.3 | 0.0 | 0.00 | 0 | 14 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 6 | 8.8 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 6 | 20.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 6 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 8 | 14.3 | 0.0 | 0.00 | 0 | 30 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 2143.8 | 70.0 | 0.03 | | |

Site gpu:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| gpud2 | mid_rand | 1 | 11.0 | 1.0 | 0.09 | 1 | 0 |
| gpudeep | mid_rand | 3 | 27.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 38.0 | 1.0 | 0.03 | | |

Site kaggle:
| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |
|---|---|---|---|---|---|---|---|
| rw_sa30 | fresh | 1 | 4.4 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | fresh | 1 | 6.0 | 0.0 | 0.00 | 0 | 0 |
| rw_setwalk30 | lin | 1 | 2.3 | 0.0 | 0.00 | 0 | 1 |
| slowcool | slowcool | 70 | 843.8 | 13.0 | 0.02 | 13 | 0 |
| tw_anneal | big_rand | 7 | 123.0 | 1.0 | 0.01 | 1 | 0 |
| tw_anneal | conv | 2 | 3.5 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_mul | 3 | 8.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | conv_pure | 4 | 16.0 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal | fresh | 1 | 6.6 | 2.0 | 0.31 | 3 | 0 |
| tw_anneal | lin | 5 | 74.3 | 5.0 | 0.07 | 5 | 140 |
| tw_anneal_s | conv_mul | 4 | 6.6 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | conv_pure | 5 | 15.4 | 1.0 | 0.07 | 1 | 0 |
| tw_anneal_s | fresh | 2 | 0.1 | 0.0 | 0.00 | 0 | 0 |
| tw_anneal_s | lin | 5 | 14.8 | 0.0 | 0.00 | 0 | 17 |
| tw_polish | lin | 1 | 4.2 | 0.0 | 0.00 | 0 | 183 |
| tw_rex | conv_mul | 3 | 11.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | conv_pure | 4 | 15.3 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | fresh | 1 | 0.5 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 4 | 20.8 | 0.0 | 0.00 | 0 | 5 |
| tw_spare | conv | 2 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_mul | 4 | 7.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | conv_pure | 4 | 19.4 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | fresh | 2 | 1.2 | 0.0 | 0.00 | 0 | 0 |
| tw_spare | lin | 7 | 14.1 | 0.0 | 0.00 | 0 | 28 |
| all | all | | 1223.2 | 22.0 | 0.02 | | |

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
| build_tw | build | 2 | 128.2 | 4.0 | 0.03 | 4 | 0 |
| rw_sa30L | fresh | 1 | 25.3 | 0.0 | 0.00 | 0 | 0 |
| rw_sa30L | lin | 1 | 52.0 | 0.0 | 0.00 | 0 | 7 |
| tw_live | big_rand | 1 | 67.8 | 1.0 | 0.01 | 1 | 0 |
| tw_live | build | 1 | 1.3 | 0.0 | 0.00 | 0 | 0 |
| tw_live | conv | 1 | 113.0 | 22.0 | 0.19 | 30 | 0 |
| tw_live | conv_pure | 1 | 11.7 | 0.0 | 0.00 | 0 | 0 |
| tw_live | lin | 2 | 212.7 | 1.0 | 0.00 | 1 | 685 |
| tw_live | mul | 2 | 20.5 | 3.0 | 0.15 | 3 | 0 |
| tw_live | replay_180 | 1 | 10.0 | 0.0 | 0.00 | 0 | 82 |
| tw_live | replay_3600 | 1 | 10.0 | 2.0 | 0.20 | 2 | 38 |
| tw_live | replay_600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 69 |
| tw_rex | conv_pure | 1 | 7.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | lin | 1 | 22.0 | 0.0 | 0.00 | 0 | 9 |
| tw_rex | mul | 1 | 4.0 | 0.0 | 0.00 | 0 | 0 |
| tw_rex | replay_3600 | 1 | 10.0 | 0.0 | 0.00 | 0 | 33 |
| tw_spareL | conv_pure | 1 | 4.5 | 0.0 | 0.00 | 0 | 0 |
| tw_spareL | fresh | 2 | 72.0 | 7.0 | 0.10 | 9 | 0 |
| tw_spareL | lin | 2 | 73.8 | 7.0 | 0.09 | 7 | 54 |
| tw_spareL | mul | 1 | 3.0 | 0.0 | 0.00 | 0 | 0 |
| all | all | | 858.8 | 47.0 | 0.05 | | |

- 2026-12-30 21:17:39 UTC fresh: 1 puzzles changed since last look (scored_0622); fresh queue now 505
- 2026-12-31 01:17:44 UTC fresh: 4 puzzles changed since last look (scored_0281,scored_0440,scored_0685,scored_0853); fresh queue now 507
- 2026-12-31 03:17:37 UTC fresh: 1 puzzles changed since last look (scored_0238); fresh queue now 507
- 2026-12-31 05:17:44 UTC fresh: 1 puzzles changed since last look (scored_0482); fresh queue now 507
- 2026-12-31 11:17:34 UTC fresh: 1 puzzles changed since last look (scored_0508); fresh queue now 507
- 2026-12-31 16:17:47 UTC fresh: 1 puzzles changed since last look (scored_0836); fresh queue now 507
- 2026-12-31 22:17:45 UTC fresh: 2 puzzles changed since last look (scored_0441,scored_0621); fresh queue now 507
- 2027-01-01 06:17:41 UTC fresh: 1 puzzles changed since last look (scored_0853); fresh queue now 507
- 2027-01-01 11:17:45 UTC fresh: 2 puzzles changed since last look (scored_0208,scored_0903); fresh queue now 508
- 2027-01-01 12:17:39 UTC fresh: 85 puzzles changed since last look (scored_0012,scored_0037,scored_0042,scored_0045,scored_0047,scored_0054,scored_0062,scored_0080,scored_0090,scored_0098,scored_0105,scored_0106...); fresh queue now 516
- 2027-01-01 13:17:33 UTC fresh: 10 puzzles changed since last look (scored_0004,scored_0088,scored_0117,scored_0481,scored_0585,scored_0681,scored_0797,scored_0820,scored_0850,scored_0944); fresh queue now 518
- 2027-01-01 14:17:37 UTC fresh: 1 puzzles changed since last look (scored_0317); fresh queue now 518
- 2027-01-01 15:17:47 UTC fresh: 1 puzzles changed since last look (scored_0662); fresh queue now 518
- 2027-01-01 16:17:44 UTC fresh: 1 puzzles changed since last look (scored_0042); fresh queue now 518
- 2027-01-01 19:17:35 UTC fresh: 1 puzzles changed since last look (scored_0105); fresh queue now 518
- 2027-01-01 22:17:48 UTC fresh: 2 puzzles changed since last look (scored_0105,scored_0194); fresh queue now 518
- 2027-01-02 01:17:36 UTC fresh: 3 puzzles changed since last look (scored_0133,scored_0410,scored_0585); fresh queue now 518
- 2027-01-02 02:17:42 UTC fresh: 2 puzzles changed since last look (scored_0133,scored_0141); fresh queue now 518
- 2027-01-02 03:17:43 UTC fresh: 2 puzzles changed since last look (scored_0410,scored_0422); fresh queue now 518
- 2027-01-02 05:17:33 UTC fresh: 1 puzzles changed since last look (scored_0410); fresh queue now 518
- 2027-01-02 07:17:33 UTC fresh: 2 puzzles changed since last look (scored_0410,scored_0847); fresh queue now 518
- 2027-01-02 08:17:37 UTC fresh: 1 puzzles changed since last look (scored_0875); fresh queue now 518
- 2027-01-02 10:17:36 UTC fresh: 1 puzzles changed since last look (scored_0847); fresh queue now 518
