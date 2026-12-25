# Round 19 - moves: anatomy of the public improvements, and the engine that would reproduce them

Agent: moves. Work dir `research/round19/moves/`. Nothing outside it was changed. No git writes, no submissions,
0 Kaggle API calls. Local compute used: about 0.8 CPU-h, 1 process, nice 10.

## Verdict first

- **The atomic move is confirmed: one value (81% of the time a target of 40-60 bits) gets its private chain of d+1
  instructions replaced by d new ones, d = 5, 6 or 7 in 71% of the observable cases (5: 32, 6: 47, 7: 16 of 133).**
  The new chain is a tree over 6-8 old values taken from anywhere in the program (pool = the whole value set, 160-240
  values), never from one program point (0-6% of the depth 5+ cases have all leaves in registers at one moment).
- **But it is almost never available on the record itself.** Of 780 public improvements (11-25 Dec, programs of
  100+), only 4 (0.5%) are a single rebuild that could be applied to the previous record. 113 (14%) are that rebuild
  after a walk of equal-length rewrites (median 21, mostly recipe changes 1-2 instructions deep), and in 31 of 36
  checked cases the winning chain reads a value that only the walk created. The other 84% are further away still
  (median 44 values replaced and 30 recipes changed per saved instruction).
- **So the engine is "walk + exact rebuild", and the walk is the expensive part.** Round 4 and round 11 tested the
  rebuild without the walk (one-shot), or the walk with a narrow shape family. Both readings were correct for what
  they tested.
- **Yield of a faithful reproduction with all our compute: about 3-8 private instructions a day (upper end ~15).**
  Silver needs ~25 a day, gold ~70. This engine is worth building as the best lever we have (3-10 times our
  current own yield of ~2 a day), **but it does not reach gold, and probably not silver, by itself.** I found no move
  class in the history that changes this.
- `data/controls.json`: 158 positive controls (depth 1-8, 142 at depth 3-8), all re-verified.

## 1. Move anatomy

### Data and method

- `scripts/hist.py`: every drop in `store/best.json` over its git history from 9 Dec (853 events); 780 events with
  1,115 instructions fall on 11-25 Dec on programs of 100+ instructions. The 13 Dec commit holds 4.6 days in one
  step (259 events), so "one event" can hide several moves.
- Origin per event: the store tag is usually an aggregator file, so I used the 30 snapshots of ishankarnick's
  `sources.csv` (Apache 2.0) that the hourly pass left in the scratchpad (13-22 Dec), then azusa's `sources.csv`
  from round 17's download (Apache 2.0), then the tag. goodpjw's number includes what it relays.
- Programs are compared as value DAGs (`scripts/dag.py`): value -> (op, operand values), registers ignored.
- `scripts/classify2.py`: for every value X that both programs contain, "rebuild X the way the new program does":
  copy the new program's derivation of X down to values the current DAG already has (not X's own private cone, not
  values that depend on X), then delete what is no longer needed. depth = new or changed instructions, removed = old
  instructions freed, delta = depth - removed. First the options on the real old program ("direct"); then a greedy
  path from old to new (always the step with the smallest delta) until the new length is reached.
- This is a witness test: it only sees rebuilds that the new program happens to contain. It is a lower bound on what
  an exact search would find on the old program, and the greedy path is one path, not the shortest.

### Classes (780 events, 1,115 instructions)

| class | events | gain | meaning |
|---|---:|---:|---|
| A single rebuild, on the old record as it is | 4 | 4 | depth 5 (3 targets, 1 helper), removes 6 |
| B several independent single rebuilds | 0 | 0 | |
| C 1-5 equal-length rebuilds, then one strict rebuild | 11 | 12 | |
| D longer equal-length walk (median 21 steps, max 43), then a strict rebuild | 102 | 119 | |
| E joint rebuild of 2-6 values (needs a step uphill) | 3 | 3 | multi-target / shared value |
| F global reshuffle (median 30 rebuild steps, some uphill) | 657 | 974 | old and new are far apart |
| G not reached by the path | 3 | 3 | |

