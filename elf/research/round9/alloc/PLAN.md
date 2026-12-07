# Round 9: compute allocation to the deadline (durable yield)

Written 7 Dec 2026 ~04:10 UTC against store 125,076. Deadline 28 Jan 2027 (52 days, 7.4 weeks).
Marks: **M** = measured here from our files, **X** = measured by another team (source in `SCOUT.md`), **A** = assumed.
Scripts and their outputs are in this directory (section 8). Nothing outside this directory was changed.

## 0. Verdict

1. **Our lead over the public frontier today is 0 to 1 instruction.** All 56 instructions (28 puzzles) gained by the
   28 Nov fleet run were reached by public programs, 25 of 28 within three days (12 before the 30 Nov release). The "5 surviving gains" of theory E8
   are ties: the public reached exactly our length on 4 of them (M, public event log). E8 is not evidence that
   structured gains last.
2. **Top 10 and gold are out of reach of any allocation.** Projected lead at the deadline: 117 (65-203, 10-90%).
   Lead needed: #10 about 2,100 (1,500-2,800), gold about 1,500 (730-2,200). No run of the model reaches 25% of the
   #10 requirement. Only "no decay of yield at all" gives 1,400-2,000, and four teams measured the opposite.
3. **Silver is likely (about 85-90%), bronze close to certain, both only if the merged store is submitted at the
   end.** Our best submission (133,862) is rank 2,988 of 4,776 today. The store would be rank about 250.
   Silver needs a lead of roughly 10-80 at the end (today 7).
4. **Class allocation moves the expected final score by about 0-10 instructions in the base case.** The yield of a
   fixed engine on a fixed set of programs decays so fast (X: exponent about -0.76 in cumulative CPU) that both the
   current and the proposed allocation exhaust the structured puzzles in the first 1-2 weeks. Allocation matters
   (+100 to +700) only if our decay turns out slow, so the first job is to measure it (section 5).
5. What does move the result: (i) three configuration faults that would waste most of the next sessions (section 2.1),
   (ii) new sources of first passes on structured puzzles (new engines, fresh builds on multiplicative puzzles:
   +35 expected), (iii) the end game: random-like work only in the last 10 days, a final merge and a submission.

## 1. Durable yield model

Durable yield of a CPU-hour = gross instructions gained per CPU-hour x probability that the gain is still below the
public frontier on 28 Jan. Classes are those of `kaggle/queues.py` `pclass`: `rand` (independent, or a block of 12+
targets of 12/15/18 digits; 459 puzzles, 79,868 instructions), `pure` (other structured puzzles with 20+ targets;
418 puzzles, 42,259), `small` (under 20 targets; 99 puzzles of 20+ instructions, 2,949).

### 1.1 Gross yield (M, `own.py`, `out_own.txt`)

The only harvested fleet data is the 28 Nov run (2 CPU kernels + 1 TPU session, 425 CPU-h with per-puzzle records).

| Class | CPU-h | Puzzles | Hits | Gross | Per CPU-h | 95% Poisson range (hits) |
|---|---|---|---|---|---|---|
| shared pure | 103.6 | 120 | 18 | 41 | 0.40 | |
| multiplicative pure | 55.8 | 57 | 4 | 7 | 0.13 | |
| mixed pure | 16.9 | 23 | 1 | 2 | 0.12 | |
| **pure, all** | 176.2 | 200 | 23 | 50 | **0.28** | 0.18-0.43 |
| **random-like, all** | 197.8 | 326 | 4 | 5 | **0.025** | 0.007-0.065 |
| small | 50.9 | 57 | 0 | 0 | 0 | below 0.06 |

- Clean sub-sample (one 1,800 s `tw_live` run per puzzle, z order): pure 4 hits in 18 runs (0.89 per CPU-h),
  random-like 0 hits in 52 runs.
- This matches the red team's 0.44 against 0.017 (they used a slightly different grouping). The ratio pure to
  random-like is 11x, with a range of about 3x to 50x because the random-like figure rests on 4 hits.
- By arm, every hit of `tw_anneal@lin`, `tw_anneal@fresh` and `tw_spareL@fresh` was on a pure puzzle. The arm table
  in `kaggle_compute.md` mixes classes and cannot be read as "lineages pay 0.83".
