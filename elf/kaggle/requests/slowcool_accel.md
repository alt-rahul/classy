# slowcool on the GPU slot, round 3 on the CPU slots, and the TPU slot (request for the teammate operator)

Round 16 gives fleongg's slow-cooling annealer ("slowcool") more capacity and a new plan for round 3
(research/round16/sccap/NOTES.md, research/round16/scplan/NOTES.md section 5). This request says what the operator
changes in `elf/kaggle/fleet_config.teammate.json` on the teammate branch. Everything else is code and files that
come from the main branch.

| step | what | when | status |
|---|---|---|---|
| 1a | files of the first shipment (main commit da821ef) | 18 Dec | applied (teammate 15921dd) |
| 2 | GPU: slot `elf-g11` -> profile `tasks_slowcool_gpu` (11 h); slot `elf-g12` removed | before 19 Dec 00:00 UTC | applied (15921dd) |
| 3 | CPU profile `tasks_slowcool`: reheat off | with step 2 | applied (15921dd) |
| 1b | files of the second shipment: code and profiles for round 3 and the TPU | as soon as it arrives, before 02:30 UTC 19 Dec | |
| 4 | round 3 on c01-c05: three new slot profiles, each with its own queue file (4.2) | with step 1b | |
| 5 | TPU: the held `elf-t` entry -> profile `tasks_slowcool_tpu` (65 min), back into `accel_slots` | with step 1b | |
| 1c | the four round-3 queue files (built by the main session after the round-2 harvest, 4.3) | about 03:00 UTC 19 Dec | |

Steps 1b, 4 and 5 can be done in one go as soon as the second shipment is pushed. Until the queue files of step 1c
are checked out, a slot whose profile reads one of them finds no tasks and stays idle (no push, no quota, no log
line); the first poll after step 1c launches it. **Step 4 must be in before the round-2 kernels are harvested**
(they end about 02:45-02:50 UTC): a harvested slot relaunches in the same poll with its slot profile, and on
`tasks_slowcool` it would take 9 more puzzles of `queue.json` for 11 h. If step 4 cannot be in by then, create
`kaggle/STOP_LAUNCH` before 02:40 (harvests go on, nothing is launched, accelerator slots included) and delete it
after steps 4, 5 and 1c.

Code changes of the first shipment (on by default since da821ef):
- **No B phase when all 8 seeds agree at the cut.** In round 1, 6 of 45 puzzles had all 8 seeds at one length at
  the cut and their B runs changed nothing (3.6% of the CPU). The puzzle is then done at the cut. Log:
  `[SC] <puzzle> at 40%: seeds [...] -> kept [] (all seeds agree: no B phase)`. Off: `"skip_b_agree": false` in the
  profile's engine object.
- `slowcool_build.sh` tries `clang++` (same flags) when `g++` is missing or fails to compile (the TPU image has a g++
  14.2 that has never built this engine). On the CPU kernels nothing changes: same command, same binary, same log.
  The kernel log now names the compiler: `[SC] engine built by g++ (...) 13.3.0, -march=x86-64-v3`.
- A puzzle held by any pushed, queued or running slowcool kernel is never given to a second kernel, whatever the
  profile and whatever queue file it was taken from.
- New options in a profile's `"slowcool"` object, all off unless set: `skip_first` (pass over the first N eligible
  queue items), `repeat` (allow up to N harvested passes per puzzle).

Code changes of the second shipment (all off unless a profile or a queue item sets them; `tasks_slowcool` and
`tasks_slowcool_gpu` run exactly as before):
- **Pass rules** (scplan NOTES section 4), keys of the profile's engine object: `seeds_first` 4 opens a puzzle with 4
  seeds; `gate_above` 4: if the best of them at the cut is 4 or more above the record, the puzzle is done ("gated",
  listed in stats.json `done` and `gated`, never `partial`), else the other 4 seeds start before any new puzzle;
  `resume_above` 2: only seeds at most 2 above the record at the cut are resumed (at most `keep` 2; none: done).
  With a gate a puzzle is opened only if 1.4 T plus two finishes fit before the end.
- **Per-seed starts:** a queue item (and its task) may carry `starts` [a, b]; seed j starts from
  `starts[j * len(starts) // 8]` (seeds 1-4 from a, 5-8 from b). The kernel log adds `[start 0]` / `[start 1]` to
  each cut line; stats.json has `starts` (lengths) and `a_start` (start index per seed).
