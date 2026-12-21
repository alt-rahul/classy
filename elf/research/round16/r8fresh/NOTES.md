# Round 16 - the "P class" test (direction "r8fresh")

Written under `research/round16/r8fresh/` only. Nothing committed, pushed, submitted or sent to Kaggle. Input: the
extract of the teammate branch at 65091256 (21 Dec 19:46 UTC), store total 124,104, last store version 21 Dec 16:18.
The record history comes from 297 git versions of `store/best.json` (HEAD and the teammate branch).
Terms as in r7plan: ipt = instructions per target, rates are gain at the kernel per Kaggle CPU-hour, top cell = not
multiplicative with ipt 3.9 or more (or independent).

P class = a slowcool pass that starts from the record of a puzzle whose record was just lowered by a public source.

## 0. In short

1. **Verdict: test it tonight, on the 4 idle kernels, one round.** The evidence does not say P will pay. It says
   that nobody measured it, that the idle slots have no rule-backed work, and that one round settles it.
2. The 27% against 9% in the lead is not evidence for P. All 49 record-start passes ran on puzzles that had gained
   before (45 of them right after a gain). No record start ever ran on a puzzle that slowcool had not just improved.
3. What survives the selection bias is a comparison inside the same pass: in the top cell, 15 of 104 record-start
   seeds were below the record at the cut, against 3 of 104 rough-start seeds on the same puzzles. So a start from
   a record that slowcool made itself is worth about 5 rough seeds. Whether this holds for a record made by a
   public engine is the open question. The only data: 3 passes, 12 seeds, 0 below.
4. Freshness alone does not pay. From rough starts, passes against a public record under 72 h old gave 0.036 per
   CPU-h (63 passes), the fleet average. An earlier A/B on fresh records with triwalk (hot_rand) was killed at
   merged 0 in 358 CPU-h.
5. The effect in point 3 is fading: 12 of 64 record seeds below in the earlier half of the passes, 3 of 124 in the
   later half, 1 of 64 in the 16-seed passes.
6. Built: `queue_r8_p16.json` (24 items: 16 P, 4 controls, 4 spares) and `profile_tasks_slowcool_p16.json`
   (16 seeds, keep 2, gate off, 5 per kernel). verify.py: 0 problems. Plan: 10.29 h per kernel of 10.92 h.
   Cost about 156 CPU-h (P 125, control 31).
7. My expectation: 2 to 5 instructions from the P items (0.02 to 0.04 per CPU-h), most likely under the keep line.
   The decision rule is in section 6.

## 1. The lead, with numbers

Scripts: `scripts/lead.py`, `scripts/hist.py`, `scripts/natexp.py`. Logs: `data/lead.log`, `data/natexp.log`,
`data/extra.log`. 580 harvested passes, 1,664.5 CPU-h, gain 72 (0.043 per CPU-h).

### 1.1 By the kind of start

| passes | n | gated | hits | gain | CPU-h | per CPU-h |
|---|---:|---:|---:|---:|---:|---:|
| one start | 454 | 77 | 30 (7%) | 46 | 1,194.3 | 0.039 |
| two starts, second = another lineage | 77 | 14 | 7 (9%) | 9 | 261.6 | 0.034 |
| two starts, second = the record | 49 | 10 | 13 (27%) | 17 | 208.5 | 0.082 |

The same 49 passes split by history:

| second = the record | n | hits | gain | CPU-h | per CPU-h |
|---|---:|---:|---:|---:|---:|
| the pass before gained | 45 | 12 | 16 | 184.1 | 0.087 |
| the pass before did not gain, an earlier one did | 4 | 1 | 1 | 24.4 | 0.041 |
| the puzzle never gained before | 0 | | | | |

- The selection is total. A record start was only ever given to a puzzle that slowcool had improved. The 27% is
  the repeat class under another name. It cannot be read as "a record start gains 27% of the time".
- The other direction has almost no data either: repeats after a gain without a record start are 4 passes, 0 hits.

### 1.2 Inside the pass: record seeds against rough seeds (free of the selection between puzzles)

39 of the 49 passes ran both halves (the other 10 were gated after the first 4 seeds, all rough: the gate flaw).
Lengths at the cut minus the record:

