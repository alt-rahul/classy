# Round 17 - what the slowcool data says about the recipe (direction "scdata")

Written under `research/round17/scdata/` only. Nothing committed, pushed, submitted or sent to Kaggle; 0 Kaggle API
calls. Input: a read-only extract of `origin/claude/teammate-fleet` at 494f098 (23 Dec 14:25 UTC, store total
123,824) in `tmp.HODHcLh9GP/`, the record history from 349 git versions of `store/best.json` (HEAD and the teammate
branch, `scripts/hist.py`), fleongg's experiment tables (Apache 2.0, read as data with `python3 -I`), and one local
experiment (section 6). Engine: fleongg slowcool, Apache 2.0, `kaggle/engines/slowcool/`.

Terms: **ipt** = instructions per target at the record. **Pass** = one puzzle in one kernel. **Cut value** = length
of a seed at the 40% cut (after the finish step). **A phase** = all seeds to the cut, **B phase** = the kept seeds
from the cut to the end. **In-cell** = ipt 3.9 to 5. **P layout** = two starts, seeds split half and half: start 0 =
the record before the last change, start 1 = the record itself, on a record that a public source lowered.
**Kernel gain** = record at launch minus best at the end. **Merged** = what reached the store (the public can get
there first while the kernel runs). CPU-h = engine process time from the `runs` list of stats.json, which equals the
fleet's `cpu_s` (checked for every kernel).

Data set: **69 slowcool kernels, 837 passes, 2,467 CPU-h, kernel gain 96, merged 88** (the fleet's own
`gain_store` sums to 88 as well, kernel by kernel). Overall 0.036 merged per CPU-h.

## 0. Verdict

**No 2x lever.** Nothing in 837 passes supports a change of recipe or of puzzle selection that doubles merged
instructions per CPU-h on what is still available. The reasons, each with numbers below:

1. **The pass structure is already near its best.** Replaying cheaper rules on the recorded seed values: no B phase
   x0.93 (90% interval x0.82-1.03), keep 1 x1.00, resume only seeds at or below the record x0.99 to x1.08. The
   best rule ("keep 2, resume only if the cut value is at or below the record") is worth **+8% on the P layout**
   (x1.06-1.11) and nothing elsewhere. Section 2.
2. **Fewer seeds per puzzle do raise the yield per CPU-h (1 seed x1.4, 2 seeds x1.3 overall; x1.8 to x2.2 in the
   recent in-cell passes), but only by spending puzzles 4 to 8 times faster**, and puzzles are what has run out:
   0 never-passed puzzles are left in-cell. Section 2 and 4.
3. **The fleet is limited by supply, not by CPU.** The only class above 0.05 per CPU-h today is a fresh public
   record in-cell from the record start (0.070 under 24 h, 0.045 at 24-72 h, 0 in 10 passes at 72 h and more).
   The public lowers about 10 in-cell records a day (3 to 34). At 3.7 CPU-h a pass that is about 40 of the
   440 CPU-h a day the five slots have. The other 90% runs filler at 0.008 per CPU-h (4 merged in 496 CPU-h
   since 21 Dec). Section 4.
4. **No cell reaches 0.12 with puzzles left.** The cells that measured 0.10-0.14 (first passes at ipt 4.35-5 on
   records 72-168 h old) were the first rounds; their lower 90% bounds are 0.05-0.06 and they have 0 untried
   puzzles. Section 4.
5. **The record start is the better start (per seed 3.5% against 0.6% below the record at the cut, 14 passes to 3
   on the passes where only one start scored), but at equal CPU "all seeds from the record" beats "half and half"
   by only x1.2 to x1.3 (interval x0.6-1.8 and x1.02-1.51), and by x0.96 on the P passes proper**, because
   record seeds repeat each other on the same puzzle. Section 3.
6. Cooling time: in the cells where T was varied (ipt under 3.9) the share of seeds below the record does not
   depend on T between 1,200 and 3,600 s, so T 1,200 s is 2 to 3 times cheaper per hit there, but that cell pays
   0.02 per CPU-h at best and is nearly used up.
7. **One positive side result (local experiment, section 6): from the record start on a soft in-cell record, a
   cooling 4 times shorter put as many seeds below the record (5 of 24 against 2 of 12 at full length; 8 times
   shorter: 2 of 16).** Per CPU-h of the P class that is a factor 3 to 5 if it holds on Kaggle. It does not double
   the fleet, because P is limited by the number of fresh records and not by CPU; what it buys is a harvest after
   1 hour instead of 8 (a quarter of the P kernel gains were lost to the public in that time) and a cheap probe of
   fresh records above 5 per target. Worth +1 to +3 merged a day if it holds, on small numbers. Proposed as a
   pre-pass, not as a replacement (section 5, item 5).

