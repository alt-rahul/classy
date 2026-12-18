# Round 16 - slowcool plan for rounds 3+ (direction "scplan")

Written under `research/round16/scplan/` only. Nothing outside it was changed, nothing was committed, pushed,
submitted or sent to Kaggle. Inputs: round 1 outputs read from `origin/claude/teammate-fleet` at `c3b3b15`
(`git show`, not checked out), fleongg's experiment tables already in the repo
(`research/round15/jump/dl/ds_fleongg_v2/x/experiments/`, read as data with `python3 -I`), the git history of
`store/best.json`, and 2 local experiments (section 6; 4 processes, nice 10, 4.0 + 3.1 CPU-hours).

Terms used below:
- **ipt** = instructions per target at the record (record length / number of targets).
- **pass** = one puzzle under the current recipe: 8 seeds cooled to 40% of T, ranked, best 2 cooled to the end.
  At T = 3,600 s that is 8 x 0.4 + 2 x 0.6 = 4.4 CPU-hours.
- **cut value** = length of a seed's program when it is stopped at 40% and finished from its checkpoint.
- **top cell** = puzzles with ipt from 4.35 to 5.
- Yields are **merged instructions per Kaggle CPU-hour**. Round 1 as a whole: 17 / 201.6 = **0.084**.

## 0. Recommendation in short

1. **Do not follow the current queue order after round 2.** Its next 6 puzzles (positions 90-95: starts 50-63%
   above the record) all have ipt 3.9-4.1, the cell that gave 1 instruction in 11 passes in round 1 (0.02 per
   CPU-hour). After them the queue reaches multiplicative, which is fine, and then 235 "shared" puzzles below 3.9
   where fleongg found 0 in 18 puzzles.
2. **Round 3 = three groups run side by side, each large enough to be judged** (lists with starts:
   `data/round3_plan.json`):
   - **L3, first pass on multiplicative puzzles with 28+ targets** (113 untried, 9,700 instructions; fleongg: 4 of
     10 production rows below the record), **with a cooling of 1,200 s instead of 3,600 s.** Local experiment B:
     on 2 multiplicative puzzles the end lengths were the same for coolings of 20 to 100 million add events (a
     Kaggle run of 3,600 s is about 170 million). Expected 0.17 per CPU-hour at 1,200 s (0.05-0.27), 0.06 at
     3,600 s. The largest fresh pool left and the one fleongg is most likely to mine next, so it should not
     wait. Three kernels: two at 1,200 s, one at 3,600 s on other puzzles as the control.
   - **L1, second pass on the 19 round-1 puzzles that ended at most 1 above the old record with a real seed
     spread** (9 that gained + 10 near misses). Expected 0.08 per CPU-hour (0.04-0.12).
   - **L2, fleongg's own top-cell puzzles with our starts** (25 puzzles). Expected 0.055 (0.02-0.10). A probe of
     9 puzzles.
3. **Change the pass, not T, for the top cell.** Keep T = 3,600 s there. Add two rules: (a) after the first 4 seeds reach the cut, drop the
   puzzle if the best of them is 4 or more above the record; (b) resume a seed only if its cut value is at most 2
   above the record (at most 2 seeds). Simulated on round 1: 0.65-0.73 of the CPU for 0.90 of the gain; on
   fleongg's 40 seed rows, which the rule was not fitted on: 0.66 of the CPU for 0.84 of the gain. About **+25%
   yield per CPU-hour**, i.e. 13-14 puzzles per kernel instead of 9. Drop the reheat (0 below the record in 21).
4. **Lift the 5-day cap.** Replace it by a yield rule on merged gains (section 7): a group is dropped below 0.03
   per CPU-hour after 80 CPU-hours; the whole profile goes back to "tasks" after two rounds in a row with 5 or
   fewer merged.
5. Expected for round 3 (about 200 CPU-hours): **about 25 merged, range 8-40.** Two thirds of that is the
   multiplicative estimate, which has the weakest evidence (10 desktop rows of fleongg and 2 local puzzles). L1 and
   L2 alone: about 9. After round 3 the top cell is used up for first and second passes and most of the
   multiplicative pool has had its first pass; I expect the profile to hit the kill rule within 2 to 4 rounds
   unless round 2 or 3 opens another cell.

