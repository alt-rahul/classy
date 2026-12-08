# Round 13 - yield: why our lead is ~2 and Su-YongAn's was 1,263 (8 Dec)

Verdict first: KILL for a fleet change worth several hundred instructions. The gap is not a 10x yield gap. It is
(a) ~29x less CPU actually spent (we have spent ~1,000 fleet CPU-h, not 36k), (b) a late start (their CPU was spent
while the frontier gave 0.2-1.0 per CPU-h; ours gives ~0.005-0.01 today for every walker of the merged public frontier
we can measure), and (c) follower retention (the public passed 24 of 30 of our 28 Nov finds within 9 days). No
allocation or process change moves the product "yield x retention" by more than ~2x; lasting lead per CPU-h is about
0.002-0.005 whatever the arm, so several hundred needs >= 100k delivered CPU-h, not a config key. Faults worth tens of
instructions each were found and are listed in section 6; one optional end-game A/B is specified in section 7.

Everything here is analysis of existing files; no engine runs, no kernels, nothing outside `research/round13/yield/`
was written. Scripts: `hist.py` (store history by tag), `kout.py` (per-kernel arms and timelines), `catchup.py`
(28 Nov finds vs the public), `fresh.py` (classes of the fresh queue and of recent drops), `repeat.py` (public repeat
hazard from the fleet log), `simq.py` (read-only replay of `kaggle/queues.build_tasks` for the 5 CPU slots).
Su-YongAn's numbers are from their Apache 2.0 notebook text (scratchpad `rl/nb_sy/nb.txt`); goodpjw2008's from the
round 9 scout's reading of their Apache 2.0 notebook.

## 1. Accounting (question 1)

### 1.1 We have not spent 36k CPU-h
- `store/kaggle_state.json`: `total_cpu_s` 3,592,855 = **998 CPU-h** for the whole fleet since 20 Nov (Kaggle CPU, TPU
  host and local slots together), `total_gain` 52 merged, 91 kernel gain.
  By profile: old public engines 60 CPU-h (0 gain), lever B 44 (27 kernel gain, 0 merged), tasks (CPU kernels) 244,
  tasks_tpu 626, tasks_local 24.
- The "~36k" in PROGRESS and the brief comes from `research/round12/think/NOTES.md` section 5: "We have ~36k (TPU
  4.5k/week + local)". That is the nominal budget up to the deadline, not CPU spent.
- The triwalk fleet has run on two occasions only: the 27/28 Nov launches (harvested 7 Dec after the pause), and
  7-8 Dec. The project was paused 20-27 Nov and 28 Nov-7 Dec (`git log -- store/best.json`: no commits in between).
- The teammate fleet had delivered 0 CPU-h at its last pushed state (`origin/claude/teammate-fleet`, one errored kernel).

### 1.2 Like-for-like yields
| who / when | frontier walked | CPU-h | gross gain | per CPU-h | lead kept |
|---|---|---|---|---|---|
| Su-YongAn, ~16-30 Nov | own, from ~134k down to 125,303 | ~28.6k (85 threads x ~14 d, duration assumed) | 5,450 improvement events (their count); 354 C^0.24 integrates to ~4,160 | 0.15-0.19 average; "from ~1.0 to 0.03-0.04" | 1,263 = 23-30% of gross |
| us, 27/28 Nov kernels | public 127,086 | 434 | 61 kernel gain (50 merged) | 0.14 | 0 (section 1.3) |
| us, 7-8 Dec | public 125,03x-125,08x | 449 | 2 (scored_0898, scored_0758) | 0.0045 (95% Poisson 0.0005-0.016) | 2 |
| us, all triwalk-type arms | | ~895 | 63 | 0.07 | 2 |
| goodpjw2008, week to 7 Dec | own + public | ~3,360 core-h if the 20-core machine ran only this | 31 shorter programs in 33,558 annealing runs | ~0.009 | n/a |
| Freeman Hui (scout) | public | 50 vCPU | 35/day claimed | 0.03 | n/a |

