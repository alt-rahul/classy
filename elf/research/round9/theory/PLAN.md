# Round 9 theory: where the slack is, and what can realistically take it

Written 7 Dec 2026 against store 125,080. All numbers below are from `store/best.json`, three git snapshots of it
(20 Nov, 28 Nov, 7 Dec) and small single-core experiments in this directory (scripts listed in section 7).

## 0. Verdict in five lines

1. The slack is real (the top 20 teams hold 0.9-2.0% of it) and sits almost entirely in the random-like content:
   independent puzzles took 47% of the last nine days of public descent, mixed 30%, shared 20%, multiplicative 2%.
2. It is spread thinly: independent puzzles of one size class differ by only 0.8% (residual SD 1.7 instructions).
   Nobody takes it by local moves. 99% of the public gain of the last nine days came from programs that replaced
   more than 15% of the values (median 80% new values on independent puzzles).
3. A counting argument (section 3) shows why every local or algebraic re-basing move is a rare event at frontier
   cost. I found no structural move that the public annealers lack and that has a solution count above ~1 per puzzle.
   Six ideas were tested or estimated and are dead; the register and rollback hypotheses were tested and refuted.
4. The descent is a record process: each basin-hopping cycle is a draw, the frontier is the best draw so far.
   A lead over the public frontier therefore needs our gross record rate G to exceed the public rate P
   (about 1,100-1,500 instructions per week now, falling roughly as 1/t), or needs gains placed where P is small.
5. I cannot offer a method that reaches 1,500 below the public frontier with better than about one chance in five.
   The best odds are the campaign in section 5 (replica-exchange set annealing, allocated by durability), which I
   estimate at 400-900 net in four weeks of full TPU quota, with 1,500 only if replica exchange gives 3x or more.

## 1. Slack analysis

### 1.1 Breakdown of 125,080 (`q1.py`)

| Family | Puzzles | Targets | Instructions | Share | Per target | Bits per instruction |
|---|---|---|---|---|---|---|
| independent | 242 | 6,809 | 44,516 | 35.6% | 6.54 | 7.15 |
| shared | 369 | 9,962 | 38,394 | 30.7% | 3.85 | 8.92 |
| mixed | 226 | 6,202 | 31,149 | 24.9% | 5.02 | 7.88 |
| multiplicative | 147 | 3,884 | 10,964 | 8.8% | 2.82 | 8.10 |
| tiny | 16 | 41 | 57 | 0.0% | 1.39 | 1.65 |

Hard puzzles (20 or more targets) hold 120,507 instructions (96.3%); medium and tiny hold 4,573.
Independent hard by size: 12 digits 13,055 (5.38 per target, 7.21 bits per instruction), 15 digits 15,196 (6.81,
7.15), 18 digits 14,641 (8.17, 7.18). The bits per instruction are the same at all three sizes.

Simple lower bounds say nothing: targets not among the starts sum to 26,898; the 48-register counting bound
(12.17 bits per instruction) gives 73,998. Neither is within 40% of the store.

Per-puzzle numbers (instructions per target, bits per instruction, register peak, class residual, z, last gain) are
in `puzzle_table.csv`, sorted by z.

### 1.2 Where the frontier is still moving (`hist.py`)

| Class (hard) | 28 Nov | 7 Dec | Change | Puzzles improved |
|---|---|---|---|---|
| independent 12 digits | 13,337 | 13,055 | -2.11% | 65 of 81 |
| independent 15 digits | 15,496 | 15,196 | -1.94% | 64 of 74 |
| independent 18 digits | 14,997 | 14,641 | -2.37% | 58 of 60 |
| mixed | 31,035 | 30,438 | -1.92% | 134 of 201 |
| shared | 37,343 | 36,935 | -1.09% | 133 of 315 |
| multiplicative | 10,283 | 10,242 | -0.40% | 31 of 119 |
| all medium and tiny | 4,595 | 4,573 | -0.48% | 17 of 150 |

Total -2,006 in nine days (-1.58%). Rate history: about 946 per day over 20-27 Nov, 223 per day over 28 Nov - 7 Dec.
A 1/(t - t0) fit of those two rates gives about 160 per day now and roughly 3,600 more by late January, so the
public frontier would end near 121,500. That is an extrapolation from two rates, not a measurement.