How solid: the round-1 tables are facts on 45 puzzles of one family and one zone. The cell boundaries, the rerun
value and the multiplicative yield are estimates (ranges given). The pass rules are checked out of sample only on
fleongg's desktop data.

## 1. What round 1 says (question 1)

`scripts/r1table.py` (per-puzzle table, `data/round1_rows.json`), `scripts/r1fit.py`. All 45 puzzles were "mixed",
zone 3.9-5, 113-148 instructions, 28-32 targets, so round 1 cannot separate family or zone. It separates ipt
inside the zone, the start and the seed statistics.

| split | puzzles | hits | gain | CPU-h | per CPU-h | per pass |
|---|---:|---:|---:|---:|---:|---:|
| ipt 3.9-4.35 | 11 | 1 | 1 | 48.6 | 0.021 | 0.09 |
| ipt 4.35-4.6 | 12 | 1 | 1 | 54.3 | 0.018 | 0.08 |
| ipt 4.6-4.8 | 17 | 4 | 9 | 76.3 | 0.118 | 0.53 |
| ipt 4.8-5 | 5 | 3 | 6 | 22.3 | 0.269 | 1.20 |
| ipt 4.35-5 together | 34 | 8 | 16 | 153.0 | 0.105 | 0.47 |
| start 3-7% above (rule 3, all ipt < 4.35) | 7 | 0 | 0 | 31.0 | 0 | 0 |
| start 7-10% | 9 | 4 | 7 | 40.5 | 0.173 | 0.78 |
| start 10-16% | 22 | 2 | 3 | 98.9 | 0.030 | 0.14 |
| start 16% and more | 7 | 3 | 7 | 31.3 | 0.224 | 1.00 |
| best seed at the cut at or below the record | 18 | 8 | 16 | 79.2 | 0.202 | 0.89 |
| best seed at the cut 1-2 above | 8 | 0 | 0 | 36.6 | 0 | 0 |
| best seed at the cut 3-4 above | 13 | 1 | 1 | 59.1 | 0.017 | 0.08 |
| best seed at the cut 5 or more above | 6 | 0 | 0 | 26.7 | 0 | 0 |
| spread of the 8 cut values 0-1 | 8 | 0 | 0 | 35.4 | 0 | 0 |

- **ipt is the main predictor known before a run.** Below 4.35 the engine comes back to exactly the record: 7 of
  11 puzzles had 6 or more of 8 seeds equal to the record and an eighth had all 8 seeds exactly 1 above it (mean
  spread 2.3, against 7.3 above 4.35), from starts of +3% and of +15-21% alike. These records are the engine's
  floor. Above 4.35 the seeds spread over 6-12 instructions; about one puzzle in four has a seed that ends below
  the record (8 of 34), and it is usually a single seed of the eight. fleongg's production rows agree on the lower
  edge and on the upper wall (`scripts/fleo.py`): 3.2-3.9: 0 below in 28 rows; 3.9-4.35: 1 in 12; 4.35-5: 7 in 32;
  5-5.3: 0 in 8 (mean +6.4); 5.3+: 0 in 32. Inside 4.35-5 the two data sets disagree on the sub-bin (ours best at
  4.6-5, theirs at 4.35-4.6: 3 of 5 puzzles, 12 instructions), so I treat 4.35-5 as one cell.
- **Length does not matter inside the cell.** 143+ instructions: 8 in 10 puzzles; 125-134: 8 in 15; 135-142: 0 in
  13. No trend. The factor 0.44 for 150+ in sc.py's E came from fleongg's rows with ipt above 5; inside the cell
  their only 150+ row gained 6.
- **Start.** Rule 3 starts (3-7% above, an older version of the record's own lineage) gave 0 in 7 with zero spread,
  but all 7 are also below ipt 4.35, so the two causes cannot be separated. Our own solver's programs (git
  `b4f0c69`, 10-21% above) gave 8 instructions in 8 top-cell puzzles (4 hits), the public November lineage
  (`bd31540`, 7-16% above) 8 in 26 (4 hits). One-sided Fisher test on hits: p = 0.066. The local experiment in
  section 6 does not confirm an advantage for the own lineage (it ended 3 higher on scored_0157, n = 4 against 4).
  I read this as: no demonstrated lineage effect, starts 7-30% above both work, a far start is not needed.
