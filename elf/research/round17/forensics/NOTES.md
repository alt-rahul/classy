# Round 17 - forensics of the public gains of 16-23 Dec 2026 (direction "forensics")

Everything here was written under `research/round17/forensics/`. Nothing outside it was changed, nothing was
submitted, launched, posted or committed. Kaggle API: 39 calls of the 40 allowed (34 answered 200, 2 answered 404 for renamed
notebook slugs, 3 answered 429 at 14:36 UTC, after which I made no call for 55 minutes; none between :05 and :30; log
in `data/api_calls.log`), plus one plain HEAD request to www.kaggle.com to check the clock. Local compute: see section 4.

## 0. Verdict

**No lever. Nothing public and runnable is worth hundreds of instructions, and nothing found here beats slowcool's
0.02-0.06 merged per Kaggle CPU-h by a margin we could measure.**

- The week's public gains (16-23 Dec, 526 of the store's 612) came from four kinds of source:
  1. **Batch releases of privately found programs, without code**: azusa 200 (22 Dec), cosmorin about 85 (19 Dec).
     Nothing to run. They reach us through the hourly merge like everyone else.
  2. **fleongg's slow cooling, about 90 (17 Dec)**: public code, we already run it.
  3. **goodpjw2008's GPU deep rebuild, about 10-16 a day**: the CUDA code is private ("like every engine build after
     25 Nov, is not in the dataset"). The dataset still ships the 25 Nov triwalk that we already have.
  4. **Two new public engines with code**, both small: moranzavdi's `vsa.cpp` (CPU, 2 days old, 14 instructions in
     total, about 9 of them new to us on 23 Dec) and xaxipirulazo's `pulir` (GPU, 7 instructions in 34 GPU-hours with
     15 CPU cores per GPU, by their own log). `pulir` is the same upstream as our `gpud2` engine (nagendraadisesha's
     depth-2 kernels on goodpjw's triwalk) with the same probe shapes.
- **Positive control for vsa: failed.** Started from the 22 Dec records of the 5 puzzles where vsa itself later found
  9 instructions, with the author's own recipe, 15 runs / 3.85 CPU-h rediscovered **none** (0 of 5 puzzles, 0 of 15 runs; no run even held a shorter value set). (Slowcool in round 15
  passed the same kind of control 4 of 4 in 15 minutes each.) Section 4.
- **Gap-guided targeting** (goodpjw's new ingredient: other teams publish per-puzzle lengths, so a shorter program is
  known to exist) is real but small: against today's store the 8 CC0 length files show a shorter program on **58
  puzzles, 81 instructions**, of which only 9 puzzles / 10 instructions are in slowcool's cell (under 5 per target).
  goodpjw measures a 1.7x hit rate on gap puzzles for the GPU engine; our own slowcool history shows 0 hits in 15
  passes on gap puzzles against 9% elsewhere (too few to conclude anything, but no sign of a lift).
- **What this means for the slots.** Keep slowcool as is. Two cheap additions are defensible, neither changes the
  picture (section 5): (a) put the 9 in-cell gap puzzles at the head of the next slowcool queue; (b) on Sat 26 Dec
  give the 2x T4 quota to the existing `gpud2` engine on 100-150 instruction puzzles with second-seed and
  other-lineage entries, which is where xaxipirulazo's 5 hits came from; expected 2-6 instructions for the 30 h.
- **Silver.** The public frontier is 123,872 (goodpjw, xaxipirulazo and ozertuu agree, 23 Dec 13:30-15:09 UTC). Our
  store is 44 below it on 28 puzzles (26 slowcool, 1 gpud2, 1 local). The silver line (123,841) is 31 below the public
  frontier, so the teams around it hold about 30 private instructions and gain with every public release exactly as we
  do. Our margin is our private 44 minus their private ~31. It moves only with own finds, and those come at ~10-25 a
  day for us and evidently a little more for them. I found no public method that changes that rate by more than a few
  a day.

## 1. Attribution (store history 16-23 Dec)

