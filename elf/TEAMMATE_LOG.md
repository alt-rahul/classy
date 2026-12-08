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