- Campaign averages are equal within noise (ours 0.07-0.14 on the first 434 CPU-h, theirs 0.15-0.19 over 28.6k CPU-h
  that started several thousand instructions higher: the public store was 133,862 on 20 Nov and 127,086 on 28 Nov). The lead ratio 1,263 : 2 decomposes into CPU 29x, retention (23-30% vs
  ~3%) ~8x, and start date.
- Su-YongAn's law puts their own yield after their first 1,000 CPU-h at 0.035 x (1,000 / 28,600)^-0.76 = 0.45 per
  CPU-h. We spent our first 434 CPU-h on the 28 Nov public frontier, two weeks of everyone's compute deeper, and got 0.14.
- 7-8 Dec is a real drop, not noise: at 0.03 per CPU-h 449 CPU-h give 13.5 events, we saw 2 (P = 1.4e-4). But the
  engine's author is at ~0.009 per core-h on the same frontier in the same week, and the whole public made 46
  instructions in the last 23.6 h (43 random-like, 3 pure; `fresh.py`). Su-YongAn's 0.03-0.04 is their 30 Nov number:
  before their release was merged by everyone, before 8 more days of ~40/day, with a per-puzzle win-rate dispatcher
  tuned on 28k CPU-h, and on a mix that is 96% random-like (lead 1,208 on 298 random-like puzzles vs 55 on 47 pure).
- So the gap to explain at today's frontier is ~0.005 (ours) vs ~0.01 (goodpjw) vs <= 0.03 (best claim): 2x, at most
  6x, and section 3 accounts for most of it by allocation.

### 1.3 Public catch-up on our finds (`catchup.py`, `hist.py`)
- 27/28 Nov kernels: 30 improved rows (28 puzzles, 61 instructions). At the 7 Dec merge the public was strictly
  shorter than our kernel program on 24 of 30 rows, by 62 more instructions in total (2.6 per puzzle); 5 rows were
  ties that kept our tag, 1 a tie with a public tag. `research/round9/alloc/PLAN.md` dates it: 25 of 28 puzzles within
  three days. Our finds were the first step of slack the public then mined 2-3 deeper.
- These gains also sat unharvested from 28 Nov to 7 Dec. If harvested on 28 Nov the lead would have been ~56 for
  about three days.
- Store history by tag: since 28 Nov the public lowered the store by 2,036 on ~500 puzzles; kernels by 15 on 7.
  Lead over the public ledger (`store/public_best.json`) at 8 Dec 02:00: **2** (scored_0758, scored_0898).
- Su-YongAn kept 23-30% of their gross because nobody else walked their lineages and the public was ~1,300 behind.
  A follower that restarts from the merged frontier keeps a gain only until the public's next step on that puzzle.

## 2. Process (question 2)
- Su-YongAn does NOT walk lineages continuously for days. Their notebook: "A central dispatcher keeps about 80 short
  jobs (20-180 s) running", ranked "by measured win rate per CPU-hour", "programs that changed recently ... go first",
  a Thompson bandit over engine variants per family, lineage runs from stored equal-length or +1 programs (excess 0
  wins 1.14% per run, 4.2% on the first run; excess >= 2: 0 of 359, capped at 1), run length 20 / 60 / 180 s "same
  yield per CPU-hour". No count of lineages per puzzle is given. That is our process (`kaggle/runner.py` TaskRun:
  start from the kernel's best or an equal-length variant, hot re-run after a win, lineage tasks walk on), with
  shorter jobs and a per-puzzle rather than per-class win-rate model.
- Restarting from the converged public program is what produces the public's own gains: round 11 randlike found 81%
  of December public steps are single steps with median Jaccard 0.655 to the previous public program of that puzzle.
  So "restart from the public program" is not what kills yield; the depth of that program is.
- Run length: our tasks are 180-1,800 s (TPU v1/v2 1,800-2,400 s). Su-YongAn 20/60/180 s equal, our bigctl
  120/300/900 s equal within noise. 7-8 Dec by run length: 180 s arm 1 hit in 574 runs / 28.7 CPU-h, longer arms 1 in
  ~900 runs / 420 CPU-h. One event each, P = 0.18 under equal yield per CPU-h: unresolved, not a lever by the two
  outside measurements. The B1 replay (180 / 600 / 3,600 s) is still queued in elf-t01 v3.
