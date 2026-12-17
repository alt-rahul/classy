# Round 15 - shapes (17 Dec 2026)

## Verdict: KILL

There is no missing family of derivation shapes or operator uses on the random-like puzzles. Expected lasting gain by
28 Jan from a build-out: 0 instructions.

How it was measured:
- **Supply by shape (section 2).** Every shape family I could define (sum and difference chains, products with
  corrections, Horner chains, trees, sums and differences of two products, exact division, multiply-then-divide) was
  counted on real live pools of frontier programs. None supplies more distinct in-range values per instruction than
  the plain "any op with any pool value" chain step: 6.5 bits per added instruction at 45 live values, after 9.8 bits
  for the first instruction. Division shapes are 3% of the supply, trees add 12% (0.17 bits), sums or differences of
  two products 2%.
- **Census (section 1).** The frontier is not a set of private chains waiting for a better shape. 54 to 56% of its
  instructions combine two shared values, 44 to 48% of its values are used at least twice, and it spends 5.8 and 7.4
  instructions per target ALL-IN on the 150-199 and 200+ bands, where a purely private derivation from a free
  45-value pool would need 6.2 and 7.8 for the chain alone. Division is 1.9 to 2.1% of instructions, in line with
  its 2 to 3% share of the supply. The value limit is within 1x to 4x of the largest target on all 459 puzzles, so
  there is no headroom for "overshoot and divide".
- **Uniformity (section 1).** Store lengths of the 215 independent puzzles follow one linear law in target bits,
  starts and targets with a residual sd of 1.95 instructions (0.99%). No puzzle or sub-class sits visibly above the
  rest.
- **Exact search (sections 4 and 5).** An exhaustive, shape-agnostic search (any DAG, all four operators) proves
  1,066 windows of 20 older small programs non-improvable (every window with up to 3 exclusive helpers), and
  recovers 0 of the 50 instructions of slack those programs are known to hold. The public walk engine recovers 18 of
  32 on the 10 smallest of them in 2 x 20 s each. So the slack that exists is not a local shape; it is reached by
  drifting the whole value set. On the 24 smallest current frontier programs the same search finds 0 (1,302 windows
  proven non-improvable, 157 timed out).
- **Mini instances (section 4b).** 9 instances with 2 or 3 targets: the exact solver never beat the walk; it proved
  the walk optimal on 2, and ran out of time one level below the walk on 4.

What this says about the 6% of #1: private derivations are at the supply limit, so a shorter random-like program
must share more (more values with two or more users per instruction spent). That is a joint search over 10+
coordinated values on 150+ instruction programs, a quarter of them at the 48-register wall. It is the regime rounds
12 to 14 measured (walks plus GPU rebuilds, lasting 50 to 200 instructions at best for us). This round adds no new
handle on it.

Limits of this verdict, stated plainly:
- Exhaustive reach is small: windows with 4 or more exclusive helpers timed out at 6 CPU-s (142 of 1,208 control
  windows), and whole puzzles are out of reach (the smallest has 18 helpers; the solver handles about 7 from 3
  starts). Nothing here proves a frontier program optimal as a whole.
- The window prototype has no successful positive control of its own (0 of 50). Its negative result on the frontier
  is therefore weak by itself; the kill rests on the supply and census numbers, with the walk as the control that
  shows the slack in older programs is real and reachable by other means.
- A CP-SAT model of "every value at most one instruction away from the current value set" (1,201 candidates, 92,761
  derivations for scored_0701) returned UNKNOWN after 280 s on an older program with 1 known slack (bound 8). Dropped.

Everything here was written under `research/round15/shapes/`. Nothing outside it was changed, nothing was submitted,
launched, posted or downloaded. CPU used: about 3.3 CPU-h.

## 1. Shape census of the frontier (`src/census.py`, output `census.json`)

All 877 non-small puzzles of store/best.json (124,325), value level, by class and program length. "live" = values
that are still read later, counted before each instruction. p = private intermediate (used once), h = shared
intermediate (used 2+ times), S = start value, T = target.