What is worth doing anyway (small, all under +10% of the fleet's gain):
- P items: keep 8 seeds, 4 + 4, keep 2, **`resume_above: 0`** instead of 2 (+8% yield on P).
- Do not go back to 16 seeds on P while there is other P work: 8-seed P passes gave 0.29 merged per pass, 16-seed
  ones 0.30, at twice the CPU.
- Serve fresh in-cell records first and fast: every in-cell record lowered by the public in the last 24 h, newest
  first, at most 4 per kernel so that the harvest comes in under 4 h (4 of 16 in-cell P kernel gains were lost to
  the public during 7 to 11 hour kernels).
- Filler order when no P item is left: P on 24-72 h in-cell records, then fresh records at 5-6 per target
  (0.023), then the never-passed puzzles at 5-6. Stop repeats on unchanged records (0 merged in 10 P passes on
  records 72 h and older; 1 in 27 on "gained once, then not").

- Add the short pre-pass of section 5, item 5, as a test.

Expected total with these changes: about the same 8 to 12 merged a day as now, P contributing 3 to 4 of them;
with the pre-pass, if it holds, 1 to 3 more.

## 1. Where the gains came from (question 1)

`scripts/build.py` (one row per pass, `data/passes.json`), `scripts/tab.py` (`data/tab.log` has every table with
the full distribution of best minus record). Columns: n passes, hits = passes with best below the record, merged
instructions, CPU-h, merged per CPU-h, merged per pass.

Distribution of (best at the end) - (record at launch), all 837 passes: -3 or lower 6, -2 16, -1 44, 0 439, +1 132,
+2 35, +3 31, +4 or more 134. So 52% of all passes end exactly on the record and 8% below it.

| split | n | hits | merged | CPU-h | merged per CPU-h | per pass |
|---|---:|---:|---:|---:|---:|---:|
| CPU T 3,600 s | 392 | 47 | 68 | 1,654 | 0.041 | 0.17 |
| CPU T 2,400 s | 119 | 5 | 6 | 298 | 0.020 | 0.05 |
| CPU T 1,200 s | 129 | 3 | 3 | 168 | 0.018 | 0.02 |
| GPU host T 3,600 s | 27 | 7 | 6 | 108 | 0.055 | 0.22 |
| TPU T 1,200 s | 170 | 4 | 5 | 240 | 0.021 | 0.03 |
| mixed | 253 | 34 | 46 | 967 | 0.048 | 0.18 |
| shared | 323 | 19 | 27 | 862 | 0.031 | 0.08 |
| multiplicative | 179 | 8 | 8 | 418 | 0.019 | 0.04 |
| independent | 82 | 5 | 7 | 220 | 0.032 | 0.09 |
| ipt under 3.9 | 483 | 17 | 19 | 1,068 | 0.018 | 0.04 |
| ipt 3.9-4.35 | 81 | 12 | 13 | 410 | 0.032 | 0.16 |
| ipt 4.35-5 | 194 | 34 | 51 | 784 | 0.065 | 0.26 |
| ipt 5-6 | 72 | 3 | 5 | 185 | 0.027 | 0.07 |
| ipt 6 and more | 7 | 0 | 0 | 20 | 0 | 0 |
| first pass on the puzzle | 640 | 36 | 54 | 1,512 | 0.036 | 0.08 |
| repeat, the pass before gained | 59 | 13 | 16 | 293 | 0.055 | 0.27 |
| repeat, gained earlier but not in the pass before | 27 | 1 | 1 | 222 | 0.005 | 0.04 |
| repeat, never gained | 111 | 16 | 17 | 440 | 0.039 | 0.15 |
| first start under 3% above the record | 159 | 14 | 17 | 519 | 0.033 | 0.11 |
| first start 3-7% above | 102 | 2 | 2 | 287 | 0.007 | 0.02 |
| first start 7-10% | 114 | 14 | 24 | 310 | 0.077 | 0.21 |
| first start 10-16% | 256 | 24 | 27 | 786 | 0.034 | 0.11 |
| first start 16-30% | 167 | 12 | 18 | 448 | 0.040 | 0.11 |
| first start 30% and more | 39 | 0 | 0 | 117 | 0 | 0 |
| public record, under 24 h old at launch | 68 | 9 | 11 | 278 | 0.040 | 0.16 |
| public record, 24-72 h | 63 | 6 | 9 | 214 | 0.042 | 0.14 |
| public record, 72-168 h | 78 | 10 | 21 | 260 | 0.081 | 0.27 |
| public record, older than 168 h | 544 | 26 | 28 | 1,231 | 0.023 | 0.05 |
| our own slowcool record, under 24 h | 53 | 13 | 16 | 307 | 0.052 | 0.30 |
| our own slowcool record, 24-72 h | 18 | 0 | 0 | 134 | 0 | 0 |
| 8 seeds | 785 | 58 | 78 | 1,991 | 0.039 | 0.10 |
| 16 seeds | 46 | 8 | 10 | 335 | 0.030 | 0.22 |
| 64 seeds | 6 | 0 | 0 | 142 | 0 | 0 |
| launched 18 Dec | 90 | 19 | 32 | 402 | 0.080 | 0.36 |
| 19 Dec | 279 | 21 | 22 | 633 | 0.035 | 0.08 |
| 20 Dec | 236 | 11 | 16 | 564 | 0.028 | 0.07 |
| 21 Dec | 50 | 2 | 2 | 298 | 0.007 | 0.04 |
| 22 Dec | 166 | 11 | 13 | 512 | 0.025 | 0.08 |
| 23 Dec (harvested so far) | 16 | 2 | 3 | 58 | 0.052 | 0.19 |

Reading:
- **ipt is still the main axis.** 4.35-5 pays 0.065, 3.9-4.35 half of that, under 3.9 a quarter (76% of those
  passes end exactly on the record), 5 to 6 0.027 (68% of those passes end 4 or more above the record).
- **CPU against TPU, T 1,200 against 3,600 s:** the rows differ by cell, not by machine. The TPU and the T 1,200 /
  2,400 s CPU kernels ran only ipt under 3.9; within that cell all of them sit at 0.02 (section 2, last table).
- **The first-start offset has no usable trend** (the 3-7% hole is the rule-3 starts on low-ipt puzzles, the 7-10%
  peak is the round-1 top cell). Starts 30% and more above: 0 in 39.
- **Record age** from a rough start: the 72-168 h peak is the round-3 and round-4 first passes in the best cell,
  as r8fresh found. The age effect that is real belongs to the record start (section 3).
- **Earlier passes:** a repeat pays only right after a gain (0.055) and then stops: 0.005 once a pass in between
  failed. By day: repeats from our own record gave 0.145 per CPU-h on 19 Dec, 0.060 on 20 Dec, 0.008 on 21 Dec,
  0.023 on 22 Dec.
- **Who lowers our gains later:** of 58 merged passes, 6 were lowered again by a public source (all first passes
  of 18 Dec, all within 24 h: the public jump of 19 Dec). None of the 25 merged repeat and P passes has been
  overtaken so far (P gains are 17 h old on average, so that is not final).

By the best cut value of the pass (this is known only after the A phase):

| best seed at the cut | n | hits | kernel gain | CPU-h | kernel gain per CPU-h |
|---|---:|---:|---:|---:|---:|
| below the record | 54 | 54 | 80 | 235 | 0.340 |
| on the record | 422 | 10 | 13 | 1,142 | 0.011 |
| 1 above | 142 | 1 | 2 | 491 | 0.004 |
| 2 above | 45 | 0 | 0 | 173 | 0 |
| 3 above | 34 | 1 | 1 | 127 | 0.008 |
| 4 or more above | 140 | 0 | 0 | 298 | 0 |

54 of the 66 gaining passes (80 of 96 instructions) already had a seed below the record at the cut.

## 2. Does the cut value allow a cheaper pass? (question 2)

### Replay method (`scripts/replay.py`, `scripts/boot.py`)

Per pass the data holds every seed's cut value, which start it used, and the end value of each resumed seed. A
seed's A cost is the pass's A CPU divided by its seeds, a resumed seed's B cost is the pass's B CPU divided by the
seeds resumed. A recipe "n seeds, keep k, resume only if cut <= record + x" is replayed as the expectation over
all subsets of n of the recorded seeds (random 400 when there are too many): the best k of the subset are resumed
if the rule allows; a seed that was resumed in reality gets its recorded end value, one that was not keeps its cut
value (conservative for recipes that resume other seeds than reality did). Reheat CPU (6 CPU-h in total, 0 gains)
is dropped. Intervals: bootstrap over passes, 90%. What cannot be replayed: a cut earlier than 40% and another T,
because no value before the cut is recorded.

| recipe | all 837 passes: gain kept / CPU used / yield vs as run | T 3,600 s in-cell (265) | P in-cell (41) |
|---|---|---|---|
| as run | 96 / 2,467 CPU-h / 0.039 | 72 / 1,179 / 0.061 | 16 / 254 / 0.063 |
| all recorded seeds, no B phase | 0.76 / 0.82 / x0.93 (0.82-1.03) | x0.94 (0.81-1.06) | x0.88 (0.59-1.07) |
| all recorded seeds, keep 1, resume only if cut <= record | 0.89 / 0.89 / x1.00 (0.91-1.07) | x1.02 (0.91-1.12) | x0.97 (0.80-1.11) |
| all recorded seeds, keep 2, resume only if cut <= record | x0.99 (0.93-1.05) | x1.04 (0.94-1.12) | **x1.08 (1.06-1.11)** |
| all recorded seeds, keep 2, resume only if cut <= record + 1 | x0.97 (0.93-1.01) | x1.03 (0.97-1.08) | x1.04 (1.03-1.06) |
| 4 seeds, keep 1, resume only if cut <= record | 0.54 / 0.45 / x1.21 | 0.52 / 0.39 / x1.32 | 0.44 / 0.28 / x1.56 |
| 2 seeds, keep 1, resume only if cut <= record | 0.31 / 0.24 / x1.28 | 0.29 / 0.20 / x1.42 | 0.26 / 0.14 / x1.79 |
| 1 seed, no B phase | 0.14 / 0.10 / x1.40 | 0.13 / 0.09 / x1.40 | 0.12 / 0.06 / x1.82 |

(The 8-seed rows of `data/replay.log` cap 16- and 64-seed passes at 8 seeds, so they mix two effects; the rows
above keep the number of seeds as run.)

- **The B phase pays its way and no more.** At the cut: 73 of the 96 instructions in 2,017 CPU-h (0.036 per
  CPU-h). B phase: 23 in 445 CPU-h (0.052). Dropping it loses 24% of the gain for 18% of the CPU.
- **Which resumed seeds pay:** 552 resumed seeds sat on the record at the cut, dropped by 0.01 on average and
  made 11 of the B gains in 192 CPU-h (0.057 per CPU-h, mostly ipt under 4.35, where seeds sit on the record). 298
  sat 1 above: 1 gain in 122 CPU-h. 2 or more above: 2 gains in 89 CPU-h. So `resume_above: 0` saves the 211
  CPU-h (8.5% of everything) that returned 3 instructions; on the P layout that is the +8%.
- **Keep 1 instead of 2** gives up 12 to 15% of the gain for 10 to 14% of the CPU: no change.
- **Fewer seeds per puzzle:** the yield per CPU-h rises steadily as seeds per puzzle fall, because a second seed
  below the record on the same puzzle adds little (8 seeds on one puzzle make about two thirds of the gain at the cut that 8 single seeds on 8
  puzzles would make). This is a real x1.3 to x1.8, but it is paid in puzzles: the same CPU needs 4 to 8 times
  as many puzzles of the same quality. With an empty pool this lowers the gain per day. It would be the right
  recipe only if a large fresh cell opened (then: 2 seeds per puzzle, no gate, resume only at or below the record).
- **An earlier cut** can only be judged on fleongg's 96 uninterrupted traces (12 puzzles x 8 seeds, rough
  starts, `cooling_traces.csv`): the seed that is best at 20% of the cooling is the best at the end on 6 of 12
  puzzles (mean loss 0.83 instructions), at 30% on 11 of 12 (0.08), at 40% on 10 of 12 (0.25). A cut at 30% with
  keep 1 would cost 8 x 0.3 + 0.7 = 3.1 T instead of 4.4 T, but only 44% of their seeds have their final length
  by 40% and 30% by 30%, so the cut values would be about 0.4 higher and fewer gains would be in hand at the cut.
  12 puzzles cannot carry a change; a cut at 20% is clearly too early.

