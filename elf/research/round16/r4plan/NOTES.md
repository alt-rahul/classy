# Round 16 - slowcool round 4 plan (direction "r4plan")

Written under `research/round16/r4plan/` only. Nothing outside it was changed (the dry runs write kernel texts to the
git-ignored `kaggle/build/slowcool_dryrun/`), nothing was committed, pushed, submitted or sent to Kaggle, no local
engine run. Inputs: the teammate branch at `a4dad05` (19 Dec 02:47 UTC, round 2 harvested, round 3 launched), read
with `git archive` into a scratch directory; `research/round16/scplan/` (plan and candidate list); fleongg's
experiment tables already in the repo.

Terms as in scplan: **ipt** = instructions per target at the record; **pass** = one puzzle under the recipe (up to
8 seeds to the cut at 40% of T, the best 2 finished); yields are merged instructions per Kaggle CPU-hour.

## 0. In short

1. Round 2 merged 15 against a prediction of about 7 (range 3-12). Three of five cells came in as predicted; the
   independent family (5 in 7 puzzles, predicted 0-2) and the shared low cell (2, predicted 0-1) came in above.
2. Kill rule, cumulative: mixed 3.9-4.35 is dropped (2 in 93 CPU-h = 0.021). Everything at 4.35-5 and the
   independent family stay. Far starts (50% and more above the record) gave 0 in 9 passes.
3. 14 round-2 puzzles meet the L1 rule after one correction to the rule (section 2).
4. Round-4 files are built and are **supersets of the round-3 files**: every round-3 item is still at the head, so a
   puzzle that round 3 did not reach is taken first, and the files can replace the round-3 files at any time, also
   while round 3 runs. Repoint now, not at the harvest (section 5).
5. Two things should change before the harvest: the TPU file (the round-3 one would hold the 27 L3-rest puzzles
   for a day or more while the kernel waits in Kaggle's queue) and g11 (relaunches about 11:05 UTC: give it the 14
   round-2 near misses instead of 9 more multiplicative puzzles at T 3,600 s).
6. Expected for round 4: about 13 merged on c01-c05 (range 4-25), about 4 more on g11, about 2 per TPU session.
   Most of that rests on rates that round 3 is measuring right now (second passes, multiplicative at 1,200 s).

## 1. Round 2 by cell against scplan section 8

`scripts/r2table.py` (rows in `data/rounds_rows.json`). CPU-h is the kernels' own accounting (4.4-4.6 per puzzle).

| cell | puzzles | predicted gain | gain | hits | CPU-h | per CPU-h | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| mixed, ipt 4.6-5 | 4 | 2-3 | 2 | 1 | 17.9 | 0.111 | as predicted |
| shared, ipt 4.35-5 | 12 | 1-5 | 5 | 3 | 53.3 | 0.094 | top of the range: the shared top cell is as good as the mixed one |
| independent, ipt 3.9-5 | 7 | 0-2 | 5 | 3 | 31.1 | 0.161 | above the range |
| mixed, ipt 3.9-4.35 | 10 | 0-1 | 1 | 1 | 44.5 | 0.022 | as predicted |
| shared, ipt 3.9-4.35 | 12 | 0-1 | 2 | 2 | 53.1 | 0.038 | 1 above the range |
| all | 45 | about 7 (3-12) | 15 | 10 | 200.0 | 0.075 | above the range |

- **The two low cells gave 3**, which is scplan's trigger for "the 4.35 boundary is wrong, requeue the 6 far-start
  puzzles at queue positions 90-95". I do not requeue them: all 3 gains came from close starts (scored_0940 from
  +13%, scored_0274 and 0079 from rule-3 starts +6% and +3%), each 1 instruction with 1 to 3 seeds of 8 below the
  record. The 9 far starts of the cell (c05, starts 54-86% above) gave 0 in 40 CPU-h: on 6 of them 1 to 5 seeds
  stayed 14-42 above the record at the cut, all other seeds landed exactly on the record or 1 above. The 6 puzzles at 90-95 are
  far starts.