| | pure | rand <150 | rand 150-199 | rand 200+ |
|---|---:|---:|---:|---:|
| puzzles | 418 | 121 | 215 | 123 |
| instructions | 42,214 | 14,314 | 37,221 | 27,627 |
| target bits per instruction | 9.09 | 7.71 | 7.58 | 7.29 |
| mean live values | 22.5 | 26.1 | 33.4 | 37.0 |
| instructions executed with >= 47 live values | 0% | 1% | 13% | 24% |
| chain capacity log2(4(k-1)) per instruction | 6.17 | 6.38 | 6.79 | 6.99 |
| pair capacity log2(2k^2) per instruction | 9.55 | 9.95 | 10.73 | 11.09 |
| realised / pair capacity | 0.95 | 0.77 | 0.71 | 0.66 |
| op mix + / - / * / div (%) | 34.1 / 29.1 / 33.4 / 3.4 | 34.7 / 33.7 / 29.6 / 2.0 | 34.5 / 32.6 / 30.9 / 2.1 | 34.2 / 32.5 / 31.5 / 1.9 |
| values that are targets (%) | 29.7 | 22.1 | 17.3 | 13.5 |
| private intermediates, used once (%) | 24.5 | 30.2 | 36.2 | 42.2 |
| shared intermediates, used 2+ times (%) | 45.8 | 47.7 | 46.6 | 44.2 |
| both operands shared (h,h) (%) | 56.5 | 53.7 | 55.5 | 54.8 |
| one shared, one private (h,p) (%) | 19.2 | 21.6 | 25.1 | 28.1 |
| both private (p,p), a tree join (%) | 1.2 | 2.7 | 4.3 | 5.9 |
| a start value as operand (%) | 15.5 | 14.6 | 10.5 | 8.5 |
| a target as operand (%) | 8.1 | 7.6 | 4.7 | 2.6 |
| one operand is the previous instruction's private result (%) | 19.2 | 20.4 | 13.4 | 15.0 |
| result size: large (>80% of limit bits) / mid / small (<40%) | 9 / 56 / 35 | 31 / 43 / 26 | 35 / 36 / 29 | 34 / 35 / 31 |
| add or subtract of a much smaller value (correction) (%) | 32.2 | 25.2 | 25.9 | 24.9 |
| add or subtract of comparable values (%) | 31.0 | 43.2 | 41.1 | 41.8 |
| subtract of near-equal values with 8+ bits cancelled (%) | 0.1 | 0.1 | 0.1 | 0.1 |
| division: small result / mid / large (%) | 2.3 / 1.0 / 0.0 | 1.2 / 0.6 / 0.2 | 1.4 / 0.5 / 0.2 | 1.4 / 0.3 / 0.1 |
| final op of a target: + / - / * / div (% of targets) | 39 / 35 / 24 / 1 | 43 / 42 / 14 / 0.5 | 46 / 42 / 11 / 0.6 | 47 / 45 / 7 / 0 |

Readings:
- The step-by-step private chain (Horner style, one operand is the value just made) is only 13 to 20% of
  instructions. The dominant instruction, 54 to 56%, combines two shared values. The frontier is a dense DAG.
- Realised bits per instruction (7.3 to 7.7) exceed the one-free-operand capacity log2(4(k-1)) (6.4 to 7.0) in
  every random-like band, and the measured supply of a chain step (6.5 bits at k = 45, section 2). Per target the
  200+ band spends 1 + 3.1 private + 3.3 shared = 7.4 instructions for 54 bits; a private chain from a free
  45-value pool would need 7.8 for the chain alone and the pool would still have to be paid for. Against the
  two-free-operand capacity the frontier sits at 0.66 to 0.77; structured puzzles sit at 0.95 because their targets
  were generated from shared bases.
- The density falls with size (0.77 -> 0.71 -> 0.66) together with the share of private single-use values (30 -> 36
  -> 42%) and with the register wall (1 -> 13 -> 24% of instructions at 47+ live values). Larger random-like programs
  have relatively more private work per target (2.2 shared + 1.4 private values per target under 150; 3.3 + 3.1 at
  200+). That is where a better program would differ, and it is a sharing and register problem, not a shape.
- Operator mix is the same in all bands. Division sits almost only on small and mid values. On large values it is
  0.1 to 0.2% because `T = x / c` needs `x = T * c <= limit`, which for targets in the top decade allows c < 10 only.

### Frontier lengths are uniform across puzzles (inline script, numbers here)
For the 215 independent puzzles with 20+ targets, least squares on the store lengths gives
`len = 42.5 + 0.1403 * (sum of log2 target) - 1.24 * (number of starts) - 1.36 * (number of targets)`, residual sd
1.95 instructions (0.99% of the mean 198.1), 5th to 95th percentile -3.4 to +3.6. Marginal cost: 7.13 target bits per
instruction. No puzzle sits visibly above its peers, so there is no per-puzzle slack signal to aim a search at; #1's
6% is about 6 residual sd on every puzzle.

