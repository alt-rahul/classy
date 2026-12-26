# Round 19 - multi: joint re-synthesis of the shared layer

Agent: multi. Work dir `research/round19/multi/` only. No git writes, no submissions, 0 Kaggle API calls, no
downloads. `ortools` 9.x (Apache 2.0) was installed from PyPI into the session scratch directory for CP-SAT.
Local compute: 1 process, nice 10, about 1.8 CPU-h (the container ran at load 4-5, so wall time was longer).

## 0. Verdict

**FAIL. The prototype found 0 instructions on 0 of 5 kill-test puzzles (the public found 17 on them). Its positive
control passed (5 of 6 planted two-user hubs recovered under the same settings), so the zero is a measurement, not a broken engine.**

- What was tested: an exact joint move. For every value of a record, all alternative derivations with up to 2 new
  values; then CP-SAT chooses, for 20 neighbouring values at a time, the cheapest consistent set of derivations
  (any number of values may switch together and share new values). This is the joint version of the public walk's
  1-2 deep recipe change, and it covers the "new shared hub for 2+ values" move exactly.
- Why it fails, in numbers: the records before the release had no joint improvement inside that radius. The
  public's own gain on these five puzzles replaced 25 to 106 shared values per puzzle, and only 5 to 28 of them
  are within one operation of the old program. The improvement is not near the old record in any exact sense that
  a search of this radius can reach; it is 20-40 equal-length steps away (moves' finding), and my joint move does
  not shorten that distance.
- A counting argument (section 4) says the same for deeper joint moves: the expected number of two-value joint
  gains per program is about (equal-cost alternatives per value)^2 x pairs / (number of cost-1 values), and this
  does not grow with depth. With measured sizes that is 0.01 to 1 per program per pass, central 0.1. The leaders'
  6 to 13 per puzzle cannot be a one-shot joint re-synthesis of the public records. It has to be a process that
  keeps making new equal-cost variants (a walk) at 50 to 100 times the public rate, or a different basin.
- No implementation spec for a joint engine: I do not have a design that passes. Section 5 gives the one add-on
  that is cheap enough to try inside the mitm agent's engine (an all-solutions join), with an honest yield range.
- No program shorter than the store was found; `finds/` is empty.

## 1. Kill test (written 25 Dec 23:52 UTC, before any run)

- Puzzles (fixed before the run): scored_0857 (193 -> 190), scored_0204 (191 -> 188), scored_0494 (199 -> 195),
  scored_0594 (200 -> 197), all in store commit f60f6aa (22 Dec 19:21 UTC, the azusa batch as relayed by
  ishankarnick), and scored_0117 (181 -> 177, commit d989f88, 23 Dec 18:18 UTC). These are the five latest
  random-like records of 151+ that fell by 3 or more in one store step. Public drop in total: 17.
- Start: the store record just before that commit (`old` in `research/round19/moves/runs/events.jsonl`).
- Engine: the prototype below (JLN), one process, at most 20 CPU-min per puzzle.
- Pass: a program verified by `validate.run` (the function behind `common.check`) that is at least 2 shorter than
  the start on at least 2 of the 5 puzzles. Close: at least 1 shorter on at least 2 of 5. Anything else: fail.
- Positive control (so that a fail means something): planted joint moves (section 3). The engine must recover
  most of them; if it recovers under half, a fail of the kill test says nothing.

## 2. The shared layer of our 151+ random-like records

`scripts/char.py` on `store/best.json` of 25 Dec 23:40 UTC; output `data/char.json`. Class: 151+ instructions and
5+ instructions per target: 329 puzzles, 63,163 instructions, 9,908 targets. "Shared" = a value that 2 or more
targets depend on; "private" = a value only one target depends on (the target itself included).

| band | puzzles | mean length | targets | starts | shared values | private values | private per target | mean target bits | median bits of shared values | DAG depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 151-200 | 220 | 174.8 | 29.9 | 3.5 | 113.6 | 61.2 | 2.05 | 45.1 | 23.5 | 27 |
| 201+ | 109 | 226.8 | 30.5 | 3.5 | 140.0 | 86.7 | 2.84 | 54.9 | 24.6 | 24 |

- **63.7% of all instructions (40,252) are shared values; 36.3% (22,910) are private chains.** There is 1 wasted
  instruction in the whole class.
- The shared layer is not a flat basis. 2,092 shared values are targets themselves (21% of all targets feed other
  targets), and the DAG is 24-27 levels deep.
- Bit sizes of shared values: under 10 bits 9%, 10-19 28%, 20-29 25%, 30-39 19%, 40-49 11%, 50+ 7%. So it is a
  continuum from small constants to target-sized values, with the bulk at 10-40 bits.
- How many targets depend on a shared value: 2: 20%, 3: 12%, 4-9: 29%, 10 to half of all targets: 10%, more than
  half: 29%. So about a third is a common base that nearly every target uses, and about a third is shared by
  only 2-3 targets.
- Direct users of a shared value: 1: 26%, 2: 36%, 3: 17%, 4+: 21%.
- Operations: shared + 34%, - 32%, * 31%, / 2.7%; private + 35%, - 34%, * 31%, / 0.6%. 87% of shared values
  combine two shared values, 11% a start and a shared value.
- Private chain per target: 1: 23%, 2: 24%, 3: 19%, 4: 16%, 5: 11%, 6: 6%, 7: 2%. Two thirds of the targets
  have at most 3 private instructions: these targets are already "one or two steps on top of the shared layer".

Our store against the public frontier: the store is the public frontier (merged hourly), so there is nothing to
compare at one date. The useful comparison is before and after a public drop (`scripts/prepost.py`):

| puzzle | length | shared | private | old shared values kept | new shared values that were not in the old program | of those, one operation from the old pool | median bits of the new shared values |
|---|---|---|---|---:|---:|---:|---:|
| scored_0857 | 193 -> 190 | 112 -> 124 | 81 -> 66 | 94 | 25 | 13 | 45 |
| scored_0204 | 191 -> 188 | 121 -> 122 | 70 -> 66 | 70 | 46 | 28 | 38 |
| scored_0494 | 199 -> 195 | 104 -> 131 | 95 -> 64 | 61 | 45 | 24 | 27 |
| scored_0594 | 200 -> 197 | 108 -> 123 | 92 -> 74 | 65 | 55 | 25 | 38 |
| scored_0117 | 181 -> 177 | 117 -> 118 | 64 -> 59 | 12 | 106 | 5 | 19 |

Every drop grows the shared layer (+1 to +27 values) and shrinks the private part (-4 to -31): the gain is "more
sharing", as the leaders' notes inferred. But the new shared values are mostly large (27-45 bits) and half of them
are 2 or more operations away from anything in the old program. scored_0117 is a different lineage altogether.

## 3. The prototype (JLN: joint lateral-neighbourhood re-synthesis)

Files: `scripts/jln.py` (universe, model, sweep), `scripts/kill2.py` (kill-test driver), `scripts/plant.py`
(positive control), `scripts/alts.py`, `scripts/exp1.py` (solver timing). Python + numpy + CP-SAT, 1 thread.

Formulation.
- Pool P = starting values + all values of the record (181-200 here). L1 = all results of one operation on two
  pool values (about 45,000 distinct new values).
- Universe = for every current value t, every recipe t = x op y of these kinds: both operands in P (0 new
  values); one operand in P and one in L1 (1 new value); both in L1, or one in P and one new value w that is
  itself (L1 op P) (2 new values). The last two kinds are kept only when a new value in them also has a 1-new-value
  use, and are capped at 150 + 150 per value, ranked by how many other values could use the same new value.
  Recipes that only exist because t itself is in the pool (t = (t + z) - z) are removed.
  Size: 6,354 to 7,868 nodes and 32,200 to 38,431 recipes per puzzle; 95 CPU-s to enumerate in numpy.
- Model: one Boolean per node (built or not), one per recipe, an integer level per node for acyclicity; every
  built node needs one chosen recipe whose operands are built and lie on lower levels; all targets are built;
  minimise the number of built nodes. Registers are not in the model (the program is scheduled and checked after).
- The whole-program model does not solve on one thread (lower bound 77 against 193 after 120 s; the level
  variables make the relaxation weak). So the engine is a large-neighbourhood search with an exact inner step:
  free 20 values around a centre (operands and users, breadth first), fix all other values to their recipe, solve
  for 5 s, for every second value as centre (91-100 neighbourhoods per puzzle). 15 to 53 of them were proved
  optimal in 5 s; the rest returned the best solution found (so not a proof; the control measures what that costs).
- Coverage: any joint change of up to 20 neighbouring values in which each changed value gets a derivation with
  at most 2 new values, with any sharing of new values between them. It contains the "shared-hub rebuild" of round
  12 as a special case and removes that test's limits (any number of users, any mix with 0-new-value recipes,
  chains of dependent switches).

