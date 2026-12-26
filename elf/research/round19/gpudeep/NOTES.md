# Round 19 - gpudeep: a depth 4-7 GPU rebuild oracle inside the gpud2 walk

Agent: gpudeep. Work dir `research/round19/gpudeep/`. Nothing outside it was changed. No git writes, no submissions,
0 Kaggle API calls. Local compute: see "CPU-h used" (1 process, nice 10).

## Verdict first

- **Why gpud2 is "depth 2":** its Bloom filter holds only values of cost <= 2 from the pool, so every hit is a tree
  whose two root operands each cost at most 2 (a (2,2) split, 5 instructions, plus a few 6-instruction forms). A
  cost-3 side would need about 2e10 values per query. The public's strict rebuilds are mostly depth 5-7 with other
  splits ((2,2) is 4 of the 36 the moves agent resolved), and on 100-149 records there is almost nothing to remove
  (f >= 5 for 0.1% of targets), which fits our 1 gain per 9-11 T4-h.
- **Built: `engine/` (gpudeep), a spine meet-in-the-middle** that covers every rebuild tree of up to 6 new
  instructions (7: all but a (3,3) root split), GPU kernels plus a CPU stand-in, run after gpud2's oracle inside its
  walk (strict gains only) or as a one-shot scan of every target. nvcc 13.0 compiles it for sm_75 cleanly (no
  spills); no GPU here, so the GPU path is compiled, not run.
- **Positive controls (moves' 158): exact depth <= 5: 98 of 99** (the miss is a DAG, outside the tree family; our
  own history controls at depth <= 5: 28 of 29, the same miss);
  restricted pools: depth 6 29 of 29, depth 7 12 of 12. **Full pools, depth 6, sampled at about 1 s per query on a
  T4: 13 of 29, but 1 of 13 on today's 57-60-bit cones; at about 10 s: 2 of 4, again 0 of 2 at 60 bits.** Today's
  60-bit depth-6 rebuilds are close to unique: they need the exact query (about 40-120 s on a T4, projected). Depth
  7 on full pools is out of reach (about 6e12 work units per query).
- **What it can do on a T4:** exact depth <= 5 at about 0.3-0.6 s per query (gpud2: 0.06 s) covering all
  5-instruction trees, inside the walk; exact depth 6 on the ~145 cones of 7 in today's 150-259 records as a one-shot
  (about 3-4 T4-h). No local finds (`finds/` is empty; one record scanned on the CPU, 0 gains).
- **Expected yield: about 0.1-0.3 merged per T4-h in the walk (1-3 per 11 h session) plus 0-5 once from the scan.**
  That is at best 1-3 times gpud2, and nowhere near gold's need (about 70 a day). It is a cheap test, not a lever
  for gold. **Kaggle request (section 6): one scan session (5 h, also the smoke test), then one 11 h walk session;
  park on 0 merged.**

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
  deeper oracle has nothing to work on. Our two gpud2 sessions (15 Dec: 9 puzzles of 150-179 in 9 h; 25 Dec: the 95
  puzzles of 112-149 in 11 h) merged 1 each (1 per 9-11 T4-h).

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
root split. DAGs that reuse an inner value are covered only in the forms w + w and w * w. 4 of the 158 control
witnesses are DAGs: one is found through the self step after re-association, one (depth 5) is missed, two (depth 6)
are found as other chains.

**Re-derivation.** Every hit is rebuilt on the CPU from the provenance, its value list is checked by closure over K
(`chainOK`), X and K values are stripped, duplicates dropped, at most 256 chains returned, shortest first. Bloom false
positives die there (`fp=` in the output). The chains go into gpud2's own `offer()` (kind 6), so acceptance, cycle
check, prune, schedule and the exact replay are unchanged.

**Budget.** Work W = sum over jobs of outer x inner. If W exceeds `--deepbudget`, every job runs on the same
systematic random fraction cov = budget/W of its outer index; a level above the level cap (default 2^24 items) is
subsampled uniformly (lkeep = kept share of the most sampled level). A given chain is found with probability about
cov x lkeep. Exact (cov = lkeep = 1) at c <= 5.

