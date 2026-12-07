# Round 9 - what massively parallel hardware could add (7 Dec)

Scope: GPU (1 P100 or 2 T4, 4 vCPUs) or the 224-thread TPU host. Three questions from the brief, each answered with a
measurement where one fitted in 10 single-core minutes. Nothing here touched `kaggle/`, the store was only read.

Files: `joint.cpp` (exhaustive joint-replacement probe), `mkin.py` (value set of a stored or lineage program),
`mkctrl.py` (planted positive controls), `layer.py` (layer counting), `frontier_runs.log`, `ladder_0010.log`.
Build and run: `g++ -O2 -march=native -w -o joint joint.cpp; python3 mkin.py scored_0010; ./joint < in_scored_0010.txt`.

## 0. Verdict

- No parallel idea examined here has evidence for the ~1,450 we need. The honest ranking is: (1) use the 224 threads
  for a racing lineage factory plus replica exchange (a few hundred, maybe ~1,000, by the deadline, unproven);
  (2) exhaustive joint moves at depth 3 on GPU or TPU (35-350 once, weak); (3) layer redesign and small-puzzle
  enumeration (about 0).
- Q1 (joint replacement of 2 existing values) is measured empty on the frontier: 0 wins on 3 puzzles, with a passing
  positive control. Triwalk already covers this neighbourhood.
- Q2 (designed layer): counting says a fixed layer cannot make random targets 1-2 instruction combinations; the
  frontier is not a layer-plus-private-cone design at all (exclusive cone 0.8-2.5 values per target).
- A Kaggle GPU session is the wrong machine for us: every method below that pays is branchy integer hashing, where the
  224-thread host is worth roughly 5-10 GPU sessions and needs no extra approval.

## 1. Q1 - joint replacement of k >= 2 existing values

### Model
Triwalk's state: a set V of values, triples a+b=c and a*b=c, valid iff the closure of the starts is V, cost |V \ starts|.
- Demand side: f(S) = number of values that can be dropped when every x in S gets a new derivation for free (greedy
  cascade). Measured for all single values and all pairs.
- Supply side: all rebuilds of x with <= 2 new values over the remaining pool K (one value of S1(K); chain w -> y -> x;
  tree x = w1 op w2), then every second value x2 that becomes derivable through those new values with 0 or 1 more
  (shared hub w, y1, y2). Also pairs with independent rebuilds when the pair frees more than the two singles.
- Win: fewer new values than f(S), verified by a from-scratch closure of the final set. Registers are not checked, so
  the counts are upper bounds.

### Result (single core, nice 15)

| value set | cost | singles: wins / neutral | pairs with demand synergy | pair wins (independent) | hub wins | hub neutral (verified) | time |
|---|---|---|---|---|---|---|---|
| scored_0010 frontier (independent, 40 bit) | 170 | 0 / 87 | 619 of 14,365 | 0 | 0 | 32 | 83 s |
| scored_0879 frontier (multiplicative, 39 bit) | 96 | 0 / 59 | 249 of 4,560 | 0 | 0 | 4 | 21 s |
| scored_0001 frontier (independent, 50 bit) | 216 | 0 / 112 | 1,270 of 23,220 | 0 | 0 | 24 | 222 s |
| scored_0010 lineage, 10 above the frontier | 180 | 0 / 84 | 270 of 16,110 | 0 | 0 | 7 (not verified) | 197 s |
| planted hub control (`mkctrl.py hub 1`) | 6 | 0 / 4 | - | 1 | 1 (6 -> 5) | - | 0.1 s |
| planted single control (`mkctrl.py single 1`) | 4 | 1 / 1 | - | 0 | 0 | - | 0.1 s |

- Positive control: passes. The planted instance (each target alone is neutral, the pair is one cheaper through a shared
  hub) is found; the planted 3-chain is found as a single win.
- The control is synthetic. A 6% worse triwalk-polished lineage also shows 0 wins, so this tool does not separate basins;
  it only certifies the local neighbourhood. That is the round-5 SX lesson again: local optimality is not global slack.