- **Per-item queue fields** of the round-3 files: `max_passes` (eligible until that many passes were harvested:
  2 for the second passes of round-1 and round-2 puzzles) and `fleongg_ok` (only the `manual` list of
  `exclude.json` applies: fleongg's puzzles that the plan queues on purpose).
- `sc.py round3` builds the round-3 queue files (main session); `sc.py dryrun --queue F` and
  `sc.py localtest --profile P --queue F` test a profile against any queue file.

## 1. Files (from the main branch)

### 1a. First shipment (da821ef): applied 18 Dec

Taken by the teammate in 15921dd (runner.py, queues.py, sc.py, slowcool_build.sh, profile_tasks_slowcool.json,
profile_tasks_slowcool_gpu.json, profile_tasks_slowcool_tpu.json, this file).

### 1b. Second shipment: code and profiles for round 3 and the TPU

Wait for the main session's message naming the commit of the second shipment. Then, on the teammate branch, from the
repository root:

```bash
git fetch origin claude/focused-maxwell-je3f5i
# your copies must still be those of the first shipment (da821ef):
git rev-parse HEAD:elf/kaggle/runner.py HEAD:elf/kaggle/queues.py HEAD:elf/kaggle/slowcool/sc.py \
  HEAD:elf/kaggle/engines/slowcool/slowcool_build.sh HEAD:elf/kaggle/slowcool/profile_tasks_slowcool.json
git diff HEAD origin/claude/focused-maxwell-je3f5i --stat -- elf/kaggle/fleet.py elf/kaggle/kapi.py \
  elf/kaggle/engines/slowcool/ elf/kaggle/slowcool/profile_tasks_slowcool.json \
  elf/kaggle/slowcool/profile_tasks_slowcool_gpu.json
git checkout origin/claude/focused-maxwell-je3f5i -- \
  elf/kaggle/runner.py elf/kaggle/queues.py elf/kaggle/slowcool/sc.py \
  elf/kaggle/slowcool/profile_tasks_slowcool_l12.json elf/kaggle/slowcool/profile_tasks_slowcool_l3.json \
  elf/kaggle/slowcool/profile_tasks_slowcool_l3ctl.json elf/kaggle/slowcool/profile_tasks_slowcool_tpu.json \
  elf/kaggle/requests/slowcool_accel.md
```

- The `rev-parse` line must print, in this order (the blob ids of da821ef):
  `fa6913531cb3e123cf7daeb73ce09dbd5c890fea` (runner.py), `88c866d184273a8d830e319d4d9b7bc9d076d00d` (queues.py),
  `3c84308170529e1ce9adf56428e530344eb8f588` (sc.py), `a1b4f1c9b8a3d63c89dd08921374efe5bdaf6e0f`
  (slowcool_build.sh), `1e88771c850819096228d5cf339e153f3cd2da39` (profile_tasks_slowcool.json). If one differs,
  the teammate branch has its own changes to that file: stop and ask the main session.
- The `diff --stat` must print nothing: this shipment does not change `fleet.py`, `kapi.py`, the engine files
  (`slowcool_build.sh` stays a1b4f1c), `profile_tasks_slowcool.json` or `profile_tasks_slowcool_gpu.json`.
- Do **not** check out `elf/kaggle/slowcool/exclude.json` (yours is refreshed by `sc.py exclude`) and do not check
  out `queue.json`. Do not run `sc.py build`.
- The profile files are reference copies; the live profiles are the ones inside `fleet_config.teammate.json`,
  added in steps 4 and 5.
- The next poll sees a new engine fingerprint (runner.py) and re-versions the dataset. Running and queued kernels
  (the round-2 kernels, g11, t01 v5) are not affected: their runner is embedded in their kernel text.

### 1c. Round-3 queue files (about 03:00 UTC 19 Dec)

The main session builds them after the round-2 harvest is pushed (4.3) and names the commit. Then:

```bash
git fetch origin claude/focused-maxwell-je3f5i
git checkout origin/claude/focused-maxwell-je3f5i -- \
  elf/kaggle/slowcool/queue_r3_L12.json elf/kaggle/slowcool/queue_r3_L3.json \
  elf/kaggle/slowcool/queue_r3_L3ctl.json elf/kaggle/slowcool/queue_r3_tpu.json
```

and run the dry runs of 4.4 and 5 before the next poll (or with `kaggle/STOP_LAUNCH` in place).

The config edits below are short Python snippets run from `elf/` on the teammate branch. They load
`kaggle/fleet_config.teammate.json`, check that the entry they change is what it was on 18 Dec (they stop with an
`AssertionError` otherwise), change it and write the file back in its own format (`json.dumps(indent=1)` plus a
newline, which reproduces the file byte for byte). `git diff kaggle/fleet_config.teammate.json` then shows exactly
the change.

## 2. GPU: slowcool on elf-g11, no elf-g12 (applied 18 Dec, teammate commit 15921dd)

GPU quota is 30 h a week for the account, shared by g11 and g12 (both charge the same accelerator). 28.2 h of it are
used this week, so no GPU kernel launches before the reset at 19 Dec 00:00 UTC either way. **Make this edit before
00:00 UTC**: after the reset the first poll would otherwise launch g11 on `tasks_gpu` and g12 on `tasks_gpud2`.

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F))
c['profiles'].update(json.load(open('kaggle/slowcool/profile_tasks_slowcool_gpu.json')))
acc = c['accel_slots']
g11 = [a for a in acc if a.get('slots') == ['elf-g11']]
assert len(g11) == 1 and g11[0]['profile'] == 'tasks_gpu', g11
g11[0].update(profile='tasks_slowcool_gpu', budget_s=39600)
c['accel_slots'] = [a for a in acc if a.get('slots') != ['elf-g12']]
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print(json.dumps(c['accel_slots'], indent=1))
EOF
```

What it changes:
- adds `profiles.tasks_slowcool_gpu`: the recipe of rounds 1-2 (8 seeds, best 2 resumed, T fitted to the budget:
  3,600 s for 9 puzzles in 11 h), plus `"accelerator": "gpu"`, reheat off (`"reheat_lo": 1, "reheat_hi": 0`) and
  `"skip_first": 6` in its `"slowcool"` object. It reads `queue.json` like `tasks_slowcool`. With round 1 harvested
  and round 2 running, the first eligible items there are queue positions 90-95: 6 shared puzzles with starts
  50-63% above the record that the round-3 plan says never to queue (scplan NOTES section 0). `skip_first` 6 passes
  over them, so g11 takes positions 96-104 (multiplicative puzzles, queue starts, T 3,600 s). Checked against your
  state of 18 Dec 16:46. Nothing else reads `queue.json` in round 3, so these 6 stay the first eligible items.
- the g11 entry of `accel_slots` becomes

```json
  {
   "prefix": "elf-g",
   "slots": [
    "elf-g11"
   ],
   "max": 1,
   "accelerator": "gpu",
   "profile": "tasks_slowcool_gpu",
   "weekly_hours": 29,
   "reserve_hours": 0.5,
   "budget_s": 39600,
   "min_budget_s": 7200
  }
