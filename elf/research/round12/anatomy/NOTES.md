# Round 12 / anatomy - what do the public improvement steps do, and is there a macro-move for it? (7 Dec)

Verdict: KILL. No arithmetic pattern (re-basing, scaling, re-association, constant swap) explains more of the change than a
matched control, and the one generic macro-move the data suggest (remove the group the step really removed, ban it, let the
walk repair) gives 0 wins in 40 oracle runs. The steps are "replace a connected sub-DAG of 5-70 values by an unrelated one
that is one shorter"; only search finds the replacement.

Data: 152 public improvement steps on random-like puzzles after the Su-YongAn release (`rl/events.pkl`, built by round 11
`a2.py` from `ishankarnick/santa-2026-frontier-programs`, Apache 2.0; parsed data only). Gain 200. A = before, B = after.
Registers are ignored in all set-level analysis.

## 1. Size and shape of a step (a1.py, a2.py, a4.py)
- Median |A| 166, removed 34, added 33, kept values re-derived 27 (21 because an operand was removed).
- Components of the change (changed values linked by operand links and by kept users that swap an old operand for a new one):
  median 6 per step; 26% of the removed values sit in neutral components (same number in and out = drift, revertible);
  139 of 152 steps have exactly one winning component and it holds 79% of all changed values (median 25 removed, 24 added).
- Class of the winning component(s), by how many removed values serve 2+ targets:
  | class | steps | share | gain | median removed / added |
  | private cone of one target | 7 | 5% | 6 | 7 / 6 |
  | private cones of 2+ targets | 8 | 5% | 8 | 8 / 7 |
  | 1-2 shared values removed (19 of these add nothing) | 30 | 20% | 32 | 2 / 0 |
  | 3-9 shared removed | 26 | 17% | 26 | 12 / 11 |
  | >= 10 shared removed | 81 | 53% | 128 | 39 / 38 |
  No difference between steps whose credited source stayed the same (52, 52% in the last class) and changed (100, 54%).
- The 19 "pure removal" steps: the before set contains a shorter value set in only 1 of 19 (regchk.py, exact), so 18 needed
  the neutral drift elsewhere; they are not register or prune wins.
