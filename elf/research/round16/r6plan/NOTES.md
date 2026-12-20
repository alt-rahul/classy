# Round 16 - slowcool round 6 plan (direction "r6plan")

Written under `research/round16/r6plan/` only (the dry runs write kernel texts to the git-ignored
`kaggle/build/slowcool_dryrun/`). Nothing committed, pushed, submitted or sent to Kaggle. Input: the extract of the
teammate branch of 20 Dec 00:55 UTC (`$X` below), store total 124,158. Terms as in scplan / r4plan (ipt =
instructions per target at the record; pass; yields are gain at the kernel per Kaggle CPU-hour).

## 0. In short

1. The evaluation is confirmed (section 1). Paying: repeats after a gain (0.151-0.162 per CPU-h), small
   independent puzzles, L2 (0.066). Dropped by rule 5: multiplicative at both T.
2. **The L6 hit does not open the 5-5.3 cell.** scored_0672, the hit, is the only probe with 10 targets. The other 5
   probes have 32 targets and were all gated at +7 to +11. The 28 puzzles left in the cell (22 free, 6 running on
   c05 now) all have 28+ targets. What pays is "independent with 10-18 targets" (5 hits in 13 passes, 0.139 per
   CPU-h), and that cell is used up. So the large 5-5.3 puzzles are not opened; they sit at the tail as a fallback.
   This departs from rule 10 as written; `r6build.py --open-l6` puts them at the head of the L3ctl file if wanted.
3. What pays is small: 19 puzzles at T 3,600 s (groups A-F below) plus 4 probes, the two l12 kernels at 11 each.
   The other 3 kernels run filler without evidence, chosen for what it tells round 7: shared 3.5-3.9 from the 3.9 end (never run by a CPU
   kernel so far: rounds 4-5 gave the CPU slots the far end at 2.5-3.2), multiplicative and L5 near misses, small
   independent probes at 6+ per target, fleongg's puzzles at 3.9-4.35.
4. Profile changes: the four `queue_file` names; l12 `per_kernel` 14 -> 11. T stays everywhere (section 4).
5. verify.py 0 problems in the four files; every dry run has invalid starts 0 and a full list for every slot.
6. Expected: about 8.5 at the kernel, about 7 merged (range 2-13), 0.03 per CPU-h. About 5 of the 8.5 come from the
   22 puzzles of c01 + c02.
7. The files are rule-driven against the record of the extract. Running `r6build.py` again on a fresh extract after
   the g11 harvest (about 05:00 UTC) picks up its third-pass results and the records moved by public merges
   (section 6).

## 1. Evaluation (rounds 3 and 4, 12 kernels, 464 CPU-h)

`python3 -I research/round16/r4plan/scripts/r3eval.py $X --files kaggle/slowcool/queue_r3,kaggle/slowcool/queue_r4,kaggle/slowcool/queue_r5`
(output: `data/r3eval.log`). Same numbers as PROGRESS 00:55:

| group (T) | puzzles | gated | hits | gain | CPU-h | per CPU-h | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| L1 second passes (3,600) | 19 | 7 | 7 | 10 | 61.6 | 0.162 | keep |
| L6 independent 5-5.3 probes (3,600) | 6 | 5 | 1 | 2 | 12.4 | 0.161 | see below: 1 puzzle with 10 targets |
| L2 fleongg top cell (3,600) | 21 | 16 | 2 | 3 | 45.2 | 0.066 | keep; 3 puzzles left |
| N second passes, round-2 near misses (3,600) | 10 | 1 | 2 | 2 | 38.8 | 0.052 | keep |
| L3 multiplicative (1,200) | 75 | 0 | 3 | 3 | 104.6 | 0.029 | drop (rule 5) |
| L3 multiplicative (3,600) | 26 | 0 | 2 | 2 | 100.0 | 0.020 | drop (rule 5) |
| L4 second pass, other lineage (3,600) | 17 | 10 | 0 | 0 | 41.4 | 0 | under 80 CPU-h; not queued again |
| L3b (1,200) | 22 | 0 | 0 | 0 | 23.5 | 0 | all 22 ended on the record: floor |
| L5 mixed below 3.9 (1,200) | 17 | 4 | 0 | 0 | 20.0 | 0 | mean best +2.0, 35% at or below: T too short, not a floor |
| L6b independent below 3.9 (1,200) | 7 | 0 | 0 | 0 | 8.3 | 0 | all on the record: floor |
| L2m fleongg multiplicative (1,200) | 6 | 0 | 0 | 0 | 8.8 | 0 | 4 near misses |