```

  (before: `"profile": "tasks_gpu"`, `"budget_s": 28200`);
- the g12 entry (`"slots": ["elf-g12"]`, `"profile": "tasks_gpud2"`, `"budget_s": 32400`) is removed. Two slots
  only spend the same quota faster. g12's last kernel is harvested (`done`); its state entry stays and is harmless.

The 29 h a week give two 11 h sessions and one of about 6 h (`launch_accel` caps the budget at what is left). A
short session plans fewer puzzles; its unstarted ones return to the queue at harvest. The puzzles g11 holds are
skipped by every other slowcool kernel until its harvest, and after the harvest they count as passed.

Check before 00:00 (nothing is pushed, files go to `kaggle/build/slowcool_dryrun/`):

```bash
FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json \
  python3 kaggle/slowcool/sc.py dryrun --profile tasks_slowcool_gpu --slots 1
```

Expected: `elf-g01: 9 tasks scored_0270,scored_0429,scored_0575,...; invalid starts 0; T 3600 s (x2.40) on 4 workers;
kernel text ~93 KB` (the slot name is only a label). At launch the fleet log says `launched elf-g11 v<M>
[tasks_slowcool_gpu/gpu]: 9 tasks on 9 puzzles + 0 lineages, budget 11.00 h, ...`; the kernel log
`[SC] engine built by g++ (...), -march=x86-64-v4`, `[SC] smoke test (x86-64-v4 build): ok` (the GPU host has
AVX-512), `[SC] 9 puzzles, 4 workers, cooling T = 3600 s ...; reheat 600 s for results 1..0 above the record`
(`1..0` = reheat off). Rollback: g11 `"profile": "tasks_gpu", "budget_s": 28200`, and re-add the g12 entry above.

## 3. CPU profile tasks_slowcool: reheat off (applied 18 Dec, 15921dd)

Round 1 gave 0 records in 21 reheats, a local test 0 in 9. With step 2 or any time:

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F))
e = c['profiles']['tasks_slowcool']['engines'][0]
assert e['name'] == 'slowcool' and (e['reheat_lo'], e['reheat_hi']) == (1, 3), e
e['reheat_hi'] = 0
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print('tasks_slowcool reheat', e['reheat_lo'], e['reheat_hi'])
EOF
```

