# Round 16 - slowcool round 7 plan (direction "r7plan")

Written under `research/round16/r7plan/` only (the dry runs write kernel texts to the git-ignored
`kaggle/build/slowcool_dryrun/`). Nothing committed, pushed, submitted or sent to Kaggle. Input: the extract of the
teammate branch at 3a571b1 (20 Dec 22:46 UTC, **c03 v18 included**), store total 124,125. Terms as in r6plan
(ipt = instructions per target; rates are gain at the kernel per Kaggle CPU-hour; completed passes only).

## 0. In short

1. Applied literally, section 8 of the r6plan NOTES closes every group except the repeat after a gain. Rule 10
   applies: what pays is the repeat rule alone.
2. The round-7 T 3,600 s list has 13 items that a slot can take now: 1 repeat after a gain (0872), 4 literal
   repeats that the old builder left out (R2), 7 near misses right after a gain (K), 1 second pass (E). 5 more
   repeats are held by c05 v19 and are carried in case it does not reach them.
3. g11 at 00:00 takes 11 of the 13. c01 at 07:30 takes the last 2. **c02, c04, c05, c03 get no task** and the TPU
   list is used up. That is 4 CPU kernel-rounds plus 9 of c01's 11 task slots, about 205 CPU-h, without rule-backed
   work. Section 5 ranks what could go there. Nothing in the measured history beats 0.03 per CPU-h except more
   passes on the repeat class.
4. verify.py: 0 problems in all four files. dry7.py: 0 invalid starts.
5. Rebuild at every harvest (`scripts/run.sh` on a fresh extract). A repeat that gains on a running kernel only
   comes back through a rebuild. This is now the main source of new items.

## 1. Evaluation (rounds 3 to 6)

Commands: `bash research/round16/r7plan/scripts/run.sh X/elf`. Logs: `data/r3eval.log`, `data/extra.log`,
`data/r7eval.log`. r3eval.py groups a puzzle by the first queue file that lists it, so the round-6 groups do not
show there. `scripts/r7eval.py` groups each pass by the file of the round it ran in.

Round 6 by its own groups (c01 v19, c02 v18, c03 v18, c04 v18, c05 v18):

| group (T) | passes | gated | hits | gain | CPU-h | per CPU-h | decision |
|---|---:|---:|---:|---:|---:|---:|---|
| A repeat, gained twice (3,600) | 5 | 1 | 1 | 2 | 19.2 | 0.104 | keep (rule 1) |
| D repeat after a gain (3,600) | 2 | 0 | 1 | 1 | 8.8 | 0.114 | keep (rule 1) |
| B second pass after a gain (3,600) | 5 | 1 | 0 | 0 | 18.6 | 0 | keep, pooled with A and D |
| C L2 rest (3,600) | 4 | 2 | 0 | 0 | 12.0 | 0 | used up; L2 overall 0.049 over 61 CPU-h |
| E near miss, second pass (3,600) | 2 | 1 | 0 | 0 | 6.0 | 0 | keep: the class pays 0.117 (below) |
| F near miss, third pass (3,600) | 6 | 2 | 0 | 0 | 20.2 | 0 | close (rule 2) |
| G fleongg 3.9-4.35 (3,600) | 4 | 4 | 0 | 0 | 6.4 | 0 | close (rule 8) |
| S small independent probe (3,600) | 4 | 0 | 0 | 0 | 15.2 | 0 | close (rule 3) |
| S2 small independent, excluded (3,600) | 4 | 3 | 0 | 0 | 9.2 | 0 | close (rule 3) |
| M multiplicative near miss (2,400) | 14 | 0 | 1 | 1 | 41.0 | 0.024 | close (rule 6) |
| L7h shared 3.5-3.9 (2,400) | 16 | 0 | 0 | 0 | 42.1 | 0 | close for round 7 (rule 5, see below) |
| round 6 total | 66 | 14 | 3 | 4 | 198.7 | 0.020 | |