- Fresh builds (`build_tw`): all 3 hits were on multiplicative pure puzzles, and 43 of 59 new multiplicative lineages
  landed within 1 instruction of the frontier (median excess +1; mixed random-like +10). "Fresh lineages are dead"
  holds for random-like puzzles, not for multiplicative ones.
- Caveat: these yields were measured on a frontier that was soft. The public itself took 77 per day on shared pure
  over 27-30 Nov; it takes 3.5 per day there now (M, `out_pub.txt`). Today's yield is unmeasured. The model uses a
  factor of 0.5 (0.2-1.2) on the 28 Nov numbers (A). The running kernels (c01 v7, c02 v4) and TPU v2 will give it.

### 1.2 Decay of yield with our own CPU (X, not yet measured by us)

- Su-YongAn: yield falls as a power law in cumulative CPU, exponent about -0.76, from 1.0 to 0.03-0.04 per CPU-h.
- goodpjw: 17.8 to 4.0 per hour on 20 cores within 176 h. Freeman Hui: 10 wins in 92 first runs on a new program
  version, almost nothing afterwards. viktorbarbarich: almost all gains right after a restart on new files.
  Yusuf Pisan: 320 core-hours on one converged puzzle, 0.
- With exponent -0.76 the cumulative gain grows as CPU^0.24: doubling compute adds 18%. Of everything 20,000 CPU-h
  on pure puzzles would give, 15% comes from the first TPU session, 29% from the first three, 52% from the first ten.
- Ceiling for pure (A, from M): the team that released on 30 Nov was 1,317 below the public and held only 89 of that
  on pure classes. The model caps pure gross gain at 120-400.

### 1.3 Survival (M for velocities, A for the future)

Public velocity per class (`pub.py`):

| Class | Instructions | 28 Nov - 7 Dec | Share of puzzles improved | Mean drop per puzzle | Grind 1-4 Dec, per day | 30 Nov release: puzzles hit / mean drop |
|---|---|---|---|---|---|---|
| independent 12 / 15 / 18 digits | 43,460 | -2.1% / -1.9% / -2.4% | 77% / 86% / 97% | 3.3 / 4.1 / 5.9 | 2.2 / 0.5 / 2.0 | 66% / 81% / 92%, 3.8 / 4.5 / 5.8 |
| mixed random-like | 24,375 | -2.2% | 80% | 3.8 | 5.5 | 59%, 3.4 |
| shared random-like | 10,791 | -1.9% | 70% | 3.2 | 0.8 | 49%, 3.6 |
| mixed pure | 6,059 | -0.7% | 28% | 0.8 | 0.5 | 13%, 2.1 |
| shared pure | 26,144 | -0.7% | 35% | 0.8 | 3.5 | 12%, 1.7 |
| multiplicative pure | 10,056 | -0.4% | 26% | 0.35 | 0.0 | 11%, 1.9 |
| small | 2,949 | -0.1% | 2% | 0.02 | 0.0 | 0% |

- The public frontier moves in two ways. Grind: 15 per day (event log, 1-4 Dec) to 37 per day (notebook titles,
  3-7 Dec), 75% of it on random-like puzzles. Releases of private banks: one on 30 Nov took 1,317 in a day, 93% of
  it on random-like puzzles. Two thirds of the nine-day drop was that one release.
- A release wipes random-like leads (60-90% of puzzles hit by 3.4-5.8, our gains are 1-2) and mostly spares pure
  leads (11-13% hit). This, not E8, is the measured basis for preferring structured puzzles.
- Selection (M): on the puzzles we worked, the public drop was 2.7x (clean sub-sample) to 5x (puzzles we gained on)
  the class average. Where we find slack, the public finds it too.
- Our own history (M): of 28 gained puzzles the public reached our length on 28 Nov (4), 29 Nov (8), 30 Nov (13,
  release day), later or tie (3). Median 2 days, when shared pure fell 77 per day. At today's 3.5 per day the same
  hazard gives a half-life near 33 days.
- Future (A): grind decays as t0/(t0+t), t0 10-30 days; 0.08-0.30 releases per week (27% chance of none by 28 Jan),
  each closing 11-55% of the gap to the gold line.