**Sizes and work per query, measured on the controls (n = pool size).**

| c | levels (n about 195) | work units | CPU, 1 core | T4, projected |
|---|---|---:|---:|---:|
| 3 | X | 2e4-2e5 | 0.3-6 s (mostly setup) | 0.1 s |
| 4 | X, level 3: 400 | 1e7-9e7 | 0.5-8.7 s, median 2.1 s | 0.1-0.15 s |
| 5 | level 4: 400, level 3: 1e5 | 2e8-2e9 | 4-128 s, median 23 s | 0.3-0.6 s |
| 6 | 400, 1e5, level 3: 1.6e8 candidates | 3.5e10-1.2e11 | about 1-3 h | 40-120 s exact (+ host sort); 1 s at 1e9 |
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
  `--scan 1` (one-shot strict rebuild of every target at c = f, `[GPUDEEP-SCAN]` lines, R blocks); a `[GPUDEEP]` line per
  puzzle (queries, chains, accepted deep moves, ms per query split into build/levels/jobs/recon, coverage); the deep
  planted tests in `--selftest`.
- `gpudeep_core.hpp`: host/device helpers (exact division by odd-part inverse, overflow by mulhi, forward and backward op
  codes, blocked Bloom filter, provenance packing).
- `gpudeep_oracle.hpp`: the oracle (DeepParams, the probe and expand bodies shared by the CUDA kernels and the CPU loops,
  DeepOracle with setup, levels, jobs, sampling, re-derivation).
- `gpudeep_engine.hpp`: unchanged copy of gpud2_engine.hpp (header comment only).
- `gpudeep_build.sh`: gpud2_build.sh with file names changed; the self-test after the build runs `--deep 6`.
- CPU stand-in: `g++ -std=c++17 -O3 -march=native -fopenmp -DGPUD2_CPU_ORACLE -x c++ -I engine -o gpudeep_cpu
  engine/gpudeep.cu` (or `bash engine/gpudeep_build.sh cpu EXE engine`): same bodies, single-threaded loops, Bloom
  filter 256 MB.

`scripts/`: `history.py` (all 5,485 strict improvement pairs of `store/best.json` over 222 git versions, to
`runs/history.jsonl`), `pairs.py` (pairs one target's rebuild explains: 420, `data/controls_own.jsonl`), `dag.py`,
`mk_otest.py` (oracle tests from the moves controls and ours), `summ.py`, `mk_pblock.py` (P blocks from the store).

## 4. Kill tests

When they were written: K2's threshold is the moves agent's kill test 1, written before my runs, but I wrote it here
after the K2 run; K3 was written while its depth-6 run was one query in; K1, K4 and K5 before their runs.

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

**Own controls from git history** (`data/controls_own.jsonl`: 420 store improvements that one target's rebuild
explains; tested: the 32 random-like ones of depth 3-6 with pools of at most 300 values, almost all from 18-27 Nov):
depth 3-4 5 of 5, depth 5 23 of 24, depth 6 4 of 6 (sampled at 1e9 work, cov x lkeep 0.11). The depth-5 miss is the
same scored_0661 DAG as c000 above. 15 min.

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

**K5 (1e10 work, about 10 s per query on a T4, 2^26 level cap, 4 December misses of K4): 2 of 4, so by its rule the
walk session runs depth 6 at 1e10, but the part that matters failed again.** Found: c129 (50 bits, cov x lkeep 0.33)
and c135 (48 bits, 0.54). Not found: c127 and c137 (both 60 bits, 0.14 and 0.15). So at 10 s per query the 48-50-bit
depth-6 rebuilds are found about as often as the coverage says, and the 60-bit ones (the ones with f = 6 to remove)
are 0 of 2 on top of 1 of 13 at 1e9. Depth 6 on today's 55-60-bit cones needs the exact search: about 3.5e10-1.2e11
work, i.e. 40-120 s per query on a T4 (projected), which is the one-shot scan session's setting, not a walk's.
CPU time 41 min for 4 queries (590-640 s each).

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

Two GPU sessions, about 15 T4-h in all: a one-shot scan (also the smoke test), then one walk session. No other
change; no runner change (`log_tag` already exists; the tag `[GPUD` matches both `[GPUD2]` and `[GPUDEEP...]` lines).

**Files.** Copy `research/round19/gpudeep/engine/` to `kaggle/engines/gpudeep/`: `gpudeep.cu`, `gpudeep_engine.hpp`,
`gpudeep_core.hpp`, `gpudeep_oracle.hpp`, `gpudeep_build.sh` (the names are unique among the engines, since the runner
copies all sources into one directory). Profiles: `research/round19/gpudeep/kaggle_request/profile_tasks_gpudeep_scan.json`
and `profile_tasks_gpudeep_a.json` (and `_b.json`, the `--deep 0` control, only if asked for later). Suggested
NOTICE_engines.md entry: "`gpudeep.cu`, `gpudeep_engine.hpp` (from kaggle/engines/gpudeep; run only by the GPU profiles
`tasks_gpudeep_*`): copies of our gpud2.cu / gpud2_engine.hpp (nagendraadisesha, Apache 2.0, on goodpjw2008's triwalk,
Apache 2.0) with a second, deeper oracle added by us (marked "gpudeep (ours)"); `gpudeep_core.hpp`,
`gpudeep_oracle.hpp`, `gpudeep_build.sh` are ours."

