# Teammate fleet log (account Preeth980, branch claude/teammate-fleet)

One dated line per event (UTC).

- 2026-12-08 00:05 Credential: Basic username+key gave 401; re-saved as a Bearer token (KGAT-style), read-only calls return 200.
- 2026-12-08 00:11 Fleet loop started (every 300 s, fleet_config.teammate.json); peer sync loop started (peer claude/focused-maxwell-je3f5i, first pass 0 improved, store 125,040).
- 2026-12-08 00:11 GPU test elf-g01 pushed (v1, GPU quota 30.0 h left before the push).
- 2026-12-08 00:12 Dataset Preeth980/elf-compute created (store 125,040).
- 2026-12-08 00:12 Launched elf-t01 v1 (TPU, 2,110 tasks on 545 puzzles + 883 lineages, 7.83 h) and elf-c01 v1 (141 tasks, 11 h).
- 2026-12-08 00:17 elf-c01 v1 died at start (dataset still processing, engine sources not found); relaunched as v2, running.
- 2026-12-08 00:27 Launched elf-c02..c05 v1 (277 / 258 / 50 / 32 tasks, 11 h) once the queued TPU kernel released its puzzles. c04/c05 queues are thin (mostly big_rand). elf-t01 and elf-g01 queued for capacity.
- 2026-12-08 00:32 Took the main session's parity split (queues.py parity_out, config parity [2,1]: this fleet works odd puzzles, fresh in both); fleet loop re-exec'd on the code change. Running kernels keep their old task lists.
- 2026-12-08 01:30 Check-in: fleet and peer sync loops were dead (container restart); restarted both. Peer sync then merged 3 puzzles from the main session (125,040 -> 125,037). c01..c05 running, t01 still queued for TPU.
- 2026-12-08 01:35 elf-g01 v1 complete (2x Tesla T4, 17.6 min, 0.29 GPU-h used of 30). Outputs in store/kaggle_out/elf-g01_v1/.
  Device check: 48 chains checked, 0 bad, err 0, regfail 0. Throughput on the control (prop/s per T4): b0 deep 0.4 = 389-421k; deep 0 = 570k; rbe 0 = 1.39M; b1 (WPB 8) 254-365k; b2 (202 regs) 362k. Frontier runs 781-901k (longer programs). Stock CPU on the same host: 91-126k per core.
  Yield: 20 Nov control 240 s per T4 = 38 and 44 recovered (stock CPU: 70 / 60 in 12 core-min, about 50 expected in 4 core-min); frontier 24+24 puzzles 600 s per T4 = 0 and 0. Per proposal the GPU finds about 4x less than stock (0.28 vs 1.0 per M proposals).
  Kill rule (PASS >= 10x a CPU core-hour per GPU session-hour, KILL < 3x): one T4 is about 0.8-1x a core, one 2-T4 session about 2x -> below 3x. Even making the deep step free (1.46x throughput) stays below 3x. Verdict KILL proposed; elf-g02 not pushed; decision left to the main session.
