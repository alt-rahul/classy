# slowcool on the GPU slot, round 3 on the CPU slots, and the TPU slot (request for the teammate operator)

Round 16 gives fleongg's slow-cooling annealer ("slowcool") more capacity and a new plan for round 3
(research/round16/sccap/NOTES.md, research/round16/scplan/NOTES.md section 5). This request says what the operator
changes in `elf/kaggle/fleet_config.teammate.json` on the teammate branch. Everything else is code and files that
come from the main branch.

| step | what | when |
|---|---|---|
| 1 | files from the main branch | before step 2 |
| 2 | GPU: slot `elf-g11` -> profile `tasks_slowcool_gpu` (11 h); remove slot `elf-g12` | before the GPU quota reset, 19 Dec 00:00 UTC |
| 3 | CPU profile `tasks_slowcool`: reheat off | with step 2 |
| 4 | round 3 on c01-c05: three new profiles, each with its own queue file | after the round-2 harvest, about 02:50 UTC 19 Dec |
| 5 | TPU: slot `elf-t` -> profile `tasks_slowcool_tpu` (65 min) | before v5 is harvested |

Code changes that need no config (on by default once the files are in):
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

## 1. Files (from the main branch)

Wait for the main session's message that `claude/focused-maxwell-je3f5i` is pushed with this request. Then, on the
teammate branch, from the repository root:

```bash
git fetch origin claude/focused-maxwell-je3f5i
# your copies must still be the ones of the slowcool trial (blob ids of 18 Dec, identical on both branches then):
git rev-parse HEAD:elf/kaggle/runner.py HEAD:elf/kaggle/queues.py HEAD:elf/kaggle/slowcool/sc.py \
  HEAD:elf/kaggle/engines/slowcool/slowcool_build.sh HEAD:elf/kaggle/slowcool/profile_tasks_slowcool.json
git diff HEAD origin/claude/focused-maxwell-je3f5i --stat -- elf/kaggle/fleet.py elf/kaggle/kapi.py
git checkout origin/claude/focused-maxwell-je3f5i -- \
  elf/kaggle/runner.py elf/kaggle/queues.py elf/kaggle/engines/slowcool/slowcool_build.sh \
  elf/kaggle/slowcool/sc.py elf/kaggle/slowcool/profile_tasks_slowcool.json \
  elf/kaggle/slowcool/profile_tasks_slowcool_gpu.json elf/kaggle/slowcool/profile_tasks_slowcool_tpu.json \
  elf/kaggle/requests/slowcool_accel.md
```

- The `rev-parse` line must print, in this order:
  `bf4f5ff23c1abfb2dc94c80b5fa4ad5053f78c8f` (runner.py), `a155ddc9002cb65bd5c8da6aa8a2506f49ee7aaa` (queues.py),
  `64a26a4d72dcafa76ac0146fdf2a4df6d0e0cce8` (sc.py), `43f1175d027cb598084d3583ac115f9eb4dfbc97`
  (slowcool_build.sh), `1af4275c4076ee078768195e1a741341af79cb0f` (profile_tasks_slowcool.json). If you already
  took an earlier shipment of this request, the ids are those of the commit the main session names instead. If one
  differs otherwise, the teammate branch has its own changes to that file: stop and ask the main session.
- `fleet.py` and `kapi.py` must show no difference (this round does not change them).
- Do **not** check out `elf/kaggle/slowcool/exclude.json` (yours is refreshed by `sc.py exclude`) and do not check
  out `queue.json`. Do not run `sc.py build`.
- The profile files are reference copies; the live profiles are the ones inside `fleet_config.teammate.json`,
  changed in the steps below.
- The next poll sees a new engine fingerprint (runner.py and slowcool_build.sh) and re-versions the dataset.
  Running and queued kernels are not affected (their runner is embedded in the kernel text).

The config edits below are short Python snippets run from `elf/` on the teammate branch. They load
`kaggle/fleet_config.teammate.json`, check that the entry they change is what it was on 18 Dec (they stop with an
`AssertionError` otherwise), change it and write the file back in its own format (`json.dumps(indent=1)` plus a
newline, which reproduces the file byte for byte). `git diff kaggle/fleet_config.teammate.json` then shows exactly
the change.

## 2. GPU: slowcool on elf-g11, no elf-g12 (before 19 Dec 00:00 UTC)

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

## 3. CPU profile tasks_slowcool: reheat off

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

## 4. Round 3 on c01-c05 (after the round-2 harvest)

To follow in this file.

## 5. TPU (before v5 is harvested)

To follow in this file.