**Engine kind and build.** `"kind": "elf"`, `"main": "gpudeep.cu"`, `"includes": ["gpudeep_engine.hpp",
"gpudeep_core.hpp", "gpudeep_oracle.hpp", "gpudeep_build.sh"]`, `"bin": "gpudeep"`, `"compile": ["bash",
"{src}/gpudeep_build.sh", "gpu", "{exe}", "{src}"]`, `"log_tag": "[GPUD"`. The build is gpud2's (gencodes sm_60, sm_75,
the detected GPU, PTX), then `--selftest --horner 1 --deep 6` on the GPU. Failure prints `GPUDEEP BUILD FAILED:
<reason>` and the engine is dropped, which ends the session (it is the only engine).

**Session 1, scan (budget 5 h, `tasks_gpudeep_scan`).** mid_rand 150-259, random-like, 600 s per task, args
`--chains 1 --horner 1 --scan 1 --deep 6 --deepminf 4 --deepbudget 1.5e11 --deeplevelcap 134217728`: for every
target of every record, gpud2's oracle at c <= f, then the deep oracle when f >= 4 (exact at c = 4 and 5, and at
c = 6 exact up to about n = 250 pool values, with level 3 kept whole up to 1.3e8 items; host memory peak about
4-5 GB per query, Kaggle sessions have about 30 GB). 333 puzzles; about 870 deep queries at c = 4, 430 at c = 5 and
145 at c = 6 (private chain counts of today's records; gpud2's greedy f differs a little). Expected per puzzle:
- `[GPUDEEP-SCAN] scored_0790 192 -> 192 targets=30 gains=0 f: 8 6 4 2 3 6 1 0 0 0 invalid=0 dt=...s`
- `[GPUDEEP-SCAN] scored_0790 dev=Tesla_T4_cc7.5 q=7 chains=0 qms=... cov=... lkeep=... by_c(n/ms)= 5:6/... 6:1/...`
  (`dev=` must name the GPU; on the CPU stand-in this is `cpu-deep`).

Checks: built engines ['gpudeep']; `invalid=0` everywhere; no `exit` or `timeout` lines; the T4 times
(projections): c = 4 about 0.1 s, c = 5 about 0.3-0.6 s per query (CPU stand-in: 2 s and 23 s), c = 6 exact about
40-120 s on the GPU plus 10-20 s of host-side level sorting. **Stop and report if c = 5 takes more than 2 s or c = 6
more than 5 min on the T4.** Expected finds: 0-5 strict gains (each is an R block, validated by the runner as
usual); 0 is not a kill (moves: one-shot options are about 1% of public events).
Expected session length: 3-4.5 h (145 c = 6 queries dominate). The c = 6 part of this session is the direct test of
the K5 question on today's records: exact depth 6 on every cone of 7.

