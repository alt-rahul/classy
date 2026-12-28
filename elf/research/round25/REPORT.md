# Round 25: what idle CPU slots should run

28 Dec, data up to the 27 Dec 23:17 UTC harvests (census time). Local CPU used: a few seconds. No Kaggle calls.
Scripts in `scripts/` (run in this order): `build_table.py` (-> `passes.json`, the round 24 builder with the store
history extended), `a1_overview.py`, `a2_bphase.py`, `a3_census.py` (-> `census.txt`, `census.json`),
`a4_predictors.py`, `a5_ties.py` (-> `pool_ties.json`), `a6_extra.py`, `make_queue.py` (-> `proposed_queue.json`,
`queue_and_tests.txt`). Each `aN_*.py` writes the `aN_*.txt` next to this file.

Data: 183 slowcool kernels of both accounts, 1,651 finished puzzle-passes, 751 with the gap recipe (T 3600, 8 seeds,
cut 0.4, keep 2). 61 passes are new since the round 24 report. Definitions as in round 24 (win, kernel gain, merged,
gapstart, age). All rates are per CPU-h; a pass costs 3.2 CPU-h without a B phase, 3.8 or 4.4 with one.

## Short answer

1. Nothing found here is worth more than a first pass on a fresh public record (0.047 merged per CPU-h under 12 h).
   That stays first, and two free recipe changes make it better (R1, R2 below).
2. For slots that would otherwise sit idle there are three uses with a positive expected value. All are small:
   about **3.5 merged instructions (range 0.7 to 8) for ~460 CPU-h**, which is one day of the 6 idle slots.
3. So idle slots alone do not close the 9 to silver against a line that moves 5 to 15 a day. On 27 Dec the store
   gained 55 instructions from public merges and 10 from our kernels. The kernels are the tie-breaker, not the engine.
   Running them still beats leaving the slots idle, because idle is worth exactly 0 and nothing here costs anything
   but launches.

## Ranked options (expected merged instructions per CPU-h)

| # | option | rate, best guess (range) | size now | expected merged | kill rule |
|---|---|---|---|---|---|
| R1 | recipe: all 8 seeds start from the record (records under 48 h) | +20 to 30% on every fresh pass: about +0.008 (0.002 to 0.015) on top of 0.035 to 0.047 | every fresh pass, ~100 to 150 CPU-h a day | +0.3 to 1.2 a day, no extra CPU | revert if 0 wins in the first 25 first passes on records under 12 h (history 28/163 = 17%; 0 in 25 has a 1% chance at that rate) |
| R2 | recipe: resume every seed at or below the record at the cut, up to 4 (keep 4, resume_above 0) | 0.03 to 0.10 on the extra B time | ~0.06 CPU-h a pass (1 pass in 18 has a third such seed) | +0.1 to 0.25 a day | revert if 0 of the first 15 extra B seeds (third and fourth kept) ends below the pass's other seeds |
| 1 | second pass, 8 record seeds, on records under 48 h of length 100-149 (queue B) | 0.020 (0.003 to 0.05) | 14 non-goodpjw items, ~46 CPU-h | 0.9 (0.1 to 2.3) | stop the arm at 0 merged in the next 12 passes (that makes 0 in 21 with the last 9). Never a third pass. |
| 2 | tie-start test: old records of 100-149 started from a different program of the same length that we already hold (queue A) | 0.015 (0.002 to 0.04) | 74 puzzles; test = first 28, ~92 CPU-h | 1.4 (0.2 to 3.7) for the test | 0 merged in 28 passes: stop and drop the ties.csv change. 1 or more: run the other 46 and apply the change. |
| 3 | sweep of records never given a long pass on the current record, length 100-199, youngest first (queue C) | 0.004 (0.0005 to 0.012) | 100 puzzles, ~330 CPU-h | 1.3 (0.2 to 4) | 0 merged in 60 passes (~200 CPU-h): stop for good |
| - | idle | 0 | | 0 | |

