# regwall: fitting shorter value sets into 48 registers (round 9, SCOUT item B2)

Status: in progress (see "Results" at the end, updated last).

## Exact semantics (src/validate.py)
- Registers 0..k-1 hold the start values, the rest are undefined. A target only has to be
  *produced once* (`need.discard(r)` on every result); it does not have to stay in a register.
- So a value occupies a register from the step after it is made (starts: from step 0) until its
  last read; unused starts are free. A step needs `#values alive across it + 1` registers (the
  result may reuse an operand register freed at that step). Fit <=> max over steps <= 48.
- This is the same model as viktorbarbarich's `needed_registers` and pebble48_flex's eval.

## Inputs (research/round9/regwall/sets/, steps as [value, op, a, b])
- `scored_0774_258_vb.json`, `scored_0450_258_vb.json`: the CHALLENGE sets from the
  viktorbarbarich notebook (Apache 2.0; dataset CC0). 258 values each (store: 259).
- `scored_0470_239_dedup.json`: our store program for scored_0470 (240, tag pub:prvsiyan) computes
  63814 twice; the 239-value set is that program with the repeat merged (what avazaku describes).
- Every value may use any recipe a op b = v with a, b in the set (starts included); the sets have
  231/231/212 values with more than one recipe (value 1 = x/x has ~260).

## Tools
- `valueset.py`: replay, recipe enumeration, peak, linear-scan register allocation (`to_program`).
- `fit48.cpp` + `fit48.py`: simulated annealing over order + recipe. Moves: single-node shift
  inside its window, recipe switch (with repositioning), and a *drag* move (a node jumps far,
  taking its ancestors along when moved earlier / its descendants when moved later). Energy:
  overflow (40/step + quadratic) plus a soft 6^(live-47) push away from the cap. `fit48.py PID
  --steps|--prog|--values FILE` fits a set, validates, and with `--offer` inserts into the store.
- `beam48.cpp`: beam search over orders with fixed recipes (states merged by computed set). Weak:
  52 on store sets that fit 48 (greedy live-count key); kept only as a reference.
- `cpwin.py`: CP-SAT window model (order + recipes free inside [L, R), cumulative constraint).
  UNKNOWN within 60-100 s for windows of 45-100 nodes; not useful at this size.
- `cutlb.py`: prefix-boundary lower bound via CP-SAT; LP bound too weak, no proof.
- `culprits.py`: for each value x, schedule with x costing no register -> which values the fit
  depends on.
- `exch.py`: equal-length value exchanges (remove a non-target w, add a new w' derivable in one
  step, all values still derivable) and 2-for-2 chain exchanges.
- `walk.py`: tabu walk over value sets using those exchanges, each set scheduled by fit48 (1 s,
  warm start); score (sum of excess over 48, annealer energy). `--offer` stores a fit.
