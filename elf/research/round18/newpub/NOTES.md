# Round 18 - newpub: public forensics 23 Dec 16:45 to 25 Dec 15:31 UTC, silver-line dynamics

Everything here was written under `research/round18/newpub/`. Nothing outside it was changed, nothing was submitted,
launched, posted or committed. Kaggle API: **33 calls of the 40 allowed**, all answered 200, all between 15:31 and
15:40 UTC (none between :05 and :30; log in `data/api_calls.log`), plus one plain HEAD request to www.kaggle.com to check
the clock. Local compute: **1.45 CPU-h** of the 2 allowed, 1 process, nice 10 (section 3).

## 0. Verdict

1. **No new engine appeared since round 17 and nothing new uses a GPU, but moranzavdi's `vsa` (Apache 2.0, CPU) is
   the first open engine we have seen shorten a 200+ record from the record.** Its own list grew from 14 to 44
   instructions in about 49 h (about 15 a day, compute not stated), 12 of them at 5 to 7 instructions per target
   where slowcool finds nothing, none at 200+ (its queue stops at 130, or 220 for gap puzzles). In my controls (one
   standard run each, section 3) it **found a valid 205 for scored_0217 from the 206 record in 0.71 CPU-h** (the
   public later reached 203; 67 values out, 66 in, so a real restructuring) and found nothing on scored_0117 from
   181 (its own later find: 177). With round 17 that makes 0 of 16 runs on in-cell and 150-199 puzzles and 1 of 1 at
   200+. It does not beat slowcool in slowcool's cell. At 200+, where slowcool returns no program at all, one hit on a
   puzzle known to be improvable is a working positive control, not a rate.
2. **The lead for 200+ is not a new engine, it is a run length.** mansiaggarwal88 (notebook of 24 Dec, 8,757 logged
   runs, 970 core-hours) runs **fleongg's engine, the one we have, in 5-minute single-core runs** and reports on
   programs of 200+: **9 runs below their best in 449 runs / 39.6 core-h on 4-core Kaggle CPU sessions = 0.23 per
   core-hour** (95% interval 0.10 to 0.43), and 105 more runs (23%) that tied it, so the engine does return valid
   48-register programs at 200+ when the run is short. Our fleet has 0 valid seeds at 225+ and 20% at 200-224 at
   T 3,600 s. If that carries over, one kernel-day (about 60 CPU-h) on the 120 records of 200+ is worth about 10
   instructions (4 to 19), nearly all private, because the public finds only about 2 a day there. This is the only
   thing found in this round that is worth more than slowcool's 0.06 per CPU-h, and it needs no new code. It is
   somebody else's log, not our measurement: it needs our own positive control (section 5, item 1).
3. **Silver.** The line's lead over the public frontier is a sawtooth: it grows 10 to 25 a day between batch releases
   and collapses at each one (17 Dec 41 -> 21, 19 Dec 47 -> 17, 22 Dec 76 -> 11). It is 51 now and growing 11 to 15
   a day; ours is 35 and falling. Over 11 days 95% of the line's movement was public releases; over the last 65 h
   74%; over the last 25 h 66%. To regain silver in 3 days and hold it with no further batch release we need about
   **18 net private instructions a day, about 25 gross** (our lead erodes about 7 a day); to hold after that about
   13 net, 20 gross. We make about 2. A batch release that lands outside our puzzles would do in one hour what we
   cannot do in a week (22 Dec did exactly that); we do not control it.

## 1. Attribution of the store's gains, 23 Dec 16:45 to 25 Dec 15:18 UTC (46.5 h)

Method: `scripts/attrib.py` walks the 23 revisions of `store/best.json` after 23 Dec 16:45 (git, read only) and
records every drop: **51 events, 61 instructions** (`data/events.json`). Store 123,815 -> 123,754.

### By store tag (the file our refresh read first) and size band of the record before the drop

| tag | under 150 | 150-199 | 200+ | total | 23 Dec | 24 Dec | 25 Dec |
|---|---:|---:|---:|---:|---:|---:|---:|
| pub:goodpjw2008 (dataset) | 10 | 8 | 3 | 21 | 5 | 13 | 3 |
| pub:royalacecat (fusion-frontier, CC BY 4.0) | 6 | 11 | 1 | 18 | 3 | 13 | 2 |
| pubnb:sefacicek46 hyperwalk notebook | 1 | 3 | 0 | 4 | 4 | | |
| pub:viktorbarbarich | 2 | 2 | 0 | 4 | | 4 | |
| pubnb:goodpjw2008 notebook | 4 | 0 | 0 | 4 | | 4 | |
| pubnb:siemmebrahtu merge | 2 | 1 | 0 | 3 | 3 | | |
| pub:ozertuu | 1 | 0 | 0 | 1 | | 1 | |
| pub:sefacicek46 (dataset v520) | 0 | 1 | 0 | 1 | | | 1 |
| pubnb:moranzavdi | 0 | 1 | 0 | 1 | | | 1 |
| **public, all** | **26** | **27** | **4** | **57** | 15 | 35 | 7 |
| OWN (teammate slowcool: 0363, 0756, 0481, 0275) | 3 | 1 | 0 | 4 | 1 | 3 | 0 |
| **all** | 29 | 28 | 4 | 61 | 16 | 38 | 7 |