Method: `scripts/attrib.py` walks the 193 revisions of `store/best.json` from 16 Dec (git, read only) and records every
drop: 480 events, 612 instructions (`data/events.json`). `scripts/tables.py` groups by the store tag (the file our
refresh read first), `scripts/origin.py` re-attributes each event to the original author using ishankarnick's
`sources.csv` (v of 22 Dec 19:44 UTC) and azusa's `sources.csv`. "intermediate" = a step that was overwritten again
before 22 Dec 19:44, so only the relaying file is known.

### By day and origin (instructions)

| origin | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | total | code public? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| azusa (takuyakataiwa22fb055) | | | | | | | 176 | | 176 | no |
| OURS (slowcool 85, tw 1) | | 1 | 18 | 29 | 16 | 6 | 13 | 3 | 86 | - |
| relayed by ishankarnick, later overwritten | 1 | 40 | 3 | 31 | 4 | 3 | 1 | | 83 | (17 Dec = fleongg; 19 Dec probably cosmorin) |
| goodpjw2008 (own + relayed) | 12 | 8 | 11 | 12 | 11 | 8 | 36 | 12 | 110 | no (CUDA private) |
| ozertuu (aggregator; 19 Dec = cosmorin) | 1 | 3 | | 45 | 7 | 2 | 6 | | 64 | - |
| fleongg | | 49 | | | | | | | 49 | yes, we run it |
| alexchilton (CC0) | 2 | | | | 1 | 3 | 7 | 1 | 14 | no |
| n01else | | | | | | | 8 | | 8 | not checked |
| viktorbarbarich, sefacicek46, leoprovorov, aristophanivan | 1 | 3 | 3 | 4 | | 6 | 1 | | 18 | older engines |
| moranzavdi (direct) | | | | | | | | 4 | 4 | yes |
| **all** | 17 | 104 | 35 | 121 | 39 | 28 | 248 | 20 | 612 | |

Notes.
- goodpjw's 36 on 22 Dec includes 25 of azusa's first 100 that reached us through goodpjw's file one hour before
  ishankarnick's (azusa in total: 200 on 146 puzzles, all re-validated; 176 + ~24 relayed).
- goodpjw's 12 on 23 Dec: 5 are moranzavdi's programs relayed by goodpjw's merge (0363 141 -> 140, 0458 136 -> 134,
  0756 137 -> 135; the lengths match the `OUR_PROGRAMS` table in moranzavdi's notebook). With the 4 that came straight
  from the notebook output (0426 131 -> 129, 0541, 0756 138 -> 137), moranzavdi is 9 of the 20 public instructions of
  23 Dec. The other 7 (0426 -> 128, 0363 -> 139, 0035, 0073, 0083, 0679) are goodpjw's own or relayed from a source I
  did not trace.
- ozertuu's `credits.json` (first-used times per source) dates cosmorin's notebook "santa-2026-world-1-public-exact"
  to 19 Dec 02:53 UTC with 85 instructions; that is the 19 Dec step (45 via ozertuu + 31 via ishankarnick here).
- The public frontier itself (goodpjw `race.csv`, KST days): 124,423 (17) -> 124,315 (18, fleongg) -> 124,203 (19,
  cosmorin) -> 124,175 -> 124,157 -> 124,125 (22) -> 123,872 (23, azusa). Without the three batch releases the public
  moves **18-32 a day**.

### By puzzle class (ipt = record / targets; public and own separately)

| class | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| public, 6+ per target | 7 | 15 | 1 | 18 | 1 | | 170 | 1 | 213 |
| public, 5-6 | 4 | 23 | 6 | 21 | 8 | 8 | 49 | 1 | 120 |
| public, 3.9-5 | 4 | 50 | 7 | 50 | 11 | 13 | 11 | 12 | 158 |
| public, under 3.9 | 2 | 15 | 3 | 3 | 3 | 1 | 5 | 3 | 35 |
| own, 3.9-5 | | 1 | 17 | 26 | 10 | 2 | 8 | 2 | 66 |
| own, under 3.9 | | | 1 | 3 | 6 | 4 | 5 | | 19 |
| own, 5-6 | | | | | | | | 1 | 1 |

By family (all sources): mixed 273, independent 198, shared 126, multiplicative 15. Step sizes: 386 x 1, 69 x 2,
17 x 3, 8 x 4 or more.

