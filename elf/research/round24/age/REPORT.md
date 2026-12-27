# Round 24: slowcool merge rate by record age, source and earlier passes

27 Dec, data up to the 12:17 UTC harvests. Scripts in `scripts/` (run in this order): `build_table.py` (one row per
puzzle-pass), `analyse.py` (-> `tables.md`), `deeper.py` (-> `deeper.txt`), `starts_census.py` (-> `census.txt`).

## Data and definitions
- 146 slowcool kernels of both accounts (deduplicated by tag), 1,580 finished puzzle-passes. **680 use the gap recipe**
  (T 3600, 8 seeds, cut 0.4, keep 2): 2,397 CPU-h, 62 wins, kernel gain 91, merged 80.
- **Win** = the pass ended below the record it was given. **Kernel gain** = instructions below that record.
  **Merged** = what the harvest line credited (lower: duplicates and records beaten before harvest).
- **Age** = kernel launch minus the first hourly store commit holding that record length (so 0-1.5 h older than the
  ages quoted in PROGRESS.md; 0836 is 4.0 h here, 0965 2.0 h).
- **gapstart** = the record program is one of the starts (400 passes: all passes since 22 Dec plus the 19-21 Dec
  repeats). The other 280 (18-21 Dec) started from far programs on never-cooled puzzles and are a different regime;
  age tables below use gapstart only.
- Not in the data: teammate c05 v33 (harvested, 0 merged) and the kernels still running (c01 v14, c02 v12, teammate
  c01/c02 v40).

## Q1. Merge rate by age, source, earlier passes

Age, gapstart passes, all sources (rates per CPU-h):

| age at launch | passes | wins | win rate (90% CI) | kernel gain | merged | CPU-h | kgain/CPU-h | merged/CPU-h |
|---|---|---|---|---|---|---|---|---|
| < 3 h | 63 | 9 | 14% (9-23) | 10 | 7 | 216 | 0.046 | 0.032 |
| 3-12 h | 85 | 17 | 20% (14-28) | 22 | 17 | 303 | 0.073 | 0.056 |
| 12-48 h | 41 | 3 | 7% (3-17) | 5 | 5 | 152 | 0.033 | 0.033 |
| > 48 h | 211 | 4 | 2% (1-4) | 7 | 7 | 759 | 0.009 | 0.009 |

Public records only (own records removed), gapstart: < 12 h 16/116 (13.8%, 0.047 kgain, 0.030 merged per CPU-h);
12-48 h 2/39 (5.1%, 0.021); > 48 h 4/211 (1.9%, 0.009).
- **Fresh vs old is real**: < 12 h against > 48 h, Fisher p = 0.00004.
- **The 3 h line is not supported.** Public non-goodpjw: < 3 h 8/47 (17%), 3-12 h 4/32 (12.5%), p = 0.75. The r23
  "all 4 under 3 h" is 4 wins; over all rounds the 3-12 h bucket wins as often.
- **12-48 h is unclear.** 8-seed passes since 22 Dec on public non-goodpjw records: 0/33. But the 16-seed p16 run
  (22 Dec) won 4/11 at 12-48 h. < 12 h vs 12-48 h is p = 0.25. Not enough to call a cliff at 12 h.

Source x age (gapstart):

| source | < 3 h | 3-12 h | 12-48 h | > 48 h |
|---|---|---|---|---|
| public, not goodpjw2008 | 8/47, 0.055 kgain/CPU-h | 4/32, 0.045 | 1/36, 0.008 | 4/209, 0.009 |
| goodpjw2008 | 0/14, 0 | 4/23, 0.061 (merged 0.024) | 1/3 | 0/2 |
| our own finds | 1/2 | 9/30, 0.108 (merged 0.099) | 1/2 | none |

- **goodpjw2008 is not a dead source**: 4/37 at < 12 h (11%) against 12/79 for other public records (15%). The split
  is by length: **under 150 instructions 4/18 (22%), 150-199 0/19** (p = 0.046, thin). Its wins merge badly (2 of 5
  instructions: 0458, 0629 and half of 0363 were beaten before harvest), so merged is ~0.02-0.03 per CPU-h.
- By owner at < 12 h: ozertuu 4/13, royalacecat 3/21, siemmebrahtu 2/4, alexchilton 1/17, ishankarnick 1/16
  (all too thin to rank).
