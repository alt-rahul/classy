# Round 12 accept: acceptance rules and search controls for triwalk (same moves)

Question: does a different acceptance rule or search control beat triwalk's annealing by >= 1.3x?
PASS: >= 1.3x on the 20 Nov control over three seeds and not worse on 12 frontier programs at 300 CPU-s.
KILL: nothing reaches 1.3x.

## Code
- `src/tw_acc.cpp`: copy of `research/round10/learn/tw_inst.cpp` (same moves) with flags (all off = stock walk):
  - `--ccap c`: up-moves (and the rebuild move's +1) may not take cost above best + c (stock schedule otherwise).
  - `--pfloor f`: scheduled up-move probability never below f.
  - `--thr d [--thrp p]`: threshold accepting: up-move iff cost + 1 <= best + d (and u < p if p < 1); replaces the schedule.
  - `--lahc L [--lahch h] [--lahcp 1]`: late acceptance: up-move iff cost + 1 <= cost L proposals ago (history starts at
    cost + h); with `--lahcp 1` also u < scheduled pUp.
  - `--rs N [--rsmode 0|1] [--rsk k] [--snapgap g]`: restart after N proposals without a new best: mode 0 to the best set,
    mode 1 to a random snapshot (ring of 32, taken every g accepted moves at cost <= best + k, cleared at each new best).
  - `--ret S`: return to the best set every S CPU-seconds.
  - `--tabu T`: a value removed less than T proposals ago may not be re-added by the main move (direct-mapped table 2^16).
  - `--stat`: per-quarter histogram of proposals by excess (cost - best), excursion table, extra fields on BEST lines.
- Equivalence: with a counter clock (now() += 2e-6 per call, `scratchpad/acc/*_fake`), tw_inst and tw_acc (flags off) give
  identical BEST sequences and output on scored_0940 (3 fake-s).
- `run_ctl.sh OUT SEED TIME INDIR [flags]`, `summ.py DIR...`. Build: `g++ -std=c++17 -O3 -march=native -o src/tw_acc src/tw_acc.cpp`.

## Results
Stock reference on the 20 Nov control (60 CPU-s per puzzle): round 10 seed 1 = 76 and 70, seed 2 = 60 (`research/round10/learn/c20_stock`).
This folder: `ctl/stock` seed 1 = 72 (with --stat).

### Walk statistics, stock seed 1 (`python3 statsumm.py ctl/stock 1`)
- Proposals by excess (cost - best): Q0 (pUp 0.02-0.008) mostly 2-7 (best level 0.9%); Q1 2-5 (1.3%); Q2 1-4 (5.4%);
  Q3 1-3 (4.7%). Ups per quarter 183k / 87k / 37k / 15k.
- 60 new bests: 53 swap, 7 rebuild. The walk was AT the best level (cost == best) right before the improving move in
  about half of them (median excess at the move 0, quartiles 0-1, max 5); median maxC since the previous best +10
  (quartiles 6-12); new best differs from the previous best set in median 30 values (quartiles 18-38).
- Excursions above the best level: 3,182 of height 1 (mean 118 proposals), 1,072 of height 2, ..., ~330 of height >= 8
  (lengths 30k-1.2M proposals). Productive (ended in a new best): heights 1-7 = 26, height >= 8: 1 (h=20).
- New bests by pUp: 33 at pUp > 0.008 (Q0), 13 in Q1, ~9 in Q2, ~5 in Q3, although the best level gets 0.9% of Q0
  proposals and 5% of Q2/Q3 proposals: best-level time right after a decorrelating excursion is what pays (plus depletion
  of the stale programs).
- Added flag `--z0 z` from this (src/tw_acc.cpp after the first screen line; `src/tw_acc_v1.cpp` is the version before):
  at cost <= best the scheduled up-move probability is multiplied by z, so the walk stays longer on the best level.
  BEST lines gained "dwell" (proposals since arriving at the best level).

- Smoke test (3 CPU-s, scored_0940 from 20 Nov, seed 1, one run each, noise only): stock 127->124, ccap 4 ->127, pfloor 0.002 ->125,
  thr 2 + ret 1 ->127, pure lahc 1e5 h8 ->127, hybrid lahc ->125, rs 2e5 ->125, rs mode 1 ->123, tabu 5000 ->124. All flags run.
- Stock --stat on that 3 s run: the walk's excess (cost - best) is mostly 4-8 in the first quarter, 2-3 in the second, 1-2 in the
  last two; it is never at best in the last quarter (consistent with "freezes at +1/+2").
- Runs: `queue.sh` (lines "NAME SEED TIME INDIR flags" in `queue.txt`), outputs in `ctl/NAME/`, `summ.py ctl/*`, `statsumm.py ctl/NAME SEED`.

### Seed-1 screen (20 Nov control, 12 x 60 CPU-s, total instructions recovered; stock s1 = 72 here, 76/70 in round 10)
| variant | flags | s1 | vs 72 |
|---|---|---|---|
| ccap2 | --ccap 2 | 46 | 0.64 |
| ccap4 | --ccap 4 | 66 | 0.92 |
| ccap8 | --ccap 8 | 60 | 0.83 |
- ccap 2: the walk sits at the cap (+2) 78-86% of proposals; best-level share 1.4-4.9% (stock 0.9-5.4%). Capping the
  height cuts decorrelation without adding best-level time.
| pfloor002 | --pfloor 0.002 | 75 | 1.04 |
| z0p1 | --z0 0.1 | 58 | 0.81 |
- z0 0.1 raises the best-level share 4-8x (Q0 4.3%, Q1 11%, Q2 33%, Q3 39% of proposals) and loses 19%: best-level
  time is not what pays. Bests come right on arrival at the best level: with the dwell field, ccap8 bests had a median of
  11 proposals since arriving (quartiles -1..118; -1 = from inside an excursion); z0p1 median 452 although the walk
  sat there 5-8x longer. A new best is the continuation of a descent, not a plateau find. z0 0.01 dropped from the queue.
| thr1r5 | --thr 1 --ret 5 | 9 on 6 puzzles (stock 31 on the same 6) | 0.29, stopped early |
| thr2r5 | --thr 2 --ret 5 | 12 on 6 puzzles (stock 31) | 0.39, stopped early |
- Early-stop rule (to save CPU): after the first 6 puzzles (0071 0101 0385 0467 0686 0749), stop a variant at <= 0.6x of
  stock s1 on the same 6 (stock = 31); it cannot plausibly reach 1.2x overall.
- Added flag `--mom K` (descent momentum): after any drop in cost, no up-move for K proposals.
| thr3r5 | --thr 3 --ret 5 | 15 on 6 puzzles (stock 31) | 0.48, stopped early |
| lahc1e5 | --lahc 100000 --lahch 20 --lahcp 1 | 53 | 0.74 |
| lahc1e6 | --lahc 1000000 --lahch 20 --lahcp 1 | 69 | 0.96 |
| rs5e5m0 | --rs 500000 --rsmode 0 | 67 | 0.93 |
| rs5e5m1 | --rs 500000 --rsmode 1 | 63 | 0.88 |
| tabu1e4 | --tabu 10000 | 52 | 0.72 |
| tabu1e5 | --tabu 100000 | 0 on 6 puzzles (stock 31) | 0.00, stopped early |
| mom300 | --mom 300 | 66 | 0.92 |
| pfloor005 | --pfloor 0.005 | 82 | 1.14 (vs mean of 5 stock runs 70.4: 1.16) |
| pfloor010 | --pfloor 0.01 | 76 | 1.06 |

### Three seeds (only the best variant; none reached the 1.2x gate, pfloor005 was run as the closest)
| | s1 | s2 | s3 | total | ratio |
|---|---|---|---|---|---|
| stock (this binary) | 72 | 70 | 74 | 216 | 1.00 |
| pfloor005 (--pfloor 0.005) | 82 | 78 | 65 | 225 | 1.04 |
(round 10 stock: s1 76 and 70, s2 60.)

## Verdict (7 Dec 20:30): KILL
No acceptance rule or search control reached 1.2x on the seed-1 screen (best pfloor 0.005 at 1.14x on seed 1, 1.04x over
three seeds against same-binary stock). Nothing went to the frontier test. Every confining control lost: cost caps
(0.64/0.92/0.83), threshold accepting (0.29-0.48), late acceptance (0.74/0.96), extra best-level time (z0 0.81), tabu
(0.72, and 0 at T = 1e5), restarts (0.93/0.88), descent momentum (0.92). Only the hotter tail (pfloor) is level with stock.
Mechanism (from --stat): new bests are the continuation of descents that reach the best level (median 11 proposals after
arriving); best-level time and plateau walking do not pay, and anything that limits height or turnover cuts the descents.
CPU: 4.03 CPU-h in control runs + ~0.1 (equivalence and smoke tests). No found programs.
