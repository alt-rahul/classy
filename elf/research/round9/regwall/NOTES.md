# regwall: fitting shorter value sets into 48 registers (round 9, SCOUT item B2)

## Bottom line (7 Dec)
None of the three open cases fits 48. Store unchanged (0450 259, 0774 259, 0470 240).
- Order + recipe choice inside each published set needs 49 / 50 / 49 registers:
  - scored_0774: 49 at 17 steps;
  - scored_0450: 50 at 14 steps (excess 39);
  - scored_0470: 49 at 5 steps.

  Our scheduler matches or beats the published peaks and step counts.
- An equal-length value-exchange walk (bottleneck-targeted single and 2-for-2 exchanges, each set
  rescheduled) brought scored_0774 to 49 at 4 steps and scored_0470 to 49 at 4 steps. Both sets
  are saved in `sets/*_walk_peak49x4.json`. Both stalled there: every neighbour is at 4 steps or
  more, 60 s annealing on the best sets also gives 4, and CP-SAT proves the windows around single
  overflow clusters infeasible.
- scored_0450 (two registers short) was not walked.

The tools are ready for reuse (see "How to use" below).

## Exact semantics (src/validate.py)
- Registers 0..k-1 hold the start values, the rest are undefined. A target only has to be
  *produced once* (`need.discard(r)` on every result). It does not have to stay in a register.
- A value occupies a register from the step after it is made (starts: from step 0) until its
  last read *as an operand*. Unused starts are free. A step needs `#values alive across it + 1`
  registers (the result may reuse an operand register freed at that step). It fits when
  max over steps <= 48.
- Same model as viktorbarbarich's `needed_registers`, pebble48_flex's eval and triwalk's lastU.
  Cross-check: for the 49-peak schedules, `to_program(..., 49)` passes `validate.run(..., nreg=49)`
  and allocation at 48 fails. So the model is exact, and targets are NOT kept live (that was never
  the obstacle).

## Inputs (research/round9/regwall/sets/, steps as [value, op, a, b])
- `scored_0774_258_vb.json`, `scored_0450_258_vb.json`: the CHALLENGE sets from the
  viktorbarbarich notebook "two free points" (Apache 2.0; dataset CC0). 258 values each (store 259).
- `scored_0470_239_dedup.json`: our store program for scored_0470 (240, tag pub:prvsiyan) makes
  63814 twice. Merging the repeat gives the 239-value set avazaku describes. avazaku's own 239
  graphs (helpers 100329/512) are not published as data.
- Each value may use any recipe a op b = v with a, b in the set (starts included). The sets have
  231/231/212 values with more than one recipe; value 1 = x/x has about 260.

## Tools (all 1 core; run with nice -n 10)
- `valueset.py`: replay, recipe enumeration, peak (with number of peak steps), linear-scan
  register allocation (`to_program`, exact for this model).
- `fit48.cpp` + `fit48.py`: simulated annealing over order + recipe. Moves:
  - shift: a node moves inside its window;
  - recipe switch, with repositioning;
  - **drag**: a node jumps far. Moving earlier, its ancestors in between come along; moving later,
    its descendants in between come along.

  Moves are focused on the highest steps. Energy: overflow (40 per step + quadratic) plus a soft
  6^(live-47) push away from the cap. About 500k moves/s.
  The drag move is what made it work. Without it, starting from a random order on store sets that
  fit 48, the annealer stopped at 64. With it, it reaches 48-49 in 5 s.
  `fit48.py PID --steps|--prog|--values FILE [--secs S --rounds R --random-start --offer --tag T]`.
- `walk.py`: tabu walk over equal-length value sets. Each set is scheduled by fit48 (0.7-1 s,
  warm start). Score: excess over 48 summed over steps, then annealer energy (rounded).
  Neighbourhoods from `exch.py`:
  - single exchange: drop a non-target w, add a new w' (one step from the rest), and every value
    must stay derivable;
  - 2-for-2 chain exchange (`--chains`).

  Exchanges on the bottleneck come first: readers of the values alive at every overflow step, and
  the other operands of those readers. `--offer --tag regwall:<source>` stores a fit.