| passes | n | rough seeds: below / at / total | record seeds: below / at / total | passes with a seed below: rough / record |
|---|---:|---|---|---|
| all | 39 | 3 / 11 / 188 | 15 / 5 / 188 | 3 / 10 |
| record by our slowcool, top cell | 23 | 3 / 3 / 104 | 15 / 0 / 104 | 3 / 10 |
| record by our slowcool, other cells | 13 | 0 / 7 / 72 | 0 / 5 / 72 | 0 / 0 |
| record by a public source | 3 | 0 / 1 / 12 | 0 / 0 / 12 | 0 / 0 |
| earlier half of the passes | 16 | 3 / 1 / 64 | 12 / 0 / 64 | 3 / 7 |
| later half | 23 | 0 / 10 / 124 | 3 / 5 / 124 | 0 / 3 |
| 16-seed passes | 8 | 0 / 6 / 64 | 1 / 2 / 64 | 0 / 1 |

- In the top cell a record seed is below the record at the cut 14% of the time, a rough seed 3%. Both halves ran
  on the same puzzle against the same record, so this is a start effect, not a puzzle effect.
- Of the 13 gaining passes the best seed came from the record start in 8, from the rough start in 3, from both
  in 2.
- Record seeds do not sit on the record: in the top cell none ended exactly on it. They are below it or 1 or more
  above (mean +2.9). The hot phase moves the program away, as scplan's experiment A said. The start still helps.
- Outside the top cell there is no effect at all (0 of 72).
- The effect is fading. Later passes are third and fourth repeats, more low-ipt puzzles and the 16-seed passes.
  The 11 ungated 16-seed passes gained 1 in 83.6 CPU-h (0.012).
- **Every record in this table but 3 was made by our own slowcool.** A slowcool result is the end of a cooling
  that was cut by the clock. Starting from it is more cooling of the same lineage. A record made by triwalk or a
  value-graph search has no such history. The table cannot tell whether the effect carries over.
- The 3 passes with a public record as second start: 0350 (48, ishankarnick, 19.5 h old) record seeds +1 +2 +3
  +6; 0238 (128, 26.5 h) +1 +2 +3 +3; 0193 (112, 30.5 h) +2 +4 +5 +7 (that pass gained, from a rough seed).
  0 of 12 below. At 14% one expects 1.7. This says nothing either way.

### 1.3 Does a fresh public record pay from a rough start? (natural experiment)

Each pass by the source and age of its record at the push. All starts are rough (15% or more above) except the 3
above.

| record at the push | passes | gated | hits | gain | CPU-h | per CPU-h |
|---|---:|---:|---:|---:|---:|---:|
| public, under 24 h old | 12 | 7 | 0 | 0 | 32.0 | 0 |
| public, 24-72 h | 51 | 21 | 4 | 6 | 133.5 | 0.045 |
| public, 72-168 h | 71 | 20 | 10 | 22 | 236.0 | 0.093 |
| public, older | 374 | 41 | 22 | 25 | 967.4 | 0.026 |
| top cell, first passes, public under 72 h | 32 | 20 | 3 | 5 | 82.1 | 0.061 |
| top cell, first passes, public 72-168 h | 47 | 13 | 8 | 18 | 169.7 | 0.106 |
| top cell, first passes, public older | 89 | 26 | 10 | 12 | 295.0 | 0.041 |
| our slowcool, under 24 h | 44 | 10 | 12 | 16 | 177.1 | 0.090 |
| our slowcool, 24-72 h | 13 | 2 | 0 | 0 | 67.0 | 0 |

- No freshness effect from rough starts: under 72 h gives 0.036 (63 passes), inside the top cell 0.061 against
  0.106 for 72-168 h. 28 of the 63 fresh passes were gated at +4 or more: a freshly lowered record is further from
  where slowcool lands, not closer.
- The 72-168 h row is the round-3 and round-4 first passes in the best cells. It is a cell effect.
- Our own records pay under 24 h and not later. That is again the repeat class (a record stays old only because
  the repeats stopped gaining).

## 2. What earlier rounds say