- Why nothing is there: frontier value sets are almost trees of derivations (177 triples for 170 values on 0010) and
  almost nothing is private. f(x) is 0 for 43% of values, 1 for 42%, at most 4. A value freed alone releases 0.7
  values on average, so there is no room for a replacement to be cheaper.
- Ladder on 0010 (distinct hub sets by new values minus f12): +2: 48,599; +1: 1,177; 0: 32; -1: 0. Each step down costs
  a factor of about 40, so the expected number of wins at this depth before any harvesting is about 0.8 per puzzle, and
  triwalk has taken them. On 0879: 17,106 / 574 / 3 / 0, expectation about 0.05.

### k = 3 and deeper
- Cost: one more orphan or one more new value multiplies the enumeration by about 300 (the 1,200 one-op results per new
  value, less filtering). k = 3 is then 7-17 CPU-h per large puzzle, about 8,000 CPU-h for the ~700 large puzzles
  (two TPU weeks), or about 2 minutes per puzzle on a T4 if written as sort-and-join over ~1e11 keys.
- Yield: the ladder says roughly one win per large puzzle exists per depth level before harvesting. Triwalk reaches
  depth 3 only by three coordinated plateau steps inside cap 2, so some fraction is unharvested. With 10-50% left:
  0.05-0.5 per large puzzle, 35-350 in total, once.
- That is 0.004-0.04 per CPU-h on the TPU host, below the annealing arms (0.1-0.8). On a GPU it is the only item here
  that fits the hardware.
- Positive control: plant a 3-orphan hub with `mkctrl.py`-style instances, and re-find known gains by running on the
  store of 28 Nov for puzzles that improved since.
- Kill criterion: fewer than 3 verified, register-feasible wins on the first 30 large puzzles.

## 2. Q2 - redesigning the 20-bit layer

Counting on all stored independent puzzles with >= 20 targets (`layer.py`):

| bits | puzzles | ops per target | mid values | big non-target | exclusive cone per target (with the target) | direct uses of a mid value | targets reached by a mid value | bits per op |
|---|---|---|---|---|---|---|---|---|
| 40 | 81 | 5.38 | 58 | 59 | 1.78 | 2.47 | 11.2 | 6.77 |
| 50 | 74 | 6.81 | 97 | 54 | 2.65 | 2.17 | 7.0 | 6.81 |
| 60 | 60 | 8.17 | 118 | 55 | 3.45 | 1.88 | 4.9 | 6.91 |

- The frontier achieves 0.5 targets per mid value at 40 bits (30 targets, 58 mid values), 0.3 at 50, 0.25 at 60.
- What a designed layer could achieve for uniform random targets:
  - T = a*b exactly or T = a*b + c with all three in a layer of n values: n^3/2 combinations against 2^40 values.
    At n = 58 that is 1e-7 per target. It needs n of about 13,000 to expect one hit per target.
  - The nearest product of two of 58 layer values is about 2^28 away from a random 40-bit target, so every target
    still needs a private 20-bit multiplier and a private 20-28 bit remainder. Both in S1(layer) at once: about 1e-4
    per choice of a, about 0.02 per target over all choices.
  - Layer plus private cones therefore costs about 6 per target before paying for the layer. The frontier pays 5.38
    all-in.
- So the frontier is already better than any layer design. Its efficiency comes from entanglement: each target's
  private multiplier and remainder are somebody else's layer values (reach 11 targets, 2.5 direct uses).
- Exhaustive scoring of every possible mid value a (2^20-2^24 candidates, cost tables for q = T div a and r = T mod a)
  is cheap even on one core, but it only reproduces the 5-per-target marginal cost that the frontier already beats
  (marginal exclusive cost 0.8-2.5).
- Information view: 6.8-6.9 bits per op against a tree rate of about 7.6 over 48 registers; the remaining gap is 6-11%
  of the independent score (about 2,600-4,800), and it can only be reached by co-adapting everything, which is what
  annealing does. Massive search over layer designs is the same thing as fresh lineages (round 7: +3-16%).
- Verdict: dead as a separate method. No experiment beyond the counting is proposed.

## 3. Q3 - other uses of parallel hardware

### 3a. Racing lineage factory on 224 threads (recommended first)
- Idea: the score moves with new program sources, and a lineage's final cost is known early (round 7: 0879 went
  137 -> 104 in 5 min -> 102 in 10 min, then flat for 25 min). So race many short lineages per puzzle and stop the
  losers early, instead of polishing few for 35 min.
