# Round 9: tw_rex, replica-exchange triwalk (7 Dec 2026)

Primary method of `research/round9/theory/PLAN.md` section 5. Source `tw_rex.cpp`. It is goodpjw2008's triwalk
(Apache 2.0) as shipped in `kaggle/engines/tri/triwalk.cpp`, with our radix sort. We added the replica exchange.

## Build and use

```
g++ -std=c++17 -O3 -march=native -o tw_rex research/round9/rex/tw_rex.cpp
tw_rex --time 900 --seed S --rb 0.85 --deep 0.4 < P-block      # same protocol as triwalk (kind "elf")
```

Input, output and stderr are the same as triwalk's, so the runner (`enc_elf`, `parse_elf`, `parse_blocks`) can use it as a
drop-in engine:

- One P block per puzzle on stdin.
- At most one block per puzzle on stdout, printed at the end: `R id n_old n_new` for a strictly shorter program, or
  `V id n_old n` for an equal-length end state.
- The summary line `... -> id n_old -> n_new` on stderr.
- `--time` is the budget of the whole process: all replicas share one core, interleaved.
- `--cpu` (CPU clock), `--verbose`, `--trace N`, `--cap`, `--big`, `--rb` and `--deep` mean what they mean in triwalk.
- triwalk's `--pu0`, `--pu1`, `--cycles` and `--reset` are accepted and ignored. The ladder replaces them.
- On SIGTERM or SIGINT it stops within one step (well under 1 s), prints its block and exits 0. triwalk printed nothing
  in that case.

Options of our own:

| Option | Default | Meaning |
|---|---|---|
| `--reps R` | 6 | Replicas of the puzzle in the process. |
| `--pmin`, `--pmax` | 3e-4, 3e-2 | Up-move probabilities at the cold and hot ends of the ladder (fixed). The ladder starts geometric. |
| `--adapt A`, `--eta E` | 1, 0.05 | Adaptive ladder, on by default (see Design). `--adapt 0` keeps the geometric ladder. |
| `--xevery N` | 4000 | Main-loop iterations per replica between exchange rounds. |
| `--chkcold K` | 2 | triwalk's periodic 48-register check and rollback (every 400 accepted swaps at cost <= best+1, on sets of 150 values or more) runs only on the replicas that hold the K coldest pUp. |
| `--rbhot X` | off | Rebuild time share on the hotter half of the ladder. Off means `--rb` on every replica. Not tested. |
| `--dumpfail N` | 0 | Print up to N sets that cost less than best and failed the 48-register schedule (`F id cost best values...` on stderr). PLAN idea 4. |

## Design

- **Engine.** Byte for byte triwalk's, with four changes:
  - `rng` is a member, so every replica has its own stream (splitmix of seed, puzzle and replica).
  - `run()` is split into `startRun()` (the old preamble) and `step(nIter, pUp, deadline)`. `step` is the old loop body in
    `--pu0` mode with `pUpCur = pUp` fixed, no cycle reload, and a deadline / SIGTERM check every 64 iterations.
    The rebuild share `rbTime < rbFrac * t` is measured on the replica's own clock (time spent inside its steps).
  - The feasibility check is gated by `chkOn`.
  - `onState` counts, and can dump, schedule failures below best.
- **Ladder.** R replicas start from the same input set (each one pruned with its own rng).
  - Ladder position k holds `p_k = pmin * (pmax/pmin)^(k/(R-1))`.
  - A round runs every live replica for `xevery` iterations at the pUp of its current position.
  - After each round, neighbouring pairs (k, k+1) try an exchange: even pairs on even rounds, odd pairs on odd rounds.
    The pair swaps with probability `min(1, (p_k/p_{k+1})^(E_{k+1}-E_k))`, where E is the cost |V \ starts|. That is the
    Metropolis rule with beta = -ln pUp, since pUp = exp(-1/T).
  - An exchange swaps ladder positions, not states, so it costs nothing.