M is the sum of the two rows "M" and "N second pass (2,400)" of r7eval.log: both are multiplicative second passes
on c04 v18. The hit is 0872 (97 -> 96).

Pooled numbers that the rules ask for:

| measure | passes | hits | gain | CPU-h | per CPU-h |
|---|---:|---:|---:|---:|---:|
| repeat after a pass that gained, T 3,600 s, all families | 34 | 11 | 15 | 128.2 | 0.117 |
| - not multiplicative | 30 | 10 | 14 | 110.6 | 0.127 |
| - second passes | 23 | 7 | 10 | 82.6 | 0.121 |
| - third and later passes | 11 | 4 | 5 | 45.6 | 0.110 |
| - round 6 alone | 12 | 2 | 3 | 46.6 | 0.064 |
| one pass, never gained, result within 1 of the record (E class) | 15 | 4 | 6 | 51.2 | 0.117 |
| one pass, never gained, result 2 or more above | 19 | 0 | 0 | 46.2 | 0 |
| two passes, never gained, within 1 (F class) | 4 | 0 | 0 | 11.4 | 0 |
| one pass without a gain since a gain, within 1 (K class) | 2 | 0 | 0 | 8.8 | 0 |
| multiplicative second and later passes, pooled | 28 | 2 | 2 | 100.2 | 0.020 |
| - of them after a pass that did not gain | 24 | 1 | 1 | 82.6 | 0.012 |
| shared below 3.9, all CPU passes (2,400 and 3,600) | 42 | 1 | 1 | 113.4 | 0.009 |
| first passes from a start more than 35% above the record, all cells | 24 | 0 | 0 | 80.8 | 0 |
| L6 independent 28+ targets, 5-5.3 | 11 | 0 | 0 | 17.6 | 0 (11 of 11 gated) |

The repeat rate is falling: 0.147 in rounds 3 to 5 (22 passes), 0.064 in round 6 (12 passes). The two fourth passes
did not gain (0528 gated at +4, 0861 ended +1).

## 2. Rules 1 to 10 with the numbers

| # | rule | number | decision |
|---|---|---|---|
| 1 | repeats after a gain | pooled 0.117 (0.127 without multiplicative), above 0.10. Third and later 11 passes at 0.110, above 0.05 | **keep, no cap** |
| 2 | F and H | F 0 hits in 6. H runs now on c01 v20 (8) | **close**: no pass after two passes in a row without a gain |
| 3 | small independent probes | 0773 ended +1. No 6+ puzzle had a seed at or below the record (best +1 to +8, 3 of 8 gated) | **close**. 0773 and 0989 (both +1, live) are left out by this rule; see section 5 |
| 4 | L6, 28+ targets | c05 v17: 6 probes gated at +5 to +11. 0 in 11 | **close** |
| 5 | shared below 3.9 | far end 0.014 over 71.3 CPU-h: closed. L7h 0 in 16 over 42.1 CPU-h: under the 60 CPU-h floor, but 25 more L7h passes run now (c02 v19 11, c04 v19 14) and the 80 free puzzles left have almost only starts 40-70% above (far starts: 0 in 24 passes) | **close for round 7**. Reopen only if the running L7h passes reach 0.03 |
| 6 | multiplicative second passes | 0.020 over 100.2 CPU-h | **finished**. Only a repeat after a gain stays (`--repeat-multi`: 4 passes, 1 hit, 0.057) |
| 7 | T of the l3 profile | L5 mean best: 2,400 s +0.17, 3,600 s 0.00, 1,200 s +2.00 | 2,400 is within 0.5. But no T 2,400 s work is left: see section 4 |
| 8 | G | 4 of 7 run, all gated at +6 to +8. The last 3 run on c01 v20 | **close** |
| 9 | l12 capacity | c01 v19 10.2 h, c02 v18 10.4 h, 0 not started | **stay at 11** |
| 10 | whole profile | 2, 3, 4, 6, 8 closed, 5 closed for this round | **the repeat rule alone**; the other slots need another idea |