- Algorithm: per puzzle, N fresh builds with different constructors and seeds; triwalk in 60 s rungs; after each rung
  keep the best third (successive halving); survivors get annealing. The frontier program is one more entrant.
- Hardware: 224 threads = about 1,300 ten-minute lineages per hour without culling, 3-5 times more with it.
- Gain: unknown until the spread of final costs is measured. Only two data points per puzzle exist (0001: 216 frontier,
  lineages 223 and 227; 0010: 170 and 180). If the frontier sits 2 standard deviations below the fresh mean, 2% of
  lineages tie or beat it and a TPU hour yields tens of instructions; at 4 standard deviations it yields nothing.
- Positive control: the factory must reproduce the frontier length on puzzles where public fresh builds are known to
  reach it (small shared and multiplicative puzzles).
- Kill criterion: on 3 puzzles x 40 lineages x 10 min (20 CPU-h), no lineage within 1% of the frontier, or the rank
  correlation between cost at 2 min and at 10 min below 0.5.

### 3b. Replica exchange for value-set annealing
- Idea: triwalk anneals inside best + cap with cap 2. Local search cannot re-base (learning 4), and the only arms that
  paid were the annealing ones (0.31-0.83 merged per CPU-h against 0-0.25). Replica exchange lets one copy wander at
  +8 to +12 while another stays at +0, and passes states down the ladder.
- Algorithm: 8-16 triwalk processes per puzzle with caps 0, 1, 2, 4, 6, 8, 12 and rising T; every 30-60 s the driver
  moves a state to the next lower cap when it fits. Needs one patch: write the current value set on exit, not only
  strictly shorter or equal-length programs.
- Hardware: 14-28 puzzles at a time on 224 threads; pure CPU.
- Gain: literature-typical 2-5 times over independent restarts on rugged landscapes; here unmeasured. At the measured
  0.1-0.3 net per CPU-h and about 4,500 CPU-h per TPU week, 450-1,350 raw per week before overlap with public gains,
  if sessions are relaunched every 2 h. Realistic net by the deadline: a few hundred to about 1,000.
- Positive control: start from the 28 Nov store on 20 puzzles that have since improved; replica exchange must reach the
  current length faster than the same CPU-h of independent annealing.
- Kill criterion: no advantage over independent tw_anneal at equal CPU-h on that set (one 2 h TPU session).

### 3c. Joint probe as a certifier and plateau generator
- `joint` runs 20-220 s per puzzle on one core: the whole store in about 30 CPU-h, one TPU session of 10 min.
- Use: after every merge, certify that no single, pair or hub win exists (register check to add), and emit the verified
  equal-cost hub variants (32 on 0010) as changed starting points. goodpjw measured 9 times the yield on freshly
  changed programs; our equal-length walk arm gave 0, so expect little.
- Kill criterion: 0 wins over the whole store and no yield difference for the variants in one session.

### 3d. Exhaustive enumeration for small puzzles
- Puzzles with targets under 30 bits hold about 3,500 instructions (tiny 57). Programs have 10-40 instructions, far
  beyond enumeration; value-universe bitmaps (limit up to 2^30 fits a GPU) give exact S1-S3 tables but the same hub
  counting as section 1 applies. Expected under 35. Not proposed.

### 3e. GPU for annealing itself
- Thousands of chains on a GPU would need triwalk rewritten without hash tables and queues. A P100 is then worth
  perhaps 20-50 cores, the TPU host 224, and GPU use needs asking. Not proposed.

## 4. First steps

1. Local, 2 cores, about 10 h, no approval needed: 3 puzzles (0010, 0001, one mixed) x 40 fresh lineages x 10 min with
   cost logged every 60 s. Output: spread of final cost against the frontier and early-to-final rank correlation. This
   decides 3a.
2. Patch triwalk to dump its current value set (10 lines), write the replica-exchange driver, and run the positive
   control of 3b in the next TPU session.
3. Add the register check to `joint` and run it over the store in the same session (3c); extend to k = 3 only if it
   finds wins.
