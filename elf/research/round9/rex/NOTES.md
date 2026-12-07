# Round 9: tw_rex, replica-exchange triwalk (7 Dec 2026)

Primary method of `research/round9/theory/PLAN.md` section 5. Source `tw_rex.cpp`. It is goodpjw2008's triwalk
(Apache 2.0) as shipped in `kaggle/engines/tri/triwalk.cpp`, with our radix sort. We added the replica exchange.

## Build and use

```
g++ -std=c++17 -O3 -march=native -o tw_rex research/round9/rex/tw_rex.cpp
tw_rex --time 1800 --seed S --rb 0.85 --deep 0.4 < P-block      # same protocol as triwalk (kind "elf")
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

- **Engine.** Byte for byte triwalk's, with five changes:
  - `rng` is a member, so every replica has its own stream (splitmix of seed, puzzle and replica).
  - `run()` is split into `startRun()` (the old preamble) and `step(nIter, pUp, deadline)`. `step` is the old loop body in
    `--pu0` mode with `pUpCur = pUp` fixed, no cycle reload, and a deadline / SIGTERM check every 64 iterations.
    The rebuild share `rbTime < rbFrac * t` is measured on the replica's own clock (time spent inside its steps).
  - The feasibility check is gated by `chkOn`.
  - `onState` counts, and can dump, schedule failures below best.
  - It carries the exploration probe described below.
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

Run with `pilot/run.sh BIN_DIR 150` and summarised by `pilot/summarize.py`.

**Setup.**
- Starting programs: the 27 Nov snapshot programs (`git show 667991c:elf/store/best.json`) of 6 puzzles whose store
  frontier has dropped by 3 or more since. Three are pure structured (`queues.pclass`): 0220 and 0549 (shared) and 0713
  (multiplicative). Three are independent: 0026 (12 digits), 0941 (15) and 0638 (18).
- Inputs were written with `runner.enc_elf` (`pilot/in_*.txt`).
- Both arms got equal CPU time (`--cpu`), 150 s per run, 2 seeds, one process at a time at nice 10.
- Arm A, triwalk: stock triwalk with the production args `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`, i.e. one
  150 s melt-and-cool cycle. The build carries the probe.
- Arm B, tw_rex: defaults plus `--rb 0.85 --deep 0.4`.
- The CPU cap (about 1.5 h for the whole task) forced 150 s runs instead of 300 s.

| Puzzle | Family | 27 Nov | Frontier 7 Dec | triwalk s1/s2 | tw_rex s1/s2 | Explore at <= best: triwalk | tw_rex |
|---|---|---|---|---|---|---|---|
| 0026 | independent 12 | 177 | 167 | 177 / 177 | 177 / 177 | 33 / 29 | 32 / 32 |
| 0220 | shared | 106 | 99 | **105** / 106 | 106 / 106 | 58 / 6 | 53 / 21 |
| 0549 | shared | 107 | 101 | 107 / 107 | 107 / 107 | 16 / 10 | 27 / 30 |
| 0638 | independent 18 | 262 | 249 | 262 / 262 | 262 / 262 | 37 / 37 | 35 / 34 |
| 0713 | multiplicative | 94 | 90 | 94 / 94 | 94 / 94 | 7 / 56 | 16 / 16 |
| 0941 | independent 15 | 227 | 214 | 227 / 227 | 227 / 227 | 35 / 37 | 37 / 38 |

"Explore" is the most values outside the input set seen in any state of frontier cost.

**Gains.** triwalk 1 (0220 seed 1, 106 to 105, a valid R block), tw_rex 0. Every printed block passes `check()`.

**Exploration.** Mean of the per-run maximum new values:

| Arm | At cost <= best | At cost <= best + 1 |
|---|---|---|
| triwalk | 30.1 | 38.0 |
| tw_rex | 30.9 | 41.5 |

**Exchange.** With the adaptive ladder, neighbour acceptance was 0.27-0.61 on every pair and puzzle. The exception is
the bottom pairs of 0638, at 0.65-0.82. A replica went from the cold end to the hot end, or back, 6-22 times per 150 s
run.

**Earlier runs with the fixed geometric ladder** (`pilot/v1`, 200 s, seed 1).
- 0220: 106 / 106 and 0026: 177 / 177 (triwalk / tw_rex).
- 0026 showed the dead top pair that led to the adaptive ladder.

**Reading.**
- The pilot cannot separate the engines. The measured public-engine yield on a nine-day-old frontier is about
  0.8 gains per CPU-hour. That predicts about 0.4 events per arm in these 12 runs of 150 s, and the result was 1 against 0.
- In 150 s each replica gets only 25 s.
- The exploration proxy shows no clear advantage for tw_rex at frontier cost (+3%) and a small one at best + 1 (+9%).
  So the pilot gives no support yet for PLAN's "1.5-3x". The B28 run on the TPU host (hours per puzzle) is the real
  test, with the kill criterion of PLAN 5.3.

**Side finding for PLAN idea 4 (register rescue).** On the 18-digit puzzle 0638, both engines reach sets below best
that fail the 48-register `schedule(3, 60000)`.
- Per 150 s run: triwalk 59 and 105 failed record attempts, tw_rex 77 and 88. Scheduling takes 5-8 s of the 150 s.
- A 30 s tw_rex run with `--dumpfail` found 7 such sets, 6 of them distinct, all at cost 261 with best 262. They are
  in `pilot/fail_scored_0638.txt`, ready for a stronger (CP-SAT) scheduler.

## Recommended fleet arguments

Engine entry for `kaggle/fleet_config.json` (not applied; the fleet's files are not ours to edit):

```
{"name": "tw_rex", "kind": "elf", "main": "tw_rex.cpp", "bin": "tw_rex", "secs": 1800,
 "args": ["--rb", "0.85", "--deep", "0.4", "--reps", "6", "--pmin", "0.0003", "--pmax", "0.03",
          "--xevery", "4000", "--chkcold", "2", "--adapt", "1"]}