- **Independent.** The three hits are the puzzles with 11-18 targets and 4.2-4.6 per target; the other four (10-17 targets) ended on
  the record or 1 above. 7 puzzles: the cell is real but tiny and it is used up (the 4
  near misses get a second pass). What is left of the family: 7 puzzles below 3.9 (32-49 instructions) and 207 at 5
  and more per target, of which 32 are at 5-5.3. fleongg has no row for independent 5-5.3 (their 8 rows at 5-5.3
  are all shared, 0 below, +4 to +8), and 0 in 14 rows for independent at 5.3 and more. So 5-5.3 independent is
  untested. A probe of 6 is in round 4 (section 3, L6).
- **Start rule, rounds 1+2:** rule 1 (7-16% above) 21 in 53 passes, 0.089 per CPU-h; rule 2 (16-25%) 9 in 9, 0.224;
  rule 3 (3-7%) 2 in 19, 0.024; rule 4 (far) 0 in 9. Rule 3 is confounded with the low cell (all 19 are below 4.35).
- Kernel to kernel: c01 +7, c02 +3, c03 +4, c04 +1, c05 0. c05 is the far-start kernel, c04 the low cells.

### Cumulative yield per group, for the kill rule (scplan section 7)

| group (first passes) | puzzles | hits | gain | CPU-h | per CPU-h | rule |
|---|---:|---:|---:|---:|---:|---|
| mixed 4.6-5 | 26 | 8 | 17 | 116.6 | 0.146 | keep; used up, second passes run in round 3 |
| mixed 4.35-4.6 | 12 | 1 | 1 | 54.3 | 0.018 | under 80 CPU-h, no verdict; used up (5 near misses are in round 3) |
| shared 4.35-5 | 12 | 3 | 5 | 53.3 | 0.094 | keep; used up; so the 6 shared puzzles stay in L2 |
| independent 3.9-5 | 7 | 3 | 5 | 31.1 | 0.161 | keep; used up |
| mixed 3.9-4.35 | 21 | 2 | 2 | 93.1 | 0.021 | **drop** (below 0.03 after 80+ CPU-h); nothing of it is queued |
| shared 3.9-4.35 | 12 | 2 | 2 | 53.1 | 0.038 | 0.03-0.05 and under 80 CPU-h; only the 6 far starts are left: not queued |
| far starts, 50%+ above (part of the two rows above) | 9 | 0 | 0 | 40.1 | 0 | never queue a far start while a closer one exists |
| whole profile | 90 | 19 | 32 | 401.6 | 0.080 | round 2 merged 15 (6 or more): continue |