One line changes: `"reheat_hi": 3,` -> `"reheat_hi": 0,`. With `reheat_lo` 1 > `reheat_hi` 0 no result qualifies.

## 4. Round 3 on c01-c05 (config with step 1b; queue files after the round-2 harvest)

### 4.1 What runs where

| slots | profile | queue file | T | puzzles per kernel | content (scplan NOTES 5.1) |
|---|---|---|---:|---:|---|
| c01, c02 | `tasks_slowcool_l12` | `queue_r3_L12.json` | 3,600 s | 14 | L1: second pass of the round-1 puzzles that ended at most 1 above the record with a seed spread of 2+ (19), and of every round-2 puzzle that meets the same rule; two starts each; then L2 (fleongg's puzzles at 4.35-5 per target, own starts) up to 28 |
| c03, c04 | `tasks_slowcool_l3` | `queue_r3_L3.json` | 1,200 s | 36 | L3: multiplicative puzzles with 28+ targets, positions 1-72 of the L3 list |
| c05 | `tasks_slowcool_l3ctl` | `queue_r3_L3ctl.json` | 3,600 s | 14 | L3 control: the next 14 of the L3 list, at the long cooling |

All three profiles are `tasks_slowcool` (same engine, 8 seeds, keep 2, cut 40%, reheat off, 11 h) plus the pass
rules `seeds_first` 4, `gate_above` 4, `resume_above` 2, a fixed T (`cool_s_min` = `cool_s_max`) and their own queue
file and `per_kernel`. c01 takes the first 14 puzzles of its file and c02 the next 14 (a puzzle held by one slowcool
kernel is skipped by all others, across all queue files and profiles); c03 / c04 likewise. A puzzle a kernel does
not reach is `not_started` in its stats.json and goes back to its file's queue at the next launch.

### 4.2 Config: three profiles, slot_profiles

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F))
for n in ('l12', 'l3', 'l3ctl'):
    c['profiles'].update(json.load(open('kaggle/slowcool/profile_tasks_slowcool_%s.json' % n)))
sp = c['slot_profiles']
assert sp == {'elf-c0%d' % i: 'tasks_slowcool' for i in range(1, 6)}, sp
sp.update({'elf-c01': 'tasks_slowcool_l12', 'elf-c02': 'tasks_slowcool_l12', 'elf-c03': 'tasks_slowcool_l3',
           'elf-c04': 'tasks_slowcool_l3', 'elf-c05': 'tasks_slowcool_l3ctl'})
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print(json.dumps(sp, indent=1))
EOF
```

What it changes: adds `profiles.tasks_slowcool_l12`, `tasks_slowcool_l3`, `tasks_slowcool_l3ctl` (from the profile
files of step 1b) and sets `slot_profiles` to c01, c02 -> `tasks_slowcool_l12`; c03, c04 -> `tasks_slowcool_l3`;
c05 -> `tasks_slowcool_l3ctl`. `tasks_slowcool` stays in `profiles` (the round-2 kernels are harvested under it).
Nothing else changes. Rollback: all five `slot_profiles` back to `tasks_slowcool`.

### 4.3 Queue files (main session, after the round-2 harvest is pushed)

From `elf/` on the main branch, with the teammate branch's store, state, exclusion list and kernel outputs read
from git (nothing is checked out or merged):

```bash
git fetch origin claude/teammate-fleet
X=$(mktemp -d)
git archive FETCH_HEAD -- elf/store/best.json elf/store/kaggle_state_teammate.json \
  elf/kaggle/slowcool/exclude.json ':(glob)elf/store/kaggle_out*/*/stats.json' | tar -x -C "$X"