- Lineage pool: it IS used, too much. 3,606 entries (826 within +1 of the best, 603 of them tried, 991 tries).
  Since 7 Dec the lin arms took 285 of 449 CPU-h (63%: TPU v2 184, CPU kernels ~100) for 1 store win in ~1,070 runs
  (0.09% per run, 0.0035 per CPU-h; first runs 1 in 603 = 0.17% vs Su-YongAn's 4.2%). Their alternates were their own
  equal-length programs on their own frontier; ours are older public programs, i.e. ancestors of the public lineage.
  664 "lineage gain" in TPU v2 is lineages descending toward the best, not wins.

## 3. Allocation and overheads (question 3)
### 3.1 Where the 7-8 Dec CPU went (kernel `stats.json`, `kout.py`)
| queue | CPU-h | kernel gain | per CPU-h |
|---|---|---|---|
| lin (close lineages, all engines) | 285 | 1 | 0.0035 |
| conv_pure | 55 | 1 | 0.018 |
| fresh, tw_spareL 2,400 s (TPU v2; puzzles changed during the 9-day pause) | 44 | 0 | 0 |
| conv_mul | 25 | 0 | 0 |
| big_rand (>= 200) | 22 | 0 | 0 |
| conv (random-like, before the skip) | 7.5 | 0 | 0 |
With 33 arms and ~1 event per 100-200 CPU-h, the Thompson sampler has nothing to learn from (prior 1 gain per 2 h
against posteriors of 0-1 events in 10-180 h): allocation between arms is prior plus noise.

### 3.2 Where the events are (public, last 23.6 h, `fresh.py`, `repeat.py`; alloc's December numbers agree)
- 43 random-like instructions on 29 puzzles, 3 pure on 3. Hazard per puzzle-day: random-like 0.085 (alloc: 0.048 for
  1-7 Dec), pure 0.007. The pure pond gives the whole world ~3-4 events per day; we already take 1 of them.
- By program length (random-like events / puzzles): 100-149: 15 / 87 (0.17 per puzzle-day), 150-199: 18 / 211 (0.085),
  200+: 4 / 132 (0.03), < 100: 1 / 29. The reserved `big_rand` queue targets the band with the lowest hazard and the
  worst descent (round 12 bigctl 4.4 per CPU-h on known slack vs 40 for 129-165, round 13).
- Recency: 3 of 26 random-like changes were followed by another change within 6 h (12%; base rate 2.1% per 6 h),
  4 of 19 within 12 h. alloc: 0.46 / 0.21 / 0.12 per day at < 6 / 6-12 / 12-24 h, then 0.02-0.05.
- Our yield tracks the public hazard: 27 Nov session pure 0.297 per CPU-h at a public pure hazard of ~0.2-0.6 per
  puzzle-day (ratio ~0.75), random-like 0.032 at ~0.4 (ratio ~0.08; alloc `own.out`, `uni_rand.out`). Scaled to
  today: pure 0.75 x 0.008 = 0.006 (observed 0.018 on 1 event), random-like 0.08 x 0.085 = 0.007, random-like changed
  < 6 h ago 0.08 x 0.46 = 0.037, changed < 24 h ago ~0.018. Predictions from two numbers, not measurements.

### 3.3 What the fleet does today (`simq.py`, read-only replay of `build_tasks` with today's state and config)
- The first CPU slot takes 254 puzzles (every pure / multiplicative puzzle of our parity, plus lineages) and marks
  them busy; slots 2-5 get only the reserved random-like queues and cycle 12-64 puzzles for their whole budget.
  Per launch round: mid_rand 46%, big_rand 37%, lin 10%, conv_pure 5%, conv_mul 3%. The intended shares were 15% and
  30%. Kernels running now (launched before mid_rand): c02 v6 = 7 big_rand tasks for 44 CPU-h, c03 v4 and c05 v3 = 12
  big_rand tasks for 16 CPU-h each: ~70% of running CPU on big_rand.
- The fresh queue is dead: all 29 fresh puzzles are random-like, `skip_classes` contains 'rand', and `build_tasks`
  filters fresh through `busy_k` which includes the skipped class. Launch lines since 7 Dec 08:10 say "0 fresh" (one
  exception, our own scored_0758). alloc's verdict assumed the fresh queue covers recency; for 87% of public events it
  does not.
- The decision to drop random-like (7 Dec replay: 0 recovered in 10 CPU-h on 4 puzzles) had no power: at the public's
  own rate (0.03 per CPU-h at best) it expected 0.3 events. Su-YongAn's lead on those puzzles cost them roughly
  15-30 CPU-h per instruction.

### 3.4 Overheads
- CPU kernels: CPU used = 100% of workers x elapsed in every tasks kernel; compile 0.1-0.2 min. No idle workers.
  A Kaggle "4 CPU" session is 2 cores x 2 threads, the TPU host 112 cores x 2 threads: our CPU-h are thread-hours
  (Su-YongAn's "85 threads" likewise).
- Slots: on 7 Dec we ran 2 of 5 CPU slots most of the day (other projects held the account's sessions, up to 17
  batch sessions listed against a cap of 5); ~210 CPU-h per day delivered of 480. Status polls returned HTTP 429 for
  hours (19:05-20:23 and 11:35-12:20 on 7 Dec), which delays harvest and relaunch.
- TPU: both sessions ended "cancelAcknowledged" early: v1 after 120 min (398 CPU-h kept), v2 after 70 min (228 kept;
  262 thread-hours elapsed, 13% lost in unfinished 1,800-2,400 s runs). v2 waited ~17 h for capacity, v3 has waited
  6 h. Delivered: 3.2 session-hours = 626 CPU-h in two sessions against a nominal 20 h x 224 = 4,480 CPU-h per week.
  The nominal "36k" budget assumed the full TPU quota.
- Latency from a public change to our first pass: refresh up to 1 h + dataset version up to 1 h + next kernel launch
  (4-11 h budgets): 3-8 h, i.e. after the < 6 h window in which the repeat hazard is highest.

## 4. Why no allocation reaches several hundred (question 4)
- Lasting lead = gross yield x P(the public does not reach that length on that puzzle by 28 Jan). Both follow the
  same public hazard h (per puzzle-day): yield ~ 0.08-0.75 x h per CPU-h (section 3.2), survival ~ exp(-h x days left).
  - pure: 0.006-0.018 x ~0.7 = 0.004-0.012 per CPU-h, but the pond holds ~3-4 events per day for the whole world.
  - cold random-like (h 0.03-0.05): ~0.003-0.004 x ~0.3-0.5 = ~0.001-0.002.
  - hot random-like (changed < 24 h, h ~0.23 in the first day then ~0.05): ~0.018-0.037 gross, survival ~6% for a
    gain made today, ~70% for one made in the last 3 days.
  - concentrating on few puzzles to build deep leads: by Su-YongAn's C^0.24 per puzzle (~60 world CPU-h per puzzle
    so far), +1 costs ~70 CPU-h and +5 costs ~1,030; retention rises 0.30 -> 0.76, yield falls 0.0145 -> 0.005:
    the same product (0.004).
- So about 0.002-0.005 lasting instructions per CPU-h for any arm. At the current delivery (~450 CPU-h per day per
  account, two accounts, 51 days = ~46k CPU-h): 90-230. With both TPU quotas fully delivered (~110k): 220-550.
  This matches `research/round9/alloc/PLAN.md` (median final lead 117, 65-203) and the think agent's C^0.24 arithmetic.
- Gains made in the last ~10 days keep ~75%; gains made this week keep ~10% (random-like) to ~45% (pure). Most of
  the final lead will be made after ~14 Jan regardless of what the fleet does before.

## 5. Ranked hypotheses
| # | hypothesis | verdict | evidence |
|---|---|---|---|
| 1 | We spent ~29x less CPU than Su-YongAn, not a similar amount | TRUE, the largest factor | state file 998 CPU-h; "36k" is a nominal budget (think section 5) |
| 2 | Their CPU was spent earlier, on a frontier 2,000-9,000 higher | TRUE | law gives 0.45 per CPU-h at their 1,000th CPU-h; our first 434 CPU-h gave 0.14 on 28 Nov; public pure hazard fell ~40x from 27 Nov to December |
| 3 | Merged gain is not comparable to their yield; followers keep less | TRUE | they kept 1,263 of 4,160-5,450 gross (23-30%); we kept 2 of 63; public strictly below 24 of 30 of our 28 Nov rows by 7 Dec |
| 4 | Today's frontier yields ~0.005-0.01 per CPU-h to any stock-triwalk walker | SUPPORTED | ours 0.0045 (2 events), goodpjw ~0.009, public 46 per day in total |
| 5 | Misallocation costs us ~2x now | SUPPORTED, small in absolute terms | 63% of 7-8 Dec CPU on lin at 0.0035; fresh queue dead for random-like; big_rand at 37-70% on the lowest-hazard band |
| 6 | Restarting from the public program kills yield | REFUTED | Su-YongAn runs 20-180 s jobs from the incumbent; public steps descend from the previous public program (Jaccard 0.655) |
| 7 | Long continuous private lineages are their secret | REFUTED by their own text | "fresh builds walked down: 0 wins in 54", "recombining all stored programs: incumbent already shortest on 1,000 of 1,000", lineages capped at +1 |
| 8 | Our runs are too long (180-1,800 s vs 20-180 s) | UNRESOLVED, low prior | two outside measurements say flat per CPU-h; our split 1 vs 1 event |
| 9 | Kernel overhead (idle, compile) | REFUTED for CPU kernels, TRUE for delivery | 100% CPU use inside kernels; but 2 of 5 slots and 3.2 of 40 TPU quota hours delivered |

## 6. Faults found (cheap, each worth tens of instructions at most; the coordinator decides)
1. `kaggle/queues.py` `build_tasks`: the fresh filter uses `busy_k` (which holds the skipped 'rand' class), so
   random-like fresh puzzles never run. The reserved queues already use `busy0` for this reason.
2. First-slot-takes-all: slots 2-5 get only reserved queues and cycle a dozen puzzles. Either split the non-reserved
   queues across slots (for example puzzle number % number of slots) or stop treating a running kernel's puzzles as
   busy (runs are independent seeds; a duplicate find costs nothing at 0.005 per CPU-h).
3. `big_rand` share: 0.3 intended, 37-70% realised, 0 wins in 22 CPU-h harvested + ~80 CPU-h running. Its own kill
   test (< 0.005 merged per CPU-h after 100 CPU-h) will be decidable at the next harvests; public hazard by length
   says move its share to 100-199.
4. lin arms: 1 win in 285 CPU-h. Cap the lineage queue at ~10% of a kernel and at one first run per lineage.
5. TPU sessions: tasks <= 600 s and a write every 5 min bound the loss at a cut to ~7% (v3 already uses 600 s; its
   20 replay tasks of 3,600 s are lost if the session is cut at 70 min as v2 was). The cause of the early
   cancellations is the largest open CPU question: the TPU quota is 2/3 of the nominal budget.
6. Arms: 33 engine@queue arms cannot be ranked at ~1 event per 150 CPU-h. One engine (tw_anneal) per queue until an
   arm has >= 150 CPU-h.

## 7. Optional A/B (end-game recipe; expected value below the user's bar, stated plainly)
Not recommended as a several-hundred lever: hot random-like gains are the first to be caught, so over the whole period
this is worth roughly +20-50 lasting instructions, most of it in the last 3-5 days. It is the one allocation with a
measured hazard ratio behind it (5-10x inside 6 h), and it is cheap to measure once before the end-game.
- Change (`kaggle/queues.py`, reserved-queue loop in `build_tasks`; coordinator implements): new reserved queue
  `hot_rand` with profile key `"hot_rand": {"min_len": 100, "window_h": 24, "share": 0.7, "engine": "tw_anneal",
  "secs": 900, "order": "recent", "ignore_busy": true}`: candidates = class 'rand', length >= 100, public or own
  change within `window_h` (timestamp `store/public_best.json[k]['at']`, or a new never-popped `s['changed'][k]` set in
  `update_fresh`), newest first, not filtered by busy; the runner cycles them with new seeds. In the same profile
  `big_rand.share` 0 and `mid_rand.share` 0.15.
- Design (one account, <= 24 h): slots elf-c03 and elf-c04 (4 h budgets, so a new list every 4 h) on a profile copy
  `tasks_hot` with that key; elf-c01, c02, c05 unchanged as control. Arm accounting already exists
  (tw_anneal@hot_rand). ~190 CPU-h on the arm in 24 h if both slots stay up.
- Prediction: 0.018-0.037 per CPU-h (3-7 events in 190 CPU-h) vs 0.005 for the control (1 event per 190 CPU-h).
- Kill rule, fixed now: after >= 150 CPU-h of tw_anneal@hot_rand, kernel gain <= 2 -> KILL (P(<= 2) = 6% if the true
  rate is 0.04; P(>= 3) = 4% if it is 0.005). >= 5 -> keep the queue but only switch it on for the last 5 days
  (and on the TPU portfolio part P then). 3-4 -> one more 24 h.
- Also record for every hot_rand win the time until the public reaches the same length (the ledger has it): that is
  the retention number the end-game plan lacks.

## REPORT
- Verdict: **KILL**. No fleet change is supported that is worth several hundred instructions by 28 Jan.
- The premise is wrong in one number: fleet CPU spent is 998 CPU-h (36k is the nominal budget to the deadline).
  Su-YongAn spent ~29x more, starting two weeks earlier at yields of 0.2-1.0 per CPU-h, and kept 23-30% of 4,160-5,450
  gross gains because nobody else held their lineages. Our campaign-average gross yield (0.07-0.14) is the same order
  as theirs (0.15-0.19).
- Today's frontier: ours 2 gains in 449 CPU-h on 7-8 Dec (0.0045 per CPU-h), goodpjw ~0.009 per core-h, the whole
  public 46 per day. The remaining gap to the best claim (0.03) is 2-6x and is mostly allocation: 63% of that CPU went
  to the lineage arms (1 win in 285 CPU-h), the fresh queue is dead for random-like puzzles (87% of public events),
  and the reserved big_rand queue takes 37-70% of the CPU kernels on the lowest-hazard band.
- Su-YongAn's process is ours (20-180 s jobs from the incumbent, changed programs first, lineages capped at +1);
  restarting from the public program is how the public's own steps are made. Not a lever.
- Lasting lead per CPU-h is ~0.002-0.005 for every arm (yield and catch-up both follow the public hazard): 90-230
  instructions at today's delivery to the deadline, 220-550 only if both accounts deliver their full TPU quota
  (~110k CPU-h). The only route to several hundred is delivered CPU, mostly after ~14 Jan; TPU sessions currently
  deliver 3.2 of 40 quota hours (cancelled at 70 and 120 min, cause unknown).
- Faults worth fixing anyway (section 6): fresh filter excludes 'rand'; first slot takes all pure work; big_rand share;
  lin share; arm count.
- Optional A/B (section 7), below the bar and said so: `hot_rand` reserved queue (random-like >= 100, changed < 24 h,
  newest first) on elf-c03/c04 for 24 h; kill at <= 2 kernel gains in >= 150 CPU-h; if it passes, use it in the last
  5 days only.
- CPU used: under 1 CPU-minute (Python over existing logs). Files: `research/round13/yield/NOTES.md`, `hist.py`,
  `kout.py`, `catchup.py`, `fresh.py`, `repeat.py`, `simq.py`, `hist.pkl` (store history cache, regenerable).
