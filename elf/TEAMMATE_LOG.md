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
