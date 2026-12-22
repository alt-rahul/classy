# Round 9 TPU queue (22 Dec 2026)

Why: elf-t01 v6 (first slowcool TPU run) gave +4 on 3 puzzles (0871, 0618, 0812) in 36.7 min on 224 workers
(93 CPU-h, 0.043 merged per CPU-h, 70 passes at T 1,200 s, 8 seeds keep 2). All three gains were in the r6 L7 list
(shared family, below 3.9 instructions per target). Yield on that list so far: TPU 3 gains in 70 passes, CPU
4 in 155 passes. Every queue (r6/r7 tpu, L12, L3) was exhausted for the TPU profile, and a TPU slot comes round only
every ~35-59 h, so it should not sit idle.

What: `scripts/build.py` takes every puzzle with no harvested slowcool pass, below 5 per target, not on the exclude
list, not tiny, not held: 143 items (shared 119, mixed 18, multiplicative 5, independent 1). None of them was in the
round-3 plan (they had no rough start in the +5-20% band). Each item has two starts as in the r8fresh P test: the
shortest valid history program longer than the record (median +2%) and the record itself (r8fresh: record-start
seeds 15/104 vs rough 3/104). Order: most recently changed record first (most records are old, so the order is
mostly by id).

Profile change (kaggle/slowcool/profile_tasks_slowcool_tpu.json): queue_r9_tpu, per_kernel 70 -> 100 (planned
0.94 h of the 3,900 s budget; v6 planned 0.72 h and ran 0.61 h, so ~0.8 h expected, inside the 70-80 min TPU cut),
gate off (seeds_first / gate_above null: with two starts the first 4 seeds all come from start 0, the rep64 gate
flaw). T 1,200 s, 8 seeds, keep 2 unchanged.

Checks: verify.py 0 problems against both stores; dry run with the teammate config and state: t01 100 tasks, t02 43,
0 invalid starts, kernel text 203 KB; local smoke test (smoke.log) on 0028 with --base store: exit 0, 8 seeds (4 per
start), no gate, 2 kept, valid output.

Expectation: about 0.03-0.06 per pass, so 3-6 instructions per TPU run. Evaluate per run; stop if two runs give 0.