### Cooling time T (`scripts/seeds.py`, first passes, one start, same cell)

| cell, machine, T | seeds | below the record at the cut | on the record | passes | hits | kernel gain per CPU-h |
|---|---:|---:|---:|---:|---:|---:|
| multiplicative under 3.9, CPU 1,200 s | 832 | 4 (0.5%) | 388 | 104 | 3 | 0.022 |
| multiplicative under 3.9, CPU 3,600 s | 180 | 1 (0.6%) | 127 | 23 | 1 | 0.012 |
| multiplicative under 3.9, GPU host 3,600 s | 72 | 0 | 37 | 9 | 1 | 0.028 |
| shared under 3.9, TPU 1,200 s (seeds: the 70 one-start passes; hits and yield: all 151 first passes) | 552 | 7 (1.3%) | 192 | 151 | 4 | 0.024 |
| shared under 3.9, CPU 2,400 s | 558 | 5 (0.9%) | 287 | 70 | 3 | 0.022 |
| shared under 3.9, CPU 3,600 s | 116 | 0 | 58 | 15 | 0 | 0 |
| mixed under 3.9, any T | 264 | 0 | 116 | 35 | 0 | 0 |

Under 3.9 the chance of a seed below the record is 0.5 to 1.3% at every T: a longer cooling buys nothing there,
as scplan's experiment B said. The lists differ (the queue order put the better puzzles first), so this is not a
clean A/B, but there is no sign in either direction. T 1,200 s is therefore the right setting for that cell, and
it still pays only 0.02 per CPU-h. No in-cell pass ever ran below T 3,600 s; section 6 tests that.

