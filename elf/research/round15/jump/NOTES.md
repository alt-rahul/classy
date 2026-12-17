# Round 15 - the +88 jump of 17 Dec 2026 (direction "jump")

Everything here was written under `research/round15/jump/`. Nothing outside it was changed, nothing was submitted,
launched, posted or committed. Local compute used: see section 4.

## 0. Verdict

**Yes, there is a new method behind the jump. It is public, CPU-only, Apache 2.0, and it runs in our container
(positive control passed: 4 of 4 small puzzles at or below the pre-jump record in 15 minutes each). It is a silver
defence with a short-lived upside. It is not a step towards gold.**

- **Who.** All 88 instructions (56 puzzles) come from one author, **fleongg**: notebook "Santa 2026 | Slow Cooling
  Engine + EDA | LB 124,331" plus dataset `fleongg/santa-2026-slow-cooling-engine-and-programs`, published 17 Dec
  18:07-18:20 UTC. ishankarnick's aggregator took the file 18 minutes later (v1954 124,421 -> v1955 124,331), and
  its own `sources.csv` credits all 56 of our improved puzzles to fleongg.
- **Not one hour of work.** It is about 3 days of one desktop PC (15-17 Dec), released in one file. About 40 of the
  90 came from an older GPU polisher that the author has retired; **about 50 came in the last ~9.5 hours** from the
  new engine on about 150 desktop CPU-hours.
- **The method.** Simulated annealing over value sets in which unused "spare" values play the role of temperature,
  cooled once and slowly, **started from a rough, independent program instead of from the record**, 8 seeds per
  puzzle, weak seeds stopped at 40% of the cooling. About half of the gain (24 puzzles, 50 instructions in our
  diff) is programs that share less than 35% of their values with the previous record (often 1-6%) and are up to 6
  instructions shorter. It is the first public engine that leaves the basin of the public records. Everything round
  14 covered polishes inside that basin.
- **Where it pays.** Structured puzzles with 3.9 to 5 instructions per target and under 150 instructions (129
  puzzles, 16.3k instructions): 1.15 instructions per puzzle tried. Under 3.9 per target (444 puzzles, 40.2k):
  0.39 per puzzle tried. Random-like 60-bit puzzles (5 or more per target, 353 puzzles, 66.5k instructions): the
  engine ends 5.6% above the record and gained 0 in 40 production runs. So it does not touch the class where round
  14 placed most of the gold lead.
- **Yield.** About 0.34 instructions per desktop CPU-hour on 17 Dec (50 in 148.5 CPU-h), against 0.011-0.016 per
  Kaggle CPU-hour for our fleet's record polishing. 20 to 30 times better per hour, while the reservoir lasts.
- **Reservoir.** Extrapolating fleongg's hit rates to the 509 puzzles under 5 per target that they have not tried:
  **about 250 instructions (range 120-350)** still to come off the public frontier, almost all outside the
  random-like class. No correction for the author having picked promising puzzles first, so the true figure is more
  likely below 250 than above.
- **Who gets it.** fleongg's desktop (16-20 threads, about 430 CPU-h per day if it runs around the clock) can make
  one production pass over all 573 puzzles in 2.5 days. Our 5 Kaggle CPU slots (480 vCPU-h per day, about 107
  puzzle-passes) need 5.3 days. We have about half of one public desktop on this engine, before any follower joins.
- **Expected for us by 28 Jan**, if the Kaggle CPU slots run it on the untried puzzles from tomorrow:
  - gross (found by us before it is public): **50-90 instructions in the first week**, then close to nothing;
  - **lasting lead on 28 Jan: 5-25 instructions** (a lead survives only where our best seed beats the best seed of
    a public that has more compute on the same engine);
  - rank: a temporary 50-90 below the silver line, decaying to a few. Without it we stay on the line through the
    hourly merge, as today.
  - Gold is 1,613 away and the gold line fell about 150 per day over 13-17 Dec. Nothing here changes that.
- **How solid.** Attribution, method and the forensics are facts. The yield, reservoir and gross figures rest on
  the author's own tables for one day (127 runs), not on our measurement: our 2 CPU-hour bench confirmed that the
  engine works but found nothing below the current store (section 4). The lasting-lead figure is a judgement.