- **Seed statistics.** Standard deviation of the 8 cut values where there is a spread: median 2.2. The winner of a
  pass was the best seed at the cut in 39 of 45 puzzles. Of the 17 instructions, **12 were already there at the
  cut** (8 x 0.4 T = 144 CPU-h) and 5 came from the two resumed seeds (54 CPU-h): the same yield in both phases
  (0.083 and 0.093). A resumed seed dropped by 0 in 64 of 90 cases, by 1 in 15, by 2 or more in 11 (mean 0.54;
  0.27 for the best seed, 0.82 for the second). The second seed decided 1 instruction of the 17 (scored_0861, from
  +4 at the cut to -1).
- **Reheat.** 21 run (3.5 CPU-h), 4 improved their input by 1, 0 below the record. fleongg: 0 in 78.
- **Kernel to kernel** the result went from 0 (c02) to 8 (c01) on the same kind of puzzle. With one hit per 4
  top-cell puzzles that is ordinary noise; a single kernel says little.

### Re-fit of sc.py's yield score E

E (zone rate x length x family factor x length factor) ranked round 1 well only by accident: all 45 had the same
zone and family, so E was the length times the 150 step. Replace it by an expected gain per pass per cell:

| cell | expected gain per pass | source | confidence |
|---|---:|---|---|
| ipt 4.35-5, any family, first pass | 0.47 | round 1: 16 in 34 (mixed only) | medium for mixed; shared and independent wait for round 2 |
| ipt 3.9-4.35 | 0.09 | round 1: 1 in 11 | medium |
| multiplicative below 3.9, 28+ targets | 0.25 (0.08-0.4) | fleongg: 3 of 6 puzzles improved in production, 1 instruction each, 5 instructions in 10 rows; halved for their picking first | low |
| shared below 3.9 | 0.02 | fleongg: 0 in 18 puzzles, 0 below in 33 rows, 12 ties | medium |
| mixed and independent below 3.9 | 0.05 | no data; neighbours are low | low |
| ipt 5 and more | 0 | fleongg: 0 in 40 rows | high |

For comparison: our round-1 rate in the mixed top cell (0.47 per pass) is 0.45 of fleongg's rate there (16
instructions in about 16 puzzle-passes); that ratio covers the slower vCPU and the fact that they picked first. No
length factor. Inside a cell, order by ipt descending for the top cell (the only trend seen) and by record length
descending elsewhere.

## 2. Is a second pass worth it? (question 2b)

`scripts/split.py`: all 70 ways to split the 8 observed cut values of a puzzle into "first 4" and "4 more", gains
counted at the cut.

| data | first 4 seeds | 4 more on the same puzzle | ratio |
|---|---:|---:|---:|
| round 1, 45 puzzles | 0.14 per puzzle | 0.13 | 0.91 |
| round 1, top cell, 34 | 0.16 | 0.16 | 1.00 |
| fleongg `seeds_at_40pct.csv`, 40 puzzles | 0.09 | 0.06 | 0.58 |

So up to 8 seeds the yield is close to linear in the number of seeds: a hit is a single lucky seed, and the
first four seeds do not use the puzzle up. Conditioned on the first four: if their best was 3 or more above the record,
four more seeds gave 0.01-0.02 per puzzle (a tenth of a first batch); if it was within 2, they gave 0.3-1.3.
fleongg's own repeats point the same way: of 9 puzzles below ipt 5 that they ran again after a 96-minute run, the
repeat beat their own first result on 8, tied the record of the time on 4 and went below it on 2 (scored_0059
126 to 124, scored_0294 137 to 135): 4 instructions in 9 repeat passes.

For 8 new seeds after 8, the record to beat is the minimum of the first 8, so by symmetry a new batch from the same
distribution wins with probability (1 - P(tie)) / 2, about 0.3-0.35, and then by 1-2. That gives about 0.45 per
pass for a puzzle whose first pass ended at or below the old record and about 0.2 for one that ended 1 above:
**0.34 per pass over the 19 puzzles of L1, 0.08 per CPU-hour at 4.4 h, about 0.10 with the pass rules of section
4.** The same as a fresh top-cell puzzle used to give, and the fresh ones are gone.

A normal model per puzzle (`scripts/rerun.py`) overpredicts by a factor 2 (33.5 expected against 17 actual for
round 1 itself) because of the floor puzzles and the discreteness; I did not use its numbers.