## 3. The files

`queue_r7_L12.json`, `queue_r7_L3ctl.json` and `queue_r7_L3.json` hold the same 18 items in the same order (the
fleet's held set keeps one kernel per puzzle). `queue_r7_tpu.json` has 113 items, all held now.

| pos | group | puzzles | backing |
|---|---|---|---|
| 0 | R repeat after a gain | 0872 (multiplicative, 97 -> 96 on c04 v18, third pass) | rule 1, 0.117 |
| 1-4 | R2 repeat after a gain, converged seeds | 0079, 0940, 0259, 0949 | rule 1 read literally; not measured |
| 5-9 | carried repeats | 0336, 0193, 0588, 0078, 0093: held by c05 v19, taken only if it does not reach them | rule 1 |
| 10-16 | K near miss right after a gain | 0861, 0350, 0838, 0644, 0672, 0238, 0629 | not closed by any rule; 0 in 2 so far |
| 17 | E near miss, second pass | 0708 (L2, ended on the record) | E class 0.117 |

- R2: these four gained on their only pass (rounds 2 and 3) and the result is still the record. r6build.py left
  them out because 7 of the 8 cut seeds ended on one value. Rule 1 as written has no such test. They sit behind R.
- K: the last pass is the first one without a gain after a gain, and it ended 1 above with a spread. Rule 1 does
  not give them a pass. Rule 2 forbids a pass only after two passes in a row without a gain. They are the nearest
  thing to the paying classes, but the direct evidence is 2 passes. If you want strict rule 1 only, cut the files
  after position 9 and move 0708 up; g11 then has 6 tasks.
- Repeats have two starts: seeds 1-4 the last pass's start, seeds 5-8 the record (if that pass gained) or another
  lineage at most 35% above.
- Builder changes against r6build.py (`scripts/r7build.py`): a gain on a partial pass counts (the rules read the
  last completed pass, or a later partial one if it gained); the repeat rule holds in every cell; closed groups are
  not written; no filler tails. Options `--l7h N` (shared below 3.9 from the 3.9 end, with new starts) and `--n5`
  exist for a later reopening and are off.
- Not queued, with the reason in each file's `skipped` list and in `build.log`: 14 multiplicative near misses,
  8 near misses below the top cells, 4 after two or more passes without a gain, 0773 and 0989.

## 4. Checks, dry run, profiles

- `verify.log`: L12 18 items, L3 18, L3ctl 18, tpu 113; 0 problems each (against the extract's store).
- `dry7.log` (`scripts/dry7.py --per-gpu 11 --per-l12 11`; the store is the extract's, not the main one):

```
00:00 g11         11 tasks 0872,0079,0940,0259,0949,0861,0350,0838,0644,0672,0238 (11 with two starts); invalid starts 0; T 3600 s; 99 KB
07:30 c01          2 tasks 0629,0708 (2 with two starts); invalid starts 0; T 3600 s; 89 KB
07:30 c02          no tasks (queue exhausted)
08:40 c04, c05     no tasks
09:50 c03          no tasks
t01 after v6       no tasks (8 with --unreached 3)
```

- With `--unreached 3` the CPU lines are the same.
- Profiles: only the five `queue_file` names change (r6 -> r7). If c03 or c04 take repeats after a rebuild, set
  the l3 profile to 3,600 s and 11 per kernel for that launch: every measured repeat ran at 3,600 s.
- c05 v19 runs 9 large L6 puzzles and c01 v20 runs H and G. Rules 2, 4 and 8 close these groups; the passes were
  launched before this evaluation.

## 5. Capacity and the slots without rule-backed work

Slots until the round after: g11 11 tasks, c01 11, c02 11, c04 20, c05 14, c03 20, t01 70.
Rule-backed items free now: 13 (6 if K is not accepted). So:

- **4 CPU kernel-rounds (c02, c04, c05, c03) and 9 of c01's 11 task slots are empty: about 205 CPU-h.**
- The TPU round after t01 v6 is empty too (0 to 8 tasks).
- Rebuilds will add a little: c05 v19's five repeats should give about 2 new R items at 08:40, and misses that end
  1 above give K items. That fills about half a kernel, not four.

Ranked proposal (not built). Expected values come from the tables above.

| rank | use | measured basis | expected per CPU-h | size |
|---|---|---|---:|---|
| 1 | A second, parallel pass of every live repeat (R, the 5 carried ones, each new gainer) on another kernel | repeat class 0.117-0.127 over 128 CPU-h; one seed of 8 usually makes the gain (0336: -2 from 1 seed) | 0.06-0.10 | about 10 puzzles, 1 kernel. Needs a small change: the held set must let a marked item run twice, and the runner should offset the seed numbers (seeds are 1-8 in every kernel) |
| 2 | Second passes for 0773 and 0989 | E class 0.117 (15 passes). Rule 3 says no | 0.09 | 2 tasks, 9 CPU-h |
| 3 | K, if you cut it from the files | 0 in 2; nearest class E 0.117 | 0.03-0.08 | 7 tasks, 30 CPU-h |
| 4 | Nothing else reaches 0.03 | multiplicative near misses 0.012; shared below 3.9 0.009; far starts 0 in 24; results 2+ above 0 in 19; third passes 0 in 6; large independent 0 in 11 gated; the "tasks" engines 0.003 | under 0.02 | the other 3 kernels |

For rank 4 the honest reading of rule 10 is that the three kernels have no slowcool work worth a launch. Kaggle CPU
kernels cost nothing, so running the least bad filler (the running L7h list, 0.009) loses nothing but attention.
Rounds 14 and 15 killed the alternatives (exact rebuilds, GPU depth-2 walk, constructive encodings, new shapes,
slowcool at 5+ per target: 0 in 40 of fleongg's own runs), and nothing here changes those verdicts.

Expected from the round-7 list itself: g11 about 2 at the kernel (range 0-5; R 0.45, R2 4 x 0.15, K 6 x 0.15),
c01 about 0.4.

## 6. Limits

- R2 and K have no direct measurement (0 and 2 passes).
- The repeat rate fell to 0.064 in round 6 on 12 passes. If round 7's repeats (c05 v19 5, g11 11) stay under 0.05,
  rule 1 itself should be re-read.
- L7h is closed on 42.1 CPU-h, below the rule's 60 CPU-h; 25 more passes are running.
- Gains are counted at the kernel. The fleet's merged numbers are the same for round 6 (4).
- A repeat whose record is lowered by a public merge still runs, from a stale start. Items whose start is no
  longer above the record are skipped by the fleet.
- dry7.py simulates harvests as passes only. It cannot show the items a rebuild would add.

## 7. Files

- `queue_r7_L12.json`, `queue_r7_L3.json`, `queue_r7_L3ctl.json`, `queue_r7_tpu.json` - the round-7 queue files.
- `build.log`, `verify.log`, `dry7.log` - logs of the final run on the 22:46 extract.
- `scripts/run.sh` - the whole pipeline on one extract.
- `scripts/r7build.py` - the builder (`--repeat-multi`, `--l7h N`, `--n5`, `--prev`, `--prefix`).
- `scripts/r7eval.py` - per-round group table and the numbers behind rules 1-10.
- `scripts/table.py`, `scripts/extra.py` - r6plan's scripts (table.py also reads queue_r6).
- `scripts/dry7.py` - dry run in the launch order of 21 Dec (`--per-gpu`, `--per-l12`, `--unreached`).
- `data/r3eval.log`, `data/extra.log`, `data/r7eval.log`, `data/table.json`.
