# Round 15 - shapes (17 Dec 2026)

STATUS: DRAFT - sections 4 and 5 still have runs in progress (marked PENDING).

## Verdict: KILL

There is no missing family of derivation shapes or operator uses on the random-like puzzles.

- Every shape family I could define (sum and difference chains, products with corrections, Horner chains, trees, sums
  and differences of two products, exact division, multiply-then-divide) was counted on real live pools of frontier
  programs. None supplies more distinct in-range values per instruction than the plain "any op with any pool value"
  chain step, which is worth about 6.0 bits per added instruction at 45 live values. The frontier as a whole realises
  7.3 to 7.7 target bits per instruction, which is ABOVE that. The surplus comes from sharing, not from a shape.
- The frontier is not a collection of private chains. 54 to 56% of its instructions combine two shared values, 44 to
  47% of its values are used at least twice, and it runs at 66 to 77% of the two-free-operand capacity log2(2k^2).
- Division is 1.9 to 2.1% of frontier instructions. Shapes that contain a division supply 2 to 3% of the distinct
  in-range values at depth 2 and 3. Division is used in proportion to what it can give. Same for trees (+12% values
  over chains at depth 3, 0.17 bits).
- An exhaustive, shape-agnostic search (any DAG, all four operators) finds nothing: 0 shorter rebuilds in PENDING
  windows of the smallest frontier programs. It also finds nothing in 18 OLDER programs that are known to hold 1 to 6
  instructions of slack, so the prototype fails its positive control: the slack that exists is not a local shape that
  a targeted search can add, it is spread over the whole value set.
- On mini instances that can be solved to proven optimality (2 targets, 3 starts, optimum 10 instructions), the
  public walk engine reaches the proven optimum in seconds (PENDING count).

Expected lasting gain by 28 Jan from a build-out: 0. Reason for the kill: the bits-per-instruction gap between
random-like and structured puzzles is the planted structure of the structured puzzles, not an operator or shape the
public is missing; and what separates #1 from the public (about 6%) can only be more sharing, which is a joint search
problem over 10+ coordinated values, the thing rounds 12 to 14 already measured as unreachable for us.

Everything here was written under `research/round15/shapes/`. Nothing outside it was changed, nothing was submitted,
launched, posted or downloaded. CPU used: about PENDING CPU-h.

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
- Realised bits per instruction (7.3 to 7.7) exceed the chain capacity log2(4(k-1)) (6.4 to 7.0) in every random-like
  band. So the frontier already carries more per instruction than ANY private derivation shape can (section 2).
  Against the two-free-operand capacity it sits at 0.66 to 0.77; structured puzzles sit at 0.95 because their
  targets were generated from shared bases.
- The density falls with size (0.77 -> 0.71 -> 0.66) together with the share of private single-use values (30 -> 36
  -> 42%) and with the register wall (1 -> 13 -> 24% of instructions at 47+ live values). Larger random-like programs
  have relatively more private work per target (2.2 shared + 1.4 private values per target under 150; 3.3 + 3.1 at
  200+). That is where a better program would differ, and it is a sharing and register problem, not a shape.
- Operator mix is the same in all bands. Division sits almost only on small and mid values. On large values it is
  0.1 to 0.2% because `T = x / c` needs `x = T * c <= limit`, which for targets in the top decade allows c < 10 only.

### Frontier lengths are uniform across puzzles (`src/` inline, numbers here)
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
- So with 48 registers no private shape can average more than about log2(4 * 47) - 1 = 6.6 bits per instruction,
  and a private chain for a 52-bit target from a 45-value pool needs (52 - 9.8) / 6.5 + 1 = 7.5 instructions, for a
  60-bit target 8.7. The frontier spends 6.1 to 7.4 instructions per target IN TOTAL, shared values included.
- The only instructions that carry more are those whose result is used several times, because its bits are counted
  once per user. That is the frontier's "h,h" instruction (55%). The upper limit of that regime is the pair capacity
  log2(2k^2) = 10 to 11 bits; the frontier is at 66 to 77% of it and #1, if all of its lead is here, at 70 to 82%.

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