Per day: public 29, own 2.1. The 200+ band got 4 instructions on 2 puzzles (0217 206 -> 203, 0258 255 -> 254) out
of 26,916: the public is nearly silent there.

### By origin

The tags above name the relay, not the finder. royalacecat, sefacicek46, siemmebrahtu, ozertuu, prvsiyan, dennis6886
and leoprovorov are merges with no finds of their own in this window (their own notebooks say so, section 2). Who
found what, from the authors' own ledgers:

| origin | instructions in the window | evidence | code public? |
|---|---:|---|---|
| moranzavdi (`vsa`, CPU) | about 30 (own list 14 -> 44) | `OUR_PROGRAMS` in notebook v44: 25 puzzles, 44 instructions | yes, Apache 2.0 |
| goodpjw2008 (GPU rebuild) | about 20 (their daily log: 5, 12, 3 on 23-25 Dec KST) | `GAP_STORY` in the notebook | no (CUDA private) |
| gamerdsinghvi | 14 (ozertuu's ledger, first carrier) | programs only, "no optimizer is run here" | no |
| xaxipirulazo (`pulir`, GPU) | 3 to 4 | ozertuu's ledger, notebook v10 | yes, Apache 2.0 (= our gpud2) |
| viktorbarbarich (`lns.cpp` v3) | about 4 | store tags | yes, Apache 2.0 (known since round 14) |
| not traced | about 10 | | |

ozertuu's `credits.json` moved by 83 instructions between 23 Dec 13:34 and 25 Dec 15:26 UTC, the same as goodpjw's
public frontier (123,872 -> 123,789). Our store took 57 of them; the other 26 were on puzzles where we were already
at or below the new public length (18 of moranzavdi's 25 puzzles are in slowcool's cell).

moranzavdi's 44 by band: under 150: 33 on 19 puzzles; 150-199: 11 on 6 puzzles (0117 181 -> 177, 0508 176 -> 174,
0628 196 -> 194, 0257, 0273, 0875); 200+: 0. By instructions per target: 18 puzzles / 32 instructions under 5 (slowcool's cell), **7 puzzles / 12
instructions at 5 to 7 per target** (0117 -4, 0508 -2, 0628 -2, 0242, 0257, 0273, 0875), the class where our
slowcool passes returned 1 gain in 85 CPU-h.

## 2. Per source: method, code, licence, rate, classes

| source | what it is now | code / licence | rate (own finds) | classes hit | 200+ |
|---|---|---|---|---|---|
| **moranzavdi** `santa-2026-o-engine-log` v44 | own value-set annealer `vsa.cpp` + register scheduler `sched.cpp`; since v23 only a target-picking weight changed (chains of 5+ steps picked twice as often on programs of 118+) | in the notebook, Apache 2.0 (Kaggle notebook) | about 15 a day, compute not stated (the notebook itself runs 2 minutes) | 97-196 instructions, gap puzzles weighted 8x; pool capped at 130, at 220 for gap puzzles | 0 finds; the engine has builds for up to 320 values |
| **goodpjw2008** gap-guided GPU rebuild (v at 123,789) + dataset v1209 | unchanged: triwalk + exhaustive GPU rebuild in two shapes, gap-guided queue | CUDA private; dataset (Apache 2.0) still ships the 25 Nov triwalk | 5 to 16 a day on one machine (GPU 86 finds in 28,789 runs since 17 Dec; CPU annealing 5 in 15,506) | all sizes under 200 | CPU annealing at 200+: 0 shorter in 1,792 runs in 7 days; they write "making the walk register-aware is what we are working on next" |
| **royalacecat** fusion-frontier v77 (CC BY 4.0) | pure hourly merge of 8-16 public outputs; its own "equal-step splice" recombination: 0 gain in every version (200,000 to 420,000 trials each) | no engine | 0 | relay only (it was simply the first file our refresh read on 18 instructions) | relay |
| **sefacicek46** hyperwalk dataset v523 + 3 notebooks | merge; `hyperwalk.cpp`, `co_beam.cpp`, `mega_lns.cpp`, `rb_wrs.cpp` in the dataset are the files rounds 9, 12 and 14 already listed; the notebooks run it 4 s on 4 puzzles; the text is stale (still says 124,481) | Apache 2.0 (LICENSE file) | own finds ever claimed: 2 (0853) | relay | - |
| **xaxipirulazo** grinch notebook v10 + lineage bank v11 | unchanged (`pulir`, = our gpud2); 1 more own program since round 17 | Apache 2.0 | 3 to 4 in 2 days | 100-180 | none |
| **viktorbarbarich** | `lns.cpp` v3 (cut a cone, regrow with up to 3 new values); restarts whenever a better public file appears | Apache 2.0 (notebook), datasets CC0 | about 2 a day | 96-162 | none; two published value sets at record -1 (0450, 0470) that do not fit 48 registers |
| **ozertuu** | merge with a ledger (`credits.json`, 116 sources) | Apache 2.0 | 0 | relay | relay |
| **gamerdsinghvi** triwalk-live-annealing | programs only, no engine, no method text | Apache 2.0 (LICENSE in output) | 14 in 2 days | 100-190 | 0217 not theirs; none seen |
| **leoprovorov** cut-regrow, engine-race | viktorbarbarich's `lns.cpp` v3 and triwalk, 20 s per program on the freshest public programs; `OURS = {}` | Apache 2.0 | 0 now | - | - |
| **prvsiyan** santa-is-not-happy v264 | merge; "our own search has not beaten the public best on any puzzle yet" | Apache 2.0 | 0 | relay | relay |
| **mansiaggarwal88** 970-core-hours (new, 24 Dec) | a yield log of fleongg's engine in 5-minute runs; publishes only a merge of three public datasets, not its own finds | notebook Apache 2.0; no engine code of its own | 59 successful runs in 970 core-h, kept private | see section 2.1 | **9 at 200+** |
| ik786786 where-to-spend (new, 25 Dec) | statistics on the public log: 91% of the savings of 4-25 Dec came from the 430 programs above 125 instructions; above 200 about 1.0 per 100 instructions against 2.8 at 126-150 | - | - | - | - |
| jinusun register-wall-atlas v288 | merge + register analysis; exact CP-SAT recombination found 255-value sets for 0129 that need 49 registers | Apache 2.0 | 0 | - | analysis only |
| omralinovtllama 20-dead-ends | 20 measured dead ends (all known to us: local rewrites, constructors, rematerialisation) | - | 0 | - | - |
| darainbrit Rust solver, akashkushwaha1092 Horner solver (new) | from-scratch solvers at 171,091 and worse | - | 0 | - | - |

New in the last 48 h, checked and empty: akibshaikh07 "value fusion" (C++ recombination, no gain reported),
kalidenaiarys register rewrites (rescheduling, no length change), siemmebrahtu (merge with a changelog), sharad9369
(about 12 forks of other notebooks every few hours, merges). The two length files that were updated on 25 Dec
(shengxianzheng 123,792, tuncaymamedov 123,796, both CC0) are nowhere below our store and nowhere below the public
frontier: **the published gap map is empty today** (round 17: 58 puzzles / 81 instructions, since closed by the public).

### 2.1 mansiaggarwal88: fleongg's engine in 5-minute runs

Notebook `mansiaggarwal88/santa-2026-970-core-hours-what-finds-steps` v4 (read in full, `dl/nb_mansi/`). "Each run
starts from the best program I had at that time and lasts 5 minutes on one core"; the engine "is by fleongg
(Apache-2.0)". A find = a run that ended below the best program they had (public merge plus own), so the counts are
private finds against roughly the public frontier of 21-24 Dec. Their embedded table (`LOG`), CPU = 4-core Kaggle
sessions, TPU = the 224-core host:

| machine | start | band | runs | below | tied | instructions | core-h | per core-h |
|---|---|---|---:|---:|---:|---:|---:|---:|
| cpu | fresh (shorter in the last 60 h) | under 100 | 132 | 0 | 5 | 0 | 11.0 | 0 |
| cpu | fresh | 100-149 | 621 | 9 | 48 | 10 | 51.8 | 0.19 |
| cpu | fresh | 150-199 | 900 | 15 | 154 | 18 | 75.0 | 0.24 |
| cpu | fresh | **200+** | 198 | 5 | 52 | 5 | 16.5 | **0.30** |
| cpu | record (older) | under 100 | 114 | 1 | 10 | 1 | 10.2 | 0.10 |
| cpu | record | 100-149 | 191 | 1 | 32 | 1 | 16.8 | 0.06 |
| cpu | record | 150-199 | 982 | 4 | 105 | 4 | 89.7 | 0.045 |
| cpu | record | **200+** | 251 | 4 | 53 | 4 | 23.1 | **0.17** |
| cpu | slow, 40 min | all | 546 | 5 | 132 | 5 | 333 | 0.015 |
| tpu | fresh | all | 2,304 | 14 | 179 | 15 | 192 | 0.078 |
| tpu | record | all | 612 | 1 | 84 | 1 | 51 | 0.02 |
| tpu | both | 200+ | 187 | 0 | 34 | 0 | 15.6 | 0 |

And by the number of earlier runs of the same program (finds / runs): fresh 0 earlier: 8 / 269 (3.0% per run, 0.36
per core-h); 1-2: 13 / 505; 3-5: 8 / 689; 6-11: 8 / 1,138; 12-23: 4 / 1,303; 24+: 6 / 1,958. Record: 3 / 148,
4 / 277, 3 / 379, then 2 / 2,091.

What it says for us:
- **200+ on 4-core sessions: 9 below in 449 runs, 39.6 core-h, 0.23 per core-h** (Poisson 95% 0.10-0.43), and 23% of
  the runs tie the start. So with a 5-minute cooling the same engine produces valid 48-register programs at 200+.
  Our fleet statistic (80% None at 200-224, 100% at 225+) is for T 3,600 s, where the walk spends an hour far from
  any schedulable set. The TPU row (0 of 187) is on programs with 12 or more earlier runs.
- The yield sits in the first few runs of a program and is gone after about 12 (fresh: 3.0%, 2.6%, 1.2%, 0.7%, 0.3%
  per run). Summed over the first 12 runs of a fresh program that is about 0.16 instructions for 1 CPU-h. Our pass
  takes 0.26 instructions for 4.4 CPU-h from a fresh in-cell record. We are short of targets, not of CPU, so the long
  pass is the better use of a fresh in-cell record; the short run is better where the long pass returns nothing
  (200+) and for latency (minutes, not 8 hours; 4 of our 16 P gains were lost to the public mid-run).
- Their "slow, 40 min" row (0.015 per core-h) and "record" rows at 100-199 (0.05) are our numbers too (T 900 s
  pre-pass on old records: 0.019; repeats: about 0). Nothing new under 200.
- Caveats: one person's log; "fresh" on 22-24 Dec meant azusa's release, which had just replaced 146 programs of
  150+; a find counted against their best of the time, not today's frontier; they do not say which seeds or which T
  options the 5-minute run uses beyond the run length.

### 2.2 Why teams at the line gain privately

Leaderboard movement confirms that this is what the field does (section 4.2): two thirds of the teams around the line
gained on the public in the last 16 h, a median of 4 instructions each. The methods in use are public (fleongg's
engine, vsa, lns v3, triwalk forks) and all of them pay on fresh records only, so each public release starts a race in
which every team that runs a short search on the changed programs keeps what it finds. We run the same race with a
4.4 CPU-h pass and an 8 to 11 h harvest delay.

## 3. Engines: positive controls run in this round

Nothing new and runnable appeared since round 17, so the controls went to the two open questions about `vsa` v44
(Apache 2.0, source extracted from the notebook to `x/moran_src/`, read for I/O first: stdin / stdout only, standard
headers, `getenv` for tuning only; compiled to `bench/bin/`): does its scheduler handle 200+ value sets, and can the
engine re-find known improvements at 150-199 and at 200+? Kill tests, written before the runs:

- **K1 (scheduler at 200+).** `sched.cpp` gets the value set of each of our 120 records of 200+ (sets known to fit,
  without their order), 10 CPU-s each. Pass = at least 90 of 120 (75%) scheduled into 48 registers and accepted by
  our `common.check` at the record length.
- **K2 (engine at 150-199).** scored_0117 from the 23 Dec 16:18 store (181; vsa itself later reached 177, the public
  174). One standard run by the author's recipe (600 x (n/100)^2 = 1,966 CPU-s, hot start 1.0, cold end 0.1, rebuild
  share 0.4, age 10). Pass = a valid program shorter than 181.
