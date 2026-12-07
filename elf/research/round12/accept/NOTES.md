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
(in progress)