Per event the two programs differ by a median of 44 added values plus 30 kept values with a new recipe (of ~170).
With 7 direct strict options in 6 of 780 events, a one-shot scan of the records guided by perfect hindsight would have
recovered under 1% of what the public found next.

By size band (events):

| band | A | C | D | E | F | G | all | share A+C+D |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 100-149 | 1 | 0 | 2 | 0 | 243 | 0 | 246 | 1% |
| 150-199 | 3 | 3 | 26 | 2 | 296 | 0 | 330 | 10% |
| 200+ | 0 | 8 | 74 | 1 | 118 | 3 | 204 | 40% |

Short programs are walked far from the record before they improve; at 200+ (48-register wall) the walk is short
and the deep rebuild is visible.

By origin (events; gain by band in the last columns):

| origin | A | C | D | E | F | G | gain 100-149 | 150-199 | 200+ | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| goodpjw2008 (own + relayed) | 1 | 2 | 13 | 1 | 132 | 1 | 98 | 85 | 32 | 215 |
| azusa (22 Dec batch) | 0 | 2 | 45 | 0 | 122 | 1 | 1 | 99 | 100 | 200 |
| liuyfu | 0 | 0 | 19 | 0 | 74 | 0 | 3 | 99 | 65 | 167 |
| fleongg / our slowcool | 0 | 0 | 5 | 0 | 70 | 0 | 87 | 21 | 3 | 111 |
| viktorbarbarich | 0 | 1 | 5 | 0 | 61 | 0 | 32 | 54 | 12 | 98 |
| ozertuu (mostly cosmorin) | 0 | 1 | 1 | 1 | 66 | 0 | 52 | 36 | 9 | 97 |
| alexchilton | 1 | 2 | 2 | 0 | 39 | 0 | 19 | 30 | 7 | 56 |
| sefacicek46 | 0 | 3 | 3 | 1 | 21 | 0 | 5 | 15 | 30 | 50 |
| moranzavdi (direct only) | 0 | 0 | 0 | 0 | 3 | 0 | 3 | 1 | 0 | 4 |
| others | 2 | 0 | 9 | 0 | 69 | 1 | 44 | 59 | 14 | 117 |

