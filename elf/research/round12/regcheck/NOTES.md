# round 12 regcheck: false negatives of triwalk's cheap 48-register check

(in progress; final results at the bottom)

## Setup
- `tw_rc.cpp`: copy of kaggle/engines/tri/triwalk.cpp (round 12 speed patches) with instrumentation and variant options, all
  off by default (default = stock behaviour). `--dump FILE` writes one `C t cost best res retry J` line per check point (every
  400 swaps on programs with >= 150 values; res 1 pass / 0 fail / -1 not checked because cost > best + 1; J = Jaccard of the
  current value set to the start set), an `F pid k t cost best n v1..vn` line for every failed check (set in the failed
  schedule's order) and a `D ...` line for every c < best state whose onState schedule failed (dropped). `--verbose` adds an
  `RCSTAT` line (checks, failures, rollbacks, wasted time = walk time thrown away by rollbacks, J minima, strong calls).
  Offline mode `--recheck FILE --rtries T --riters I [--strong N] [--shuffle 1] [--reps R] [--emit 1]` re-schedules dumped sets.
  Variant options: `--strongchk N` / `--strongos N` (stronger scheduler after a failed check / onState schedule), `--walls N`,
  `--chkretry T I`, `--osretry T I`, `--chkk K` (rollback only after K consecutive failures).
- strongSchedule (new, in tw_rc.cpp and prod/triwalk.cpp): annealing over the same order + derivation state as schedule(),
  with the round 12 regwall land48 ideas (own code): smooth energy (40 d + 20 d^2 above the limit, 6^(L-47) within 6 below),
  moves focused on the steps at the peak (drag a value with its operand / reader chain, shift a value or a reader in its
  window, switch a reader's derivation), T 3 -> 0.05 twice, stop at the first fit. Draws from its own Rng (srng), so the
  walk's rng stream is untouched.
- `recheck48.py`: strong reference check with research/round12/regwall/land48_bin --mode batch: up to 3 random orders x 5 CPU-s,
  stop at the first fit; fits are allocated (land.alloc), validated with src/validate.py, saved to found/ if shorter than the store.
- `run_arm.sh ARM SECS SEED BIN "args" PIDS`: 2 workers, nice 15, --cpu budgets. `summ.py ARM`: table.
- Programs (store 7 Dec 18:20, all 'rand' by pclass, length >= 200): scored_0002 (230, 60-bit), scored_0167 (233, 60-bit),
  scored_0612 (244, 60-bit), scored_0748 (213, 50-bit), scored_0004 (200, 50-bit), scored_0255 (257, 60-bit). Inputs in in/.

## Task 1: how often the cheap check is wrong (stock behaviour, 150 CPU-s per program, seed 1, production args)
Instrumented stock runs (`run_arm.sh stock 150 1 tw_rc ""`; tw_rc with default flags = stock):
| puzzle | len | swap/s | check points | checks (cost <= best+1) | failed | rollbacks | walk time thrown away | min J kept at <= +1 | events |
|---|---|---|---|---|---|---|---|---|---|
| scored_0002 | 230 | 2796 | 1048 | 189 | 171 | 171 | 143.6 s (96%) | 0.689 | 0 |
| scored_0004 | 200 | 3293 | 1235 | 516 | 298 | 298 | 111.6 s (74%) | 0.671 | 0 |
| scored_0167 | 233 | 2611 | 979 | 130 | 118 | 118 | 147.0 s (98%) | 0.698 | 0 |
| scored_0255 | 257 | 1630 | 611 | 76 | 76 | 76 | 148.0 s (99%) | none kept | 0 |
| scored_0612 | 244 | 2119 | 794 | 119 | 119 | 119 | 149.5 s (99.7%) | none kept | 0 |
| scored_0748 | 213 | 4662 | 1748 | 123 | 123 | 123 | 73.0 s (49%) | none kept | 0 |
| total | | 2852 | 6415 | 1153 | 905 (78.5%) | 905 | 772.7 of 900 s (86%) | | 0 |
"Thrown away" = sum over rollbacks of the time since the last kept state (last passing check, last rollback or start).
In 0002 and 0167 every pass came in the last 30 s (cold end of the schedule); before that the walk was put back on the
start program each time it came within +1. No c < best state was reached, so onState dropped nothing (0 D lines).

Offline re-check of the 905 failed sets (every one dumped):
- the same cheap check again (1 try x 4000 iterations, fresh rng): 88 / 905 pass (9.7%) - pure noise of the check;
- strongSchedule, 100k iterations (about 0.01-0.15 CPU-s): 561 more pass; together 649 / 905 = 71.7% fit 48 registers
  (every emitted program validated with src/validate.py at 48: 649 valid, 0 invalid). By program: 0002 148/171 (87%),
  0004 289/298 (97%), 0167 81/118 (69%), 0748 93/123 (76%), 0612 38/119 (32%), 0255 0/76.
- sample of 48 (8 per program): land48 batch (3 random orders x 5 CPU-s, the regwall reference) fits 32, strongSchedule 1M
  iterations 33, strong 100k 26; union land48 or strong-1M = 34 / 48 (71%). land48 and strong-1M disagree on 3 sets
  (1 only land48, 2 only strong). 14 sets fit with nothing; 0255's 8 all stay at 49 x 1-2 (probably real walls).
- Positive / negative controls for strongSchedule: the store set of scored_0774 (258, known to fit 48; xinzex/viktor) in 4
  random orders: cheap check 0/4, strong 1M 2/4 (0.8 CPU-s). The store set of scored_0470 without its repeated value (239,
  needs 49 by regwall): strong 1M 0/4.
=> False-negative rate of the cheap check: >= 72% of its failures (lower bound, every one proven by a valid program). The
   rollback throws away 86% of the walk on these programs. Dropped c < best states in stock: 0 (the walk never gets there).

## Task 2: variant V1 = strong retry on failure (tw_rc --strongchk 100000 --strongos 1000000 --walls 8), same 6 programs
| puzzle | swap/s stock -> V1 | checks failed (cheap) | fixed by strong | rollbacks stock -> V1 | thrown away stock -> V1 | strong CPU-s | kept excess-0 / +1 check states stock -> V1 | min J kept |
|---|---|---|---|---|---|---|---|---|
| scored_0002 | 2796 -> 2815 | 192 | 147 | 171 -> 45 | 96% -> 26% | 9.1 | 6/12 -> 14/144 | 0.689 -> 0.682 |
| scored_0004 | 3293 -> 3675 | 246 | 235 | 298 -> 11 | 74% -> 2% | 2.2 | 125/93 -> 147/192 | 0.671 -> 0.664 |
| scored_0167 | 2611 -> 2454 | 143 | 73 | 118 -> 70 | 98% -> 59% | 10.1 | 3/9 -> 5/79 | 0.698 -> 0.686 |
| scored_0255 | 1630 -> 1630 | 86 | 2 | 76 -> 84 | 99% -> 99.6% | 11.6 | 0/0 -> 1/1 | - -> 0.782 |
| scored_0612 | 2119 -> 2128 | 103 | 28 | 119 -> 75 | 99.7% -> 73% | 10.2 | 0/0 -> 5/26 | - -> 0.704 |
| scored_0748 | 4662 -> 4749 | 228 | 197 | 123 -> 31 | 49% -> 16% | 5.2 | 0/0 -> 24/185 | - -> 0.694 |
| total (900 CPU-s each) | 2852 -> 2909 | 998 | 682 (68%) | 905 -> 316 (-65%) | 86% -> 46% | 48.4 (5.4%) | 134/114 -> 196/627 (3.3x) | |
- Events (strictly shorter): 0 in both arms. c < best states reached: 0 in both arms (no D lines, no walls): at these budgets the
  walk never got below the frontier, so "dropped wins" = 0 / 0.
- Throughput: swaps per CPU-s +2% overall (the strong calls cost 5.4% of the time, the 589 avoided loadSet rollbacks pay for it).
- Distance: the minimum Jaccard to the start among kept states at excess <= +1 moves only from ~0.69 to ~0.68: without the
  rollbacks the walk stays in the same cloud around the frontier program (round 12 think E6/E7), it just keeps its states.
- scored_0255 stays a real wall (strong fixes 2 of 86; land48 0 of 8): the check is right there.
