# Round 16 - r7twin: 16 seeds per repeat pass (profile tasks_slowcool_rep16)

Written 20 Dec 23:30 UTC. Nothing committed, pushed, submitted or sent to Kaggle. Inputs: our store/best.json
(124,125, the same as the teammate's), and a `git archive` extract of origin/claude/teammate-fleet at a5aec65
(state, fleet config, exclude.json, 118 kernel outputs) for the held set and the pass counts.

## 0. In short

1. Design A. No fleet code change. Two new files under kaggle/slowcool/: a profile `tasks_slowcool_rep16` (the l3ctl
   profile with `seeds` 16 and `per_kernel` 5) and its queue file `queue_r7_rep16.json` (the 11 repeat items of
   round 7: R, R2, the 5 carried repeats, E).
2. The runner already does what 16 seeds need: 16 different engine seeds, 8 from each start, the gate after the
   first 4 seeds, the best 2 of 16 resumed. Checked in the code (section 2) and in two local runs (section 5).
3. One change to the brief. Copied as they are, the repeat items give the rep16 slots nothing: from 07:30 every one
   of them is held (g11 from 00:00, c05 v19 now) and is dead once that 8-seed pass is harvested (dry run, section 4).
   So the file raises `max_passes` by 1 for R, R2 and carried: each gets one 16-seed pass as soon as its round-7
   8-seed pass is harvested. E (0708) keeps `max_passes` 2 (rule 2).
4. Dry run in the 21 Dec launch order: c02 takes the 5 carried at about 08:50 (after c05 v19's harvest), c03 the
   5 R / R2 at about 11:00 (after g11's harvest). 5 tasks each, invalid starts 0, T 3600 s on 4 workers, 90-91 KB.
   c04 and c05 get nothing: only 11 repeat items exist, so this fills 2 of the 4 idle kernels, not 4.
5. Smoke test (T 150 s, 4 workers, 0.4 CPU-h): 16 distinct seeds, 8 per start, gate passed and continued with 12
   seeds on 0949; gate tripped after 4 seeds on 0708 (+8). 22 engine programs and 1 improved.csv row replayed with
   common.check: 0 invalid.
6. Tasks per kernel: 5 (39,600 s x 4 workers / 27,360 s per task = 5.79; planned 5 puzzles in 10.29 h of 10.80 h).
7. Teammate: add the two files, merge the profile, set `slot_profiles` of elf-c02 and elf-c03 to
   `tasks_slowcool_rep16` (section 7).

## 1. The design and why

The held set (queues.py:357-366, used at 393-399) keeps a puzzle in one slowcool kernel at a time, whatever the
profile. `max_passes` counts the harvested passes of every kernel (queues.py:333-354), whatever profile ran them.

Where the 11 repeat items are on 21 Dec:

| items | round-7 pass (8 seeds) | free again |
|---|---|---|
| R 0872, R2 0079 0940 0259 0949 | g11, launched 00:00 | g11 harvest, about 11:00 |
| carried 0336 0193 0588 0078 0093 | c05 v19, running now, head of its queue | c05 harvest, about 08:50 |
| E 0708 | c01 at its 07:30 relaunch (l12) | about 18:30 |

- A literal copy (same `max_passes` as round 7): 0 tasks at every relaunch from 07:30 on (dry.log, last block).
  This is what "A cannot work" would look like, so I changed one field.
- Design A as built (`max_passes` + 1 for R, R2, carried): each repeat gets one 16-seed pass right after its
  8-seed pass is harvested. The rep16 slot that is free at that poll takes it. A slot without work stays free
  (fleet.py launch_tasks returns False, nothing is pushed) and asks again at the next poll.
- Under the round-7 rules the twin pass is allowed. Each of these 10 items gained on its previous pass. After the
  round-7 pass the twin is either a repeat after a gain (rule 1) or the first pass without a gain since a gain (the K
  standing: allowed, not measured). It is never a pass after two passes in a row without a gain (rule 2).
- 0708 (E) is different: its round-7 pass would be its second without a gain, so a third pass would break rule 2.
  It keeps `max_passes` 2. Whichever slot gets there first runs the second pass (c01 on l12 in the dry run).
- Design B (a twin flag that lets a held repeat run in a second kernel) would start the same 10 passes earlier:
  about 07:30 instead of 08:50 for one kernel, about 08:50 instead of 11:00 for the other. Same items, same count.
  It needs a held-set exception in queues.py and care with pass counting. Not worth a fleet code change for 1-2 h.
- B would not need a seed offset. r7plan NOTES section 5 says seeds are 1-8 in every kernel. They are not: every
  launch draws a random kernel seed (fleet.py:299, passed at fleet.py:212) and the runner draws each puzzle's first
  seed from it (runner.py:1113, 1121). The last passes of these puzzles ran seeds like 779700679-779700681.

Why 16 seeds and keep 2 is sensible: of the 45 kernel gains in the harvested slowcool passes, 33 were already there
at the cut (one seed alone found it) and 12 came only from the B phase. Most gains are per-seed events, so twice the
seeds is about twice the chances. The B phase resumes the best 2 of 16 instead of 2 of 8.

Expected: at the brief's 0.06-0.10 per CPU-h, the two kernels (about 78 CPU-h planned) give about 5 to 8.

## 2. What I checked in the runner (all files identical on both branches: same git blobs)

| what | where | 16 seeds |
|---|---|---|
| seed count | runner.py:1103 | `self.seeds = int(e['seeds'])` = 16 |
| distinct engine seeds | runner.py:1121, 1126 | s0 random per puzzle, seeds s0 .. s0+15 |
| per-seed files | runner.py:1240-1243 | checkpoint `<k>_<seed>.ck`, `j<seed>.txt`, `a<seed>.out`: no clash |
| engine side | gcg.cpp:106, 122, 127 | seed read as u64; RNG seeded with seed x 7919 + 13; checkpoint per seed |
| starts | runner.py:1232-1236 | seed j starts from starts[j * 2 // 16]: seeds 0-7 start 0, 8-15 start 1 |
| starts reach the task | queues.py:412 | `starts` copied from the queue item |
| gate kept | runner.py:1109 | seeds_first 4 < 16, gate_above 4 set: gate stays on |
| gate | runner.py:1295, 1312-1321 | opens with 4 seeds (all from start 0, as with 8 seeds); gated at +4, else the other 12 go to `aq`, ahead of new puzzles |
| after all seeds | runner.py:1326-1331 | rank 16 at the cut, resume the best 2 within +2 (resume_above); B skipped only if all 16 agree |
| reheat | profile | off (reheat_lo 1 > reheat_hi 0); its seed s0 + 7919 cannot clash anyway |
| task size | queues.py:404 | secs = (16 x 0.4 + 2 x 0.6) x 3600 = 27,360 s |
| cooling fit | runner.py:1051 sc_plan, 1074 sc_fit, 1434 | T fixed at 3600 s (cool_s_min = cool_s_max, as l3ctl); plan 5 puzzles 10.29 h, 6 puzzles 12.14 h, of 10.80 h |
| open check | runner.py:1291 | a puzzle opens with 1.4 T + 140 s left. With 5 tasks the last opens at 7.2 h with 13,250 s left: never binds |
| harvest | fleet.py harvest_tasks | reads improved.csv and stats.json; no seed count anywhere in fleet.py |

For comparison, 8 seeds: 15,840 s per task, plan 9 puzzles in 10.70 h (l12 runs 11 and l3ctl 14 because gates and
agreeing seeds save time; repeats rarely gate, so rep16 stays at the plain fit).

Backward compatibility: no code changed. A kernel text is the profile config plus runner.py verbatim, and runner.py,
queues.py, fleet.py and sc.py have the same blobs here and on the teammate branch (runner.py 3701f1f, queues.py
79ba304, fleet.py 4aa547e, sc.py ae173a4). Every existing profile's kernel text is unchanged.

## 3. The files

`kaggle/slowcool/profile_tasks_slowcool_rep16.json` (blob ff15bc9): profile_tasks_slowcool_l3ctl.json with

| field | l3ctl | rep16 |
|---|---|---|
| profile name | tasks_slowcool_l3ctl | tasks_slowcool_rep16 |
| slowcool.queue_file | kaggle/slowcool/queue_r6_L3ctl.json | kaggle/slowcool/queue_r7_rep16.json |
| slowcool.per_kernel | 14 | 5 |
| engines[0].seeds | 8 | 16 |

Everything else as l3ctl: budget 39,600 s, 4 workers, T 3600 s, cut 0.4, keep 2, seeds_first 4, gate_above 4,
resume_above 2, reheat off, end_margin 300 s.

`kaggle/slowcool/queue_r7_rep16.json` (blob b35d0c2; built by `scripts/build_rep16.py` from
research/round16/r7plan/queue_r7_L12.json, identical to kaggle/slowcool/queue_r7_L12.json). Items in the round-7
order, every field copied, plus a `rep16` note:

| k | group | record | starts | max_passes r7 -> rep16 |
|---|---|---:|---|---|
| 0872 | R | 96 | 105, 96 | 3 -> 4 |
| 0079 | R2 | 127 | 132, 127 | 2 -> 3 |
| 0940 | R2 | 111 | 127, 111 | 2 -> 3 |
| 0259 | R2 | 97 | 109, 97 | 2 -> 3 |
| 0949 | R2 | 77 | 86, 77 | 2 -> 3 |
| 0336 | carried A | 136 | 154, 136 | 4 -> 5 |
| 0193 | carried A | 111 | 131, 111 | 4 -> 5 |
| 0588 | carried D | 122 | 143, 122 | 3 -> 4 |
| 0078 | carried R | 96 | 109, 96 | 3 -> 4 |
| 0093 | carried R | 95 | 106, 95 | 2 -> 3 |
| 0708 | E (fleongg_ok) | 136 | 171, 175 | 2 -> 2 |

`verify.py store/best.json kaggle/slowcool/queue_r7_rep16.json`: 11 items, 0 problems (also 0 against the
teammate's store).

## 4. Dry runs (dry.log)

How the teammate dry-runs a profile: `kaggle/slowcool/sc.py dryrun` with FLEET_CONFIG / FLEET_STATE set
(kaggle/requests/slowcool_accel.md 4.4). It builds the tasks with the fleet's own queues.build_tasks, writes the
kernel text to the git-ignored kaggle/build/slowcool_dryrun/ and calls no Kaggle API. Run here with the extract's
config and state and our store:

```
profile from profile_tasks_slowcool_rep16.json (not in fleet_config.teammate.json yet)
elf-c01: 5 tasks scored_0872,scored_0079,scored_0940,scored_0259,scored_0949; starts +9/4/14/12/12% (5 with two starts); invalid starts 0; T 3600 s (x2.40) on 4 workers; kernel text 90 KB
elf-c02: 1 tasks scored_0708; starts +26% (1 with two starts); invalid starts 0; T 3600 s (x2.40) on 4 workers; kernel text 87 KB
```

This is the view before 00:00: g11 does not hold R / R2 yet, so they show as eligible. That is why rep16 must not
go on any slot that can launch before g11 (section 7). The local pass counts here come from our store/kaggle_out
only (28 outputs, not the teammate's 118), so the plain command is only right for the teammate. The timeline below
uses the extract's outputs.

`scripts/drytwin.py --tree X/elf` (dry7.py's method; rep16 on c02, c03, c04, c05; every free rep16 slot asks at
every step):

```
00:00 g11    11 tasks 0872,0079,0940,0259,0949,0861,0350,0838,0644,0672,0238; invalid starts 0; T 3600 s; 99 KB  (= the teammate's own g11 dryrun)
07:30 c01    2 tasks 0629,0708 (l12, queue_r7_L12); invalid starts 0; 89 KB
07:30 c02    rep16: no tasks
08:50 c02    rep16: 5 tasks 0336,0193,0588,0078,0093; starts +13/18/17/14/12% (5 with two starts); invalid starts 0; T 3600 s (x2.40) on 4 workers; kernel text 91 KB
08:50 c04, c05  rep16: no tasks
09:50 c03    rep16: no tasks
11:00 c03    rep16: 5 tasks 0872,0079,0940,0259,0949; starts +9/4/14/12/12% (5 with two starts); invalid starts 0; T 3600 s (x2.40) on 4 workers; kernel text 90 KB
18:30        rep16: no tasks (0708 passed on c01: max_passes 2)
```

With the items copied unchanged (round-7 max_passes): no tasks at any step.

The decoded kernel text of the 08:50 c02 kernel: seeds 16, keep 2, seeds_first 4, gate_above 4, resume_above 2,
cut 0.4, T 3600 / 3600, budget 39,600 s, 4 workers; 5 tasks with secs 27,360 and two starts each; runner.py
embedded byte for byte.

## 5. Smoke test (smoke.log)

`sc.py localtest --profile tasks_slowcool_rep16 --queue kaggle/slowcool/queue_r7_rep16.json --cool 150 --workers 4
--budget 1100`, the real runner path (runner.py run_slowcool, engine built by slowcool_build.sh, x86-64-v4).
T is 150 s, not 20-60 s: the cut fires on the engine's checkpoint, saved every 60 s of cooling, so below about
150 s no seed is ever cut. At 150 s each A seed runs 60 s to a real cut at 40%. Checked with `scripts/smokecheck.py`
(reads stats.json and replays every program in the engine's .out files and improved.csv with common.check).

Run 1, scored_0949, `--base start` (kernel record = the first start, 86; second start = the record 77):
- 16 A runs, 16 distinct seeds 144272510-144272525, all stopped at the cut (60 s).
- Seeds 0-7 from start 0 (86), seeds 8-15 from start 1 (77): 8 and 8.
- Gate after 4 seeds: best 78 against 86 -> continue with 12 more seeds.
- At the cut: 13 x 78, 79, 81, 81. Kept the best 2 (seeds 0 and 1), B: 78, 78. State done.
- 18 engine programs replayed: 0 invalid. improved.csv 1 row (78, valid). 78 is above the store record 77, as
  expected at T 150 s. 6.2 min wall, 1,141 engine CPU-s.

Run 2, scored_0708, `--base store` (record 136, starts 171 and 175):
- Gate after 4 seeds, all from start 0: at the cut 144, 145, 151, 152, best +8 -> gated. The other 12 seeds never
  started. State gated, listed in `done` (a complete pass, as the fleet counts it).
- 4 programs replayed: 0 invalid. 1.6 min wall, 240 engine CPU-s.

Total local compute under 0.5 CPU-h. Both runs use cfg seed 1, so their first seeds match; on Kaggle each launch
draws its own.

## 6. Tasks per kernel

5. From the queues.py formula: (16 x 0.4 + 2 x 0.6) x 3600 = 27,360 s per task; 39,600 s x 4 = 158,400 s; 5.79.
The runner's own plan agrees: 5 puzzles in 10.29 h of 10.80 h, 6 would need 12.14 h. A 6th puzzle would end
partial, and a partial pass counts as a pass (queues.py:349). About 39 CPU-h per kernel if nothing gates.

## 7. What the teammate applies

1. Two new files, from the main-branch commit the operator names:
   `elf/kaggle/slowcool/profile_tasks_slowcool_rep16.json` (blob ff15bc9b9dea45f141a2a9be6d07da649223c793) and
   `elf/kaggle/slowcool/queue_r7_rep16.json` (blob b35d0c2d9d18333027134a59ee5d3e40dc9ec4e7).
2. Config, from elf/:

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F))
c['profiles'].update(json.load(open('kaggle/slowcool/profile_tasks_slowcool_rep16.json')))
sp = c['slot_profiles']
assert sp['elf-c02'] == 'tasks_slowcool_l12' and sp['elf-c03'] == 'tasks_slowcool_l3', sp
sp.update({'elf-c02': 'tasks_slowcool_rep16', 'elf-c03': 'tasks_slowcool_rep16'})
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print(json.dumps(sp, indent=1))
EOF
```

   What it changes: adds `profiles.tasks_slowcool_rep16`; `slot_profiles` elf-c02 and elf-c03 ->
   `tasks_slowcool_rep16`. Nothing else. It takes effect at their next relaunch (c02 about 07:30, c03 about 09:50).
   No other profile, queue file or slot changes. c01 stays on l12 (it takes 0629 and 0708 at 07:30), c04 and c05
   stay as they are.
3. Timing: apply any time before 07:30. Never put rep16 on g11, t01 or any slot that could launch before g11's
   00:00 launch: until g11 holds them, the 5 R / R2 items are eligible in rep16 too. No CPU slot relaunches before
   07:30, so applying tonight is safe.
4. Check after 00:00 (g11 running) and before c05 v19's harvest:
   `FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json python3
   kaggle/slowcool/sc.py dryrun --profile tasks_slowcool_rep16 --slots 1` should print
   `1 tasks scored_0708 ... kernel text 87 KB` (or `no tasks (queue exhausted)` once c01 holds 0708). After c05
   v19's harvest: `5 tasks scored_0336,scored_0193,scored_0588,scored_0078,scored_0093; ... invalid starts 0;
   T 3600 s (x2.40) on 4 workers; kernel text 91 KB`.
5. At launch the fleet log says `launched elf-c02 v<N> [tasks_slowcool_rep16]: 5 tasks on 5 puzzles ...`; the
   kernel log `[SC] 5 puzzles, 4 workers, cooling T = 3600 s (2.40 x 25 desktop-min), cut at 40%, keep 2 of 16
   seeds; planned 5 puzzles in 10.29 h ...` and `[SC] pass rules: gate after 4 seeds at 4 or more above the
   record; resume seeds at most 2 above`. A rep16 slot with nothing eligible launches nothing and logs nothing; it
   tries again at every poll.
6. Rollback: `slot_profiles` elf-c02 -> `tasks_slowcool_l12`, elf-c03 -> `tasks_slowcool_l3`. Running kernels keep
   their profile to the end.

If c03 is wanted for something else, c02 alone still works: it takes the carried at 08:50, and the R / R2 twins
wait for the next free rep16 slot (c02 again, about 19:30).

## 8. Notes for the main session

- `build_rep16.py` adds 1 to max_passes because each R, R2 and carried item's round-7 pass is already committed to
  another kernel. Do not rerun it as is on a later queue file: for uncommitted items it would allow two passes.
- If a twin's round-7 pass gains, the twin still runs from the old starts (second start = the old record, now 1 or
  more above). The rep16 slot takes it at the same poll as the harvest, so a rebuild cannot refresh it in time.
- Later rebuilds and evaluations: a 16-seed pass is one pass (stats.json `slowcool.seeds` = 16). The "live" test
  `max(Counter(a).values()) < 6` (r7build.py:154, r3eval.py:53) was written for 8 seeds; scale it with the seed
  count before it reads a rep16 pass. Rates per CPU-h stay right (they use `spent_s`).
- c04 and c05 still have no rule-backed work. Twins of the 7 K items at 16 seeds would fill one more rep16 kernel,
  but K has no measurement beyond 0 in 2. Not built.

## 9. Files

- `kaggle/slowcool/profile_tasks_slowcool_rep16.json`, `kaggle/slowcool/queue_r7_rep16.json` - the two new fleet
  files.
- `scripts/build_rep16.py` - builds the queue file from the round-7 L12 file.
- `scripts/drytwin.py` - the timeline dry run (`--queue F` for another rep16 file).
- `scripts/smokecheck.py` - the smoke-test checker.
- `dry.log`, `smoke.log` - outputs of the runs above.
- Untouched: runner.py, queues.py, fleet.py, sc.py, every queue_r6 / queue_r7 file, every existing profile,
  PROGRESS.md.