How many alternatives a value has (scored_0857 before the release, acyclic ones only, `scripts/alts.py`):

| bits | values | targets | alternative recipes with 0 / 1 / 2 new values | values that have one with 0 / 1 / 2 new | values with none |
|---|---:|---:|---|---|---:|
| 0-9 | 16 | 0 | 4 / 441 / 1,071 | 3 / 16 / 16 | 0 |
| 10-19 | 35 | 0 | 0 / 431 / 1,589 | 0 / 35 / 35 | 0 |
| 20-29 | 29 | 1 | 0 / 209 / 856 | 0 / 29 / 29 | 0 |
| 30-39 | 38 | 4 | 0 / 213 / 948 | 0 / 34 / 36 | 2 |
| 40-49 | 28 | 6 | 0 / 138 / 634 | 0 / 26 / 26 | 2 |
| 50-59 | 47 | 20 | 0 / 145 / 579 | 0 / 33 / 37 | 7 |

Alternatives are plentiful (1,577 with one new value), and 867 of the 880 new values involved could serve 2 or more
different current values. But almost all of them are re-associations of the existing derivation
(t = (m + c1) + c2 instead of m + (c1 + c2)), and nearly all cost one instruction more than they free.

### Positive control: planted joint moves (`data/plant_control.json`)