## 3. The options ranked (question 2)

Pool by cell and status (`scripts/pool.py`, puzzles with 10+ targets; "fleongg" = tried or credited in
`exclude.json`):

| family | ipt | round 1 | round 2 | rest of queue | fleongg | instructions |
|---|---|---:|---:|---:|---:|---:|
| mixed | 4.35-5 | 34 | 4 | 0 | 17 | 7,634 |
| shared | 4.35-5 | 0 | 12 | 0 | 6 | 2,464 |
| independent | 4.35-5 | 0 | 5 | 0 | 2 | 416 |
| any | 3.9-4.35 | 11 | 24 | 6 | 8 | 5,732 |
| multiplicative | below 3.9 | 0 | 0 | 136 | 6 | 10,855 |
| shared | below 3.9 | 0 | 0 | 235 | 24 | 25,578 |
| mixed | below 3.9 | 0 | 0 | 35 | 2 | 3,550 |
| independent | below 3.9 | 0 | 0 | 7 | 0 | 293 |

After round 2 **no untried top-cell puzzle is left.** That is the fact that shapes rounds 3+.

| rank | option | pool | per pass | per CPU-h (4.4 h pass) | with the pass rules | confidence |
|---:|---|---:|---:|---:|---:|---|
| 1 | (d) L3: multiplicative, 28+ targets, first pass, **T = 1,200 s** (pass = 1.47 CPU-h) | 113 | 0.25 | 0.06 (0.02-0.09) at 3,600 s; **0.17 (0.05-0.27) at 1,200 s** | 0.2 | low: 10 desktop rows of fleongg for the rate, 2 local puzzles for the short cooling |
| 2 | (b) L1: second pass, round-1 puzzles that ended at most 1 above the record, spread 2+ | 19 (+ the same from round 2) | 0.34 | 0.08 (0.04-0.12) | 0.10 | medium-low: symmetry argument + 4/4 splits, no direct measurement |
| 3 | (c) L2: fleongg's top-cell puzzles, our starts | 25 | 0.24 | 0.055 (0.02-0.10) | 0.07 | low |
| 4 | L4: second pass on the other round-1 top-cell puzzles (ended 2-4 above) | 14 | 0.10 | 0.025 (0-0.05) | 0.04 | medium (the 4/4 splits) |
| 5 | (a) current queue order, next 6 (far starts, ipt 3.9-4.1) | 6 | 0.09 | 0.02 (0-0.05) | 0.03 | medium |
| 5 | L5: mixed below 3.9 | 35 | 0.05 | 0.01 (0-0.06) | - | low, no data |
| 7 | (d) shared below 3.9 | 235 | 0.02 | 0.005 (0-0.03) | - | medium |
| 7 | (e) better starts for puzzles whose only start is 50%+ above | 110 | - | adds about 0 | - | medium |

Notes per option:

- **(a) current order.** Positions 81-95 are tier 1 only by zone. All have ipt 3.9-4.2, and 90-95, the ones left
  after round 2, are 6 shared puzzles with starts 50-63% above. Round 2 already runs 9 far starts and 12 rule-3
  starts of this cell: its harvest will measure it (prediction in section 8). After position 95 the queue order
  is multiplicative by E, which equals L3. So "(a) minus its first 6" and "(d) multiplicative" are the same
  thing.
- **(b) which start for a second pass.** Experiment A (section 6): on scored_0157 the new record as a start ended
  143-145 (record 141), the round-1 start 145-152, the previous public record 148-152, our own solver's program
  149-153, at a cooling of about 0.3 of a Kaggle run. So a record used as a start is lost in the hot phase and
  the run ends 2-5 above it; the slowcool output itself was still the best of the four starts. No start reached
  the record at that length of cooling, so this does not show that the new record can be beaten from itself.
  Recommended: split the 8 seeds over two starts, 4 from the round-1 start (known distribution on that puzzle) and
  4 from the second start in `data/round3_plan.json` (the other lineage), and for the 9 puzzles that gained use the
  round-1 slowcool program itself as the second start. This costs nothing and turns round 3 into the start test
  that one local puzzle cannot be. It needs a per-seed start in the runner (section 5); without that change, give
  odd list positions the first start and even ones the second.