## 3. Record start against the older start (question 3)

`scripts/seeds.py`, `scripts/curve.py`. 222 two-start passes with the record as the second start ran both halves.

| passes | start | seeds | below the record at the cut | on it | mean cut - record | seeds below per A CPU-h |
|---|---|---:|---:|---:|---:|---:|
| all 222 | older program | 1,106 | 7 (0.6%) | 369 | +3.3 | 0.021 |
| | the record | 1,104 | 39 (3.5%) | 47 | +3.5 | 0.116 |
| P in-cell, T 3,600 s (41) | older | 272 | 4 (1.5%) | 24 | +5.5 | 0.037 |
| | record | 272 | 13 (4.8%) | 3 | +4.4 | 0.119 |
| P in-cell, record under 24 h (18) | older | 120 | 2 (1.7%) | 12 | +4.9 | 0.042 |
| | record | 120 | 9 (7.5%) | 2 | +4.0 | 0.187 |
| P in-cell, record 24 h and older (32, with 9 TPU passes) | older | 188 | 2 (1.1%) | 48 | +4.7 | 0.030 |
| | record | 188 | 4 (2.1%) | 8 | +4.1 | 0.061 |
| P at ipt 5 and more (37) | older | 146 | 0 | 6 | +6.9 | 0 |
| | record | 144 | 3 (2.1%) | 4 | +6.5 | 0.051 |
| public record, ipt under 3.9 (91, TPU, never slowcooled) | older | 364 | 0 | 292 | +0.4 | 0 |
| | record | 364 | 0 | 25 | +2.3 | 0 |
| repeat from our own record, in-cell (27) | older | 160 | 3 (1.9%) | 3 | +5.1 | 0.047 |
| | record | 160 | 15 (9.4%) | 0 | +3.2 | 0.234 |
| repeat from our own record, under 3.9 (17) | older | 128 | 0 | 8 | +1.8 | 0 |
| | record | 128 | 8 (6.2%) | 8 | +2.4 | 0.160 |

