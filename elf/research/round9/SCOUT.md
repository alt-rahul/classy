# Round 9 scout report: what is new outside since 28 Nov (written 2026-12-07 ~04:30 UTC)

Read-only research. Nothing was posted, submitted, compiled or run from downloads. Raw material (discussion dumps,
notebook sources, dataset zips, my scripts) is under
`/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/scout9/` (`js/pages*.txt`, `nb/`, `ds/`, `tools/`).
"Verified" = I read the source or measured it. "Inference" = my reading.

## Bottom line

1. **No public source holds programs shorter than our store.** I replayed every program file (CSV, JSON, JSONL, xz) of
   20 openly licensed datasets against `store/best.json` with `common.check`: union gain = 1 instruction
   (scored_0238, goodpjw2008 `our_programs.csv`, minutes old; the hourly merge will take it). Verified.
2. **No public engine, notebook, discussion or paper gives a route to 1,450+ instructions.** Every team that describes
   how it got 1-2% under the public frontier describes the same recipe: its own value-set annealer, an archive of
   equal-length variants / separate lineages, and 50-130 cores (some plus GPUs) running for weeks. The best
   documented case (Su-YongAn, about #20 on 30 Nov) measured its yield decaying as a power law to 0.03-0.04
   instructions per CPU-hour.
3. **The top-10 gap is larger and growing, not narrowing** (details in section C). Top 10 is not reachable with
   our current compute and the public engines. This is the main finding; the items in section B are worth tens to
   low hundreds of instructions, not 1,450.
4. What our position is worth today: 125,080 = rank about 282 of 4,776. Silver line (top 5%, rank 239) is 125,073,
   bronze line (top 10%) 125,086. 125,000 would be rank 116, 124,900 rank 88, 124,000 rank 21 (snapshot 7 Dec
   02:00 UTC). Gold is about the top 19-20 (10 + 0.2%). Ties are broken by submission time: 96 teams shared 125,109
   and 53 shared 125,108 on 6 Dec (Amer Sacirovic, discussion 765484).

## A. What changed in the public landscape since 28 Nov

### A1. Leaderboard (verified from `mahdiseddigh/santa-2026-leaderboard-history`, CC0, and the API on 7 Dec)

| Day (22:00 UTC) | #1 | #3 | #5 | #10 | #20 | #50 | #100 |
|---|---|---|---|---|---|---|---|
| 28 Nov | 123,648 | 123,937 | 124,681 | 125,055 | 125,649 | 126,476 | 126,703 |
| 30 Nov | 123,386 | 123,751 | 123,786 | 124,204 | 124,647 | 125,119 | 125,246 |
| 3 Dec | 122,640 | 123,183 | 123,567 | 123,984 | 124,335 | 124,910 | 125,142 |
| 6 Dec | 122,585 | 122,680 | 123,174 | 123,642 | 124,005 | 124,632 | 124,974 |

- #1 (Smart Santa) and #2 (ghostmaxxx) move in lockstep by exactly 11 per day (122,641 -> 122,630 -> 122,619 ->
  122,608 -> 122,597 -> 122,586). Top teams confirmed in discussion 762023 that they submit only enough to stay first
  for the Rudolph prize and hide their real best (KaizaburoChubachi #4, Amin Ebrahimzadeh). The visible #1 is not
  their real score.
- Several top-10 teams have very few submissions: Tufaben #9 (7 submissions), 无风可掇 #7 (12), Shun_PI #11 (25),
  Grinch's Ultimatum #10 (50). wata (#3, an AtCoder Heuristic Contest admin according to Anii) made a first
  submission of 125,180 on 25 Nov, when the public frontier was about 128.2k and #1 was 124.7k.
- Fast risers that started near the public frontier: LeiYi 125,255 (2 Dec) -> 124,005 (6 Dec) in 25 submissions;
  Random Draw 124,901 -> 124,048 in 36 hours (5-7 Dec); Egor Trushin 124,399 -> 124,150 in 36 hours. How is unknown
  (none of them has posted anything).

### A2. Discussions (all at https://www.kaggle.com/competitions/santa-2026/discussion/<id>)

| id | Date | Author (rank) | What it says |
|---|---|---|---|
| 765436, 765054 | 5-6 Dec | Freeman Hui (74th), BarryXu (16th), vishu phalswal, Sahil Singh (77th), JonathanSlomka (17th) | Team-seeking threads with hard numbers. Freeman: own value-graph LNS (exact rebuilds of small target groups, backward search for long private chains, exhaustive exchange, register landing step), 50 vCPUs, 170 below public on 132 puzzles, gains 35/day; finds a shorter program in 10 of 92 first runs on a program version it has not seen, almost nothing afterwards. Merged with vishu (team DANKU, 124,856 measured). vishu: runner around "Catalyst's public engine" (Catalyst is the display name of vibekaggler, so most likely `v21_triwalk_pro.cpp`, Apache 2.0) with crossover, banks of equal-length alternatives, diverse basins; 107 below public on 70 puzzles with 35 vCPUs + TPU sessions (1,000-1,500 core-hours/day). Sahil Singh: pair at 124,699 internal, own C++/CUDA, about 128 cores, 2k vCPUs / 100k core-hours coming in January. BarryXu: 128 cores + 2 RTX 6000 Pro, calls that "limited". JonathanSlomka: solo, CPU only, about 3 million archived solutions including several hundred thousand equal-length ones from different families. |
| 762923 | 30 Nov | Yusuf Pisan | 320 core-hours of triwalk on one converged puzzle (scored_0051): 0. Public improving moves replace about 23 values to save 1; local tools reproduced 0 of 43 such moves; triwalk reproduced 23 of 33 public moves at 180 s. "A freshly changed program pays for its first few walks only." Fresh constructors 5-17% worse. |
| 762837 | 29 Nov | Vicius | Planted puzzles with known answers. Triwalk from a rough start, 70 min: small puzzles reach best known; large ones (94-131 planted instructions) split: 15 of 24 reach best known, often in one sudden drop, 8 stay 1.42-2.02x above. Predictors of public improvement: program size (52% of the longest quarter improved in two days against 14% of the shortest) and recent movement (38% against 20%). |
| 762861, 763287 | 29 Nov - 1 Dec | Yusuke Togashi, Asterios Panoras | 201 of 248 logged public improvements save exactly 1 instruction and swap a median of 37 values. A puzzle that got shorter in one hour gets shorter again in the next hour 11.4% of the time against 0.70% otherwise (16x). The 30 Nov jump (-1,282) was one release (Su-YongAn), whose programs share only about 13% of values with the previous public ones. Togashi's datasets were deleted on 1 Dec. |
| 761295 (comments) | to 6 Dec | Georgy Mamarin, JonathanSlomka | Exact recombination over archives of up to 900 programs per puzzle always proves the incumbent optimal within the union. Of 228 puzzles certified "no shorter splice" on 23 Nov, 221 are shorter now (1,431 in total); the new programs keep a median 33% of the old values. |
| 762871 | 29 Nov | sallygaolinzhi | MILP closure over pooled values: 0 gains on 40 puzzles. |
| 761241, 762203 | 23-27 Nov | Amin Ebrahimzadeh (was #1) | "Merging submissions ... was a mistake", "once you hit 126,000, things get locked", was rebuilding the whole pipeline; CPU, about 3,000 credits. hope1337 (#2): GPU. chris (31st): "a big CPU". |
| 761426 | 24 Nov - 1 Dec | wilan, John Taylor and others | Hardware survey: wilan one 16-core Ryzen; John Taylor: alternate different destroy/rebuild neighbourhoods, keep a diverse set of equal-length ties, re-run at once after a drop (cascades of 1-3 more). |
| 765484 | 6 Dec | Amer Sacirovic | Replays 24 public datasets: one titled 125,232 replays to 175,817. Ties decided by submission time. |
| 765559, 760527, 764433 | to 6 Dec | several | Open questions to the hosts on whether a merge of public Apache-2.0 programs is eligible for prizes. No host answer found. Matters for prizes only. |
| 761545, 761173, 761167 | 23-25 Nov | Amin Ebrahimzadeh, tkm2261, nagiss | Two leaks. Amin's file: not to be used (unchanged). tkm2261's datasets were public by accident; tkm2261 then published a notebook on purpose ("feel free to use it"). nagiss re-uploaded the leaked files: treat those re-uploads as unusable. |

### A3. Notebooks and datasets (all Kaggle notebooks Apache 2.0 unless noted)

| Source | Date | License | What is new | Assessment |
|---|---|---|---|---|
| `suyongan/santa-2026-elf-calculator-125303-programs-notes` + dataset | 30 Nov | Apache 2.0 | The only full write-up from a team near the top 20 (they stopped). 85 CPU threads + consumer GPUs; C++ port of triwalk 2.2x faster; central dispatcher of 20-180 s jobs, bandit over arms; 345 puzzles / 1,263 below public at release. Numbers: equal-length lineage restarts win 1.14% per run and 4.2% on the first run; excess >= 2 never won (0 of 359); run length 20/60/180 s gives the same yield per CPU-hour; yield decays as a power law in cumulative CPU (exponent about -0.76), from about 1.0 to 0.03-0.04 per CPU-hour; GPU window re-synthesis (Hcub-style planner, delete 3-16 targets) 7-16 per GPU-process-hour at first, about 1 later; CP-SAT recombination of the incumbent with every stored repair plus a portfolio of compile seeds unlocked register-bound puzzles (41, 17, 11, 8 wins over four sweeps). Failed for them: HYPERWALK and the other public engines (lost to the walk at equal CPU), walk variants, PGO, e-graphs, SAT/SMT synthesis, fresh builds walked down (0 wins in 54), removing the register fence (0 wins), crossover hybrids as starts (0 of 148). | Programs already in our store. The numbers are the best calibration available. |
| `goodpjw2008/santa-2026-triwalk-live-annealing-lb-125-080` (v511) + dataset | 7 Dec | Apache 2.0 | `triwalk.cpp` unchanged (md5 dd2073..., verified). New text: 88% of 200+ programs need all 48 registers; during annealing the periodic 48-register check fails on 86-100% of checks; with a stronger check (3 x 60,000 iterations instead of 1 x 4,000) the failure rate fell to 51-63% on two of four programs. "Making the walk register-aware is what we are working on next." Since 5 Dec they run a private CUDA version of the depth-2 lateral rebuild. `anneal_by_size.csv` (last 7 days): shorter programs per run <60: 0/736, 60-99: 2/2,556, 100-149: 21/24,559, 150-199: 7/4,930, 200+: 1/777. | The engine author's own annealing now wins about once per 1,000 runs. Their newer builds stay private. |
| `nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190` | 5 Dec | Apache 2.0 | triwalk islands + GPU Bloom filter over all depth-2 values; exhaustive 5- and 6-instruction rebuilds of one value (X = d1 +- d2, d1*d2 with d1, d2 two steps away); accepts equal-cost rewrites. Claims -6 live on a T4 in 8.5 min and -17 offline on three puzzles. | New move, needs a GPU. Public frontier moved only about 40/day after goodpjw adopted it, so it is not a breakthrough. |
| `viktorbarbarich/two-free-points-fit-it-into-48-registers` + `santa-2026-value-graph-lns-programs` | 7 Dec | Apache 2.0 / CC0 | Own LNS (`lns.cpp` v3 in the notebook). Two value sets of 258 instructions for scored_0450 and scored_0774 (public best and our store: 259) that need 50 and 49 registers. 188 of 223 programs at 48 live registers can be rescheduled to 47 or fewer (`rescheduled_programs.csv`). Yield: about 3 instructions per 32-vCPU machine-hour, almost all right after a restart on new files. Single-target trick: search u-g, u+g, g-u at depth 6 to reach depth 7. | Two open instructions for whoever has a better scheduler. |
| `johntaylorai/santa-2026-gpu-io` | 7 Dec | CC0 | 14 C++ engines, among them `triwalk2.cpp` (triwalk with claimed hot-path speed-ups and extra rebuild moves), `pebble48_flex.cpp` (annealer over order and recipe for the 48-register fit), `hcub_synth.cpp` (from-scratch multi-target builder), `mitm_cone7.cpp`; three program banks (`v12_*_filtered.csv`, 3,597 programs). | Banks: 3,513 valid programs within +1 of our store, but only 87 differ much from the store program (Jaccard < 0.7, 23 puzzles). Code claims are unverified and read as agent-written. |
| `vibekaggler/santa-2026-v21-6-hybrid-cpu-gpu-frontier-lb-126756` + dataset | 29 Nov | Apache 2.0 | `v21_triwalk_pro.cpp` (308 KB), `reg_compiler.cpp` (48-register scheduler with rematerialisation), CUDA MITM. Own negative result: with registers unlimited and large uphill moves, 0 of 4 saturated puzzles dropped; all multi-instruction jumps had value Jaccard <= 0.61 (median 0.44). | The engine vishu phalswal runs. Su-YongAn found the public engines lose to plain triwalk at equal CPU. |
| `sefacicek46/santa-2026-hyperwalk-pollard-rho-lb-125-081` + datasets | 7 Dec | Apache 2.0 | `hyperwalk.cpp`: triwalk-style walk with a stronger scheduler (five pebbling orders, rematerialisation rescue), 60-bit rebuilds, factor-offset rebuild; captures unschedulable -1 value sets ("U lines"). 551 excess-0/1 lineages (30 Nov). | Su-YongAn: lost to the walk. The lineage pool: 497 valid within +1 of our store, 233 with Jaccard < 0.7 on 216 puzzles. |
| `jtheyogi/santa-2026-apex-lineage-bank` | 4 Dec | CC0 | 1,130 programs for puzzles of 50-150 instructions plus copies of public engines. | Lineage source, not checked in detail. |
| `georgymamarin/...220-puzzles-at-the-wall` + tracker dataset | 5-6 Dec | notebook Apache 2.0, dataset "Other" | Tracker of the public frontier 4x a day; `open_targets.csv`, `cold_puzzles.csv`, `bank.csv`. 220 programs at 48 registers, 74 of the 100 puzzles with most slack among them. | Dataset license "Other": unusable. The notebook text is usable as information. |
| `asteriospanoras/santa-2026-10-hours-made-61-of-the-savings` | 6 Dec | Apache 2.0 | Event log of the public frontier since 19 Nov, per-puzzle leaderboard (31 columns). Asterios stopped releasing on 30 Nov. | Useful for queue ordering (idle days, size class). |
| `avazaku/elf-calc-live-range-compactor` | 6 Dec | Apache 2.0 | scored_0470: two 239-instruction graphs at 49 registers (store: 240); bounded SAT over order found no fit. | Third open register-wall case. |
| `b05204047elias/...` (member of the #6 team) | 30 Nov - 4 Dec | Apache 2.0 | Analysis notebooks only (overshoot statistics, backbone against private cones, 12.17-bit bound). | No method revealed. |
| `mahdiseddigh/santa-2026-submission-harvest` (139 MB), `kindasomethin/...checkpoints`, `lucifer19/...x-ray-programs`, `orel1986/*`, `georgymamarin/santa-2026-two-program-lineages` | to 7 Dec | "Other" | Program collections. | Unusable (license). Not downloaded. |
| GitHub search (santa-2026, elf calculator) | to 6 Dec | mixed | About 25 small repositories, none from a top team (best stated score 128,239). Web search (English and Japanese) found no write-ups. | Nothing. |

Public frontier by day (from notebook titles): 30 Nov 125,301; 2 Dec 125,235; 3 Dec 125,228; 5 Dec 125,178;
6 Dec 125,110; 7 Dec 125,080. That is about 37/day since 3 Dec.

### A4. How teams get 1-2% below the public frontier (inference from the sources above)

- No one reports a structural trick. Every probe for hidden structure beyond what the public programs already use
  came back empty (Nir Aberman 761540, shengqin xia 762885, Su-YongAn, vibekaggler).
- The reported recipe is always: own fast value-set walk; many independent lineages and a large archive of
  equal-length variants; first passes of each engine on each new program version; several engines whose first passes
  are independent; continuous compute. Su-YongAn: "the level you reach comes from how many independent sources you
  harvest". Reported yields on the current frontier: Su-YongAn 0.03-0.04 per CPU-hour, viktorbarbarich about 0.09,
  Freeman Hui about 0.03 (35/day on 50 vCPUs), goodpjw about 0.2 per core-hour with private builds, ours 0.11.
- Open question: wata's first submission 3,000 below the public frontier of the day, and teams with 7-25
  submissions in the top 11, suggest that a strong heuristic-contest pipeline built from scratch lands in a better
  basin than the public lineage. Nobody has said how.

## B. Ranked actionable items

Expected gains are for us, with our compute. None reaches the top-10 gap.

### 1. Decide the goal with the real numbers (user decision, no engineering)
- What: top 10 needs about 1,440 now, the gap grew about 50/day over 3-7 Dec, and the top two hide their best.
  At the best public yields (0.03-0.2 per CPU-hour, decaying) 1,440 instructions cost roughly 7,000-50,000 CPU-hours
  before counting the daily drift. Silver (top 5%) is 7 instructions away today and moves with the public frontier.
- Evidence: section A1, A4. Verified numbers, inferred cost.
- Gain: none directly. It decides whether items 2-6 are worth doing (they are for a medal line, not for top 10).
- First step: show the user the rank table in "Bottom line" and the three options: (a) hold a private lead of
  100-200 over the public frontier for a safe silver, (b) a team merge (item 7), (c) paid compute at the scale of
  thousands of core-hours per day (declined on 27 Nov).

### 2. Register-wall landing: stronger scheduler on shorter value sets that fail the 48-register check
- What: collect value sets that are shorter than the incumbent but need 49-53 registers, and fit them with a much
  stronger scheduler (long annealing over order and recipe choice, then exact search on the bottleneck window).
  Second half: raise the strength of triwalk's periodic register check for programs of 200+.
- Evidence for: Su-YongAn got 77 wins from "CP-SAT recombination + portfolio of compile seeds" on register-bound
  puzzles; goodpjw measures 86-100% failed checks on 200+ programs, down to 51-63% on two of four with a stronger
  check; three public open cases (scored_0450 and scored_0774 at 258, scored_0470 at 239, each 1 below our store);
  132 store programs have 200+ instructions (29,580 instructions) and 125 of them peak at 47-48 live registers
  (measured on our store).
- Evidence against: Nir Aberman gave the public LNS 64 registers on the 40 longest programs: 1 instruction;
  vibekaggler with unlimited registers: 0 of 4; Su-YongAn "removing the fence, then repairing": 0 wins; avazaku's
  bounded SAT on scored_0470 found no fit.
- License: viktorbarbarich notebook Apache 2.0, dataset CC0; avazaku Apache 2.0; `pebble48_flex.cpp` CC0.
- Expected gain: 3 instructions if the three open cases fit; 10-50 more over time from our own walks. Confidence
  low to medium.
- Cost: 1-2 days.
- First step: take the `CHALLENGE` JSON from the second code cell of
  `scout9/nb/viktorbarbarich_two-free-points-fit-it-into-48-registers/k.json` (steps as [value, op, a, b]) and try to
  fit scored_0774 (49 registers) with our order annealer at 100x its normal budget plus all alternative recipes
  inside the value set. If that fits, add a dump of "shorter but unschedulable" sets to our twspare build.

### 3. Benchmark `triwalk2.cpp` as the cheap route to the planned 2x triwalk speed-up
- What: johntaylorai's modified triwalk claims allocation-free hot paths (flat arrays in `tryRemove`, sparse reset
  of the bloom filter in `rebuildMove`). These are the two functions PROGRESS section 5 (round 8) names for the 2x
  rewrite. Su-YongAn's port shows 2.2x is achievable with the same search.
- Evidence: source read (file header and diff against stock); no measurement. The file also adds extra rebuild
  moves, which Su-YongAn found never beat the plain walk, so the speed-ups should be taken without them.
- License: CC0.
- Expected gain: up to 2x on every session (about +50 per 2-hour TPU session at current yields). Confidence low
  to medium that the claimed speed is real.
- Cost: 1-2 hours to read fully and benchmark moves per second with the round 8 harness; then port only the
  hot-path changes into our build and check equivalence with the same seed.
- First step: `diff research/round6/triwalk.cpp scout9/x/jt/cpp/triwalk2.cpp`, read all of it before compiling.

### 4. Fleet policy changes backed by other teams' measurements (configuration only)
- Lineage queue: keep only alternatives with excess 0 or +1 (Su-YongAn: 0 wins in 359 runs at excess >= 2), and give
  each (puzzle, lineage, engine) its first run before any second run (4.2% first run against 1.14% later; Freeman
  10 of 92 on first runs).
- Run length: 20-180 s gives the same yield per CPU-hour as longer runs (Su-YongAn); viktorbarbarich restarts all
  workers from the merged file whenever a new public file arrives. Our 11 h budgets per task are not supported by
  anyone's numbers; many short runs over more (puzzle, lineage) pairs are.
- Queue order: programs changed in the last 1-3 hours first (16x hourly re-win rate, Togashi), then by size:
  100-250 instructions (goodpjw's table, viktorbarbarich), not below 60 (0 of 736).
- Launch TPU sessions right after a large public release instead of on a fixed schedule.
- New lineage sources with open licenses: `sefacicek46/santa-2026-verified-excess0-lineages-pool` (Apache 2.0; 233
  programs within +1 with Jaccard < 0.7 against our store, 216 puzzles), `suyongan/...125303-programs` (Apache 2.0;
  134 such programs), `hillsidecollective/hillside-santa-2026-frontier` (CC0; 98), `johntaylorai` banks (CC0; 87 on
  23 puzzles), `jtheyogi` bank (CC0; not measured).
- Expected gain: 1.5-3x on session yield, which is tens of instructions per week. Confidence medium.
- First step: add those four files to `kaggle/queues.py` lineage sources with the excess <= 1 filter.

### 5. Make the public merge robust (it is the source of almost all our score)
- What I found in `src/refresh_public.py` (verified by reading it and the API output): the dataset search
  "santa-2026" returns about 35 unrelated datasets (Santa Marta housing data and others) among the 60 newest, and
  they pass the 'santa' title filter; with `pages=3` and `--max 40` only about 25 real datasets are scanned and
  nothing updated before about 3 Dec. Only CSV files with `id,program` are read (not `programs.json.xz`,
  `*.jsonl`, `lineage_bank*.json`). Notebook outputs come only from the top 40 by score.
- Today this costs nothing (my wider scan found +1). It matters because releases can be short-lived (Togashi
  deleted his datasets within days, tkm2261's were public for hours) and because stopping teams dump their programs
  (Su-YongAn: -1,263 in one release). More such releases are likely before 21-28 Jan.
- Expected gain: 0 now; protects against missing a one-off release worth hundreds. Confidence high that the
  holes exist.
- Cost: 1 hour.
- First step: require 'santa-2026', 'santa 2026' or 'elf' in title or ref, raise pages to 8, add the search
  "elf calculator", add JSON/JSONL/xz parsing (my `scout9/tools/survey.py` does all of this), add notebooks sorted
  by `dateRun`. Keep `refresh_loop.sh` running continuously.

### 6. GPU depth-2 lateral rebuild inside the walk (only if the GPU agent's design needs a starting point)
- What: the nagendraadisesha move (section A3). It is the one new search move since 28 Nov that the triwalk author
  adopted.
- Evidence: claimed -6 in 8.5 min on a T4 from the 125,212 frontier plus -17 offline; goodpjw adopted a private
  version on 5 Dec. Against: the public frontier still moves only about 40/day.
- License: Apache 2.0. Needs Kaggle GPU hours (shared with casmi, needs asking).
- Expected gain: tens. Confidence low. Cost: 1-2 days. First step: read the 67 KB engine cell in
  `scout9/nb/nagendraadisesha_santa-2026-gpu-d2-lateral-rebuild-lb-125-190/k.json`.

### 7. Team merge (user decision; we never contact anyone)
- Publicly seeking on 5-6 Dec: DANKU (Freeman Hui + vishu phalswal, 124,856 measured, asks for an independent
  pipeline, compares per-puzzle lengths only), Sahil Singh's pair (124,699 internal, large compute in January),
  JonathanSlomka (#17, wants top-30 partners), BarryXu's team (#16, wants compute).
- Value: 225-380 instructions at once (rank about 60-90), not top 10. All of them ask for an independent lineage
  or compute; our store is the public frontier plus about 0, so we have little to offer. Merger deadline 21 Jan.

### 8. Not worth doing (checked, so nobody repeats it)
- Running HYPERWALK, `v21_triwalk_pro`, Ross Wade or value-graph LNS engines instead of triwalk: Su-YongAn measured
  all of them below the plain walk at equal CPU.
- Recombination of any kind (CP-SAT, MILP, crossover, grafting): four independent proofs of zero, up to 900
  programs per puzzle.
- Fresh constructions walked down: Su-YongAn 0 wins in 54, Yusuf Pisan 5-17% worse, Nir Aberman +26.6%.
- Exact synthesis by SAT/SMT, e-graphs, peephole superoptimisation of windows up to 10: zero on the frontier.
- Literature (Hcub and the MCM family, Bos-Coster, Pippenger-type chains, superoptimisers, Countdown pruning): all
  already tried in public (discussion 760300 lists them; Su-YongAn's GPU window re-synthesis is Hcub-style and
  decayed to about 1 per GPU-hour). I found no method in the literature that plausibly gives 1% on the converged
  frontier.

## C. Where this contradicts PROGRESS.md

1. **Section 1 and 7.4, "the gap is narrowing by itself".** Not any more. Gap to #10: 1,244 on 3 Dec
   (125,228 - 123,984), 1,438 on 7 Dec. Over 3-6 Dec #10 moved 114/day, the public frontier about 37/day. The
   223/day public average for 28 Nov - 7 Dec was dominated by one release (Su-YongAn, -1,263 on 30 Nov).
2. **Leaderboard as a measure of the leaders.** #1 and #2 deliberately show 11/day; their real scores are hidden.
   Expect jumps at the end.
3. **Section 6.1, "the race is compute plus private engines".** Mostly confirmed, with one caveat: wata's first
   submission and the low submission counts of #7, #9, #10, #11 point to pipelines that reach a better basin
   directly. No information on how.
4. **Section 6.3, goodpjw's yields (4-18 per hour).** Out of date: their own table for the last 7 days shows 31
   shorter programs in 33,558 annealing runs.
5. **Section 7.3, "a 2x speed-up needs a rewrite of tryRemove / rebuildMove".** A CC0 file that claims exactly
   those changes exists (item 3), and Su-YongAn reports 2.2x from a port. Test before rewriting.
6. **Fleet settings (section 1, 11 h budgets, lineage pool without an excess cap).** Su-YongAn's measurements say
   run length does not matter per CPU-hour and that only excess 0/+1 lineages win; first runs are worth about 4x
   later runs.
7. **Register wall.** PROGRESS does not treat it as a lever. Public evidence is mixed (item 2) but it is the one
   place where the engine author says the public engine is weak, on the puzzles that hold 24% of all instructions.
8. **Confirmed, not contradicted:** rounds 4-7 (recombination dead, fresh lineages dead at our budget, local
   optimality of cones, no hidden structure), the 0.11 per CPU-hour yield (in line with others), the monoculture
   of the public frontier.

## D. Limits of this scan

- Discussions: I read 85 threads (all listed on the first four pages by date plus older ones); comments collapsed
  behind "more replies" were not expanded. The competition Discord was not read.
- Datasets: 20 of about 45 open ones were downloaded and replayed; those with "Other"/unknown license were not
  downloaded. Notebook outputs were not rescanned (the hourly merge covers the top 40).
- No downloaded code was compiled or run; engine claims in agent-written notebooks (vibekaggler, sefacicek46,
  johntaylorai, nagendraadisesha) are unverified.