Not ranked, because the data says no or says nothing: longer T, another cut fraction, 16 seeds, B phase on seeds at +1,
third passes, repeats on records over 48 h from the same start, goodpjw 150-199, records under 100, 200+ (details in
the last section).

Slot plan for the 6 idle slots: keep 1 slot per account free for the hourly fresh refill, and give the other 4 queue B
first (2 per kernel), then queue A and queue C at 4 per kernel (3.3 h a kernel, so a slot is never more than ~3 h
from free; age under 3 h and 3 to 12 h win equally, so that wait costs nothing measurable). Fresh public records
always go first and take any slot that is free.

## Evidence

### R1. All 8 seeds on the record (`a2_bphase.txt`, `queue_and_tests.txt`)
- Seeds below the record at the cut, records under 48 h, T 3600, passes with per-seed start data:
  record-start seeds **58/1,399 (4.1%)**, other-start seeds **11/1,206 (0.9%)**, Fisher p = 1e-7.
- Round 24 era alone (6 + 2 layout): 6/358 (1.7%) against 0/122. Same direction, p = 0.35 by itself (the era is
  mostly follow-ups and repeats, which is why both numbers are lower).
- Expected seeds below the record per pass: 6 + 2 gives 6 x 4.1% + 2 x 0.9% = 0.26; 8 + 0 gives 0.33 (+24%).
  With round 24 era rates: 0.10 against 0.13 (+33%). Wins cluster inside a pass, so the lift in pass win rate is
  smaller than the lift in seeds; I use +20 to 30%.
- What is lost: the 2 seeds from the previous record. All five round 24 finds came from record-start seeds.
- Confidence: high on the direction, medium on the size.
- Change: queue items only (`starts` = [record], or no `starts` and `start` = the record). No code.

### R2. Resume every seed at or below the record (`a2_bphase.txt`, `a6_extra.txt`)
B phase per kept seed, records under 48 h, gapstart:

| seed at the cut | B seeds | ended below the record | ended shorter than at the cut |
|---|---|---|---|
| below the record | 44 | 44 | 1 |
| at the record | 46 | **6 (13%)** | 6 |
| +1 | 32 | 0 | 3 |
| +2 | 26 | 0 | 7 |

- For records over 48 h: 132 B seeds at the record, 0 went below (p = 0.0002 against the 6/46). Ties on old records
  are dead; ties on fresh records are the most productive state in the data (6 instructions in 27.6 CPU-h of B time,
  0.22 per CPU-h at 12-48 h and 0.11 under 12 h).
- **resume_above 0 (round 24) is right**: 0 of 58 B seeds from +1 or +2 went below the record. Do not relax it.
- keep 2 leaves some of these seeds unresumed: 14 of 258 passes had 3 or more seeds at or below the record; 21 seeds
  at the record and 4 below it were dropped (15 CPU-h of B time not spent). 0571 is the current example (3 tied seeds
  on both passes, 2 resumed).
- At 13% per tied seed that would be ~2.7 seed-wins, but several sit in passes that already won or on a plateau
  (0594 had 7 seeds at the record and both B seeds stayed there). I count 0.5 to 1.5 instructions over those 258
  passes: 0.03 to 0.10 per CPU-h on 15 CPU-h. Small, nearly free.
- Change: profile keys only, `"keep": 4` with `"resume_above": 0` in the slowcool engine object of
  `profile_tasks_slowcool_r24.json` and `_r24tm.json`. keep 4 and not 8, so that a plateau puzzle cannot spend 4.8
  CPU-h on B. `sc_plan` then budgets 4 B runs a puzzle (2.6 h for 2 puzzles on 4 workers, far inside the 11 h), and
  `skip_b_agree` still applies (seeds 8 > keep 4).
- Confidence: medium (46 seeds).

