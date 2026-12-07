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
