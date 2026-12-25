# Round 18 - bigtheory: why slowcool fails at 200+, what to change, and whether it is worth it

Final version, 25 Dec 2026. Work only in `research/round18/bigtheory/`. Nothing committed, pushed or submitted.
**0 Kaggle API calls.** Local compute: 1 process at nice 10, about 1.2 CPU-h in total (section 6). Engine: fleongg
slowcool, Apache 2.0, `kaggle/engines/slowcool/`, read and included unchanged by my drivers in `scripts/`
(no engine file was edited). No downloads.

Terms: **ipt** = instructions per target at the record. **Need** of a value set = smallest number of registers at
which a scheduler finds an order. **Tightness** of a record = share of its steps that use 47 or 48 registers.
**Tight record** = peak 48 and tightness of 5% or more. **One-shot** program = every value computed once.

## 0. Verdict

1. **The None failure has three layers, and only the first two are about registers.**
   - (a) *Reporting artefact.* At the cut `main` falls back to the old scheduler `Engine::schedule`, which fails on
     sets that `Sched2` places in 48 registers in 0.01 to 3.5 s (3 of 3 tested states of 0840, a puzzle that was
     8 of 8 None on Kaggle). A 3-line change removes these None.
   - (b) *Wide sets.* The walk is register-blind. Near a tight record it drifts to sets of the same size that need
     49 to 53 registers (0312, 0405). 30 times more scheduler time does not lower the need; the engine's Repair
     fixed 4 of 9 in 40 s. **A recompute post-pass fixes all of them at a price of 1 instruction per register over
     48** (11 of 11 overflow cases, need 49-52 -> valid 48-register programs with 1 to 4 extra instructions, checked
     by the repo's referee; `scripts/remat.py`, 0.1 s in Python).
   - (c) *The walk itself.* With (a) and (b) out of the way, the cooling of 0840 at T 900 s stays **6 to 12 above the
     record** and ends 7 above (220 against 213), in states that need only 48 to 50 registers (an in-cell control
     sat 1 above for most of the same schedule; one run each). On Kaggle at T 3,600 s the seeds of
     0207 that did return a program were 6 to 18 above the record at the cut, and 0580 / 0993 only tied theirs.
     Registers are not what holds these runs above the record.
2. **Upside if the fix works: about 0.04 merged per pass at 200+ (range 0 to 0.15), that is 0.01 per Kaggle CPU-h
   (range 0 to 0.03), against 0.06 for the fresh-record class.** One sweep of the 120 puzzles costs about 550 CPU-h
   and should merge about 5 instructions (0 to 18). That does not close the gap to gold (2,410) and by itself does
   not hold silver (the line moves about 25 a day).
3. **The same fix has a larger second market: the 125 tight records of 150-199 instructions** (21,935
   instructions). Slowcool returns programs there, so nobody noticed, but it merged 0 in 27 passes on tight records
   of ipt 5-6 against 5 in 35 passes on loose ones of the same ipt. Expected about 0.10 merged per pass, 0.02 per
   CPU-h, about 12 per sweep (range 0 to 25).
4. **Worth the Kaggle CPU? Yes for idle slots, no as a replacement for anything that pays.** About 400 of the
   440 CPU-h a day are idle or run filler at 0.008. A trial of one kernel (about 9 passes) in the order given in
   section 5 costs nothing else. It should not displace fresh in-cell records.
5. **Recompute ("rematerialisation") is a real, unused degree of freedom** (999 of 1,000 records never recompute a
   value), but in my runs it only converts wide sets into valid programs above the record. It becomes a source of
   gains only if the walk finds sets at least m + 1 below the record that need 48 + m registers. I did not see one
   (0 unfit sets below the record in 5 coolings of 120 to 900 s); bigreg's long runs decide this: read the engine's
   own line `REP unfit N min M` (M below the record is the signal).

## 1. Q1 - is there slack at 200+, and what could a working slowcool take?

### 1.1 Who lowered the 200+ records (history of `store/best.json`, about 400 versions, `scripts/hist2.py`, `q1.py`)

Instructions removed from the 120 puzzles, by week of the commit: 26 Nov 957, 3 Dec 627, 10 Dec 132, 17 Dec 111,
24 Dec (2 days) 4. All of it public since 26 Nov except 2 instructions (`big_rand`); our own tools found nothing
at 200+ in the last month. The 17 Dec week is one event: **22 Dec, 97 instructions on 76 of the 120 puzzles in one
merge (85 steps of 1, 6 steps of 2)**, tagged goodpjw2008 (64 events) and ishankarnick (26). So somebody has a tool
that sweeps this class and takes 1 off two thirds of the puzzles in one go, and little since (3 instructions in 3
days).

Rates over the last 7 / 20 days, all sources:

| class | puzzles | instructions | ipt | last 7 days | last 20 days | slowcool passes to 23 Dec | merged |
|---|---:|---:|---:|---:|---:|---:|---:|
| 125-149 | 95 | 12,935 | 4.57 | 1.28% | 4.63% | 201 | 50 |
| 150-174 | 133 | 21,553 | 5.39 | 0.51% | 3.82% | 64 | 3 |
| 175-199 | 82 | 15,607 | 6.41 | 0.58% | 3.22% | 6 | 2 |
| 200-224 | 61 | 12,649 | 6.69 | 0.33% | 2.91% | 0 | 0 |
| 225-249 | 43 | 10,166 | 8.09 | 0.44% | 3.28% | 0 | 0 |
| 250+ | 16 | 4,101 | 8.07 | 0.49% | 3.53% | 0 | 0 |
| tight records, all lengths | 242 | 47,767 | | 0.47% | 3.36% | | |
| loose records of 125+ | 189 | 29,357 | | 0.86% | 4.34% | | |

- Slack exists: the class still loses 0.4% a week to public tools (about 110 instructions), with no sign of a floor,
  and the leaders sit 2.0% (gold) to 4.0% (#1) below our total. Under 125 instructions the records barely move
  (0.16% a week), so that deficit probably sits in the 77,000 instructions of the larger puzzles: 3 to 6% of them,
  which for the 200+ class would be **800 to 1,700 instructions of slack to the top of the board** (an inference
  from totals; nobody publishes the leaders' per-puzzle lengths).
- Published lengths below ours (round 17 length files, teams at 123.9k to 124.3k): 18 puzzles of 200+, 26
  instructions (200-224: 16, 225-249: 8, 250+: 2). Small, and from teams behind the frontier.
- Tight records fall at about half the weekly rate of loose ones (0.47% against 0.86%). The public tools are
  slower there too, but not blind.

### 1.2 What slowcool did on first contact with the neighbouring classes (round 17 scdata, 837 passes)

Split of the T 3,600 s passes by how tight the record is (my `rec.json` joined to `passes.json`; tightness is that
of today's record, not of the record at the time of the pass):

| cell | passes | merged | merged per pass | CPU-h | merged per CPU-h | end minus record, median |
|---|---:|---:|---:|---:|---:|---:|
| ipt 3.9-5, loose (under 5% of steps at 47+) | 260 | 64 | 0.25 | 1,166 | 0.055 | +1 |
| ipt 3.9-5, tight | 5 | 0 | 0 | 13 | 0 | +4 |
| ipt 5-6, loose | 35 | 5 | 0.14 | 105 | 0.048 | +4 |
| ipt 5-6, tight | 27 | 0 | 0 | 69 | 0 | +6 |
| ipt 5-6, record peak 48 | 31 | 0 | 0 | 79 | 0 | +6 |
| ipt 6+, loose (small puzzles) | 6 | 0 | 0 | 18 | 0 | +3 |
| gap puzzles of 184-239 on 24 Dec (p13, p14) | 8 | 0 | 0 | 41 | 0 | None or tie |

Two effects, both visible:
- **Tightness.** At equal ipt, loose records pay 0.14 per pass and tight ones 0 in 27 (Poisson chance of 0 at the
  loose rate: 2%). The loose ipt 5-6 cell pays 0.048 per CPU-h, nearly the in-cell rate. This is the hidden
  blocked class of section 4.
- **ipt.** On loose records the yield per pass halves from ipt 4.4 to 5.4 (0.25 -> 0.14) and is 0 of 6 above 6.
  Every 200+ puzzle is at ipt 6.4 to 8.3.

### 1.3 Expected gain if slowcool worked at 200+

Assume the fix makes a tight record behave like a loose one of the same ipt, and extend the ipt trend (factor 0.5
per unit, two points only):

| class | puzzles | ipt | merged per pass | per CPU-h (4.5 CPU-h a pass) | one sweep |
|---|---:|---:|---:|---:|---:|
| tight 150-199 | 125 | 5.4-6.4 | 0.10 (0 to 0.2) | 0.022 | 12 (0 to 25), 560 CPU-h |
| 200-224 | 61 | 6.7 | 0.06 (0 to 0.15) | 0.013 | 4 |
| 225+ | 59 | 8.1 | 0.025 (0 to 0.15) | 0.005 | 1.5 |
| **all 200+** | **120** | | **0.04 (0 to 0.15)** | **0.01 (0 to 0.03)** | **5 (0 to 18), 550 CPU-h** |

- The low end (0) is the case seen in my own runs: valid programs, all above the record (layer c).
- The high end is the loose ipt 5-6 rate with no ipt penalty, on the argument that no value-set walker of ours has
  searched these puzzles and the 22 Dec batch shows shallow slack on two thirds of them.
- Repeats pay only right after a gain (scdata: 0.27 per pass, then 0.005), so a second sweep adds about a third.
- Compared with 0.06 per CPU-h: 6 times worse at the centre. Compared with idle (0) or filler (0.008): equal or
  better. The fresh-record class uses about 40 CPU-h a day; the other 400 are free.

## 2. Q2 - why 200+ value sets do not fit 48 registers

### 2.1 What the code does (engine.h 367-522, sched2.h, repair.h, gc_inc.h, gcg.cpp main, runner.py SlowCool)

- The walk is over **value sets**; energy = set size. A set of n values is a one-shot program of n instructions.
  Registers are looked at only when a pruned state is shorter than the best valid program (`endCycle` -> `place`
  = `Sched2::run` 1.0 s; `shrinkCopy` 0.1 s) and at the end (`finish` -> `Repair::run` over the saved "raw" sets:
  30 s at the cut, 300 s at the end, for all sets together).
- At the cut the runner kills the engine and runs `--finish 1`. `finishFromCk` sets `best` to the start length, so
  `endCycle` calls `place` only if the cut state is **shorter than the start**. It was not in any of my runs at
  200+ (the cut state of 0840 is 9 above). `bestProg` stays empty and `main` runs
  `w->schedule(endProg, 6, 250000) || w->schedule(endProg, 30, 1000000)`: the old scheduler (random closure order,
  full O(n) re-evaluation per move, cost 16 x overflow + near). If it fails the output is a bare set and the
  runner reports None.
- `Sched2` (cone-greedy start, windowed annealing) is much stronger, but `main` does not use it there, and its own
  run tries the position hints only on its second attempt.

### 2.2 Measurements

**Records** (`scripts/rec.py`, all 1,000; live count per step computed like the engine's `schedCost`):

| record length | n | ipt | recomputed values | records at peak 48 | steps at 48 | steps at 47+ | steps at 44+ | mean live |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 100-124 | 244 | 3.60 | 0 | 0% | 0.0% | 0.0% | 0.4% | 23.7 |
| 125-149 | 95 | 4.57 | 0 | 6% | 0.2% | 0.8% | 3.6% | 27.4 |
| 150-174 | 133 | 5.39 | 0 | 59% | 3.0% | 9.2% | 23.7% | 32.2 |
| 175-199 | 82 | 6.41 | 0 | 69% | 5.5% | 15.9% | 36.5% | 34.7 |
| 200-224 | 61 | 6.69 | 0 | 88% | 10.0% | 25.4% | 49.3% | 36.8 |
| 225-249 | 43 | 8.09 | 0 | 97% | 9.6% | 30.5% | 58.9% | 38.5 |
| 250+ | 16 | 8.07 | 1 (scored_0051) | 100% | 11.9% | 34.1% | 61.1% | 38.9 |

- Every record but one is one-shot, so the records are exactly what slowcool searches, and they exist at 48:
  **nothing is intrinsically infeasible at the record.** The minimum need of the record's value set is 48 or less
  by construction. (I have no useful lower bound for other sets: minimum registers of a DAG is NP-hard, and the
  min-cut bound I considered is trivial here. All statements about other sets are empirical upper bounds from
  three schedulers.)
- The constraint is **binding**: at 200+ a quarter to a third of all steps sit at 47-48 and half within 4 of the
  limit. The records are optima of the constrained problem. The engine minimises the unconstrained one.
- Why: about 30 targets and 3 to 4 starts give a trunk of shared helpers plus one private chain per target. A
  chain needs 1 to 2 transient registers (its Sethi-Ullman number), so peak ~ shared values alive at once + 2.
  More sharing means fewer instructions and more values alive: at ipt 3 to 4.5 the mean live count is 24 to 27,
  at ipt 6.5 to 8 it is 37 to 39 with peaks at the limit.

**Tightness predicts the Kaggle None counts better than length does:**

| puzzle | record | tightness | None at the cut (of 8) |
|---|---:|---:|---:|
| 0993 | 191 | 8% | 0 |
| 0964 | 184 | 9% | 1 |
| 0580 | 203 | 12% | 0 |
| 0207 | 209 | 24% | 4 |
| 0840 | 213 | 29% | 8 |
| 0581 | 236 | 40% | 8 |
| 0992 | 239 | 41% | 8 |
| 0748 | 212 | 52% | 8 |

Of the 120 puzzles of 200+, 18 are under 15%, 19 at 15-25%, 83 above 25%.

**Schedulers on the record's own set** (`scripts/probe.cpp`, 38 records of 111-259, `data/probe_rec.log`): the old
scheduler with the record's order as hint places 37 of 38 in under 0.1 s (it fails on 0051, the record with the
recomputed value). `Sched2` cold places 35 of 38 in 1 s and stops at 49 on 0146 (244), 0051 (259), 0269 (256):
its cold start is already marginal at 250+ on sets known to fit.

**States of the walk** (`scripts/traj.cpp`: the unchanged engine cooled in slices from the record, the pruned
state probed after each slice; need = smallest R at which `Sched2` succeeds in 0.3 s):

| run | pruned size minus record along the cooling | need along the cooling | old scheduler (stage 1) |
|---|---|---|---|
| 0037 (182, tightness 7%), T 150 s, first 7 of 10 slices | +2 +3 +2 +2 +2 +2 +2 | 48 throughout | ok |
| 0159 (200, 25%), T 120 s | 0 0 0 0 +1 0 | 48 throughout | ok |
| 0312 (232, 15%), T 120 s | +1 +3 +2 +1 +1 0 | 51 52 53 50 50 51 | fails 6 of 6 |
| 0405 (256, 19%), T 120 s | 0 0 0 0 0 0 | 51 52 52 52 49 48 | fails 6 of 6 |
| 0840 (213, 29%), T 900 s | +8 +12 +8 +9 +6 +7 +7 +7 +7 +7 | 48 49 48 48 48 49 49 48 50 49 | fails 10 of 10 |
| 0605 (144, 0%, in-cell control), T 900 s, 5 slices | +6 +1 +1 +1 +5 | 48 throughout | ok |

- 0312 / 0405: within 20 s the walk sits on sets of the record's size that need 51 to 53. `Sched2` with 10 s
  instead of 0.3 s: still 50 to 52 on 9 of 10 (`data/probe2_v.log`). The engine's `Repair` (40 s per set) fits 4 of
  those 9 (all on 0405, in 1 to 5 s, at the record length) and 0 of 5 on 0312. So these sets are wide, not badly
  scheduled, and the repair that exists is too slow for the 30 s the cut gives to all sets together.
- 0840: the states are 6 to 12 above the record and fit 48 or need 49-50. `Sched2` places the 48 ones in 0.01 to
  3.5 s; **the fallback of `main` fails on all 3 tested, both stages, 22 s each** (`scripts/probe3.cpp`). These
  None are the artefact of layer (a).
- Control (0605, a puzzle slowcool gained on): 1 above its record from 40% to 80% of the cooling, against 6 to 9
  above for 0840 over the same stretch. Its last slice ended 5 above, so the current state of this driver moves by
  several instructions between slices (the driver reports the state, not the engine's best-so-far); read the
  0840 figure as "6 to 9 above for most of the run", from one run. Layer (c) rests as much on the Kaggle results
  (0207, 0580, 0993) and on the +4 to +6 medians of section 1.2 as on this run.
- No run produced an unschedulable set below the record (`unfit 0`), at T 120 to 900 s.

**Recompute post-pass** (`scripts/remat.py`, input = `Sched2`'s best order when it fails at 48, dumped by
`scripts/probe2.cpp`): while some step needs more than 48, choose a value x with two consecutive uses t < u and an
overflow step in [t, u), and a derivation (p, q) of x among all its derivations in the set whose operands exist
before u; insert x' = p op q just before u and move the uses from u on to x'; keep the candidate that lowers the
total overflow most.

| sets | need before (peak of Sched2's best order) | recomputed values needed | result |
|---|---|---|---|
| 0312, 5 sets of 232-234 | 50, 50, 51, 51, 52 | 2, 2, 3, 3, 4 | valid programs of 235-238 (record 232) |
| 0405, 4 sets of 256 | 50, 52, 52, 52 | 3, 4, 4, 4 | valid programs of 259-260 (record 256) |
| 0840, 2 sets of 220 | 49, 49 | 1, 1 | valid programs of 221 (record 213) |

10 of 11 at exactly one instruction per register over 48, one at one more. All 14 emitted programs (these 11 and 3
that needed no recompute) pass the repo's `referee` (`scripts/refcheck.py`, function text taken from
`kaggle/runner.py`). It works because at the peak 46 of the 48 live values are idle, and most of them are
long-lived helpers whose operands (starts, other hubs) are still alive at their next use.

### 2.3 Answer

- Not intrinsic at the record. The scheduler is not the main problem either, with one exception: the fallback in
  `main` (layer a).
- The engine samples the wrong region: sets that are as short as the record but wider (layer b). With the
  recompute post-pass the price of width is 1 instruction per register, so this layer costs 1 to 4 instructions,
  not a None.
- What remains is that the walk does not get below these records in the time given (layer c). That is the ipt
  effect of section 1.2 and no scheduler change touches it.

## 3. Design: ranked changes, with the cheapest decisive experiment for each

| rank | change | cost | expected effect | decisive experiment |
|---|---|---|---|---|
| 1 | **F0: `main` fallback -> `place` (Sched2, 5 s) before the old scheduler** | 3 lines | removes the None of layer (a): cut states of the 0840 kind | `bin/probe3` on cut states: done, 3 of 3 |
| 2 | **F1: recompute post-pass when `Sched2` fails at 48** (in `main`, `endCycle`, `shrinkCopy`, `finish`, before Repair) | about 60 lines of C++ (port of `remat.py::run`) | every state gets an honest length c + m; no None; raw sets below the record become programs at once | done in Python: 11 of 11. In the engine: 0 None on 8 seeds of 0992 / 0748 at the cut |
| 3 | **F2: `Sched2::run` tries the hint order first** (t = 0 instead of t % 4 == 1), with the stored derivations as in `Repair::warmInit` | 5 lines | fewer false failures at 250+ (3 of 5 record sets failed cold) | `bin/probe` on the 16 records of 250+: all 48 in 1 s |
| 4 | **F3: rank and keep by c + m.** `best`, `bestSet`, the cut value and the raw list use the post-pass length | small, after F1 | the B phase resumes the right seeds; a set 3 shorter that needs 50 is kept as a gain of 1 | count passes where the kept seeds change |
| 5 | **S5: a pass shape for hard walks** (record start for all seeds, T 3,600 s or more, fewer puzzles) | config | addresses layer (c), the part that decides gains | bigreg K2: end length against record on 3 puzzles |
| 6 | **S3: register pressure in the walk** (energy c + mu x overflow of the profile in `posv` order, mu rising as s falls; or the cheaper "projected walk": every 1-2% of the cooling prune a copy, schedule, post-pass, and roll back if c + m got worse by more than 2) | 1 to 2 days | only useful if runs with F0-F3 end on wide sets (m of 3 or more) rather than on long ones | share of end states with m >= 3 after F0-F3. In my runs the end states had m 0 to 1 (0840) and 2 to 4 (0312, 0405 at 120 s) |
| - | Stronger cold scheduler (Sethi-Ullman order inside cones, look-ahead list scheduling) | days | none expected: 10 s of `Sched2` does not lower the need of wide sets | not needed |

Notes on theory, for whoever implements:
- **Sethi-Ullman / list scheduling.** For a tree the optimal order evaluates the child with the larger register
  number first; `Sched2::emit` already does "bigger undone subtree first" and `coneGreedy` picks the target whose
  cone changes the live count least. For DAGs with shared hubs the need is set by the hubs' spans, which no
  ordering of private chains changes. That is why more scheduler time does not help on wide sets.
- **Rematerialisation trade-off.** Recomputing x costs 1 instruction and frees 1 register over a gap between two
  uses of x, if its operands are alive at the later use. In pebbling terms this is the step from one-shot pebbling
  to pebbling with re-pebbling. The trade is 1 for 1 here because the overflow comes in a few windows and long idle
  hubs with live operands are plentiful (mean live 37 to 39, 2 used per step). Expect the price to rise above 1
  per register beyond m of about 5 (no data there).
- **Register pressure as energy.** With F1 the true objective is length = c + m(V), m ~ max(0, need - 48). The
  current engine uses multiplier 0 during the walk and infinity at the end. The post-pass makes the multiplier 1,
  which is small: a walk at multiplier 1 is almost the present walk. So S3 is not the lever I expected at the start
  of this round; F1 + F3 capture most of it without touching the inner loop.
- A queue predictor comes for free: tightness of the record (`data/rec.json`, field n47 / len). Under 15%: the
  unchanged engine ran clean or nearly (0, 0 and 1 None of 8 on 3 Kaggle passes). Above 25%: needs F0 + F1.

## 4. Q3 - other classes where our tools are structurally blocked

- **Tight records of 150-199: yes, the same blockage, hidden.** 125 puzzles, 21,935 instructions (150-174: 70,
  175-199: 55). Few None there, so the passes looked like ordinary failures: 0 merged in 27 tight passes at
  ipt 5-6 against 5 in 35 loose ones. With F1 + F3 these become the best new targets we have (lower ipt than
  200+). Others do search them: public tools take 0.5% a week there. Not private, but ours to take first where a
  pass lands.
- **Programs with recomputation: a class no value-set engine can represent.** 1 of 1,000 records has one
  (scored_0051, value 16003 computed at steps 17 and 129, from ishankarnick's file). It matters only where the
  record is tight (242 puzzles, 47,767 instructions, 39% of the score). Whether shorter programs exist in this
  class is open (verdict item 5).
- **Division-heavy and small value_limit puzzles: saturated, not blocked.** Division share of 10% and more: 27
  puzzles, 514 instructions, 0 change in 20 days by anyone. value_limit under 10^6: 32 puzzles, 418 instructions,
  0 change. The engine handles exact division and the limit (u128 checks). Nothing to gain.
- **Multiplicative family of 100-150: 9 puzzles, 925 instructions, 0.32% in 20 days.** Saturated.
- **Engine caps:** `MV` = 512 values per set, longest record 264: no cap is hit.
- **ipt 6+ as such** (private chains of 6 to 8 steps per target): slowcool adds only values that at least two
  pairs of members produce (`pt.cand`, count 2 or more), so long private chains change only through rebuild moves.
  0 gains in 6 loose passes at ipt 6+ is too little to call it blocked, but this is the likely mechanism of layer
  (c). It is a weakness of the move set, not of registers; 201 puzzles (41,652 instructions) have ipt 6 or more,
  and the public tools take 0.45 to 0.57% a week from them, so others can search them.

## 5. Recommendations, ranked

1. **bigreg: F0 + F1 + F2 + F3 in that order** (section 3). F0 and F1 together should end the None. Use
   `scripts/remat.py` as the reference implementation and `scripts/refcheck.py` as the check.
2. **Read `REP unfit N min M` in every long local run.** M below the record on any 200+ or tight puzzle means the
   recompute class can pay; then F3 is urgent. If M is never below the record, layer (c) rules and the class
   stays marginal.
3. **Trial on Kaggle only after a local pass with the patched engine returns a length on every seed:** one idle
   kernel, T 3,600 s, record start, in this order: tight 150-199 records with the lowest ipt first (5.0 to 5.8),
   then 200-224 by ascending ipt. Skip 225+ (ipt 8) until something below pays. Stop rule: 0 merged in 20 passes
   (about 90 CPU-h; expected 1.5 to 2 at the central rate, so 0 has a chance of about 20% even if the estimate
   holds; a second kernel is justified only if at least 25% of the passes end at or below the record).
4. **Queue rule now, without any patch:** tightness under 15% runs clean on the unchanged engine. 18 puzzles of
   200+ and 135 of 150-199 qualify; 0580, 0993 and 0964 were of this kind (two ties, no gain), so expect the low
   rate of section 1.2, not a new source.
5. Do not build S3 or a better scheduler before 1 to 3 have run.

## 6. Compute, files, licences

- Compute (1 process, nice 10, CPU time): traj 150 s partial 4 min, traj 120 s x 3 puzzles 22 min, probe2
  9 min, traj 900 s on 0840 plus one slice of 0581 17 min, probe3 1 min, control traj 900 s on 0605 about 16 min,
  probes and Python about 3 min. **About 1.2 CPU-h.** Kaggle API calls: 0.
- Scripts (ours): `rec.py` (record facts -> `data/rec.json`), `hist2.py` (record history -> `data/changes.json`),
  `q1.py`, `q1b.py`, `q3.py` (tables), `mksets.py`, `mkjobs.py`, `probe.cpp`, `probe2.cpp`, `probe3.cpp`,
  `traj.cpp` (drivers that include the engine headers unchanged), `remat.py` (post-pass + exact check),
  `refcheck.py` (repo referee). Binaries in `bin/`. Logs in `data/`.
- Sources: fleongg slowcool, Apache 2.0 (`kaggle/engines/slowcool/LICENSE`). Round 17 scdata and forensics data
  (ours; the length files behind `gaps.json` are CC0). The fleet log of the teammate branch (ours).
- Limits of this work: 5 coolings on 5 puzzles, all much shorter than a Kaggle pass (120 to 900 s against
  3,600 s); the tight / loose split rests on 62 passes at ipt 5-6 and uses today's tightness; the ipt
  extrapolation rests on two points; the recompute price on 11 sets from 3 puzzles. The upside range is wide for
  that reason.