## 2. Bits per instruction by shape family

Measured, not modelled: `src/shapes.py` (24 random-like frontier programs of 150+, the full pool of values live at
60% of the program, mean k = 45.3, mean target range 52.0 bits) and `src/shapes3.py` (8 programs, a random 16 of the
live values, exhaustive to 3 instructions, mean range 53.3 bits). A value counts if it lies inside the puzzle's
target range and is distinct. log2 of that count is the number of target bits the shape can resolve.

Full pool, k = 45:

| shape | distinct in range | share | bits per instruction |
|---|---:|---:|---:|
| 1 instruction, any pair, all ops | 870 | 100% | 9.8 (pair capacity 12.0) |
| - a+b / a-b / a*b / a/b | 326 / 314 / 227 / 7.6 | 37 / 36 / 26 / 0.9% | |
| 2 instructions, all chains (a.b).c | 76,700 | 100% | 8.1 total; the second instruction adds log2(76,700/870) = 6.46 |
| - (a*b)+-c, c-(a*b) | 26,600 | 34.7% | |
| - (a+-b)*c | 21,300 | 27.8% | |
| - (a+-b)+-c | 49,500 (overlapping) | | |
| - (a*b)*c | 2,720 | 3.6% | |
| - any shape with a division | about 2,500 | 3.2% | |

16-value pool, exhaustive to depth 3:

| shape | distinct in range | log2 | marginal bits of the last instruction |
|---|---:|---:|---:|
| 1 op, all | 78 | 6.28 | 6.28 |
| 2 ops, all chains | 2,547 | 11.31 | 5.03 |
| 3 ops, all chains | 75,526 | 16.20 | 4.89 |
| 3 ops, chains without division | 73,155 | 16.16 | |
| 3 ops, Horner (alternating * and +-) | 34,750 | 15.08 | |
| 3 ops, sums and differences only | 7,283 | 12.83 | |
| 3 ops, chains with a division | 2,481 (2,371 not reachable without) | 11.28 | +0.05 over no division |
| 3 ops, multiply-then-divide chains | 592 | 9.21 | |
| 3 ops, tree (a.b).(c.d) | 37,462 (9,076 not reachable by a chain) | 15.19 | +0.17 over chains |
| 3 ops, tree joined by a division | 13 | 3.67 | |
| 3 ops, a*b - c*d | 1,688 | 10.72 | |
| 3 ops, a*b + c*d | 1,757 | 10.78 | |

Model that fits these numbers. From a pool of k live values:
- The first instruction of a derivation has two free operands: about log2(2k^2) minus 2 bits of loss to the value
  limit and to results outside the range (9.8 measured at k = 45, 6.3 at k = 16).
- Every later instruction of a private derivation has ONE free operand: log2(4k) minus about 1 bit (collisions, the
  limit, wrong magnitude): 6.5 measured at k = 45, 4.9 to 5.0 at k = 16. This holds for every chain shape. Horner
  chains are simply the largest sub-family (46% of chains), sums-only chains the weakest (10%).
- A tree join `(a.b).(c.d)` spends an instruction with NO free operand, so trees give the same count as chains
  (37k vs 75k at 3 ops; +12% new values). Sums or differences of two products are 2% of the supply.
- Division needs `c | x`. A chain step with division adds 3.1% to the supply (0.05 bits). Multiply-then-divide 0.8%.
- So with 48 registers no private shape adds more than about log2(4 * 47) - 1 = 6.6 bits per extra instruction,
  and a private chain for a 52-bit target from a 45-value pool needs (52 - 9.8) / 6.5 + 1 = 7.5 instructions, for a
  60-bit target 8.7, with the pool still to be paid for. The frontier spends 4.5 (under 150), 5.8 (150-199) and 7.4
  (200+) instructions per target IN TOTAL, shared values included.
- The only instructions that carry more are those whose result has several users, because its bits serve each of
  them. That is the frontier's shared layer (44 to 48% of values, 55% of instructions combine two of them). The
  upper limit of that regime is the pair capacity log2(2k^2) = 10 to 11 bits; the frontier is at 66 to 77% of it
  and #1, if all of its lead is here, at 70 to 82%.