**Session 2, walk (budget 11 h, `tasks_gpudeep_a`), only after a clean session 1.** mid_rand 150-259, 600 s per task
(about 66 tasks, longest records first), args
`--chains 4 --horner 1 --deep 6 --deepminf 4 --deepbudget 1e10 --deeplevelcap 67108864` (K5's rule; the cheaper
variant `--deep 5` drops the c = 6 queries and keeps exact c <= 5): gpud2's walk
unchanged, plus a strict-only deep query (c = f, at most 6) on the move's target when gpud2's shapes found no strict
gain. Per task the log has gpud2's line and:
`[GPUDEEP] scored_0369 c=5 dev=Tesla_T4_cc7.5 q=... chains=... hits=... fp=... deep_acc=... qms=... build/lev/jobs/recon
ms=.../.../.../... cov=... lkeep=... by_c(n/ms)= 4:.../... 5:.../...`; `deep_acc` = strict rebuilds applied in the
walk that gpud2's oracle had just missed on the same target (a strict step in the walk, not necessarily below the
record). Projected throughput (from the f distribution: the move's best of 6 sampled targets has f = 4 in about 34% of
moves, 5 in 15%, >= 6 in 8%): GPU time per move about 0.06 s (gpud2) + 0.03 (c = 4) + 0.06 (c = 5) + 0.8 (c = 6 at
10 s), so the 4 chains share about 1 rebuild move per second (gpud2 alone: about 10), about 360 deep queries per 600 s
task (c = 4: 215, c = 5: 95, c = 6: 50). With `--deep 5`: about 4 moves per second.
Expected yield: 0.1-0.3 merged per T4-h (1-3 in the session; gpud2 alone: 1 per 9-11 T4-h on 112-179, the moves
agent's estimate for an exact depth 5-6 walk: 0.2-0.5).

**Kill rule for session 2.** 0 merged: park gpudeep (report deep_acc, qms by c and coverage). 1-2 merged: report,
wait for the user (comparable to gpud2, which was parked on the same rule). >= 3 merged: report; worth the B control
(`profile_tasks_gpudeep_b.json`, the same binary with `--deep 0` on the same band) and a second session.

Report: merged and kernel gain, runs, total `invalid`, median `qms` per c (by_c), total deep_acc and drops, GPU name.

## CPU-h used

About 2.9 CPU-h, one process at a time, nice 10: oracle tests 2.3 h (K2 20 min, helper-root reruns 6, K3 17, K4 33,
K5 41, depth 7 6, own controls 15), single-query profiling 8 min, scan and walk tests 9 min, history and control extraction 12 min,
builds 4 min. No GPU, no Kaggle calls.

## Sources and licences

- Engine base: our gpud2 (nagendraadisesha's gpu_d2_triwalk.cu, Apache 2.0, on goodpjw2008's triwalk, Apache 2.0);
  everything marked "gpudeep (ours)" and the two new headers are ours.
- Controls: `research/round19/moves/data/controls.json` (read only), built from our store history; own pairs from
  `git log -- store/best.json` (our store).
- nvcc for the compile check: NVIDIA's `nvidia-cuda-nvcc`, `-runtime`, `-cccl`, `-nvvm`, `-crt` 13.0 wheels from
  PyPI, installed into `dl/cuda13/` (NVIDIA's CUDA toolkit licence), used only as a compiler; nothing from them is in
  `engine/`. Nothing from the excluded sources.

## Files

- `engine/`: the engine (section 3). `kaggle_request/`: the three profiles.
- `scripts/`: history.py, pairs.py, dag.py, mk_otest.py, mk_pblock.py, summ.py.
- `data/`: controls_own.jsonl (420 own pairs), otest_moves.txt (158 oracle tests), otest_moves_le5.txt,
  otest_moves_r.txt (restricted pools), otest_own.txt (130 own tests; the 32 with depth <= 6 and pools <= 300 were
  run, the others are Nov programs with pools of up to 2,094 values or depth 7-9), otest_meta.json.
- `runs/` (bulky, not for git): history.jsonl (33 MB), all otest outputs (`otest_*.out`), scan and walk logs, the
  CPU and GPU binaries. `dl/cuda13/` (271 MB): the nvcc wheels.