```

The source must first be copied next to the other engines. Compile line:
`g++ -std=c++17 -O3 -march=native -o tw_rex tw_rex.cpp` (the runner's default).

- **1800 s rather than 900.**
  - The 6 replicas share one core, and tw_rex never restarts.
  - Over 1800 s each replica gets 300 s, about 1,000 exchange rounds, and 70-260 hot-to-cold crossings at the pilot rates.
  - 600-900 s also works: the adaptation settles within about 50-100 rounds.
- **A/B on the 224-thread host.** Match CPU per puzzle: for example 2 x `tw_anneal` (900 s) against 1 x `tw_rex`
  (1800 s) in each slot, on the B28 sample, with gains per CPU-hour per family and PLAN 5.3's kill criterion
  (tw_rex below 1.3x on independent and mixed puzzles).
- **Ports.** When the round-8 port (`research/round8/port/triwalk_new.cpp`) ships, apply the same five changes to it
  (rng member, startRun/step split, chkOn gate, onState counter, probe). Then rerun `equiv.sh` against the new triwalk.

## Files

| File | What it is |
|---|---|
| `tw_rex.cpp` | The engine. |
| `test_rex.py` | Validation with `check()`, padded-input R test, SIGTERM test. |
| `equiv.sh` | Byte-for-byte refactor check against triwalk under the virtual clock. |
| `pilot/run.sh`, `pilot/summarize.py` | The A/B pilot. |
| `pilot/in_*.txt` | 27 Nov inputs. |
| `pilot/{tw,rex}_*_s{1,2}.{out,err}` | Pilot outputs. |
| `pilot/v1/` | Runs with the fixed ladder. |
| `pilot/fail_scored_0638.txt` | Unschedulable sets below best. |

Builds live in the scratchpad (`.../scratchpad/rex/`), never in the repo.

## tw_rex_fast: the same engine on the sped-up triwalk (7 Dec 2026)

`tw_rex_fast.cpp` is the tw_rex design applied to the current `kaggle/engines/tri/triwalk.cpp` (md5 9502599d..., the
round-8 hot-path speed-ups). It keeps every speed-up.

**How it was made.** A mechanical merge, done by the scratchpad script `rf/mk_fast.py`.
- Up to `onState` the file is the current triwalk. The only additions there are tw_rex's: Rng without the global,
  `splitmix`, the stop flag, and the `rng` member.
- From `onState` to the end it is tw_rex's code: the onState counter, the probe, `startRun()` / `step()` and `main()`.
- The speed-up changed one line of the run() loop that `step()` copies: the support choice of the added value now goes
  through `setSup`. `step()` uses the new line.
- Check: the diff tw_rex.cpp -> tw_rex_fast.cpp is exactly the diff old triwalk (5f8a258) -> current triwalk, plus
  header lines.
- The header has tw_rex's block, triwalk's two "Modified by us" lines and one more for the replica exchange.
- The clock is read in the same places as in tw_rex, so the two do the same work under the virtual clock.

**Equivalence**, `equiv_fast.sh OUT_DIR [T1=5] [T2=20]` (adapted from `equiv.sh`, everything under `-DVIRT`). Inputs:
the 6 `pilot/in_*.txt` and `research/round9/transfer/old_scored_0002.txt` (60 bits, with schedule failures).
1. One replica (`--reps 1 --pmin p --pmax p --xevery 1e12`, `-DEQUIV`) against current triwalk `--pu0 p --pu1 p`.
   Both runs use `--rb 0.85 --deep 0.4 --verbose`, `--time 5`, seeds 1-3, p = 0.005 and 0.0005.
   - Compared: stdout byte for byte, plus on stderr the initial state (`prog .. crit0`), every counter
     (`rebuilds .. schedT`) and the result.
   - The per-second rates are not compared. tw_rex makes 3-4 more clock calls per run, so its dt is longer.
   - Result: **42 of 42 identical**. This includes the schedule failures on 0638 (6-36 per run), 0941 and 0002.
2. Production flags (`--rb 0.85 --deep 0.4 --reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 --chkcold 2 --adapt 1
   --verbose`, `--time 20`, 39-40 exchange rounds, so the adaptive ladder runs from round 20 on) against the old
   tw_rex.cpp. Seeds 1-2.
   - Compared: stdout and the full stderr byte for byte (ladder, acceptance, crossings, explore, records).
   - Result: **14 of 14 identical**. Total: ALL SAME (56 of 56).

**test_rex.py** with `--bin <tw_rex_fast> --time 15`: **ALL OK**.
- 0001, 0670 and 0879 give valid V blocks.
- The padded inputs come back as valid R blocks at the original length.
- SIGTERM after 4 s of `--time 600` gives a valid V block, exit code 0, and the process exits 0.0 s after the signal.

**Speed** against the old tw_rex, at the production flags. Each rep ran old and new at the same time on 2 cores at
nice 15, with the launch order alternating. The machine was busy with other jobs (load about 3-4 on 4 cores).
Script: scratchpad `rf/speed.py`.

| Input | Fixed work (VIRT `--time 20`): CPU s old / new | Ratio, median of 3 | Real clock `--cpu --time 30`: it/s ratio, median of 3 |
|---|---|---|---|
| 0220 | 16.5 / 8.1 | 2.03 | 2.07 |
| 0638 | 81 / 43 | 1.86 | 1.91 |
| 0941 | 53 / 27 | 1.99 | 2.02 |
| 0002 | 62 / 37 | 1.64 | 1.63 |
| **All 12** | | **1.89** (1.64-2.06) | **1.99** (1.58-2.17) |

- Fixed work: under the virtual clock the trajectories are identical (stdout and stderr were checked equal in every
  rep), so the CPU-second ratio is the speed-up at equal work.
- Real clock: prop/s gives the same ratios as it/s, within 0.01.
- Peak RSS for 6 replicas on 0638 rose from 80 MB to 90 MB. The S1 table is sized for up to 2^19 slots.

**Fleet entry** (not applied). Copy `research/round9/rex/tw_rex_fast.cpp` next to the other engines, for example to
`kaggle/engines/tri/tw_rex_fast.cpp`. Compile with the runner's default,
`g++ -std=c++17 -O3 -march=native -o tw_rex tw_rex_fast.cpp`.

```
{"name": "tw_rex", "kind": "elf", "main": "tw_rex_fast.cpp", "bin": "tw_rex", "secs": 1800,
 "args": ["--rb", "0.85", "--deep", "0.4", "--reps", "6", "--pmin", "0.0003", "--pmax", "0.03",
          "--xevery", "4000", "--chkcold", "2", "--adapt", "1"]}
```

At equal seeds and equal work it behaves exactly like tw_rex.cpp, and it does about 1.9-2x the work per CPU second.
Over 1800 s each replica now gets the equivalent of about 600 s of the old engine.

| File | What it is |
|---|---|
| `tw_rex_fast.cpp` | The engine to ship. |
| `equiv_fast.sh` | The two equivalence checks above. |