- **Our own new records are the best pool**: first follow-up pass on a record set by slowcool (any 3600 s recipe)
  12/47 (26%), kernel gain 16 in 236 CPU-h = 0.068 per CPU-h. Caveats: 9 of the 12 wins are from 19 Dec or earlier
  (9/20 then, 3/27 since = 0.025 per CPU-h). Records set by a win of exactly 1 were beaten again 11/29; records set
  by a win of 2+ only 1/17 (p = 0.03).

Earlier passes:
- All gap passes by earlier long passes (T >= 1200) on the same record: 0 earlier 55/487 (11%, 0.041 merged per
  CPU-h); 1 earlier 5/170 (3%, 0.010); 2+ earlier 2/23.
- Earlier passes on the puzzle under an older record do not matter for fresh records: public non-goodpjw < 12 h
  wins 4/24, 3/20, 2/17, 3/18 for 0, 1, 2, 3+ earlier long passes.
- Length (all gap passes): 100-149 43/335 (13%), 150-199 11/236 (5%), under 100 8/105 (8%), 200+ 0/4. On fresh
  public non-goodpjw records the 150-199 range still wins 7/52 (13.5%), so no length cut there.
- Merged / kernel gain on fresh public records is 12/19: a third was lost to duplicates and to records beaten before
  harvest (7-puzzle kernels harvest up to 6 h after a find). The 1-per-kernel setting should recover part of it.

## Q2. Is the gain predictable from the 40% cut? Does a second pass win?

Min seed length at the cut minus the record, all 680 gap passes:

| min cut - record | passes | wins | kernel gain | CPU-h | kgain/CPU-h |
|---|---|---|---|---|---|
| below (-1, -2 or more) | 53 | 53 | 78 | 228 | 0.34 |
| 0 | 182 | 7 (4%) | 10 | 756 | 0.013 |
| +1 | 76 | 1 | 2 | 302 | 0.007 |
| +2 or more | 369 | 1 | 1 | 1,112 | 0.001 |

- **The pass is decided at the cut.** 53 of 62 wins were already below the record at 40%. The B phase added a
  further 6 instructions on those 53 (about 58 CPU-h, 0.10 per CPU-h).
- B phases on seeds exactly at the record: 7 wins / 155 passes, 10 instructions for about 173 CPU-h of B time
  (0.058 per CPU-h; gapstart only 3 instructions in ~105 CPU-h, 0.029). Same order as a new fresh pass: keep.
- So "predictable" only in the trivial sense: nothing before the cut predicts it, and after the cut it is known.

Second pass on the same record after a pass that did not win:

| earlier pass -> this pass | passes | wins | kgain/CPU-h |
|---|---|---|---|
| gapstart -> gapstart (a true repeat) | 46 | 0 | 0 |
| ... of which record < 48 h old | 6 | 0 | 0 |
| far start -> gapstart (r21, r21c) | 69 | 3 (4%) | 0.024 |
| far start -> far start, earlier cut <= +1 | 13 | 3 (23%) | 0.119 |
| far start -> far start, earlier cut >= +2 | 27 | 1 (4%) | 0.013 |

- By where the earlier gap pass ended: at the record 2/39 wins (0 merged), +1 above 3/30 (kgain 7 in 99 CPU-h, 0.071
  per CPU-h), +2 0/19, +3 or more 2/77. All 5 of the end-at-0/+1 wins are passes whose start programs differed from
  the earlier pass (r21 style) on records over 48 h old.
- **A true repeat on a fresh record has only 6 passes of direct data (0 wins): too thin.** Proxy (split each fresh
  < 12 h pass into two halves of 4 seeds, 2 per start; chance the second half goes below the record given the first):
  first half at the record 18%, at +1 12%, at +2 5%, at +3 or more 5%, first half already below 53%. Unconditional
  4-seed rate 12%; after a failed half 6.6%. For records over 48 h the same proxy gives under 1% whatever the first
  half did. So a near miss (+0/+1) on a fresh record roughly keeps the first-pass rate; a miss by 2+ cuts it to a third.

Which start wins (new, from the per-seed data):
- Fresh public records (< 12 h, 8 seeds): seeds started from **the record program** went below at the cut 16/313
  (5.1%); seeds from the previous record 4/315 (1.3%). Own records: 13/96 against 3/128.
- All sources under 48 h, 8- and 16-seed passes: passes won only by record-start seeds 23, only by the other start 7,
  both 3 (sign test p = 0.005; public records alone 14 vs 6, p = 0.12). In the 16-seed p16 run 5 of 6 wins came from
  the 8 record-start seeds.
- Over 48 h there is no difference (2 vs 2 in 211 passes).