Reading: outside the three batch releases, the large random-like class (5+ per target, 66k instructions, where gold
is) moved by **about 10 a day** in public, all of it from goodpjw's private GPU engine. azusa's release is the only
event of the week that moved it, and it came without a method.

## 2. Per source: method, code, licence

### azusa - takuyakataiwa22fb055 (the 200)
- Dataset `takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline` v2, 22 Dec 18:26 UTC, **Apache 2.0**
  (LICENSE.txt included): `submission.csv`, `sources.csv`, `CREDITS.md`, `LICENSE.txt`. **No code, no description of
  a method.** Notebook `takuyakataiwa22fb055/santa-2026-123-910-steps-200-steps-saved` (v2, read in full): a referee
  and SHA-256 checks of the two comparisons, nothing else. The account has this one notebook and this one dataset.
- The release is rationed: exactly 100 instructions in v1 (taken by ishankarnick v2364), exactly 100 more in v2
  (70 puzzles). Round numbers on both steps say the author holds more and chose how much to give. There is no "300":
  the dataset page lists 200 against the reference, 100 against v2364 and 101 against its own v1.
- Where: 199 of 200 on programs of 150+ instructions; 164 at 6+ per target, 36 at 5-6; independent 100, mixed 65,
  shared 35. Steps 104 x 1, 31 x 2, 10 x 3, 1 x 4.