Retention of a gain to the deadline, by the day it is made (`sens.py`, mean over 4,000 draws):

| Gain | 7 Dec | 21 Dec | 4 Jan | 14 Jan | 21 Jan | 26 Jan |
|---|---|---|---|---|---|---|
| pure, converged or lineage | 0.43 | 0.59 | 0.74 | 0.85 | 0.92 | 0.98 |
| pure, fresh public version | 0.24 | 0.41 | 0.60 | 0.75 | 0.87 | 0.96 |
| random-like, converged | 0.10 | 0.21 | 0.39 | 0.59 | 0.78 | 0.93 |
| random-like, fresh public version | 0.03 | 0.10 | 0.24 | 0.45 | 0.67 | 0.89 |

### 1.4 Durable yield of the next CPU-hour (median, 10-90%)

| Work | Today | On 21 Jan |
|---|---|---|
| pure, first pass on a new public version | 0.10 (0.03-0.24) | about 0.4 |
| pure, converged or untried close lineage | 0.058 (0.023-0.136) | below 0.02 after our own passes |
| random-like, converged | 0.001 (0.000-0.004) | 0.010 (0.003-0.025) |
| random-like, first pass on a new public version | 0.001 (0.000-0.007) | 0.056 (0.020-0.102) |
| small | 0 | 0 |

## 2. Allocation

### 2.1 Three faults in the current configuration (M, `simq.py` replays `queues.py` on the current state, read-only)

1. **Every CPU-kernel arm is about to be dropped.** `profiles.tasks.drop_rate` is 0.3 merged per CPU-h after
   `drop_hours` 20. No arm with 20+ CPU-h has ever reached 0.3 (best: `tw_spareL@fresh` 0.25, `tw_live@conv` 0.19).
   The two running kernels put about 73 CPU-h on `tw_anneal@lin`; it needs 24 merged instructions to survive the
   next harvest. When all arms are dropped `build_tasks` returns no tasks and the CPU slots stay empty.
2. **The 70% `tw_live` part of the TPU portfolio gets 0 tasks.** Part A (`tw_spareL`, 30%) is planned against a
   7.83 h budget (605 CPU-h at 900 s per run). It takes every lineage, every pure puzzle and every other puzzle
   before part C is built, and C skips what is `covered`. The next session would be 100% `tw_spareL`.
3. **12% of the TPU plan and 11% of a CPU kernel go to small puzzles** (109 of the 637 close lineages are small;
   yield 0 in 51 CPU-h, public movement 0.07% in nine days). A further 35% of the TPU plan is the `z` sweep over
   random-like puzzles at a durable yield near 0.001.

Also: benchmark B1 takes 180 of the roughly 400 CPU-h of the next real session. It replays 27 Nov programs, so it
measures catch-up, which the public has already taken. It does not measure yield on today's frontier.

### 2.2 Target shares

| Period | pure: fresh versions | pure: untried lineages, then least-covered sweep | builds, multiplicative pure | random-like | small |
|---|---|---|---|---|---|
| 7-20 Dec | all, 2 engines each | 75% | 15% | 5% probe (random sample, converged) | 0 |
| 21 Dec - 16 Jan | all | by the decay result (section 5) | 15% while above 0.05 per CPU-h | 5-20% from the surplus | 0 |
| 17-28 Jan | all | rest | rest | fresh versions first, 2 engines each; converged 10-25% | 0 |

Timing answer: yes in principle, no in volume. A random-like gain made now keeps 3-10% of its value, one made in
the last 10 days 60-90%. But 70% random-like in the last 14 days changes the projected lead by 0 (117 against 117),
because our random-like yield is 0.025 per CPU-h and falls. Random-like from now on costs about 10 (106).
So: structured now, random-like only as first passes on new public versions in the last 10 days and after a release,
paid from surplus compute. Revisit if a probe or a new engine shows 0.1 per CPU-h or more on random-like today.

Run length: keep 600 s (`tw_live`) and 900 s (`tw_spareL`) on the TPU, 180-900 s on CPU. X: 20, 60 and 180 s gave the
same yield per CPU-h. Lineage against fresh: both, pure only. Untried close lineages first (505 untried).