### Option 1. Second passes on records under 48 h, length 100-149 (`a4_predictors.txt`, `a6_extra.txt`)
- Repeats on a record under 48 h after a pass that did not win, all data: **2 wins in 31 passes (6.5%, 90% CI 1 to
  19%)**, 104 CPU-h, kernel gain 6 (0345 gave 5). That is 0.019 wins per CPU-h; at the usual 1.3 instructions a win
  0.025 per CPU-h. It matches the round 24 split-half proxy (6.6% after a failed half). The measured 0.058 is one
  lucky +5.
- Nothing predicts which repeat wins: best earlier end at the record 0/2, +1 0/3, +2 1/11, +3 or more 1/15. The two
  wins followed ends of +2 and +3. "Near miss" is not a signal, which also answers idea 3 (near-miss variants).
- Repeats on records under 12 h: 0/17 against 28/163 first passes (p = 0.08). Both wins were at 12 to 48 h. So
  repeating at once on a just-failed fresh record is the weakest version.
- **Length is the one usable predictor.** First passes on records under 48 h since 22 Dec: **100-149 12/60 (20%,
  0.073 kernel gain per CPU-h), 150-199 8/123 (6.5%, 0.023)**, p = 0.010. Under 100: 0/5 since 22 Dec.
  Before 22 Dec 100-149 won 10/26. Round 24 saw no length effect on fresh public non-goodpjw records (7/52 at
  150-199); with own and goodpjw records included the effect is there. Medium confidence.
- "Puzzle won by slowcool before" does not predict once own records are removed (3/21 against 16/155).
- Third passes: 0/2 here, and the proxy says each failed pass halves the chance. Do not run them. 0571's third pass
  (running) is on a 161 record; three seeds tied twice and all four B runs stayed at 161: it looks like a plateau,
  not a near miss.
- Follow-ups on our own finds: 1/15 in the round 24 era (0.020 per CPU-h), 1/14 since 22 Dec. Same value as a
  second pass, so they belong in this queue at the same priority, 100-149 first. The 0.068 of round 24 was the
  19 Dec pool.
- Estimate 0.020 (0.003 to 0.05): the pool is 12 to 48 h old now and first passes fall from 0.034 at 12-24 h to 0.012
  at 24-48 h.
- Queue B: 20 items (0229, 0587, 0336, 0105, 0691, 0734, then the 100-149 records with two passes, then six goodpjw
  records last; the goodpjw under-150 arm was stopped at 0 in 7, so leave those out unless everything else is done).

### Option 2. Tie-diversity restarts (`a5_ties.txt`, `a6_extra.txt`)
What the kernel outputs keep:
- `stats.json` holds only lengths (a, b, best, starts). `improved.csv` holds a program only when it is strictly
  shorter than the record (`SlowCool.write`: `if len(self.best[k]) < len(self.base[k])`). `kernel_log.json` holds
  the log lines, lengths only. **Record-length programs are thrown away.** We cannot even tell whether a tied seed
  returned the record itself: at T 3600 record-start seeds sit 1 to 8 above the record at the cut, so a seed at the
  record came back to that length, by the same or by another program.
- Where the ties come from (passes ending at the record, per-seed data): 249 tied seeds from the other start, 50 from
  the record start. Most are old records (73 of 104 tied passes are over 48 h).

Is a tie worth restarting from?
- Fresh records: the direct data is 0/2 repeats after a pass that ended at the record, plus 0571 (two more passes at
  the record). No support, tiny sample. A tie found by annealing from the record is probably close to it, and seeds
  already leave the start by several instructions, so I expect a tie start to behave like a new seed, that is like
  option 1.
- Old records: there is weak evidence that a *different start program* matters. Next pass on the same old record
  after a failed pass: same start again 0/48 (165 CPU-h); start changed 7/131 (far start to another far start 4/45,
  far start to record start 3/86; 0.018 to 0.042 kernel gain per CPU-h). Fisher p = 0.19. This is the r21 effect.