- The value limit is 1x to 4x the largest target on all 459 random-like puzzles (173 / 159 / 127 puzzles at
  1x / 2x / 4x), and the largest value the frontier uses is within the same factor. No shape can work above the
  targets and come down.

Why local walks do not get more of it: adding sharing means replacing several private chains by chains that pass
through a common new value. For r targets that is a joint search over r coupled derivations. Section 3 measures the
part of this space that can be searched exhaustively (one coherent group of up to about 6 new helpers and up to 4
targets) and finds it empty on frontier programs and on older programs with known slack.

## 3. Operator uses that were checked and dropped
- Division near a target: needs c < limit / T, so c < 10 for most targets. 0.0 to 0.1% of target-producing
  instructions; nothing to add.
- Division on mid values: in proportion to supply (2 to 3%) already.
- Differences of near-equal large values (cancellation to make a small value): 0.1% of instructions. As a shape it
  spends two large values (many bits) to make a small one (few bits); the supply tables show sums-and-differences-only
  chains at 10% of the 3-instruction supply.
- Targets as operands: 2.6 to 7.6% of instructions. A finished target is one more pool value of large size; walkers
  already see it. On 200+ programs it would cost a register that 24% of instructions do not have.
- Small-multiple linear combinations of large values (lattice or continued-fraction constructions,
  `T1 = a*h + b, T2 = c*h + d`): any multiple of a value above limit/2 breaks the limit, and with mid-size h the atom
  count goes up (4 atoms of 20 bits + h of 40 bits + 4 joins for 2 targets = more instructions than two chains).
  Not prototyped: the count in section 2 (a join has no free operand) already rules it out.

## 4. True slack on small instances

### 4a. Exact solver (`src/exact.cpp`, binary `exact2`)
Set-level exact minimum program by iterative deepening. Any DAG, all four operators, value limit enforced, registers
ignored (irrelevant below 41 new values). Targets one instruction from the current set are added at once (exact
dominance), helpers are enumerated in canonical order, the last helper is found backward from the unmet targets.
Cost is exponential in the number of helpers s = L - (number of targets): about 26x per extra helper with 3 starts.
Checked: with and without the canonical-order pruning the same L values are unsat / sat on the test cases. (An
earlier build `exact` had a 64-value buffer; runs with larger pools were discarded, see `out/invalid_v1/`.)

Reach: s <= 7 new helpers from 3 starts (L = 9 with 2 targets in about 2 CPU-min, L = 10 in about 5), s <= 2 new
helpers from a pool of 30 to 80 values within 6 CPU-s (one fully enumerated helper plus the backward step; a third
helper multiplies the work by about 2 * pool^2). Whole random-like puzzles are far outside: the smallest,
scored_0701, has 8 targets and 18 helpers. The mini instances and the first three control programs ran on the first
build (pools under 64 values, where it is correct); everything else on `exact2`.

### 4b. Mini instances: exact optimum against the public walk (`src/mini.py`, `out/mini.jsonl`)
Starts of a tiny random-like puzzle plus j of its targets (random draw, seed 15). Upper bound: triwalk (2 x 8 s)
from the frontier program cut down to those targets. Then the exact solver, 300 CPU-s.

| puzzle | starts | targets | frontier cut | walk | exact | result |
|---|---:|---:|---:|---:|---:|---|
| scored_0137 | 3 | 2 | 18 | 10 | 10 | walk optimal |
| scored_0137 | 3 | 2 | 28 | 11 | >= 10 | open (gap <= 1) |
| scored_0914 | 4 | 2 | 15 | 9 | >= 9 | walk optimal |
| scored_0914 | 4 | 2 | 18 | 10 | >= 9 | open (gap <= 1) |
| scored_0877 | 4 | 2 | 29 | 11 | >= 9 | open (gap <= 2) |
| scored_0635 | 5 | 2 | 21 | 10 | >= 9 | open (gap <= 1) |
| scored_0701 | 7 | 2 | 17 | 9 | >= 8 | open (gap <= 1) |
| scored_0137 | 3 | 3 | 23 | 15 | >= 11 | open (gap <= 4) |
| scored_0914 | 4 | 3 | 27 | 15 | >= 10 | open (gap <= 5) |

- The exact solver never found a program shorter than the walk's. 2 of 9 are proven optimal, 4 are within 1.
  The two 3-target instances are simply beyond the solver (the bound is what 300 s could prove, not evidence of slack).