python3 -I research/round16/scplan/scripts/plan.py "$X/elf/store/best.json"   # refreshes round3_plan.json
python3 kaggle/slowcool/sc.py round3 --store "$X/elf/store/best.json" --outputs "$X/elf/store/kaggle_out*" \
  --state "$X/elf/store/kaggle_state_teammate.json" --exclude "$X/elf/kaggle/slowcool/exclude.json"
```

`round3` writes the four `kaggle/slowcool/queue_r3_*.json` and prints one line per file and every puzzle it left
out with the reason. What to check in the output:
- `kernel outputs read: 10` (5 of round 1, 5 of round 2) and the round-2 L1 qualifiers it found;
- `queue_r3_L12.json`: 19 round-1 L1 puzzles with `max_passes 2` and two starts, then the round-2 qualifiers, then L2
  up to 28 (L2 puzzles whose record is younger than 24 h are left out and listed);
- `queue_r3_L3.json` 72 and `queue_r3_L3ctl.json` 14, without the 9 puzzles g11 holds since 00:00 (`--state`);
- `queue_r3_tpu.json`: the rest of L3 and L3b (about 41 with g11's 9 taken out). `--tpu-l5` appends the 35 L5
  probes (mixed, below 3.9 per target) for a TPU session with room to spare.
Pass counts come from the same stats.json files that the fleet's `build_slowcool` counts, so `max_passes` matches
what the fleet sees. Commit the four files and name the commit to the teammate (step 1c).

### 4.4 Checks before the first round-3 launch

```bash
for p in "tasks_slowcool_l12 2" "tasks_slowcool_l3 2" "tasks_slowcool_l3ctl 1"; do set -- $p
  FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json \
    python3 kaggle/slowcool/sc.py dryrun --profile $1 --slots $2; done