### 1.3 Thin or concentrated? (`resid.py`, `table.py`)

- Independent hard puzzles are homogeneous. A regression of length on targets, target bits and starts leaves a
  residual SD of 1.5-1.8 instructions (0.8% of the mean length of 199). The best-luck puzzles sit 4.2-4.6 below
  the class line.
- The residual on 28 Nov predicts the gain over the next nine days: correlation 0.70-0.72 in all three size classes.
  Top-quartile residual puzzles gained 6.6-7.9 instructions each, bottom quartile 1.4-2.5.
  So most public gain is catch-up of unlucky puzzles, and the front itself moved about 1% in nine days.
- Bringing every independent puzzle to the 10th-percentile residual of its class is worth 475 instructions.
  The top teams' lead (-2%, about -7 per independent puzzle if it sits in the random-like 60%) is beyond the
  residual range of the public frontier: they are ahead on the front, not better at equalising.
- Mixed and shared residual SDs are 15-16 instructions, but that is intrinsic structure (different planted
  programs), not luck. Equalisation numbers for them are meaningless and I do not use them.

Answer to question 1: the slack is spread thinly over everything random-like (independent, the random half of mixed),
with a slower tail in shared and almost none in multiplicative and medium puzzles. No family or size class hides it.

### 1.4 What a public gain looks like (`delta.py`)

For every hard puzzle that improved between 28 Nov and 7 Dec I compared the value sets of the old and new program.

| Family | Improved | Median gain | Median new values | Gain from programs with at most 15% new values |
|---|---|---|---|---|
| independent | 187 | 5 | 166 (80% of the program) | 9 of 938 |
| mixed | 134 | 4 | 102 (64%) | 10 of 597 |
| shared | 133 | 2 | 59 (53%) | 2 of 408 |
| multiplicative | 31 | 1 | 46 (52%) | 0 of 41 |

The frontier does not descend by polishing the frontier program. It descends when a different program (another
lineage, or the same lineage after many melt-and-quench cycles) ends lower. This agrees with rounds 4-8
(every local method returned 0) and with wilan's "new program sources move the score".

## 2. Small experiments run for this plan

All on one core at nice 10, with an instrumented copy of the public engine (`tw_sf.cpp`).

| # | Question | Result |
|---|---|---|
| E1 | Are the 48 registers binding? | Yes on 18 digits, partly on 15, no on 12. The stored set of 0002 (18 digits) schedules in 46 registers but not 44; 0001 (15 digits) in 44 not 42; 0010 (12 digits) in 40. Equal-cost sets reached by 100 s of walking with 400 registers need 49-56 registers (0 of 7 fit in 48 after 30 tries of 300,000 iterations). |
| E2 | Does the engine lose time to that? | Its periodic feasibility check fails 67 of 156 times on 0001 and 171 of 188 on 0002 (220 of 223 in a second run); each failure rolls the walk back. |
| E3 | Does removing the register limit open a descent? | No. 150 s with 400 registers: 0001, 0002, 0010 all stay at 216, 230, 170. |
| E4 | Does checking more often (so less is rolled back) help the walk move? | No. Values of the feasible set that differ from the start after 80 s on 0002: 36 (check every 400 moves), 39 (every 50), 35 (every 8), 32 (every 8, strong check), 41 (400 registers). |
| E5 | How much of a program is mobile on the plateau? | 15-18%: 36-41 of 230 values on 0002, 23 of 170 on 0010. The rest is frozen under equal-cost moves. |
| E6 | What does one annealing cycle with the fleet settings do (0010, pUp 0.02 to 0.0005)? | Peak +6, end +1 or +2 in 7 of 8 runs, tie in 1 of 8, 20-35 new values (12-20%). No gain in 8 runs of 20-60 s. |
| E7 | Are proposals wasted on re-testing unchanged candidates? | Inconclusive. With a neighbourhood stamp that changes whenever any partner's triples change, 0 of 750,000 proposals were stale. The stamp is too coarse to show a caching gain; I did not find a finer one that is sound. |
| E8 | Which of our own gains survived nine days of public merges? | 5 puzzles of 25, all structured: multiplicative 0131, 0429, 0686 and shared 0547, 0758. None on independent or mixed. |