The Kaggle quota is weekly and cannot be banked. The last quota week starts 23 Jan: use all of it for phase 3.
Plan the last TPU session to end by 27 Jan (queue waits are hours).

### 2.3 Changes to `kaggle/fleet_config.json`

1. `profiles.tasks` and `profiles.tasks_local`: `"drop_rate": 0.3` -> `0.02`, `"drop_hours": 20` -> `60`.
2. `profiles.tasks`, `tasks_local`, `tasks_tpu`: add `"skip_classes": ["small"]`.
3. `profiles.tasks` and `tasks_local`, each engine's `queues`: add `"fresh_rand"` and `"lin_rand"`.
   `queue_prior`: `{"fresh": 1.0, "lin": 1.0, "conv_pure": 1.0, "conv_mul": 1.0, "conv": 0.05, "lin_rand": 0.05, "fresh_rand": 0.05}`
   (`conv_mul` up from 0.5: multiplicative pure is the class least touched by the public).
4. Same profiles: add `"queue_weight"` (retention, multiplies the Thompson sample), updated on the dates of the table
   in 1.3. Today: `{"fresh": 0.24, "lin": 0.43, "conv_pure": 0.43, "conv_mul": 0.43, "conv": 0.10, "lin_rand": 0.10, "fresh_rand": 0.03}`.
   On 17 Jan also set `"fresh_rand_first": true`.
5. `profiles.tasks_tpu.engines`: add the `cons7` and `build_tw` entries of `tasks_local_b` (with `"secs": 900`).
6. `profiles.tasks_tpu.portfolio`, replace by:
   - `{"name": "A", "share": 0.50, "engines": ["tw_live"], "order": ["fresh_pure", "lin_pure", "zcov_pure"]}`
   - `{"name": "B", "share": 0.25, "engines": ["tw_spareL"], "order": ["zcov_pure", "lin_pure"], "own_cover": true}`
   - `{"name": "M", "share": 0.15, "engines": ["build_tw"], "order": ["build"], "build_fams": ["multiplicative"], "build_classes": ["pure"], "hot_e": "tw_live"}`
   - `{"name": "P", "share": 0.10, "engines": ["tw_live"], "order": ["rand_sample"]}`
   - B1: keep only the 600 s rows (60 CPU-h) and run them when replica exchange is ready, as its A/B. Until then
     remove part R. If you want B1 now, give it `"share": 0.15` and mark the 180 s and 3,600 s pool rows as tried.
7. `accel_slots[0]`: if v2 is cut near 2 h again, `"budget_s": 28200` -> `6900`, `"min_budget_s": 7200` -> `5400`.
   A session that ends by itself writes its last results; a cut one loses up to 10 minutes of 224 workers.
   Shares are then planned against what really runs.
8. `profiles.tasks`: add `"fresh_ttl_h": 72`.

### 2.4 Changes to `kaggle/queues.py`

1. New helper `skipped(cfg, P, fam, k)`: true when `pclass(P[k], fam.get(k))` is in `cfg.get('skip_classes', [])`.
   Apply it to `pool`, `conv_all` and `fresh` in `build_tasks`, and to `pool`, `byz` and `fresh` in `build_portfolio`.
2. `build_tasks`, step 1: the mandatory fresh pass only for pure puzzles. Random-like fresh puzzles go to a new queue
   `fresh_rand` in step 2 unless `cfg.get('fresh_rand_first')`. Drop fresh entries older than `fresh_ttl_h`.
3. `build_tasks`, step 2: split `queues['lin']` into `lin` (pure) and `lin_rand` by the class of `r['k']`.
4. `sample_rate`: multiply the returned sample by `cfg.get('queue_weight', {}).get(queue, 1.0)` (pass `cfg` in).
5. `dropped_arms`: drop an arm only if it also lies below a quarter of the best arm's rate.
6. `build_portfolio`:
   - a part with `"own_cover": true` keeps its own `covered` set, so two engines can each give a puzzle a first pass;
   - new order items: `fresh_pure` and `lin_pure` (class filter), `zcov_pure` (pure puzzles, least `cov2` first, then
     longest), `rand_sample` (uniform random sample of random-like puzzles, for an unbiased yield figure);
   - `build`: honour `build_fams` and `build_classes`;
   - set `t['q']` to `<queue>.p1` to `.p4` by the puzzle's own coverage since its program last changed (below 0.25,
     0.25-1, 1-4, above 4 CPU-h). The arm table then shows yield by pass number. Reset `cov2[k]` when a puzzle
     turns fresh.