- **Recommendation.** Worth running only as silver insurance, because it is nearly free to adopt (one C++ file set,
  checkpointing built in, no GPU, no approval needed). Kill test in section 5. If the bar is "meaningful relative
  to gold", it does not clear it.

## 1. Forensics of the +88

Stores: before = git `5f645b6` (124,413, 17 Dec 18:18), after = git `7b66fe6` (124,325, 17 Dec 19:18). Copies in
`data/store_before.json`, `data/store_after.json`. Scripts: `scripts/forensics.py`, `scripts/pairs.py`,
`scripts/anatomy.py`.

- 56 puzzles improved, total 88. Every new program is tagged `pub:ishankarnick/submission.csv`.
- Step sizes: 41 x 1, 7 x 2, 4 x 3, 1 x 4, 1 x 5, 2 x 6 (scored_0045 151 -> 145, scored_0076 134 -> 128).
  Round 14 had 1 step of 6 or more in 252 puzzles; here 2 in 56.
- Timing: ishankarnick v1953 (18:03) and v1954 (18:21) scored 124,421; v1955 (18:39) scored 124,331. One step of
  90 in 18 minutes. Our log shows v1953 with 0 gain at 18:18 and v1957 with 88 at 19:18.

By class and family (`kaggle/queues.py` pclass, `kaggle/families.csv`):

| class | puzzles | ops after | improved | gain | gain % |
|---|---:|---:|---:|---:|---:|
| rand | 459 | 79,162 | 40 | 72 | 0.091 |
| pure | 418 | 42,214 | 16 | 16 | 0.038 |
| small | 123 | 2,949 | 0 | 0 | 0 |

| family | puzzles | ops after | improved | gain | gain % |
|---|---:|---:|---:|---:|---:|
| mixed | 226 | 30,870 | 25 | 47 | 0.152 |
| shared | 369 | 38,245 | 16 | 22 | 0.058 |
| independent | 242 | 44,198 | 10 | 14 | 0.032 |
| multiplicative | 147 | 10,955 | 5 | 5 | 0.046 |
| tiny | 16 | 57 | 0 | 0 | 0 |

By length before: <= 100: 12 puzzles / 16; 101-150: 21 / 41; 151-200: 20 / 28; 201+: 3 / 3.
By value limit: 13 digits 22, 14 digits 13, 16 digits 23, 17 digits 10, 18 digits 8, 10-12 digits 9. The 18-digit
group (224 puzzles, 38.8k instructions, the hardest random-like block) took 8.

Contrast with round 14 (13 Dec): there 98% of the gain was random-like and 83% on programs of 150 or more, 0 on
multiplicative, independent was the largest family. Here the centre of mass is **mixed and shared puzzles of 100-150
instructions**, multiplicative moves for the first time, and independent is the smallest per instruction.

### Value sets: two different populations

- Median Jaccard between old and new value set: 0.42 (round 14: 0.58). Median 50 values removed and 48.5 added.
  **No pair has a small diff**: the smallest is 24 new values (round 14 had 12 pairs with fewer than 10). So there
  is no "one local rewrite" to read off in round 14 style. By step: -1 -> 42 removed / 41 added, -2 -> 51 / 49,
  -3 -> 95 / 92, -4 and more -> 95 / 90 (Jaccard 0.18).
- Split at Jaccard 0.35:

| group | puzzles | gain | families | median length | instr per target |
|---|---:|---:|---|---:|---:|
| own construction (Jaccard < 0.35, down to 0.10) | 24 | 50 | shared 8, mixed 7, multiplicative 5, independent 4 | 116 | 4.48 |
| close to the old program (Jaccard >= 0.35) | 32 | 38 | mixed 18, shared 8, independent 6 | 169 | 5.45 |

  fleongg's own table (`experiments/improved_puzzles.csv`, split at 50% common helpers) says the same: 28 puzzles /
  56 instructions with a construction of their own, 29 / 34 close to the public program, and "part of the right
  group came from an older GPU engine that polished public programs; we have since retired it".