E1-E4 together refute the idea I liked most (a register-aware engine as the missing capability): registers do bind
on the big puzzles, but lifting them changes neither the descent nor the mobility in the time I could afford.
Caveat: these runs are 80-240 s on three puzzles; a gain event needs hours, so E3 only rules out a quick descent.

## 3. Why local and algebraic re-basing fails: the counting argument

Frontier anatomy (round 7, round 6 replan): an independent program is a shared pool K of about 100-120 values
(23 small, about 80 of 20-30 bits) plus about 2.3-2.9 private values per target, typically T = x*y +- r with x, y, r
in K. Write S = |K| and b for the target bits.

- Triples (x, y, r) from K give about 2*S^3 distinct values: 2^21 for S = 100. A 40-bit target is hit by a random
  pool with probability 2^-19; a 50-bit target 2^-28. The frontier pays 2 private instructions where a random pool
  of the same size needs 4-5 (back-of-envelope count: about 12 chains of cost 5 and 0.1 of cost 4 per target).
  The 2 or so instructions per target of difference (about 68 of 170 on scored_0010) are co-adaptation of K to
  the targets, found by search.
- Replacing one hub h used by rho targets: target i accepts h' only if h' divides T_i -+ r with cofactor and r in K
  or one instruction away. That leaves about 10 acceptable h' per target in a space of 2^20, so a common h' for
  two targets exists with probability about 10^-4, for three 10^-9. Hubs with reach 2 or more are frozen (E5).
- Scanning every candidate hub w up to 2^30 (a GPU-sized scan): expected number of w that serve two targets at
  4 private instructions each is about 200 per puzzle, at total cost 9-10 for two targets, which is no better
  than the 4.5-5 per target of private chains. Three targets on one w: about 1 per puzzle, same price.
- A joint re-base of a hub family (new base Y0, same toolkit offsets): about 10^-5 per target per Y0, 4 * 10^6
  candidates, two targets on one Y0 with probability 4 * 10^-4 per puzzle.
- Lattice or CVP design of a basis: targets as small combinations c1*b1 + c2*b2 need coefficients of about half
  the target bits, so the "coefficients" are themselves 20-30 bit demands. T = x*y +- u*v carries 25.6 bits in
  3 private instructions against 21 bits in 2 for T = x*y +- r: the same 8.5-10 bits per instruction.
  Three-level products for 60-bit targets come out equal as well. No architecture beats log2(S) + 2 bits per
  private instruction, and S is paid for.