Start test, L1 + N (29 puzzles): start 0 mean best +2.45, start 1 +1.30; gains 4 to 5. Under 1.5: both starts stay.

What r3eval does not print (`scripts/table.py`, `scripts/extra.py`, output `data/extra.log`):

- **L6 by size.** scored_0672 (10 targets, 50 -> 48, cut seeds -2 -1 -1 0 +1 +1 +1 +1). The 5 others (32 targets,
  records 163-164): best of 4 seeds at the cut +7, +7, +9, +10, +11, all gated, 8.0 CPU-h. Independent passes at
  T 3,600 s: 10-18 targets at 3.9-5.3 per target 13 passes, 5 hits, gain 8, 57.5 CPU-h (0.139); 28+ targets 0 in 5.
- **Repeat passes at T 3,600 s** (not multiplicative): after a pass that gained 17 passes, 6 hits, gain 9, 59.6
  CPU-h, **0.151**; after a pass that did not gain 29 passes (13 gated), 3 hits, gain 3, 82.2 CPU-h, **0.036**.
- **Pool** (10+ targets). No puzzle without a pass is left at 3.9-5 per target outside exclude.json, and none in
  the small independent cell below 5.6. Free first passes exist only in: shared below 3.9 (202; of them 101 at
  3.5-3.9, none run yet), shared 3.9-4.35 (6, far starts), ipt 5 and more (large puzzles), 3 small independent
  puzzles at 6.2-6.9.
- **Left in the paying groups after round 5's share:** double gainers 2 free (0350, 0336; 4 more on g11 now);
  first-pass gainers with one pass 3 (0672, 0629, 0080); L2 3 (0045, 0105, 0055; 0708 runs on c05); gained on the
  second pass 2 (0238, 0193); near misses with one pass 2 (0276, 0854; 0062, 0739, 0588 run on c05); near misses
  after two passes 6. Near misses are taken against the record of today: 7 round-1 / round-2 gainers ended 3 or more
  above today's record or were gated on their last pass and are out (0157, 0194, 0291, 0546, 0605, 0843, 0934).

## 2. Decisions