- **K3 (engine at 200+).** scored_0217 from the same store (206; the public later reached 203). One standard run
  (2,546 CPU-s, same settings). Pass = a valid program shorter than 206.

One run each is all the budget allows (2 CPU-h, 1 process); a miss on K2 or K3 says little, a hit says a lot.

### Results

**K1: passed, 95 of 120 (79%).** `bench/sched200.jsonl`, 378 CPU-s in all.

| record | puzzles | fitted in 10 s | of these in under 1 s | not fitted |
|---|---:|---:|---:|---:|
| 200-224 | 61 | 56 | 51 | 5 |
| 225-249 | 43 | 28 | 18 | 15 |
| 250-299 | 16 | 11 | 2 | 5 |
| all | 120 | 95 | 71 | 25 |

Every fitted program has the record length and passes `common.check`. The 25 misses ended at a peak of 49 (9 sets),
50 (7), 51 (3), 52 (5) and 54 (1) registers after 10 s, on sets that do fit (our record programs are the proof). So
`sched.cpp` (60 lines; it anneals the order and the recipe of every value) is quick on most 200-224 sets (51 of 61
in under a second) and fails a third of the time above 225 within 10 s. It is a usable second scheduler for value
sets that slowcool's own scheduler rejects, not a solution: the sets a walk produces at 200+ are harder than the
record sets tested here. This is input for bigreg, not a result on its own.