- **The record side produced the gains.** Passes (ipt 3.9 and more, T 3,600 s, 102 with 4+ seeds per start) where
  only the record start had a seed below the record: 14; only the older start: 3; both: 3 (sign test 14 against
  3: p = 0.013 two-sided). By the start of the best end value: repeats from our own record 9 record, 2 older, 2
  both (kernel gain 13, 2, 2); P passes 6 record, 6 older, 1 both (kernel gain 9, 10, 1).
- **On public records the advantage is smaller and mostly in the first 24 h**: 7.5% against 1.7% under 24 h, 2.1%
  against 1.1% later. On the P passes proper the older start contributed as much gain as the record start, partly
  through the B phase.
- **Record seeds never rest on the record in-cell** (3 of 272 on it): they end below it or 1 to 14 above. Under
  3.9 on never-passed puzzles neither start goes below (0 of 728 seeds): those records are floors for this engine.
- **Record seeds repeat each other.** Hits cluster by puzzle (scored_0154: 4 of 8 record seeds below, 0468: 4 of
  8, 0049: 3 of 4, and 0 of 8 on most others). Gain at the cut per pass, expectation over subsets:

| seeds to the cut | P in-cell 16-seed passes (27) | all two-start in-cell passes (68) | cut gain per CPU-h (68 passes) |
|---|---:|---:|---:|
| 1 record | 0.065 | 0.101 | 0.253 |
| 2 record | 0.112 | 0.176 | 0.220 |
| 4 record | 0.176 | 0.268 | 0.168 |
| 8 record | 0.259 | - | - |
| 1 older | 0.019 | 0.029 | 0.074 |
| 4 older | 0.058 | 0.111 | 0.070 |
| 8 older | 0.074 | - | - |
| 2 + 2 | 0.146 | 0.217 | 0.136 |
| 4 + 4 (the recipe now) | 0.235 | 0.336 | 0.105 |
| 8 + 8 (the p16 recipe) | 0.333 | - | - |

  At equal CPU: 8 record seeds against 4 + 4: 0.242 against 0.201 per pass on the 33 16-seed passes at ipt 3.9
  and more, x1.21 (90% interval x0.58-1.81). 4 record against 2 + 2 on all 102: x1.28 (x1.02-1.51). On the 41 P
  in-cell passes: x0.96 (x0.37-1.51). So "all seeds from the record" is at best a +20-30% change and not shown on
  public records; I would not change the 4 + 4 split.