- **(c) fleongg's puzzles.** 8 mixed + 2 shared where they tried and did not gain, 9 mixed + 4 shared + 2
  independent credited to them. Each has had at least 8 of their seeds, the gained ones probably many more by
  now. Our pass is a second or third batch: about half a first pass. Risk: their next release covers the same
  puzzles; then our gain merges only where our seed is lower. Start: our own solver's program (all 25 have one
  15-29% above), which is a lineage they cannot have used.
- **(d) below 3.9.** Everything fleongg found there in production is multiplicative (4 of 10 rows below the
  record, 5 instructions; shared: 0 of 33 rows). Their multiplicative hits all have 28-32 targets and 77-99
  instructions, like 113 of our 136. The 23 small ones (11-13 targets, 21-40 instructions) are L3b: cheap, no
  evidence, run them last with a short T. Experiment B (section 6) is about how long a multiplicative cooling
  has to be.
- **(e) better starts.** The 110 puzzles whose nearest history start is 50%+ above are 7 mixed + 8 shared at
  ipt 3.9-4.2 (tier 1 tail), 75 shared below 3.9, 14 multiplicative, 6 mixed below 3.9. Except for the 14
  multiplicative they sit in cells with a yield near 0 for any start, and in round 1 the low-ipt puzzles reached
  the record from +15% and +21% starts just as from +3%. A record or a degraded record as a start is not a way out either: in
  experiment A the two records used as starts ended on average 2.8 and 5.5 above themselves, and the older of
  the two did no better than a rough start. For the 14 multiplicative with a far start, `plan.py` takes our own solver's program where one lies
  10-35% above (it does so for 9 multiplicative puzzles with a far or rule-3 start). Not worth a constructor project.

**What I would run first:** L3 on three kernels (two with the short cooling, one with the long one as a control
on other puzzles), L1 on the other two with 9 puzzles of L2 as filler. L3 has the largest pool, the highest
expected yield if the short cooling holds, and the highest risk of being taken by the public first. L1 has the
better evidence. L2 is the cheapest way to learn whether a different start lineage beats fleongg on puzzles they
know.

## 4. Parameters (question 3)

What the logs say:

- **T.** Round 1 ran T = 3,600 s on every kernel (9 puzzles fill 10.6 of the 10.9 usable hours). 12 of 17
  instructions were at the cut after 1,440 s; the last 2,160 s of the best seed added 0.27 on average. fleongg's
  traces (`cooling_traces.csv`, 96 seeds): 44% of the seeds have their final length at 40% of the cooling, 67% at
  60%, and the first time the final length appears is spread evenly over the whole cooling. Our local traces on
  scored_0157 (8 rough-start runs): final length first reached at 38-92% (median 57%), 1.25 above it at 40%.
  fleongg's own test "one long run against the best of 4 short" came out at +0.03 pp (se 0.62). So nothing in the
  data says that 3,600 s is too long or too short, and I would not change it for the top cell. Halving T and
  doubling the puzzles is a bet without evidence.
- **Seeds.** 8 is right as a maximum, not as a fixed number. The 4 / 4 splits say the first 4 seeds tell whether
  the other 4 are worth it.
- **Keep 2.** The second resumed seed cost 27 CPU-h in round 1 and decided 1 instruction. 43 of the 90 resumed seeds
  were 3 or more above the record at the cut; they cost 26 CPU-h and decided the same 1 instruction.
- **Reheat.** 0 of 21. It only used idle slots at the end of a kernel; with the rules below there is no idle tail.
- **Engine speed.** B-phase counts of add events on Kaggle: median 101 million in 2,160 s (47 thousand per
  second if the counter restarts at the resume). Local, 4 processes: 50-55 thousand per second on
  scored_0157 (Kaggle on that puzzle: 40-44 thousand). Kaggle built the AVX2 binary (`x86-64-v3`) on all five hosts of round 1.

Recommended pass (`scripts/policy.py`; cost in units of T, standard pass = 4.4):

1. Start 4 seeds, cool each to 40% of T, finish from the checkpoint (as now).
2. **Gate:** if the best of the 4 cut values is 4 or more above the record, the puzzle is done (state "gated").
3. Otherwise 4 more seeds to the cut.
4. **Resume** the best seeds with a cut value at most 2 above the record, at most 2 of them. None qualifies: done.
5. No reheat.