**K2: failed.** scored_0117 from 181: 1,963 CPU-s, 230 million events, no value set below 181 (`min 181`).

**K3: passed.** scored_0217 from 206: 2,542 CPU-s, 195 million events, **25 distinct value sets of 205**. `sched.cpp`
(20 s each) failed on the first six (peaks of 50, 50, 51, 50, 51, 50 registers) and fitted the seventh in 0.29 s:
a 205-instruction program, valid under `common.check` (`bench/vsa_runs.jsonl`, field `prog`). Against the 206 start
it drops 67 values and adds 66; its value Jaccard with today's 203 record is 0.43, so it is another lineage, not the
public's route. It is not below today's record and nothing goes to the store.

| control | puzzle | start | targets | per target | CPU-s | sets below start | scheduled | valid program |
|---|---|---:|---:|---:|---:|---:|---|---|
| K2 | scored_0117 | 181 | 31 | 5.8 | 1,963 | 0 | - | none |
| K3 | scored_0217 | 206 | 32 | 6.4 | 2,542 | 25 (all 205) | 1 of 7 tried | **205** |

Reading:
- vsa can walk a 200+ program for 42 minutes and come back with shorter value sets, and one of them fits 48
  registers. Slowcool at T 3,600 s returned None on 8 of 8 seeds on comparable puzzles (0748 212, 0840 213).