- **More seeds on the same record:** from 4 + 4 to 8 + 8 the gain at the cut goes from 0.235 to 0.333 per pass
  for twice the CPU, a marginal 0.03 per CPU-h. The harvested passes say the same: 8-seed P in-cell 0.29 merged
  per pass (14 passes, 0.072 per CPU-h), 16-seed 0.30 (27 passes, 0.040). 64 seeds: 0 in 6.
- **One or two record seeds per puzzle is the only recipe in the data above 0.12 per CPU-h** (0.22 to 0.25 at the
  cut over all in-cell two-start passes, 0.14 to 0.16 on P). It needs 4 to 8 times as many fresh in-cell records
  as exist (section 4), so it cannot fill slots.

## 4. Cells and what is left (question 4)

`scripts/cells.py` scans every cell of up to 3 of (family, ipt band, record age band, who made the record, layout,
first pass or repeat, T) with 40+ CPU-h; `scripts/pool.py` counts what is left from the store at 494f098, the pass
history and the held sets (`queues.slowcool_running` logic on `kaggle_state_teammate.json`: 47 puzzles held by
c01-c03 v26 and t01 v8).

Cells at 0.10 merged per CPU-h or more (90% bootstrap interval over passes):

| cell | passes | merged | CPU-h | per CPU-h | 90% interval | left to run |
|---|---:|---:|---:|---:|---|---|
| mixed, record 72-168 h, first pass | 24 | 13 | 92 | 0.142 | 0.055-0.239 | 0 (no never-passed in-cell puzzle) |
| ipt 4.35-5, record 72-168 h, first pass | 31 | 18 | 136 | 0.133 | 0.059-0.205 | 0 |
| shared, ipt 4.35-5, record 72-168 h | 18 | 8 | 71 | 0.112 | 0.029-0.209 | 0 as first passes |
| mixed, our own record, second start = record | 22 | 10 | 91 | 0.110 | 0.050-0.182 | exists only right after our own gain (2 puzzles now) |
| independent, record older than 168 h, T 3,600 s | 18 | 5 | 46 | 0.109 | 0.022-0.202 | 0 in-cell; this was 5 gains on 3 puzzles |
| ipt 4.35-5, first pass | 80 | 29 | 304 | 0.095 | 0.060-0.137 | 0 |

No cell has a lower bound at 0.12, and every cell near it is either used up (first passes) or exists only in the
hours after a record changes.