- Economy of scale is large: 2 targets of 20 bits from 3 or 4 starts cost 9 to 11 instructions (4.5 to 5.5 per
  target); the full puzzles run at 3.0 to 3.3 per target (scored_0137: 16 targets in 48). All of that comes from
  sharing, none from shape.
- The one proven optimum (scored_0137, starts 70, 246, 442; targets 102678, 475960; 10 instructions):
  `140=70+70, 2=140/70, 176=246-70, 248=246+2, 582=442+140, 690=442+248, 102432=582*176, 102678=246+102432,
  476100=690*690, 475960=476100-140`. Products of small sums plus a correction, one division by a start, one
  square. These are the shapes of the frontier census (section 1), nothing else.

### 4c. Do walks agree on the smallest real puzzles (`src/walkconv.py`, `out/walkconv.jsonl`)
triwalk with the bench arguments, 20 s, seeds 1 and 2, on the 10 smallest random-like puzzles, started from two
older snapshots (store_531da57 = 133,862 and store_1d32806 = 127,086, only where they differ from today) and from
today's program.

| puzzle | start 531 | ends | start 1d3 | ends | store today | from today (2 seeds) |
|---|---:|---|---:|---|---:|---|
| scored_0701 | 27 | 26 / 27 | | | 26 | 26 / 26 |
| scored_0635 | 34 | 33 / 32 | | | 32 | 32 / 32 |
| scored_0914 | 38 | 36 / 36 | | | 35 | 35 / 35 |
| scored_0773 | 42 | 41 / 42 | 40 | 40 / 40 | 38 | 38 / 38 |
| scored_0584 | 42 | 41 / 41 | | | 41 | 41 / 41 |
| scored_0121 | 46 | 44 / 45 | 43 | 43 / 43 | 42 | 42 / 42 |
| scored_0005 | 47 | 47 / 47 | | | 46 | 46 / 46 |
| scored_0292 | 52 | 50 / 51 | 48 | 48 / 48 | 46 | 46 / 46 |
| scored_0137 | 54 | 51 / 50 | | | 48 | 48 / 48 |
| scored_0877 | 53 | 50 / 50 | 50 | 50 / 50 | 49 | 49 / 49 |

- From the 531 snapshot (known slack 32): best of two 20 s runs recovers 18. From the 1d3 snapshot (slack 6): 0.
  From today's programs: 0 in 20 runs. No run ended below the store.
- So even at 26 to 54 instructions a short walk does not reach the frontier from a program a few instructions
  above it (3 of 10 reached it). The frontier on the tiny puzzles is the product of far more walking than this, and
  this test cannot say whether it is optimal. Nothing in this round can.

### 4d. Extrapolation to full-size programs
- Proven: optimality of 2-target programs of 9 to 10 instructions (2 cases), and non-improvability of every window
  with up to 3 exclusive helpers in 44 small programs (section 5). That is all an exhaustive method reaches. Cost
  grows about 26x per extra helper from 3 starts and about 3,000x per extra helper from a 40-value pool.
- Not proven and not provable here: optimality of any whole random-like program. The smallest has 18 helpers.
- What the small cases do show is the mechanism: optimal and frontier programs use the same shapes; the difference
  between a program and a shorter one is in which values are shared, and the exhaustive local search cannot see it
  even when 1 to 6 instructions are known to be there.
- For the 150+ programs the only quantitative hint of slack is the density trend of section 1: realised / pair
  capacity falls from 0.77 (under 150) to 0.71 and 0.66 as private single-use values rise from 30% to 42% and the
  register wall appears. If the two large bands ran at the density of the small band they would be 9% and 15%
  shorter (about 3,300 and 4,200 instructions). That is an upper-end reading, not a measurement: the ratio is not
  scale-free (larger targets need more build-up from 9-bit starts), and it does not come with a method. It is
  consistent with #1 being about 6% ahead on these puzzles and with round 14's view of where the lead sits.

## 5. Prototype: exhaustive shape-agnostic window rebuild (`src/winx.py`)
Since no single shape stood out, the prototype searches all of them at once. A window is a set R of outputs (every
single target, every pair of targets, and every group of up to 4 targets that share a helper; values lying between
two members and needed elsewhere are added as outputs) plus the helpers used only inside it. The window is removed
and the exact solver looks for ANY derivation of R from the remaining values with fewer instructions: any DAG, all
four operators, new helpers may feed several outputs. Then splice, dead-code removal, liveness register allocation
and `common.check`. 6 CPU-s per window, 60 to 75 s per program. Self-test (`src/selftest.py`): asked for a rebuild
at the CURRENT window size, the solver returns one in 60 of 60 windows that finish (11 time out), so "none" below
the current size is a real negative.