- Exact essential diff (ess2.py, CP-SAT: the program inside A u B of length |B| with the fewest values not in A), 26 steps:
  11 solved to optimality: additions 0, 4, 5, 5, 6, 6, 8, 9, 12, 13, 14 (raw 5-33); 15 not solved in 8 s: upper bounds 14-76
  (median 46, raw median 51; the solver's bound is useless there). The solved ones are 1-3 target cones re-derived through
  new chains of depth 3-5 (shw2.py 114 0).

## 2. How new values relate to removed and kept values (a3.py, a4.py, a5.py; 4,125 new values in winning components)
| pattern | share | control / comment |
| both operands kept (one swap away from A) | 29.9% | |
| one operand new | 42.8% | |
| both operands new | 27.3% | |
| depth >= 3 inside the new group | 51.6% | depth >= 6: 22.3%; median longest new chain per step 6 (quartiles 4-8) |
| takes over a kept user of a removed value | 52.0% | median 13 kept values re-paired per step, 5 of them targets |
| shares an operand with a removed value | 49.2% | |
| re-basing: n = r +- d, r removed, d in the kept pool | 6.7% | 7.2% for random kept values of the same size: excess 0 |
| scaling: n = r * k or r / k, k in the pool | 1.6% | 2.4% control: excess 0 |
| a common shift d linking >= 3 (removed, new) pairs | 3 of 133 steps | |
| sum-tree re-association (same 3 leaves, other bracket) | 9.1% of re-paired kept users | in 93 steps, but ~5% of the new values; a single swap already does it |
| small constant (< 4096) saved | net 23 of 200 | 57 steps have a net fall there |
Direction of the net change (all steps): mid-size values (product operands) -412, big products -109, big sums and
differences +344 (+232 of two big values), small -23. 53% of steps have fewer mid values and more big ones. This is the
round 12 think trend seen per step; it is a direction, not a move (no specific replacement follows from it).

## 3. Macro-moves considered
- M1 group knock-out: victims G (a connected group), banned from proposals; up-moves that give a victim's users another
  derivation are accepted with probability 0.5 while cost < best + |G| + 5; victims go first in the swap removal list;
  then the ordinary walk repairs. Implemented in `src/tw_gk.cpp` (copy of think/e8/tw_bh.cpp, `--gfile`).
  Group choices: oracle (values the public step really removed in its winning components), blob (random seed grown along
  operand/user links), cone (values exclusive to a random set of targets), random, and "ess" (the exact removed set of the
  CP-SAT minimal hybrid).
- M2 re-base a hub (h -> h +- d and shift its users): not tested, the pattern has zero excess over control.
- M3 re-association: is one stock swap; not a macro-move.

## 4. Replay test (run_gk.sh, run_gk2.sh; from the before program, 8 CPU-s per run, --rb 0.85 --deep 0.4 --pu0 0.004 --pu1 0.0003)
Every 5th step, steps 0-95 of 152 (20 steps; group size 1-86, median 13.5; the batch was stopped there to save CPU):
| arm | wins (shorter than A) | group fully removed | removed share | lowest cost after removal (excess over A) |
| oracle group | 0 / 20 | 11 / 20 | 0.95 | 0 0 0 +1 +1 +1 +2 +5 +7 +13 +14 |
| blob | 0 / 20 | 3 / 20 | 0.79 | +1 +1 +3 |
| target cone | 0 / 20 | 5 / 20 | 0.89 | 0 +4 +4 +4 +5 |
| random | 0 / 20 | 3 / 20 | 0.74 | 0 +1 +5 |
| stock (no victims) | 0 / 20 | | | |
Exact essential group (10 steps with a proven minimal diff of 4-14 additions, 2 seeds; the answer is known to be -1 with
that many new values):
| arm | wins | fully removed | lowest cost after removal |
| essential removed set (5-16 values) | 0 / 20 | 13 / 20 | 0, +1 x3, +2 x4, +3, +4 x3, +5 |
| random group, same size | 0 / 20 | 2 / 20 | +6, +9 |
So the right group is real information (removable 4-6x more often, lands ~4 lower than a random group) but it buys "+2",
not "-1": the missing part is the 4-14 specific new values, chained to depth 3-5, and the repair walk does not find them in
8 CPU-s. Against the kill rule (>= 20% of steps reproduced, above the random baseline): 0% vs 0%.
Limits: 8 CPU-s per run, one schedule, registers checked by the stock rollback (which reloads victims when it fires);
no positive control inside this harness beyond the removal counts - the learn agent's oracle guide (1.5x, 4-7x in time)
is the positive control that B is reachable when the NEW values are known.
A Python set-level repair (replay.py: add helpers that fix the most targets, <= 2 helpers per target) cannot repair even
4 random removed values: a broken 40-60 bit target needs a 3-6 value chain, not 1-2 helpers.

## 5. Conclusion for the engine
- A step is defined by its added values, not by its removed ones, and 70% of the added values need another added value
  first. A move that proposes the removal side only (any group choice, even the exact one) does not help.
- No recurring arithmetic relation between removed and added values exists that a proposal could exploit.
- What would be needed is a generator of coherent add-groups of 4-14 values (a multi-target cone builder at depth 3-5);
  round 11 cone rebuild at depth 6-7 was already = stock on frontier programs.
- No shorter program was found; `found/` is empty.

## Files
alib.py (loading, derivations), a1.py (components), a2.py (classes), a3.py (relations and controls), a4.py (size classes,
re-association, chain depth), a5.py (direction), shw.py / shw2.py (print one step / its essential diff), ess2.py
(essential diff), regchk.py, replay.py (group generators + set-level repair), mkgk.py / mkgk2.py (engine inputs),
src/tw_gk.cpp, run_gk.sh, run_gk2.sh, sum_gk.py. data/ and out/ are ignored by git (rebuild with the scripts).
CPU: about 28 CPU-min (engine runs 19, CP-SAT 7, Python 2).