moranzavdi has only 3 traceable events (4 instructions; another ~5 are inside goodpjw's relay, round 17), all class
F: a value-set annealer, as its code says. slowcool is class F too (70 of 75).

### Depth of the strict rebuild (classes A, C, D: 117 events, 133 strict steps; no uphill step involved)

| new instructions (depth) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| strict steps | 15 | 10 | 3 | 7 | 32 | 47 | 16 | 1 | 2 |

- Every one of them removes exactly depth + 1 instructions (gain 1 per rebuild).
- Root: a target in 108, a helper value in 25. Root size: 40-49 bits 21, 50-59 bits 52, 60 bits 37, smaller 23.
- By band: 150-199: depth 5 x 10, 6 x 7, 7 x 3 (and 14 at depth 1-2); 200+: 5 x 21, 6 x 39, 7 x 13.
- By origin: azusa 5 x 8, **6 x 24**, 7 x 3; liuyfu 5 x 11, 6 x 8; goodpjw 5 x 5, 6 x 1, 7 x 4; sefacicek 6 x 5;
  viktorbarbarich 5-8, 2 each.
- The equal-length steps before it: depth 1: 460, 2: 1,074, 3: 266, 4: 78, 5: 27, 6: 62, 7: 51. So the walk is
  mostly 1-2 instruction recipe changes, plus some equal-cost rebuilds of whole 6-7 chains.
- Shape of the strict chain (`scripts/resolved.py`, 36 target-rooted cases; split = new instructions under the two
  operands of the root): depth 5: (4,0) x 9, (2,2) x 4; depth 6: (3,2) x 6, (5,0) x 4, (4,1) x 3; depth 7: (6,0) x 2,
  (4,2) x 2, (3,3) x 1. Pure chains (Horner-like) 9 of 36. **The (2,2) split, the only tree our gpud2 oracle covers,
  is 4 of 36; depth 6-7 are outside it entirely.**
- In 31 of these 36 the strict chain reads at least one value that the old record did not contain.

### The pool

`runs/controls_A*.json` and `controls_B.json` (2,742 single-target rebuilds with known witness):

| depth | n | pool size (median) | leaves | most leaves held in registers at one point | all leaves at one point |
|---|---:|---:|---:|---:|---:|
| 5 | 140 | 160-190 | 5.9 | 3.0-3.6 | 2-6% |
| 6 | 52 | 181-187 | 6.9 | 4.1-4.9 | 0-44% (9 old cases) |
| 7 | 47 | 183-241 | 7.9 | 4.0-4.5 | 0% |

The chain is a tree with depth + 1 distinct leaves, drawn from the whole value set of the program. An engine whose
pool is the 48 registers at one program point cannot find these moves. Every such rebuild needs a re-schedule
afterwards (our simple scheduler failed on 23 of 181 old cases and 899 of 3,455 hybrids; round 4's segment-move
annealer is the tool).

### Where the instructions went (`scripts/cones.py`, 667 puzzles of 100+ with a 13+ digit limit)

| store | total | in private cones | shared | private per target | cones of 6 / 7 / 8 |
|---|---:|---:|---:|---:|---:|
| 20 Nov | 111,362 | 56,583 (50.8%) | 54,779 | 2.82 | 1,027 / 520 / 79 |
| 9 Dec | 103,962 | 49,596 (47.7%) | 54,366 | 2.47 | 660 / 287 / 4 |
| 25 Dec | 102,861 | 47,030 (45.7%) | 55,831 | 2.34 | 494 / 165 / 1 |

Since 9 Dec the private part fell by 2,566 while the shared part rose by 1,465 (net -1,101). The saved instructions
come from rebuilds that read other targets' intermediates, so those become shared. That is the same thing as "the
winning chain reads a value the walk made".

Private cones today (`scripts/shapes.py`): size 5: 1,049, size 6: 494, size 7: 165. They are trees with size + 1
leaves; 50-60% have a pool value directly under the root; pure chains are 31% / 14% / 10%.

## 2. Reconciling with rounds 4, 11 and 14

| attempt | depth | pool | programs | search | walk | result |
|---|---|---|---|---|---|---|
| round 4 lever A (wide.cpp, wide2.cpp) | 4-7 | whole DAG | the 18-20 Nov records, each once | shape-restricted (T = X*Y +- R, recursive R of cost <= 3, chains), not exhaustive | none | 5 -> 4: 0 of 100; 6 -> 5: 0 of 27; 7 -> 6: 0 of 8; 8 -> 7: 19 of 44, half blocked by registers. "Dead (< 50)" |
| round 11 d2 | <= 5, (2,2) | whole set | 35 records once; walk on 20 / 28 Nov controls | exact d2 oracle on CPU | triwalk at T4 call rate | one-shot 0; walk 1.07x stock on shallow programs |
| round 11 xcone | 3 (Horner T = r0 +- A*(r1 +- B*C)) | set + depth 1 | 4,477 plateau variants of 100 records | one exact-coincidence shape | plateau variants | 0 (1 candidate per 1,000 programs) |
| our gpud2 (15 and 25 Dec) | <= 5, (2,2) + Horner | whole set | records of 112-179 | GPU Bloom + CPU check | triwalk islands, 150-360 s runs | 1 per 9-11 T4-h |
| leaders (goodpjw; azusa and liuyfu by their output) | 5-7 | whole set | their own walkers' states | exact (GPU for goodpjw) | yes, tens of thousands of runs | goodpjw 10-17 a day now; azusa 200 in one batch |

Why the old attempts failed and the leaders' version pays:

1. **One-shot versus walked pool.** Round 4's own number was right: cones sit at the floor of the pool they have.
   The data here says the same for today's records (7 direct options in 6 of 780 events). The leaders' hit comes after
   a median of 21 equal-length rewrites, and 86% of the hits read a value those rewrites created. Each equal-length
   rewrite puts 1-7 new values into a pool of ~180, so about (d+1)/n = 3-4% of all depth-d chains per new value are
   new chains. The yield is "fresh chains tested per second", not "cones scanned".
2. **Depth.** d = 5-7. Round 11 d2 and our gpud2 stop at 5 with one tree shape ((2,2): 4 of 36 observed hits);
   xcone tested one 3-deep shape. Round 4 had the depth but not the completeness or the walk.
3. **Pool.** Not the difference: all of them, and the leaders, use the whole value set.
4. **Programs.** Not "fresh programs from other methods": the old side of a hit is the leader's own walker state.
   It only looks like a foreign program in our store because the store sees the record before and after.
5. **Registers.** Round 4 lost half of its depth-7 finds to the 48-register limit, and 200+ programs sit on that
   limit. Yet 200+ is where azusa (100), liuyfu (65) and sefacicek (30) scored, so a real scheduler is part of the
   engine there. goodpjw's own numbers (round 14) are 10 times worse above 180: no scheduler step.
6. **Throughput.** goodpjw: 1.7% per 150 s run on 150-179 on a fresh frontier (0.24 per run-hour over 25,358
   runs), now ~10-17 a day. One hit needs thousands of oracle calls after thousands of accepted walk steps.

Round 14's summary stands, with one correction: the "6-7 deep" chain is the removed one; the new chain is 5-7
instructions (6 the most common, 5 next), and it is one move in a walk, not a scan.

## 3. Positive-control set: `data/controls.json`

`{"meta": {...}, "controls": [...]}`, 158 entries. Depth histogram: 1: 4, 2: 6, 3: 28, 4: 24, 5: 37, 6: 29, 7: 28,
8: 2. Each entry: `cid`, `puzzle`, `cls`, `old_prog`, `new_prog` (store format), `target_index`, `target`,
`depth` (new instructions), `removed`, `gain`, `witness` (the new instructions as [op, a_value, b_value, result] in
order), `leaves`, `removed_values`, `pool` (text) and `pool_size`, `shape`, `height`, `n_leaves`,
`leaves_in_registers_at_one_point`, `event` (commit, date, tags, origin).

- **Class A (66): the old program is a real store record** and the rebuild of one target, copied from the later
  record, saves `gain` instructions by itself. 5 are from 13-25 Dec (all depth 5); 61 are from 18-27 Nov records
  (depth 3-8; many are round 4's own wide-pool finds, tags r2, r3C, wide, g1). The Nov programs are 8% longer than
  today's, so they are easier than today's frontier. `new_prog` is our splice (null in 11 entries where our simple
  scheduler did not fit 48 registers; the witness is still exact).
- **Class B (92): hybrid.** `new_prog` is a public record N as stored. `old_prog` is N with one target put back to
  the recipe of the previous record (valid, 1-3 longer, scheduled by us). The rebuild old -> new is exact by
  construction, on today's frontier programs, depth 1-7. Entries with gain 1 (removed = depth + 1) come first.
- Pool for all entries: every value of `old_prog` (starting values included) except `removed_values` and the values
  that depend on the target.
- `scripts/verify_controls.py` re-checks all 158: both programs pass `src/validate.py`, lengths match, the witness
  replays from pool values only, no leaf depends on the target, every kept value keeps a valid recipe.
- An engine may find a different or shorter chain than the witness; any chain of at most `depth` instructions counts.
- More on request: `runs/controls_B.json` holds 2,556 hybrids (depth 5: 83, 6: 43, 7: 17) and
  `runs/controls_A_hist.json` 181 real ones (runs/ is not in git; rebuild with `scripts/hist.py`, `hist_old.py`,
  `controls.py`, `controls_old.py`, `select.py`).

## 4. Engine spec and yield

### Spec

- **Move.** Pick a value X (target or helper) whose private cut has k = 5-8 instructions (today: 1,049 / 494 / 165
  private cones of 5 / 6 / 7 on the random-like puzzles of 100+). Remove the cut. Search exactly for X in at most
  k - 1 new instructions over the pool (all remaining values that do not depend on X, n = 160-240). Accept equal
  length too (k new instructions) as a walk step, with a taboo on the chain just removed.
- **Search direction.** Meet in the middle around the root. Forward sets from the pool: F1 = pool op pool (~1e5
  values), F2 = F1 op pool and its tree forms (~6e7 values, 0.5 GB as a hash or 16-bit-tag table: fits a T4).
  Backward: residuals of X against pool values (1.4e3), against F1 (~8e5) and against F2 (~5e8).
  - depth 5 = splits (2,2), (3,1), (4,0): probe F2 with the residuals and run F1 x F1 (4e10 pairs) against the
    residual tables. About 5e10 probes per X: 5-40 s on a T4, 5-10 s on a 224-CPU host, 5-10 min on 4 vCPU.
  - depth 6 adds (3,2), (4,1), (5,0): about 1e12 probes per X: 2-15 min on a T4, ~150 s on a TPU host, hours on
    4 vCPU. Additive roots can be split by residue class to fit memory.
  - depth 7 ((3,3) and deeper chains) only for single 60-bit cones of 8, on a TPU host (F3 as a 64 GB Bloom filter).
  - **Incremental mode, the one that matters in the walk:** after a walk step that created m new values, search
    only chains that contain one of them. That is (d+1) * m / n of the space: about 3e9 probes at depth 5 (~1 s on a
    T4) and ~7e10 at depth 6 (10-60 s).
- **Walk around it.** Value-set walk on the plateau (our triwalk or slowcool states at record length and record
  + 1): equal-length recipe changes of depth 1-2 are 75% of the observed walk steps and are free on CPU. After
  every batch of accepted steps, queue the incremental search for every cut of 5+ in the program.
- **Registers.** Every find goes through a segment-move schedule annealer (round 4 `sched.cpp`) before it counts.
  Finds that do not fit are kept as walk states.
- **Memory.** T4: F2 table 0.5-1 GB plus residual tables up to 4 GB. TPU host: all of it in RAM, F3 Bloom possible.
- **Order of puzzles.**
  1. Random-like 200-300 (123 puzzles): shortest walks before a hit (40% of events are classes A, C, D), deepest
     chains (6-7), the least public competition per puzzle from goodpjw (0.2% per run there), and azusa and liuyfu
     took 165 there in two weeks. Needs the scheduler.
  2. Random-like 150-199 (217 puzzles): the largest public flow (499 of 1,115), depth 5-6, but goodpjw and liuyfu
     run the same move there 24 h a day, so finds are re-found in public soonest.
  3. 100-149: leave to slowcool (value-set annealing, class F; 87 of our 111 came from there).
  Within a band: records that changed in the last 48 h first, then puzzles with a published shorter length
  (gap puzzles, round 17).
- **Use of the compute.** T4s (60 h a week): incremental depth 5-6 inside the walk, 4 walkers per session.
  TPU hosts (2 x 224 CPUs, ~1.2 h a day each): one-shot exact depth 6 over every cut of 7 and depth 5 over every cut
  of 6 on fresh records of 200+, plus depth 7 on the cones of 8. CPU kernels: walkers with exact depth 4-5 on CPU,
  and slowcool as now.

### Yield estimate (private instructions a day)

Anchors, all measured:
- gpud2 on a T4: 1 per 9-11 h (15 and 25 Dec). pulir: 0.21 per GPU-h with 15 cores per GPU.
- goodpjw, one GPU machine all day, same move with (2,2) + Horner shapes: 10-17 a day now (0.24 per run-hour on
  the 5-13 Dec frontier).
- The one-shot depth-6 scans by lightningv08, kirilltym, viktorbarbarich, minoriendou: 7-10 each, once.
- Observed hits by shape: the full depth 5-7 family is about 3-9 times wider than (2,2) + Horner (4 + 9 of 36).

Estimate:

| part | compute a day | rate | a day |
|---|---|---|---:|
| T4 walk, exact incremental depth 5-6 | 8.6 T4-h (60 a week) | 0.1 now x 2-5 for the wider family = 0.2-0.5 per T4-h | 2-4 |
| TPU one-shot on fresh 200+ records | 2 x ~1.2 h x 224 CPUs: ~60 depth-6 cuts or ~1,000 depth-5 cuts | 1-3% per fresh cut (public scans: ~10 hits on some hundreds of cuts) | 0.5-2 |
| CPU kernels, walk + exact depth 4-5 | 10 x 4 vCPU x 22 h = 880 CPU-h | 0.002-0.005 per CPU-h (our CPU walkers on mid_rand: 2 per 213 CPU-h); not additive to slowcool's ~2 a day on the same kernels | 1-4 |
| Colab Pro A100 | ~10 A100-h a month per subscription = ~60 T4-h a month | as T4 | 0.2-1 |
| **sum** | | | **about 3-8, upper end ~15 if the wider family pays at the top of the range** |

- Silver needs ~25 private a day, gold ~70 (2,400 in 34 days). The engine gives 10-30% of silver's need and 4-10%
  of gold's. Part of it is re-found in public within days (goodpjw and liuyfu run the 150-199 band all day), so the
  lasting lead is smaller.
- What gold would need at these rates: 70 a day at 0.2-0.5 per T4-h is 140-350 T4-hours a day, 16-40 times our
  quota. No tuning closes that.
- The largest unknown is the hit rate of the exact depth-6 family per fresh pool value. It can only be measured,
  and cheaply: see the kill test.

### Kill test for the engine (before any build-out)

1. Controls: on `data/controls.json` the exact search finds a chain of at most `depth` on >= 95% of entries inside
   its stated depth, and splices >= 80% of them into 48 registers.
2. One-shot on today's records, every cut of 6 and 7 on 200+ (about 250 cuts, one TPU session or ~1 day of CPU
   kernels at depth 5 only): expected 0-5 strict finds. 0 is not a kill by itself.
3. Walk test: 2,000 plateau variants of 40 puzzles of 200+ (triwalk at up-move probability 2e-5, round 11 xcone
   recipe), incremental depth 5 on CPU. Expected at 0.1-1% per variant and cut: 2-20 strict finds. **Kill at 0-1.**
   Scale the T4 version only if this passes, and re-estimate the daily rate from it.

## Caveats

- The witness test sees only rebuilds contained in the later public program; an exact search could find more on the
  old record. The mitm agent's one-shot scan (its K3) measures that directly.
- Events are store-to-store, up to 4.6 days apart on 13 Dec; several moves can be merged in one event. The greedy
  path is not the shortest path, so "median 21 steps" is an upper bound for that path, and class F may contain
  shorter walks that the greedy order missed.
- Origins come from an aggregator's ledger; goodpjw's and ozertuu's files relay other people's programs.
- Depth counts new instructions (the tree height is smaller). Root sizes are in bits of the value.

## Files

- `scripts/dag.py` (value DAG, cones, rebuild step), `hist.py`, `hist_old.py` (events), `attrib.py` (origins),
  `classify.py` (targets only), `classify2.py` + `summ2.py` (any value; the tables above), `resolved.py` (shapes),
  `comps.py` (independent components; not used in the tables: recipe changes make components interdependent),
  `cones.py`, `shapes.py`, `sched.py`, `controls.py`, `controls_old.py`, `select.py`, `verify_controls.py`.
- `data/controls.json` (158 controls). `runs/` (not in git): events, classified events, all 2,742 raw controls.
- Sources and licences: programs only from our store history (public sources as listed in THIRD_PARTY.md);
  `sources.csv` of ishankarnick/santa-2026-frontier-programs (Apache 2.0) and of
  takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline (Apache 2.0), read as data with `python3 -I` or as
  CSV text. Nothing from the excluded sources. No Kaggle request from this agent.