| simulated on | CPU | gain | gain per CPU |
|---|---:|---:|---:|
| round 1, 45 puzzles (the rule was chosen on these) | x0.73 | x0.90 | x1.23 |
| round 1, top cell only | x0.65 | x0.90 | x1.40 |
| fleongg's 40 seed rows (not used for the choice) | x0.66 | x0.84 | x1.28 |

A tighter gate that also stops when the first four values are all equal was better on round 1 (x1.4) and worse on
fleongg's rows (it throws away their multiplicative hits, which come from tight clusters one below the record).
Do not use a spread gate outside the mixed top cell.

Mean cost 2.9-3.2 T per puzzle, so **14 puzzles per kernel** at T = 3,600 s (43.5 CPU-h usable / 3.1). The puzzles
a kernel does not reach stay "not_started" and return to the queue, as now.

**Multiplicative puzzles: T = 1,200 s.** Experiment B (section 6): on 2 multiplicative puzzles the end lengths did
not depend on the length of the cooling between 20 and 100 million add events, and the best seed tied the record
at every length on one of them. 1,200 s on Kaggle is about 55 million add events, in the middle of the tested
range. A pass then costs 1.47 CPU-hours (about 1.1 with the pass rules), so a kernel takes 29 puzzles without the
rules and about 36 with them. This is tested on 2 puzzles with 4 seeds per length: run the control kernel.

## 5. Spec for the implementation agent

### 5.1 Queue for round 3 (after the round-2 harvest)

`data/round3_plan.json` holds every candidate with group, record, ipt, start (lineage, length, commit, tag) and
the reason. It was built against the teammate store after round 1; rebuild with
`python3 -I research/round16/scplan/scripts/plan.py <store.json>` after the round-2 harvest so that records and
excess values are current. The start programs themselves come from the git history of `store/best.json` by
commit and length (`sc.py history()` or `scripts/hist.py`); check each with `common.check` as `sc.py build` does.

With the pass rules (14 puzzles per kernel, 70 slots):

| kernel | T | content |
|---|---:|---|
| 1, 2 | 3,600 s | L1: the 19 round-1 puzzles + every round-2 puzzle that meets the same rule (final best at most 1 above the pre-round record, spread of the cut values 2 or more); fill up to 28 with L2, the 10 "tried without a gain" first |
| 3, 4 | 1,200 s | L3: 36 multiplicative each, queue order (largest first), positions 1-72 of the L3 list |
| 5 | 3,600 s | L3 control: the next 14 of the L3 list |

Without the pass rules (the runner as it is): kernels 1-2 take 9 each at 3,600 s (18 of L1), kernels 3-4 take 29
each at 1,200 s, kernel 5 takes 9 of L3 at 3,600 s.

Reading the L3 control after the harvest: compare `best - record` over the puzzles of kernels 3-4 with kernel 5
(share of puzzles at or below the record, mean of the best seed). If the short cooling is worse by 1 or more on
the mean, or kernel 5 hits at more than twice the rate per puzzle, go to 2,400 s; otherwise keep 1,200 s and give
the rest of L3 and then a second pass of its near misses (rule of L1) the same setting.

Rules for the lists:
- L1 rule for any finished pass: `best - record_before <= 1` and `max(cut values) - min(cut values) >= 2`. A
  puzzle leaves L1 after two passes in a row without a gain.
- Before each round refresh `exclude.json` as now. For L2, skip a puzzle whose record changed in the last 24 hours
  (somebody is working on it); for all other groups keep the exclusion as it is.
- Never queue: ipt 5 and more; shared below 3.9; the 6 far-start puzzles at queue positions 90-95 unless round 2
  contradicts section 8.
- Starts: L1 two starts per puzzle (round-1 start for seeds 1-4; for seeds 5-8 the round-1 result if the puzzle
  gained, else the other-lineage start of the plan file). L2: our own solver's program 15-30% above. L3 and L5: the
  start already in `queue.json`, except where it is a rule-3 start or more than 30% above and our own solver has
  one 10-35% above (the plan file has made that choice).

### 5.2 Runner and profile changes