7. Outside these two files, needed for the above to be judged: a lead ledger. `src/refresh_public.py` records the
   best public length per puzzle even when it does not beat the store; the harvest records (puzzle, our length, arm,
   time). Lead = sum over puzzles of max(0, public length - our length). Today nothing in the repository can state
   our lead. Arms should then be credited with retained lead, not with gain at harvest.

## 3. Projection (`model.py`, `sens.py`; 4,000 draws; p50 and 10-90%)

| | Lead at deadline | Final score | Rank today for that lead |
|---|---|---|---|
| (a) current class mix (assuming fault 1 is fixed) | 116 (64-201) | 123,783 (122,976-124,514) | about 100 (130-84) of 4,776 |
| (b) proposed | 117 (65-203) | 123,780 (122,971-124,509) | about 100 |
| (b+) proposed, plus a new engine whose first passes are worth 1.8x (A) | 152 (91-239) | 123,744 (122,942-124,471) | about 93 |
| random-like 70% from now | 106 (58-186) | 123,790 | about 105 |

| Line on 28 Jan | Score | Lead over the public needed |
|---|---|---|
| public frontier | 123,906 (123,076-124,650) | 0 |
| #10 | 121,759 (121,141-122,256) | 2,144 (1,513-2,802) |
| gold (rank 10 + 0.2%) | 122,427 (121,871-122,850) | 1,471 (731-2,219) |
| silver (top 5%) | public minus 10 to 80 (A) | 10-80 |
| bronze (top 10%) | public minus -10 to 20 (A) | about 0 |

- The final score is 99.9% the public frontier. Its uncertainty (about 1,600 wide) is ten times our lead.
- Leaderboard facts behind the lines (M, `lb.py`): gap of #10 to the public 1,067 (30 Nov) -> 1,438 (7 Dec), +53
  per day; gold gap 727 -> 1,081. Silver has needed a lead between -54 and +31 over 14 days. Teams 50 or more below
  the public: 99 (24 Nov) -> 141 (7 Dec); 100 or more: 81 -> 107. Extrapolated (A), 310 teams hold 50+ at the end
  against a silver rank of 350-500.
- Top 10: 0 of 4,000 draws. Gold: 0. Silver: lead above the margin in 95% of draws; I put it at 85-90% because the
  margin and hidden scores are assumptions. Without a submission of the merged store: no medal.
- (a) leaves out fault 1. With it, the CPU slots stop within two or three harvests.

Scenario checks, lead p50 under (a) / (b):

| Scenario | (a) | (b) |
|---|---|---|
| base | 116 | 117 |
| slow decay (exponent -0.4), no pure ceiling | 372 | 471 |
| no decay (PROGRESS 7.1, theory 5.5: constant 0.11-0.27 per CPU-h) | 1,358 | 2,043 |
| today's frontier as soft as 28 Nov / much harder (factor 0.2) | 152 / 67 | 145 / 70 |
| random-like yield 5x the measured | 152 | 138 |
| 1 / 10 TPU sessions per week | 104 / 124 | 105 / 123 |

Strongest drivers of the lead (rank correlation): frontier softness +0.40, public grind -0.39, pure ceiling +0.38,
decay exponent -0.29, selection -0.21. TPU sessions per week +0.03.

## 4. Contradictions with the current plan

1. **E8 and "all 5 surviving gains are structured"** (theory 0, 5.4; PROGRESS): they are ties, lead 0-1.
   The 0.7 survival for structured puzzles has no direct evidence. My 0.43 for a gain made today rests on public
   velocity, the profile of one release and an assumed release rate.
2. **"A 2 h session is worth about 50 instructions", "600-1,200 gross per week", "400-900 net in four weeks"**
   (PROGRESS 7.1, theory 5.5): these assume constant yield. With the decay other teams measured, the whole
   seven weeks give 225 gross (137-354) and 117 durable. The tenth session of a week is worth a few instructions.