- What the programs look like (`scripts/pairs.py 9b89186 f60f6aa`, 146 pairs): median Jaccard with the previous record
  0.70, median 38 values removed and 37 added; even the smallest diffs (11-12 new values, `scripts/smalldiff.py`)
  re-route several targets at once and are not one private chain rebuilt. That is the signature of a long value-set
  walk from the public record with a strong rebuild move (round 14's "deep annealing" signature, Jaccard 0.58 there),
  not a fresh construction (fleongg's own-construction group had Jaccard under 0.35). The starting programs were
  ozertuu's and ishankarnick's public collections, as CREDITS.md says.
- Runnable by us: no. What it tells us: on 150+ random-like programs a private engine still finds ~1.4 instructions
  per improved puzzle on 146 of the ~330 puzzles of that class (150+ instructions and 5+ per target), i.e. the public
  records there are not at a floor.

### goodpjw2008
- Notebook `goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-123-872` (v123, Apache 2.0 as a Kaggle notebook; read in
  full, `dl/gp_nb/`). Dataset `goodpjw2008/santa-2026-dag-lns-programs` (Apache 2.0; file list in `dl/gp_ds/ds.zip`,
  83 files).
- Method: triwalk annealing plus an exhaustive GPU rebuild of one large value X in two shapes: (2,2) split
  `X = d1 o d2` with each d at most two instructions from the set (from nagendraadisesha's notebook) and a Horner
  chain `X = ((s o c) o b) o a` (from xinzex). Bloom filter on the GPU, exact re-derivation on the CPU.
- **Code: not public.** The notebook says "the CUDA code is ours and, like every engine build after 25 Nov, is not in
  the dataset - the dataset keeps the 25 Nov triwalk build". I checked the zip: `triwalk.cpp` (42 kB, the build we
  have), `elfopt.cpp`, Atakan's and Wang Jakie's sources, drivers, `gpu_lns.py` (a wrapper for Ross Wade's CC0
  `lns_gpu.py`, which is not shipped). Nothing new to run.
- New ingredient since 17 Dec: **gap-guided queueing** (section 3).
- Their own numbers (`GAP_STORY` embedded in the notebook, since 17 Dec 22:20 KST): GPU runs on gap puzzles 8,792 ->
  39 shorter; GPU on other puzzles 12,400 -> 32; CPU triwalk annealing on gap puzzles 4,854 -> 3; CPU on others
  6,773 -> 1. Per day (own finds): 9-16 from 10 to 22 Dec. `anneal_by_size.csv` (last 7 days of CPU annealing): 4
  shorter in 13,723 runs. So their CPU triwalk is dead (as ours was) and the whole output is the private GPU engine,
  about 12 a day on one machine. Each lead lasted 4-11 hours before another public file matched it.
- The "continuous small gains all day 23 Dec" in `our_programs.csv` are mostly a relay of moranzavdi's notebook
  output plus a few own GPU finds.

### moranzavdi - `vsa.cpp` (the only new public CPU engine)
- Notebook `moranzavdi/santa-2026-o-engine-log` v23 (Apache 2.0 as a Kaggle notebook; pulled, `dl/moran_nb/`; the two
  C++ files extracted to `dl/moran_src/vsa.cpp.txt` (356 lines, 46 kB) and `sched.cpp.txt` (60 lines)).
- Method: a from-scratch rewrite of the slow-cooling idea (the author credits fleongg and goodpjw for the ideas):
  value-set annealing with spare values as temperature, exact droppable sets, trial shrinks, a rebuild move with
  near-miss products, and since v15 (23 Dec) a **remainder search** for nested chains `((a*b+c)*d-e)*f`. Runs start
  from the record (or another lineage from xaxipirulazo's bank) at a random temperature 0.6-2.2, cool to 0.1, and the
  last fifth returns to the shortest set found. Standard run = 600 x (n/100)^2 CPU-seconds (17 min at 130
  instructions). Puzzle choice: 45-130 instructions, up to 220 for gap puzzles, gap puzzles weighted 8x.
- Their numbers: "Our engine has saved 14 instructions beyond the public programs of the time" in 2 days (22-23 Dec,
  15 engine versions): 0176, 0193, 0336, 0363, 0426 (-2), 0458 (-2), 0468, 0541, 0644, 0756 (-3). Five of these ten
  puzzles were already lower in our store from our own slowcool (0193 110, 0336 136, 0468 138, 0644 127, 0176 96 public).
  From unrelated starts their runs end 2.8% above the best known length; they do not report compute.
- Code safety: stdin/stdout only, standard headers, no file, network or process calls (grep in section 4). Compiles
  with `g++ -O3 -march=native -std=c++20 -DWW=3` in a few seconds.
- Benchmark: section 4.

### xaxipirulazo - `pulir` (public GPU engine)
- Notebook `xaxipirulazo/santa-2026-a-gift-from-the-grinch-lb-123-871` (Apache 2.0; the earlier titles "Long GPU
  walks" / "Long GPU walks from other lineages" are the same notebook). Dataset
  `xaxipirulazo/santa-2026-frontier-lineage-bank` (**Apache 2.0**, LICENSE and NOTICE included; our refresh already
  reads it): `engine/` (pulir.cpp 52 kB, triwalk_engine.hpp, oracle_cpu.cpp, oracle_gpu.cpp 34 kB, walk.py, judge.py,
  the upstream sources verbatim under `vendor/nagendraadisesha/`), `bank.jsonl` (9,991 programs: the record plus
  alternatives up to 5 longer, chosen for low Jaccard), `findings.json`.
- Method: islands of triwalk (one per CPU core), and between bursts a rebuild move that drops a target with its
  private cone and asks a depth-2 oracle (Bloom filter on the GPU, compiled at run time with NVRTC so no nvcc is
  needed; exact CPU reference; self-test of one against the other) for rebuilds in five shapes with up to six new
  instructions. `engine/CHANGES.md`: "The shapes, the conditions and the order of the probes are nagendraadisesha's".
  **This is the engine we already packaged as `kaggle/engines/gpud2/`**, with better engineering (NVRTC, self-test,
  SIGTERM handling, logs) and three entry kinds: F (record), F2 (record, other seed), O (other lineage from the bank).
- Their measurements (`findings.json`, 22 Dec): 68 runs of 30 minutes with the oracle, 15 islands each = **34
  GPU-hours and 510 core-hours: 5 runs went below the frontier, 7 instructions** (0609 139 -> 136 from an O entry,
  0380 140 -> 138 and 0861 145 -> 143 from F2, 0242 149 -> 148 from F, one more F2). 62 paired controls without the
  oracle: 0. Puzzles: 46-181 instructions, median 136. The winning programs share 24-57% of their values with the
  frontier. Also in `findings.json`: exact CP-SAT crossover and graft tests over the bank, 1,000 puzzles, nothing
  below the record (the same result as our rounds 6 and 13).
- Yield: 0.21 instructions per GPU-hour with 15 cores feeding one GPU; 0.014 per core-hour. A Kaggle GPU session has
  4 vCPUs for 2 T4s, so roughly a quarter of the islands per session: **0.05-0.2 per session-hour**, 2-6 instructions
  for the 30 h weekly quota. Our own gpud2 trial (15 Dec, 9 h, 9 puzzles of 150-179) gave 1, i.e. 0.11 per hour: the
  same number.

### cosmorin (the 19 Dec step)
- ozertuu's `credits.json` credits `kernel:cosmorin/santa-2026-world-1-public-exact` with 85 instructions, first used
  19 Dec 02:53 UTC. Our refresh cache also knows the titles "how-to-hit-124-167-neon-public-exact-lab-x-fable" and two
  "cosmorin reproduction" notebooks by yummyummy. On 23 Dec 15:33 UTC `kernels/list?user=cosmorin` returns an empty
  list: the notebooks are no longer public. Method unknown; no code to read. The programs are in the store through
  ozertuu and ishankarnick (both Apache 2.0).

### Aggregators (no method of their own that matters)
- `ishankarnick/santa-2026-frontier-programs` (Apache 2.0): last version 22 Dec 19:44 UTC (123,907), none since. Its
  own contribution is Wang Jakie's value-graph polish at 20,000 rounds (45 puzzles credited in total, ~0 this week).
- `ozertuu/santa-2026-sota-portfolio-programs` (Apache 2.0): pure merge with a per-source ledger (`credits.json`, 102
  sources); useful as an attribution source, v of 23 Dec 13:34 UTC.
- `alexchilton/santa-2026-rudolph-programs` (CC0): 953 versions, one file; 14 instructions this week.
- `raunakdey07/santa-2026-solver` (Apache 2.0, 22 Dec): a from-scratch solver at 169,463 plus a merge at 124,010. No use.

## 3. Gap-guided targeting (published lengths)

Several teams publish only per-puzzle lengths (no programs). A length below the public record proves a shorter program
exists. goodpjw queues such puzzles 6-15 times more often and moranzavdi weights them 8x.

Files (all **CC0**, each a single static version; `dl/len_*/`): pawekonrad (12 Dec, total 124,305), yashashmathur01
(16 Dec, 124,319), liuzewen123 (19 Dec, 124,053), shengxianzheng (20 Dec, 124,182), mfurkanyumsak (21 Dec, 124,138),
englishpatient (22 Dec, 124,109), firestick (23 Dec, 123,877), tuncaymamedov (23 Dec, 123,898). Not used: amitv113
(two files, licence "Unknown").

Against the current store (`scripts/gaps.py`, output in `data/gaps.json`):

| file | puzzles below our record | instructions |
|---|---:|---:|
| pawekonrad | 28 | 43 |
| liuzewen123 | 17 | 20 |
| yashashmathur01 | 13 | 18 |
| englishpatient | 6 | 7 |
| mfurkanyumsak | 3 | 3 |
| firestick, tuncaymamedov, shengxianzheng | 0 | 0 |
| **union (best of all)** | **58** | **81** |

Union by class: independent 6+ per target 22 puzzles / 29; mixed 5-6: 13 / 22; mixed 3.9-5: 8 / 9; shared 6+: 4 / 9;
independent 5-6: 4 / 4; mixed 6+: 4 / 4; shared 5-6: 2 / 3; mixed under 3.9: 1 / 1. Steps: 44 x 1, 8 x 2, 4 x 3, 1 x 4,
1 x 5.

- The map is small: 81 instructions in total, and 71 of them sit at 5+ per target where slowcool gained 1 in 85 CPU-h.
  In slowcool's cell there are 9 puzzles / 10 instructions.
- The two newest files (23 Dec, 123,877 and 123,898) are nowhere below our store: people who publish lengths are at or
  above the public frontier now. The old files (12-19 Dec) still show gaps because those authors had private finds on
  those puzzles then.
- Does it raise the hit rate? goodpjw: GPU 39 / 8,792 on gap puzzles against 32 / 12,400 on others = 1.7x (their
  figure). Ours (`scripts/gaplift.py` on round 16's `passes2.json`, 572 finished slowcool passes to 21 Dec, gap judged
  from the length files public at the time of the pass): gap puzzles 15 passes, 0 hits, 34 CPU-h; other puzzles 557
  passes, 49 hits (9%), 0.042 per CPU-h. 0 of 15 against an expected 1.3 is no evidence either way.

## 4. Benchmark: moranzavdi's vsa on a positive control

Kill test, written before the run: vsa passes if, from the store of 22 Dec 23:18 UTC (git `7d40184`,
`data/store_7d40184.json`), it finds a program shorter than the start on **at least 2 of the 5 puzzles where the
author's own engine found one in the following 12 hours** (0426 131 -> 129, 0458 136 -> 134, 0756 138 -> 135, 0363
141 -> 140, 0541 49 -> 48), with 3 standard runs each. If it fails, no Kaggle trial: we could not tell a working
package from a broken one, and the yield cannot be far above slowcool's.

Setup (`bench/run.py`): the author's recipe from notebook cell 23: one run = 600 x (n/100)^2 CPU-seconds (1,030-1,193
s for the four large ones, 144 s for 0541), hot start 0.6 / 1.0 / 1.5 for runs 0 / 1 / 2, cold end 0.1, rebuild share
0.4 or 0.65, age 10, engine `vsa3` built from the v23 notebook source (v15 of the engine), every value set below the
start sent to their `sched` (20 s) and the program checked with our `common.check`. 4 processes at nice 10 (the machine
was shared with another agent's 4 processes, so wall time was 1.9x CPU time; the engine counts CPU time).

| puzzle | run | hot start | rebuild share | start | CPU-s | shortest set below start | valid program below start | events |
|---|---:|---:|---:|---:|---:|---|---|---:|
| 0426 | 0 | 0.6 | 0.65 | 131 | 1,029 | none | none | 96 M |
| 0458 | 0 | 0.6 | 0.4 | 136 | 1,109 | none | none | 140 M |
| 0756 | 0 | 0.6 | 0.4 | 138 | 1,142 | none | none | 178 M |
| 0541 | 0 | 0.6 | 0.65 | 49 | 144 | none | none | 36 M |
| 0363 | 0 | 0.6 | 0.4 | 141 | 1,192 | none | none | 152 M |
| 0426 | 1 | 1.0 | 0.4 | 131 | 1,029 | none | none | 175 M |
| 0458 | 1 | 1.0 | 0.65 | 136 | 1,109 | none | none | 78 M |
| 0541 | 1 | 1.0 | 0.4 | 49 | 144 | none | none | 63 M |
| 0756 | 1 | 1.0 | 0.4 | 138 | 1,142 | none | none | 165 M |
| 0363 | 1 | 1.0 | 0.4 | 141 | 1,192 | none | none | 142 M |
| 0426 | 2 | 1.5 | 0.65 | 131 | 1,029 | none | none | 100 M |
| 0458 | 2 | 1.5 | 0.4 | 136 | 1,109 | none | none | 148 M |
| 0541 | 2 | 1.5 | 0.65 | 49 | 144 | none | none | 38 M |
| 0756 | 2 | 1.5 | 0.65 | 138 | 1,142 | none | none | 89 M |
| 0363 | 2 | 1.5 | 0.4 | 141 | 1,192 | none | none | 154 M |

**0 of 5 puzzles, 0 of 15 runs. Kill test failed: no Kaggle trial for vsa.** Raw rows in `bench/pc.jsonl`.

- CPU used: 3.85 CPU-h for the control, under 0.05 CPU-h for the smoke and sanity runs and the analysis scripts.
  Total about 3.9 CPU-h of the 6 allowed.
- The negative is not a broken pipeline (`bench/sanity.py`): told that the record is one longer than the start, the
  engine prints value sets of the start's size for 0541 and 0426, `sched` fits them into 48 registers and our referee
  accepts the programs (49 and 131 instructions). All 15 control runs exited 0 with 36-178 million events each.
- Reading: the author's 9 instructions on these 5 puzzles did not come from a handful of standard runs. With 0 hits
  in 15 runs the hit rate per standard run on puzzles that are known to be improvable is under 18% (95% bound), and
  under ~0.8 instructions per CPU-h; the true figure may be far lower, since the author does not state compute and
  weights these puzzles heavily. For comparison, slowcool's first passes hit 9% of the time per 4.4 CPU-h pass on
  puzzles not selected for being improvable. The control therefore shows no step change (round 15's control for
  slowcool passed 4 of 4 in 15 minutes each), and it cannot rank vsa against slowcool at the 0.02-0.06 per CPU-h
  level. A caveat in vsa's favour: the control did not use the hottest start (2.2) nor other-lineage entries, which
  the author also uses.

Not run: vsa on current records (pointless after a failed control), a local slowcool arm (the fleet has the numbers:
0426, 0541, 0756 and 0878 are running now on c01 with the P layout, due ~17:40 UTC), anything on a GPU (none here;
Kaggle quota returns Sat 26 Dec).

## 5. Ranked recommendation

1. **Keep the five CPU slots on slowcool.** No public CPU engine with a better measured yield exists. vsa is the only
   candidate and it failed its control (0 of 15 runs on its own winning puzzles).
2. **Gap puzzles first in the next slowcool queue** (cost: nothing, they are in-cell puzzles we would run anyway). The
   9 in-cell gap puzzles are listed in `data/gaps.json` (filter: record / targets < 5). Expected: 9 passes x 9% =
   about 1 instruction, perhaps 2 if goodpjw's 1.7x carries over. Kill test: none needed, it is a reordering; record
   hits on gap and non-gap items separately so that the lift can be judged after ~40 gap passes.
3. **Sat 26 Dec, 2x T4, 30 h: run the existing `gpud2` engine** on puzzles of 100-150 instructions (xaxipirulazo's
   hits were at 136-149; our earlier trial used 150-179), two entries per puzzle: the record with a fresh seed, and an
   other-lineage program within +5 (our slowcool kernels already produce these: the cut seeds at record +1 to +5; or
   `bank.jsonl` rank 1+ from xaxipirulazo's dataset, Apache 2.0). Expected 0.05-0.2 per session-hour = **2-6
   instructions for the week's quota**. Kill test: 0 merged after the first 12 session-hours -> stop and leave the
   quota unused; 1 or more -> finish the 30 h. Porting `pulir` instead of `gpud2` buys only robustness (self-test,
   NVRTC); do it only if `gpud2` fails to build on the current Kaggle image.
4. **Do not package vsa.** If the author's notebook keeps producing (it relayed ~9 new instructions on 23 Dec), we get
   those through the hourly merge within the hour. Re-check in 3 days: if their per-day count grows past ~15 and they
   state compute, repeat section 4's control with 20 CPU-h.
5. **Watch list for the hourly refresh** (already covered by notebook listing, no change needed): moranzavdi's
   notebook output, xaxipirulazo's dataset, azusa's dataset (a third rationed release is likely), the length files.

Expected total from 2 and 3: 3-8 instructions in a week. That does not hold a silver margin that fell 29 in 16 hours;
what holds or loses silver is whether the next batch release (azusa-style) lands on puzzles where the teams around
the line already had private programs (then they gain less than we do) or not.

## 6. Files an implementation agent would need

- Queue reorder (item 2): `research/round17/forensics/data/gaps.json` ({"gap": {puzzle: instructions}, "best":
  {puzzle: shortest published length}}), `scripts/gaps.py` to rebuild it after new length files;
  `kaggle/queues.py` `build_slowcool`, `kaggle/slowcool/sc.py`.
- GPU trial (item 3): `kaggle/engines/gpud2/` (gpud2.cu, gpud2_engine.hpp, gpud2_build.sh), the earlier trial's
  request and settings in `kaggle/requests/gpud2_trial.md`, `kaggle/runner.py` (`run_tasks`, `log_engine`),
  `kaggle/ENGINES.md`. For other-lineage entries: the harvested slowcool outputs in
  `store/kaggle_out/`, or `dl/xaxi_ds/ds.zip` -> `bank.jsonl` (fields id, rank, instructions, delta_to_best, value_jaccard_to_best, origin, license_basis, sources,
  program;
  Apache 2.0, credit `xaxipirulazo/santa-2026-frontier-lineage-bank`). If `pulir` is wanted: `engine/` in the same
  zip (build.sh, pulir.cpp, triwalk_engine.hpp, oracle*.{h,cpp}, walk.py, judge.py, NOTICE.md, LICENSE; needs
  `libnvrtc.so.12` or `.13` on the image, T4 = sm_75).
- vsa, if it is ever revisited: `dl/moran_src/vsa.cpp.txt`, `dl/moran_src/sched.cpp.txt` (Apache 2.0 notebook code,
  credit `moranzavdi/santa-2026-o-engine-log`), driver `bench/run.py` (stdin format: `id limit nstart starts..
  ntarget targets.. nvals vals..`; argv `secs seed hi lo rb best age`; output lines `V id n vals..` for sets below
  `best`, last line `E id start n end n best n | ...`; one binary per state width, `-DWW=3` up to 192 values, 4 up to
  256). It would enter `kaggle/runner.py` as a py-driver engine (`run_pydriver`), since it returns value sets that
  need `sched` before the referee.

## 7. Licences and sources relied on

| what | source | licence |
|---|---|---|
| azusa programs and sources.csv | kaggle.com/datasets/takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline (v2) | Apache 2.0 |
| azusa notebook | kaggle.com/code/takuyakataiwa22fb055/santa-2026-123-910-steps-200-steps-saved | Apache 2.0 (Kaggle notebook) |
| goodpjw notebook | kaggle.com/code/goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-123-872 | Apache 2.0 (Kaggle notebook) |
| goodpjw dataset | kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs | Apache 2.0 |
| moranzavdi notebook and engine | kaggle.com/code/moranzavdi/santa-2026-o-engine-log (v23) | Apache 2.0 (Kaggle notebook) |
| xaxipirulazo notebook | kaggle.com/code/xaxipirulazo/santa-2026-a-gift-from-the-grinch-lb-123-871 | Apache 2.0 |
| xaxipirulazo dataset and engine | kaggle.com/datasets/xaxipirulazo/santa-2026-frontier-lineage-bank | Apache 2.0 (upstream nagendraadisesha Apache 2.0, goodpjw triwalk Apache 2.0) |
| ishankarnick sources.csv, CREDITS.md | kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs | Apache 2.0 |
| ozertuu credits.json | kaggle.com/datasets/ozertuu/santa-2026-sota-portfolio-programs | Apache 2.0 |
| raunakdey07 solver (read, not used) | kaggle.com/datasets/raunakdey07/santa-2026-solver | Apache 2.0 |
| length files (8) | kaggle.com/datasets/{pawekonrad/santa-2026-pawekonrad-lengths, yashashmathur01/santa-2026-lengths-124k, liuzewen123/santa-2026-lengths-124053, shengxianzheng/santa-2026-per-puzzle-lengths-124322, mfurkanyumsak/santa-2026-lengths-124138, englishpatient/santa-2026-per-puzzle-lengths, firestick/santa-2026-lengths-123877, tuncaymamedov/santa-2026-lengths-tuncaymamedov} | CC0 |

Nothing from nagiss, tkm2261 exp8d or Amin Ebrahimzadeh was opened; none of the files above names them (grep over every
notebook source and every downloaded file under 3 MB). Downloads sit each in their own directory under `dl/`, were read as data with
`python3 -I`, and nothing downloaded was executed except the two C++ files of moranzavdi's notebook, which I read for
I/O first and compiled into `bench/bin/`.

## 8. What I did not establish

- azusa's and cosmorin's methods (no code, no text; only the diff anatomy for azusa).
- vsa's real yield per CPU-h: the control says "not easy", it cannot separate 0.02 from 0.08 per CPU-h (that needs
  ~75 CPU-h; the budget was 6).
- Whether `pulir` and `gpud2` are behaviourally identical: I compared the description and CHANGES.md, not outputs.
- The four alexchilton / n01else / liuyfu / jinusun engines behind small daily gains: not read (14, 8, 0 and ~9
  instructions this week).