- **No earlier test of slowcool from a freshly changed public record.** Rounds 9 to 16 and PROGRESS.md have none.
  The round-7 classes are defined by our own pass history only.
- scplan (round 16) experiment A, one puzzle, short cooling: the new own record as a start ended 2 to 4 above
  itself, the older public record as a start ended 5.5 above itself on average and "did no better than a rough
  start". This is the only earlier run of slowcool from a public record. One puzzle, 0.3 of a Kaggle cooling.
- scplan and r4plan went the other way on purpose: for fleongg's puzzles they skipped any record younger than
  24 h ("somebody is working on it").
- hot_rand A/B (8-15 Dec, PROGRESS.md): triwalk annealing from the record on programs changed within 24 h.
  357.6 CPU-h, kernel gain 3, **merged 0**. Killed. The 3 kernel gains were lost to the public before the harvest.
- Round 13 yield: fresh queue with tw_spareL, 44 CPU-h, 0. Round 14 frontier: triwalk and LNS v3 on 108 freshly
  changed programs, 0.9 CPU-h each, 0.
- Round 12 alloc: the public hazard after a change is 0.46 per day inside 6 h, 0.21 at 6-12 h, 0.12 at 12-24 h,
  then 0.02-0.05. The burst is short. It measures the public's own follow-up, not our yield.
- The "tasks" engines on the fresh queue: 0.003 per CPU-h. goodpjw's 9x (PROGRESS.md section 6 item 3) is for
  triwalk on programs that an annealer had just changed, in the unconverged November regime.
- Net: freshness was tested three times with triwalk-type engines and failed each time. The record start under
  slowcool is new. P joins the two, and only the second part has any support.

## 3. Verdict

Test, one round, 4 kernels. Reasons:

1. The slots are idle and free. The best closed filler measured 0.009 per CPU-h.
2. The only supported mechanism (record seeds, section 1.2) has never been run on a record that slowcool did not
   make. 16 P passes give 256 near-record seeds. At 14% per seed that is about 36 seeds below the record, at the
   recent 2.4% about 6, without transfer about 0. The round separates these cases.
3. If it pays, it is a standing source: 35 puzzles in the test cell changed in the last 72 h, 5 to 10 new ones a
   day.

What speaks against a good result, stated plainly: the selection bias explains the whole 27%; freshness has
failed three times; the record-start effect is fading even on our own records; most P items were gated at +5 to
+10 from rough starts in earlier passes; and a public gain on the same puzzle during our 10 h run voids ours
(hot_rand lost 3 of 3 that way).

## 4. Design

Builder: `scripts/build.py` (rules in its header). Pipeline: `bash research/round16/r8fresh/scripts/run.sh X/elf`.

- **P items (16 + 4 spares).** Record last lowered by a public source (tag `pub*`) at most 72 h before the last
  store version. Test cell only: top cell, ipt below 5.0, 28 or more targets or a small independent puzzle. Not
  held by a kernel, not in `exclude.json` `manual`, not in `queue_r7_rep64.json`. Freshest first: the 16 taken are
  1.5 to 43.5 h old at the build (about 8 h more at the launch), ipt 4.32 to 4.90, 13 mixed and 3 shared.
  35 candidates were in the cell; the 15 not taken are in the file's `skipped` list.