3. **"Allocation by durability gives 2-4x"** (theory, rank 2): in the base case it gives about 1%. Both mixes
   exhaust the pure puzzles. It gives +27% to +50% only if decay is slow.
4. **Hot-path rewrite for 2x** (PROGRESS 7.3): under CPU^0.24 a 2x faster engine adds 18%, about 20 instructions.
   An engine with independent first passes adds more than a faster copy of the same one.
5. **"Fresh lineages dead"** was already refuted for annealing; it is also false for builds on multiplicative
   pure puzzles (43 of 59 within 1 instruction, 3 wins). Builds were dropped on 7 Dec on an all-class average of 0.04.
6. **The arm table** drives the fleet but mixes classes, credits gains at harvest (all 56 were gone nine days
   later), and its drop threshold is above every arm's yield.
7. **"Random-like late"**: right in direction, worth about 10-20 instructions, and only as first passes on new
   public versions.
8. **"Sessions get cut at about 2 h"** rests on one session.
9. **Goal**: "top 10" (standing decision) and the "pivot below 5k" rule cannot be met by compute on public engines.
   What compute can buy is a lead of 65-200, which is silver with margin. The other routes are yours to decide:
   a team merge before 21 Jan, or a method nobody here has found.

## 5. First measurements and decision rules

| When | Measurement | Rule |
|---|---|---|
| next harvest (c01 v7, c02 v4, TPU v2) | gross yield by class on today's frontier | pure below 0.03 per CPU-h: frontier factor is 0.1-0.2, expect a lead of 40-110; cut to 2-3 TPU sessions per week |
| after 3-5 TPU sessions | yield by pass bucket p1-p4 on pure | p3/p1 above 0.5: decay is slow, use the full quota at 90% pure (lead 370-470 possible). Below 0.25: steep, as modelled; spend later sessions on engine A/Bs, builds and fresh versions |
| after 100 CPU-h of builds on multiplicative pure | gross per CPU-h | below 0.05: drop part M |
| every public merge | lead ledger: lead, retention by class and age | replace the retention table of 1.3 by the measured one |
| part P, 2 weeks | random-like yield on today's frontier (unbiased sample) | 0.1 per CPU-h or more: raise random-like to 25% now, more late |
| each new engine (replica exchange, register-aware walk, CP-SAT lattice) | first passes on pure puzzles against `tw_live` at equal CPU | at least 1.3x on first passes: give it part B's share |

This week's 20 h of TPU quota ends on 12 Dec 00:00 UTC with 0 h used. The first three sessions carry about 30% of
everything the TPU can give on pure puzzles, so they are worth relaunching promptly; the later ones are not urgent.

## 6. End game

- Keep the hourly public merge running to the last hour. One missed day costs 15-40, a missed release hundreds.
- From 17 Jan: fresh random-like versions first, two engines each; short runs on the CPU kernels and local cores.
- The medal depends on a submission of the merged store in the last hours (ties are broken by submission time, so a
  lead of 50+ matters more than the hour). Whether to submit is your decision; today's standing rule would leave us
  at rank 2,988.

## 7. Limits of this analysis

- One fleet run (425 CPU-h, 27 hits) on a nine-day-old frontier; random-like yield rests on 4 hits.
- The decay exponent, the pure ceiling, the release rate and the silver margin are not our measurements.
- The public event log ends 4 Dec and missed events after 29 Nov; grind is bracketed at 15-37 per day.
- The model treats classes as pools, not puzzles. Per-puzzle data (`puzzle_table.csv`) adds nothing I could
  validate: residual z predicts public gain on random-like puzzles (r = 0.70), which are the ones not to work.

## 8. Files

- `lib.py` (classes, snapshots, event log), `pub.py`, `own.py`, `lb.py`, `cur.py`, `simq.py`, `model.py`, `sens.py`;
  outputs `out_*.txt`; `own_gains.json`, `lb_lines.json`.
- External data (already downloaded by the scout, read with `python3 -I`): asteriospanoras
  `frontier_events.csv` and `daily_frontier.csv` (Apache 2.0), mahdiseddigh leaderboard history (CC0), extracted to
  `/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/alloc_data/`.
  The scripts need that directory; it does not survive a reboot.