| run | programs | known slack below start | windows | proven non-improvable | timed out | shorter programs |
|---|---:|---:|---:|---:|---:|---:|
| control: store_43c95b1 (9 Dec), 9 small random-like programs | 9 | 13 | 513 | 437 | 76 | 0 |
| control: store_531da57 (older), 11 smallest random-like programs | 11 | 37 | 695 | 629 | 66 | 0 |
| frontier: current store, 24 smallest random-like programs (26 to 82 instructions) | 24 | 0 known | 1,459 | 1,302 | 157 | 0 |

- A window with e exclusive helpers is searched for a rebuild with at most e - 1 new helpers.
- By window size in the controls: 1 exclusive helper 479 windows, 2 helpers 358, 3 helpers 227, all proven
  non-improvable; 4 helpers 2 proven and 115 timed out; 5 and 6 helpers 27, all timed out.
- Coverage: the per-program time budget ended the scan before every window was tried on 11 of the 20 control
  programs and 7 of the 24 frontier programs (windows are tried smallest first, so the untried ones are the large
  ones that time out anyway).
- **The positive control fails: 0 of 50 known instructions recovered.** (A first pass with a narrower window
  definition gave the same 0 on the same 20 programs: `out/ctl_43c*`, `out/ctl_531*`.) The control that does work on
  these programs is the walk (section 4c: 18 of 32 in 40 CPU-s per puzzle).
- Reading: a program that is 1 to 6 instructions too long contains no window of up to 3 exclusive helpers that any
  derivation shape can shorten. This repeats round 13's hub-scan result (0 wins in 12 programs with 143 slack) with
  a search that has no shape restriction at all, so the earlier negative was not an artefact of the hub shape.
- Gains against the stored lengths: 0 on 24 programs (store total unchanged at 124,325). On the frontier programs
  the windows by size: 1 exclusive helper 667, 2 helpers 399, 3 helpers 235, 4 helpers 1, all proven non-improvable;
  157 windows with 4 to 6 helpers timed out.

## 6. If someone still wants to build something
Not recommended. For the record, the only direction the numbers leave open is "more sharing on 200+ programs under
the register wall", which is the register-aware joint walk the top teams are believed to run and which rounds 12 to
14 sized at a lasting 50 to 200 instructions at best. A kill test for any new joint-rebuild engine, taken from this
round: it must recover clearly more than the stock walk does on the 20 older small programs of section 5 (known slack
50; triwalk gets 18 of 32 on the 10 smallest in 40 CPU-s each) at equal CPU; the exhaustive window search
recovers 0.

## 7. Sources and licences
No download and no Kaggle API call in this round. Inputs: `store/best.json` (public programs merged under their
open licences, see THIRD_PARTY.md), the older store snapshots in `research/round14/frontier/data/`, and the bench
binary `research/round14/frontier/bench/bin/triwalk` (goodpjw2008 triwalk, Apache 2.0, our patched copy of
`kaggle/engines/tri/triwalk.cpp`). `exact.cpp`, `winx.py`, `census.py`, `shapes.py`, `shapes3.py`, `mini.py`,
`walkconv.py`, `n1sat.py` are new code written here (the two I/O helpers in `elfio.py` follow round 14's `bench.py`).

## 8. Files
- `src/census.py`, `census.json` - section 1.
- `src/shapes.py`, `src/shapes3.py` - section 2.
- `src/exact.cpp` (first build, 64-value limit), `src/exact2.cpp` (used for all window results) - exact solver.
- `src/mini.py`, `src/elfio.py`, `out/mini.jsonl` - section 4b. `src/walkconv.py`, `out/walkconv.jsonl` - 4c.
- `src/winx.py`, `src/selftest.py`, `out/ctl2_*.jsonl` (controls), `out/cur_small.jsonl` (frontier),
  `out/*.windows.jsonl` (one line per window), `out/ctl_*` (first pass) - section 5. `out/invalid_v1/` - discarded.
- `src/n1sat.py`, `out/n1_ctl*.jsonl` - the dropped CP-SAT model. `src/summarize.py` - prints the tables.
- Binaries `exact`, `exact2` (g++ -O2 -march=native).
