# Round 19 - mitm: exact meet-in-the-middle single-target rebuild

Agent: mitm (Opus). Work dir: research/round19/mitm/. Nothing outside this directory is changed; no git writes, no
Kaggle calls, no submissions.

## Verdict first

- **No jackpot. finds/ is empty: 0 programs shorter than the store.** 1,080 exact depth-4/5 rebuild queries on
  current records and on 96 at-record plateau variants of 24 records (172-260 instructions) found 0 gains; the
  all-solutions join found 0 on multi's five kill-test programs and 0 on 18 current records.
- **The engine works and is fast at depth 5.** Exact meet-in-the-middle single-target rebuild (src/mitm.cpp,
  C++17, multithreaded): K1 planted chains 100% inside coverage; K2 rediscovers 91 of 99 of moves' depth 1-5
  controls (34 of 37 at depth 5, all 8 misses are outside the single-target definition: DAG sharing, no single
  root, or a different cut) and 9 of 10 depth-6 controls, all 6 of our own git controls; every find is spliced,
  scheduled into 48 registers and accepted by the referee. Depth 5: 1.3e8 hash lookups, ~2.6 s per X on 2 threads.
- **Exact depth 6 is the wall (K4 fails at 200+).** 5e10 lookups per X at a pool of 163 and ~2.4e11 at 240
  (n^4), without the (1,1) cost-3 hole: 2-4 min per X on a T4. Affordable at 150-170 or with a cost-3 Bloom filter
  (25 GB: A100-80GB or a TPU host), not inside a T4 walk at 200+.
- **Walk + oracle: built, measured, undecided.** Variants cost 93 CPU-s (200+) and 49 CPU-s (150-199) each; 0 of
  96 bounds the hit rate below ~3% per variant, which does not test moves' expected 0.1-1%. Their 2,000-variant
  kill test is ~40-52 CPU-h: one TPU-host session with scripts/hostrun.sh (Kaggle request below). Do that before
  any GPU build-out; stop the walk-oracle line if it gives 0-1 finds.