- We already hold what is needed to test this without any code change: `store/lineage_pool.jsonl` has **323 programs
  at the current record length that differ from the record, on 217 puzzles** (143 under 100, 74 at 100-149, none
  above; all records over 10 days old; sources: older public pools and our November runs; value overlap with the
  base at pool time: median 0.44, so these are really different programs, not neighbours).
- No slowcool pass ever started from one of them (the 18-21 Dec far starts were all 3 or more above the record).
- Test: queue A, the 74 puzzles of 100-149, seeds 1-6 from the pool tie(s), 7-8 from the record (`starts` =
  [tie, tie, tie, record], or the distinct ties where a puzzle has several). Order: puzzles where an earlier pass got
  back to the record first, then lowest overlap. First 28 puzzles = 4 kernels of 7, ~92 CPU-h.
- Estimate 0.015 (0.002 to 0.04). Low confidence: the analogy (changed start on old records) is p = 0.19 and those
  wins came from a pool that r21 and r21c have since drained (r21c: 0.006).
- The under-100 ties (143 puzzles) are not proposed: old records under 100 won 0/26.

Recipe change to keep ties (apply only if the queue A test merges something, or together with the next dataset
re-version for another reason; the runner ships in the Kaggle dataset, so it costs one dataset update):
- File `kaggle/runner.py`, class of `run_slowcool` (the one with `offer`, `done`, `write`).
- `offer(self, it, progs, phase)`: inside the lock, after `good` is built, for each `q` in `good` with
  `len(q) == len(self.base[k])`: if `q == self.base[k]` add 1 to `it['tie_same']`; else append `q` to `it['ties']`
  when it is not already there and the list has fewer than 4 entries. Initialise `'ties': [], 'tie_same': 0` in the
  item dict in `__init__`. Nothing else in `offer` changes (gain logic untouched).
- `write(self, final)`: add `'ties': len(it['ties'])` and `'tie_same': it['tie_same']` to `items[k]` in
  `stats.json`, and write a new file `ties.csv` (same atomic tmp + `os.replace` pattern) with header
  `id,len,program`, one row per kept tie.
- `kaggle/fleet.py` harvest: optional second step, append the rows of `ties.csv` to `store/lineage_pool.jsonl` with
  `src` = `sc_tie` (same entry format as `queues.py` line ~164). Until then the file just stays in the output dir.
- Behaviour unchanged when no tie occurs; cost is a few list operations per finished run.
- The first thing it buys is a fact we lack: how often a tied seed is the record itself (`tie_same`).

### Option 3. Old records (`a1_overview.txt`, `census.txt`)
Is the round 24 number (over 48 h: 0.009 merged per CPU-h) robust? Only as an upper bound.
- All gapstart gap passes on records over 48 h: 213 passes, 4 wins, 7 merged, 766 CPU-h: 0.0091. 90% interval on the
  win rate 0.0018 to 0.012 per CPU-h, so 0.003 to 0.021 merged per CPU-h.
- It is not one population. Three of the four wins (6 of 7 instructions) came in the first r21 kernels on 26 Dec, on
  records over 300 h old whose earlier passes had started from far programs. Passes launched 22 to 24 Dec: 0/80 in
  318 CPU-h. r21 then r21c fell from 0.0125 to 0.006.
- The class that is left, records with **no earlier long pass on the current record: 1/84, 1 merged in 303 CPU-h =
  0.0033** (90% interval on wins 0.0002 to 0.016 per CPU-h).
- By age: 48-96 h 0/14 (50 CPU-h), 96-240 h 1/35, over 240 h 3/164. The 48-96 h class is too thin to call; first
  passes fall 0.061 (under 12 h), 0.034 (12-24 h), 0.012 (24-48 h), so I put 48-96 h at about 0.005 to 0.01.