- **Outside the cell, not queued (39):** 31 at ipt 5 or more (rule 4 and fleongg's 0 in 40), 8 shared below 3.9
  (rule 5). Section 1.2 shows no record-start effect outside the top cell.
- **Starts.** `starts` = [the record before the last change, the record]. Seeds 1-8 run the first, 9-16 the
  second. The first start is 1 to 2 above the record (0.7 to 1.5%), valid, taken from the store history. I chose
  it over a rough start because the rough starts of these puzzles are already measured (+4 to +14) and would waste
  half the seeds. The two halves are still read apart.
- **fleongg.** 6 of the 16 (and 2 spares) are in fleongg's lists and carry `fleongg_ok`. Their records may be
  slowcool results of fleongg, the nearest thing to our repeat class. The evaluation reads them apart.
- **Control (4 items).** Same cell, same ipt range as the P items, 28+ targets, record made by a public source and
  unchanged for 7 days or more (190 to 350 h), never gained by slowcool, at least one pass without a gain, not
  fleongg. Drawn with a fixed random seed from 18 puzzles. Same two starts. It separates "record start" from
  "freshly changed". 14 days would leave a pool of 3, so 7 days; the public hazard is flat after 24 h.
  The controls are 0426, 0587, 0609, 0489.
- **Order.** Blocks of 5 = one kernel: P P C P P. The P items are dealt freshest-first across the 4 blocks, so
  each kernel has 2 of the 8 freshest and 2 of the older. Any kernel order gives the same mix.
- **Spares.** Positions 20-23 (0350, 0157, 0332, 0059). They run only if an earlier item drops out (record moved
  below its start, puzzle held). A fifth kernel on this profile would take them; do not launch one.
- **max_passes** = harvested passes so far + 1 on every item. No puzzle twice in the file.
- **Profile** `tasks_slowcool_p16`: rep64 with seeds 16, keep 2, per_kernel 5 and the new queue file. Gate off
  (`seeds_first` and `gate_above` null). With the gate on, the first 4 seeds all come from start 0 and a pass
  could end before a record seed ran. T 3,600 s, cut 0.4, resume_above 2.
- Not reused: the "live" test of r7build.py. This builder has no near-miss rule, so the 16-seed scaling does not
  enter.

### Checks

- `verify.log`: 24 items, 0 problems, against the extract's store and against the main store.
- `plan.log` (`scripts/plan.py`, runner.sc_plan):

```
kernel 1: 5 tasks 0708,0408,0426,0154,0229 | PPCPP | planned 10.29 h (10.56 h with slow end steps) of 10.92 h | about 39.1 CPU-h
kernel 2: 5 tasks 0468,0384,0587,0038,0739 | PPCPP | planned 10.29 h (10.56 h) | about 39.1 CPU-h
kernel 3: 5 tasks 0608,0353,0609,0290,0206 | PPCPP | planned 10.29 h (10.56 h) | about 39.1 CPU-h
kernel 4: 5 tasks 0415,0291,0489,0673,0694 | PPCPP | planned 10.29 h (10.56 h) | about 39.1 CPU-h
```

  The same shape ran before: c01 v21 did 5 passes at 16 seeds in one round (7.6 CPU-h each).
- `smoke.log`: local run of 0708 from the queue file (8 seeds, T 150 s, `--base store`, rep16's engine with the
  gate set to null, since localtest reads profiles from `kaggle/slowcool/` only). Exit 0, no gate, seeds 1-4 from
  start 0 (136), seeds 5-8 from the record (134). At the cut: start 0 +4 +5 +6 +6, record +2 +3 +3 +6. Best +1.

## 5. Cost and expectation

- Cost: 20 passes x 7.6-7.8 CPU-h = about 156 CPU-h (P about 125, control about 31). One round, about 10.3 h.
- Expectation for the 16 P passes, by case:

| case | seeds below the record at the cut (of 256) | gain | per CPU-h |
|---|---:|---:|---:|
| the record-start effect carries over at the early rate (14%) | about 36 | 12-18 | 0.10-0.15 |
| at the recent rate (2.4%) | about 6 | 3-6 | 0.03-0.05 |
| no carry-over; top-cell base rate from rough starts | 0-3 | 0-3 | 0-0.02 |

  My weights: 10%, 40%, 50%. Mean about 4 instructions at the kernel, less after merging.
- Control: the same per-pass cases on 4 passes. 0 or 1 hit expected.

## 6. Decision rule for after the harvest

Run `python3 -I research/round16/r8fresh/scripts/p16eval.py X/elf research/round16/r8fresh/queue_r8_p16.json` on a
fresh extract. Count the merged gain (fleet log), not only the kernel gain. Passes whose record moved before the
push are flagged and left out of P. Thresholds follow r6plan section 8 / r7plan section 2 (0.10 keeps a class,
0.05 keeps it at low priority, under 0.03 with 60+ CPU-h closes it). P has about 125 CPU-h, over the floor.

| P, merged gain per CPU-h | about, in instructions | decision |
|---|---:|---|
| 0.10 or more | 13+ | **keep as a standing class**, same rank as repeats after a gain. Queue every public change in the cell at each rebuild, freshest first. A P pass that gains becomes an R item by the existing rule |
| 0.05 to 0.10 | 7-12 | keep for idle slots only. One more round on new changes, at 8 seeds (4 + 4), then judge on the pooled number |
| 0.03 to 0.05 | 4-6 | filler only, behind every rule-backed class. No second round unless the split below points to one stratum |
| under 0.03 | 0-3 | **close**. Do not reopen for other cells |

Splits to read before deciding (they can narrow a "keep", not rescue a "close"):

1. **Record seeds against start-0 seeds**, below / at / +1 at the cut. If both halves go below the record, keep
   this layout. If only the record half does, the previous record is no better than a rough start; keep the layout
   anyway, since no better first start exists. If no seed of the 256 is below the record at the cut, the
   record-start effect does not carry over: close, whatever the B phase added.
2. **Age at the push**: under 24 h against 24 h and more. A keep that comes only from the fresh stratum means the
   class is "under 24 h" and holds about 5 puzzles a day, half a kernel.
3. **fleongg list against the rest** (6 and 10 passes). If only fleongg's puzzles gain, the class is "repeat of
   somebody else's slowcool", and the cell limits lift for those puzzles only.
4. **Control.** 2 or more hits in 4, or 6+ of 64 seeds below the record: the record start works on converged
   records too. That would be the larger finding: run the 14 other control-pool puzzles next and look at the whole
   top cell. 0 hits and P at 0.05+: freshness matters, keep the 72 h window. 0 hits and P under 0.03: the effect
   is specific to records slowcool made itself; rule 1 stays as it is.

## 7. To deploy (main session)

1. Optional but better: after tonight's harvests and the next public refresh, rebuild on a fresh extract
   (`run.sh`). A P item whose record moved again is no longer a record start. New changes enter at the top.
2. Copy `queue_r8_p16.json` and `profile_tasks_slowcool_p16.json` into `kaggle/slowcool/`. Point the 4 idle slots
   at `tasks_slowcool_p16`. Leave c03 (0588, rep64) alone.
3. After the round: p16eval.py, then section 6.

## 8. Limits

- 16 passes. A class rate of 0.05 would show about 6 instructions with a wide spread; the seed-level counts in
  split 1 are the sturdier reading.
- The first start is the previous record, not a rough start. The numbers are comparable with section 1.2 for the
  record half only.
- Record ages come from hourly store commits: within about 1 h, and "public" means the tag of the merge, not the
  engine behind it. A public file can re-publish a slowcool result (ours or fleongg's).
- The control is 7+ days old, not 14, and has 4 passes. It can show a strong effect, not rule out a weak one.
- Gate off: a hopeless puzzle costs the full 7.6 CPU-h. That is the price of running the record seeds.
- The public may lower a record during the run. The kernel then reports a gain that does not merge.
- Kernel order and launch times do not matter for the blocks, but a kernel that is cut early loses its last
  items; the control sits third in each block for that reason.

## 9. Files

- `queue_r8_p16.json` - the queue file (24 items; `skipped` lists every candidate not taken, with the reason).
- `profile_tasks_slowcool_p16.json` - the profile.
- `build.log`, `plan.log`, `verify.log`, `smoke.log` - logs of the final run on the 19:46 extract.
- `scripts/run.sh` - the pipeline. `scripts/build.py` - the builder (`--hours`, `--np`, `--nc`, `--spare`,
  `--ipt-max`, `--ctl-age`, `--seed`). `scripts/plan.py` - kernel replay and sc_plan hours.
- `scripts/lead.py`, `scripts/hist.py`, `scripts/natexp.py`, `scripts/cands.py` - the evidence of section 1 and
  the candidate list. `scripts/p16eval.py` - the evaluation for section 6.
- `scripts/extra.py` - the seed-level table of section 1.2. `scripts/mkprofile.py` - writes the profile.
- `data/lead.log`, `data/natexp.log`, `data/extra.log`, `data/cands.log`, `data/hist.log`; `data/*.json` are
  intermediate tables (passes, record changes, candidates).