```

Expected (numbers from a build against the main store; yours follow the queue files): `tasks_slowcool_l12`: two
kernels of 14 tasks each, the first all with two starts (`(14 with two starts)`), `invalid starts 0`,
`T 3600 s (x2.40) on 4 workers`, kernel text about 110 KB; `tasks_slowcool_l3`: two kernels of 36, `T 1200 s
(x0.80)`, about 115 KB; `tasks_slowcool_l3ctl`: 14, `T 3600 s`, about 95 KB. No puzzle in two kernels (the dry run
reserves each kernel's puzzles for the next). A line `no tasks (queue exhausted)` means the queue file is missing
(step 1c) or every puzzle in it is passed or held.

At launch the fleet log says `launched elf-c01 v<N> [tasks_slowcool_l12]: 14 tasks on 14 puzzles ...`. The kernel log:

```
[SC] 14 puzzles, 4 workers, cooling T = 3600 s (2.40 x 25 desktop-min), cut at 40%, keep 2 of 8 seeds; planned 9 puzzles in 10.70 h ...; reheat 600 s for results 1..0 above the record
[SC] pass rules: gate after 4 seeds at 4 or more above the record; resume seeds at most 2 above
[SC] scored_0605 A seed <s>: cut at 1440 s (ck 1440 s) -> 151 (record 146, start 163 [start 0])
[SC] scored_0605 gate after 4 seeds: best 150 (record 146) -> gated (4 or more above)
[SC] scored_0140 gate after 4 seeds: best 148 (record 147) -> continue with 4 more seeds
[SC] scored_0140 A seed <s>: cut at 1440 s (ck 1440 s) -> 149 (record 147, start 185 [start 1])
[SC] scored_0140 at 40%: seeds [...] -> kept [<s>, <s>]          (or: kept [] (none within 2 of the record: no B phase))
[SC] done: gain G on N puzzles; passes done D (X gated), partial P, not started Q; ...
```

(`planned 9 puzzles` is the old 8 + 2 schedule; with the pass rules a kernel gets through about 14. The lengths
above are made up.) On the L3 kernels: `cooling T = 1200 s (0.80 x ...)`, `planned 26 puzzles`.

Rollback: `slot_profiles` back to `tasks_slowcool` (4.2). Kernels already running keep their profile to the end.

## 5. TPU: slowcool on elf-t (with step 1b)

The `elf-t` entry is parked in `accel_slots_held` (profile `tasks_tpu`). This puts it back into `accel_slots` on
the round-3 TPU profile:

```bash
python3 - <<'EOF'
import json
F = 'kaggle/fleet_config.teammate.json'
c = json.load(open(F))
c['profiles'].update(json.load(open('kaggle/slowcool/profile_tasks_slowcool_tpu.json')))
held = c.get('accel_slots_held', [])
t = [a for a in held if a.get('prefix') == 'elf-t']
assert len(t) == 1 and t[0]['accelerator'] == 'tpu' and t[0]['profile'] == 'tasks_tpu', held
assert not any(a.get('prefix') == 'elf-t' for a in c['accel_slots']), c['accel_slots']
t[0].update(profile='tasks_slowcool_tpu', budget_s=3900, min_budget_s=3900)
c['accel_slots'].append(t[0])
c['accel_slots_held'] = [a for a in held if a is not t[0]]
open(F, 'w').write(json.dumps(c, indent=1) + '\n')
print(json.dumps(c['accel_slots'], indent=1), c['accel_slots_held'])
EOF
```

What it changes:
- adds `profiles.tasks_slowcool_tpu`: `tasks_slowcool` with `"accelerator": "tpu"`, `"workers": "auto"` (all 224
  host CPUs), 65 min (`budget_s` 3900, `end_margin_s` 150, `write_every_s` 60, so the 70-80 min cut of the TPU
  sessions never comes first), T fixed at 1,200 s, the pass rules of section 4, reheat off, queue file
  `queue_r3_tpu.json` (the multiplicative puzzles that the CPU kernels do not take), `per_kernel` 114;
- moves the `elf-t` entry from `accel_slots_held` to the end of `accel_slots`, with `"profile":
  "tasks_slowcool_tpu"`, `"budget_s": 3900`, `"min_budget_s": 3900` (before: `tasks_tpu`, 28200, 7200); its other
  fields (`weekly_hours` 20, `reserve_hours` 0.5) stay. `accel_slots_held` is then `[]`.

Proposed default (decision of the main session): the TPU takes L3 at T = 1,200 s from its own file. The sccap
planner fits about 114 puzzles into one 65-min session at 1,200 s on 224 workers, but the plan has only about 41
left for it (18 L3 after the CPU kernels' 86 and g11's 9, plus 23 L3b). With `--tpu-l5` (4.3) the file also gets the
35 L5 probes. A session with fewer puzzles ends early (about 35 min for 41 puzzles) and spends only that much quota.
Later sessions take the file's `not_started` puzzles; when nothing is left, the slot stays idle.

`elf-t01` v5 (`tasks_tpu`, queued since 18 Dec) is not touched: the slot relaunches on `tasks_slowcool_tpu` after
v5 is harvested.

Check (after step 1c):

```bash
FLEET_CONFIG=kaggle/fleet_config.teammate.json FLEET_STATE=store/kaggle_state_teammate.json \
  python3 kaggle/slowcool/sc.py dryrun --profile tasks_slowcool_tpu --slots 1
```

Expected: `elf-t01: 41 tasks ...; invalid starts 0; T 1200 s (x0.80) on 224 workers; kernel text ~110 KB` (50 tasks
were 113 KB against the main store, 85 with `--tpu-l5` 145 KB). Kernel text is the embedded config (start programs)
plus runner.py. The largest TPU kernel text pushed so far was about 112 KB; CPU kernels of up to 375 KB went through
the same push call, so this size is not expected to matter, but a push error at launch would show up in the fleet
log as `push elf-t01 FAILED: ...` (then cut `per_kernel` in the profile).

At launch: `launched elf-t01 v<N> [tasks_slowcool_tpu/tpu]: 41 tasks ...`, budget 1.08 h. Kernel log:
`[SC] engine built by g++ (Debian 14.2...) ...` or, if g++ 14 fails to compile and the image has clang++,
`[SC] engine built by <clang version>, -march=...`; then `[SC] smoke test (x86-64-v3 build): ok` (the TPU host CPUs
have no AVX-512), `[SC] 41 puzzles, 224 workers, cooling T = 1200 s (0.80 x 25 desktop-min) ... planned 41
puzzles in 0.51 h ...` and the pass-rule line. If the smoke test fails after the AVX2 rebuild, the kernel ends with
`slowcool engine unusable on this host` and its puzzles count as not started.

Rollback: move the entry back to `accel_slots_held` with `"profile": "tasks_tpu", "budget_s": 28200,
"min_budget_s": 7200`.