Pool at 494f098 (1,000 puzzles; "changed" = lowered by a public source since the puzzle's last pass):

| ipt | puzzles | never passed | held now | changed, under 24 h | changed, 24-72 h | our own gain since the last pass | passed, record unchanged |
|---|---:|---:|---:|---:|---:|---:|---:|
| under 3.9 | 514 | 42 | 42 | 4 | 2 | 2 | 422 |
| 3.9-4.35 | 59 | 0 | 1 | 0 | 0 | 0 | 58 |
| 4.35-5 | 76 | 0 | 4 | 2 | 0 | 3 | 67 |
| 5-6 | 150 | 80 | 0 | 0 | 1 | 2 | 67 |
| 6 and more | 201 | 195 | 0 | 0 | 2 | 0 | 4 |

Supply of fresh records (puzzles whose record a public source lowered, by day and ipt of the new record):

| day | under 3.9 | 3.9-5 | 5-6 | 6 and more |
|---|---:|---:|---:|---:|
| 17 Dec | 15 | 24 | 18 | 14 |
| 18 Dec | 3 | 5 | 6 | 1 |
| 19 Dec | 3 | 34 | 14 | 13 |
| 20 Dec | 3 | 9 | 7 | 1 |
| 21 Dec | 1 | 12 | 7 | 0 |
| 22 Dec | 5 | 10 | 44 | 144 |
| 23 Dec (to 14:25) | 3 | 10 | 1 | 1 |

What each class is worth (all at T 3,600 s unless said):

| class | measured | pool or supply | CPU it can take a day | merged a day |
|---|---|---|---:|---:|
| P in-cell, record under 24 h | 0.070 per CPU-h, 0.44 per pass (18 passes; 7 hits) | about 10 records a day (3-34) | 37 (8 seeds) | 3 to 4.4 |
| P in-cell, record 24-72 h | 0.045, 0.31 per pass (13) | leftovers of the row above | 0-20 | 0-1 |
| P in-cell, record 72 h and older | 0 in 10 passes, 52 CPU-h | 125 puzzles | - | 0 |
| repeat from our own record right after a gain | 0.055 overall, 0.008-0.023 since 21 Dec | 2-5 a day | 10-20 | 0.2-1 |
| P at 5-6 per target, fresh | 0.023, 0.08 per pass (37) | 1 to 44 a day | up to 160 | up to 3.5 |
| never passed at 5-6 per target (one start) | 0.027 at ipt 5-6 over 72 passes, 47% gated | 80 | 150 for 1 day | 4 once |
| never passed at 6 and more | 0 in 7 | 195 | - | 0 |
| never passed under 3.9 (TPU T 1,200 s) | 0.007 (1 in 146.5 CPU-h) | 42, small ones | TPU only | 0-1 |
| everything else since 21 Dec (repeats, filler) | 0.008 (4 in 496 CPU-h) | unlimited | the rest | 2-3 |

Five CPU slots give about 440 CPU-h a day. The classes above 0.04 can take 40 to 60 of them. That is the whole
finding: **the yield per CPU-h of the fleet is low because 85-90% of the CPU has no class above 0.03 to run, not
because the pass is badly tuned.** Doubling the fleet's merged gain needs a class at 0.05+ with some 100 puzzles a
day, and no slowcool output shows one.

## 5. What I would change (small)

For the implementation agent; all are queue or profile values, no runner change.

1. P profile (`profile_tasks_slowcool_p8b.json` and its copies): `"resume_above": 0` (now 2). Keep `seeds: 8`,
   `keep: 2`, `cut: 0.4`, gate off, reheat off, T 3,600 s. Expected +8% yield on P (x1.06-1.11 in the replay).
2. P queue order: in-cell records lowered by a public source in the last 24 h first, newest first; then 24-72 h;
   nothing in-cell older than 72 h unless the slot would idle. `per_kernel: 4` for the head of the queue when 4 or
   more fresh in-cell items exist (a 4-puzzle kernel ends in about 3.7 h; 8-puzzle kernels took 7 to 8.5 h and 4 of
   16 kernel gains were public before the harvest).
3. Filler order after P: fresh records at 5-6 per target in P layout (0.023), never-passed 5-6 (one start, gate
   on: `seeds_first: 4`, `gate_above: 4` - 34 of 72 such passes were gated, which is where the gate earns its
   keep), then the rest. No repeats on records unchanged since a failed pass.
4. Keep the TPU on T 1,200 s; its cell (under 3.9) shows no T effect.
5. **Short pre-pass on fresh records (from section 6; the only new thing here).** New profile
   `tasks_slowcool_pshort` = the P profile with `cool_s_min = cool_s_max = 900`, `seeds: 8`, `keep: 2`,
   `resume_above: 0`, `cut: 0.4` (the cut lands on the 60 s checkpoint grid at 360 s), gate off, reheat off,
   `end_repair_s: 120`, `per_kernel: 24`. Queue: every record lowered by a public source in the last 24 h, in-cell
   first, then 5-6 per target, then 6+, newest first; starts = [record before the last change, the record] as in
   the P queues, each item with `max_passes` = its harvested passes + 2 so that the normal T 3,600 s P pass still
   takes the in-cell ones afterwards. A pass is about 1.1 CPU-h (8 x 360 s + up to 2 x 540 s), so 24 puzzles fit
   in 6.5 h of a 4-vCPU kernel and 8 puzzles in 2.2 h; use `per_kernel: 8` when 8 or fewer fresh items exist so the
   harvest is quick. One CPU slot is enough.
   Expected, if the local result carries over: in-cell the same 0.3 to 0.44 merged per fresh record as the long
   pass, hours earlier; at 5 and more per target 0.03 to 0.06 per record (2.1% of record seeds went below at T
   3,600 s; 144 seeds, 37 passes) for 1.1 CPU-h, i.e. 0.03 to 0.05 per CPU-h instead of 0.023.
   **Kill test, stated now:** after the first 30 in-cell pre-passes (about 3 days of supply), (a) drop the
   pre-pass if fewer than 3 of its 120 record-start seeds are below the record at the cut (the long pass had 9 of
   120 on records under 24 h; 3 is the lower edge of "half that rate"), (b) drop it at 5+ per target if 60 passes
   there merge 0 or 1. Keep-the-long-pass test: if on those 30 puzzles the long pass afterwards finds nothing the
   pre-pass missed, drop the long pass on P and keep only the short one.

Kill test for 1: after 40 P passes with `resume_above: 0`, kernel gain per CPU-h must be at least 0.05 (the P
in-cell average was 0.063); and among passes whose best cut value was 1 or 2 above the record, look at the old
data only as the reference (1 gain in 187 such passes). Nothing to kill in 2 to 4; they are orderings.

## 6. Local experiment: does the record start need the long cooling? (question 5)

Plan and kill test were written to `data/exp_plan.txt` before the runs. Driver `scripts/lt.py` (the set-up of
`sc.py localtest`, with all files under `runs/`); engine built by `slowcool_build.sh` (g++ 13.3, x86-64-v4), 4
processes, nice 10. Start = record = the store program at the launch of the Kaggle P pass (from git), all seeds from
that record, value = cut value at 40% of T after the finish step, no resume, no reheat. By sccap's factor (1 local
CPU-second is about 1.45 Kaggle seconds with 4 busy slots) a local T of 2,400 s is a Kaggle T of about 3,500 s, 600 s
is about 870 s, 300 s is about 435 s.