## Q3. Recommendation for the 6 idle slots (expected merged instructions per CPU-h)

Baseline to beat: old records 0.009; r23 as run 0.031; fresh public first pass 0.03 merged (0.047 kernel gain).

1. **Follow-up pass on every record we set ourselves that has had no long pass since: ~0.03-0.07 per CPU-h.**
   Data: 12/47 follow-ups won (0.068 kgain per CPU-h overall, 0.025 since 20 Dec). 13 candidates under 200 right now
   (census.txt): 0965 (172), 0836 (168), 0293 (173), 0587 (136), 0336 (134), 0275 (132) were set by a win of 1
   (11/29 history) and 0273 (164) by a short-mode find -> first; then 0915 (164), 0666 (134), 0935 (150) (wins of 2-3: 1/17 history) and the GPU
   finds 0632 (168), 0204 (187), 0242 (144) (no slowcool history on gpud2 records; treat as fresh public). About
   45-55 CPU-h, expected 1.5-3 instructions. Rule from now: a slowcool or GPU win re-queues its puzzle at once,
   starts = the new record (see 2). Check first that no running kernel holds them.
2. **Put the seeds of every fresh-record pass on the record program (8 of 8, or 6 + 2): ~0.05-0.07 kgain per CPU-h
   against 0.047 now.** Data: per-seed 5.1% vs 1.3% (public), 23 vs 7 passes (p = 0.005 all sources, 0.12 public
   only). With 4 record-start seeds 9.5% of fresh passes went below from that start; 8 such seeds give ~18% if
   halves were independent, ~15% allowing for clustering, against 12.9% for the mixed recipe. Costs nothing; this is
   a recipe change, not a slot use. Moderately supported, not proven: run it as the default and compare at 30 passes.
3. **Unlock goodpjw2008 records under 150 instructions, 3-48 h old or fresh: ~0.02-0.03 merged (0.06 kernel gain)
   per CPU-h.** Data: 4/18 under 150, 0/19 at 150-199; 0/14 in the first 3 h but 4/23 at 3-12 h. 7 unpassed
   candidates at 23-27 h (0747, 0756, 0161, 0502, 0606, 0861, 0459), 0 under 12 h right now. Thin (18 passes);
   kill rule 0 wins in 8 passes. Keep skipping its 150-199 records.
4. **Second pass with 8 record-start seeds on fresh (< 24 h) public records whose first pass had its best cut at the
   record or +1: ~0.03-0.05 kgain per CPU-h; at +2 or more ~0.015.** Data: split-half proxy only (12-18% against 5%),
   direct repeats 0/6. Candidates now: 0579 (152), 0670 (159) at +1; 15 more at +2 or worse (0080, 0422, 0507, 0497,
   0621, 0345, 0920 at +2 are the better half). The near-miss two are worth it; the +2 group only when nothing in
   1-3 is left, with a kill rule of 0 wins in 10. Too thin to promise.
5. **Unpassed public records 12-48 h old: ~0.01-0.03 per CPU-h.** Data: 0/33 with 8 seeds since 22 Dec, 4/11 with 16
   seeds on 22 Dec. 7 candidates not yet run (0857, 0691, 0815, 0884, 0951, 0131, 0648; five are under 100, a range
   with one fresh pass in the data). Filler only.
6. **Do not use**: records over 48 h (4/211, 0.009; true repeats 0/46), any second pass on old records, 64 seeds
   (0/6, 142 CPU-h). **Cannot tell**: T longer than 3600 s (never run), 200+ records with the long recipe (4 passes),
   16 seeds as such (its wins are the record-start effect: 5 of 6).

Slot plan now: 1 takes ~13 passes (all 6 idle slots for ~4 h at 1 per kernel, or 3 slots at 2 per kernel so that
3 stay free for new public records), then 3 (7 passes), then 4. That is ~25 passes, ~90 CPU-h, expected 3-5 merged
instructions if the historical rates hold, and 1-2 if only the post-20-Dec rates do. New public records keep
priority over all of it, at any age under 12 h, not just 3 h.

## How sure
- Solid: fresh (< 12 h) vs old (> 48 h); the cut decides the pass; true repeats on old records are worthless.
- Suggestive (p = 0.005-0.05 on 20-50 passes each, era confound: 18-21 Dec was a richer pool): record-start
  seeds, goodpjw under 150, own follow-ups after a win of 1.
- Unknown: 12-48 h, repeats on fresh records, T > 3600 s, length under 100 on fresh records.