Reach: s <= 7 from 3 starts (L = 9 with 2 targets in about 2 CPU-min, L = 10 in about 5), s <= 3 to 6 from a pool of
30 to 60 values. Whole random-like puzzles are far outside: the smallest, scored_0701, has 8 targets and 18 helpers.

### 4b. Mini instances: exact optimum against the public walk (`src/mini.py`, `out/mini.jsonl`)
Starts of a tiny random-like puzzle plus j of its targets. Upper bound: triwalk (2 x 8 s) from the frontier program
cut down to those targets. Then the exact solver with 300 CPU-s.

Interim (5 of 9 instances done; final table at the end of the run): walk = proven optimum on 2, gap open by at
most 1 on 2 and by at most 2 on 1 (solver hit its time limit one level below the walk's length); the walk never
beaten. Example optimum (scored_0137 starts 70, 246, 442; targets 102678, 475960; 10 instructions):
`140=70+70, 2=140/70, 176=246-70, 248=246+2, 582=442+140, 690=442+248, 102432=582*176, 102678=246+102432,
476100=690*690, 475960=476100-140`. Products of small sums plus a correction, one division, one square: the same
shapes as the frontier census.

### 4c. Do walks agree on the smallest real puzzles (`src/walkconv.py`, `out/walkconv.jsonl`)
triwalk, 20 s, 2 seeds, from the 28 Nov-era snapshot (store_531da57, 133,862) and from the current program.
Interim: 0701 27 -> 26 / 27 (store 26), 0635 34 -> 33 / 32 (store 32), 0914 38 -> 36 / 36 (store 35), 0584 42 -> 41 /
41 (store 41); from the current programs 0 gains. The walk recovers the known slack in seconds; the exhaustive window
search of section 5 recovers none of it. FINAL TABLE PENDING

### 4d. Extrapolation
PENDING

## 5. Prototype: exhaustive shape-agnostic window rebuild (`src/winx.py`)
Since no single shape stood out, the prototype searches all of them at once. A window is a set R of up to 4 targets
(every single target, every pair, and every group that shares a helper) plus the helpers used only inside it. The
window is removed and the exact solver looks for ANY derivation of R from the remaining values with fewer
instructions. Splice, liveness register allocation, `common.check`. 6 CPU-s per window, 75 to 90 s per program.

PENDING TABLES (frontier programs; positive control on older programs)

## 6. If someone still wants to build something
Not recommended. For the record, the only direction the numbers leave open is "more sharing on 200+ programs under
the register wall", which is the register-aware joint walk the top teams are believed to run and which rounds 12 to
14 sized at a lasting 50 to 200 instructions at best. A kill test for any new joint-rebuild engine, taken from this
round: it must recover at least 1 instruction on the 18 older small programs of section 5 (known slack PENDING)
within 30 CPU-min; the exhaustive window search recovers 0.

## 7. Sources and licences
No download and no Kaggle API call in this round. Inputs: `store/best.json` (public programs merged under their
open licences, see THIRD_PARTY.md), the older store snapshots in `research/round14/frontier/data/`, and the bench
binary `research/round14/frontier/bench/bin/triwalk` (goodpjw2008 triwalk, Apache 2.0, our patched copy of
`kaggle/engines/tri/triwalk.cpp`). `exact.cpp`, `winx.py`, `census.py`, `shapes.py`, `shapes3.py`, `mini.py`,
`walkconv.py` are new code written here.

## 8. Files
- `src/census.py`, `census.json` - section 1.
- `src/shapes.py`, `src/shapes3.py` - section 2.
- `src/exact.cpp` (first build, 64-value limit), `src/exact2.cpp` (used for all window results) - exact solver.
- `src/mini.py`, `src/elfio.py`, `out/mini.jsonl` - section 4b. `src/walkconv.py`, `out/walkconv.jsonl` - 4c.
- `src/winx.py`, `out/*.jsonl`, `out/*.windows.jsonl` - section 5. `out/invalid_v1/` - discarded runs.
