# Round 12 / learn - learned proposal for triwalk's swap move

Question: can a model tell triwalk which candidate values to add, and does a biased proposal make the walk several times faster?

## Files
- `tw_learn.cpp` - copy of `research/round10/learn/tw_inst.cpp` (triwalk, goodpjw2008, Apache 2.0) plus: `--feat OUT` (feature rows for
  every proposable candidate of given value sets), `--traj FILE --tgap N` (dump the current set every N accepted moves and at every new best),
  `--bias p --biasc c` (learned proposal: with probability p a uniformly drawn candidate w is kept only with probability
  min(1, c * score(w)); acceptance rule unchanged; own RNG so `--bias 0` is the stock search). Model in `model.inc` (generated).
- `mkpairs.py` (pairs from the public history and the round 10 corpus), `mkq.py`, `mksyn.py`, `run_syn.sh`, `traj2q.py` (synthetic walk data),
  `an1.py` (univariate), `train.py` (offline lift), `export.py` (compact model -> C++).
- Data sources: public history `ishankarnick/santa-2026-frontier-programs` (Apache 2.0, 107 sampled versions, scratchpad `rl/hist.pkl`),
  our store snapshots / lineage pool (round 10 `pairs.pkl`), old store snapshot `best_133862.json` for the synthetic runs.