L1 (second passes), L2 (fleongg's puzzles) and L3 (multiplicative) have no harvested pass yet.

## 2. Round-2 puzzles that meet the L1 rule

The rule as written (best at most record+1, spread of the cut values 2 or more) passes 21 round-2 puzzles. Seven of
them are not near misses, and the rule needs two additions that round 1 never exercised:

- **Seeds that never converged are not a spread.** On c05 (far starts) scored_0923, 0693, 0789, 0814, 0794 and 0361
  have 1 to 5 seeds 14-42 above the record and all other seeds within 1 of each other. Cut values more than 10 above
  the best one are now left out before the spread is taken.
- **Fewer than 6 seeds on one value.** scored_0358 (six seeds on the record, two at +2) is a floor puzzle.

That leaves **14** (`r4build.py`, group N), in the order they are queued:

| puzzle | family | ipt | best | cut values (minus the old record) | 2nd start |
|---|---|---:|---:|---|---|
| scored_0291 | mixed | 4.87 | -2 | -2 +0 +1 +3 +4 +6 +8 +10 | the result |
| scored_0726 | shared | 4.66 | -2 | -2 -2 +1 +2 +3 +3 +4 +5 | the result |
| scored_0546 | shared | 4.47 | -2 | -2 -1 +1 +1 +2 +2 +2 +3 | the result |
| scored_0378 | independent | 4.22 | -2 | -1 +0 +0 +1 +1 +2 +2 +3 | the result |
| scored_0898 | independent | 4.24 | -2 | -2 +0 +1 +1 +1 +1 +2 +2 | the result |
| scored_0350 | independent | 4.45 | -1 | -1 -1 +1 +1 +2 +2 +2 +3 | the result |
| scored_0666 | shared | 4.53 | +0 | +2 +3 +3 +3 +5 +6 +6 +7 | own solver +24% |
| scored_0253 | independent | 4.18 | +0 | +0 +2 +2 +2 +3 +3 +4 +4 | own solver +18% |
| scored_0336 | shared | 4.34 | -1 | -1 -1 +0 +2 +2 +3 +3 +4 | the result |
| scored_0274 | shared | 4.00 | -1 | -1 -1 -1 +0 +0 +0 +0 +1 | the result |
| scored_0935 | mixed | 4.94 | +1 | +1 +3 +4 +4 +4 +5 +5 +6 | own solver +24% |
| scored_0062 | shared | 4.86 | +1 | +1 +5 +5 +6 +6 +6 +6 +7 | own solver +17% |
| scored_0739 | shared | 4.53 | +1 | +1 +2 +3 +4 +4 +4 +5 +7 | own solver +23% |
| scored_0588 | shared | 4.46 | +1 | +1 +2 +3 +3 +4 +4 +4 +4 | public lineage |

Starts as in round 3: seeds 1-4 from the round-2 start, seeds 5-8 from the round-2 result where the pass gained,
else from the other lineage; `max_passes` 2. ipt in the table is at the record of today.

Another 17 puzzles of rounds 1 and 2 at 4.35+ per target ended 2 to 4 above the record with a real spread
(scplan's L4, 14 of round 1 plus scored_0673, 0694, 0458). scplan put them at 0.10 per pass. They are the tail of
the T 3,600 s list, one start from the other lineage, `max_passes` 2. No puzzle gets a third pass.

## 3. Round 4 per slot

Files: `queue_r4_{L12,L3,L3ctl,tpu}.json` here, built by

```bash
python3 research/round16/r4plan/scripts/r4build.py --tree "$X/elf" --out research/round16/r4plan --ctl-to-l3
```

(log with every item and every puzzle left out: `data/build.log`). Groups, in file order:

| file (slots, T) | content in order | items |
|---|---|---:|
| `queue_r4_L12.json` (c01, c02; g11 if repointed; 3,600 s; 14 per kernel) | the 28 round-3 items (taken only if round 3 did not reach them); **N** 14 round-2 near misses; **L2** 12 more of fleongg's top-cell puzzles (1 tried, 11 credited; own-solver starts 18-29% above; `fleongg_ok`); **L4** 17 | 71 |
| `queue_r4_L3.json` (c03, c04; 1,200 s; 36 per kernel) | the 86 round-3 L3 and control items (only if not reached); **L3 rest** 10 close starts; **L2m** fleongg's 6 multiplicative puzzles (`fleongg_ok`); **L6b** 7 independent below 3.9; **L3b** 23; **L5** 29 close starts; L3 rest 7 (the control's share); far starts last (L3 rest 10, L5 6); **L7** 60 shared below 3.9 as a fallback | 244 |
| `queue_r4_L3ctl.json` (c05; 3,600 s; 14) | **L6** 6 independent puzzles at 5.00-5.12 per target (probe); N, L2, L4 as in L12 (whatever c01, c02 and g11 did not take); L3 rest, close starts, from the end of that list | 66 |
| `queue_r4_tpu.json` (t01; 1,200 s; 224 workers) | **L7** 155 shared below 3.9 (closest to 3.9 first; a rule-3 start replaced by another lineage at most 35% above where one exists, 9 puzzles); then L2m, L6b, L3b, L5, L3 rest; far starts last | 253 |

What each slot takes if every round-3 kernel finished its list and g11 is repointed (`dry4.py --at harvest
--g11-l12`), with the expected merged gain (per-pass rates: N 0.30, L2 0.20, L4 0.10, L3 rest 0.25, L3b 0.08, L2m
0.10, L5 / L6 / L6b 0.05, L7 0.03; the first four are scplan's, shaded where our pass comes after fleongg's):

| slot | T | takes | expected merged | range |
|---|---:|---|---:|---|
| g11 (about 11:05 UTC) | 3,600 s | N 14 | 4.2 | 1-8 |
| c01 | 3,600 s | L2 12, L4 2 | 2.6 | 0-6 |
| c02 | 3,600 s | L4 14 | 1.4 | 0-4 |
| c03 | 1,200 s | L3 rest 10, L2m 6, L6b 7, L3b 13 | 4.5 | 1-9 |
| c04 | 1,200 s | L3b 10, L5 26 | 2.1 | 0-5 |
| c05 | 3,600 s | L6 probe 6, L4 1, L3 rest 7 (control goes on) | 2.2 | 0-5 |
| c01-c05 | | | 12.8 | 4-25 |
| with g11 | | | 17 | 5-30 |
| t01, per session, whenever it runs | 1,200 s | L7 70 to 114 | 2 | 0-5 |

If g11 is **not** repointed it takes 9 of the L3 rest from `queue.json` at 3,600 s (2.2 expected); then c01 takes
N, c02 L2 + 2 of L4, c05 the probe + 8 of L4, c03 loses 9 of the L3 rest and moves 9 further down its list. About
the same total; the difference is that N starts 2 h 45 min later and 7 of the 17 L4 puzzles do not run.

Why these choices:

- **Supersets.** `build_slowcool` skips a puzzle that is held or passed. A round-3 item with `max_passes` 2 is
  passed after round 3; one that its kernel did not reach comes back as the head of the round-4 list. With 30% of
  every round-3 list unreached (`dry4.py --at harvest --unreached 0.3`) c01 / c02 take 8 round-3 leftovers + N 14 +
  L2 6, c03 26 leftovers + L3 rest 10, c04 L2m, L6b, L3b; c05 the probe, L2 6, L4 2. No slot is idle in any case
  tested.
- **c01-c02: N before L2 before L4**, by expected gain per pass. Nothing better at T 3,600 s exists: the top cell
  has no untried puzzle. L2 leaves out 4 puzzles whose record is younger than 24 h (scored_0045, 0055, 0105, 0708).
- **c03-c04: the fresh pool of the T 1,200 s cells, close starts first.** 13 of the 27 L3-rest puzzles and 6 of L5
  have starts 35-74% above the record; round 2 says such starts waste seeds, so they are queued behind everything
  else of their file. L7 (shared below 3.9) is on the CPU file only as a fallback, taken from the far end of the
  TPU's list.
- **c05: no second control round is needed for its own sake** (round 3 has 23 puzzles at 3,600 s against 63 at
  1,200 s), but nothing with evidence is left for a third T 3,600 s kernel once g11 has N. So it runs the
  independent probe (a gated puzzle costs 1.6 T, so 6 failed probes cost about 10 CPU-h), what is left of L4, and 7
  more L3-rest puzzles at the long cooling. If round 3 says that 1,200 s is enough, those 7 cost about 15 CPU-h
  more than they had to.
- **TPU: its own low-priority group.** A TPU kernel waits 13-59 h in Kaggle's queue and holds its puzzles all that
  time. With the round-3 file it would hold the L3 rest, L3b and L5, which are exactly what c03 / c04 need at the
  harvest. The CPU fleet can run every fresh puzzle better than "shared below 3.9" within one round, so the TPU
  gets that group (155 puzzles with a close start; scplan: 0.02 per pass, fleongg 0 in 18; our shared cell just
  above gave 2 in 12 from close starts) and the better groups only behind it. This breaks scplan's "never queue
  shared below 3.9" on purpose: the TPU hours are free and unused otherwise. It is not on a CPU slot unless
  everything else is held or passed.
- **Kernel text size.** CPU kernels 98-112 KB in every scenario. The TPU kernel with L7: 50 puzzles 135 KB, 70
  puzzles 154 KB, 90 puzzles 172 KB, 114 puzzles 193 KB (shared programs are longer than L3b's). The largest text
  Kaggle has accepted from us is about 116 KB; the 145 KB of the round-3 TPU kernel was never pushed. I suggest
  `per_kernel` 70 for the first slowcool TPU push; if that is accepted, 114 next time.
- **Not queued:** mixed 3.9-4.35 (killed), the 6 shared far starts at queue positions 90-95, any third pass, ipt
  5.3 and more, independent 5-5.3 beyond the probe.

## 4. Dry runs

`scripts/dry4.py` calls `sc.cmd_dryrun` unchanged, with the teammate state moved forward to the launch (the
harvested kernels marked done and their passes counted, teammate exclusion list, one state across the profiles so
the reservation works as in a poll). Full output: `data/dryrun.log`. Slot names in the output are labels.
`scripts/verify.py`: 0 problems in all four files against the teammate store and against the main store (every
start valid and longer than the record, second starts valid, no puzzle twice in a file).

```
dry4.py --at g11                       (g11 with the l12 keys, round 3 still running)
  14 tasks 0291..0588 (14 with two starts); invalid starts 0; T 3600 s on 4 workers; kernel text 107 KB
dry4.py --at g11 --g11 queue           (g11 as configured now: queue.json, skip_first 6)
  9 tasks 0930..0464 [L3 rest]; invalid starts 0; T 3600 s; kernel text 91 KB
dry4.py --at harvest --g11-l12         (all of round 3 done)
  l12   c01: 14 tasks 0969..0384; invalid starts 0; T 3600 s; 103 KB      c02: 14 tasks 0900..0458; 0; 104 KB
  l3    c03: 36 tasks 0930..0874; invalid starts 0; T 1200 s; 102 KB      c04: 36 tasks 0050..0029; 0; 112 KB
  l3ctl c05: 14 tasks 0672..0696; invalid starts 0; T 3600 s; 100 KB
  tpu   t01: 114 tasks 0070..0639; invalid starts 0; T 1200 s on 224 workers; 193 KB
dry4.py --at harvest --unreached 0.3   (g11 not repointed, 30% of every round-3 list not started)
  l12   c01: 14 tasks (10 with two starts); 0; 106 KB     c02: 14 tasks (8 with two starts); 0; 108 KB
  l3    c03: 36 tasks; 0; 111 KB     c04: 36 tasks; 0; 98 KB     l3ctl c05: 14 tasks; 0; 104 KB
dry4.py --at harvest --g11-l12 --tpu-first --per 70   (the TPU kernel launched first and holds 70 of L7)
  tpu 70 tasks; 0; 154 KB; the five CPU kernels exactly as in the second case
dry4.py --at tpu-now --per 50 / 70 / 90 / (114):  135 / 154 / 172 / 193 KB, invalid starts 0
```

The plain `sc.py dryrun --queue F --profile P` with `FLEET_STATE` on the teammate state also gives invalid starts
0 for all four files (end of `data/dryrun.log`), but it cannot show the round-4 picks: it reuses the slot names
c01.. and so releases the puzzles the real c01.. hold.

## 5. Steps

**Main session**
1. Copy the four `queue_r4_*.json` to `kaggle/slowcool/` and commit. Keep the `queue_r3_*.json` files: they are
   the record of what round 3 ran, and the reference profiles of running kernels name them.
2. Repointing is cleaner than overwriting: the live profiles are in `fleet_config.teammate.json`, each names its
   file in `slowcool.queue_file`, a config edit is needed anyway for g11 and the TPU, and the file names stay
   true. Update the reference copies `kaggle/slowcool/profile_tasks_slowcool_{l12,l3,l3ctl,tpu,gpu}.json` the same
   way (queue file names; gpu: the l12 `slowcool` and `engines` objects; tpu `per_kernel` 70).
3. Send the teammate the commit and the snippet below. **It should be in before 11:00 UTC** (g11 relaunches at its
   harvest, about 11:05) and as early as possible for the TPU (t01 v5 can start any hour; the slowcool TPU kernel
   is pushed at its harvest with whatever file the profile names then).

**Teammate** (from `elf/` on the teammate branch, after checking out the four files from the main commit):

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F)); pr = c['profiles']
for n, f in (('l12', 'L12'), ('l3', 'L3'), ('l3ctl', 'L3ctl'), ('tpu', 'tpu')):
    sc = pr['tasks_slowcool_' + n]['slowcool']
    assert sc['queue_file'] == 'kaggle/slowcool/queue_r3_%s.json' % f, sc
    sc['queue_file'] = 'kaggle/slowcool/queue_r4_%s.json' % f