- Exact optimisation of the top layer given the bottom was done in round 5 (union selection 112 against 108 in the
  store, with a recipe class that did not even contain the store's chains). A complete version is possible
  (backward sets of a target are sparse: a handful of 2-instruction chains, 10^2-10^3 of 3, 10^4-10^6 of 4), but
  the same counts say a coincidence between two targets' chain sets below current cost has expected number
  far below 1 per puzzle, and the annealer's rebuild move already enumerates chains of 1-2 new values
  exhaustively per call (about 1,000 calls per value in 4 minutes).

Conclusion: at frontier cost the number of improving configurations within any polynomially enumerable
neighbourhood of the current pool is far below 1 per puzzle. Gains require first paying a temporary cost increase
over many values (a melt), then being lucky in the quench. That is what the public annealers do, and it is why
the descent looks like a record process with rate proportional to samples.

## 4. Ranked ideas

| Rank | Idea | Estimate | Evidence | Positive control |
|---|---|---|---|---|
| 1 | Replica-exchange set annealing (section 5) | 1.5-3x records per CPU-hour over cyclic annealing; unmeasured | E5, E6: one cycle moves 12-20% of the values and restarts from the same state; exchange lets cold copies receive states that crossed barriers | Re-discovery on the 28 Nov store: public found a median of 5 per independent puzzle in nine days, so gains exist and both engines can be timed against them |
| 2 | Allocation by durability (section 5.4) | 2-4x on the fraction of gross gain that survives | E8: 5 of 5 surviving own gains are on shared and multiplicative; public velocity there is 0.4-1.1% per nine days against 2% | Yield matrix with matched samples, family by arm |
| 3 | Exact divisor-lattice exchange for multiplicative and smooth shared puzzles (section 6) | 100-400 total | 62% of the values of multiplicative programs are divisors of targets; universes of 400-5,600 divisors per puzzle are CP-SAT sized | A deliberately weak program must be pulled to the frontier length (the control SX failed) |
| 4 | Rescue of register-infeasible records on 15 and 18 digit puzzles | 0-150 | E1, E2: neighbours need 49-56 registers; 0 lost records seen in 4 minutes | Count and dump sets below best that fail scheduling during a fleet session; re-schedule with CP-SAT |
| 5 | GPU port of the set annealer (thousands of copies) | 10-50x samples per device if it can be done; needs the user's approval for GPU hours | #2's remark; nothing measured here | Same re-discovery benchmark |
| - | Joint hub re-basing, lattice or CVP basis, hub scans, multi-value swaps beyond rebuild, exact top layer | below 1 improving configuration per puzzle | Section 3 | Not worth building |
| - | Register-aware walk as a speed-up | none measurable | E3, E4 | Done, negative |
| - | Generator structure (planted bases, multipliers) | public programs already at or below planted cost | Round 5; shared still moves 1.1% per nine days, below planted cost | - |

## 5. Primary method: replica-exchange triwalk with durable allocation

### 5.1 Why this and not another move

Section 3 leaves sampling as the only lever, so the engine should be judged by records per CPU-hour.
The public cycle (melt to pUp 0.02, cool to 0.0005, restart from the best set) has two measured weaknesses:
each cycle changes only 12-20% of the values (E6), and every cycle restarts from the same set, so 85% of the
program is never challenged (E5). Replica exchange is the standard remedy on rugged landscapes: hot copies keep
restructuring the frozen part, and cold copies only ever receive states that are already near frontier cost.

### 5.2 Algorithm

State of one copy: a triwalk `Engine` (value set V, triples, support DAG, pair table). Nothing changes inside it.

- K = 6 copies per puzzle in one process. Up-move probabilities p_k geometric from 3e-4 (cold) to 3e-2 (hot).
- Refactor `Engine::run` into `step(nProposals, pUp)`: the existing loop body in pu0 mode with `pUpCur = pUp`
  fixed, no cycle reload, rebuild fraction 0.85 on the three cold copies and 0.3 on the hot ones.
- Round-robin: each copy runs 20,000 proposals, then adjacent pairs (k, k+1) attempt an exchange. With costs E_k
  and E_k+1, exchange with probability min(1, (p_k / p_k+1)^(E_k+1 - E_k)). Implement the exchange by swapping
  the pUp values of the two copies, not the states.
- Tune the ladder once so that exchange acceptance is 20-40% between neighbours (add a copy if below 10%).
- Record: any copy with cost below best calls the existing `schedule(out, 3, 60000)`; on success print the
  R block. Keep the periodic feasibility check only on the two coldest copies.
- Ties: when the coldest copy is at cost equal to best, schedulable, and differs in at least 10 values from the
  last emitted set, print a V block for the lineage pool.
- Instrumentation to add at the same time (5 lines): count and dump every set with cost below best that fails
  scheduling (idea 4).

Verification: unchanged. Every R or V block goes through `common.check` (the independent validator) before
`offer`; nothing enters the store otherwise.

### 5.3 Measurement in one to two days

Benchmark B28: the 28 Nov store programs of 60 hard puzzles (20 independent, 20 mixed, 10 shared,
10 multiplicative, sampled across residual quartiles). The public improved these by a known amount since, so
gains exist. Run on the TPU host with equal CPU per arm, 3 hours per puzzle and arm:

- arm A: 6 independent `tw_anneal` processes (900 s cycles, current settings);
- arm B: one replica-exchange process with 6 copies.

Report gains per CPU-hour per family with Poisson intervals. Expect about 0.3-0.8 per CPU-hour on a nine-day-old
frontier (the `tw_anneal@lin` arm measured 0.83 on six hours), so 180 CPU-hours per arm and family give 50 or
more events: enough to see a factor of 1.5.

Kill criterion: arm B below 1.3x arm A on the independent and mixed samples. Then keep the public engine and
use only section 5.4.

### 5.4 Allocation by durability

Lead dynamics: on a puzzle where we lead by d, a public gain removes min(d, its size). Summed over puzzles the
lead grows at G - phi * P, where phi is the share of public gain that falls on puzzles where we lead.
On independent and mixed puzzles P is 2% per nine days and our past leads of 1-2 were all erased (E8).

- Measure a yield matrix first (same session as B28, current store): families by arm, 40 puzzles each.
- Rank arms by yield times survival. Use survival 0.2 for independent and mixed and 0.7 for shared and
  multiplicative until measured (public velocity ratio 2% to 0.4-1.1%; E8).
- On independent and mixed puzzles do not spread: a lead survives only if it exceeds the public movement of
  about 2 per puzzle per nine days. Give a puzzle 20 CPU-hours or none, top residual quartile first.
- Re-base on the merged store after every public merge, and keep our own leading programs in the lineage pool.

### 5.5 Expected yield

Measured baseline: 0.13 kernel gains per CPU-hour on a same-day frontier with a mixed portfolio, 0.27 on the
best large arm. Full TPU quota is about 4,500 vCPU-hours per week, and only if sessions are relaunched every
two hours. That gives 600-1,200 gross per week with the public engine, against P of 1,100-1,500.

- With the public engine and durable allocation: 150-300 net per week at first, falling. About 400-900 in four weeks.
- With replica exchange at 2x: 800-1,500 in four weeks. At 3x or more, 1,500 is reachable in four to six weeks.
- Probability of 1,500 net by mid January: about 15-20%. Most of the risk is that replica exchange gives
  less than 2x, and that the yields on structured puzzles (3 and 2 events so far) do not hold.

First puzzles: the B28 sample, then shared and multiplicative hard puzzles in the top half of z in
`puzzle_table.csv`, then independent top-quartile residual puzzles in blocks of 20 CPU-hours.

## 6. Backup method: exact exchange over the divisor lattice (structured puzzles)

Target: multiplicative hard (10,242 instructions) and the smooth shared puzzles, where gains are durable.

- Observation (`divu.py`, 12 multiplicative puzzles): 654 of 1,056 program values divide some target, 170 are
  other values below 10^5, 232 are other big values; a puzzle's targets have 400-5,600 distinct divisors.
  Only 27% of the targets are closed by a multiplication, so the additive neighbours matter.
- Universe U: all divisors of all targets; all current program values; for every target T and every current
  value c below 10^5, the values T + c and T - c and their divisors (capped at 20,000 values per puzzle);
  every value one instruction away from two current values if below 10^5.
- Recipes: every triple a + b = c or a * b = c inside U.
- Model (CP-SAT, as in `research/round5/structured/sx.py`): a Boolean per value, an integer level per value for
  acyclicity, each chosen non-start value needs one chosen recipe with both operands at lower levels, all
  targets chosen, minimise chosen values. Hint with the current program; ask for at most current - 1.
  Schedule the result with triwalk's scheduler and validate with `common.check`.
- Positive control, required before reading any negative result: start from a weak program (public constructor
  plus 5 s of polish, 20-30% above the store). The model must reach within 2% of the store length. SX failed this
  control because its universe was one exchange level around the current program; this universe is global for
  the multiplicative part.
- Run first on the 30 multiplicative hard puzzles with the fewest divisors, 600 s of 8 workers each (40 CPU-hours).
- Expected yield 100-400 instructions if the control passes. Kill: control fails on more than half of 10
  puzzles, or fewer than 5 instructions gained on the first 30.

## 7. Files in this directory

- `q1.py`, `hist.py`, `resid.py`, `table.py`, `delta.py`, `regs.py`, `prof.py`, `divu.py`: the analyses above.
- `rows.json`, `puzzle_table.csv`: per-puzzle numbers.
- `tw_sf.cpp`: public triwalk plus instrumentation (schedule-failure dump, `--schedonly N --regs R --iters I`,
  `--chk`, `--chkit`, drift and end-cost lines). `tw_cache.cpp`: the stale-proposal probe (E7).
- `sf_*.err`, `rx_*.err`, `dr_*`, `chk_0002.log`, `sc1.log`, `an1.err`, `cache.log`: raw outputs of E1-E7.

One correction for the main session: the validator, like the public engines, accepts a target once it has been
produced; targets do not have to stay in a register. The task statement I was given said otherwise.