- Fixed T: set `cool_s_min = cool_s_max = 3600` in the profile so that `sc_fit` does not shorten T when a kernel
  gets 14 tasks. A second profile (or a per-slot override) with `cool_s_min = cool_s_max = 1200` for the two
  short multiplicative kernels. `next_job` already refuses to open a puzzle it cannot finish.
- Gate (new, `SlowCool.next_job` / `done`): open a puzzle with `seeds_first = 4`; when those 4 are ranked, mark
  the puzzle "gated" if `min(cut) - record >= gate_above` (4), else start the remaining 4. A gated puzzle counts
  as done for the queue (it must not come back as "partial").
- Resume rule (in `done`, where `kept` is chosen): `kept = [s for s in order[:keep] if a[s] - record <=
  resume_above]` with `resume_above = 2`.
- Reheat off: `reheat_lo = 1, reheat_hi = 0`.
- Per-seed start (optional, for L1): a task field `starts: [prog_a, prog_b]`; seed j uses `starts[j * len(starts)
  // seeds]`. Log the start index with each cut value so that the harvest can compare the two starts.
- `sc_plan` assumes 8 + 2 per puzzle; with a fixed T it only feeds the log line. Leave it.
- stats.json already carries everything the analysis here used (`a`, `b`, `kept`, `runs`). Add the gate decision
  and the start index.

### 5.3 What to record per round

Per group: puzzles, passes done, gated, CPU-hours, kernel gain, merged gain. Rerun `scripts/r1table.py` and
`scripts/r1fit.py` on the new outputs (they take the directory of extracted kernel outputs).

## 6. Local experiments

Engine built with `kaggle/engines/slowcool/slowcool_build.sh` into `bin/anneal` (AVX-512 build here). One process
per run, `--threads 1 --rb 0.5 --cfg anneal.cfg --repair 300`, full cooling, no cut, trace every 2%
(`scripts/exp.py`). Every result checked with `common.check`: 0 invalid.

### A. Does the start matter? scored_0157, 4 starts x 4 seeds, T = 900 s (4.0 CPU-h)

Record before round 1: 144. Round 1 (T = 3,600 s on Kaggle, start 157): cut values 141-148, final 141. A local run
of 900 s with 4 processes makes 45-50 million add events, about 0.3 of a Kaggle run of 3,600 s.

| start | length | end lengths | mean |
|---|---:|---|---:|
| the slowcool result of round 1 (the record now) | 141 | 143 143 144 145 | 143.8 |
| the previous public record | 144 | 148 149 149 152 | 149.5 |
| public November lineage, the round-1 start (`bd31540`) | 157 | 145 146 149 152 | 148.0 |
| our own solver (`b4f0c69`) | 172 | 149 151 152 153 | 151.2 |

- A record given as a start is not kept: the hot phase takes the program apart and the run ends above it, by
  2-4 from the new record and by 4-8 from the previous one. (The engine prints its end state, not the start, when it finds nothing shorter.) This is fleongg's "the record
  is the wrong start", seen directly.
- The start is not forgotten either: the four means differ by up to 7 with a seed standard deviation of 1-3.
- The own-solver start was not better than the public lineage here (151.2 against 148.0), against the round-1
  table (section 1). One puzzle, 4 seeds each: neither result settles it.
- Rough starts reached their final length at 38-92% of the cooling.

### B. How long must a multiplicative cooling be? scored_0270 and scored_0027

Both untried, multiplicative, 32 targets. Start = the queue's start (public November lineage, 11% and 10% above).
Coolings of 200, 400 and 800 s, 4 seeds each (3.1 CPU-h). The host's speed swung by a factor 2 between batches,
so the work done is given in add events, not in seconds.

| puzzle (record, start) | T | add events (millions) | end lengths | mean |
|---|---:|---|---|---:|
| scored_0027 (99, 109) | 200 s | 17-31 | 102 102 102 103 | 102.2 |
| | 400 s | 63-71 | 100 100 101 102 | 100.8 |
| | 800 s | 53-95 | 102 102 102 102 | 102.0 |
| scored_0270 (105, 117) | 200 s | 21-26 | 105 109 110 112 | 109.0 |
| | 400 s | 58-70 | 105 105 109 112 | 107.8 |
| | 800 s | 53-100 | 105 106 110 110 | 107.8 |