assert pr['tasks_slowcool_tpu']['slowcool']['per_kernel'] == 114
pr['tasks_slowcool_tpu']['slowcool']['per_kernel'] = 70          # kernel text about 154 KB instead of 193 KB
g = pr['tasks_slowcool_gpu']
assert g['slowcool']['queue_file'] == 'kaggle/slowcool/queue.json' and g['slowcool'].get('skip_first') == 6, g['slowcool']
g['slowcool'] = dict(pr['tasks_slowcool_l12']['slowcool'])       # queue_r4_L12.json, 14 per kernel, no skip_first
g['engines'] = json.loads(json.dumps(pr['tasks_slowcool_l12']['engines']))   # pass rules, T fixed at 3,600 s
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print({n: pr[n]['slowcool'] for n in pr if n.startswith('tasks_slowcool_')})
EOF
for p in "tasks_slowcool_gpu 1" "tasks_slowcool_tpu 1"; do set -- $p
  FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json \
    python3 kaggle/slowcool/sc.py dryrun --profile $1 --slots $2; done
```

Expected (the snippet was run on a copy of the teammate config of `a4dad05`: asserts pass, file format kept):
gpu `14 tasks scored_0291,scored_0726,...; (14 with two starts); invalid starts 0; T 3600 s; about 107 KB`; tpu `70 tasks scored_0070,...; invalid starts 0; T 1200 s on 224 workers; about 154 KB` (before t01 v5 is
harvested the real slot is busy; the dry run only shows the list). The edit is safe while round 3 runs: running
kernels carry their tasks in their text, and the round-4 files skip everything they hold. At the round-3 harvest
no further step is needed; the fleet log should show c01 / c02 `14 tasks`, c03 / c04 `36 tasks`, c05 `14 tasks`.
If the gpu part is not wanted, leave the `g` lines out: g11 then takes 9 L3-rest puzzles from `queue.json`.
Rollback: the four `queue_file` values back to `queue_r3_*`, tpu `per_kernel` 114, gpu `slowcool` back to
`{"queue_file": "kaggle/slowcool/queue.json", ..., "per_kernel": 9, "skip_first": 6}` and its engine without the
three pass-rule keys and with `cool_s_max` 3750, `cool_s_min` 2400.

## 6. At the round-3 harvest: the rule for round 5

Round 4 launches from the files above in the same poll that harvests round 3, so nothing in round 4 can react to
round 3. Round 5 (about 01:00 UTC 20 Dec) can. After the harvest is pushed:

```bash
X2=$(mktemp -d -p <scratch>); git fetch origin claude/teammate-fleet
git archive FETCH_HEAD -- elf/store/best.json elf/store/kaggle_state_teammate.json elf/kaggle/slowcool/exclude.json \
  ':(glob)elf/store/kaggle_out*/*/stats.json' | tar -x -C "$X2"