Puzzles: the three where the Kaggle P pass at T 3,600 s had the most record-start seeds below the record at the cut
(soft records on purpose: the question is whether the short cooling still finds what the long one finds).

| puzzle (record at launch) | Kaggle, T 3,600 s, record seeds | PC: local T 2,400 s, 4 seeds | local T 600 s, 8 seeds | local T 300 s, 8 seeds |
|---|---|---|---|---|
| scored_0468 (142) | +1 +3 -1 -4 -1 +3 -2 +2 (4 of 8 below) | +2 +3 +3 +4 (0) | 0 +2 +2 +2 +3 +3 +4 +5 (0) | +1 +2 +2 +4 +4 +5 +5 +6 (0) |
| scored_0154 (141) | +7 +5 +4 +1 -1 -1 -1 -1 (4 of 8) | -1 +1 +1 +3 (1) | -1 -1 -1 -1 +3 +4 +5 +6 (4) | -1 -1 +2 +2 +2 +2 +3 +7 (2) |
| scored_0049 (138) | -1 +1 -1 -1 (3 of 4) | -1 0 +1 +2 (1) | -1 +2 +2 +2 +3 +3 +4 +4 (1) | not run |
| seeds below the record | 11 of 20 | **2 of 12 (17%)** | **5 of 24 (21%)** | 2 of 16 (12%) |
| engine CPU | - | 3.20 h | 1.60 h | 0.54 h |
| seeds below per CPU-h | - | 0.6 | 3.1 | 3.7 |

- **Positive control: passed** by the rule set beforehand (a seed below the record on 2 of the 3 puzzles at the
  full cooling). The local rate (17%) is far below Kaggle's 55% on these puzzles; they were picked for their
  Kaggle result, so that is the expected fall back to the mean, and it applies to all three arms alike.
- **Short cooling: alive** by the rule set beforehand (at least half the control's per-seed rate): 21% at a
  quarter of the cooling, 12% at an eighth, against 17%. On the two puzzles that ran all three arms: 1 of 8, 4 of
  16, 2 of 16. With these counts "the same rate" and "half the rate" cannot be told apart (Fisher p = 1.0 for 5 of
  24 against 2 of 12); "no hits at short T" is excluded.
- Mean cut value minus record: 1.5 at T 2,400 s, 2.2 at 600 s, 2.8 at 300 s. The short runs end higher on average;
  the lower tail, which is all that counts, is the same.
- **Limits.** Every local hit is exactly 1 below the record. scored_0468, where Kaggle found -4 and -2, gave
  nothing in any arm (0 of 20), so this says nothing about the larger gains, which may need the long cooling or
  were luck. Three puzzles, chosen for soft records, one machine. That is why item 5 of section 5 adds the short
  pass before the long one and lets the pair be compared on the same records, instead of replacing it.
- What it would mean if it holds: a record-start seed to the cut costs 0.10 CPU-h at a Kaggle T of 900 s instead
  of 0.40, so the P class goes from about 0.06 to 0.2 or more per CPU-h. The class is still capped by about 10
  fresh in-cell records a day, so the gain for the fleet is speed (a harvest after 1 to 2 hours) and reach (fresh
  records at 5+ per target become affordable to probe), not a doubling.

## 7. Files and CPU

- `scripts/hist.py` (record history), `build.py` (pass table), `tab.py` (section 1), `replay.py` and `boot.py`
  (section 2), `seeds.py` and `curve.py` (section 3), `cells.py` and `pool.py` (section 4), `lt.py` (local run).
- `data/`: `passes.json`, `passes_x.json`, `changes.json`, the `.log` output of every script, `exp_plan.txt`
  (written before the runs), `exp.log`.
- `tmp.HODHcLh9GP/`: the read-only extract of the teammate branch (can be deleted).
- `runs/`: local engine runs (binaries, logs, outputs).

Local CPU used: 5.6 CPU-hours of engine time (smoke test 0.07, one aborted start 0.22 - the first budget was too
small for the runner's planner -, control 3.20, short arms 1.60 + 0.54), 4 processes at nice 10, plus a few
CPU-minutes for the analysis scripts and the git history read. Kaggle API calls: 0.