From the scored_0857 start (193), delete a non-target value q that has exactly 2 users and re-derive each user
through its own new value: a valid program of 194 in which q no longer exists. Getting back to 193 needs both
users to switch to the hub q in the same move; each switch alone is equal-length. The same sweep as the kill test
(same K, time limit and centres, random centre order, stop at the first gain) is run on the planted program.

| plant | bits of the hub q | planted length | found | neighbourhoods tried until the gain | CPU-s (enumeration + sweep) |
|---|---:|---:|---|---:|---:|
| 1 | 60 | 194 | 193, through q | 9 | 131 |
| 2 | 8 | 194 | **missed** (97 neighbourhoods, 52 not proved) | 97 | 546 |
| 3 | 26 | 194 | 193, through q | 31 | 264 |
| 4 | 46 | 194 | 193, through q | 18 | 206 |
| 5 | 33 | 194 | 193, through q | 15 | 238 |
| 6 | 24 | 194 | 193, through q | 2 | 140 |

**5 of 6 (83%) recovered**, each by re-creating exactly the planted hub. The miss is the 8-bit hub: small values
have the most alternatives, so their neighbourhoods are the ones the 5 s limit does not finish. The control is a
two-user hub of cost 1 on one puzzle; it shows the machinery works at the radius it claims, not more.

### Kill test result (`runs/kill.json`, `runs/kill.log`)

| puzzle | start | public | JLN | neighbourhoods | proved optimal in 5 s | with an equal-length alternative | with a gain | CPU-s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| scored_0857 | 193 | 190 | 193 | 97 | 39 | 21 | 0 | 548 |
| scored_0204 | 191 | 188 | 191 | 96 | 23 | 39 | 0 | 733 |
| scored_0494 | 199 | 195 | 199 | 100 | 53 | 45 | 0 | 764 |
| scored_0594 | 200 | 197 | 200 | 99 | 33 | 48 | 0 | 704 |
| scored_0117 | 181 | 177 | 181 | 91 | 15 | 25 | 0 | 597 |

**0 of 17 instructions, 0 of 5 puzzles. Fail (not close).** 178 of 483 neighbourhoods have an equal-length
alternative, so the engine moves; it finds no joint combination of them that is shorter.

Limits of the test, stated plainly: 5 puzzles, one engine, radius 2 new values per changed value, 20 values per
neighbourhood, 66% of the neighbourhoods not proved optimal. The control says the sweep still finds
5 of 6 of planted two-user hubs under exactly these settings.

## 4. Why, and what would have to be true for a joint method to work

1. **The expensive values have no cheap alternatives, the cheap values have many, and neither helps.** Values
   under 30 bits can be made in hundreds of ways with 1-2 new values, but they cost 1 instruction whichever way,
   and the record already picks the ones that are reused. Values of 40+ bits have alternatives only by
   re-association. A different decomposition of a 45-60 bit value needs 5-7 new instructions (moves: depth 5-7
   in 71% of the observed rebuilds; mitm's exact engine: 0 strict gains in 388 depth-5 queries on plateau
   variants). A joint method at radius 2 cannot see them; a joint method at radius 5-7 is the mitm engine plus a
   join (section 5).
2. **Counting: sharing does not create coincidences, it needs them.** A joint gain on two values t1, t2 needs a
   new value h of cost a such that t1 and t2 both have a derivation through h at d1 and d2 instructions over
   their current cost with d1 + d2 < a. Let n be the pool size (about 190), g the growth in the number of
   distinct reachable values per extra instruction (about n), and lambda the number of equal-cost alternatives of
   a value. Alternatives at +d: about lambda x g^d. Distinct values of cost a: about |L1| x g^(a-1), |L1| about
   45,000-80,000. With d1 = d2 = d and a = 2d + 1 the expected number of hubs common to one pair is
   (lambda g^d)^2 / (|L1| g^(2d)) = lambda^2 / |L1|, **the same at every depth**. Going deeper (GPU) buys more
   levels to sum over (3-4 of them), not a higher rate per level.