- No trend with the length of the cooling: a run with a quarter of the work ends in the same place. On
  scored_0270 one or two seeds of four tie the record at every length; the others end 4-7 above. What decides is
  the seed, so for these puzzles short coolings and more puzzles (or seeds) per hour are the better trade.
- Nothing ended below a record: 4 of the 12 runs on scored_0270 tied it, and the 12 runs on scored_0027 ended 1-4
  above.
- In experiment A (mixed, top cell) the same amount of work left the runs 4-10 above the record, while the
  Kaggle run with three times the work had cut values 0-7 above the old record. That is no clean comparison, but
  it is the reason not to shorten T for the top cell on this evidence.

## 7. The cap and the kill rule (question 4)

- **Lift the "stop after 5 days" cap.** Its reason was that the public would pass the same puzzles. A merged gain
  is by definition below everything public at harvest time, so a rule on merged yield already contains that. What
  the fleet did before slowcool was 0.004-0.016 per CPU-hour, with 0 merged in several rounds in a row.
- **Per group** (L1, L2, L3, ...), cumulative from its first round: after 80 CPU-hours or more, drop the group if
  merged gain / CPU-hours is below 0.03 (2 or fewer in 80 hours). A group between 0.03 and 0.05 gets one more
  round at half its share. This is twice the best rate the old profile ever had.
- **Whole profile:** continue while a round of about 200 CPU-hours merges 6 or more. A round with 5 or fewer: one
  more round on the groups above 0.05 only. Two rounds in a row with 5 or fewer: slots back to "tasks".
- **Round 2 is judged by cell, not as a whole** (section 8): about half of its puzzles are in the ipt 3.9-4.35
  cell and are expected to give almost nothing. A total of 3-5 would not be a reason to stop.
- Keep one number for the lasting value: at each hourly merge, count the slowcool gains whose puzzle has since been
  improved by a public file. If more than half are overtaken within 48 hours, the gross yield overstates what the
  profile is worth and the thresholds above should be doubled.

## 8. Predictions for the round-2 harvest (a check on section 1)

Round 2 = queue positions 45-89. By cell, with the rates of section 1:

| cell | puzzles | expected gain |
|---|---:|---:|
| mixed, ipt 4.6-5 (scored_0621, 0291, 0935, 0673) | 4 | 2-3 |
| shared, ipt 4.35-5 | 12 | 1-5 (unknown family; fleongg's production rows: 1 of 4 puzzles, 6 instructions) |
| independent, ipt 3.9-5, 46-78 instructions | 7 | 0-2 |
| mixed, ipt 3.9-4.35 (3 close starts, 7 far starts) | 10 | 0-1 |
| shared, ipt 3.9-4.35 (10 rule-3 starts, 2 far) | 12 | 0-1 |
| all | 45 | about 7, range 3-12 |

If the two low cells give 3 or more, the ipt 4.35 boundary is wrong and the 6 far-start puzzles at positions 90-95 go back into
the queue. If the shared top cell gives 0 in 12, set its rate to the shared-below-3.9 value and drop the 6 shared
puzzles from L2.

## 9. Files

- `NOTES.md` - this file.
- `scripts/r1table.py` - per-puzzle table of a round from the kernels' stats.json (argument: directory with one
  sub-directory per kernel) -> `data/round1_rows.json`.
- `scripts/r1fit.py` - predictors, phase accounting, early-stop simulation.
- `scripts/fleo.py` - fleongg's production rows, seed rows and traces by start excess, run length, ipt, family.
- `scripts/split.py` - 4 / 4 seed splits (value of more seeds on the same puzzle).
- `scripts/policy.py` - gate and resume rules on round 1 and on fleongg's seed rows.
- `scripts/rerun.py` - normal seed model (overpredicts, kept for the record) -> `data/rerun_value.json`.
- `scripts/pool.py` - pool by cell and status -> `data/pool.json`.
- `scripts/hist.py` - all distinct programs per puzzle from the store's git history -> `data/hist_summary.json`
  (lengths, commits, tags; the full file with programs is not kept in the repo).
- `scripts/plan.py` - groups L1-L5 with starts -> `data/round3_plan.json`.
- `scripts/exp.py` - local experiment runner and reader; `exp/A_0157/`, `exp/B_mult_T*/` hold jobs, logs, traces
  and outputs.
- `bin/anneal` - local engine build (not for the fleet).