- The scheduler is the bottleneck there too: 6 of 7 shorter sets did not fit in 20 s. A better scheduler (bigreg's
  work, or more `sched` time) converts more of what the walk finds. vsa prints every shorter set (`V` lines), so
  sets that `sched.cpp` rejects can be handed to any other scheduler.
- scored_0217 was chosen because the public later found 3 instructions there (it was a 2-day-old program from
  azusa's release), so this says "the engine works at 200+", not "the engine finds 1 per 0.7 CPU-h at 200+". One
  run cannot give a rate; a miss would have meant little, as K2's miss means little on its own.
- With round 17's control (0 of 15 runs on 5 in-cell puzzles) and K2, vsa has not re-found any of its own finds in
  16 standard runs / 4.4 CPU-h below 200. The author's 15 a day therefore costs a lot of CPU or uses starts we do
  not have; below 200 it is not a replacement for slowcool.

CPU used: K1 378 s, K2 1,963 s, K3 2,542 s + 121 s of scheduling, builds and analysis scripts under 200 s: about
5,200 CPU-s = **1.45 CPU-h**, one process at a time, nice 10 (wall 86 minutes, 15:37 to 17:03 UTC; the machine was
shared with bigreg's three processes).

## 4. Leaderboard dynamics

Data: the leaderboard of 25 Dec 15:31 UTC (`dl/lb/`, 7,523 teams); mahdiseddigh's leaderboard history (CC0,
`dl/ds_lbhist/`: snapshots of 19 Dec 22:55 and 24 Dec 23:13 UTC, nothing in between); the silver line of every
hourly pass in PROGRESS.md since 14 Dec; goodpjw's minute-by-minute public frontier (`public_history_ts.csv` in the
dataset, Apache 2.0; KST converted to UTC). Scripts `scripts/silver.py`, `lb.py`, `lb2.py`, `lb3.py`; series in
`data/silver_series.json`, `data/silver_long.json`. Lines now: gold 121,344 (rank 25), silver 123,738 (rank 376),
bronze 123,788 (rank 752), #1 118,811. We are rank 431 at 123,754.

"Lead" below = public frontier minus score = the private instructions a team holds.

### 4.1 The silver line against the public frontier