python3 -I research/round16/r4plan/scripts/r3eval.py "$X2/elf"          # groups, T control, start test, verdicts
python3 research/round16/r4plan/scripts/r4build.py --tree "$X2/elf" --out <dir> --prefix queue_r5 \
  --prev kaggle/slowcool/queue_r4 [--no-second-pass] [--starts first|second] [--no-far]
python3 research/round16/r4plan/scripts/verify.py "$X2/elf/store/best.json" <dir>/queue_r5_*.json
python3 research/round16/r4plan/scripts/dry4.py --tree "$X2/elf" --dir <dir> --prefix queue_r5 --at harvest
```

`r4build.py` with `--prev` keeps every round-4 item that is held or not passed, and adds second passes for every
puzzle with exactly one harvested pass that meets the near-miss rule of section 2: below 3.9 per target into the
T 1,200 s file (ahead of the carried items) and the TPU file, the others into the L12 file; L2 puzzles whose record
has become older than 24 h come back. It was rehearsed only on today's data (same lists come out), so read its
printed lists before using them. `dry4.py --at harvest` simulates the round-4 kernels as they are named in the
state file at that time; it knows the round-3 queue files for the order of unreached puzzles, so use
`--unreached 0` for round 5.

Decisions, in this order (`r3eval.py` prints the numbers and the verdict lines):

1. **Whole profile:** round 3 merged 6 or more: continue. 5 or fewer: round 5 only on groups above 0.05; two such
   rounds in a row: back to "tasks" (scplan section 7).
2. **L1, second passes (19 puzzles on c01 / c02, about 85 CPU-h):**
   - 0.05 per CPU-h or more (about 5+ merged at the kernel's own CPU-h): second passes stay. Round 5's L12 list is the builder's default.
   - 0.03-0.05 (about 3-4 merged): keep N only for puzzles whose first pass gained or tied; drop L4 (delete the L4 items
     from the round-5 file).
   - below 0.03 (2 or fewer): `--no-second-pass`. The unfinished N and L4 items of round 4 then leave the list;
     c01 / c02 have only L2 left and should move to the l3 profile for round 5.
   - A third pass stays forbidden unless L1 gives 0.10 or more **and** at least 3 of the 9 puzzles that gained in
     round 1 gained again; then only those puzzles get one (new `max_passes` 3, by hand).
3. **Start test (L1 items have two starts):** if one start index has a mean best cut value lower by 1.5 or more
   over 10+ puzzles, or wins 3 gains to 0, build round 5 with `--starts first` or `--starts second`. Otherwise
   keep both.
4. **L3, T control** (scplan 5.1): compare c03 / c04 (1,200 s) with c05 + g11 (3,600 s) on share at or below the
   record and mean best. Short cooling worse by 1 or more on the mean, or the long one hitting at more than twice
   the rate per puzzle (with 2+ hits): l3 profile to `cool_s_min` = `cool_s_max` = 2400 and `per_kernel` 20.
   Otherwise keep 1,200 s, and c05 goes to the l3 profile too (the control has done its job).
5. **L3 yield:** the two T groups each on their own CPU-h. Below 0.03 after 80+ CPU-h at 1,200 s and no better at
   3,600 s: multiplicative is dropped, including L3b and the L3 near misses; the l3 slots then have only L5, L6b
   and L7, none with evidence: one round of them at most, then "tasks". 0.05 or more: the builder's default (L3
   near misses first, then the fresh rest).
6. **Far starts:** `r3eval.py` splits L3 by start (35% above the record). 0 hits in 10+ far-start puzzles while
   close starts hit: `--no-far`.
7. **L2** (9 puzzles, about 35 CPU-h): too little for the kill rule; with round 4's 12 it will have about 80.
   0 in the 9: put the remaining L2 behind L4 in the round-5 list.
8. **Capacity:** if a T 3,600 s kernel finished all 14 puzzles more than 1 h before its budget (`wall-h` in
   `r3eval.py` well below 10.9), raise `per_kernel` of l12 / l3ctl to 18 (text about 115 KB with single starts,
   check with the dry run). If the l3 kernels left more than 8 of 36 not started, lower theirs to 30: fewer
   puzzles held idle.
9. **g11** (9 L3 puzzles at 3,600 s, harvested about 11:05): it feeds rule 4. Its near misses enter round 5 by the
   builder.
10. **Round 4's probes are read at the round-4 harvest:** L6 (independent 5-5.3): any puzzle with a seed at or
    below the record opens the other 26 non-excluded puzzles of the cell (`--n-probe 32`); all six gated: the cell
    is closed. L7 on the TPU: 2 or fewer merged in a session of 70+: keep it TPU-only; 5 or more: move its head to
    the l3 slots.

## 7. Limits

- Every rate in section 3 except the first-pass top-cell rate is an estimate without a harvested pass behind it.
  Round 3 measures three of them (second passes, L2, multiplicative at two coolings) and its result will be known
  10 minutes after round 4 has started from these files.
- The independent probe and L7 are bets on cells next to cells that worked. scplan's table has both at about 0.
- The start of an L4 puzzle is one program of the other lineage (as scplan planned L4); the round-3 start test
  will say whether that is better than the first pass's start.
- `dry4.py` simulates the harvest; the real picks depend on which puzzles round 3 reaches and on the exclusion
  list refreshed at the launch (a puzzle newly credited to fleongg drops out unless it is an L2 / L2m item).
- The TPU text limit is unknown. A refused push shows as `push_failed` and costs no queue time; then lower
  `per_kernel`.

## 8. Files

- `queue_r4_L12.json`, `queue_r4_L3.json`, `queue_r4_L3ctl.json`, `queue_r4_tpu.json` - the round-4 queue files.
- `scripts/r2table.py` - rounds 1 and 2 per puzzle and per cell -> `data/rounds_rows.json`.
- `scripts/pool4.py` - pool by cell and status at the round-3 launch -> `data/pool4.json`.
- `scripts/r4build.py` - the builder (also for round 5, with `--prev`); log of the round-4 build `data/build.log`.
- `scripts/verify.py` - start and format check of queue files.
- `scripts/dry4.py` - `sc.py dryrun` at a simulated launch; `data/dryrun.log`.
- `scripts/r3eval.py` - round-3 harvest by group with the verdicts of section 6.