| # | decision | number behind it |
|---|---|---|
| 1 | slowcool goes on, on every slot | rounds 3 and 4 merged 9 and 7; "tasks" 0.003 per CPU-h |
| 2 | another pass for every puzzle whose last pass gained and whose result is still the record (A, B, D: 7 puzzles), no cap on the pass count | 0.151 per CPU-h after a gain against 0.036 after no gain; g11 reads the third passes at 05:00 |
| 3 | L2: the last 3 puzzles + scored_0911 (fleongg's, small independent, 4.11) | L2 0.066; small independent 0.139 |
| 4 | near misses of the paying groups: second pass (E, 2), third pass (F, 6) behind the probes | N 0.052; L1 near misses 3 hits in 10 |
| 5 | L6: large puzzles not opened, fallback only; small independent probes instead (S: scored_0773 with 8 targets at 4.75, the 3 free at 6.2-6.9; S2: 4 of fleongg's at 5.9-6.3, one of them credited) | 0 in 5 gated at +7 and more against 5 in 13; no data above 5.3 for small puzzles |
| 6 | multiplicative: only the 10 near misses that have not had a second pass, at T 2,400 s (M) | first passes 0.029 / 0.020; round 5 runs 21 such second passes at 3,600 s |
| 7 | L5 near misses of the T 1,200 s pass: second pass at 2,400 s (N5, 5) | L5 at 1,200 s ended +2.0 on the mean: not a floor |
| 8 | shared 3.5-3.9 from the 3.9 end (L7h, 45 queued down to 3.54, 25 run at 3.68-3.90) on c03 / c04 | neighbour of shared 3.9-4.35 (4 hits in 15 passes, 0.060); 101 free; round 5 measures the far end (33 at 2.5-3.2) |
| 9 | c05 filler at 3,600 s: fleongg's 3.9-4.35 puzzles with public starts 9-14% above for 5 of the 7 (G), third passes of puzzles that ended 2 above (H, 8) | none; L2's own starts 18-29% above were gated 16 times in 21 |
| 10 | not queued: L4, L3b, L6b, mixed 3.9-4.35, ipt 5+ with 28+ targets, far starts as second starts | section 1 |

## 3. The files

```bash
python3 -I research/round16/r6plan/scripts/table.py $X research/round16/r6plan/data/table.json
python3 research/round16/r6plan/scripts/r6build.py --tree $X --out research/round16/r6plan      # log: data/build.log
```

One T 3,600 s list (L12 and L3ctl have the same order, so c05 takes what c01 / c02 left) and one T 2,400 s list.

| file | content in order (items a slot can take now) | items |
|---|---|---:|
| `queue_r6_L12.json`, `queue_r6_L3ctl.json` | A 2 (max_passes 3), [g11's 4 third passes, only if not reached], B 3, C 4, D 2, E 2, [c05's 3 second passes and L2 0708, only if not reached], S 4, F 6, S2 4, G 7, H 8; then tails: N5, L7h, L6 large 22, the round-5 items not passed, L7 | 287 |
| `queue_r6_L3.json` | M 10, [the 21 near misses on g11 / c01, only if not reached], N5 5, L7h 45; then the round-5 L3 items not passed, L7 | 219 |
| `queue_r6_tpu.json` | L7 from position 46 on (about 3.5 per target downwards), then its round-5 items | 204 |

Repeat items have two starts: seeds 1-4 the last pass's start, seeds 5-8 the record (if that pass gained) or
another lineage at most 35% above. scored_0274 has one start (the other lineage is 51% above).

## 4. Profile changes

| profile (slots) | queue_file | per_kernel | cool_s_min / cool_s_max | why |
|---|---|---|---|---|
| l12 (c01, c02) | `kaggle/slowcool/queue_r6_L12.json` | **11** (was 14) | 3600 / 3600 | repeats from the record are rarely gated: g11 v7 did 10 + 1 partial of 14 in 10.9 h (1 gated), c05 v15 the same. With 14, 3 of the best puzzles are held and not run. 8 full + 3 gated passes = 40 of 43.6 CPU-h |
| l3 (c03, c04) | `kaggle/slowcool/queue_r6_L3.json` | 20 | 2400 / 2400 | no harvest at 2,400 s exists yet (c04 v17 at 10:45 is the first). 1,200 s is too short at 3.5+ per target (L5); for multiplicative the two T do not differ beyond noise (hits 3 in 75 against 2 in 26) |
| l3ctl (c05) | `kaggle/slowcool/queue_r6_L3ctl.json` | 14 | 3600 / 3600 | its list is mostly probes, which gate at 1.6 CPU-h |
| tpu (t01) | `kaggle/slowcool/queue_r6_tpu.json` | 70 | 1200 / 1200 | unchanged |
| gpu (g11) | `kaggle/slowcool/queue_r6_L12.json`, 11 | | 3600 / 3600 | out of quota until 26 Dec; only so that it does not read a round-5 file then |

The largest kernel text is c04's, 112 KB (15 items with two starts); the largest accepted so far is about 116 KB.

## 5. Checks and dry runs

`verify.py $X/store/best.json queue_r6_*.json`: 0 problems in all four (`data/verify.log`). Against the main
`store/best.json` 3 second starts count as bad (0672, 0625, 0503: the teammate's record, which the main store does
not have yet).

`dry4.py --tree $X --dir research/round16/r6plan --prefix queue_r6 --at harvest --unreached 0` (profiles as they
are now, l12 14 per kernel; full output `data/dryrun.log`; slot names are labels):

```
l12   14 tasks 0350,0336,0672,0629,0080,0045,0055,0105,0911,0238,0193,0276,0854,0773 (9 with two starts); invalid starts 0; T 3600 s; 103 KB
      14 tasks 0478,0867,0797,0426,0458,0898,0253,0468,0274,0763,0733,0989,0299,0480 (5 with two starts); invalid starts 0; T 3600 s; 101 KB
l3    20 tasks 0625,0503,0891,0574,0723,0431,0178,0199,0138,0085,0893,0803,0141,0433,0833,0070,0925,0385,0699,0246 (15 with two starts); invalid starts 0; T 2400 s; 112 KB
      20 tasks 0805,0651,0226,0081,0432,0488,0823,0205,0984,0643,0142,0675,0109,0156,0963,0534,0987,0927,0189,0509; invalid starts 0; T 2400 s; 106 KB
l3ctl 14 tasks 0076,0048,0059,0437,0288,0740,0378,0782,0530,0363,0903,0726,0734,0408 (8 with two starts); invalid starts 0; T 3600 s; 108 KB
tpu   70 tasks 0316,0767,0871,..; invalid starts 0; T 1200 s on 224 workers; 149 KB
```

`scripts/dry6.py --tree $X --dir research/round16/r6plan --per-l12 11` (the real order: g11 harvested and not
relaunched, c01 + c02 at 09:50, c04 at 10:45, c03 + c05 at 11:50, each while the later kernels hold their puzzles):

```
c01  11 tasks 0350,0336,0672,0629,0080,0045,0055,0105,0911,0238,0193 (7 with two starts); invalid starts 0; 99 KB     [A 2, B 3, C 4, D 2]
c02  11 tasks 0276,0854,0773,0478,0867,0797,0426,0458,0898,0253,0468 (7 with two starts); invalid starts 0; 99 KB     [E 2, S 4, F 5]
c04  20 tasks: the first l3 line above                                                                                 [M 10, N5 5, L7h 5]
c03  20 tasks: the second l3 line above                                                                                [L7h 20]
c05  14 tasks 0274,0763,0733,0989,0299,0480,0076,0048,0059,0437,0288,0740,0378,0782 (2 with two starts); invalid starts 0; 101 KB   [F 1, S2 4, G 7, H 2]
```

With `--unreached 3` (every round-5 kernel leaves its last 3 puzzles): c01 / c02 as above; c04 takes M 10, 3
near misses that g11 left, N5 5, L7h 2; c05 takes its own 0739, 0588, 0708 first. Invalid starts 0, every list full.

## 6. Steps

1. Optional, better: after the g11 harvest is pushed (about 05:00 UTC) and before 08:30, make a fresh extract and
   run section 3's two commands, verify.py and dry6.py again. A third pass that gained on g11 comes back in group A
   (max_passes 4), g11's multiplicative results leave the lists, items whose record moved are re-judged. The files
   of today are valid without this step.
2. Copy the four `queue_r6_*.json` to `kaggle/slowcool/`, set the profiles of section 4 (live config and the
   reference copies), by about 08:30 UTC. Running kernels are not affected; held puzzles are skipped.
3. To open the large L6 puzzles after all: build with `--open-l6` (22 puzzles at the head of the L3ctl file only;
   c05 then runs 14 of them, about 22 CPU-h if all are gated).

## 7. Expected

Per-pass rates: A, B, D 0.35-0.4 (measured 0.53 after a gain, shaded for the third pass and fleongg's puzzles);
C 0.14 (L2) and 0.3 for the two small independent ones; E 0.25; F 0.15; S 0.3 for 0773 and 0.05 above 6; M 0.12;
N5 0.1; S2, G, H 0.05; L7h 0.03.

| slot | T | takes | expected at the kernel | range |
|---|---:|---|---:|---|
| c01 | 3,600 s | A 2, B 3, C 4, D 2 | 3.5 | 1-7 |
| c02 | 3,600 s | E 2, S 4, F 5 | 1.7 | 0-4 |
| c04 | 2,400 s | M 10, N5 5, L7h 5 | 1.9 | 0-4 |
| c03 | 2,400 s | L7h 20 | 0.6 | 0-3 |
| c05 | 3,600 s | F 1, S2 4, G 7, H 2 | 0.8 | 0-3 |
| all | | 76 puzzles, about 210 CPU-h | 8.5 | 3-15 |

Merged about 7 (range 2-13): round 3 merged 9 of 12 kernel gains, round 4 7 of 7, g11 v7 1 of 2; public merges
take the rest.
Only c01 and c02 run on measured rates. Round 5 itself (mostly multiplicative second passes, L5, L7 far end) is
expected at 3-5.

## 8. At the round-6 harvest: the rule for round 7

Run r3eval.py with `--files ...,kaggle/slowcool/queue_r5,kaggle/slowcool/queue_r6`, then table.py and extra.py.

1. **Repeats after a gain** (A, B, D and g11's 4 third passes; pooled with the 17 so far): 0.10 per CPU-h or more:
   the rule stays (a puzzle gets a pass as long as its last pass gained and its result is the record). Below 0.05
   on the third and later passes alone (10+ passes): cap at 2 passes.
2. **F (6 third passes without a gain) and H (2):** 2 hits or more: keep F. 0 or 1: no pass after two passes
   without a gain.
3. **Small independent probes** (S, S2): scored_0773 at or below the record: second pass. Any 6+ puzzle with a
   seed at or below the record: second passes for all 7 and the cell stays. All gated: closed.
4. **L6, 28+ targets:** read c05 v17's 6 probes (harvest 11:50). A puzzle that passes the gate with a seed at most
   1 above the record: build round 7 with `--open-l6`. All gated again: closed (0 in 11).
5. **Shared below 3.9:** L7h (25 at 3.68-3.90, 2,400 s) and round 5's far end (33 at 2.5-3.2) on their own CPU-h.
   L7h at 0.03 or more: the next 40 of the list on two slots. Below 0.03 with 60+ CPU-h: closed for the CPU slots.
6. **Multiplicative second passes** (round 5: 21 at 3,600 s; round 6: 10 at 2,400 s), pooled: below 0.03 after 80
   CPU-h: multiplicative is finished. 0.05 or more: second passes for the remaining near misses.
7. **T of the l3 profile:** L5 at 2,400 s (c04 v17, 6 puzzles) and 3,600 s (c02 v17, 8) against 1,200 s (mean best
   +2.0, 35% at or below). If 2,400 s is within 0.5 of 3,600 s on the mean best: keep 2,400. Otherwise 3,600 / 14.
8. **G:** a hit or 2 near misses in 7: second passes; else closed.
9. **Capacity:** l12 at 11 finishing more than 1 h early (wall-h under 9.9): 12; puzzles not started: 10.
10. **Whole profile:** if items 2-6 and 8 all close, what pays is the repeat rule alone, about 1 kernel per round.
    The other 4 slots then need a different engine or idea; another round of the same filler is not justified.

## 9. Limits

- The size split of the independent family rests on 1 hit (0672) against 5 gated probes; c05 v17 adds 6 large
  probes before round 7.
- Third and fourth passes have no harvested data yet (g11 at 05:00 is the first).
- A newly credited puzzle drops out at the launch unless its item has `fleongg_ok` (set on the 20 items that are in
  exclude.json today).
- `r6build.py` was run on today's extract only (and with `--open-l6`); a rebuild on a later extract needs
  verify.py and dry6.py again.
- Records move every hour. An item whose start is no longer above the record is skipped by the fleet; a repeat
  whose record was lowered by a public merge still runs, from a start that is now stale.

## 10. Files

- `queue_r6_L12.json`, `queue_r6_L3.json`, `queue_r6_L3ctl.json`, `queue_r6_tpu.json` - the round-6 queue files.
- `scripts/table.py` - per-puzzle table (passes, holds, groups, exclusion) -> `data/table.json`.
- `scripts/extra.py` - L6 by size, pool by cell, repeat passes by the previous pass -> `data/extra.log`.
- `scripts/r6build.py` - the builder (`--open-l6`, `--n-l7`, `--launch-in-h`); log `data/build.log`.
- `scripts/dry6.py` - dry run in the real launch order with `--per-l12`; `data/dryrun.log` has all dry runs.
- `data/r3eval.log`, `data/verify.log`.