| UTC | silver | public frontier | line's lead | our store | our lead |
|---|---:|---:|---:|---:|---:|
| 14 Dec 22:18 | 124,449 | 124,463 | 14 | | |
| 16 Dec 14:18 | 124,407 | 124,435 | 28 | | |
| 17 Dec 18:18 | 124,380 | 124,421 | 41 | | |
| 18 Dec 00:18 (after fleongg's release) | 124,303 | 124,324 | 21 | | |
| 19 Dec 02:17 | 124,260 | 124,307 | 47 | | |
| 19 Dec 07:17 (after cosmorin's) | 124,198 | 124,215 | 17 | | |
| 21 Dec 22:17 | 124,075 | 124,151 | 76 | | |
| 22 Dec 22:17 (after azusa's 200) | 123,894 | 123,905 | 11 | 123,852 | 53 |
| 23 Dec 14:17 | 123,841 | 123,872 | 31 | | |
| 23 Dec 17:17 | 123,828 | 123,859 | 31 | 123,814 | 45 |
| 24 Dec 02:17 | 123,800 | 123,833 | 33 | 123,792 | 41 |
| 24 Dec 14:17 | 123,770 | 123,810 | 40 | 123,773 | 37 |
| 25 Dec 02:17 | 123,753 | 123,796 | 43 | 123,759 | 37 |
| 25 Dec 15:17 | 123,738 | 123,789 | 51 | 123,754 | 35 |

Rates (instructions a day):

| window | silver line | public frontier | line's lead (private) | public share |
|---|---:|---:|---:|---:|
| 14 Dec 22:18 - 25 Dec 15:17 (10.7 d) | 66 | 63 | +3.5 | 95% |
| 22 Dec 22:17 - 25 Dec 15:17 (65 h, no batch release) | 58 | 43 | +15 | 74% |
| 24 Dec 14:17 - 25 Dec 15:17 (25 h) | 31 | 20 | +11 | 66% |
| 25 Dec 02:17 - 15:17 (13 h) | 28 | 13 | +15 | 47% |

- The line's lead is a sawtooth. Between batch releases it grows 10 to 25 a day (16-17 Dec +15 a day, 19-21 Dec
  +22, 22-25 Dec +15); each batch release takes most of it back (-20, -30, -65), because the released programs are
  on the puzzles where the teams at the line held their private finds. Net over 11 days: +3.5 a day.
- The public frontier without batch releases moved 43 a day on 23-24 Dec (azusa's programs being polished) and is
  down to 13 to 20 a day now.
- Our lead: 53 -> 35 in 65 h. Own finds since 23 Dec 17:17: 4. So the public took back about 14 of our lead in
  46 h, **about 7 a day (16 to 20% of the lead per day)**: our lead sits on in-cell puzzles of 100-150, exactly
  where vsa, goodpjw's GPU and everybody's short runs work. Composition today (store against goodpjw's
  `public_frontier.csv`): 35 instructions on 27 puzzles, 31 under 150, 4 at 150-199, 0 at 200+; 33 from the
  teammate's slowcool.
- 22 Dec shows what a batch release does: the line's lead fell from 76 to 11 and ours stayed at 53, which put us
  42 inside silver in one hour. Since then the line has rebuilt 40 and we have lost 18.

### 4.2 Who moves the line (team level, 24 Dec 23:13 -> 25 Dec 15:31 UTC, 16.3 h; public moved 9)

Cohorts by rank at the start; "change of lead" = (public - score) at the end minus at the start, so a team that
does nothing loses 9.

| rank on 24 Dec 23:13 | teams | resubmitted | change of lead: q25 | median | q75 | q90 | gained on the public |
|---|---:|---:|---:|---:|---:|---:|---:|
| 100-200 | 100 | 63 | -9 | +7 | +49 | +131 | 57% |
| 200-300 | 100 | 76 | -9 | +12 | +43 | +84 | 71% |
| 300-340 | 41 | 34 | -2 | +5 | +15 | +23 | 66% |
| 340-400 (around the line) | 61 | 50 | -1 | +4 | +11 | +35 | 66% |
| 400-460 | 61 | 53 | 0 | +3 | +8 | +13 | 66% |
| 460-600 | 141 | 125 | -1 | +1 | +9 | +17 | 54% |

The same cohorts over 19 Dec 22:55 -> 24 Dec 23:13 (120 h, public moved 396 with azusa's release): medians -79,
-40, -12, +1, -3, 0. So the typical team near the line nets about nothing over a week that contains a batch release,
and about +6 a day (median; upper quartile +16 a day) on a day without one.

- 24 teams entered the top 376 in those 16.3 h. 11 came from ranks 373-615 (ordinary gains of 30 to 80 on the
  score); **13 came from rank 1,000 or lower** (for example 1,024 -> 355, 1,577 -> 228, 5,006 -> 92): teams that sit
  on a private store and submit rarely, or new merges of several teams. Near the line there are 2.4 to 2.7 teams per
  instruction (27 teams within 10 above the line, 24 within 10 below), so 13 such entries move the line by about 5
  to 6 instructions in 16 h, about half of its private movement; the other half is the +4 median of the incumbents.
- New teams work the other way: the field grew by 114 in 16 h, which moves the silver rank 5.7 places down and the
  line about 2 instructions up.
- 89 of the top 376 have not submitted for 24 h: their lead erodes with every public release, as ours does.
- Distribution today: 801 teams are below the public frontier at all, 459 by 30 or more, 381 by 50 or more (the
  line), 291 by 100 or more, 137 by 500 or more. Median lead by rank: 26-100: 1,273; 100-200: 416; 200-300: 154;
  300-376: 72; 377-450: 38; 451-600: 18; 601-752: 3. There is no cliff at the line: holding rank 376 against a
  field in which the median team gains 6 a day needs a rate, not a one-off.

### 4.3 What we need

- Today: 16 behind the line, which itself gains 11 to 15 a day on the public; our lead loses 2 to 5 a day net (7
  eroded, 2 found). The gap widens about 12 to 20 a day (it went from -3 to -16 in the last 25 h).
- The 16:17 UTC pass (after my download): silver 123,736, we 123,753, 17 outside.
- **Regain in 3 days and hold, no batch release:** net private gain (11 to 15) + 16 / 3 = about 18 a day for 3 days,
  then about 13 a day; gross (before erosion at today's 7 a day) about 25, then about 20. Over the 34 days to 28 Jan
  that is 440 to 510 private instructions net. This is the pessimistic case: a field that never gets another batch
  release.
- **With batch releases every 3 days as on 17, 19 and 22 Dec:** the line's lead oscillates between about 15 and 75.
  A lead of about 75 on puzzles that batch releases do not hit keeps us inside for the whole cycle: that is +40
  from here, plus replacing what erodes. Batch releases so far were on 150+ programs at 5+ per target (azusa: 199
  of 200 on programs of 150+), and they erased leads there; a lead built at 200+ is therefore the most exposed to
  the next azusa-style release, and the most protected from the daily public trickle (2 a day at 200+ against 27 a
  day under 200). Our present lead (in-cell, under 150) is the opposite: untouched by azusa, eaten 7 a day by the
  trickle.
- Gold (121,344, moving about 140 a day since 23 Dec) is 2,410 away and is not reachable by any rate discussed here.

## 5. Recommendations, ranked by expected instructions a day

1. **Short slowcool runs on the 120 records of 200+ (and then the 150-199 records at 5+ per target that never had
   a pass).** One 5-minute single-seed run from the record, 6 to 12 seeds per puzzle, freshest records first; no B
   phase, no long cooling. Expected, if mansiaggarwal88's rate transfers: 2% of runs below the record at first,
   about **10 instructions (4 to 19) for the first 60 CPU-h** on the 120 puzzles, then decaying as tries accumulate;
   every find makes a fresh program, which is the best class (3% per run). Almost all private: the public gets about
   2 a day at 200+. That is 5 to 10 a day for a few days from one or two of the five idle slots, against 2 a day
   from everything we run now.
   - Positive control first (local, about 1 CPU-h): 12 runs of T 300 s on scored_0217 from its 206 program (public
     later 203) and on scored_0258 from 255 (later 254); pass = at least 1 valid program below the start, and at
     least 20% of runs returning a valid program at all. bigreg is measuring the None rate against T in this round;
     use its number instead if it has one.
   - Kill test on the fleet: after 720 runs (60 CPU-h) on 200+ records, fewer than 3 merged -> stop (expected 10; 3
     is the lower 95% bound of a rate half as large).
   - Files: `kaggle/slowcool/sc.py` (`localtest --cool 300`), `kaggle/slowcool/profile_tasks_slowcool_short.json`
     (the T 900 s profile to copy: `cool_s`, `end_repair_s`, `per_kernel`, `resume_above`), `kaggle/queues.py`
     `build_slowcool`, `kaggle/runner.py` class SlowCool. What is missing is a "many short seeds, no B phase" mode
     if the profile cannot express it.
2. **Cut the harvest delay on fresh in-cell records.** The field harvests fresh records in minutes; we queue at 3
   fresh records or 6 h and harvest 8 to 11 h later, and lose about a quarter of the finds to the public mid-run.
   Run the same short profile on every record the hourly refresh lowers, in the hour it arrives, before the long
   pass. Expected +1 to +3 a day (round 17 scdata's estimate; mansiaggarwal88's first-run rate of 3% on fresh
   programs supports it). Costs CPU we are not using.
3. **Keep the long slowcool pass for fresh in-cell records** (0.06 per CPU-h, about 2 a day). Nothing public beats
   it there.
4. **vsa on 200+ records** (and, second, on 150-199 records at 5 to 7 per target, where the author's own 12 finds
   are). It passed K3. Before a kernel: a local control of about 4 CPU-h on records not known to be improvable
   plus scored_0258 from its 255 program (public later 254): 5 standard runs; continue only if at least 1 run
   prints a set below the start. Then one trial kernel (44 CPU-h, one standard run of 600 x (n/100)^2 s on each of
   about 50 records of 200-224, shorter sets to `sched.cpp` for 60 s and, when that fails, to bigreg's scheduler).
   Kill test: 0 merged in that kernel -> stop. Expected: unknown; between 0 and 4 for the kernel is my honest range
   (0 to 2 a day per slot). Packaging: a py-driver engine in `kaggle/runner.py` (`run_pydriver`); sources
   `x/moran_src/vsa.cpp.txt`, `x/moran_src/sched.cpp.txt` (Apache 2.0, credit
   `moranzavdi/santa-2026-o-engine-log`); driver `bench/bench.py` (stdin `id limit nstart starts.. ntarget
   targets.. nvals vals..`; argv `secs seed hi lo rb best age`; `-DWW=4` up to 256 values, 5 up to 320). Do not use
   it under 200 in slowcool's cell: 0 of 16 control runs there.
5. **GPU (30 h a week):** nothing new. goodpjw's engine stays private; `pulir` = our gpud2 at 0.05 to 0.2 per
   session-hour. Keep the running gpud2b test and its kill rule.
6. **Do not** build anything on the published length files (the gap map is empty), on royalacecat, sefacicek46,
   prvsiyan or leoprovorov (merges), or on recombination (royalacecat: 0 gain in several million splice trials
   over 15 versions; xaxipirulazo and jinusun: exact CP-SAT, nothing).

Honest size of it: item 1 is the only candidate for "tens of instructions", and only for a few days until the
tries run out on 120 puzzles; with items 2 and 4 it could bring us to 8 to 15 a day for a while, against the 18 to
25 the line asks for. PROGRESS.md records bigtheory's estimate of about 0.01 per CPU-h for long passes at 200+;
mansiaggarwal88's 0.23 is for 5-minute runs on programs that were 1 to 2 days old, so the two do not contradict
each other, and only our own control decides which one applies to today's records. It narrows the gap and may regain silver after the next batch release; it does not hold silver on
its own to 28 Jan in a field without batch releases. Nothing public found in this round reaches gold.

## 6. Sources and licences

| what | source | licence |
|---|---|---|
| leaderboard 25 Dec 15:31 UTC | kaggle.com/competitions/santa-2026 (API download) | competition data |
| leaderboard history | kaggle.com/datasets/mahdiseddigh/santa-2026-leaderboard-history (v193) | CC0 |
| public frontier time series, `our_programs.csv`, `public_frontier.csv`, notebook | kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs (v1209); kaggle.com/code/goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-123-789 | Apache 2.0 |
| vsa.cpp, sched.cpp, own-program list | kaggle.com/code/moranzavdi/santa-2026-o-engine-log (v44) | Apache 2.0 (Kaggle notebook) |
| 5-minute-run yield log | kaggle.com/code/mansiaggarwal88/santa-2026-970-core-hours-what-finds-steps (v4) | Apache 2.0 (Kaggle notebook) |
| fusion-frontier manifest, versions | kaggle.com/datasets/royalacecat/santa-2026-fusion-frontier-data (v78); kaggle.com/code/royalacecat/santa-2026-live-fusion-frontier | CC BY 4.0; Apache 2.0 |
| hyperwalk dataset and 3 notebooks | kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988 (v523); kaggle.com/code/sefacicek46/{santa-2026-hyperwalk-pollard-rho-lb-123-788, santa-2026-beam-dict-open-frontier-lb-123-788, santa-2026-chronicle-163k-to-123-810-open-source} | Apache 2.0 |
| credits ledger | kaggle.com/datasets/ozertuu/santa-2026-sota-portfolio-programs (credits.json, v298) | Apache 2.0 |
| length files | kaggle.com/datasets/shengxianzheng/santa-2026-per-puzzle-lengths-124322 (v7), kaggle.com/datasets/tuncaymamedov/santa-2026-lengths-tuncaymamedov (v30) | CC0 |
| notebooks read as text | xaxipirulazo/santa-2026-a-gift-from-the-grinch-lb-123-800, jinusun/santa-2026-lb-123-790-register-wall-atlas, omralinovtllama/santa-2026-20-dead-ends-measured-lb-123-790, leoprovorov/cut-regrow-value-set-search-santa-2026, leoprovorov/engine-race-triwalk-vs-value-set-lns, gamerdsinghvi/santa-2026-triwalk-live-annealing-lb-123-788, viktorbarbarich/search-animated-in-3blue1brown-style-123-790, siemmebrahtu/lb-123-788-verified-public-merge-what-changed, ik786786/santa-2026-where-to-spend-your-next-cpu-hour, kalidenaiarys/santa-2026-register-rewrites-lb-123-823, akibshaikh07/santa-2026-lb-123790-merge-value-fusion, ozertuu/santa-2026-public-frontier-lb-123-789, prvsiyan/santa-is-not-happy, darainbrit/elf-calculator-rust-solver, akashkushwaha1092/santa2026-horner-solver | Apache 2.0 (Kaggle notebooks) |

Not used: amitv113/santa-2026-lengths-123796 (licence "Unknown"); the "Other" licensed datasets of
ghazarosbarseghyan91, lucifer19 and georgymamarin (not downloaded). Nothing from nagiss, tkm2261 exp8d or Amin
Ebrahimzadeh was opened. Downloads sit each in their own directory under `dl/`, were read as data with `python3 -I`;
nothing downloaded was executed except the two C++ files of moranzavdi's notebook, read first and compiled into
`bench/bin/`.

## 7. What I did not establish

- Whether mansiaggarwal88's 200+ rate holds on today's records and with our runner (item 1's control is not run
  here: bigreg is running slowcool at short T on 200+ puzzles in this round, and my budget went to vsa).
- vsa's rate at 200+ (one hit in one run on a puzzle chosen for known slack), and how many of the 25 sets of 205
  a stronger scheduler would fit (the sets were not saved, only the program).
- The origin of about 10 of the 83 public instructions, and of the four at 200+ (0217, 0258): they reached us
  through royalacecat and goodpjw's merge; jinusun's changelog credits goodpjw's notebook output for 0258.
- vsa's rate per CPU-h: the author still does not state compute.
- The leaderboard between 19 and 24 Dec at team level (the history dataset has no snapshot in between), so the
  cohort medians for that window mix the azusa release with four ordinary days.