- **Joint "all-solutions" add-on (multi's section 5): FAIL** (0 on the five kill-test programs, 0 on 18 current
  records; planted control 4 of 5). The deciding number is now measured: equal-cost alternatives per value average
  1.6-3.7 for cuts of 2-4 on the pre-release programs (13-66 for cuts of 4-5 on today's records, heavy-tailed),
  but none of the hundreds of shared-value candidates per batch saves an instruction. Not worth more compute.
- CPU used: about 5.6 CPU-h (limit ~10), 2 engine threads, nice 10.

## Problem as built here (written before the experiments)

- Input: a valid program (store format) and one value X of it (a target or an intermediate).
- Cut C(X) (scripts/progdag.py): X plus every value that becomes dead when X's own instruction is dropped, with the
  program's derivations (the maximum fanout-free cone). Freed = |C(X)| instructions.
- Pool P(X): starting values plus every needed value outside C(X) and outside desc(X) (values that depend on X, so no
  cycle can form). The rebuild may read any pool value at any point; the scheduler places the chain afterwards.
- Search: the fewest new instructions k (all new values form a tree over pool leaves) that produce X from P(X).
  Gain = |C(X)| - k. A gain needs k <= |C(X)| - 1, so the search depth for X is |C(X)| - 1.
- Splice: program minus C(X) plus the new chain, then a value-set prune (any other value that is no longer needed goes
  too), then a 48-register schedule, then `common.check` (the referee, src/validate.py).

Cut sizes on today's records of 150-300 instructions (335 programs, 64,073 values; progdag.py): 1: 42,813,
2: 11,081, 3: 5,186, 4: 2,763, 5: 1,445, **6: 616, 7: 168, 8: 1**. So a one-shot rebuild on our records needs exact
depth 5 on 616 cuts and depth 6 on 168; depth 7 on one.

## Kill tests (written before any experiment)

- K1 correctness: on planted chains (random pool from a real program, random tree of k = 1..6 new instructions) the
  engine finds a chain of cost <= k in 100% of cases inside its stated coverage; every reported chain replays exactly;
  every spliced program it writes passes `common.check`. Fail = fix before anything else.
- K2 rediscovery (the brief's kill test, refined): positive controls are historical improvements that are exactly one
  single-target rebuild of an older program (scripts/controls.py from `git log -- store/best.json`, and the "moves"
  agent's controls.json when it appears). The engine, run on the OLD program with no hint of X, must rediscover a
  gain on at least half of the depth-5+ controls within the per-puzzle time a T4 or a TPU host could afford: 10 CPU-min
  per program here for depth <= 5, and for depth 6-7 a projected <= 60 s per X on one T4 (or <= 10 s per X on a TPU
  host). If not, the private-yield case fails and NOTES.md says why (shape outside coverage, pool definition,
  registers, or cost).
- K3 yield on today's records: one-shot exact search of every cut of size >= 6 (depth |C| - 1) on the 150-300
  records, as far as the CPU budget allows. Any valid program shorter than the record goes to finds/. Expected ~0 (the
  public says one-shot depth-6 scans are exhausted); 0 here only means "nothing left one-shot", not "engine useless".
- K4 throughput: time per X against depth 3..7 on real pools. If exact depth 6 needs more than ~1e11 hash probes per
  X (more than ~60 s on a T4 at ~2e9 probes/s), an exact depth-6/7 GPU walk is not affordable on our quota and the
  scaling plan must fall back to restricted shapes (what the leaders do).
- K5 walk oracle (added for the coordinator's request; written down after the run had started, so the expectation
  is moves' rate, not a number of mine): exact depth 5 on every cut of 6+ of
  at-record plateau variants of 12 puzzles (records 172-260, 4 variants each, triwalk plateau walk as in round 11
  xcone); then the same on 12 puzzles of 175-199, with depth 4 on cuts of 5 added. Expected at moves' 0.1-1% per variant: 0-0.5 finds, so 0 finds is not a kill here; one find is the
  jackpot and a strong pass. The test measures cost per variant, which decides where the walk oracle can run.

## Engine design (src/mitm.cpp, about 400 lines of C++17, plus scripts/)

Per query (X, K, pool P), iterative deepening k = 1..K:

- Tables. L0 = P (n = 120-260 values). L1 = every p op q over P (about 1.15 n^2: 5e4-8e4 values) with one derivation
  each. L2 = every L1 op P and L1 op L1-self value not already in L<=1 (about |L1| * n: 1.1e7-2.1e7 values). One
  open-addressing hash table holds (value, level) for L<=2, on 2 MB huge pages at load <= 0.4 (0.3-0.7 GB);
  building it takes 1.5-1.7 s per query on one thread. Limit and exact division are enforced everywhere.
- Search ("spine" decomposition, follow the bigger child). chk(y, b) asks "is y reachable with <= b new
  instructions". If b <= 2 it is one table lookup. Otherwise peel a side operand w of level c <= b - 1 - c (c = 0, 1,
  2; the side is a table value, so its own cost is c) in each of the 6 inverse forms (y = x + w, x - w, w - x,
  x * w, x / w, w / x) and recurse on the other operand x with budget b - 1 - c. Divisibility uses a precomputed
  odd-part inverse, products use 128-bit checks, the c = 2 multiplicative form uses the divisors of y (Pollard-Brent).
  Lookups for budget-2 children are batched 32 at a time with prefetch.
- The one shape the tables cannot answer is a cost-3 node with two cost-1 children (y = u op v, u, v in L<=1; "M",
  about 3e9-6e9 pair values, too big to store). At depth <= 4 it is checked exactly at once (two-pointer / divisor
  scan, about 0.4 ms each). At depth 5 the values are deferred (8e4-1.7e5 per X) and answered in one batched pass
  per program: all pairs of L<=1(whole program) (about 2.6e9 pairs per op) are formed once and probed against a
  value-ordered bitmap plus a hashed bitmap of the deferred values; a per-query validity mask on every L<=1 value
  (bit q set iff the value is in L<=1 of query q's own pool) removes the pairs that read X, its cut or its
  descendants. Hits are verified against the query's own tables and the chain is recovered by a targeted re-run.
  At depth 6 the deferred set would be ~2e8 values per X, so depth 6 here skips the M hole (coverage loss,
  measured below).
- Coverage: exact for every tree of cost <= 5 and for every tree of cost 6 whose spine does not end in a (1,1)
  cost-3 node; cost 7 except (3,3) root splits if the M hole is answered. Not covered: chains in which one new value
  is read twice (DAG sharing, e.g. Horner with a reused new value), and rebuilds that free values outside the
  program's own MFFC of X (another derivation choice) or keep part of X's old cone (sub-cut; scripts/rebuild.py has
  an optional sub-cut query mode for this, not used in the measurements).
- Output chains replay exactly (checked by every caller), then scripts/rebuild.py splices: old derivations minus
  the cut plus the chain, dead-code elimination from the targets, a topological order that keeps the old order
  (chain at X's old slot), then src/sched.cpp (first-free register emission, then a segment-move annealer on the
  order when the peak exceeds 48), then `common.check`.
- Files: src/mitm.cpp (engine), src/sched.cpp (48-register scheduler), scripts/progdag.py (cut and pool),
  scripts/rebuild.py (one program: queries, engine, splice, schedule, referee, finds/), scripts/planted.py (K1),
  scripts/runcontrols.py and scripts/controls.py (K2), scripts/variants.py and scripts/walkdump.sh (walk oracle on
  plateau variants), scripts/showchain.py.

## Results

### K1 correctness: PASS (inside the stated coverage)

- Planted trees (scripts/planted.py; pool = all values of a real record, random trees of k new instructions over it,
  the engine asked for X with budget k): scored_0450 pool, k = 3, 4, 5: 12/12 each; scored_0146 pool (n = 244),
  k = 4: 10/10, k = 5: 10/10 and 10/10 again after the phase-B change. Every returned chain replayed exactly.
  Not planted at k = 6 (an exhaustive miss at k = 6 costs up to ~1 CPU-h each here).
- Every splice the scripts wrote (91 control splices, 6 git control splices, 9 depth-6 control splices) passed
  `common.check` with 48 registers; peak register use median 43, max 48.

### K2 rediscovery: PASS

Controls are run on the OLD program; X is the control's target but the search has no other hint (full pool, full
cut, depth min(|C| - 1, 5), or 6 for the depth-6 sample with the M hole skipped at depth 6: src/mitm.cpp as
built to runs/mitm6).

moves' controls.json (class A = real old records, B = hybrids), found = a strict gain spliced into 48 registers
and accepted by the referee:

| depth | A | B | all | search time per X when found (2 threads) |
|---:|---:|---:|---:|---|
| 1-2 | - | 10/10 | 10/10 | < 0.1 s |
| 3 | 13/14 | 13/14 | 26/28 | median 0.4 s |
| 4 | 7/8 | 14/16 | 21/24 | median 0.5 s, max 2.4 s |
| 5 | 17/19 | 17/18 | 34/37 | median 1.0 s, p90 2.9 s, max 5.6 s |
| 6 (10 smallest, n 128-166) | 3/3 | 6/7 | 9/10 | 2 found at depth 5 (< 0.4 s); 7 at depth 6 in 5-134 s (median 27 s); 1 timeout at 400 s |

Our own git controls (scripts/controls.py, single-target rebuilds between consecutive store versions): depth 3, 4
and the four depth-5 ones (scored_0001, 0003, 0004, 0150): 6/6, 0.5-2.1 s each. (The 16 depth-7 git controls,
round 4's wide2 finds, were not run: exact depth 7 is out of CPU reach; see K4.)

The 8 misses at depth 1-5 are all outside the single-target definition, none is a search failure:
- 2 share a new value (DAG, not a tree): c024 (depth 4) and c000 (depth 5, Horner with the new value 3,098 read
  twice).
- 3 are "noroot" in moves' terms (the removed set is not the cone of one rebuilt value): c082, c003, c123.
- 3 free a set that is not the program's own cut of X: c044 (one removed value lies outside X's MFFC under the
  program's derivations; another derivation choice frees it), c095 (keeps part of X's old cone: a sub-cut, which
  `rebuild.subcuts` enumerates; not used in the runs), c104 (same family).
- In 3 controls the engine's chain is shorter than the historical witness (c046 at depth 3; c047 and c053 at depth
  6 found depth-5 chains, gain 2-3 instead of 1-2).

Against moves' engine kill test 1 (>= 95% found within depth, >= 80% spliced): 91/99 = 92% found at depth 1-5
(100% of finds spliced); 96% if the 3 noroot entries are left out. The brief's K2 (>= half of depth 5+) passes
clearly.

### K5 walk oracle on plateau variants: 0 finds in 96 variants (not a kill at this sample size)

- Variants: plateau walks from today's records (research/round11/xcone tw_dump: stock triwalk moves, up-move
  probability 2e-5, cap 0, 45 CPU-s limit), set dumped at cost == record every 2,000 accepted moves; variants 1, 3,
  5, 7 of each walk (2,000-14,000 accepted moves from the record). Value set -> derivation DAG (closure order,
  scripts/variants.py SetDag) -> exact rebuild of every cut -> splice, schedule, referee.
- walk1, 200+ band: 12 records of 172-260 (the 200+ records with the most cuts of 6+, plus 4 records that changed
  in the last 48 h and have cuts of 6+): 48 variants, 388 queries (cuts of 6+ at depth 5, median 9 per variant),
  **0 gains**. 46.7 s wall per variant on 2 threads (median 45.8, max 101): per query 1.0 s table build + 2.6 s
  depth-5 search (1.34e8 lookups, 1.0e5 deferred M values), plus 17 s phase B per variant.
- walk2, 150-199 band: 12 records of 175-199 with the most cuts of 6+: 48 variants, 642 queries (365 cuts of 6+ at
  depth 5, 277 cuts of 5 at depth 4), **0 gains**. 24.4 s wall per variant (median 25.4, max 35): depth 5 1.2 s and
  8.0e7 lookups per X, depth 4 0.06 s, phase B 6.4 s per variant.
- The walks never went below the record (at-record plateaus by construction).
- moves' expected rate (0.1-1% per variant) gives 0.1-1 finds for 96 variants, so 0 neither passes nor kills;
  with 0 of 96 the rate is below ~3% per variant (95% bound). Their kill test needs 2,000 variants: ~40 CPU-h at
  these costs (93 CPU-s per variant at 200+, 49 at 150-199), which is a TPU-host job (see the Kaggle request).

### K3 one-shot on today's records: 0 gains (as expected)

Exact depth 5 on every cut of 6+ of 8 current records (the 5 records of 150-260 that changed in the last 48 h and
have such cuts: scored_0815, 0258, 0265, 0217, 0117; and the three 200+ records with the most: 0146, 0788, 0698):
50 queries (32 cuts of 6, 18 of 7), all "none" (exhaustive), 2-41 s wall per program. Depth 6 one-shot was not run
on records (see K4 for its cost). Together with the walk variants that is 1,080 exact depth-4/5 queries on
current-record neighbourhoods and 0 gains.

### K4 throughput: depth 5 is cheap, exact depth 6 is 5e10-2.4e11 lookups per X

Measured on this container (4 cores shared with 3 other jobs; 2 engine threads; one hash lookup is a DRAM miss):

| depth | lookups per X | time per X here | notes |
|---:|---|---|---|
| 3 | 3e2 | < 0.01 s | exact M checks inline |
| 4 | 1.5e5-1.8e5 | 0.04-0.07 s | plus ~1e3 exact M checks |
| 5 | 0.5e8-2.4e8, mean 1.34e8 (388 queries, n 172-260) | mean 2.6 s, max 8 s | plus 1.0e5 deferred M values per X; phase B 17 s per program for all its queries |
| 6, M hole skipped | n = 163: > 2.2e10 in the first of three stages alone; ~5e10 in all (stage counts x per-item cost); n = 240: ~2.4e11 (cost grows as n^4) | n = 163: > 400 s exhaustive; found controls 5-134 s | M hole at depth 6 would add ~2e8 deferred values per X |
| 7 | ~1e13 and up | not run | needs restricted shapes or an F3 filter |

Table build: 1.0 s per query (n = 200-260), 0.25 s at n = 150. Lookup rate 2-4e7 per s per thread.

So K4 as written: exact depth 6 needs more than 1e11 probes per X on the 200+ programs (2.4e11), i.e. 2-4 min per X
on a T4 at 1-2e9 probes per s: not affordable inside a walk there. At n = 150-170 it is ~5e10 (25-50 s per X on a
T4), affordable for a few cuts per program. Depth 5 everywhere is cheap (0.1 s per X on a T4).

## All-solutions join (multi's section 5 add-on, the coordinator's second request)

Built as a variant of the engine (src/mitmall.cpp -> runs/mitmall, env MITM_ALL = cap): instead of stopping at the
first chain it records every distinct new-value set of cost <= K (level-2 tables values and level-2 side values are
expanded into all their u op p derivations; M holes are enumerated exactly at depth <= 4 and skipped at depth 5, so
depth-5 counts are lower bounds). scripts/alljoin.py: every X with a cut of 2-5, K = |cut| (d = 0) and |cut| + 1
(d = 1, depth <= 5); index every new value h of every solution with its cone size a; pairs of solutions for two
different X (neither in the other's cut) that share h with a > d1 + d2 are spliced jointly (both cuts out, both
chains in, a chain value whose recorded derivation would read a freed value or close a cycle is re-derived in one
instruction from safe values), scheduled into 48 registers and checked.

Kill test written before the runs (multi's rule): the five pre-release programs of scored_0857, 0204, 0494, 0594,
0117 (old side of moves' last >= 3-gain event after 22 Dec; the public found 17 instructions on them), plus planted
two-user hubs as the positive control (same construction as multi's plant.py, re-implemented in alljoin.plant: delete
a non-target value q with 2 users, re-derive each user through its own fresh value, valid program one longer).
Pass = any strict gain on the five; the control must recover most plants.

- Control: 4 of 5 plants recovered (193 from 194, through the hub; seed 1 on scored_0857's old program). The miss
  is a plant whose hub operands fell inside the user's cut of 6, beyond the depth-5 limit. (First version: 1 of 3,
  because the recorded derivation of the shared hub read the other user; fixed by the re-derivation step.)
- Kill test: **0 gains on 0 of 5 puzzles (FAIL, as multi's own engine).** 99-129 queries, 3-31 joint candidates
  per program; 75 of 91 candidates spliced to a valid program, none shorter (sharing h only saves when
  neither chain needs extra values around it; the cone-size estimate over-counts); 62-134 s per program on 2 threads.
- lambda, the number multi's section 5 hinges on (distinct equal-cost new-value sets per value, pooled over the five
  programs): cut 2: mean 1.6 (74% have only the current one), cut 3: 2.2 (69%), cut 4: 3.7 (37%), cut 5: >= 7.1
  (32%; M holes skipped, so a lower bound), max 84. That is multi's "1-10", so its central estimate (about 0.1
  joint gains per program per level) stands and the add-on is not worth more compute.
- Also run on 18 current records (154-254 instructions; the records that changed in the last 48 h): 1,833
  queries, 436 joint candidates, 200 valid splices, **0 shorter**, 964 s wall in all. lambda on these current
  records is higher at the deeper cuts: cut 2: mean 1.7 (66% only one), cut 3: 4.1 (41%), cut 4: 13.1 (21%),
  cut 5: >= 65.7 (14%; heavy tail, max 810 on scored_0411 and 0257). So on today's records lambda for cuts of
  4-5 is above multi's 1-10, but the join at d <= 1 still found nothing: equal-cost alternatives are plentiful,
  shared ones that save an instruction are not.

## Walk + oracle (the coordinator's request)

- Built and run offline: a value-set walker dumps at-record sets every GAP accepted moves; scripts/variants.py turns
  each set into a derivation DAG and runs the exact rebuild on every cut of MINCUT+; a strict gain is spliced,
  scheduled into 48 registers and checked by the referee, and since the variant is at record length it is a program
  shorter than the record (finds/). scripts/hostrun.sh runs (puzzle, seed) workers in parallel on a big host.
- Walker used: research/round11/xcone tw_dump (our modified copy of goodpjw2008's triwalk, Apache 2.0), stock moves
  at up-move probability 2e-5, cap 0 (the recipe moves' kill test names). Slowcool (kaggle/engines/slowcool, Apache
  2.0) would plug in the same way: its `curSetOrdered()` gives the set; a dump in `endCycle()` when cost == best
  (or best + 1) every N cycles is the same three-line hook as tw_dump's `maybeDump`, and a find can go back into it
  as a state with `loadSet`. Not built here: slowcool needs its build script and config, and the measurement
  does not depend on which plateau walker made the sets.
- Cost per variant (measured): 200+ band 47 s wall on 2 threads = 93 CPU-s (~39 variants per CPU-h); 150-199 band
  49 CPU-s (~73 per CPU-h). The 2,000-variant kill test is ~40-52 CPU-h: one TPU-host session, or ~1 T4-h after a
  GPU port.
- Incremental mode (designed, not built): with dense dumps (GAP 10-100) most queries differ from the previous
  variant's by a few pool values. Only chains that read a new value can be new: outer loops over the new values, hole
  probes against a small cache-resident filter of the L<=2 values that need a new value (about 5e5 per new pool
  value), and phase B only on pairs with a new member. Estimated 20-50x less work per variant, which is what would
  let a CPU walker run the oracle at every few hundred accepted moves.

## Scaling plan

GPU (Kaggle T4 x2, ~60 T4-h a week over two accounts; Colab Pro A100):
- Per query on the device: L1 (n^2) and L2 (|L1| * n, 1-2e7) in one open-addressing table, 8-byte entries
  (value << 2 | level) at load 0.5: 256-512 MB, built in ~10-20 ms. Two T4s hold many queries at once.
- Depth 5: flatten the spine into a work list (stage c = 0: n * 6 depth-4 subproblems; c = 1: |L1| * 6 budget-3
  children, each n * 6 lookups; c = 2: |L2| * 5 lookups) and run one warp per frontier item: 1.3e8 lookups per X
  = 0.07-0.13 s at 1-2e9 random 8-byte probes per s. The M holes (1e5 per X) go to a per-program pair join over
  L<=1 (2.6e9 pairs per op, value-ordered bitmap probe, 1-3 s on a T4).
- So one variant (median 9 cuts of 6+) costs ~2-4 s on a T4: 1,000-2,000 variants per T4-hour, against ~39 per
  CPU-hour here. moves' kill test (2,000 variants) is 1-2 T4-hours.
- Depth 6 on a T4: 25-50 s per X at n = 150-170, 2-4 min at n = 240. For depth 6 at 200+ use a cost-3 filter: F3
  = L2 x L0 plus L1 x L1 (2.5e10 values) as a Bloom filter cut into 4 slices by value hash (6 GB each), probes
  ~1e9 per X: ~10-20 s per X. That fits an A100-80GB (one slice) better than a T4.
- gpudeep (this round) is building the GPU oracle inside gpud2; this engine is its exact CPU reference: same
  depth-5 coverage, chains replay, and splices pass the referee.

TPU host as a CPU box (224 CPUs, ~330 GB, 1-1.5 h sessions):
- The CPU engine runs as is: ~100 workers x 2 threads, ~1 GB each. At 50-100% of linear scaling from this box:
  2,000 variants in 20-45 min, i.e. moves' walk kill test in one session; or ~5,000-10,000 variants per session.
- Exact depth 6 one-shot (M hole skipped): 2.4e11 lookups per X at n = 240 / (224 threads x 2-4e7 per s) = 30-55 s
  per X: ~100-150 X per session (our records of 150-300 have 168 cuts of 7, where depth 6 is the gain-1 search).
- With 330 GB RAM the F3 Bloom (25-30 GB per query) fits for ~8 concurrent queries: depth 6 at ~30-60 s per X per
  query including the build, also covering the M hole.

## Kaggle request (not launched; the coordinator decides)

Purpose: moves' engine kill test 3 at full size (2,000 at-record plateau variants of 40 puzzles of 200+, exact
depth 5 on every cut of 6+, depth 4 on cuts of 5), which this container cannot afford (~40-52 CPU-h).

- Kernel: a new private kernel, for example `r19-mitm-walkoracle` (not a reserved name), TPU VM host used as a CPU
  box (the 224-CPU, ~330 GB one), internet off, one session of at most 75 min.
- Input: one private dataset with src/mitm.cpp, src/sched.cpp, research/round11/xcone/src/tw_dump.cpp,
  research/round11/xcone/src/mkin.py, scripts/*.py and scripts/*.sh from this directory, the repo's src/common.py
  and src/validate.py, data/puzzles.csv and store/best.json (paths as in the repo).
- Commands: build the three binaries with `g++ -O3 -march=native -std=c++17 -pthread`, then
  `scripts/hostrun.sh /kaggle/working/w 110 17 2000 150 5 "1 2 3" <the 40 ids>` (40 puzzles x 3 seeds = 120
  workers, 17 variants each = 2,040 variants), with a 70-min outer `timeout`.
- Puzzle list: the 40 records of 200-300 with the most cuts of 6+ (top of the list: scored_0146, 0788, 0698, 0218,
  0129, 0771, 0470, 0848, 0107, 0511, 0786, 0729, 0060, 0536, 0493, 0403, 0450, 0255, 0762, 0370, ...).
- Output: /kaggle/working/w/*/variants.jsonl (per variant: queries, statuses, gains), finds/*.json (any program
  shorter than the record, referee-checked), engine logs.
- Pass / kill: moves' rule, 2-20 strict finds expected; kill the walk-oracle build-out at 0-1. Any find is checked
  again locally with `common.check` before it goes near the store.

## CPU-h used

About 5.6 CPU-h in total (estimated from run logs, +-1), 2 engine threads at nice 10, one heavy process at a time (the container ran at load 4-5
with three other agents' jobs): engine development and the first exhaustive runs ~1.3, moves' controls depth 1-5
~0.4, depth-6 controls ~0.4, walk1 ~1.25, walk2 ~0.65, walks themselves ~0.07, join (controls, debugging, kill
test, records) ~1.2, K3 and regression tests ~0.3. No Kaggle API calls, no GPU or TPU time.

## Files and sources

- src/mitm.cpp (engine), src/mitmall.cpp (all-solutions variant), src/sched.cpp (48-register scheduler). Build:
  `g++ -O3 -march=native -std=c++17 -pthread -o runs/<name> src/<name>.cpp`; runs/tw_dump from
  research/round11/xcone/src/tw_dump.cpp (ours; a modified copy of goodpjw2008's triwalk, Apache 2.0).
- scripts/: progdag.py, rebuild.py, planted.py, controls.py, runcontrols.py, variants.py, walkdump.sh, hostrun.sh,
  mkin.py, alljoin.py, batch2.sh, dumpq.py, showchain.py.
- data/controls_git.json (our 22 git controls). runs/ (not for git): all logs (ctl_*.jsonl, walk1/, walk2/,
  k3.jsonl, alljoin_*.jsonl) and old programs of the git controls.
- Read only: research/round19/moves/data/controls.json and moves/runs/events.jsonl (our store history and public
  sources as listed in THIRD_PARTY.md), research/round19/multi/NOTES.md and scripts/plant.py (idea only, not run),
  kaggle/engines/slowcool (Apache 2.0; read, not run). Nothing downloaded.