- `culprits.py`: schedules once per value with that value costing no register. It lists the values
  the fit depends on.
- `cpwin.py`: CP-SAT window model, order + recipes free inside [L, R), cumulative constraint. It
  proves small windows infeasible and is UNKNOWN beyond about 35 nodes.
- `beam48.cpp` (beam over orders, fixed recipes) and `cutlb.py` (prefix-boundary lower bound):
  both too weak. Kept as references; not part of the pipeline.

## What was measured
| set | given order | fit48 (drag) | pebble48_flex 60 s | after exchange walk |
|---|---|---|---|---|
| 0774 (258) | 49 at 23 steps | 49 at 17 steps (every seed, 1-20 s) | 49, excess 20 | 49 at 4 steps (targeted+chains; 16 with singles only) |
| 0450 (258) | 50 at 17 steps | 50 at 14 steps, excess 39 | 50, excess 38 | not run |
| 0470 (239) | 49 at 13 steps | 49 at 5 steps | 49, excess 11 | 49 at 4 steps (singles; chains did not help) |

- pebble48_flex.cpp (johntaylorai, CC0; read in full, compiled in scratch, run only on these three
  inputs) is an independent check. It agrees on the peaks.
- The bottleneck is exactly one register on 0774 and 0470. `culprits.py` shows this:
  - 0774: any one of about 20 values made free (the hubs 4, 143, 491, 564, 2156, 896859, ...,
    and the starts 490 and 1592) fits it at 48;
  - 0470 after the walk: about 30 such values.

  All of them are alive at every overflow step. They are hubs with readers before and after the
  dense middle of the program. A fit needs one of them to stop spanning that region without a new
  instruction.
- Equal-length neighbourhoods are tiny: the sets admit only 70 / 79 / 88 single exchanges (34-39
  distinct removed values). The chain (2-for-2) generator finds about 16 from 60 bottleneck pairs
  on 0470. The walk reached the plateaus above within 15-40 minutes.
- CP-SAT, 0470 best schedule: window [100, 128) around the 4 overflow steps (recipes free inside)
  is INFEASIBLE at 48 (86 s); [95, 133) is UNKNOWN after 300 s.
- CP-SAT, 0774 walk-best schedule (overflow at steps 94, 110, 145, 146): window [84, 104) is
  INFEASIBLE (8 s); [133, 158) is UNKNOWN after 120 s. On the original 0774 set, windows of 45-100
  nodes are UNKNOWN.
- The walk's biggest step on 0774 (14 -> 4 overflow steps) was one exchange,
  446056108233144530 -> 434416039632285715, found right after the bottleneck targeting was added.
  Plain random single exchanges had moved only 17 -> 16 in 20 minutes.
- The single-seed annealer converges to the same overflow *node set* on every seed (0774: the same
  17 nodes). So this looks like a property of the set, not of the search.

## How to use later (for "shorter but unschedulable" sets from our walkers)
1. Dump the set as a program with up to 64 registers (`--prog`), as steps (`--steps`), or as
   values only (`--values`).
2. `nice -n 10 python3 research/round9/regwall/fit48.py PID --prog f.json --nreg-in 64 --secs 10 --rounds 3 --offer --tag regwall:<source>`.
   It fits in seconds when the set allows it, and prints the peak and the number of peak steps
   otherwise.
3. If it stays at 49 with few steps, run
   `walk.py PID steps.json --secs 0.7 --hours 0.5 --chains --offer --tag regwall:<source>`.

Binaries (`fit48_bin`, `beam48_bin`) are rebuilt automatically from the .cpp when missing or
older, so they need not be tracked in git.

Triage rule from this round: a set at 49 with more than about 5 peak steps is unlikely to fit
without larger re-synthesis (k-for-k with k >= 3, which is the walkers' job, not this tool's).
Better: make the walker itself register-aware, e.g. call fit48 (0.2-0.5 s) on each equal-length
candidate near a known wall.