## Prediction target and features
Target: given the current value set S and a candidate w that the swap move can propose (pair-table count >= 2, at least one derivation,
>= 2 relations), is w a member of the next shorter program N of the same puzzle?
27 features, all from what the swap move has already computed (rel[] of enumerate(w), lst, U) plus O(#targets) arithmetic: bit length
(absolute and relative to the largest target), number of relations and their split by kind (difference / sum / quotient / product / double-square),
relations with targets, members with a single derivation, |lst|, |U|, use counts (kids) and triple counts of the related values, min derivation
count, trailing zeros, distance to the nearest target, number of targets divisible by w, relations with starts, bit-length gaps to the related
values, state size, candidate count.

## Data
- `data/pairs.pkl` (mkpairs.py): 3,958 (longer O, shorter N) pairs: 1,485 from the public history (consecutive sampled versions where a
  puzzle got shorter: 547 pure, 930 random-like, 8 small) + 2,473 pure pairs from the round 10 corpus (nearest longer program of every set).
  Mean 64 values added per pair, of which only 9.7 (15%) are proposable candidates of O (one operation away and >= 2 relations).
- Synthetic (run_syn.sh, traj2q.py): stock walk on stale programs (store snapshot 133,862; puzzles outside the 12 controls), 40 CPU-s each,
  set dumped every 3,000 accepted moves and at every new best; every dumped state is labelled with the walk's NEXT best set. Machine was
  overloaded (load 8-9 on 4 cores), so I stopped after 16 puzzles: 59 bests, 209 labelled states, 146k candidate rows, 12.3 positives per state.
- 2.97M candidate rows for the pairs (768 proposable candidates per state on average; base rate of positives 1.2%).

## Offline result (held-out = 30% of puzzles by hash + the 12 control puzzles; lift = share of positives in each state's top k% / k%)
Baseline to beat: the walk itself only completes a swap when a removal succeeds ("remOK", 8.7% of candidates); remOK alone has lift 2.9x at
top 10% because positives are 3.9x more frequent among swap-feasible candidates. So the honest number is the lift WITHIN swap-feasible
candidates and within the infeasible ones (up-moves).

| model (held-out puzzles) | all cands @5/10/20% | within swap-feasible | within infeasible |
|---|---|---|---|
| remOK flag only | 4.56 2.90 1.86 | 1.10 1.06 1.01 | - |
| nrel only | 4.02 3.01 2.07 | 2.21 1.78 1.38 | 4.76 3.50 2.31 |
| GBT 120 trees, 27 features | 7.45 5.21 3.43 | 3.51 2.77 2.11 | 7.44 5.21 3.45 |
| compact GBT (60 trees x 15 leaves, used in the walk) | 7.16 5.13 3.38 | 3.34 2.69 2.08 | 7.22 5.16 3.41 |
| cheap GBT (8 features known before enumerate) | 5.46 3.92 2.74 | 2.63 2.10 1.64 | 6.51 4.56 3.09 |

By class within swap-feasible, top 10%: pure 3.6-3.9x, random-like 1.7x. Public pairs only: 4.9x all, 1.9x within feasible.
Pairs-trained model on the synthetic walk states (label = next best of the walk): 3.93x at top 10% (all states), 3.77x on the 3 held-out
puzzles, 2.40x within swap-feasible; no decay with distance: states >= 30k accepted moves before the best 4.35x, < 5k 3.71x.
Strongest features: number of targets divisible by w, bit-length gap to the related values, distance to the nearest target, number of
relations, bit length. Offline kill rule (top-10% lift < 2x) NOT triggered -> integrate.

## Integration
Rejection filter in front of the swap move: with probability p the drawn candidate is kept with probability min(1, c * score), score = model
odds / base odds; rejected draws are redrawn inside the same iteration so the rebuild cadence per proposal is unchanged; acceptance rule
unchanged. Scores are cached per value (valid while the pair count is unchanged and for 2,000 accepted moves) because the full features need
enumerate(w), which is ~half the cost of a proposal. `--bmode 0` full model, `--bmode 1` cheap model (before enumerate).
Throughput on 0895 (6 CPU-s probes, loaded machine): stock 4,212 swaps/s; full p=0.9 c=0.1 3,214; cheap p=0.9 c=0.2 3,052.

## Walk test, 20 Nov control (12 puzzles x 60 CPU-s, seed 1; values recovered of 142 slack)
| arm | recovered | swaps/s | up-moves/s |
|---|---|---|---|
| stock, round 10 tw_inst (two runs) | 76, 70 | 5,874 | 407 |
| stock, this binary (no bias flags) | 72 | 6,033 | 409 |
| full model, p=0.9 c=0.1 (strong) | 75 | 4,986 | 291 |
| cheap model, p=0.9 c=0.2 | 68 | 4,848 | 334 |
| up-move bias (`--upbias 0.1`: up-move probability x min(1, c*score)/mean, swaps uniform) | 63 | 4,945 | 297 |

Stock seed-1 level = 72.7 (three runs, range 70-76). 1.4x would be ~102. No arm is outside the stock range upward; the strong full-model
arm is equal to stock at equal CPU although its proposals are ~4x enriched in next-best members. Seed 2 and the frontier test were not run
for the learned arms: with seed 1 at 0.87-1.03x of stock a 1.4x total is out of reach.

Why (from the synthetic trajectories, `data/syn.meta.json`): membership in the next best set is not accumulated along the walk.
Values of the next best still missing from the state: 42 at >= 30k accepted moves before the best, 37 at 12-30k, 34 at 6-12k, 29 at 3-6k,
21 within the last 3k (~0.6 s), and 28 at the previous best itself. The walk turns over tens of values per second at equal cost, so a value
proposed "correctly" is removed again long before the other ~20-40 needed values are present; the mid-excursion states are farther from the
next best than the previous best was. The rate-limiting step is hitting a rare joint configuration, not choosing single values.

Seed 2 for the strongest learned arm: full model p=0.9 c=0.1 = 70 (stock seed 2 = 60). Seeds 1+2: learned 145 vs stock 136 (132-136 with
the three seed-1 runs averaged) = 1.07x, inside the +-15 noise. Kill rule (>= 1.4x, i.e. >= ~190): KILL.

## Positive control: oracle proposal (`--oracle data/oracle_front.txt`)
Same filter, but the "model" is perfect knowledge: values of the puzzle's current frontier program (about 12 shorter, 60 values to add)
are always kept, every other candidate is kept with probability c.
| arm | seed 1 | seed 2 | total | vs stock |
|---|---|---|---|---|
| stock | 72.7 (70-76) | 60 | 133-136 | 1.00 |
| oracle p=0.9 c=0.1 | 102 | 104 | 206 | 1.51x |
| oracle p=0.95 c=0.02 | 113 | - | - | 1.55x (seed 1) |
| learned full p=0.9 c=0.1 | 75 | 70 | 145 | 1.07x |
So the filter mechanism works and the harness detects a proposal effect. The recovered-in-60-s totals understate the oracle: its runs are
capped by reaching the oracle program itself (7 of 12 puzzles ended exactly at the frontier length in the c=0.02 run, never below it).
Time to reach the level stock had after 60 CPU-s (`tspeed.py`, same seed): oracle c=0.1 reached it on 10/12 and 12/12 puzzles, median
5.3x and 3.8x faster; oracle c=0.02 11/12, 7.5x; learned full model 8/12 and 9/12, 2.1x and 2.2x; cheap 7/12, 1.3x; up-bias 6/12, 0.9x;
null (one stock run against another) 6/12, 1.4x. So a coherent guide is worth ~3-5x in time, the learned score ~1.0-1.5x at most.
At the 20 Nov control states (`evalctl.py`) the learned model has top-10% lift 6.4x
(4.0x within swap-feasible) for membership in the frontier program, and its filter keeps 4.4% oracle members among proposals (uniform 1.1%,
oracle filter 9.8%) - nearly half the oracle's enrichment at the start - yet it gains nothing. The difference is coherence: the oracle
pulls every proposal toward ONE joint configuration, the model pulls toward values that are individually typical of shorter programs
(divisors of several targets, values near targets, many relations) and that belong to many mutually incompatible programs.

## Verdict
KILL. Offline the kill rule was passed (top-10% lift 5.1x on held-out puzzles, 2.7x within swap-feasible candidates, 3.9x on real walk
states), in the walk the learned proposal is 1.07x of stock (noise +-11%) against a required 1.4x, while an oracle of one specific shorter program
gives 1.5x (3-5x in time to level): the walk follows a coherent guide, not a per-value score. Frontier test not run (control failed; the frontier has less power and less headroom).
CPU used for runs: ~2.1 CPU-h (synthetic 11 min, eight control arms x 12 min, feature/training ~15 min). No programs found (stale controls only).

## What would be needed / possible follow-up (not run)
- A per-value score cannot supply coherence. What the oracle shows is that the walk can cheaply follow a guide SET (path relinking by
  proposal bias, ~3-5x faster to the guide's level). That is only useful with a guide that is not simply a known shorter program.
  Candidate guides: other equal-length lineages of the same puzzle (bias toward their values, i.e. a soft relink). No clean test exists
  on the 20 Nov control (the corpus has only longer ancestors of those programs at that date), and CP-SAT recombination of lineage unions
  already found nothing, so I rate this low; the test would be `--oracle` with the union of the other lineages within 1 of best on ~12
  frontier puzzles that have >= 3 lineages, 200 CPU-s x 2 seeds against stock (80 CPU-min per arm, low power).
- `--oracle` is a cheap way to move a walk onto a published program's basin from our own lineage if that is ever wanted.

## Reproduce
`python3 mkpairs.py; python3 mkq.py; ./tw_learn --feat data/pairs.feat < data/pairs.q` (pairs.feat, 356 MB, was deleted; 25 CPU-s to rebuild);
`OMP_NUM_THREADS=1 python3 train.py pairs`; `python3 export.py model_full.inc pairs syn`; `python3 export.py cheap:model_cheap.inc pairs syn`;
`g++ -O3 -march=native -std=c++17 -o tw_learn tw_learn.cpp`; `./run_ctl.sh out/X ../../round10/learn/in20 60 1 --bias 0.9 --biasc 0.1 --bmode 0`;
`python3 ../../round10/learn/summ.py out/X`. Results: `out/c20_{stock,fullA,cheapC,upD,oracle,oracle02}`.