- Passes on old records that ended at the record: 73, none ever won, and their 132 B seeds never moved. Second
  passes from the same start: 0/48. So only never-passed records are worth a slot.
- Census now (under 200, no long pass on the current record): 12-48 h 8 (7 are goodpjw 150-199, history 0/19, and
  0311 at 95), 48-96 h 11, 96 h to 10 d 47, over 10 d 75. Queue C takes the 100 of length 100-199, youngest first,
  goodpjw 150-199 last.
- Estimate 0.004 (0.0005 to 0.012). Positive, so it beats idle; it is filler and should never hold a slot that a
  fresh record or queues B and A could use.

## What the round 24 era showed (61 passes, 205 CPU-h, 10 merged, 0.049 per CPU-h)

| class | passes | wins | merged | CPU-h | merged per CPU-h |
|---|---|---|---|---|---|
| public, first pass, under 12 h | 11 | 2 | 3 | 38 | 0.079 |
| second pass on the same record | 21 | 2 | 6 | 72 | 0.084 (0.014 without 0345's +5) |
| own record, first follow-up | 15 | 1 | 1 | 50 | 0.020 |
| public, first pass, 12-48 h | 5 | 0 | 0 | 16 | 0 |
| goodpjw, first pass, 12-48 h | 7 | 0 | 0 | 22 | 0 |
| third pass | 2 | 0 | 0 | 6 | 0 |

12 of these passes had their best seed at +1 at the cut and ran no B phase; by the table under R2 that cost nothing.

## Closed or not supported (do not spend slots)
- **Longer T**: never run above 3600, so no direct data. Indirect: the last 60% of the cooling improved 1 of 44 seeds
  that were below the record at the cut and 0 of 58 at +1 or +2; 53 of 62 wins were visible at 40%. Nothing points to
  more cooling per seed. Shorter T is confounded with other pools (T under 3600 on record starts: 6 wins in 539 passes, mostly short-mode recipes on old records).
- **Another cut fraction**: only 0.4 exists in the data. No basis.
- **16 seeds**: 8/31 wins, 0.058 kernel gain per CPU-h against 0.052 for 8 seeds on records under 48 h. Same per
  CPU-h, so it is just two passes at once. 64 seeds 0/3.
- **B phase on +1 seeds, third passes, same-start repeats on old records, goodpjw 150-199, records under 100,
  200+**: 0/58, 0/2, 0/48, 0/19, 0/26 old (0/5 fresh since 22 Dec), and rounds 18 and 22 (0 in 58 runs and 0 in 107
  CPU-h).
- Round 20's closed structural ideas were not reopened; nothing in the pass data points at one. The only new lever
  here is a start-program change (option 2), which is an operator-level use of programs we already hold.

## How sure
- Solid: record-start seeds beat other-start seeds (p = 1e-7); ties resume well on fresh records and never on old
  ones (p = 0.0002); B from +1 never wins (0/58); same-start repeats on old records are worthless (0/48).
- Suggestive: length 100-149 against 150-199 on fresh records (p = 0.01, era and source mix differ); repeats at
  6.5% (31 passes).
- Weak: changed start on old records (p = 0.19), hence the tie test with a hard kill rule; the old never-passed rate
  (1 win in 84).
- Not known here: which kernels are running now. The census stops at 27 Dec 23:17, so check every queue item
  against running kernels and against records that changed since (0037, 0318, 0442, 0530 had passes after it).

## Files
- `proposed_queue.json`: three lists (`A_tie_start_old_100_149` 74, `B_repeat_fresh_100_149` 20,
  `C_old_never_passed_100_199` 100), each item with `k`, `starts` (which programs the seeds use; for A the
  lineage-pool `lid` of the tie) and a one-line `reason`. Keys only: the main session builds the queue files with
  programs and stamps `once_after`. The pool ties must pass the referee on the current store before use (the runner
  drops invalid starts and logs it).
