# Round 19 - gpudeep: a depth 4-7 GPU rebuild oracle inside the gpud2 walk

Agent: gpudeep. Work dir `research/round19/gpudeep/`. Nothing outside it was changed. No git writes, no submissions,
0 Kaggle API calls. Local compute: see "CPU-h used" (1 process, nice 10).

## Verdict first

[pending]

## 1. What gpud2 does, exactly, and what stops it at depth 2

gpud2 (`kaggle/engines/gpud2/gpud2.cu`) is nagendraadisesha's GPU oracle (Apache 2.0) on goodpjw2008's triwalk
value-set annealer (Apache 2.0), with our fleet protocol, exact checks and a Horner shape.

**The walk.** Per puzzle, 4 OpenMP chains, each its own value-set engine started from the record. Each chain loops
until its time is up: a 0.28 s CPU anneal burst (goodpjw's triangle-swap moves on the value set), then one rebuild
move with slack 1 (probability 1/4 when the set is at most best + 1) or 0. A strictly shorter set is scheduled into 48
registers and replayed exactly before it counts. The GPU is shared by the 4 chains through a mutex.

**The rebuild move** (`gpuRebuildMove`):
1. Sample 6 live targets. For each, free X and greedily remove (random order, at most 9) the ancestors that become
   removable; f = number removed. Keep the X with the largest f; give up if f < 3.
2. K = every value of the current set that is derivable from the starts without X and the removed ones (the whole
   value set minus X's private chain and minus what depends on X), at most 512 values.
3. One oracle query (about 60 ms on a T4: qms median 57-63 ms in the 14 and 25 Dec sessions): S1 = K op K;
   a 512 MB 4-hash Bloom filter of K, S1 and D2 = S1 op K; probe kernels X = A*B +- R (A, B in K or S1 near X/B, R in
   the filter), X = d1 +- d2 and d1*d2 (d1 in D2 enumerated, d2 in the filter), with lim >= 5 also X = d1*k +- R and
   |X - k| = d1 +- d2 for the 12 values k of K nearest X; our Horner kernel X = (z op b) op a (a, b in K, z in the filter).
4. Every hit is re-derived on the CPU and offered: new values counted without X and K; a chain that reads a surviving
   value outside K is refused (cycle); accepted if it has at most lim = f + slack new values (strict when fewer than f,
   lateral when f and not the old chain); applied with closure check and prune.

**Why it is "depth 2".** Every hit shape has both root operands of cost at most 2 instructions from K (the filter holds
exactly the cost <= 2 values), so the deepest tree is a (2,2) root split: 5 new instructions with X, plus a few
6-instruction forms with a pool value at the root. Four things hold it there:
- Memory and per-query time: a cost-3 side means F3, about n x |F2| = 2e10 values at n = 200. No T4 filter holds it,
  and it cannot be enumerated in a 60 ms query.
- Shapes: the moves agent resolved 36 strict public hits: depth 5 (4,0) x 9, (2,2) x 4; depth 6 (3,2) x 6, (5,0) x 4,
  (4,1) x 3; depth 7 (6,0) x 2, (4,2) x 2, (3,3) x 1. gpud2 covers the (2,2) ones and parts of the multiplicative
  (3,2) ones. Long pure chains (5-7 pool-value steps) are outside it: its Horner form is 3 steps on top of a cost-2 value.
- The query budget: one call after every 0.28 s CPU burst, 4 chains per GPU, so about 10 calls per second (1,300-1,850
  per 150 s run in the 14 Dec smoke test).
- f, i.e. what there is to remove. A strict gain needs a chain of at most f instructions with X. Private chains
  (DAG-exclusive ancestors f) of today's random-like records of 150-259 instructions (333 programs, 10,023 targets):
  f = 0: 3,960, 1: 1,877, 2: 1,514, 3: 1,224, 4: 871, 5: 432, 6: 144, 7: 1. So f >= 5 for 5.8% of targets (1.7 per
  program), f >= 6 for 1.4%. On 100-149 records f >= 5 is 0.1%: there gpud2 is limited by f, not by depth, and a
  deeper oracle has nothing to work on. Our two gpud2 sessions (15 and 25 Dec) ran 112-179 and 112-149 and merged
  1 each (1 per 9-11 T4-h).

## 2. Design: a spine meet-in-the-middle

**Forward side (built per query on the GPU).** K = the pool (n = 87-271 values on the controls, median about 175);
F1 = K op K over the 6 ops (+, both -, *, both exact /), distinct, sorted: measured |F1| = 1.15 n^2 (12k at n = 100,
47k at n = 200, 72k at n = 250); an exact hash of K and F1 with cost 0/1; and B2, a 512 MB blocked Bloom filter
(2^24 blocks of 256 bits, 8 bits per key) of all cost-2 values F2 = F1 op K plus 2s and s^2 for s in F1 (about
4 n x |F1| = 3e7-7e7 keys, false-positive rate around 1e-6). F2 is never stored, only hashed.

**Backward side (levels).** Level r holds values that must be built in r instructions; level c = {X}. An item Y of
level r is split Y = Y' op w for a sibling w of cost 0 (K, Y' goes to level r-1), 1 (F1, level r-2) or 2 (F2,
enumerated on the fly as F1[a] op K[b], level r-3), for every op that inverts exactly (6 back codes, exact division by
the odd-part inverse mod 2^64, no 64-bit divide on the GPU). Also Y = w + w and w * w (shared operand). Levels are
deduplicated and kept down to level 3. Each level item carries a 64-bit provenance (parent, sibling kind, op codes,
sibling indices).

**Probes (where the two sides meet).**
- DIRECT, every level: Y in K, F1 or B2; and Y/2 or sqrt(Y) in B2.
- Level 3: Y = k op Z with k in K and Z in B2 (J_K); Y = s op t with s, t in F1 (J_T3: F1 x F1 streamed against a
  small Bloom filter of level 3 plus binary search, or per item when level 3 is small).
- Level 4: Y = s op Z, s in F1, Z in B2 (J_F1). Level 5: Y = (F1 op K) op Z, Z in B2 (J_F2).

**Coverage.** Follow the tree from X down its costlier child (the spine). At a node with budget r the other child
has cost s <= (r - 1)/2. For c <= 6 that is s <= 2, and siblings of cost <= 2 are exactly K, F1 and F2, all enumerated;
the last step meets B2. So every tree of up to 6 new instructions is covered, and at c = 7 every tree except a (3,3)
root split. DAGs that reuse an inner value are covered only in the forms w + w and w * w (2 of 158 controls are other
DAGs).

**Re-derivation.** Every hit is rebuilt on the CPU from the provenance, its value list is checked by closure over K
(`chainOK`), X and K values are stripped, duplicates dropped, at most 256 chains returned, shortest first. Bloom false
positives die there (`fp=` in the output). The chains go into gpud2's own `offer()` (kind 6), so acceptance, cycle
check, prune, schedule and the exact replay are unchanged.

**Budget.** Work W = sum over jobs of outer x inner. If W exceeds `--deepbudget`, every job runs on the same
systematic random fraction cov = budget/W of its outer index; a level above 2^24 items is subsampled uniformly
(lkeep). A given chain is found with probability about cov x lkeep. Exact (cov = lkeep = 1) at c <= 5.

**Sizes and work per query, measured on the controls (n = pool size).**

| c | levels (n about 195) | work units | CPU, 1 core | T4, projected |
|---|---|---:|---:|---:|
| 3 | X | 2e4-2e5 | 0.3-6 s (mostly setup) | 0.1 s |
| 4 | X, level 3: 400 | 1e7-9e7 | 0.7-8.7 s, mean 2.5 s | 0.1-0.15 s |
| 5 | level 4: 400, level 3: 1e5 | 2e8-1e9 | 9-42 s, mean 28 s | 0.3-0.6 s |
| 6 | 400, 1e5, level 3: 1.6e8 candidates | about 4e10 | about 1 h | 25-60 s exact; 1 s at 1e9 budget |
| 7 | 400, 1e5, 3e5 kept of 1.6e8, level 3: 3.7e10 candidates | about 6e12 | - | sampled only |

The c = 6 and 7 work is dominated by J_F2 (level 5, F2 siblings: 400 x |F1| x n pairs) and J_F1 (level 4).

**T4 projection.** The probes are random 32-byte reads in a 512 MB filter. One CPU core does about 2e7 probes/s
(J_F2 at c = 6: 9.2e6 (F1, K) pairs in 7.0 s, about 15 probes each). A T4 (320 GB/s, one 32-byte sector per probe,
about 30% efficiency for random sectors) does about 3e9 probes/s, so about 150 cores. Per-query fixed cost on the T4:
building B2 (3e7-7e7 keys, at most 4 64-bit atomics each) about 0.05-0.1 s, uploads and launches about 0.01 s. These
are estimates; the Kaggle request measures them (`qms=` and the build/lev/jobs/recon split in the `[GPUDEEP]` line).
Our own nvcc 13.0 (NVIDIA wheel, used only as a compiler) builds the engine for sm_75 with no warnings; every deep
kernel uses 24-62 registers with 0 bytes of spills.

## 3. Implementation

`engine/` (copied from `kaggle/engines/gpud2/`, which is untouched):
- `gpudeep.cu`: gpud2.cu plus, marked "gpudeep (ours)": the deep oracle call after gpud2's oracle on the same X when
  f >= `--deepminf` and gpud2 found no strict gain, with c = min(`--deep`, f) (`--deeplat 1`: also lateral and +slack
  chains, c = lim + 1); `--d2 0` (skip gpud2's oracle); `--otest FILE` (oracle only, lines
  `Q name c X L n k1..kn`, prints `O name c= best= chains= bad= hits= fp= nK= nF1= ms= cov= lkeep= work= <chain>`);
  `--scan 1` (one-shot strict rebuild of every target at c = f, `[SCAN]` lines, R blocks); a `[GPUDEEP]` line per
  puzzle (queries, chains, accepted deep moves, ms per query split into build/levels/jobs/recon, coverage); the deep
  planted tests in `--selftest`.
- `deep.hpp`: host/device helpers (exact division by odd-part inverse, overflow by mulhi, forward and backward op
  codes, blocked Bloom filter, provenance packing).
- `deep_oracle.hpp`: the oracle (DeepParams, the probe and expand bodies shared by the CUDA kernels and the CPU loops,
  DeepOracle with setup, levels, jobs, sampling, re-derivation).
- `gpudeep_engine.hpp`: unchanged copy of gpud2_engine.hpp (header comment only).
- `gpudeep_build.sh`: gpud2_build.sh with file names changed; the self-test after the build runs `--deep 6`.
- CPU stand-in: `g++ -std=c++17 -O3 -march=native -fopenmp -DGPUD2_CPU_ORACLE -x c++ -I engine -o gpudeep_cpu
  engine/gpudeep.cu` (or `bash engine/gpudeep_build.sh cpu EXE engine`): same bodies, single-threaded loops, Bloom
  filter 256 MB.

`scripts/`: `history.py` (all 5,485 strict improvement pairs of `store/best.json` over 222 git versions, to
`runs/history.jsonl`), `pairs.py` (pairs one target's rebuild explains: 420, `data/controls_own.jsonl`), `dag.py`,
`mk_otest.py` (oracle tests from the moves controls and ours), `summ.py`, `mk_pblock.py` (P blocks from the store).

## 4. Kill tests (written before the runs they judge)

- K1 correctness: planted chains in `--selftest` (c = 3 and 6 must be found, c = 7 (3,3) may fail) and every chain
  the oracle returns replays exactly over its pool (`chainOK`, counted as `bad=`). Fail = fix first.
- K2 exact depth <= 5 (threshold from the moves agent's kill test 1, written before my runs): on
  `moves/data/controls.json` at depth 1-5 the oracle finds a chain of at most `depth` instructions on >= 95%.
- K3 depth 6-7 shapes: on the same controls at depth 6-8 with the pool cut to the witness leaves plus 50 (depth 6)
  or 15 (depth 7-8) random pool values, so that the search is complete, >= 90% of the depth-6 entries are found.
  Depth 7 entries whose witness is a (3,3) root split are outside the design and are counted separately. (The first
  draft said 25 extra values at depth 7; cut to 15 before that run for CPU time, after a 33-value test query took
  2 min.)
- K4 (written before the full-pool depth-6 run): on the 29 depth-6 controls with their full pools (87-271 values)
  and the work budget a T4 can spend in about 1 s per query (1e9 work units), the rediscovery must be >= 20%. Below
  that, depth 6 inside the walk is not worth its GPU time against depth 5, and the Kaggle request runs depth 5 only.
- K5 (written after K4, before its run): K4 split by date showed the December frontier's 57-60-bit targets found
  1 of 13 at 1e9. On 4 December misses (2 of 48-50 bits, 2 of 60 bits), rerun at 1e10 work (about 10 s per query on
  a T4) with a 2^26 level cap. If >= 2 of 4 are found, the walk session runs depth 6 at 1e10 on f >= 6 targets;
  otherwise the walk session runs depth <= 5 only and depth 6 goes to the one-shot scan session alone.

## 5. Results

All runs on the CPU stand-in (one core, nice 10), same code as the GPU kernels; CPU Bloom filter 256 MB.

**K1 correctness: pass.** `--selftest --deep 6` passes (planted c = 3 and 6 found, c = 7 (3,3) not required).
Over all 200-odd oracle queries below, 0 returned chains failed the replay (`bad=0` everywhere); Bloom false positives
are rejected in the re-derivation (`fp=` 0-65 per query). nvcc 13.0 builds the GPU version for sm_75 cleanly (no
GPU here, so the GPU path is compiled, not run).

**K2 exact depth <= 5, full pools (87-271 values): pass, 98 of 99 (99%).**

| depth | controls | found (chain <= depth) | CPU s per query, median (max) | work units, median |
|---:|---:|---:|---:|---:|
| 1 | 4 | 4 | 1.0 (2.2) | 1 |
| 2 | 6 | 6 | 2.5 (4.1) | 1 |
| 3 | 28 | 28 | 1.7 (5.7) | 7e4 |
| 4 | 24 | 24 | 2.1 (8.7) | 2e7 |
| 5 | 37 | 36 | 23 (128) | 5.5e8 |

- By root split at depth 5: (2,2) 16 of 16, (4,0) 15 of 15, (3,1) 3 of 3, helper roots 2 of 2. The one miss
  (c000, 48-bit target) is a DAG, not a tree: an inner value (3098) is read twice, so its tree form needs 6.
- One depth-4 control (c024) is also a DAG, X = v + (v + k); it is found through the self step X - k = v + v,
  added for that reason. The c = 1-3 times are the setup (F1 and the CPU Bloom filter), not the search.
- 10 controls rebuild a helper value, not the target (`shape` "noroot"); for those the oracle searched the witness
  root (the value the new chain ends in) with c = depth, an upper bound.

**K3 depth 6-8 shapes, restricted pools (exact): pass.**
- Depth 6 (pool = 6-8 witness leaves + 50, 55-57 values): **29 of 29**, mean 26 s. Splits: (3,2) 12/12, (4,1) 7/7,
  (5,0) 7/7, (5,1), (6,1), helper root 1 each. One found a 5-chain.
- Depth 7 (leaves + 15, 23 values): **12 of 12**, mean 13 s, splits (3,3) 3/3, (4,2) 2/2, (5,1) 3/3, (6,0) 4/4. The
  (3,3) ones are found as another 7-chain: an additive (3,3) tree re-associates into a spine form.
- Depth 8 (searched at c = 7): 1 of 2 found a 7-chain.

**K4 full pools, depth 6, 1e9 work per query (about 1 s on a T4): pass formally, 13 of 29 (45%), but not on the
part that matters.**

| subset | found | coverage cov x lkeep, median |
|---|---:|---:|
| 18-27 Nov records (class A) | 7 of 8 | 0.004 |
| December frontier (1 class A of 7 Dec, 20 class B hybrids of 13-22 Dec) | 6 of 21 | 0.004 |
| - of which targets of 48-50 bits | 5 of 8 | 0.009 |
| - of which targets of 57-60 bits | 1 of 13 (a helper-root case, really a 5-chain) | 0.002 |

The November programs have many alternative depth-6 chains, so a 0.1-1% sample finds one. Today's 57-60-bit
depth-6 rebuilds are close to unique, and sampling does not find them. This matters because f >= 6 targets are
almost all 55-60 bits (f grows with size: max f 4 at 40-44 bits, 5 at 50-54, 6 at 55-59). CPU time 33 min for 29
queries (52-103 s each).

**K5 (1e10 work, 2^26 level cap, 4 December misses): [pending]**

**Depth 7, full pools, 1e9 work: 0 of 3** (stopped after 3 of 10). Coverage cov x lkeep about 1e-7: the levels
alone are 3.7e10 candidates at level 3 and the work about 6e12 units. Depth 7 on full pools is out of reach of a
per-query budget on any of our hardware; only (much) narrower pools or a TPU-host style exhaustive job could do it.

**One-shot scan of a current record (CPU, `--scan 1 --deep 6 --deepminf 5 --deepbudget 1e9`).** scored_0790 (192):
30 targets; gpud2's greedy f per target 0: 8, 1: 6, 2: 4, 3: 2, 4: 3, 5: 6, 6: 1. 7 deep queries (6 exact at c = 5,
23 s each; 1 at c = 6, 78 s), 0 chains, 0 gains, 221 s. As expected on a record (moves: 7 direct strict options in
780 public events). The mitm agent's K3 scans many more records on the CPU.

**Walk integration (CPU, 300 s, 1 chain, `--deep 5 --deepminf 4`) on scored_0369 (196).** 13 rebuild moves (the CPU
stand-in makes each slow), 10 deep queries (1 at c = 4, 3.6 s; 9 at c = 5, 34 s), 0 deep chains, 1 strict Horner
rebuild by gpud2's shapes inside the walk, 0 invalid, the run ends with the record. This only checks that the deep
chains flow through offer, apply and the exact replay; it says nothing about yield (one T4 does in 1 s what this
did in 300 s).

## 6. Kaggle request

[pending]

## CPU-h used

[pending]