3. **Size.** Per program: about 30 values with a cut of 3+ (mitm: 10,179 such cuts on 335 programs), so 435
   pairs. lambda is the unknown. For cuts at their exact floor a strict rebuild exists in under 1% of cases, and
   the count grows about 1,000 times per level, so lambda is 1 to 10. That gives 435 x (1 to 100) / 60,000 =
   0.007 to 0.7 two-value joint gains per program and level, central 0.1. My test agrees as far as it goes: 0 in
   5 programs at levels d = 0 and (partly) 1, where the central estimate predicts 0.5 to 1 in total.
4. **So a one-shot joint re-synthesis of the public records is worth 10 to 300 instructions over the 329
   puzzles (central about 50-100 summed over 3 levels), once.** After that it only pays on new variants, at the
   walk's rate. That is the same reservoir, of the same size, as the deep single-target rebuild (leaders' method
   2), reached by a 2-step look-ahead instead of "equal-length step, then strict step". It is not a new 2,000.
5. **What would have to be true for 6+ per puzzle from a joint method.** Any one of:
   - lambda about 30+ equal-cost alternatives per expensive value (then 435 x 900 / 60,000 = 6 per program).
     Exact searches say lambda is 1-10 on the public records. It can only be 30+ on programs that are not at
     their single-value floor, i.e. programs from another constructor that are a few percent longer but much
     "looser". Nobody public has such programs below the frontier, and our constructors stall 3-16% above it.
   - gains that need 3 or more values to move together through 2 or more new hubs with every pair unprofitable.
     Counting gives these a lower rate than pairs (each extra hub costs a factor lambda^2 / |L1| again), unless
     the targets have common structure. On random-like targets they do not (round 3, round 15 density).
   - a far smaller value space. The rate is 1 / |L1|; it is high only where values are small (under 2^16), and
     there the layer is cheap and already shared (table above).
   - throughput instead of insight: the same walk-plus-exact-rebuild as the public, at 50-100 times the public
     rate per puzzle (the gold zone's 60-240 a day per team against goodpjw's 9-16). This is what the evidence in
     the leaders' and moves' notes fits best: "global methods run for a long time", yields that do not decay.
6. A crude counting floor for the class (programs as DAGs of L instructions against the bits in the targets) is
   between 47% and 89% of today's lengths, depending on how many orderings a DAG has. The top of the board (6.8%
   below public on this class) is therefore not provably near the optimum; there is room, but no known way to
   find it other than search volume.

## 5. The one add-on worth trying (not a spec for a new engine)

"All-solutions join" inside the mitm agent's engine (`research/round19/mitm/src/mitm.cpp`):

- For every value X with a cut of 3 to 5 instructions, enumerate all derivations (not only the first) with |cut|
  and |cut| + 1 new instructions from its pool. Cost is that of one exact query at that depth (mitm: 0.5 s at
  depth 4, 3.6 s at depth 5 on one thread; depth 6 needs the deferred pair pass per program).
- Record, per derivation, its new sub-values of cost 1, 2 and 3 as (value, cost, X, extra cost d).
- Hash-join over all X of one program: a value of cost a that appears for X1 with d1 and X2 with d2, d1 + d2 < a,
  X1 not in the pool-exclusion of X2 and the two derivations compatible, is a joint gain of a - d1 - d2. Then
  splice both, prune, schedule to 48 registers, `common.check`.
- Size: about 30 cuts per program, 1e3-1e4 derivations each at +1, so 1e5-1e6 rows per program; the join is
  trivial. About 5-10 CPU-min per program; all 329 programs in 30-55 CPU-h = one day of 2-3 Kaggle CPU kernels,
  or one TPU-host session (224 cores, 1 h). No GPU needed at depth 4-5; a T4 only helps at depth 6.
- Expected: 0.007 to 0.7 per program per level, 2 levels: 5 to 450 once, central about 50. Kill test for it: the
  same five puzzles and rule as section 1, plus my planted hubs as a control (`scripts/plant.py`).
- Honest prior: this is a silver-defence item of the same size as the other deep-rebuild work, and it shares the
  reservoir with it. It is not a path to gold.

## 6. What I did not do

- No depth 5-7 joint search (out of a 3 CPU-h Python budget; section 5 is how it would be done).
- The whole-program CP-SAT model was not solved; only 20-value neighbourhoods, a third of them to proof.
- Planted controls use hubs with 2 users on one puzzle; no 3-user or 2-hub plants.
- lambda (equal-cost alternatives per expensive value) is inferred, not measured. The mitm engine could measure
  it in minutes with an all-solutions flag; it is the one number that decides section 5.
- Programs at 200+ sit on the 48-register limit; nothing here tested scheduling of joint moves there (no gains
  to schedule).

## Kaggle request

None.