- What changes inside the "own construction" programs (sums over the 24 pairs): helpers 2,130 -> 2,080; helpers
  within 6 bits of the target size (the private tail of single targets) 858 -> 777; mid-size helpers 698 -> 758;
  helpers used 3 or more times 678 -> 698; multiplications 810 -> 770, divisions 78 -> 83. So the shorter programs
  spend less on per-target private chains and more on shared mid-size helpers: a **different toolkit of shared
  helpers**, not a better last step. In the "close" group the shift is the opposite (big 944 -> 1,117, mid 2,171 ->
  2,026), which is the deep-rebuild signature of round 14.
- The two largest steps, scored_0045 (-6) and scored_0076 (-6), share 2% and 5% of their helpers with the public
  records (fleongg's numbers; our Jaccard 0.13 and 0.15). Both are mixed family, 13-14 digit limit, 30-32 targets.

## 2. Attribution and method

### Attribution
- `ishankarnick/santa-2026-frontier-programs` v1958 (Apache 2.0): `sources.csv` names the first source per
  puzzle. All 56 puzzles of our diff: `fleongg`. Its CREDITS.md lists fleongg with 57 puzzles.
- `fleongg/santa-2026-slow-cooling-engine-and-programs` v1 17 Dec 18:07 UTC, v2 18:16 UTC (Apache 2.0, LICENSE file
  included): `submission.csv` (124,331), `credits.csv`, `starts.csv` (rough starts for 68 puzzles), `engine/` (2,370
  lines of C++20), `experiments/` (10 CSV tables).
- Notebook `fleongg/santa-2026-slow-cooling-eda-lb-124-331`: "The 57 programs that took the public frontier from
  124,421 to 124,331 were first published here on 17 December 2026, 18:20 UTC."
- Their `score_history.csv` (local time, about UTC+3): 124,463 on 15 Dec 01:56 -> 124,392 on 17 Dec 04:04 (71 in 2
  days, of which about 22 puzzles from public files; this is the older GPU polisher) -> 124,333 on 17 Dec 15:47
  (59 in under 12 hours, 6 puzzles from public files; this is the slow-cooling production).

### The engine (read in full at the level of structure; `engine/gcg.cpp`, `gc_inc.h`, `walk.h`, `engine.h`)
- State: a set of values closed under "every value has a recipe inside the set". Cost = size of the set. Registers
  are scheduled at the end (`sched2.h`), with a repair walk among equal-size sets if the schedule does not fit
  (`repair.h`).
- "Grand-canonical" annealing: spare values are added at rate s and every removable value is removed at rate 1. An
  exact dependency bit matrix gives the set of removable values, so no removal test fails. s is lowered
  geometrically from 1 to 0.01 in **one** sweep over the whole run (`anneal.cfg`: `shi=1 slo=0.01 shr=0.03`, run
  with `--rb 0.5`: half of the time goes to rebuild moves).
- Rebuild moves: free a value with its private helpers and rebuild it with up to 2 new values (vectorised, AVX2 or
  AVX-512); **near-miss rebuild** for large values: products A*B close to the value plus the small remainder, up
  to 5 new values (`deep=1 h=1 M=200`, CPU, in `deep_inc.h`). A GPU oracle path exists in the source
  (`WITH_GPU`) but its header is not shipped and the author rejected it (table below).
- While cool, "shrink": copy the state, delete everything redundant in many random orders, keep the shortest.
- Production recipe: 8 seeds per puzzle for 25 minutes each, stop all but the best 2 at 40%, plus one short reheat
  (`reheat.cfg`, 240 s) for results 1-3 above the record. Checkpoint and resume are built in (`--ckdir`,
  `--finish`).
- File I/O is limited to the job, output, trace and checkpoint files given on the command line. No network, no
  process spawning (checked by grep and by reading `gcg.cpp` and `gc_inc.h`). Compiles here with
  `g++ -O3 -march=x86-64-v3 -std=c++20 -pthread` in 17 s.
- The **constructor that makes the rough starts is not published**. `starts.csv` has starts for 68 puzzles only.

### The author's own measurements (their tables, not ours)

| test | effect | n | kept |
|---|---|---:|---|
| near-miss rebuild moves, 3.9+ instr per target | -4.23 pp excess (se 0.63) | 28 | yes |
| 12x faster engine, under 3.9 per target | -5.80 pp (1.17) | 19 | yes |
| best of many shrinks | -1.0 pp (0.1) | 47 | yes |
| stop weak seeds at 40% | -0.51 pp (0.15) | 9 | yes |
| GPU deep search instead of near-miss | +0.65 pp (0.43) | 28 | no |
| one long run vs best of 4 short | +0.03 pp (0.62) | 9 | open |
| slow cooling vs plateau walk, 640 s | 7.74% vs 9.73% excess | 47 | - |

Dead ends they list: kicking a record and repairing it (0 of 24 back to record length with 10% of the shared
helpers banned), greedy construction with look-ahead (14-28% longer), CP-SAT recombination of many programs (0 on
22 puzzles), whole annealer on an RTX 4080 (about 16 CPU threads), short weak reheats of records (0 gains in 78
runs), 600 s of near-miss search from 99 long records (3 gains). The last two match our fleet's experience:
**starting from the record is the wrong start**.

Their explanation of the random-like wall: a 57-60 bit target has about 0.009 expected alternative constructions
with 5 new values and about 2 with 6, while its private part in a good program is 2-5 values. "There is nothing
to swap." In four instrumented runs on 60-bit puzzles 79% of the shared helpers survived a whole cooling.

### Yield from `experiments/production_runs.csv` (`scripts/prod.py`)

127 listed runs, all finished on 17 Dec between 07:46 and 15:21 local: 47 runs of 96 min and 80 runs of 25 min.
The 25-min rows are the best 2 of 8 seeds, so their true cost is (8 x 0.4 + 2 x 0.6) x 1,500 s / 2 = 3,300 s per
listed row. Total 148.5 desktop CPU-hours.

| zone (instr per target at the record) | runs | below record | ties | CPU-h | mean excess % |
|---|---:|---:|---:|---:|---:|
| under 3.9 | 43 | 4 | 14 | 53.8 | 0.83 |
| 3.9 to 5 | 44 | 8 | 10 | 51.3 | 1.41 |
| 5 and more | 40 | 0 | 0 | 43.5 | 5.58 |
| all | 127 | 12 | 24 | 148.5 | 2.53 |

By family: mixed 6 below record in 45 runs, multiplicative 4 in 10, shared 1 in 54, independent 1 in 18. By
length: under 150: 11 in 90; 150 and more: 1 in 37.

Per puzzle tried (union of all their tables: 107 puzzles), counting only the "own construction" wins:

| zone | puzzles in the store | ops | tried | own-construction wins | instr | per puzzle tried | % of ops tried |
|---|---:|---:|---:|---:|---:|---:|---:|
| under 3.9 | 444 | 40,169 | 31 | 11 | 12 | 0.39 | 0.38 |
| 3.9 to 5 | 129 | 16,298 | 33 | 13 | 38 | 1.15 | 0.89 |
| 5 and more | 353 | 66,484 | 43 | 4 | 6 | 0.14 | 0.085 |

(74 puzzles with fewer than 10 targets are left out. 5 of the 6 multiplicative puzzles they tried improved.)

Reservoir = hit rate x ops of the untried puzzles: under 3.9: 0.38% x 37,039 = 142; 3.9-5: 0.89% x 12,031 = 107;
5+: 0.085% x 59,451 = 50 (these 4 wins may be lucky). Sum about 300, about 250 without the last zone. Selection
bias (they will have started with the puzzles that looked best) pushes this down; more seeds on puzzles already
tried pushes it up a little. I use **250, range 120-350**.

## 3. Other new public work since 13 Dec

Kaggle API kernel listing for the competition by creation date (300 newest, `dl/api/kl_created_*.json`), minus
the 92 fork-farm notebooks of one account, minus what round 14 read. Dataset side: the versions cache of our hourly
job (94 datasets; the only new ones since 13 Dec with programs or code are fleongg's). 14 notebooks pulled and
their text read:

| who | notebook | what it is | yield |
|---|---|---|---|
| fleongg | slow-cooling-eda-lb-124-331 | **the new method**, section 2 | 90 |
| goodpjw2008 | deep-rebuild-annealing-lb-124-331 (updated) | same GPU deep rebuild as in round 14, CUDA still private | carries the frontier between jumps |
| minoriendou | 124-430-six-steps-48-registers | one target of 0744 rebuilt offline on a GPU with a borrowed value, then 31 values re-walked to fit 48 registers | 1 |
| lijiancheng123 | lb-124-437-seven-rebuilds, rebuilding-0248-0413 | re-derives goodpjw's shorter programs with a MILP over "numerical clues" from the public file + triwalk | 0 new (reconstruction) |
| helloromiro | one-more-slot-one-less-move | one team program (0235, 184 -> 183) released as a graph, search not shown | 1-2 |
| avazaku | elf-calc-register-pressure-search | scheduler (window + band search) that lowers peak registers of goodpjw's graphs | 0 instructions, frees registers |
| provocateur100 | do-you-really-need-49-registers | scheduler study: 142 of 265 programs at the 48 limit brought below it | 0 instructions |
| kalidenaiarys | register-rewrites-lb-124-431 | reschedules goodpjw's graphs, prefix/suffix joins of two programs | 0 new |
| areebbb | beyond-the-frontier-124-423 | C++ rebuild of every target's private chain from all values ever seen: "every value, zero savings" | 0 |
| eldlabl0 | santa-s-not-real | experiment record: budget on the 100 longest programs caught 1 of 35 later savings | no engine |
| coltondowning | slack-is-a-property-of-the-family | length / trivial bound by family (independent 6.9x, multiplicative 3.5x) | analysis only |
| banany338, ramprasadatluri, omralinovtllama, prvsiyan | forks and merges | goodpjw's or triwalk's code re-run, merges | 0 own |

Nothing else new. The scheduler notebooks (avazaku, provocateur100) are useful only if a register-limited engine
needs spare slots; they save no instructions themselves.

## 4. Local bench (1 container core, 2 CPU-hours)

Engine: `bench/bin/anneal`, built unchanged from the dataset source (`g++ -O3 -march=x86-64-v3`). Command as in
their README: `--threads 1 --secs 900 --cyc 900 --rb 0.5 --cfg engine/anneal.cfg`, one seed per puzzle, 900 s
each, `nice -n 10`. Every result re-validated with `common.check` (`scripts/verify.py`): 8 of 8 valid, `miss 0`
in every engine line. Total 2.0 CPU-hours on one core (plus 17 s compile). No GPU involved: the method is
CPU-only, so this is the real engine, not a proxy.

**Arm A - positive control** (`bench/ctl/`): fleongg's own rough starts (`starts.csv`) on four small puzzles where
their file beat the public record.

| puzzle | start | our end (1 seed, 900 s) | public record before the jump | fleongg |
|---|---:|---:|---:|---:|
| scored_0574 | 106 | **92** | 93 | 92 |
| scored_0586 | 90 | 78 | 78 | 77 |
| scored_0276 | 77 | **67** | 68 | 66 |
| scored_0116 | 91 | 80 | 80 | 79 |
| sum | 364 | 317 | 319 | 314 |

Control passed: from starts 16% above the record, one seed of 15 minutes on a container core ends at or below
the pre-jump public record on 4 of 4 (2 below, 2 ties), and reproduces fleongg's length on one. The engine does
here what the notebook says. (These four were picked because they are known hits; this is a control, not a yield.)

**Arm B - starts from our own history** (`bench/hist/`): starts taken from the git store of late November
(`research/round14/frontier/data/store_531da57.json`, the 133,862 store), i.e. rough programs of the *same lineage*
as the public records. Two known hits and two puzzles fleongg has not tried (3.9-5 zone, mixed family).

| puzzle | kind | start | our end (1 seed, 900 s) | record before the jump | record now |
|---|---|---:|---:|---:|---:|
| scored_0574 | known hit | 102 | 93 | 93 | 92 |
| scored_0769 | known hit | 96 | **94** | 95 | 94 |
| scored_0290 | untried | 148 | 142 | 131 | 131 |
| scored_0782 | untried | 149 | 144 | 139 | 139 |

- An old program of ours works as a start: scored_0769 goes below the pre-jump record from it, scored_0574 ties
  it. So we do not need their private constructor for the small puzzles.
- On the two untried puzzles of 130-150 instructions a single 900 s seed ends 3.6% and 8.4% above the record. That
  is what their `seeds_at_40pct.csv` predicts for one seed (scored_0294: eight seeds at 137, 142, 146, 149, 151,
  154, 154, 155 against a record of 137; the 135 came from the best seed). Larger puzzles need the full recipe:
  8 seeds, 25 desktop-minutes, best 2 finished. One puzzle-pass at that recipe is about 2 hours of this container
  core, so a yield measurement on untried puzzles (expected 1.15 per pass at their rate) does not fit in the
  bench budget. **Lasting gain measured here: 0 (nothing below the current store).** The bench shows that the
  engine is real and runnable, not that it pays for us.
- Speed: 137-250 million add events in 900 s, larger puzzles slower. No reference rate is published, so the 0.4
  desktop-thread per Kaggle vCPU used in section 5 is an assumption.

## 5. Feasibility for us

- **Can we run it: yes.** CPU-only, 490 kB binary, compiles with stock g++, AVX2 path works here (the Kaggle CPU
  hosts have AVX2, most have AVX-512: `-march=x86-64-v4` there). Jobs are plain text, output is plain text, and
  checkpoints survive a 12 h session limit. No approval needed (no GPU, no Colab).
- **Cost per puzzle.** Their production pass is 6,600 desktop-seconds (1.83 CPU-h). One Kaggle vCPU is a
  hyperthread; I take 0.4 of a desktop thread, so about 4.5 vCPU-h per puzzle-pass. 5 slots x 4 vCPU x 24 h = 480
  vCPU-h per day = about 107 puzzle-passes per day. All 573 puzzles under 5 instr per target: 5.3 days. The 129
  puzzles of the best zone: 1.2 days.
- **Starts.** The engine wants rough, independent starts and their constructor is private. We have three sources
  to try: `starts.csv` (68 puzzles, all already mined by the author), old store versions from git (+7-16% longer,
  but the same lineage as the public records; bench arm B), and our own constructor's file
  `submissions/submission_own_162003.csv` (independent lineage, about +30%, not benched).
- **Gross yield if we start now.** Untried puzzles under 5 per target: 509, reservoir about 250. fleongg alone can
  pass them all in 2.2 days of full-time running, we in 4.8 days. If the first find on a puzzle goes to whoever
  passes it first and we pick our order at random against theirs, we are first on about 30% of the puzzles:
  **about 75 gross (50-90)**, nearly all in the first week. For comparison the fleet now makes 3-5 gross per day.
- **Lasting lead.** A gain here is a draw from a seed lottery (in `seeds_at_40pct.csv` the best of 8 seeds beats
  the median seed by 1-5 instructions). Whoever runs more seeds on a puzzle ends lower, and the public has more
  seeds than we do: fleongg's desktop is about 2x our whole CPU fleet on this engine, the engine has been
  downloaded 498 times in its first 90 minutes (mostly automated), and the 40-day horizon lets everybody repeat
  every puzzle many times. A lead survives only where our best seed is strictly below everybody's best seed. I put
  that at 10-25% of our gross: **5-25 instructions on 28 Jan.**
- **What it does to the lines.** The public frontier, and with it the silver line, should fall by roughly the
  reservoir (250) over the next 1-2 weeks on top of the normal 40-100 per day. We follow through the hourly merge
  either way. The gold line (122,712) is 1,613 below us and fell 597 in the 4 days since round 14 (150 per day;
  the public fell 155 in the same 4 days including this jump). The gold lead over the public grew from about 1,180
  to about 1,620. This engine cannot close it: the class that holds 53% of all instructions (5+ per target) is the
  one where it measurably fails.
- **One thing it does change in our picture** (speculative, flagged as such): round 14 put the whole gold lead on
  random-like puzzles. Public records on structured puzzles have now been shown to be 0.4-0.9% soft against an
  independent construction with one desktop-day of effort, and 5 of 6 multiplicative puzzles moved. So part of
  the top teams' lead probably sits in structured puzzles too, maybe 300-500 of the 1,613. That part is the piece
  the public is about to collect; it is not a private opportunity for us.

### If the user wants the silver insurance: plan and kill test
1. One Kaggle CPU session (4 vCPU, 12 h = 48 vCPU-h, about 10 puzzle-passes at the production recipe): 10 untried
   puzzles of the 3.9-5 zone, mixed family, under 150 instructions (list: `data/untried_zone_3.9-5.json`), starts
   from the git store of late November, 8 seeds, stop 6 at 40%, 25-minute cooling scaled by 2.5 for the slower
   vCPU.
2. Expected at fleongg's rate: 10 x 1.15 = about 11 instructions, about 5 with selection bias. **Kill at 2 or
   fewer.** Also kill if fleongg or a follower publishes the same puzzles first (check `sources.csv` of
   ishankarnick for new fleongg rows before each session).
3. If it passes: all 5 slots for 5 days on the untried list, best zone first, then stop and go back to the hourly
   merge only. Do not keep it running after the public has passed the same puzzles.
4. No GPU, no Colab, nothing to approve. Cost: the fleet's current 3-5 gross per day for those days.

## 6. Sources and licences

Nothing from tkm2261's ag-santa2026-exp8d datasets, from nagiss re-uploads or from anything naming Ebrahimzadeh was
used. Every pulled notebook and the fleongg dataset were grepped for those names before reading: no hits, nothing
had to be deleted.

| source | licence | use |
|---|---|---|
| dataset ishankarnick/santa-2026-frontier-programs v1958 | Apache 2.0 (API metadata; alexchilton rows CC0) | version notes, `sources.csv`, `CREDITS.md` (programs were already in the store via src/refresh_public.py) |
| dataset fleongg/santa-2026-slow-cooling-engine-and-programs v2 | Apache 2.0 (API metadata + LICENSE file) | README, experiment tables, `starts.csv` (bench arm A), engine source read, compiled and run in the bench |
| notebook fleongg/santa-2026-slow-cooling-eda-lb-124-331 | Apache 2.0 (stated in the notebook) | text |
| notebook goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-331 | Apache 2.0 | text (unchanged method) |
| notebooks minoriendou/santa-2026-124-430-six-steps-48-registers, lijiancheng123/santa-2026-lb-124-437-seven-rebuilds, helloromiro/s26-one-more-slot-one-less-move-lb-124-434, avazaku/elf-calc-register-pressure-search, provocateur100/santa-2026-do-you-really-need-49-registers, kalidenaiarys/santa-2026-register-rewrites-lb-124-431, areebbb/santa-2026-beyond-the-frontier-124-423, eldlabl0/santa-s-not-real, coltondowning/santa-2026-slack-is-a-property-of-the-family, banany338/santa-2026-124-424-explained-triwalk-anneal, ramprasadatluri/santa-2026-parallel-triwalk-lns-optimizer, omralinovtllama/santa-2026-20-dead-ends-measured-lb-124-331, prvsiyan/santa-is-not-happy | Apache 2.0 (public Kaggle notebooks) | markdown text only, nothing run |
| Kaggle API: dataset view (2 calls), dataset download (2), kernel list (3), kernel pull (15) | n/a | metadata |
| our own git history of store/best.json and research/round14/frontier/data/store_531da57.json | ours (programs carry their public tags) | before/after stores, bench arm B starts |

## 7. Files

- `NOTES.md` - this file.
- `scripts/forensics.py`, `scripts/pairs.py`, `scripts/anatomy.py` - section 1.
- `scripts/prod.py` - yield and reservoir tables of section 2.
- `scripts/mkjobs.py`, `scripts/verify.py` - bench job writer and result check (`common.check`).
- `scripts/pull.sh`, `scripts/extract.py`, `scripts/md.py` - notebook pull and text extraction (`python3 -I`).
- `data/store_before.json`, `data/store_after.json`, `data/improved.json`, `data/pairs.json`,
  `data/fleongg_tried.json` (107 puzzles in their tables), `data/untried_zone_3.9-5.json`, `data/hist_starts.csv`.
- `bench/bin/anneal` (built from the dataset source), `bench/ctl/` (arm A), `bench/hist/` (arm B).
- `dl/` - one directory per download: `ds_ishan_v1958/`, `ds_fleongg_v2/` (zip + extracted `x/`), `nb_*/`, `api/`.