- **Adaptive ladder** (added after the first pilot runs).
  - A fixed geometric ladder wasted replicas. On 0026 (12-digit independent) the costs above best at the six positions
    were +1.5, 1.8, 2.4, 3.6, 6.4 and 19.3. The top pair accepted 0% of exchanges and the bottom pairs 64-77%, with 0
    crossings in 200 s. The walk melts sharply between pUp 0.01 and 0.03, at a different pUp on each puzzle.
  - Now the ends stay fixed. The gaps g_k = beta_k - beta_{k+1} move in log space after every round (from round 20 on):
    `log g_k += eta * (A_k - mean A)`, clipped at +-0.05 per round. A_k is an EMA (weight 0.1) of the Metropolis
    acceptance probability of pair k. Afterwards the gaps are rescaled to the fixed total.
  - On 0026 (60 s) the ladder became 3e-4, 1.1e-3, 3.4e-3, 8.5e-3, 1.75e-2, 3e-2. The top pair then accepted 27% and
    the run made 3 crossings.
  - The ladder keeps adapting all run long. We are optimising, not sampling, so detailed balance does not matter.
- **Exploration probe** (instrumentation only: no rng use, no change of state). Every 64 iterations each replica
  counts the values of its state that are not in the input set, when its cost is <= best (and <= best + 1).
  `--verbose` prints the maxima as `explore m0 m1 of |S|`. The pilot's triwalk arm is a copy of stock triwalk with the
  same probe. Its trajectories are unchanged, since the probe draws no random numbers.
- **Records.** Before each step a replica receives the global best. The best is used by `onState` (record test),
  by the rebuild move's `up1` and by the check's `cost <= best+1`. A replica that reaches a cost below the global best
  runs triwalk's own `schedule(out, 3, 60000)` (48 registers). If that succeeds, its program becomes the global best.
  The R block printed at the end is the best schedulable program of all replicas.
- **Ties and the V block.** Same as triwalk: when nothing shorter is found, prune each replica's end state, lowest cost
  first, and print a V block for the first one that schedules at cost <= best. If none does, use the coldest replica's
  last feasible set. If pruning goes below best, the block is an R.
- **Memory and speed.** About 32 MB RSS for 6 replicas on a 106-instruction puzzle (triwalk: 10 MB). Total
  iterations per second equal triwalk's (0001: 21.9k it/s, 18.8k prop/s against triwalk's 18.7k). One exchange round
  takes 0.4-1.1 s at the default `xevery` 4000.
- **Robustness for 600-1800 s runs.**
  - The hot replicas have a stationary cost: mean +7 to +11 above best at pUp 0.03, against a 512-value cap.
  - Counters are 64-bit. The per-proposal epoch (int) would need more than 10 h to overflow.
  - `--time` is checked every 64 iterations and between steps.
  - A replica whose candidate list empties is retired, as triwalk stopped there.

## Validation

- `equiv.sh OUT_DIR`: refactor check under the round-8 virtual clock (`-DVIRT`).
  - One replica at a fixed pUp (`--reps 1 --pmin p --pmax p --xevery 1e12`, with `-DEQUIV` for triwalk's rng stream and
    start of clock) is compared with stock triwalk `--pu0 p --pu1 p` (production `--rb 0.85 --deep 0.4`).
  - Inputs: 0001, 0670 and 0879, seeds 1 and 2, pUp 0.005 and 0.0005.
  - Result: 12 of 12 identical in stdout and in every counter of `--verbose` (rebuilds, sched, fail, rb, deep, f, back).
    So `step()` does exactly what triwalk's loop does.
- `test_rex.py [--bin B] [--time 15]` covers three things. Result: ALL OK.
  - It runs tw_rex on `research/round8/in_scored_{0001,0670,0879}.txt`, parses stdout with the fleet's
    `parse_elf` / `parse_blocks`, and validates every block with `src/common.py check()`.
  - It pads each input with 3 junk instructions; the output must be a strictly shorter valid R block.
  - It sends SIGTERM 4 s into a `--time 600` run; the run must still print a valid block and exit at once.
- Pilot: every block printed in the A/B (see below) also passes `check()` (`pilot/summarize.py`).

## Pilot A/B (positive control)

PILOT_RESULTS

## Recommended fleet arguments

RECOMMEND