- 2026-12-08 01:36 Main session agreed GPU annealer KILL (elf-g02 not run). Added GPU host-CPU slots (config only): profile tasks_gpu (= tasks + accelerator gpu, budget 7.83 h, parity [2,1]), accel slot elf-g11/elf-g12 (weekly 29 h, reserve 0.5 h). T4 sessions report 4 vCPUs (elf-g01 log).
- 2026-12-08 01:36 Launched elf-g11 v1 (GPU host CPUs): only 4 tasks on 3 puzzles (odd pool held by c01..c05); the runner cycles them with new seeds for 7.83 h.
- 2026-12-08 01:38 Held elf-g12 by config (gpu accel slots = [elf-g11]) until the c01..c05 harvest (~11:20); then restore slots [elf-g11, elf-g12], max 2.
- 2026-12-08 01:44 Took the main session's mid_rand allocation: queues.py from its branch (reserved queues big_rand + mid_rand, busy0 fix, TPU bigrand max_len / q); config merged by hand (mid_rand 100-180, share 0.15, tw_anneal 900 s in tasks / tasks_local / tasks_gpu; TPU portfolio P 0.4, D 0.25, new E 0.15 mid_rand). Dry run: 32 mid_rand tasks per CPU kernel.
- 2026-12-08 01:45 Container restarted again (uptime 0): both loops dead, restarted. Replaced the one-off check-ins with an hourly check-in (minute 45) that restarts dead loops; the 11:35 elf-g12 restore stays.
- 2026-12-08 02:46 Loops dead again (the container stops soon after each turn ends, so background loops cannot persist). Check-ins now run one fleet poll + one peer sync in the foreground each hour. Store 125,033 (5 puzzles from the main session since 01:30). c01..c05, g11 running; t01 queued for TPU 2.6 h.
- 2026-12-08 03:35 User instruction via main session: all Kaggle compute now on this account (main fleet stops launching). Applied: parity split removed from every profile (fleet covers all 1,000 puzzles); queues.py from the main branch (hot_rand block 0a); new profile tasks_hot (= tasks + hot_rand min_len 100, window 24 h, share 0.7, tw_anneal 900 s, ignore_busy, all_parity, rounds 3; big_rand share 0; mid_rand 0.15); elf-c03 / elf-c04 -> tasks_hot at their next relaunch, c01 / c02 / c05 stay on tasks (control). Merged the main state's fresh list (24 changes in the last 24 h) into ours so hot_rand sees the full history: dry run 26 hot puzzles, 78 tasks, 19.5 CPU-h per hot kernel. A/B kill rule: after >= 150 CPU-h of tw_anneal@hot_rand, kernel gain <= 2 KILL, >= 5 keep, 3-4 one more 24 h.
- 2026-12-08 06:50 elf-t01 queued 6.6 h; main session: leave it, re-push only if still queued at ~11:45 (check scheduled 11:50).
- 2026-12-08 10:45 Harvested elf-g11 v1 (GPU host CPUs, 31.3 CPU-h): gain 0 (tw_anneal@big_rand 0/22.1 h, tw_anneal@fresh 0/5.5 h, tw_spare@fresh 0/3.7 h). Relaunched elf-g11 v2: 30 tasks (23 mid_rand, 4 big_rand, 3 other). Store 125,020.
- 2026-12-08 11:36 Harvested c01..c05 v1/v2 (219.7 CPU-h incl. g11): merged gain 4 (scored_0891 101->100 tw_spare@conv_mul, scored_0737 101->100 tw_rex@lin, scored_0087 232->231 and scored_0552 208->207 tw_anneal@big_rand). Fleet total 4 / 251 CPU-h = 0.016 per CPU-h. Restored GPU slots [elf-g11, elf-g12]; launched elf-g12 v1 (195 tasks) and relaunched c01..c05 (c03 / c04 on tasks_hot: 81 hot_rand tasks each = 20.3 CPU-h each). Peer sync +8 -> store 125,008.
- 2026-12-08 11:46 elf-t01 still queued (11.6 h). Not re-pushed: kapi has no cancel call, and pushing a new version over a queued TPU kernel has unclear effects (second session request or losing the queue place) for little gain. Asked the main session. g11 v2 / g12 v1 queued for GPUs.
- 2026-12-08 14:46 elf-t01 v1 (TPU, queued since 00:12) got a TPU and failed at start: "shard 0 puzzles", no engine sources. It was pushed 2 s after the dataset was created, so the dataset was not attached (metadata datasetDataSources []), same cause as elf-c01 v1. The harvest then read the MAIN account's stale outputs committed in store/kaggle_out/elf-t01_v1 (7 Dec run: 398 CPU-h, kernel gain 53, merged 0) and added them to our stats. Fixed: reversed those numbers in store/kaggle_state_teammate.json (backup in the scratchpad), and moved all 60 main-account files under store/kaggle_out/ (unchanged since the branch base) to store/kaggle_out_main/, so harvests of our c01_v3, c0x_v2 and t01_v2 cannot read them. Fleet relaunched elf-t01 v2 (803 tasks incl. 108 mid_rand, dataset attached); queued. Peer sync +5 -> store 124,993.
- 2026-12-08 14:55 Took the main session's fleet.py fix: outputs per account (store/kaggle_out_Preeth980), stale dest dirs renamed before download, launches wait until a new dataset version is ready.
- 2026-12-08 22:47 Harvested c01 v3, c02 v2, c03 v2, c04 v2, c05 v2 (219.5 CPU-h): merged 2 (scored_0407 149->147 tw_anneal@mid_rand on c04); c02 kernel gain 1 (tw_anneal@lin) already beaten by the store. This round: mid_rand 2 / 44.2 CPU-h, big_rand 0 / 64.0, hot_rand 0 / 46.9 (A/B total 46.9 of 150 CPU-h), lin 1k / 30.1. Relaunched c01..c05 (c03 / c04 with 148 hot_rand tasks each). Store 124,945 after peer sync +3. g11 / g12 running, t01 queued 8 h.
- 2026-12-09 03:46 Harvested elf-g11 v2 + elf-g12 v1 (62.6 CPU-h): gain 0 (mid_rand 0/26.9 h, big_rand 0/19.5 h, rest 0/16.2 h). GPU quota nearly used for this week: g11 v3 launched with a 4.47 h budget, g12 not relaunched (quota resets 12 Dec 00:00). elf-t01 v2 started running (TPU) after 13 h in the queue. Store 124,933.
- 2026-12-09 04:22 User asked to pause all agents: hourly check-in disabled, STOP_LAUNCH + STOP_ACCEL set locally (not committed; they hold launches if a poll runs). Running Kaggle kernels (c01..c05, g11 v3, t01 v2) finish on their own; nothing harvested until resumed.
- 2026-12-13 18:18 Resumed by the user ("continue"): STOP_LAUNCH / STOP_ACCEL removed, both hourly check-ins enabled again (mine :45, main's :17). Harvested everything that finished during the pause (5 CPU + g11 v3 + t01 v2): merged 7 (t01: scored_0740 115->112 tw_rex@fresh, scored_0078 98->97 tw_live@lin; g11: scored_0758 96->95 tw_rex@lin; 4 more counted as merged per arm). elf-t01 v2 ended cancelAcknowledged after ~1 h (234 CPU-h), the same Kaggle cut the main account saw on 7 Dec. hot_rand A/B: c03 2/37.5 h, c04 1/37.3 h this round (kernel gain, merged 0: the store was already better) -> total 121.7 CPU-h, kernel gain 3, merged 0. Relaunched t01 v3 (2,283 tasks), g11 v4 (225 tasks), c03 / c04 v4 (only 6 hot_rand tasks each: the fresh list emptied during the pause). c01 / c02 / c05 launch next cycle (the queued TPU holds its puzzles for 15 min). Store 124,925 (peer +3). Fleet total merged 11 / 1,005 CPU-h.
- 2026-12-13 18:23 Main session merged a public frontier drop (CC0 viktorbarbarich/santa-2026-best-programs-explained): peer sync +252 puzzles, store 124,925 -> 124,475 (frontier 124,480 + our gains). Dataset force-versioned and waited until ready; then launched c01 v5 / c02 v4 / c05 v4 (64 / 57 / 29 tasks, big_rand + mid_rand only) and g12 v2 (62 tasks, 8 fresh) on the new programs. t01 v3 and g11 v4 (queued) and c03 / c04 v4 (running) were pushed at 18:17 with the old programs; their changed puzzles are no longer counted busy.
- 2026-12-13 21:17 Main session: GPU trial of the gpud2 engine coming; keep >= 10 h GPU free. GPU accel slots set to none (config hold). GPU used 2.9 of 30 h this week (reset 19 Dec 00:00 UTC); g12 v2 running, g11 v4 queued -> worst case ~14 h left after both.
- 2026-12-13 21:53 gpud2 trial (user-approved, ONE smoke + ONE 9 h session; kaggle/requests/gpud2_trial.md): merged engine files, runner.py log_engine helper, NOTICE / THIRD_PARTY from the main branch (dc766d0); added profile tasks_gpud2 (dry run 138 mid_rand 150-179 tasks, all gpud2); accel GPU entries = smoke only (elf-g12, tasks_gpud2, 1500 s); tasks_gpu stays on hold. Dataset re-versioned (55 files incl. gpud2). Smoke launches after g12 v2 (tasks_gpu, running) is harvested (~02:15).
- 2026-12-14 02:47 Harvested elf-g12 v2 (tasks_gpu, 31.3 CPU-h): 0 (big_rand 0/20.8, mid_rand 0/5.8, fresh 0/4.8). gpud2 SMOKE launched: elf-g12 v3 [tasks_gpud2/gpu], 12 tasks, budget 0.42 h; smoke entry removed from accel_slots (no GPU entry left). Store 124,464.
- 2026-12-14 03:26 gpud2 SMOKE FAILED at build (elf-g12 v3, status error, 0 CPU-h, ~0.2 GPU-h): Kaggle image nvcc = CUDA 13.0 (cuda_13.0.r13.0), GPU Tesla T4 cc 7.5; 'nvcc fatal: Unsupported gpu architecture compute_60' (CUDA 13 dropped Pascal sm_60) -> GPUD2 BUILD FAILED: nvcc compile -> no engine could be built. Trial stopped per the request; 9 h entry NOT added; no GPU entry active. Fix belongs in gpud2_build.sh (add sm_60 / compute_60 only when nvcc --list-gpu-code lists them; use compute_75 PTX). Reported to the main session.
- 2026-12-14 03:32 Took gpud2_build.sh fix (9502a13: gencode from nvcc --list-gpu-code/arch). Main session: build bug is not a trial result, the approved trial stands. Dataset re-versioned; smoke retry launched as elf-g12 v4 [tasks_gpud2/gpu] (12 tasks, 0.42 h); smoke entry removed again.
- 2026-12-14 05:48 Harvested c01 v5..c05 v4 (219.6 CPU-h): gain 0 (big_rand 0/59.9, mid_rand 0/71.8, hot_rand 0/87.9). hot_rand A/B passed the 150 CPU-h checkpoint: 209.6 CPU-h, kernel gain 3, merged 0 -> rule says 3-4 = one more 24 h (c03 / c04 v5 carry 148 hot_rand tasks each). Relaunched c01..c05. elf-g12 v4 (gpud2 smoke) still queued for a GPU (2.3 h). Store 124,461.
- 2026-12-14 05:56 Main session: hot_rand gets one more 24 h (c03 / c04 v5), judged at ~15 Dec 04:30 on MERGED gains over the extension: <= 2 kill (c03 / c04 back to tasks), >= 5 keep, 3-4 report and wait.
- 2026-12-14 06:46 Harvested elf-g11 v4 (tasks_gpu, 31.3 CPU-h, conv_mul / conv_pure only): 0. No GPU session of ours is now running; elf-g12 v4 (gpud2 smoke) still queued (3.3 h), t01 v3 queued 12.5 h.
- 2026-12-14 08:47 gpud2 smoke retry (elf-g12 v4) harvested, CLEAN: built engines ['gpud2'], 10 runs, dev=Tesla_T4_cc7.5 on all, invalid total 0, no exit/timeout lines, dt ~150 s, calls 975-1,910 per run, Horner hits non-zero on every run; qms median 57.5 ms (51-131), about 2x upstream's 20-35 ms. 9 h entry added; launched elf-g12 v5 [tasks_gpud2/gpu] budget 9.00 h BUT only 9 tasks on 9 puzzles (the running CPU kernels hold most 150-179 random-like puzzles via their mid_rand share), so it cycles 9 puzzles ~24x instead of 138 puzzles ~1.6x. 9 h entry removed; tasks_gpu entries NOT restored yet (would use the last ~5 GPU-h; asked the main session). GPU used 16.1 of 30 h this week (reset 19 Dec).
- 2026-12-14 08:56 Main session: let g12 v5 run; keep tasks_gpu held; proposes one EXTRA gpud2 session (elf-g11, 4 h) after the ~16:50 CPU relaunch with mid_rand share 0 on CPU, to make up for the narrow pool. That goes beyond the user's approval (one smoke + one 9 h), so I asked the user before pushing it. The CPU mid_rand change waits for that answer (it only matters for the extra session).
- 2026-12-14 17:48 Harvested c01 v6, c02..c05 v5 (219.7 CPU-h): gain 0 (big_rand 0/63.0, mid_rand 0/42.8, hot_rand 0/74.0 = extension round 1, merged 0). Relaunched c01..c05 with the usual config (no user go-ahead for the extra gpud2 session, so mid_rand stays on CPU). elf-g12 v5 (gpud2 9 h) queued 9 h, t01 v3 queued 23.5 h. Store 124,454. Fleet total merged 11 / 1,507.5 CPU-h.
- 2026-12-15 04:47 gpud2 9 h session harvested (elf-g12 v5, ran 19:45-04:45 after 11 h queued): kernel gain G=1, merged M=1 (scored_0010 167->166 at 349.5 min), 215 runs on 9 puzzles (23-25 each, the narrow pool), invalid 0, no exit/timeout, all dev=Tesla_T4_cc7.5, median qms 63.3 ms (50-126), Horner hits 40,221, 9.0 CPU-h. Kill rule (section 6): G <= 3 -> KILL. Profile tasks_gpud2 removed from the config (engine files kept). The extra 4 h session (never approved by the user) is dropped. Log: store/kaggle_out_Preeth980/elf-g12_v5/kernel_log.json. Store 124,450.
- 2026-12-15 05:01 Harvested c01 v7, c02..c05 v6 (219.5 CPU-h): gain 0 (big_rand 0/48, mid_rand 0/36.1, hot_rand 0/74). hot_rand DECISION: extension (c03 / c04 v5 + v6) merged 0 over 148 CPU-h -> KILL (rule: merged <= 2). Whole A/B: 357.6 CPU-h of tw_anneal@hot_rand, kernel gain 3, merged 0. slot_profiles elf-c03 / elf-c04 back to "tasks"; c03 / c04 v7 (launched 05:00 on tasks_hot, 36 hot_rand tasks each) run out, and later launches use tasks. Relaunched all five. Store 124,450 (submitted by the main session: rank 331 / 5,975, silver line 124,445).
- 2026-12-15 16:48 Harvested c01 v8, c02..c05 v7 (219.6 CPU-h): merged 1 (scored_0821 89->88 tw_rex@lin on c02). big_rand 0/64, mid_rand 0/45.3, hot_rand (last c03 / c04 tasks_hot runs) 0/27, lin / conv 1/~83. Relaunched all five on tasks. Store 124,444. Fleet total merged 13 / 1,955.9 CPU-h.
- 2026-12-15 16:53 Re-weighted profile tasks (main session's request; same slots, engines, compute): big_rand share 0.3 -> 0, mid_rand 0.15 -> 0.10 (probe). Dry run per kernel: 359 tasks = mid_rand 22 / 5.5 CPU-h, lin 137 / 22.0, conv_pure 83 / 11.3, conv_mul 117 / 14.3. Supply: 810 close lineages (<= 1 of best), 84 untried, 133 with <= 1 try; 418 pure puzzles, 176 with < 1 CPU-h of coverage, median 1.13 h. Applies from the next launches (~03:50 UTC).
- 2026-12-15 23:47 elf-t01 v3 (TPU) ran ~1 h (22:45-23:45) and ended cancelAcknowledged again (same Kaggle cut as v2 and the main account's 7 Dec run): 241.6 CPU-h, kernel gain 2 (build_tw@build 1, tw_live@big_rand 1), merged 0 (store already better), +40 lineages. Auto-relaunched as t01 v4 with only 11 tasks on 5 puzzles (the CPU kernels hold the rest). Store 124,441.
- 2026-12-16 04:48 Harvested c01 v9, c02..c05 v8 (219.5 CPU-h, last old-weight round): 0 merged (big_rand 0/61.5, mid_rand 0/48, lin 0/~65, conv 0/~45). First re-weighted launch: c01 v10 411 tasks (292 puzzles + 133 lineages), c02 v9 376 (184 + 192), then c03 / c04 / c05 v9 only 22 mid_rand tasks each: the first two kernels took the whole free lin / conv pool (busy puzzles are exclusive). Supply still large: 849 close lineages (124 untried), 418 pure puzzles (97 < 1 h, median 1.71 h). Proposed a per-kernel task cap to the main session. Store 124,438.
- 2026-12-16 04:52 Main session: max_tasks 150 in profile tasks (from the ~15:50 launches), big_rand stays 0. If lin / conv merge 0 over the next two harvests on the new weights (~440 CPU-h), the main session takes the fleet question back to the user.
- 2026-12-16 16:48 Harvested c01 v10, c02..c05 v9 (219.5 CPU-h, first round on the new weights, uneven launch): merged 0. lin 0/25.3, conv_pure + conv_mul 0/49.8, mid_rand 0/144.7 (c03-c05 cycled 22 puzzles). Relaunched with the 150-task cap: 150 tasks each on 101-139 puzzles + 25-64 lineages, every kernel mixed. Store 124,426.
- 2026-12-17 04:47 Harvested c01 v11, c02..c05 v10 (219.6 CPU-h, second round on the new weights, capped): merged 0. lin + conv 0 / ~140 CPU-h, mid_rand 0 / 78.9, fresh 0 / 1.1. Two-harvest total on the new weights: lin / conv 0 merged over ~215 CPU-h (main session's rule: take the fleet question to the user). Relaunch thin again: c01 v12 140 conv_mul tasks, c02..c05 v11 22 mid_rand each, 0 lin / conv_pure. Cause: the fleet's own arm-drop rule (drop_hours 60, drop_rate 0.02 merged per CPU-h) has now dropped every lin and conv_pure arm (e.g. tw_rex@lin 3 / 172.7 h = 0.017, tw_spare@lin 0 / 84.5, tw_anneal_s@conv_pure 0 / 76.6); only conv_mul arms (< 60 h) and mid_rand remain. Supply itself: 848 close lineages (84 untried), 418 pure puzzles (51 < 1 h, median 2.22 h). Store 124,422. Fleet total merged 13 / 2,857 CPU-h.
- 2026-12-17 04:50 Main session: keep drop_hours 60 / drop_rate 0.02 (no retuning); let the bandit retire the last arms; when none is left, launch nothing and keep harvest-only check-ins and dataset versioning. Fleet question put to the user. No GPU or TPU without the user's approval: TPU accel slot removed from the config, so elf-t01 is not relaunched after the queued v4 (can't be cancelled).

- 2026-12-17 16:46 UTC: harvested elf-c01 v12 and c02..c05 v11. Merged gain 0 over 219.6 CPU-h (conv_mul 0 / 26.3 h, mid_rand 0 / 191.9 h, fresh 0 / 1.4 h). Relaunched c01 v13 (139 tasks: tw_anneal_s@conv_mul 80, tw_rex@conv_mul 19, tw_anneal@conv_mul 18, tw_anneal@mid_rand 22) and c02..c05 v12 (22 mid_rand each). Fleet: merged 13 over 3,076.5 CPU-h. Store 124,415.
- 2026-12-17 17:50 UTC: mid_rand.share 0.10 -> 0 in profile tasks (main session's request; the fixed share bypassed the drop rule, tw_anneal@mid_rand 2 merged / ~780 CPU-h). Running c01 v13 and c02..c05 v12 finish and get harvested as usual; conv_mul continues until dropped.
- 2026-12-17 19:45 UTC: user: keep using all compute to improve the score. Drop rule off (drop_rate 0; the bandit still weights arms by merged rate), mid_rand.share back to 0.10, accel slots restored (elf-t01 TPU tasks_tpu, elf-g11 GPU tasks_gpu, elf-g12 GPU gpud2). Launched elf-g11 v5 (20 tasks, 3.2 h: the rest of this week's GPU quota). elf-g12 waits for the weekly quota reset.
- 2026-12-17 22:40 UTC: slowcool trial set up from main d7ecee94 (fleongg's slow-cooling annealer, Apache 2.0, LICENSE vendored). runner.py/queues.py diff checked additive (only the import line removed), fleet.py unchanged. Profile tasks_slowcool added; slot_profiles c01..c05 -> tasks_slowcool, effective at the relaunch after the current kernels (~04:50 UTC 18 Dec). GPU/TPU unchanged. sc.py exclude: 0 new fleongg puzzles; dryrun: 5 x 9 tasks, no overlap, T 3600 s. Kill test after round 1: gross merged <= 5 -> back to "tasks".
- 2026-12-18 04:46 UTC: harvested c01 v13 + c02..c05 v12 (tasks): merged +1 (scored_0085 85->84, tw_anneal@conv_mul) over 219.6 CPU-h. slowcool round 1 launched: c01 v14, c02..c05 v13, 9 puzzles each (45, no overlap), 11 h budget, ends ~15:50 UTC. Exclude refreshed (0 new). Fleet: merged 14 over 3,308.9 CPU-h. Store 124,314.
- 2026-12-18 15:46 UTC: slowcool round 1 harvested (c01 v14, c02..c05 v13): merged 17 over 201.6 CPU-h (c01 +8, c02 0, c03 +6, c04 +2, c05 +1), all 9/9 passes done per kernel. Kill test: CONTINUE (17 > 5). Round 2 launched 15:48 (c01 v15, c02..c05 v14), due ~02:50 UTC 19 Dec. Queue: done 45, running 45, left 419 (tier 1 left 6). Store 124,290. Fleet: merged 31 over 3,750.6 CPU-h.
- 2026-12-18 17:50 UTC: main session asks to hold g11/g12/t01 until it sends slowcool profiles for them (~02:50 UTC). accel_slots moved to accel_slots_held (no accel launches); elf-t01 v5 (queued) is still harvested when it ends, not relaunched.
- 2026-12-18 18:00 UTC: slowcool_accel.md sections 1-3 from main da821ef (blob ids matched; fleet.py/kapi.py unchanged). elf-g11 -> tasks_slowcool_gpu (budget 39600) back in accel_slots; elf-g12 removed; TPU entry still held. tasks_slowcool reheat_hi 3 -> 0 (new launches only). Dryrun g11: 9 tasks from scored_0270, invalid starts 0, T 3600 s, 89 KB. GPU launches after the 19 Dec 00:00 UTC quota reset.
- 2026-12-18 18:50 UTC: slowcool_accel.md 1b, 1c, 4.2 and 5 from main 32dcee5 (blob ids matched da821ef; diff --stat of fleet.py/kapi.py/engine/profiles empty). slot_profiles c01-c02 l12, c03-c04 l3, c05 l3ctl (from the round-2 harvest on). TPU entry -> tasks_slowcool_tpu (3900 s) in accel_slots; accel_slots_held empty. Dry runs: l12 14+14 (113/106 KB), l3 36+36 T 1200 s (116/112 KB), l3ctl 14 (95 KB), tpu 85 tasks T 1200 s on 224 workers, 145 KB; invalid starts 0 everywhere. elf-t01 v5 still queued; not cancelled (kapi has no cancel call).
- 2026-12-18 18:44 UTC: main chose option (b) (slowcool TPU under slug elf-t02 while t01 v5 is queued). Push refused by Kaggle: "Maximum batch TPU session count of 1 reached." Reverted to (a): TPU entry back to elf-t01; slowcool TPU launches after v5 is harvested.
- 2026-12-19 00:01 UTC: GPU quota reset; launched elf-g11 v6 [tasks_slowcool_gpu/gpu]: 9 tasks on 9 puzzles, budget 11.00 h (93 KB). elf-t01 v5 still queued (12.2 h).
- 2026-12-19 02:47 UTC: slowcool round 2 harvested (c01 v15, c02..c05 v14): merged 15 over 199.9 CPU-h (c01 +7, c02 +3, c03 +4, c04 +1, c05 0), 9/9 passes each. slowcool total merged 32 over 401.6 CPU-h. Round 3 launched 02:47: c01 v16 / c02 v15 l12 (14 each), c03 v15 l3 (36), c04 v15 l3 (27, g11 holds 9), c05 v15 l3ctl (14); due ~13:50 UTC. Store 124,267. Fleet merged 46 over 3,950.6 CPU-h.
- 2026-12-19 03:15 UTC: round-4 queue files from main 4a86b59; r4plan NOTES section 5 snippet applied (l12/l3/l3ctl/tpu -> queue_r4_*, tpu per_kernel 70, tasks_slowcool_gpu gets the l12 slowcool+engine). Dry runs: gpu 14 tasks from scored_0291,scored_0726, invalid 0, 107 KB; tpu 70 tasks from scored_0070, invalid 0, T 1200 s on 224 workers, 154 KB.
- 2026-12-19 09:46 UTC: harvested elf-g11 v6 (tasks_slowcool_gpu): merged +1 (scored_0259 98->97), 36.0 CPU-h. Relaunched elf-g11 v7: 14 tasks (queue_r4_L12), 108 KB. Store 124,189.
- 2026-12-19 12:46 UTC: elf-c04 v15 (tasks_slowcool_l3, 27 tasks) done early: merged 0, 38.4 CPU-h. Relaunched c04 v16 (l3, 36 tasks from queue_r4_L3, 102 KB). Store 124,185.
- 2026-12-19 13:46 UTC: round 3 harvested: c01 v16 l12 +2 (0861 146->144; kernel 3), c02 v15 l12 +5 (0644 130->127, 0838 129->128, 0528 121->120; kernel 7), c03 v15 l3 +1 (0879 96->95; 30 done, 1 partial, 5 not started), c05 v15 l3ctl +1 (0949 78->77; 10 done, 1 partial, 3 not started); with c04 v15 (0) round 3 merged 9 over 201.9 CPU-h. Round 4 relaunched 13:48: c01 v17 / c02 v16 l12 14 each, c03 v16 l3 36, c05 v16 l3ctl 14 (c04 v16 since 12:46). Store 124,176. Fleet merged 56 over 4,188.6 CPU-h.
- 2026-12-19 14:00 UTC: round-5 queue files from main 1041ffb; l12/gpu -> queue_r5_L12, l3 -> queue_r5_L3 (per_kernel 20, T 2400), l3ctl -> queue_r5_L3ctl, tpu -> queue_r5_tpu; live profiles equal the 1041ffb reference copies. Dry runs: l12 14+14, l3 20+20 T 2400, l3ctl 14, gpu 14, tpu 70; invalid starts 0.
- 2026-12-19 21:04 UTC: harvested elf-g11 v7 (gpu, l12 recipe): merged +1 (scored_0336 139->138), kernel 2, 42.1 CPU-h. Relaunched g11 v8 on queue_r5_L12: 14 tasks, budget 7.91 h (rest of weekly GPU quota), 104 KB. Store 124,168.
- 2026-12-19 22:46 UTC: round-4 l12 harvested early: c01 v17 +3 (0080 135->133, 0629 140->139), 33.4 CPU-h; c02 v16 0, 33.4 CPU-h. Relaunched c01 v18 / c02 v17 on queue_r5_L12 (14 each). Store 124,163. Fleet merged 60 over 4,297.5 CPU-h.
- 2026-12-19 23:46 UTC: c04 v16 (l3, T 1200) harvested: 0 over 42.5 CPU-h (35 done, 1 not started). Relaunched c04 v17 on queue_r5_L3: 20 tasks at T 2400 (100 KB).
- 2026-12-20 00:46 UTC: round 4 finished: c03 v16 (l3) +2 (0625 86->85, 0503 76->75), 43.4 CPU-h; c05 v16 (l3ctl) +2 (0672 50->48), 41.6 CPU-h. Round 4 total (c01..c05) merged 7 over ~194 CPU-h. Relaunched c03 v17 (r5 L3, 20 tasks) and c05 v17 (r5 L3ctl, 14). Store 124,158. Fleet merged 64 over 4,425.1 CPU-h.
- 2026-12-20 01:10 UTC: round-6 queue files from main f64194f; all 5 slowcool profiles -> queue_r6_*, l12/gpu per_kernel 14 -> 11; live profiles equal the f64194f reference copies. Dry runs: l12 11+11, l3 20+20 T 2400, l3ctl 14, gpu 11, tpu 70; invalid starts 0.
- 2026-12-20 04:57 UTC: harvested elf-g11 v8 (gpu, r5 L12, 7.9 h): merged +4 (0861 144->143, 0528 120->119, 0879 95->94, 0078 97->96), 30.0 CPU-h; passes done 6, partial 1, not started 7. GPU weekly quota used up; g11 relaunches after the 00:00 UTC Monday reset. Store 124,147. Fleet merged 68 over 4,455.1 CPU-h.
- 2026-12-20 05:05 UTC: round-6 queue files v2 from main 9d681eb (same names; profiles unchanged). Dry runs: l12 c01 11 (0861,0528,0350,...), c02 11 (0055,0105,...), l3 20+20 T 2400, l3ctl 14, tpu 70; invalid starts 0.
- 2026-12-20 09:46 UTC: round-5 l12 harvested: c01 v18 0 (43.6 CPU-h; 9 done, 2 partial, 3 not started), c02 v17 0 (42.4 CPU-h; 13 done, 1 gated, 1 not started). Relaunched c01 v19 / c02 v18 on queue_r6_L12 v2 (11 each). Store 124,140.
- 2026-12-20 10:47 UTC: c04 v17 (l3 T 2400) harvested: 0 over 42.9 CPU-h (17 done, 1 gated, 1 partial, 2 not started). Relaunched c04 v18 on queue_r6_L3 (20 tasks, 114 KB).
- 2026-12-20 11:46 UTC: round 5 finished: c03 v17 (l3 T 2400) +1 (0093 96->95), 42.1 CPU-h; c05 v17 (l3ctl) +3 (0588 125->122), 39.6 CPU-h. Round 5 total (c01..c05) merged 4 over ~211 CPU-h (+ g11 v8 +4). Relaunched c03 v18 (r6 L3, 20) and c05 v18 (r6 L3ctl, 14). All slots on round 6. Store 124,133. Fleet merged 72 over 4,665.8 CPU-h.
- 2026-12-20 18:46 UTC: elf-t01 v5 (old tasks_tpu) ran ~1-2 h after 53 h queued, cancelAcknowledged; kernel gain 2, merged 0, 239.9 CPU-h, 228 lineages updated (+20). Launched elf-t01 v6 [tasks_slowcool_tpu]: 70 tasks, budget 1.08 h, 149 KB.
- 2026-12-20 20:46 UTC: round-6 l12 harvested: c01 v19 +2 (0336 138->136; 11 done, 3 gated), 39.4 CPU-h; c02 v18 +1 (0193 112->111; 11 done, 2 gated), 40.4 CPU-h. Relaunched c01 v20 / c02 v19 (queue_r6_L12, 11 each). Store 124,128. Fleet merged 75 over 4,985.6 CPU-h.
- 2026-12-20 20:55 UTC: queue_r6_L3ctl / queue_r6_L12 updated from main 712d308 (5 repeats after gain at the head: 0336, 0193, 0588, 0078, 0093).
- 2026-12-20 21:46 UTC: c04 v18 (l3) +1 (0872 97->96), 43.2 CPU-h; c05 v18 (l3ctl) 0, 35.8 CPU-h (finished early). Relaunched c04 v19 (r6 L3, 20) and c05 v19 (r6 L3ctl 712d308, 14: repeats after gain first). Store 124,127.
- 2026-12-20 22:46 UTC: c03 v18 (l3) harvested; relaunched on r6 L3 (see fleet log).
- 2026-12-20 22:55 UTC: round-7 queue files from main a606474; tasks_slowcool_gpu -> queue_r7_L12 (matches reference); other profiles stay on r6. g11 dryrun: 11 tasks 0872,0079,0940,0259,0949,0861,0350,0838,0644,0672,0238, invalid 0, 99 KB.
- 2026-12-21 00:05 UTC: g11 did not relaunch: Kaggle GPU quota resets Saturday 00:00 UTC (not Monday); 28.2/30 h used, below min budget, so no GPU until Sat 26 Dec. ba5ff31 CPU plan held pending the main session's answer. Store 124,124.
- 2026-12-21 00:25 UTC: revised plan d41331d applied (replaces ba5ff31, which was never applied): rep16 profile (16 seeds, 5 per kernel, queue_r7_rep16b), l12 -> queue_r7_L12g, l3 -> queue_r7_L3f; slot_profiles c01/c05 -> tasks_slowcool_rep16, c02 l12, c03/c04 l3. Live l12/l3 matched references except queue_file. Dry runs: rep16 5 (0872,0079,0940,0259,0949), l12 11 (0861,...), l3 15+11 at T 2400; invalid 0.
- 2026-12-21 05:46 UTC: c01 v20 (l12) 0, 33.0 CPU-h (early). Relaunched c01 v21 [tasks_slowcool_rep16]: 5 tasks (90 KB). Store 124,119.
- 2026-12-21 06:46 UTC: c05 v19 (l3ctl, repeats first) +1 (0193 111->110), 30.8 CPU-h. Relaunched c05 v20 [rep16]: 5 tasks (91 KB). Store 124,118. Fleet merged 77.
- 2026-12-21 07:46 UTC: c02 v19 (l12 r6) 0, 38.4 CPU-h. Relaunched c02 v20 on queue_r7_L12g (11 tasks, 104 KB).
- 2026-12-21 08:46 UTC: c04 v19 (l3) +3 (0141 113->112, 0236 100->98), 42.6 CPU-h. Relaunched c04 v20 on queue_r7_L3f (16 tasks). Store 124,115. Fleet merged 80.
- 2026-12-21 08:52 UTC: queue_r7_L3f from main 4ad5ae5 (0141, 0236 repeats at head).
- 2026-12-21 09:46 UTC: c03 v19 (l3) 0, 43.6 CPU-h. Relaunched c03 v20 [l3] 5 tasks (0141/0236 repeats + freed filler). Store 124,114.
- 2026-12-21 14:46 UTC: c03 v20 (l3, 5) 0, 14.7 CPU-h (early). c03 idle: no eligible l3 tasks (intended). Store 124,110.
- 2026-12-21 14:55 UTC: queue_r7_rep16b from main c89f0c2 (0141, 0236 added at head); c03 slot profile -> tasks_slowcool_rep16.
- 2026-12-21 15:46 UTC: harvested c02 v20 (l12) 0 / 30.4 CPU-h; c04 v20 (l3) +1 (0360 114->113) / 26.4; c05 v20 (rep16) +1 (0588 122->121) / 32.0. c02, c04, c05 idle (no eligible tasks). Store 124,105. Fleet merged 82.
- 2026-12-21 16:10 UTC: rep64 profile + queue_r7_rep64 from main e9dc6c5; c02/c04/c05 -> tasks_slowcool_rep64 (1 puzzle each: 0588, 0360, 0193).
- 2026-12-21 16:15 UTC: queue_r7_rep64 from main 917d5ae (+0940, 0079); c01 and c03 slot profiles -> tasks_slowcool_rep64 (all five on rep64).
- 2026-12-21 16:46 UTC: c02 v21 (rep64, 0588) gated after 4 seeds in 25 min (all from start 0 = 143; best 127 vs record 121), 1.6 CPU-h. Reported to main; no change made. c02 v22 relaunched on 0079.
- 2026-12-21 16:55 UTC: rep64 gate off (seeds_first/gate_above null) and queue_r7_rep64 (0588 mp 6) from main c80d374.
- 2026-12-21 19:46 UTC: c03 v21 (rep16: 0141, 0236) 0, 15.2 CPU-h. Relaunched c03 v22 [rep64] 1 task.
- 2026-12-21 22:46 UTC: Kaggle HTTP 429 (Retry-After 5290 s) on exclude and dataset status; extra check-in scheduled 00:20 UTC. Store 124,099.
- 2026-12-21 23:46 UTC: c01/c04/c05 complete, but output download, dataset status and sc.py exclude all still HTTP 429 (Retry-After 2075 s, to ~00:21). Harvest and relaunch deferred to the 00:25 extra check-in. c02, c03 running; t01 queued.
- 2026-12-22 00:32 UTC: harvested rep64 c01 v22 (0940 111/111), c02 v22 (0079 127/127), c04 v21 (0360 113/113), c05 v21 (0193 110/110): all gain 0, 28.0 CPU-h each, 1 pass, 0 gated. Relaunch blocked: kernels/list and dataset still HTTP 429 (00:32, 00:35). c03 v22 (0588) running, t01 v6 queued. Store 124096.
- 2026-12-22 00:38 UTC: applied main 9203ae8: profile tasks_slowcool_p16 (rep64 with seeds 16, keep 2, per_kernel 5, queue_r8_p16.json, 24 items); c01, c02, c04, c05 -> p16; c03 stays rep64. Dry run (4 slots): [0860,0468,0885,0384,0038], [0878,0608,0609,0353,0290], [0900,0415,0530,0291,0673], [0708,0408,0920,0154,0229]; invalid starts 0; ~92-94 KB. Launch at 00:37 blocked by 429 on kernels/list.
- 2026-12-22 00:47/00:52 UTC: polls still HTTP 429 on kernels/list and dataset; p16 not launched; c03 v22 running, t01 queued. Extra check-in 01:30.
- 2026-12-22 01:30/01:35 UTC: kernels/list and dataset status still HTTP 429 (Retry-After header says 10 s, but every retry is refused); p16 still not launched. Kernel status works.
- 2026-12-22 01:46/01:51 UTC: still HTTP 429 on kernels/list and dataset status (3 h); p16 not launched. c03 v22 running, t01 queued. Store 124096.
- 2026-12-22 02:48 UTC: 429s cleared. Harvested c03 v22 rep64 (0588 121/121, gain 0, 28.0 CPU-h); dataset versioned (124096); launched p16 c01 v23 [0038,0384,0468,0860,0885], c02 v23 [0290,0353,0608,0609,0878], c04 v22 [0291,0415,0530,0673,0900], c05 v22 [0154,0229,0408,0708,0920], 11.00 h budget each. c03 idle on rep64 (no tasks), as planned.
- 2026-12-22 02:56 UTC: per main, c03 -> tasks_slowcool_p16; launched elf-c03 v23: 4 tasks [0206,0350,0694,0739], 11.00 h budget (after two more 429s at 02:51, 02:53). All five CPU slots now on p16.
- 2026-12-22 03:46 UTC: all five p16 kernels running, t01 queued; peer sync 124096 -> 124091 (5 puzzles).
- 2026-12-22 04:46 UTC: five p16 kernels running, t01 queued; dataset status HTTP 429 (no launch needed). Store 124091. Note: 0154 (c05) and 0885 (c01) improved by peer while those kernels run.
- 2026-12-22 05:46 UTC: elf-t01 v6 (tasks_slowcool_tpu, 70) is complete; output download HTTP 429 at 05:46, 05:49, 05:52, 05:54 (dataset status too). Harvest at the next check-in. Five p16 kernels running. Store 124091.
- 2026-12-22 06:46/06:50 UTC: t01 v6 output download and dataset status still HTTP 429; five p16 kernels running. Store 124091.
- 2026-12-22 07:46 UTC: t01 v6 output and dataset status still HTTP 429; five p16 kernels running; peer sync 124091 -> 124084 (6 puzzles).
- 2026-12-22 08:46 UTC: t01 v6 output and dataset status still HTTP 429 (4th hour); five p16 kernels running; peer sync 124084 -> 124083.
- 2026-12-22 09:46 UTC: t01 output and dataset status still HTTP 429; five p16 kernels running; peer sync 124083 -> 124082.
- 2026-12-22 10:46 UTC: c03 v23 (p16, 4 puzzles) complete (~7.8 h, near its 4-puzzle plan); output download HTTP 429, as for t01; dataset status 429. c01, c02, c04, c05 running. Store 124081.
- 2026-12-22 11:46 UTC: 429s cleared for outputs. Harvested c03 v23 p16 (gain 0, 27.4 CPU-h; 0739 137/134, 0206 140/138, 0694 142/138, 0350 48/48) and t01 v6 tasks_slowcool_tpu (merged +4: 0871 99->98, 0618 97->95, 0812 92->91; 93.0 CPU-h, 36.7 min run, 70 passes, 2 gated). t01 not relaunched: queue_r6_tpu exhausted (dryrun 'no tasks'). Dataset versioned 124077; peer sync -> 124076.
- 2026-12-22 11:58 UTC: applied main 0b5d95f: queue_r9_tpu.json (143) and tasks_slowcool_tpu profile (queue r9, per_kernel 100, gate off). Dry run t01 100 tasks (0028,0529,0792,0869,0888,0995,0738,0011 ...), 100 two starts, invalid 0, 203 KB; t02 43. Launched elf-t01 v7 at 11:58:17 (100 tasks, 1.08 h budget).
- 2026-12-22 12:46 UTC: harvested p16 c04 v22 (kernel +1: 0900 145 vs launch record 146, merged 0 - peer had already improved 0900; 36.2 CPU-h) and c05 v22 (kernel +2, merged +1: 0408 141->140; 0154 140 vs 141 not merged, peer already lower; 36.8 CPU-h). No tasks for c04/c05. c01, c02 running; t01 v7 queued. Peer sync -> 124072.
- 2026-12-22 13:46/13:51 UTC: c01 v23, c02 v23 complete; output download, dataset status and kernels/list HTTP 429 again. Harvest pending; extra retry 14:30.
- 2026-12-22 14:30/14:35 UTC: c01/c02 output, dataset status, kernels/list still HTTP 429. Next try 14:46 hourly.
- 2026-12-22 14:37 UTC: applied main 94b8488: queue_r9_rep.json (7) and profile tasks_slowcool_rep9 (p16 settings, queue r9_rep, per_kernel 2); all five CPU slots -> rep9. Dry run: c01 0900,0154; c02 0408,0871; c03 0618,0812; c04 0360; c05 no tasks; invalid 0; 86-87 KB. Launch blocked by 429 at 14:37.
- 2026-12-22 14:46/14:50 UTC: still HTTP 429 on output, dataset, kernels/list; c01/c02 unharvested, rep9 not launched. Extra retry 15:20.
- 2026-12-22 15:20/15:24 UTC: still HTTP 429; c01/c02 unharvested, rep9 not launched.
- 2026-12-22 15:46 UTC: 429 cleared. Harvested p16 c01 v23 (kernel +8, merged +7: 0468 142->138, 0038 134->131; 0860 127/128 not merged, store already lower; 38.0 CPU-h) and c02 v23 (0, 37.4 CPU-h). Dataset versioned 124065. Launched rep9: c01 v24 [0154,0900], c02 v24 [0408,0871], c03 v24 [0618,0812], c04 v23 [0360]; c05 no tasks.
- 2026-12-22 15:51 UTC: queue_r9_rep.json from main 319ddd7 (10 items, +0468,0038,0860). Launched elf-c05 v23 rep9 [0038,0468] (87 KB). 0860 waits for the next free slot.
- 2026-12-22 15:57 UTC: applied main 68e2f27: queue_r9_p8.json (8) and profile tasks_slowcool_p8 (p16 with seeds 8, per_kernel 8, queue r9_p8); c04 -> p8 (takes effect after c04 v23 harvest ~18:00). Dry run: 8 tasks 0885,0157,0332,0049,0140,0194,0407,0605, +1/1/2/1/1/3/2/1%, invalid 0, 99 KB.
- 2026-12-22 16:20 UTC: queue_r9_p8.json from main d34609a (0049 first, starts [140,138]); peer sync 124065 -> 124057 (7 puzzles). Dry run p8: 0049,0885,0157,0332,0140,0194,0407,0605, invalid 0, 98 KB.
- 2026-12-22 16:46 UTC: five rep9 kernels running, t01 v7 queued; store 124057.
- 2026-12-22 18:01/18:04 UTC: c04 v23 (0360) complete; output download and dataset status HTTP 429; harvest and p8 relaunch pending. Extra retry 18:35.
- 2026-12-22 18:35/18:39 UTC: peer sync 124057 -> 123957 (100 puzzles). c04 output download and dataset status still HTTP 429; p8 relaunch pending. p8 dry run unchanged (8 tasks, invalid 0).
- 2026-12-22 18:50 UTC: harvested c04 v23 rep9 (0360 113/113, gain 0, 7.6 CPU-h); dataset versioned 123957; 18:55 launched c04 v24 p8 [0049,0140,0157,0194,0332,0407,0605,0885] (98 KB) after a 429 on kernels/list.
- 2026-12-22 20:02 UTC: rep9 c01 v24, c02 v24, c03 v24, c05 v23 complete; output downloads and dataset status HTTP 429 (19:55, 20:02). Peer sync 123957 -> 123856 (71 puzzles). Extra retry 20:35. c04 v24 p8 running, t01 v7 queued.
- 2026-12-22 20:08 UTC: applied main d8d67fb: queue_r9_p8b.json (24) and tasks_slowcool_p8b (= p8 with queue r9_p8b); c01, c02, c03 -> p8b, c05 rep9, c04 p8. Dry run: c01 0609,0047,0090,0148,0257,0265,0324,0335; c02 0349,0375,0508,0576,0671,0706,0742,0876; c03 0991,0172,0179,0287,0314,0374,0440,0571; invalid 0, 102-103 KB. Poll 20:08 still 429.
- 2026-12-22 20:35/20:39 UTC: four rep9 output downloads and dataset status still HTTP 429; peer sync -> 123855. Next try 20:46 hourly.
- 2026-12-22 20:46/20:50 UTC: still HTTP 429 on four rep9 output downloads and dataset status. Extra retry 21:20.
- 2026-12-22 21:20/21:24 UTC: still HTTP 429 on four rep9 outputs and dataset status. Next try 21:46 hourly.
- 2026-12-22 21:46 UTC: 429 cleared for outputs. Harvested rep9 c01 v24 (0900 147/145, 0154 141/140; 0, 15.2 CPU-h), c02 v24 (+1: 0871 98->97; 14.6 CPU-h), c03 v24 (0618 95/95, 0812 92/91; 0, 15.2), c05 v23 (0468 140/138, 0038 135/131; 0, 13.4). Dataset versioned 123854. After 429s on kernels/list at 21:48, 21:52, 21:55: launched 21:58 c01 v25 p8b [0047,0090,0148,0257,0265,0324,0335,0609], c02 v25 p8b [0349,0375,0508,0576,0671,0706,0742,0876], c03 v25 p8b [0172,0179,0287,0314,0374,0440,0571,0991], c05 v24 rep9 [0860].
- 2026-12-22 22:46 UTC: all five CPU kernels running, t01 v7 queued; peer sync -> 123852.
- 2026-12-22 23:46 UTC: all five CPU kernels running, t01 v7 queued; peer sync -> 123848; dataset versioned. Extra check 00:30 for c05.
- 2026-12-23 00:30/00:34 UTC: c05 v24 (0860) complete; output download HTTP 429. Harvest at next check-in; c05 stays idle by plan.
- 2026-12-23 00:46 UTC: harvested c05 v24 rep9 (0860 128/127, gain 0, 7.6 CPU-h); c05 idle (no tasks) awaiting main's queue.
- 2026-12-23 00:48 UTC: applied main 59ec102: queue_r9_p8c.json (8) and tasks_slowcool_p8c (= p8b with queue r9_p8c); c05 -> p8c. Dry run 0062,0380,0242,0582,0622,0662,0712,0759, invalid 0, 101 KB. Launched c05 v25 p8c [0062,0242,0380,0582,0622,0662,0712,0759].
- 2026-12-23 01:46 UTC: all five CPU kernels running, t01 v7 queued; store 123848.
- 2026-12-23 02:46 UTC: all five CPU kernels running, t01 v7 queued; store 123848.
- 2026-12-23 03:46 UTC: harvested c04 v24 p8 (kernel +3, merged +2: 0885 143->141; 31.0 CPU-h); dataset versioned 123846; c04 idle (no tasks) awaiting main's queue.
- 2026-12-23 03:50 UTC: applied main 0a54467: queue_r9_p8d.json (8) and tasks_slowcool_p8d (= p8b with queue r9_p8d); c04 -> p8d. Dry run 0802,0827,0998,0215,0965,0224,0839,0660, invalid 0, 102 KB. Launched c04 v25 [0215,0224,0660,0802,0827,0839,0965,0998].
- 2026-12-23 04:46 UTC: all five CPU kernels running, t01 v7 queued; peer sync -> 123840.
- 2026-12-23 05:46 UTC: c01-c03 v25 (p8b) complete (~7.8 h); output downloads and dataset status HTTP 429. Extra retry moved to 06:20.
- 2026-12-23 06:20 UTC: harvested p8b c01 v25 (0, 28.6 CPU-h), c02 v25 (+1: 0349 158->157; 28.0), c03 v25 (0, 28.1). No tasks for c01-c03 (held for main's queues). Dataset status and kernels/list HTTP 429.
- 2026-12-23 06:40 UTC: applied main 202a3df: queue_r9_cpu.json (24) and tasks_slowcool_r9cpu (= p8b with queue r9_cpu); c01-c03 -> r9cpu. Dry run matched (invalid 0). After 429s at 06:32, 06:36: launched c01 v26 [0426,0541,0756,0841,0878,0929,0950,0994], c02 v26 [0009,0233,0617,0822,0858,0928,0975,0976], c03 v26 [0134,0487,0515,0630,0637,0650,0957,0981]. Dataset versioned 123837.
- 2026-12-23 06:46 UTC: all five CPU kernels running, t01 v7 queued.
- 2026-12-23 07:46/07:50 UTC: c05 v25 (p8c) complete; output download and dataset status HTTP 429. Peer sync -> 123834. Extra retry 08:20.
- 2026-12-23 08:20/08:24 UTC: c05 v25 output download still HTTP 429; next try 08:46 hourly.
- 2026-12-23 08:46/08:50 UTC: c05 v25 output download still HTTP 429; peer sync -> 123833; c01-c04 running.
- 2026-12-23 09:20/09:24 UTC: c05 v25 output download still HTTP 429; next try 09:46 hourly.
- 2026-12-23 09:46/09:50 UTC: c05 v25 output download still HTTP 429; peer sync -> 123832; c01-c04 running.
- 2026-12-23 10:20/10:24 UTC: c05 v25 output download still HTTP 429; next try 10:46 hourly (c04 due ~11:10).
- 2026-12-23 10:46/10:50 UTC: t01 v7 (TPU, 100) has run and is complete; its output download and c05 v25's still HTTP 429 (dataset status too). c04 due ~11:10. Extra retry 11:20.
- 2026-12-23 11:20/11:24 UTC: c05 v25 and t01 v7 output downloads still HTTP 429; c04 v25 still running. Next try 11:46 hourly.
- 2026-12-23 11:46/11:50 UTC: c05 v25 and t01 v7 downloads still HTTP 429 (c05 4 h); c04 v25 still running; peer sync -> 123830. Extra retry 12:20.
- 2026-12-23 12:20/12:24 UTC: c04 v25 now complete too; c04, c05, t01 output downloads all HTTP 429. Next try 12:46 hourly.
- 2026-12-23 12:46/12:50 UTC: c04, c05, t01 output downloads still HTTP 429. Extra retry 13:20.
- 2026-12-23 13:20/13:24 UTC: c04, c05, t01 downloads still HTTP 429. Next try 13:46 hourly (c01-c03 due ~14:00).
- 2026-12-23 13:46/13:50 UTC: c04, c05, t01 downloads still HTTP 429 (c05 6 h); c01-c03 still running; peer sync -> 123829. Extra retry 14:20.
- 2026-12-23 14:24 UTC: harvested c04 v25 p8d (+2: 0965 176->174; 31.0 CPU-h), c05 v25 p8c (+1: 0062 133->132; 26.8), t01 v7 TPU (+1: 0604 104->103; 146.5 CPU-h, 52.8 min, 100 passes, 0 gated). Launched t01 v8 [tasks_slowcool_tpu] 23 tasks [0019,0091,0130,0149,0196,0212,0250,0289,0387,0388,0393,0409,0425,0473,0564,0566,0818,0892,0901,0926,0937,0958,0971]. c04/c05 idle. Store 123824. Dataset version and kernels/list 429.
- 2026-12-23 14:30 UTC: applied main aa95b26: queue_r9_fill.json (16) and tasks_slowcool_fill (= p8b with queue r9_fill); c04, c05 -> fill. Dry run matched (0458,0363,0083,0502,0504,0098,0829,0875 / 0040,0725,0594,0033,0037,0074,0111,0119; invalid 0). Launched c04 v26 [0083,0098,0363,0458,0502,0504,0829,0875]. c05 blocked: the fleet counted t01 v8 as a CPU session because its metadata lookup hit 429 and was cached as 'cpu?'; removed that cache entry (now 'tpu'), then the c05 push failed with a Kaggle server error ('error saving entity changes'); fleet backs off 30 min, retry ~15:05.
- 2026-12-23 14:46 UTC: c01-c03 v26, c04 v26 running; c05 in push_failed backoff (retry 15:05); t01 v8 queued. Store 123824.
- 2026-12-23 15:12 UTC: after 429s on kernels/list at 15:05, 15:08: launched c05 v26 fill [0033,0037,0040,0074,0111,0119,0594,0725] (105 KB). All five CPU slots busy; t01 v8 queued.
- 2026-12-23 15:54 UTC: harvested r9cpu c01 v26 (0, 32.2 CPU-h), c02 v26 (0, 35.2), c03 v26 (0, 35.2); all held (no tasks). Peer sync -> 123822, dataset versioned.
- 2026-12-23 15:56 UTC: applied main 32910ae: queue_r9_fill2.json (12) and tasks_slowcool_fill2 (= p8b with queue r9_fill2, per_kernel 4); c01-c03 -> fill2. Dry run matched (invalid 0). Launched c01 v27 [0054,0204,0251,0268], c02 v27 [0319,0328,0373,0400], c03 v27 [0403,0424,0438,0448].
- 2026-12-23 16:46 UTC: all five CPU kernels running, t01 v8 queued.
- 2026-12-23 17:46 UTC: all five CPU kernels running, t01 v8 queued.
- 2026-12-23 18:46 UTC: all five CPU kernels running, t01 v8 queued.
- 2026-12-23 20:01 UTC: harvested fill2 c03 v27 (0, 14.1 CPU-h) and c02 v27 (0, 14.8); held. c01 v27 still running. Dataset versioned 123810.
- 2026-12-23 20:06 UTC: copied main c635aa2 (queue_r9_gap.json 19, tasks_slowcool_gap). Dry run matches the expected blocks (invalid 0). NOT launched: the profile puts resume_above 0 under 'slowcool', but runner.py SlowCool reads opt('resume_above') from the engine dict (engines[0]), which still has resume_above 2, so the new setting would have no effect. Slot profiles left on fill2/fill (empty queues, nothing launches) until main confirms.
- 2026-12-23 20:05 UTC: applied main 09cceee (gap profile fixed: engines[0].resume_above 0). Diff vs p8b: queue_file, per_kernel 8->4, engines[0].resume_above 2->0. All five slots -> tasks_slowcool_gap. Dry run unchanged. Launched c02 v28 [0049,0609,0673,0756], c03 v28 [0105,0275,0606,0936]; c01, c04, c05 take the next blocks as they free.
- 2026-12-23 20:46/20:50 UTC: c01 v27 (fill2) complete; output download HTTP 429 (dataset too). Peer sync -> 123807. Extra retry 21:20.
- 2026-12-23 21:22 UTC: harvested c01 v27 fill2 (0, 15.2 CPU-h); dataset versioned 123807; launched c01 v28 gap [0016,0110,0117,0508] (92 KB).
- 2026-12-23 21:46 UTC: harvested c04 v26 fill (kernel +3, merged +1: 0363 138->137; 28.0 CPU-h); launched c04 v27 gap [0441,0442,0482,0497]. c05 v26 running.
- 2026-12-23 22:46 UTC: all five CPU kernels running (c05 v26 still at 7.6 h); t01 v8 queued; peer sync -> 123802; dataset versioned. Extra check 23:15 for c05.
- 2026-12-23 23:17 UTC: harvested c05 v26 fill (0, 30.0 CPU-h); launched c05 v27 gap [0915,0964,0979] (90 KB). All gap blocks launched.
- 2026-12-23 23:46 UTC: all five gap kernels running, t01 v8 queued. Extra check 00:35 for c02/c03.
- 2026-12-23 23:47 UTC: harvested gap c02 v28 (+1: 0756 135->134; 14.0 CPU-h) and c03 v28 (0; 12.8 CPU-h), early (~3.7 h) because resume_above 0 skips B when no seed is at the record at the cut (log 'pass rules: ... resume seeds at most 0 above'; stats resume_above 0). c02/c03 held. Peer sync -> 123798.
- 2026-12-23 23:51 UTC: applied main cad31a2: queue_r9_p9 (4), queue_r9_short (24), profiles tasks_slowcool_p9 (= gap with queue r9_p9) and tasks_slowcool_short (= gap with queue r9_short, per_kernel 24, cool_s 900/900, end_repair_s 120). c02 -> p9, c03 -> short; c01/c04/c05 stay gap (queue exhausted). Dry runs matched. Launched c02 v29 p9 [0407,0426,0520,0875] (91 KB) and c03 v29 short 24 tasks (141 KB).
- 2026-12-24 00:46 UTC: all five CPU kernels running (c01/c04/c05 gap, c02 p9, c03 short); t01 v8 queued; peer sync -> 123796.
- 2026-12-24 01:46/01:50 UTC: gap c01 v28, c04 v27, c05 v27 complete; output downloads and dataset status HTTP 429. Slots hold (gap queue exhausted). Peer sync -> 123794. Extra retry 02:20.
- 2026-12-24 01:56 UTC: applied main 4baad91: queue_r9_p10 (4), queue_r9_short2 (39), tasks_slowcool_p10 (= gap with queue r9_p10), tasks_slowcool_short2 (= short with queue r9_short2, per_kernel 20). c01 -> p10, c04/c05 -> short2. Dry runs matched (p10 0332,0363,0606,0991; short2 20 tasks 0322..0507 and 19 tasks 0634..0481; invalid 0). Launch waits on the c01/c04/c05 harvests (downloads HTTP 429 at 01:52, 01:55); retry 02:20.
- 2026-12-24 02:22 UTC: harvested gap c01 v28 (+2: 0117 176->174; 15.2 CPU-h), c04 v27 (0; 12.8), c05 v27 (0; 9.6). Dataset versioned 123790. Launched c01 v29 p10 [0332,0363,0606,0991], c04 v28 short2 (20), c05 v28 short2 (19).
- 2026-12-24 02:46 UTC: all five CPU kernels running, t01 v8 queued.
- 2026-12-24 03:46 UTC: harvested c02 v29 p9 (0, 12.8 CPU-h); c02 held. Peer sync -> 123789, dataset versioned.
- 2026-12-24 03:50 UTC: applied main 6fcdd9f: queue_r9_p11 (3) and tasks_slowcool_p11 (= gap with queue r9_p11); c02 -> p11. Dry run matched. Launched c02 v30 [0257,0273,0609] (89 KB).
- 2026-12-24 04:46 UTC: all five CPU kernels running, t01 v8 queued; peer sync -> 123786.
- 2026-12-24 05:46/05:50 UTC: c01 v29 p10 and c03 v29 short complete; output downloads and dataset status HTTP 429. Peer sync -> 123784. Extra retry 06:20.
- 2026-12-24 06:20/06:24 UTC: c01 v29, c03 v29 and now c04 v28 (short2) complete; output downloads HTTP 429. Next try 06:46 hourly.
- 2026-12-24 06:46/06:50 UTC: all five CPU kernels complete (c01 v29, c02 v30, c03 v29, c04 v28, c05 v28); every output download and dataset status HTTP 429. Extra retry 07:20.
- 2026-12-24 07:20/07:24 UTC: all five CPU output downloads still HTTP 429. Next try 07:46 hourly.
- 2026-12-24 07:46/07:50 UTC: five CPU output downloads still HTTP 429 (2 h). Extra retry 08:20.
- 2026-12-24 08:21/08:25 UTC: five CPU output downloads still HTTP 429. Next try 08:46 hourly.
- 2026-12-24 08:46/08:50 UTC: five CPU output downloads still HTTP 429 (3 h); peer sync -> 123783. Extra retry 09:20.
- 2026-12-24 09:20/09:24 UTC: five CPU output downloads still HTTP 429 (3.5 h). Next try 09:46 hourly.
- 2026-12-24 09:46/09:50 UTC: five CPU output downloads still HTTP 429 (4 h); peer sync -> 123775. Extra retry 10:20.
- 2026-12-24 10:20/10:24 UTC: five CPU output downloads still HTTP 429 (4.5 h). Next try 10:46 hourly.
- 2026-12-24 10:46/10:50 UTC: five CPU output downloads still HTTP 429 (5 h); peer sync -> 123773. Extra retry 11:20.
- 2026-12-24 11:20/11:24 UTC: five CPU output downloads still HTTP 429 (5.5 h). Next try 11:46 hourly.
- 2026-12-24 11:46/11:50 UTC: five CPU output downloads still HTTP 429 (6 h). Extra retry 12:20.
- 2026-12-24 12:20/12:24 UTC: five CPU output downloads still HTTP 429 (6.5 h). Next try 12:46 hourly.
- 2026-12-24 12:46/12:50 UTC: five CPU output downloads still HTTP 429 (7 h). Dropping the extra :20 retries (fewer API calls may help the limit clear); hourly continues.
- 2026-12-24 13:46 UTC: check-in. Peer sync 0 (store 123773). Poll twice (13:46, 13:50): all five output downloads and dataset status still HTTP 429 (block since 05:46). Slots held, nothing launched.
- 2026-12-24 14:46 UTC: 429 block cleared. Harvested c01 v29 (0, 12.8 h), c02 v30 (kernel +1 on 0609, merged 0: store already 133 from a public merge, 10.2 h), c03 v29 (0, 19.7 h), c04 v28 (0, 16.0 h), c05 v28 (+1 merged: 0481 172->171, 15.7 h). Store 123772, dataset versioned. Short-class headers confirmed T 900 s with the planned counts. All CPU slots idle until main sends queues. [SC] report sent to main.
- 2026-12-24 14:55 UTC: applied main 94d8426 (profiles p12, nm; diffs and dry runs match). Launched c01 v30, c02 v31, c03 v30 [p12: 4/4/3 puzzles] and c04 v29, c05 v29 [nm: 8/8]. Reported to main.
- 2026-12-24 15:46 UTC: check-in. Peer sync +2 (0083, 0629; store 123770). All five CPU kernels running (0.8 h). t01 v8 still queued. No harvest.
- 2026-12-24 16:46 UTC: check-in. Peer 0 (store 123770, dataset versioned). All five CPU kernels running (1.9 h); t01 v8 queued.
- 2026-12-24 17:46 UTC: check-in. Exclude 0 new. Peer +1 (0242; store 123769). All five CPU kernels running (2.8 h); t01 v8 queued.
- 2026-12-24 18:46 UTC: peer +3 (store 123765). Harvested c02 v31 (0, 14.0 h) and c03 v30 (0, 10.2 h); both idle for main queues. c01, c04, c05 running. Report sent.
- 2026-12-24 18:52 UTC: applied main f762085 (p13; diff and dry run match). Launched c02 v32 and c03 v31 [p13, 4 puzzles each]. Reported.
- 2026-12-24 19:46 UTC: harvested c01 v30 (kernel +3, merged +1: 0275 133->132; 0629/0083 equal earlier peer records), 14.6 h; store 123764. c01 idle for main queue. t01 v8 now running. Report sent.
- 2026-12-24 19:50 UTC: applied main e074bce (p14; diff and dry run match). Dataset versioned 123764. Launched c01 v31 [p14: 0442,0497,0964,0992]. Reported.
- 2026-12-24 20:46 UTC: harvested TPU t01 v8 (23 puzzles, 0 gain, 33.3 CPU-h; every puzzle tied its record). Slot idle. CPU kernels all running. Report sent.
- 2026-12-24 20:50 UTC: applied main d9dec56 (tpu2; diff and dry run match). TPU accel_slots profile also set to tasks_slowcool_tpu2 (accel slots ignore slot_profiles). Launched t01 v9 [tpu2, 34 gap puzzles, 1.08 h]. Reported.
- 2026-12-24 21:46 UTC: check-in. Peer +2 (0411, 0671; store 123761, dataset versioned). CPU kernels running; t01 v9 queued.
- 2026-12-24 22:46 UTC: harvested c03 v31 [p13]: 0 gain, 13.2 h, ended at 3.3 h; 27 of 32 A seeds returned None at the cut (0748, 0840, 0581 all None; 0207 partly). Reported as an anomaly. c03 idle. Others running; t01 v9 queued.
- 2026-12-24 22:49 UTC: applied main 46ba103 (nm2; diff and dry run match). Launched c03 v32 [nm2, 8 puzzles]. Main rule: no slowcool queues at records 200+ (A seeds return None). Report None counts for c02 v32, c01 v31, t01 v9 at harvest.
- 2026-12-24 23:46 UTC: harvested c01 v31 (0, 13.0 h; 0992 8/8 None) and c02 v32 (0, 15.2 h; 0 None, 0580 tied 203). Both idle for main queues. Report sent.
- 2026-12-24 23:48 UTC: applied main d3875e9 (nm3; diff and dry run match). Launched c01 v32 [nm3, 5] and c02 v33 [nm3, 4]. Reported.
- 2026-12-25 00:46 UTC: check-in. c04 v29 and c05 v29 complete but output downloads 429 (00:46, 00:50); extra retry set for 01:20. Others running; t01 v9 queued. Peer 0 (store 123761).
- 2026-12-25 01:20 UTC: harvested c04 v29 (0, 34.6 h) and c05 v29 (0, 35.2 h); 0 None; all 16 puzzles tied the record. Both idle for main queues. Report sent.
- 2026-12-25 01:25 UTC: main killed the near-miss class; c04/c05 held idle. GPU: applied main 143a359 (tasks_gpud2b; diff matches), elf-g accel profile -> tasks_gpud2b for the Sat 26 Dec 00:00 UTC quota reset (dry build 92 tasks, 112-149, 9.2 h). Kill rule: first session 0 merged -> stop GPU.
- 2026-12-25 01:46 UTC: check-in. Peer 0 (store 123761). c01/c02/c03 running; c04/c05 idle by design; t01 v9 queued; g11 waits for Sat reset.
- 2026-12-25 02:46 UTC: check-in. Peer +2 (0224, 0379; store 123759, dataset versioned). c01-c03 running; t01 v9 still queued (6 h); c04/c05 idle by design.
- 2026-12-25 03:46 UTC: harvested c02 v33 [nm3] (0, 14.6 h, 0 None; three ties). c02 idle. c01, c03 running; t01 v9 queued 7 h. Report sent.
- 2026-12-25 04:46 UTC: harvested c01 v32 [nm3] (0, 17.8 h, 0 None). c01 idle; only c03 running; t01 v9 queued 8 h. Report sent.
- 2026-12-25 05:46 UTC: check-in. Peer 0 (store 123759). c03 running (7 h); t01 v9 queued 9 h; other slots idle by design.
- 2026-12-25 06:46 UTC: g11 v9 [tasks_gpud2b] launched early (95 tasks, 11 h): the quota API call failed (429 on kernels/list same cycle) and the fallback ISO-week count missed this quota week's 28.2 h, so only ~1.8 GPU-h is really left; Kaggle should cut it short. No cancel. Reported to main; plan: park the elf-g profile after it ends, restore after Sat 00:00.
- 2026-12-25 06:52 UTC: parked elf-g accel profile at tasks_slowcool_gpu (no tasks) so g11 cannot relaunch before the reset; restore tasks_gpud2b just after Sat 26 Dec 00:00 UTC.
- 2026-12-25 07:46 UTC: peer +3 (0224, 0258, 0787; store 123756). c03 v32 complete but download 429 (07:46, 07:50); dataset and kernels/list also 429. Extra retry set for 08:20. g11 v9 running (1 h); t01 v9 queued 11 h.
- 2026-12-25 08:20 UTC: extra retry: c03 download, dataset and kernels/list still 429. Next try 08:46.
- 2026-12-25 08:28 UTC: applied main 45a53e8 (p15: 0224 at 164; diff and dry run match); c01 -> tasks_slowcool_p15. Launch blocked: kernels/list 429 (08:23, 08:27). c03 harvest also blocked. Reported.
- 2026-12-25 08:46 UTC: still 429 on output/dataset/kernels-list (08:46, 08:50); c01 p15 launch and c03 harvest pending. Extra retry 09:20. g11 v9 running 2.1 h (longer than the ~1.8 h quota left; Kaggle has not stopped it yet); t01 v9 queued 12 h.
- 2026-12-25 09:20 UTC: extra retry, still 429 on all three calls. c01 launch and c03 harvest pending; 09:46 tries again.
- 2026-12-25 09:46 UTC: 429 block continues (2 h). c01 launch and c03 harvest pending; hourly-only retries from now. g11 v9 running 3.1 h; t01 v9 queued 13 h.
- 2026-12-25 10:46 UTC: 429 block cleared (07:46-10:46). Peer +1 (0265; store 123755, dataset versioned). Harvested c03 v32 [nm2] (0, 34.0 h, 0 None; floor ties). Launched c01 v33 [p15: 0224]. g11 v9 running 4.0 h; t01 v9 queued 14 h. Report sent.
- 2026-12-25 11:46 UTC: check-in. Peer 0 (store 123755). c01 v33 running (1 h); g11 v9 running 5.0 h; t01 v9 queued 15 h.
- 2026-12-25 12:46 UTC: c01 v33 [p15, 0224] complete but download 429 (12:46, 12:50); kernels/list 429 too. Extra retry 13:20. g11 v9 running 6.1 h; t01 v9 queued 16 h. Peer 0 (store 123755).
- 2026-12-25 13:20 UTC: extra retry, c01 download and kernels/list still 429. 13:46 tries again.
- 2026-12-25 13:50 UTC: harvested c01 v33 [p15: 0224] (0, 4.4 h, 0 None; 4 seeds tied 164). All CPU slots idle. g11 v9 running 7.1 h; t01 v9 queued 17 h. Report sent.
- 2026-12-25 14:46 UTC: check-in. Peer 0 (store 123755). All CPU idle. g11 v9 running 8.1 h (now counts as the gpud2b test session under main's rule); t01 v9 queued 18 h.
- 2026-12-25 15:46 UTC: check-in. Peer +1 (0508; store 123754, dataset versioned). CPU idle. g11 v9 running 9.0 h; t01 v9 queued 19 h.
- 2026-12-25 16:20 UTC: applied main cf05e06 (p16: 0265 at 172; diff and dry run match). Peer +1 (0648; store 123753). Launched c01 v34 [p16]. c02-c05 held idle for main's round 18 (200+ slowcool fix). Status calls 429 this poll.
- 2026-12-25 16:46 UTC: check-in. Peer 0 (store 123753). Kernel status calls 429 (16:46, 16:50 retry). c01 v34 pushed 16:20; g11 v9 ~10 h; t01 v9 queued ~20 h.
- 2026-12-25 17:46 UTC: c01 v34 and g11 v9 (ran ~11 h: the gpud2b test session) finished; downloads 429 (17:46, 17:50). Extra retry 18:20. GPU stays parked. t01 v9 queued 21 h. Peer 0 (store 123753).
- 2026-12-25 18:20 UTC: harvested g11 v9 [gpud2b test session, full 11.0 h]: 110 runs over 95 puzzles, merged +1 (0242 145->144); GPU stays parked pending main's call on a second session. Harvested c01 v34 [p16: 0265] (0, 4.4 h; tied 172). Peer +1; store 123751. Dataset version 429.
- 2026-12-25 18:25 UTC: main: gpud2b gets a second session (g11 v9 merged 1). 00:05 Sat reminder now restores tasks_gpud2b and launches. Next harvest: 0 merged -> park for good; 1+ -> third session. CPU slots idle pending main's round 18.
- 2026-12-25 18:46 UTC: check-in. Peer 0; dataset versioned at 123751. CPU idle; t01 v9 queued 22 h; GPU parked until 00:05 Sat.
- 2026-12-25 19:30 UTC: applied main 7d69ba8 round 18 bigreg trial (runner.py, slowcool engine gc_inc.h/gcg.cpp/sched2.h, big.cfg, queue_bigshort, profile bigshort; new keys default off; local compile ok; dry run matches). Peer +1 (0131; store 123750). Launched c02 v34 [bigshort: 36 puzzles, T 300 s]. Stop rule: 0-1 finds -> no second kernel.
- 2026-12-25 19:46 UTC: check-in. Peer 0 (store 123750). c02 v34 bigshort running; t01 v9 queued 23 h.
- 2026-12-25 20:46 UTC: check-in. Peer 0 (store 123750). c02 v34 bigshort running 1.3 h; t01 v9 queued 24 h. kernels/list 429 (nothing to launch).
- 2026-12-25 21:46 UTC: c02 v34 [bigshort] crashed: worker threads TypeError (%d with resume_above None when no seeds kept), only 4/36 puzzles ran, 0 gain, 4.0 h. Fleet auto-relaunched c02 v35 [bigshort, remaining 32]; expected to crash the same way (no cancel). Parked c02 -> tasks_slowcool_p16 (no tasks) so it will not relaunch again. Reported to main with the traceback.
- 2026-12-25 21:55 UTC: applied main 6a3ca53 runner fix (%d -> %s, one line). c02 stays parked until v35 ends; then set c02 -> bigshort, sync, dry run, relaunch on the remaining puzzles. Stop rule judged on all 36.
- 2026-12-25 22:23 UTC: applied main 8a5b714 (p17; diff and dry run match). Peer +6 (store 123744, dataset versioned). Launched c01 v35 [p17: 0049, 0238, 0291] and c03 v33 [p17: 0629, 0634]. c02 v35 bigshort still running.
- 2026-12-25 22:46 UTC: check-in. Peer 0 (store 123744). c01 v35, c03 v33 (p17) running 0.4 h; c02 v35 bigshort 1.0 h (check at 23:20 to relaunch with fixed runner); t01 v9 queued 26 h.
- 2026-12-25 23:20 UTC: c02 v35 bigshort still running (1.6 h); 23:46 hourly handles it. Peer 0.
- 2026-12-25 23:46 UTC: check-in. Peer 0 (store 123744). c02 v35 bigshort still running (2.0 h, longer than v34); c01 v35, c03 v33 (p17) 1.4 h; t01 v9 queued 27 h. GPU second session at 00:05.
- 2026-12-26 00:07 UTC: GPU quota reset (0/30 h); elf-g -> tasks_gpud2b, launched g11 v10 [92 tasks, 11 h] (second gpud2b session). Harvested c02 v35 bigshort (old runner, crashed after 4 puzzles) +1 merged: 0273 165->164; c03 v33 p17 0 (6.4 h). Store 123743. c02 -> bigshort with fixed runner: launched c02 v36 (28 remaining puzzles). Trial so far 8/36, 1 find. Report sent.
- 2026-12-26 00:15 UTC: main launched shortall (bigshort recipe, 180 recently lowered records <200) on its own account c01-c05 at 00:09. Do not queue those 180 puzzles here while they run. c03/c04/c05 stay idle until main sends queues.
- 2026-12-26 00:46 UTC: check-in. Peer +3 (0336, 0346, 0417; store 123740). Kernel status calls 429. c01 v35, c02 v36, g11 v10 running; t01 v9 queued 28 h.
- 2026-12-26 01:22 UTC: applied main 3db85a8 (p18; diff and dry run match). Peer +9 (store 123728, dataset versioned). Launched c04 v30 [p18: 0114, 0734, 0847] and c05 v30 [p18: 0336, 0417]. Status calls 429.
- 2026-12-26 01:46 UTC: check-in. Peer 0 (store 123728). All kernel status calls 429 (01:46, 01:50; block since ~00:46). c01 v35 at 3.5 h (due ~02:20).
- 2026-12-26 02:46 UTC: kernel status/list 429 block continues (~2 h). No harvests; c01 v35 likely done. Hourly-only polling. Peer 0 (store 123728). Told main.
- 2026-12-26 03:44 UTC: applied main 3248fc0 (mitmwalk engine, NOTICE, THIRD_PARTY, profiles mitmwalk_a/b; py compiles, cpp builds). Launched c03 v34 [mitmwalk_a, 16 puzzles; dropped 0788, 0698, 0403, 0159 held by c02 bigshort] and c01 v36 [mitmwalk_b, 19 puzzles; dropped 0493]; both slots reverted to tasks_slowcool_p17. Harvested c01 v35 [p17] 0 (9.6 h). Kill rule: 0-1 strict finds over both -> stop.
- 2026-12-26 03:46 UTC: check-in. Status calls answer again. All running: c01 v36, c03 v34 (mitmwalk), c02 v36 (bigshort 3.6 h), c04/c05 v30 (p18 2.4 h), g11 v10 (3.7 h); t01 v9 queued 31 h. Peer 0 (store 123728).
- 2026-12-26 04:46 UTC: peer +4 (0058, 0067, 0146, 0148; store 123724). c04/c05 v30 (p18) done but downloads 429 (04:46, 04:50); dataset 429. Extra retry 05:20. Others running; t01 v9 queued 32 h.
- 2026-12-26 05:20 UTC: extra retry, c04/c05 downloads and dataset still 429. 05:46 tries again.
- 2026-12-26 05:46 UTC: peer +8 (store 123716). c04/c05 downloads and dataset still 429 (since 04:46); hourly-only retries from now. Others running; t01 v9 queued 33 h.
- 2026-12-26 06:46 UTC: t01 v9 TPU now running (after 34 h queued). c04/c05 downloads and dataset still 429 (2 h). Peer 0 (store 123716). Told main.
- 2026-12-26 07:46 UTC: c02 v36 (bigshort) and t01 v9 (TPU) also finished; with c04/c05 v30, four kernels await download (429 since 04:46). Peer +1 (0417; store 123715). Told main.
- 2026-12-26 08:46 UTC: downloads/dataset still 429 (4 h). 4 kernels await harvest. Peer 0 (store 123715).
- 2026-12-26 09:46 UTC: peer +5 (store 123706). Downloads/dataset still 429 (5 h); 4 kernels await harvest.
- 2026-12-26 10:46 UTC: peer +4 (store 123702). Downloads/dataset still 429 (6 h); 4 kernels await harvest; g11 v10 ends ~11:10.
- 2026-12-26 11:46 UTC: peer +4 (store 123698). g11 v10 also finished; 5 kernels await download (429 since 04:46, 7 h). mitmwalk c01/c03 running 8.1 h.
- 2026-12-26 12:46 UTC: peer +1 (store 123697). Downloads still 429 (8 h), 5 kernels waiting. Parked elf-g accel profile (tasks_slowcool_gpu) and c02 (tasks_slowcool_p16) BEFORE their harvests so the harvest poll cannot auto-relaunch; restore GPU to tasks_gpud2b only if g11 v10 merged 1+.
- 2026-12-26 13:50 UTC: 429 cleared. Harvested c02 v36 bigshort (+1: 0552 205->204; trial total 2 finds/36 -> asked main), c04 v30 (0), c05 v30 (+1: 0336 135->134), g11 v10 (kernel 2 = public values, merged 0 -> GPU stays parked), t01 v9 (kernel 1, merged 0 -> second TPU zero, TPU stops). Store 123693. Report sent.
- 2026-12-26 14:46 UTC: harvested mitmwalk c01 v36 (b) and c03 v34 (a): 0 finds over 2090 variants / 33,982 queries, 85.6 CPU-h -> kill rule: stop the line. Peer +2 (store 123691). All slots idle awaiting main queues. Report sent.
- 2026-12-26 14:51 UTC: applied main bcf7221 (r21b: gap with queue_r21_b, per_kernel 7; dry run 5x7, 0 invalid). Launched c01 v37, c02 v37, c03 v35, c04 v31, c05 v31 [r21b, 7 each]. GPU: added tasks_gpud2c (gpud2b with mid_rand 150-200), launched g11 v11 [132 tasks, 11 h]; quota 11/30 h. Then parked the elf-g accel profile again so the harvest poll cannot auto-relaunch. r21 kill rule: <=2 merged over the 10 kernels of both accounts -> stop.
- 2026-12-26 15:46 UTC: check-in. Peer 0; dataset versioned at 123691. r21b kernels running 1 h; g11 v11 queued (GPU wait).
- 2026-12-26 16:46 UTC: check-in. Peer 0 (store 123691). r21b kernels running 1.9 h; g11 v11 still queued.
- 2026-12-26 17:46 UTC: check-in. Peer 0 (store 123691). r21b running 2.9 h; g11 v11 still queued.
- 2026-12-26 18:46 UTC: peer +1 (0827; store 123690). Status/dataset calls 429 (18:46, 18:51). Kernels not due yet (r21b ~4 h in).
- 2026-12-26 19:46 UTC: check-in. Peer 0; dataset versioned at 123690. Status calls 429 (no news); r21b ~5 h in, g11 v11 last seen queued.
- 2026-12-26 20:46 UTC: peer +1 (store 123689). Harvested r21b c01 v37 (0, 22.4 h) and c03 v35 (0, 22.4 h); no B phase anywhere. g11 v11 now running. Report sent.
- 2026-12-26 21:24 UTC: r21 stopped by main. Harvested r21b c05 v31 (+2: 0666 136->134) and c02 v37 (0). Store 123685. Applied main c353d13 (r22big = bigshort recipe on 105 records 200-264, 35 per kernel); launched c01 v38, c02 v38, c03 v36 [r22big, 35 each]. c04 still on r21b; c05 idle. Kill rule: <=2 merged over all 105 -> short mode stops.
- 2026-12-26 21:46 UTC: c04 v31 (r21b) done, download 429 (21:46, 21:50); next hourly retries. r22big c01-c03 running 0.4 h; g11 v11 running. Peer 0 (store 123685).

## 2026-12-26 22:22 UTC - r21c launched
- Main asked (r21 back on, commit 16f78b5): copied queue_r21c_b.json and profile_tasks_slowcool_r21cb.json; profile differs from r21b only in queue_file. c04, c05 -> tasks_slowcool_r21cb.
- Dry run --slots 2: 2 x 7, 0 invalid starts, T 3600 s.
- c04 v31 (r21b) harvested: merged 0, 26.0 CPU-h, 0 Traceback, 0 None. 0137/0584/0701 matched record in B; 0114/0411/0090/0876 no seed within record at 40%.
- Launched c04 v32 and c05 v32 on r21cb (7 tasks each, 11 h). Kill rule: <= 1 merged over the 7 r21c kernels -> stop.
- Peer sync: store 123685 -> 123680.

## 2026-12-26 22:47 UTC - check-in
- All running: c01-c03 r22big (1.4 h), c04/c05 r21cb (0.4 h), g11 v11. Store 123680. Dataset versioned.

## 2026-12-26 23:46 UTC - check-in
- All running: c01-c03 r22big (2.4 h), c04/c05 r21cb (1.4 h), g11 v11 (8.9 h). Peer sync: 9 puzzles improved, store 123680 -> 123665.

## 2026-12-27 00:47 UTC - check-in
- All running: c01-c03 r22big (3.4 h), c04/c05 r21cb (2.4 h), g11 v11 (9.9 h). Peer sync: 3 improved, store 123665 -> 123661. Dataset versioned.

## 2026-12-27 01:46 UTC - check-in
- All running: c01-c03 r22big (4.4 h), c04/c05 r21cb (3.4 h), g11 v11 (10.9 h, ends soon). Peer sync: store 123661 -> 123657.

## 2026-12-27 02:47 UTC - check-in
- All running: c01-c03 r22big (5.4 h), c04/c05 r21cb (4.4 h), g11 v11 (pushed 11.9 h ago, started ~20:00-20:46). Peer sync: store 123657 -> 123651. Dataset versioned.

## 2026-12-27 03:46 UTC - check-in
- All running: c01-c03 r22big (6.4 h), c04/c05 r21cb (5.4 h), g11 v11. Store 123651 (no change).

## 2026-12-27 04:47 UTC - r21c harvested
- c04 v32 and c05 v32 (r21cb): merged 0 each, 23.0 + 23.6 CPU-h, 0 Traceback, 1 None each (0689, 0223). Only 0413 and 0223 reached record in B. Reported to main; c04/c05 idle awaiting next queue.
- Still running: c01-c03 r22big (7.4 h), g11 v11. Store 123651.

## 2026-12-27 04:48 UTC - r23 launched
- Main asked (commit eba45d5): copied queue_r23_fresh_b.json and profile_tasks_slowcool_r23fb.json (differs from r21b only in queue_file). c04/c05 -> tasks_slowcool_r23fb. Dry run 2 x 7, 0 invalid, T 3600 s, none skipped.
- Launched c04 v33 (0579,0122,0261,0389,0605,0703,0489) and c05 v33 (0458,0098,0105,0265,0979,0508,0671), 11 h. Kill rule: 0 merged over first 3 r23 kernels -> stop. c01-c03 park after r22big (~08:30).

## 2026-12-27 05:48 UTC - GPU g11 v11 harvested
- g11 v11 (gpud2c): merged +1 (0632 169->168), 110 runs, pos 108/132, 11.0 h, 0 Traceback. elf-g stays parked; asked main whether to relaunch.
- Peer sync 9 improved; store 123638. c01-c03 r22big 8.4 h, c04/c05 r23 1.0 h.

## 2026-12-27 06:00 UTC - GPU relaunch held
- Main approved relaunching gpud2c with untried positions 108-131 first. The mid_rand order is cov2//1800 buckets and the 23 untried are at buckets 13-20, so a plain relaunch would repeat the v11 order. Asked main to pick: (a) as-is, (b) its own change, (c) my default-off mid_rand.first key. elf-g still parked.

## 2026-12-27 05:51 UTC - GPU g11 v12 launched (gpud2d)
- Copied kaggle/queues.py (default-off mid_rand.first) and profile_tasks_gpud2d.json from f4b0d77; profile = gpud2c + first (23 untried). py_compile ok.
- Launched elf-g11 v12 [tasks_gpud2d]: 76 tasks, budget 6.26 h (remaining quota); 22 of 23 first-list puzzles included (0389 busy on c04 v33). elf-g re-parked at tasks_slowcool_gpu right after. Harvest needs no question.

## 2026-12-27 06:47 UTC - r22big harvested (0 merged)
- c01 v38 / c02 v38 / c03 v36 (r22big): merged 0 each, 36.3/35.9/35.3 CPU-h, 0 Traceback, None 0/2/0. At record 25/11/5 of 35. Kill rule met (<=2 over 105): short mode stops. Reported to main; c01-c03 parked awaiting refreshed queue.
- c04/c05 r23 2.0 h; g11 v12 queued. Store 123636.

## 2026-12-27 06:50 UTC - r23c launched on c01-c03
- Main asked (b46efb5): copied queue_r23_fresh_c.json and profile_tasks_slowcool_r23fc.json (r23fb with per_kernel 3). c01-c03 -> tasks_slowcool_r23fc. Dry run 3 x 3, 0 invalid, T 3600 s.
- Launched c01 v39 (0080,0576,0013), c02 v39 (0422,0442,0507), c03 v37 (0876,0915,0936). Note 0013 and 0507 are also in GPU g11 v12 task list.

## 2026-12-27 07:51 UTC - check-in (429)
- kernels/status 429 on both tries; no harvest due. Last known: c01-c03 r23fc pushed 1.0 h, c04/c05 r23fb 3.1 h, g11 v12 queued 2.0 h. Peer sync store 123636 -> 123634; dataset versioned.

## 2026-12-27 08:47 UTC - check-in
- All running: c01-c03 r23fc (1.9 h), c04/c05 r23fb (4.0 h), g11 v12 now running. exclude: 0 new. Peer sync store 123634 -> 123631.

## 2026-12-27 09:51 UTC - check-in (429)
- kernels/status 429 on both tries. Last known: c01-c03 r23fc 3.0 h (due ~10-11), c04/c05 r23fb 5.1 h, g11 v12 4.0 h. Store 123631; dataset versioned. One retry scheduled ~10:21.

## 2026-12-27 10:24 UTC - r23c harvested
- c01 v39 0 merged, c02 v39 0 merged (9.6 CPU-h each); c03 v37 merged +2 (0915 166->164), 10.8 CPU-h. 0 Traceback; 1 None (0876). Reported to main; c01-c03 parked awaiting next queue.
- Store 123628. c04/c05 r23fb 5.6 h; g11 v12 running.
- 10:30 main: fresh-record line stays on; c01-c03 parked until the next public release (main sends a disjoint queue, ~1-3 h).

## 2026-12-27 10:47 UTC - c04 v33 harvested
- c04 v33 (r23fb): merged 0, 22.4 CPU-h, 0 Traceback, 0 None, no B phase. Reported. c01-c04 parked awaiting next queue; c05 v33 and g11 v12 running. Store 123628.

## 2026-12-27 11:24 UTC - r23d launched; c05 v33 harvested
- c05 v33 (r23fb): merged 0, 23.6 CPU-h, 0 Traceback, 0 None; 0265 and 0508 reached B but no gain. r23 on this account: c03 v37 +2 only.
- Main (2b5e712): r23fd = r23fc with per_kernel 1. Dry run 2 x 1, 0 invalid. Launched c01 v40 (0658), c02 v40 (0876). c03-c05 parked; g11 v12 running. Store 123625. Main: r21c stopped (1 over 7).

## 2026-12-27 11:46 UTC - check-in
- c01/c02 r23fd running (0.4 h); c03-c05 parked; g11 v12 running. Store 123625.
- 12:30 main note: fresh-queue max_passes is checked per account against its own kaggle_out passes; main now writes queues with refill_fresh.py (d5654d1). r23 4 merged over 9 kernels. No action.

## 2026-12-27 12:36 UTC - r24 launched on c01-c05; r23d harvested
- r23d: c01 v40 (0658) 0, c02 v40 (0876) 0; 3.2 CPU-h each; 0 Traceback; None 2 on 0876.
- Main (3bf2688): queue_r24_tm.json + profile_tasks_slowcool_r24tm (r23fd with per_kernel 2, 4-start layout [rec,rec,rec,prev]). Dry run 5 x 2, 0 invalid; decoded CONFIG starts lens [164,164,164,166] for 0915.
- Launched c01 v41 (0666,0915), c02 v41 (0632,0935), c03 v38 (0204,0242), c04 v34 (0747,0756), c05 v34 (0161,0502). Remaining: 0606, 0861, 0459. Kill rules: follow-ups 0 over first 6 kernels; goodpjw 0 in 8 passes.
- Store 123623; g11 v12 running.

## 2026-12-27 12:46 UTC - check-in
- All running: c01-c05 r24tm (0.2 h), g11 v12. Store 123623.

## 2026-12-27 13:48 UTC - GPU g11 v12 harvested
- g11 v12 (gpud2d): merged 0, 63 runs (pos 62/76), all 22 first-list puzzles covered first, 0 Traceback, ~375 min. elf-g stays parked (quota used until Saturday reset). Reported.
- c01-c05 r24tm 1.2 h. Store 123621; dataset versioned.

## 2026-12-27 14:47 UTC - r24 4 kernels harvested (0)
- c02 v41 (0935,0632), c03 v38 (0204,0242), c04 v34 (0747,0756), c05 v34 (0161,0502): merged 0 each, 6.4 CPU-h, no B phase, 0 Traceback/None.
- Relaunched c02 v42 (0606,0861), c03 v39 (0459); r24 queue now used up. c04/c05 parked; c01 v41 running (2.2 h). Store 123619; exclude 0 new.

## 2026-12-27 15:23 UTC - c01 v41 +1; r24 filler launched
- c01 v41 (r24 follow-ups): merged +1 (0666 134->133, B seed from a record start), 7.0 CPU-h; 0915 no B. Follow-ups 1 over 6 -> continue.
- Main (22a0a8f): 6 filler items in front of queue_r24_tm.json (queue file only). Dry run 2/kernel, 0 invalid. Launched c01 v42 (0497,0621), c04 v35 (0345,0920), c05 v35 (0884,0951). Next in queue: 0915/0666 again (own passes under max) - flagged to main.
- Store 123618; c02 v42, c03 v39 running.

## 2026-12-27 15:27 UTC - once_after fix applied
- Main (d3c27c5): kaggle/queues.py adds once_after (only active when an item carries it; py_compile ok) + queue_r24_tm.json with once_after 12:30 (r24) / 15:15 (filler).
- Check: the 10 items passed after 12:30 are skipped; the 9 running items are eligible but held. Dry run --slots 5: queue exhausted on all slots (no repeats). Slots park after their current kernels.

## 2026-12-27 15:47 UTC - c03 v39 harvested
- c03 v39 (0459): merged 0, 3.2 CPU-h, no B. goodpjw 0 in 5. c03 parked (once_after: no relaunch). Others running. Store 123618.

## 2026-12-27 16:21 UTC - fresh merge records on c03
- Peer sync: 6 improved, store 123618 -> 123580 (main merged a public notebook; main submitted 123580, rank 385/7828, silver).
- Main (3d2d346): 4 fresh items in front of queue_r24_tm.json (once_after 16:20). Starts match store. Dry run 2 x 2, 0 invalid.
- Launched c03 v40 (0670,0849). 0571,0386 next for c02 (~18:00). Status 429 on other slots this poll.

## 2026-12-27 16:51 UTC - check-in (429)
- first poll 429; retry at 16:52 OK: c02 v42 harvested (0 merged, 6.4 CPU-h), c02 v43 launched on next queue items. c01/c04/c05 filler 1.5 h, c03 v40 pushed 0.5 h. Store 123580; dataset versioned.
- 16:58 main: goodpjw2008 part stopped (0 in 7). New rule: after any Kaggle 429, no further poll until the next :46 pass (no 4-min or send_later retries). Hourly notes updated.

## 2026-12-27 17:47 UTC - check-in
- Partial 429 (3 status calls); no retry per rule. All running per last status: c01/c04/c05 filler 2.4 h, c03 v40 1.4 h, c02 v43 0.9 h. exclude 0 new. Store 123580.

## 2026-12-27 18:48 UTC - filler + c03 harvested; c04 +5
- c04 v35 merged +5 (0345 182->177, B seed from a record start), 7.6 CPU-h. c01 v42 0 (0621 B reached 155=record, prev start), c05 v35 0, c03 v40 0 (0670,0849). 0 Traceback/None.
- c01/c03/c04/c05 parked (once_after: nothing eligible); c02 v43 running. Store 123573; dataset versioned; exclude 0 new. Reported to main.

## 2026-12-27 18:51 UTC - 8 new r24 items launched
- Main (26a9f0f): queue_r24_tm.json with 0345 follow-up (177) + 7 second passes in front (once_after ~18:50). Dry run 4 x 2, 0 invalid.
- Launched c01 v43 (0345,0576), c03 v41 (0013,0442), c04 v36 (0726,0936), c05 v36 (0037,0458). c02 v43 running. Store 123573.

## 2026-12-27 19:47 UTC - c02 v43 harvested
- c02 v43 (0571,0386): merged 0, 7.6 CPU-h; 0571 B equal to record 161 (record starts). c02 parked. c01/c03/c04/c05 0.9 h in. Store 123569 (peer +4).
- 19:48: main (3f8bdef) 2 fresh alexchilton records in front of queue_r24_tm.json; dry run 1 x 2, 0 invalid; launched c02 v44 (0229,0530). All 5 slots busy.

## 2026-12-27 20:48 UTC - 3 kernels harvested (0)
- c01 v43 (0345 follow-up, 0576), c04 v36 (0936,0726), c05 v36 (0037,0458): merged 0 each, 6.4 CPU-h, no B phase. Parked. c03 v41 2.0 h, c02 v44 1.0 h. Store 123569; dataset versioned.
- 20:49: main (24791f8) 2 second passes in front (0386 at 164, 0236 at 97); dry run 1 x 2, 0 invalid; launched c01 v44. c04/c05 parked until next public release.

## 2026-12-27 21:47 UTC - c03 v41 +1 (0442)
- c03 v41: merged +1 (0442 157->156, B seed from record start), 0013 no B. 7.0 CPU-h. c03 parked. exclude skipped (429). c01 v44, c02 v44 running; c04/c05 parked. Store 123567.
- 21:50: main (08eb3b8) 0442 follow-up (156) + fresh 0037 (178) in front; dry run 0 invalid; launched c03 v42 (0037,0442). Dataset versioned.

## 2026-12-27 22:22 UTC - c02 v44 +2 (0530); cbe7ecd launched
- c02 v44: merged +2 (0530 143->141, record start), 0229 no B, 7.0 CPU-h.
- Peer sync (0318 at 160). Main (cbe7ecd): 0318 follow-up + 0179/0265/0847 second passes in front; dry run 2 x 2, 0 invalid. Launched c02 v45 (0179,0318), c04 v37 (0265,0847). c05 parked. Store 123564.
- 22:23: main (968d1bc) 0530 follow-up (141) + 0229 second pass in front; dry run 1 x 2, 0 invalid; launched c05 v37 (0229,0530). All 5 slots busy.

## 2026-12-27 22:47 UTC - c01 v44 harvested (0)
- c01 v44 (0386,0236): merged 0, 6.4 CPU-h, no B. c01 parked; c02-c05 running. Store 123564; exclude 0 new.
- 22:48: main (1721fbf) 0658/0876 second passes in front; dry run 1 x 2, 0 invalid; launched c01 v45. All 5 slots busy.

## 2026-12-27 23:48 UTC - c03 v42 harvested (0)
- c03 v42 (0442 follow-up, 0037): merged 0, 6.4 CPU-h, 2 None on 0037, no B. c03 parked; others running. Store 123564; dataset versioned.

## 2026-12-28 00:48 UTC - 3 kernels harvested (0)
- c02 v45 (0318 B=160 tie from prev start; 0179 5 None), c04 v37 (0265 B tie 171; 0847), c05 v37 (0530, 0229): merged 0 each. c02-c05 parked; c01 v45 running. Store 123564.

## 2026-12-28 01:01 UTC - round 25 launched
- Main (f8e3e45): profile r24tm keep 2->4 (config updated; decoded CONFIG keep 4); queue_r24_tm.json + 19 items in front (B: 0587 0336 0105 0691 0734 all-record starts; A tie-start test items 1-14). Dry run 3 x 2, 0 invalid.
- Launched c02 v46 (0336,0587), c03 v43 (0105,0691), c04 v38 (0429,0734). c05 parked via slot_profile tasks_slowcool_r21b (0 tasks) as reserve for fresh records. c01 v45 running.
- Rules: no third pass on any record; kill B 0/12, A 0/28 (both accounts), R1 0 wins in first 25 fresh first passes.

## 2026-12-28 01:47 UTC - check-in
- Partial 429 (2 status calls); no retry. Last known: c01 v45 running (due), c02-c04 round 25 (0.8 h), c05 reserve parked. exclude 0 new. Store 123564.

## 2026-12-28 02:49 UTC - c01 v45 +2 (0876); round 25 continues
- c01 v45: merged +2 (0876 181->179, record start), 0658 no B. c03 v43 (B: 0105,0691) 0; c04 v38 (B 0734, A 0429) 0. exclude skipped (429).
- Relaunched on Queue A: c01 v46 (0219,0961), c03 v44 (0270,0456), c04 v39 (0325,0557). c02 v46 running; c05 reserve. Store 123561; dataset versioned.

## 2026-12-28 03:47 UTC - check-in
- Partial 429 (2 status calls); no retry. Last known: c02 v46 (B) running (due ~04:15), c01/c03/c04 Queue A (1.0 h), c05 reserve parked. exclude 0 new. Store 123561.

## 2026-12-28 04:48 UTC - c01 v46, c02 v46 harvested (0)
- c01 v46 (A: 0961,0219) 0; c02 v46 (B: 0587 B tie 136, 0336) 0. B 0 in 5 (all B items passed); A 0 in 3.
- 429 on kernels/output (c04) and kernels/list: no launch; no retry per rule. c01/c02 idle until 05:46. c03 v44 running; c05 reserve. Store 123561.

## 2026-12-28 05:47 UTC - check-in (429)
- 429 on kernels/output (c03, c04 finished) and kernels/list: no harvest, no launch; no retry per rule. c01/c02 idle since 04:46; c03/c04 finished but not downloaded; c05 reserve. exclude 0 new. Store 123561.
- 05:50 main: keep one attempt per pass at :46; no workarounds. (Optional skip of c05 status call not implemented; no code change.)
- 06:19: main (e617ded) fresh 0382 (127) in front; c05 slot_profile -> tasks_slowcool_r24tm; launch at 06:46 pass.
- 06:19: peer sync 123561 -> 123560 (0382 at 127); dry run 0382 first, 0 invalid.

## 2026-12-28 06:49 UTC - c03 v44, c04 v39 harvested; 4 launched
- No 429. c03 v44 (A: 0456 B tie 102 from record start; 0270 B 106 from tie start), c04 v39 (A: 0557, 0325): merged 0. Queue A 0 in 7 here.
- Launched c01 v47 (0382 fresh, 0018), c02 v47 (0436,0683), c03 v45 (0432,0904), c04 v40 (0523,0988): Queue A items all used. c05 re-parked (tasks_slowcool_r21b). Store 123560; dataset versioned.
- 06:58: main (e49e9a6) queue C items 21-39 (19 old 100-199 records, all-record starts) in front of queue_r24_tm.json; all starts match store; dry run 0 invalid. Freed slots take them at next harvest. c05 stays parked. Kill: C 0 in 60 (both accounts); A 0 in 13 of 28.

## 2026-12-28 07:47 UTC - check-in
- One 429; no retry. c01-c04 running (1.0 h; back ~10:00, then queue C). c05 reserve. Store 123560.

## 2026-12-28 08:47 UTC - check-in
- Partial 429 (2); no retry. c01-c04 running (2.0 h). c05 reserve. exclude 0 new. Store 123560.

## 2026-12-28 09:49 UTC - 4 kernels harvested (0); queue C launched
- c01 v47 (0382 fresh, 0018 A), c02 v47 (0436, 0683 A), c03 v45 (0904, 0432 A), c04 v40 (0988, 0523 A): merged 0; several B ties at record from tie starts, none below. Queue A on ours: 0 in 14 (done).
- Launched queue C: c01 v48 (0565,0640), c02 v48 (0681,0899), c03 v46 (0902,0912), c04 v41 (0918,0932). c05 parked. Store 123557; dataset versioned.

## 2026-12-28 10:47 UTC - check-in
- c01-c04 queue C running (1.0 h). c05 reserve. Store 123557.

## 2026-12-28 11:47 UTC - check-in
- Partial 429 (3); no retry. c01-c04 queue C running (2.0 h). c05 reserve. exclude 0 new. Store 123557.

## 2026-12-28 12:47 UTC - check-in (429)
- status 429 on c01-c04; no retry. Last known c01-c04 queue C running (3.0 h, due ~13:00). Peer sync store 123557 -> 123556; dataset versioned.

## 2026-12-28 13:47 UTC - check-in (429)
- status 429 on c01-c04 (2nd pass in a row); no retry. c01-c04 queue C likely finished (~4 h since 09:48), awaiting harvest. Store 123556.

## 2026-12-28 14:47 UTC - check-in (429)
- 429 on kernels/output (c01-c04, finished), datasets/status and kernels/list: no harvest/launch (3rd pass in a row); no retry. Peer sync 123556 -> 123555.
- 14:50 main: keep one attempt at :46. Round 25 queue A STOPPED (0 in 28); none left in our queue.

## 2026-12-28 15:47 UTC - check-in (429)
- Same 429s (output c01-c04, datasets/status, kernels/list): 4th blocked pass; no retry. Store 123555.

## 2026-12-28 16:49 UTC - block cleared; 4 queue C kernels harvested (0)
- c01 v48 (0565 5 None, 0640 B ties), c02 v48 (0681, 0899 4 None), c03 v46 (0902, 0912), c04 v41 (0918, 0932 B ties): merged 0. Queue C 0 in 8 here; near-200 records many None.
- Relaunched queue C: c01 v49 (0115,0303), c02 v49 (0198,0342), c03 v47 (0428,0615), c04 v42 (0664,0942). c05 parked. Store 123555; dataset versioned.

## 2026-12-28 17:22 UTC - c05 v38 on follow-ups
- Main (7cbb2be): follow-ups 0062 (131) and 0885 (140) in front, then queue C 100-149 (0144 0171 0174 0371), 168-173 (0397 0410 0466 0518), then rest. Peer sync 123555 -> 123552; store has 0062=131, 0885=140; dry run 0 invalid.
- Launched c05 v38 (0062,0885); c05 re-parked (tasks_slowcool_r21b) right after. c01-c04 queue C running.

## 2026-12-28 17:47 UTC - check-in
- All 5 running: c01-c04 queue C (1.0 h), c05 v38 follow-ups (0.4 h). Store 123552.

## 2026-12-28 18:47 UTC - check-in (429)
- c01/c02/c04 finished (queue C) but kernels/output 429; datasets/status 429. No retry. c03 v47, c05 v38 running. Store 123552.

## 2026-12-28 19:47 UTC - check-in (429)
- All 5 finished; kernels/output 429 on c01-c05 and datasets/status 429. No harvest/launch; no retry. Store 123552.

## 2026-12-28 20:47 UTC - check-in (429)
- Same: kernels/output 429 on c01-c05, datasets/status 429 (3rd pass). No retry. Store 123552.

## 2026-12-28 21:47 UTC - check-in (429)
- Same: kernels/output 429 on c01-c05, datasets/status 429 (4th pass). No retry. Peer sync 123552 -> 123549.

## 2026-12-28 22:47 UTC - check-in (429)
- Same: kernels/output 429 c01-c05, datasets/status 429 (5th pass). No retry. Store 123549.

## 2026-12-28 23:47 UTC - check-in (429)
- Same: kernels/output 429 c01-c05, datasets/status 429 (6th pass). No retry. Store 123549.

## 2026-12-29 00:49 UTC - block cleared; 5 harvested, +2
- c05 v38: 0062 131->130 (follow-up, record start); 0885 no B. c03 v47: 0615 100->99 (queue C, record start); 0428 no B. c01 v49, c02 v49, c04 v42: 0 (near-200 records, many None).
- Relaunched: c01 v50 (0144,0171), c02 v50 (0174,0371), c03 v48 (0397,0410), c04 v43 (0466,0518). c05 parked. Store 123547; dataset versioned.
- 00:51: main (a6e51f4) follow-ups 0062 (130) and 0615 (99) in front; store matches; dry run 0 invalid; launched c05 v39 (0062,0615); c05 re-parked (tasks_slowcool_r21b).

## 2026-12-29 01:47 UTC - check-in
- All 5 running (~1.0 h). No 429. Store 123547.

## 2026-12-29 02:47 UTC - 4 harvested (0); queue used up
- c05 v39 (follow-ups 0062, 0615), c01 v50 (0144,0171), c03 v48 (0397,0410), c04 v43 (0466,0518): merged 0, no B. Queue C 1 in 22 here.
- Launched last items: c01 v51 (0088,0355), c03 v49 (0741). Queue used up; c04 idle; c02 v50 running; c05 parked. Store 123547.

## 2026-12-29 02:49 UTC - final queue (2ecccab)
- Queue: 0062 (130, 2nd pass, never a third), 0468 (135) + 0900 (144) goodpjw first passes (allowed now), 0235 0870 0793 (last queue C 150-199; stops at 0 in 30, now 0 in 21). Store matches; dry run 0 invalid.
- Launched c04 v44 (0062,0468). Rest go to slots as they free. After these 6 the queue is empty: leave slots idle (main is asking the user about a new direction). c05 parked.

## 2026-12-29 03:47 UTC - 2 harvested (0); last items launched
- c02 v50 (0174 B 117 vs 115, 0371), c03 v49 (0741): merged 0. Queue C 1 in 25 here.
- Launched c02 v51 (0235,0900), c03 v50 (0793,0870): queue now empty. c01 v51, c04 v44 running; c05 parked. Store 123547.

## 2026-12-29 04:47 UTC - c04 v44 harvested (0)
- c04 v44 (0062 2nd pass at 130, 0468 goodpjw): merged 0, no B. c04 idle (queue empty). c01-c03 running; c05 parked. Store 123547.

## 2026-12-29 05:47 UTC - final queue done; fleet idle
- c01 v51 (0088 B 190 vs 189; 0355 B 106 vs 103), c02 v51 (0900, 0235), c03 v50 (0870, 0793): merged 0. Queue C here 1 in 30; goodpjw 0 in 2.
- All 5 slots idle per main (queue empty; awaiting new direction). Store 123547.

## 2026-12-29 06:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Store 123547.

## 2026-12-29 07:22 UTC - fresh 0827 on c05
- Main (91ad29c): fresh ozertuu 0827 (163). Peer sync 123547 -> 123546; store 0827=163; dry run 1 task, 0 invalid.
- c01-c04 temporarily parked so only c05 takes it; launched c05 v40 (0827). Then c05 re-parked (r21b), c01-c04 restored to r24tm (queue empty, so idle). Dataset versioned.

## 2026-12-29 07:47 UTC - check-in
- c05 v40 (0827) running 0.4 h; c01-c04 idle (queue empty). Store 123546.

## 2026-12-29 08:47 UTC - c05 v40 harvested (0)
- c05 v40 (fresh 0827): merged 0, no B (165 vs 163). Fleet idle. Store 123546.

## 2026-12-29 09:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync: no change, store 123546; no poll needed (nothing running).

## 2026-12-29 10:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 11:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 12:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 13:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 14:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 15:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 16:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 17:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 18:47 UTC - check-in
- Fleet idle (queue empty, awaiting main). Peer sync only.

## 2026-12-29 19:23 UTC - 5 fresh alexchilton records launched
- Main (ea6c173): 0860 (126), 0708 (133), 0739 (133), 0413 (137), 0692 (184) in front. Peer sync 123541 -> 123535; store matches; dry run 2/2/1, 0 invalid.
- Launched c01 v52 (0708,0860), c02 v52 (0413,0739), c03 v51 (0692). c04 idle, c05 reserve parked. Dataset versioned.

## 2026-12-29 19:47 UTC - check-in
- c01-c03 launched 19:22 (fresh records), not due yet; peer sync only (no poll). c04 idle, c05 reserve.

## 2026-12-29 20:47 UTC - c03 v51 harvested (0)
- c03 v51 (fresh 0692): merged 0, 2 None, no B (185 vs 184). c01/c02 v52 running 1.4 h. Store 123535.

## 2026-12-29 21:48 UTC - c01 v52 +1 (0708)
- c01 v52: 0708 133->132 (fresh, record start); 0860 no B (131 vs 126). 7.0 CPU-h. c02 v52 running. Store 123534; dataset versioned.
- 21:50: main (26b8fca) 0708 follow-up at 132; store matches; dry run 0 invalid; launched c01 v53 (0708). c05 reserve.

## 2026-12-29 22:47 UTC - c02 v52 +1 (0413), c01 v53 0
- c02 v52: 0413 137->136 (record start), 0739 B 134 vs 133. c01 v53 (0708 follow-up at 132): 0, no B. Fleet idle. Store 123533.
- 22:49: main (edfdacf) 0413 follow-up at 136; store matches; dry run 0 invalid (0708/0739/0860 not eligible here); launched (see fleet log). c05 reserve.

## 2026-12-29 23:47 UTC - check-in
- c01 v54 (0413 follow-up) running 0.9 h; others idle, c05 reserve. Store 123533.

## 2026-12-30 00:47 UTC - c01 v54 harvested (0)
- c01 v54 (0413 follow-up at 136): merged 0; 3 B seeds tied 136/137/136. Fleet idle. Store 123533.

## 2026-12-30 01:47 UTC - idle
- Peer sync: no change (123533). No new queue from main; all slots idle.

## 2026-12-30 02:22 UTC - c01 v55 launched (0739 follow-up)
- Main e205a5a: 0739 133->132 (store 123532). Peer-synced, applied queue_r24_tm.json, dry run 0 invalid starts; launched elf-c01 v55 (scored_0739, 4x record 132 starts).

## 2026-12-30 02:47 UTC - c01 v55 running
- Peer sync no change (123532); poll quiet, no 429. c01 v55 (0739) running 0.4 h; others idle.

## 2026-12-30 03:47 UTC - c01 v55 harvested (0)
- 0739 follow-up at 132: cut seeds best 134, no B phase; 3.2 CPU-h. Fleet idle. Store 123532.

## 2026-12-30 04:22 UTC - c01 v56 launched (fresh 0953)
- Main e34193b: fresh public 0953 165->162 (store 123529). Peer-synced, applied queue, dry run 0 invalid; launched elf-c01 v56 (scored_0953, 4x record 162 starts).

## 2026-12-30 04:47 UTC - c01 v56 running
- exclude 0 new; peer sync no change (123529); poll quiet, no 429. c01 v56 (0953) running 0.4 h.

## 2026-12-30 05:47 UTC - c01 v56 harvested (0)
- Fresh 0953 at 162: cut seeds best 166, no B phase; 3.2 CPU-h. Fleet idle. Store 123529.

## 2026-12-30 06:23 UTC - c01 v57 launched (fresh 0157, 0117)
- Main 7b0d4b9: fresh public 0157=138, 0117=173 (store 123526). Peer-synced, applied queue, dry run 0 invalid; launched elf-c01 v57 (2 tasks).

## 2026-12-30 06:47 UTC - c01 v57 running
- exclude 0 new; peer sync no change (123526); poll quiet, no 429. c01 v57 (0157, 0117) running 0.4 h.

## 2026-12-30 07:47 UTC - c01 v57 running
- exclude 0 new; peer sync no change (123526); poll quiet, no 429. c01 v57 running 1.4 h.

## 2026-12-30 08:48 UTC - c01 v57 harvested (0)
- 0157 cut best 140 (rec 138), 0117 cut best 174 (rec 173), no B; 6.4 CPU-h. Peer sync 0037->177, store 123525. Fleet idle.

## 2026-12-30 09:47 UTC - idle
- Peer sync no change (123525). No new queue; all slots idle.

## 2026-12-30 10:24 UTC - c01 v58, c02 v53, c03 v52 launched (5 fresh records)
- Main 7a17032: 0413=135, 0013=160, 0671=164, 0173=165, 0037=177 (store 123522). Dry run 0 invalid; c01 0413+0013, c02 0671+0173, c03 0037.

## 2026-12-30 10:47 UTC - c01 v58, c02 v53, c03 v52 running
- exclude 0 new; peer sync no change (123522); poll quiet, no 429.

## 2026-12-30 11:47 UTC - c03 v52 harvested (0)
- 0037 at 177: cut best 182, no B; 2 A seeds None (no error line); 3.2 CPU-h. c01 v58, c02 v53 still running 1.4 h. Store 123522.

## 2026-12-30 12:48 UTC - c02 v53 0671 164->163; c01 v58 (0)
- c02 v53: 0671 164->163 (B seed from record start 2), 0173 no B; 7.6 CPU-h. c01 v58: 0413 cut best 136, 0013 cut best 162, no B; 6.4 CPU-h. Store 123521. Fleet idle.

## 2026-12-30 12:50 UTC - c01 v59 launched (0671 follow-up at 163)
- Main e17113c; dry run 0 invalid; launched elf-c01 v59.

## 2026-12-30 13:47 UTC - c01 v59 running
- exclude 0 new; peer sync no change (123521); poll quiet, no 429. Main submitted 123521.

## 2026-12-30 14:48 UTC - c01 v59 0671 163->160
- 4 B seeds 160/161/161/162 (all record starts); 5.6 CPU-h. Peer sync 0381=184. Store 123514. Fleet idle.

## 2026-12-30 14:50 UTC - c01 v60 launched (0671 follow-up at 160)
- Main 5d61e29; dry run 0 invalid.

## 2026-12-30 15:47 UTC - c01 v60 harvested (0)
- 0671 at 160: cut best 162, no B; 3.2 CPU-h. Fleet idle. Store 123514.

## 2026-12-30 16:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-30 17:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-30 18:23 UTC - c01 v61, c02 v54, c03 v53 launched (6 fresh alexchilton)
- Main 1e5ea37: store 123492. c01 0622+0662, c02 0047+0257, c03 0491+0173; dry run 0 invalid. Main-account puzzles 0482/0397/0475/0508 not launched.

## 2026-12-30 18:47 UTC - c01 v61, c02 v54, c03 v53 running
- exclude 0 new; peer sync no change (123492); poll quiet, no 429.

## 2026-12-30 19:47 UTC - c01 v61, c02 v54, c03 v53 running 1.4 h
- exclude 0 new; peer sync no change (123492); poll quiet, no 429.

## 2026-12-30 20:48 UTC - c01 v61 0622 149->148; c02 v54, c03 v53 (0)
- 0622 B seed from start 3 (record) 148; 0662/0047/0257/0491/0173 no B. 19.8 CPU-h total. Store 123491. Fleet idle.

## 2026-12-30 20:50 UTC - c01 v62 launched (0622 follow-up at 148)
- Main edbb5f4; dry run 0 invalid.

## 2026-12-30 21:47 UTC - c01 v62 harvested (0)
- 0622 at 148: cut best 149, no B; 3.2 CPU-h. Fleet idle. Store 123491.

## 2026-12-30 22:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-30 23:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 00:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 01:47 UTC - idle
- Peer sync check; no new queue; all slots idle.
- 01:50 main: nothing eligible to queue (round 25 used up; no new research rounds without the user). Slots idle except for fresh records and follow-ups.

## 2026-12-31 02:22 UTC - c01 v63 launched (fresh 0238 at 125)
- Main c063e00 (sefacicek46). Store 123485. Dry run 0 invalid.

## 2026-12-31 02:47 UTC - c01 v63 running
- exclude 0 new; peer sync no change (123485); poll quiet, no 429.

## 2026-12-31 03:47 UTC - c01 v63 harvested (0)
- 0238 at 125: cut best 128, no B; 3.2 CPU-h. Fleet idle. Store 123485.

## 2026-12-31 04:22 UTC - c01 v64 launched (fresh 0482 at 164)
- Main c49ae93 (alexchilton). Store 123484. Dry run 0 invalid.

## 2026-12-31 04:47 UTC - c01 v64 running
- exclude 0 new; peer sync no change (123484); poll quiet, no 429.

## 2026-12-31 05:47 UTC - c01 v64 harvested (0)
- 0482 at 164: cut best 170, no B; 3.2 CPU-h. Fleet idle. Store 123484.

## 2026-12-31 06:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 07:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 08:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 09:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 10:22 UTC - c01 v65 launched (fresh 0508 at 171)
- Main 070b01f (alexchilton). Store 123483. Dry run 0 invalid.

## 2026-12-31 10:47 UTC - c01 v65 running
- exclude 0 new; peer sync no change (123483); poll quiet, no 429.

## 2026-12-31 11:47 UTC - c01 v65 harvested (0)
- 0508 at 171: cut best 173, no B; 3.2 CPU-h. Fleet idle. Store 123483.

## 2026-12-31 12:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 13:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 14:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 15:23 UTC - c01 v66 launched (fresh 0836 at 167)
- Main 96e546c (ozertuu). Store 123482. Dry run 0 invalid.

## 2026-12-31 15:47 UTC - c01 v66 running
- exclude 0 new; peer sync no change (123482); poll quiet, no 429.

## 2026-12-31 16:47 UTC - c01 v66 harvested (0)
- 0836 at 167: cut best 168 (x4), no B; 3.2 CPU-h. Fleet idle. Store 123482.

## 2026-12-31 17:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 18:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 19:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 20:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2026-12-31 21:22 UTC - c01 v67 launched (fresh 0441 at 155, 0621 at 154)
- Main b8fe259 (prvsiyan). Store 123480. Dry run 0 invalid.

## 2026-12-31 21:47 UTC - c01 v67 running
- exclude 0 new; peer sync no change (123480); poll quiet, no 429.

## 2026-12-31 22:47 UTC - c01 v67 running 1.4 h
- exclude 0 new; peer sync no change (123480); poll quiet, no 429.

## 2026-12-31 23:47 UTC - c01 v67 harvested (0)
- 0441 cut best 156 (rec 155), 0621 cut best 156 (rec 154), no B; 6.4 CPU-h. Fleet idle. Store 123480.

## 2027-01-01 00:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 01:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 02:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 03:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 04:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 05:22 UTC - c01 v68 launched (fresh 0853 at 161)
- Main 05cfbaa (alexchilton). Store 123479. Dry run 0 invalid.

## 2027-01-01 05:47 UTC - c01 v68 running
- exclude 0 new; peer sync no change (123479); poll quiet, no 429.

## 2027-01-01 06:47 UTC - c01 v68 harvested (0)
- 0853 at 161: cut best 168, no B; 3.2 CPU-h. Fleet idle. Store 123479.

## 2027-01-01 07:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 08:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 09:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 10:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 11:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 12:22 UTC - c01 v69, c02 v55 launched (4 fresh sefacicek46)
- Main e9589c1. Store 123235 (goodpjw +224 at 11:47 sync). c01 0117+0481, c02 0585+0850; dry run 0 invalid.

## 2027-01-01 12:47 UTC - c01 v69, c02 v55 running
- exclude 0 new; peer sync no change (123235); poll quiet, no 429.

## 2027-01-01 13:21 UTC - c03 v54 launched (fresh 0317 at 164)
- Main 5e8e505 (prvsiyan). Store 123234. Running 0117/0481/0585/0850 not reassigned (held). c01 v69, c02 v55 still running.

## 2027-01-01 13:47 UTC - c01 v69, c02 v55, c03 v54 running
- exclude 0 new; peer sync no change (123234); dataset re-versioned (123234); no 429.

## 2027-01-01 14:48 UTC - c01 v69, c02 v55, c03 v54 harvested (0)
- 0481 B seed (A 164 tie) ended 166; 0117/0585/0850/0317 no B; 0317 1 None seed. 16.6 CPU-h. Store 123232. Fleet idle.

## 2027-01-01 15:22 UTC - c01 v70 launched (fresh 0042 at 152)
- Main 6132c14 (ozertuu). Store 123231. Dry run 0 invalid.

## 2027-01-01 15:47 UTC - c01 v70 running
- exclude 0 new; peer sync no change (123231); poll quiet, no 429.

## 2027-01-01 16:47 UTC - c01 v70 harvested (0)
- 0042 at 152: cut best 154, no B; 3.2 CPU-h. Fleet idle. Store 123231.

## 2027-01-01 17:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 18:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 19:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 20:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 21:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 22:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-01 23:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-02 00:22 UTC - c01 v71 launched (fresh 0410 at 164, 0585 at 162)
- Main 96201db (hanifnoerrofiq). Store 123225. Dry run 0 invalid.

## 2027-01-02 00:47 UTC - c01 v71 running
- exclude 0 new; peer sync no change (123225); poll quiet, no 429.

## 2027-01-02 01:47 UTC - c01 v71 running
- Peer sync +2 (123222); dataset re-versioned; no 429.

## 2027-01-02 02:21 UTC - c02 v56 launched (fresh 0422 at 149)
- Main 65dd115 (ozertuu). Store 123221. c01 v71 still running.

## 2027-01-02 02:48 UTC - c01 v71 0410 164->163
- B seed from record start 1 held 163; 0585 cut best 163 (rec 162), no B; 7.0 CPU-h. Store 123220. c02 v56 running.

## 2027-01-02 02:51 UTC - c01 v72 launched (0410 follow-up at 163)
- Main 4fc0f0b; dry run 0 invalid. c02 v56 still running.

## 2027-01-02 03:47 UTC - c02 v56 harvested (0)
- 0422 at 149: cut best 153, no B; 3.2 CPU-h. c01 v72 running. Store 123220 (main submitted, rank 595).

## 2027-01-02 04:48 UTC - c01 v72 0410 163->162
- B seed from record start 2 held 162; 3.8 CPU-h. Store 123219. Fleet idle.

## 2027-01-02 04:50 UTC - c01 v73 launched (0410 follow-up at 162)
- Main 1625df4; dry run 0 invalid.

## 2027-01-02 05:47 UTC - c01 v73 running
- exclude 0 new; peer sync no change (123219, main submitted rank 603); no 429.

## 2027-01-02 06:48 UTC - c01 v73 0410 162->161
- B seeds 161/162/164 (record starts); 5.0 CPU-h. Store 123217. Fleet idle.

## 2027-01-02 06:50 UTC - c01 v74 launched (0410 follow-up at 161)
- Main b6f458c; dry run 0 invalid.

## 2027-01-02 07:21 UTC - c02 v57 launched (fresh 0875 at 149)
- Main 9adb46d (leoprovorov). Store 123216. c01 v74 still running.

## 2027-01-02 07:47 UTC - c01 v74 harvested (0)
- 0410 at 161: cut best 164, no B; 3.2 CPU-h. c02 v57 running. Store 123216.

## 2027-01-02 08:48 UTC - c02 v57 harvested (0, tie)
- 0875 at 149: B seed (record start 3) tied 149; 3.8 CPU-h. Fleet idle. Store 123216.

## 2027-01-02 08:51 UTC - c01 v75 launched (queue B 2nd passes 0422, 0875 at 149)
- Main 15a5b76; dry run 0 invalid. No third pass on either.

## 2027-01-02 09:47 UTC - c01 v75 running
- Peer sync +1 (123215, main submitted rank 601); no 429.

## 2027-01-02 10:48 UTC - c01 v75 harvested (0)
- 0422 2nd pass cut best 152, 0875 2nd pass cut best 151 (both rec 149), no B; 6.4 CPU-h. Fleet idle. Store 123215.

## 2027-01-02 11:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-02 12:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-02 13:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-02 14:47 UTC - idle
- Peer sync check; no new queue; all slots idle.

## 2027-01-02 15:47 UTC - idle
- Peer sync check; no new queue; all slots idle.
