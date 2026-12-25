# Round 19 - leaders: how the gold zone does it, and whether we can get there

Written 25 Dec 2026, 23:00-23:45 UTC, under `research/round19/leaders/` only. Nothing was submitted, launched, posted
or committed. Kaggle API: 37 calls of the 40 allowed (36 answered 200, 1 answered 403; none between :05 and :30; log
in `data/api_calls.log`), plus 1 plain fetch of the public discussion web page (an empty JavaScript shell), 1 HEAD of
`www.kaggle.com/robots.txt` at 23:15 to check the clock (a plain web request, not an API call, but inside the quiet
window - my mistake), 1 WebFetch of the same discussion page and 1 web search (both returned nothing useful). Local
compute: under 0.05 CPU-h (parsing only).

## 0. Verdict

**Gold is out of reach on every path I can put a number on. The lead we would need on 28 Jan is not 2,400, it is
4,200 to 6,000.**

- The gold line (121,344) is not standing still. From 13 to 25 Dec it fell **164 a day** while the public frontier
  fell 59 a day. Its lead over the public went from 1,176 to 2,435 in 12 days (+105 a day). If that only halves, the
  line is near 118,500 on 28 Jan; if it holds, near 115,800. We get the public's own fall for free through the
  hourly merge, so what counts is the lead over the public: 2,435 today, **4,200 (growth halves) to 6,000 (growth
  holds) on 28 Jan. Ours is 35. That is 125 to 175 private instructions a day for 34 days, net of erosion. We find
  about 2 a day.**
- Visible scores at the top are padded on purpose (section 1), so the true gold line is at or below what we see.
- Nobody in the gold zone has published a method, a program or a per-puzzle length. Everything below about rank 40
  that has been published is the public walk we already run.
- What the trajectories say (section 2): until 12 Dec the top 100 moved with the public. Around 12-13 Dec a subset
  of about 30 to 50 teams switched to a much faster rate (60 to 240 a day each over the public) and has held it for
  13 days. A quarter of the old top 100 did this; the median old top-100 team did not (it fell 978 against the
  public's 1,063). Twelve teams entered the top 25 from nowhere, eight of them with 1 to 19 submissions. That is a
  **new engine class held by few**, not more compute on the public walk.
- The only route to a gold medal that does not need us to invent that engine in days is a **team merge** with a
  gold-zone solo before the 21 Jan merger deadline (section 5, path A). That is the user's decision and needs a
  human; I contacted nobody.
- The best engine-building path (a deep exact GPU rebuild, the subject of the sibling `mitm` and `gpudeep` agents)
  is worth, by every public measurement, 3 to 15 instructions a day on our hardware: 100 to 500 by the deadline.
  That secures silver. It is 10 to 50 times short of gold.

## 1. Public statements by the top ~40 teams

How I read the forum: the official Kaggle client (`kaggle` 2.2.6, `kagglesdk` 0.1.40) documents
`GET /api/v1/competitions/{name}/topics` and `.../topics/{id}/messages`. The first returns only 20 of the 160 topics
(the page and sort arguments are ignored on GET; 10 calls spent finding that out). The second returns whole threads.
I read 10 threads (ids below). Author names are not returned by the endpoint, so "author" below is from the topic
list, from round 9's notes, or unknown. Meta Kaggle (Apache 2.0) does not carry this forum's topics while the
competition runs (checked: 0 of the known ids present). So this is a partial reading: the 20 most-voted topics by
title, 10 threads in full. Topics opened after 13 Dec with few votes are not listed by the endpoint and I could not
see them.

**Finding: no gold-zone team has said how it does it.** Everything they have said:

| Date | Who (rank on 25 Dec) | Source | Statement |
|---|---|---|---|
| 26 Nov | KaizaburoChubachi member (5) and others | discussion 762023 | "many teams trying to stay 1st for the Rudolph prize without showing their best score"; a reply: "padding submissions, it runs a trigger if someone makes a move, only updates the score needed to stay first"; "almost is auto submit by AI". So top scores are padded upward on purpose. |
| 27 Nov | hope1337 (was 2) | 762203 | GPU: "relying solely on CPUs is quite common, so I decided to try something unique. I hope to share this interesting idea ... after the competition". |
| 27 Nov | Amin Ebrahimzadeh (was 1) | 762203 | "Definitely the CPU! ... I've spent 3,000 credits so far." |
| 27-28 Nov | unknown, a former #1 | 762203 | "each method might get u 400 or if lucky 800-900 ... u need cpu power"; "when i was #1, i spent 1k cpu hours"; "when i was climbing fast (2k in a day) ... it took lot less compute ... then i doubled down on that, it had exhausted"; "claude + codex + devin, every agent is unique and finds something new". |
| 27 Nov | chris (31st then) | 762203 | "Gemini Neon with a big CPU so far ... several attempts at interesting ideas using a TPU ... not super helpful ... the very best solutions at the end will have to have some unique insight, instead of just grinding away". |
| 27 Nov | unknown | 762203 | "GPU gives a speed up of around 5-7x over my 16c/32t cpu" for their code. |
| 28 Nov | unknown | 761257 | wata's profile says AtCoder Heuristic Contest admin. |
| 12 Dec, updated 21 Dec | davidlist (not top 40) | 767217 | "leader is actually accelerating. The distance from gold to the leader is farther than the distance from the public frontier to gold ... The leader has clearly found a new algorithm (or rented out most of a data center)". 21 Dec: "we may be starting to see convergence of the money and leader lines". |
| 21 Dec | amitv113 (frontier) to woosungyoon | 767640 | "You are ahead of it and still moving ... your GPU pipeline is clearly still finding things". The only description of a faster team's tool: a GPU pipeline. |
| 23 Dec | unknown, an experienced competitor | 771175 | "Misleading advice, especially exaggerating the importance of compute ... Some people may use team-ups to steal private solutions, sell them, or leak them to other teams." |
| 23-25 Dec | DANKU member (37) per 770774 reply | 770774 | Quoted by amitv113: "the methods that still move are global ones run for a long time, not local repair". Another reply: "You need to put far more cpu/gpu-hour into one method to declare its null and dead." |
| 22 Dec | mdmobashirrahman, DANKU (37) | 771278 | Works through coding agents (complains that a model refuses the repository). No method. |
| 5-10 Dec | Freeman Hui, DANKU (37) | 765436 (round 9 read it) | Own value-graph LNS, 50 vCPUs, 35 a day then; team pulls each other's files every 15 minutes. |
| 30 Nov | Su-YongAn (about 20 then, stopped) | notebook, round 9 | The only full write-up near the top: 85 CPU threads plus consumer GPUs, 1,263 below public on 345 puzzles, yield decaying as CPU^-0.76. |
| 23 Nov | wilan (now in WMMA, 40) | notebook `wilanw/santa-2026-claude-coding-lb-128524` | "new program sources move the score, tuning does not"; one 16-core box. Not updated since 23 Nov. |

Notebooks by gold-zone accounts (from the two lists of 100, by votes and by creation date, 25 Dec 23:30): konbu17
(18 Nov, 163k dictionary), tonylica (18 Nov, register reuse), b05204047elias (five analysis notebooks, 30 Nov - 4
Dec), mahdiseddigh (merger and leaderboard history), wilanw (23 Nov). None describes a current method. No gold-zone
account has a lengths file (dataset search "santa-2026 lengths", 20 results: all from frontier-level accounts;
pawekonrad of DANKU published one on 12 Dec at 124,305, a lead of about 200 then).

Other notebooks read this round, none from the gold zone, kept for what they say about the wall the leaders got
through:
- `ik786786/santa-2026-cheap-rebuilds-is-anything-left` (v7): exact check of all 26,898 targets of the public best:
  **0** single-target rebuilds with up to 2 new values exist. 54% of all instructions are helpers shared by several
  targets; only 1,720 targets (328 puzzles, 7,709 instructions) own a private cone of 5 or more values. So
  single-target moves can touch at most about 6% of the instructions; the rest needs moves that change several
  targets together.
- amitv113, discussion 770774 (21 Dec): CP-SAT over the union of all public values proves the frontier optimal
  inside that union (34 of 40 puzzles OPTIMAL); 2.06 million windows up to depth 5, 0 shortenable. "Any gain needs
  values that appear in no public program."
- `lightningv08/124-530-santa-2026-cuda-meet-in-the-middle` (12 Dec): 10 instructions on 9 puzzles from
  seven-instruction cuts with "conditional leaves" (change another branch so that a new shared intermediate exists),
  CUDA for the arithmetic matches, a separate 48-register search. Published the day the leaders' lines turned.
- `viktorbarbarich/100k-is-probably-out-of-reach-trying-to-prove-it` (v324): provable floor 29,703; counting
  estimate 115k-125k; "my guess for the true optimum is 110k-120k. it is a guess." The visible #1 (118,810) is
  already inside that guess.

## 2. Leaderboard history

Data:
- `research/round18/newpub/x/lbhist/leaderboard_history.parquet`: mahdiseddigh's leaderboard history, dataset
  `mahdiseddigh/santa-2026-leaderboard-history` v193, **CC0** (round 18 NOTES.md section 7). 192 full snapshots:
  every 2 h from 24 Nov 02:24 to 10 Dec 02:00 UTC, then only 19 Dec 22:55 and 24 Dec 23:13. Its author is a member
  of the rank 24 team.
- `dl/borui_lb/`: `leaderboard_evolution.parquet` from `boruikang/santa-2026-leaderboard-and-baseline-intel` v463,
  **CC BY-SA 4.0**: 454 hourly rows of line values (#1, #3, #5, #10, gold, #50, #100, silver, bronze, public best)
  from 6 Dec 12:40 to 25 Dec 23:02 UTC. This fills the 10-19 Dec hole.
- Leaderboards of 25 Dec 15:31 (round 18) and **25 Dec 23:30 UTC (fresh, `dl/lb/`, 7,549 teams)**.
- Public frontier: goodpjw's `public_history_ts.csv` (Apache 2.0, round 18 download).
- Scripts: `scripts/traj.py`, `traj2.py`, `evo.py`; outputs `data/traj.json`, `data/lines_daily.json`.

### 2.1 Lines, end of each day (UTC)

"Lead" = public frontier minus score.

| day | #1 | #5 | #10 | gold | #50 | #100 | public | gold lead | #10 lead | #50 lead | #100 lead | gold fall / day | public fall / day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 24 Nov | 125,182 | | 126,498 | 127,635 | | | 128,295 | 660 | 1,797 | | | | |
| 30 Nov | 123,386 | | 124,204 | 124,736 | | | 125,284 | 548 | 1,080 | | | | |
| 6 Dec | 122,585 | 123,170 | 123,642 | 123,984 | 124,632 | 124,974 | 125,095 | 1,111 | 1,453 | 463 | 121 | | |
| 8 Dec | 122,442 | 122,894 | 123,403 | 123,770 | 124,520 | 124,817 | 124,952 | 1,182 | 1,549 | 432 | 135 | 122 | 90 |
| 10 Dec | 122,282 | 122,586 | 123,272 | 123,630 | 124,334 | 124,625 | 124,799 | 1,169 | 1,527 | 465 | 174 | 67 | 47 |
| 12 Dec | 121,917 | 122,586 | 123,025 | 123,386 | 124,076 | 124,389 | 124,517 | 1,131 | 1,492 | 441 | 128 | 196 | 264 |
| 13 Dec | 120,300 | 122,425 | 122,813 | 123,307 | 123,892 | 124,281 | 124,483 | 1,176 | 1,670 | 591 | 202 | 79 | 34 |
| 15 Dec | 119,800 | 121,994 | 122,401 | 123,043 | 123,610 | 124,157 | 124,450 | 1,407 | 2,049 | 840 | 293 | 125 | 13 |
| 17 Dec | 119,533 | 121,590 | 121,957 | 122,679 | 123,375 | 123,976 | 124,326 | 1,647 | 2,369 | 951 | 350 | 160 | 105 |
| 19 Dec | 119,490 | 121,041 | 121,383 | 122,181 | 122,930 | 123,700 | 124,194 | 2,013 | 2,811 | 1,264 | 494 | 340 | 115 |
| 21 Dec | 119,119 | 120,466 | 121,111 | 121,787 | 122,673 | 123,477 | 124,147 | 2,360 | 3,036 | 1,474 | 670 | 232 | 24 |
| 23 Dec | 118,811 | 119,750 | 120,768 | 121,591 | 122,484 | 123,169 | 123,841 | 2,250 | 3,073 | 1,357 | 672 | 238 | 284 |
| 25 Dec | 118,811 | 119,524 | 120,324 | 121,344 | 122,182 | 122,914 | 123,779 | 2,435 | 3,455 | 1,597 | 865 | 150 | 19 |

(24 and 30 Nov from mahdiseddigh, the rest from boruikang; rank 25 used as "gold" on the Nov rows.)

Reading:
- **6 to 12 Dec: no acceleration.** Gold lead flat at 1,110 to 1,200, #50 at 430 to 465, #100 at 120 to 175. The
  whole top 100 moved with the public (round 14's "constant offset").
- **From 13 Dec every line down to rank 100 pulls away, and has not stopped.** In 12 days: gold lead +1,259 (105 a
  day), #10 lead +1,785 (149 a day), #50 lead +1,006 (84 a day), #100 lead +663 (55 a day). The two public batch
  releases (19 and 22-23 Dec) dent the leads for a day and no more.
- **Steady or jumps?** The lines for ranks 25, 50 and 100 are smooth: the gold line moved in 201 of 453 hourly
  steps and only 1,069 of its 2,688 came in steps of 50 or more; #50: 278 of 2,467; #100: 137 of 2,082. The #1, #5
  and #10 lines move in jumps of 100 to 460 (3,087 of #1's 3,785 came in 25 steps), but that is padding and
  leapfrogging, not discovery: #1 went down in exact steps of 100 on 14-15 Dec, 120,300 was held by two different
  teams, and today Cong Lu went from 120,673 to 118,810, exactly 1 below the 118,811 that Isaiah @ Tufa Labs has
  held since 23 Dec.
- Dense period (24 Nov - 10 Dec, 2 h snapshots), per team: Los Santas, kanra824 and Elf-Oriented Programming moved
  in 170 to 185 of 190 snapshots (steady submitters); KaizaburoChubachi, Shun_PI, A & Y & Y and denden12 in 16 to
  25 (rare, large reveals of 300 to 1,400). 30 Nov 04:00 is a common jump (550 to 1,300 for most teams): that is
  Su-YongAn's public release being merged, so at that time even the top 10 still took public programs.

### 2.2 Who is in the gold zone (25 Dec 23:30 UTC)

| ranks | solo | teams | people | median submissions | teams with 20 or fewer submissions |
|---|---:|---:|---:|---:|---:|
| 1-10 | 6 | 4 | 21 | 30 | 5 |
| 1-25 | 14 | 11 | 54 | 222 | 8 |
| 26-50 | 14 | 11 | 62 | 131 | 6 |
| 51-100 | 35 | 15 | 81 | 171 | 13 |

Top 25 team sizes: 14 solo, 3 of two, 2 of three, 2 of four, 4 of five.

- **Churn.** Of today's top 25, 9 were in the top 25 on 10 Dec, 4 were ranked below 100 then (fshindo 232, Aaron
  Peterson 1,401, thoth 3,059 with a 129,999 placeholder, the rank 21 team 3,141 with a 131,157 placeholder) and
  **8 were not on the leaderboard at all** (Cong Lu, Isaiah @ Tufa Labs, Roberto Manea, Tao He, LIA, gzli929, and
  two two-person teams). Of the top 25 of 10 Dec, 16 have dropped out, to ranks 30 to 567.
- **Eight of the top 25 have 1 to 19 submissions**: Isaiah @ Tufa Labs 2 (118,811), Roberto Manea 4 (120,130, was
  121,116 eight hours earlier), Tao He 5 (123,400 then 120,200, both round numbers), thoth 11, LIA 1 (120,816 on
  its first and only submission), gzli929 3, Cong Lu 19, one two-person team 17. These teams do not follow the
  public by merging; they work offline and show a chosen number.
- **The split inside the old top 100.** For the 100 best teams of 10 Dec, the fall to 25 Dec has quartiles 681 /
  978 / 1,997 and a 90th percentile of 2,956; the public fell 1,063. Half of them only tracked the public. About a
  quarter fell 2,000 to 3,000. So what happened on 12-13 Dec was not available to everybody.
- Per team since 10 Dec: wata -3,241, "67" -4,914, KaizaburoChubachi -3,557, Yash & Aneesh & PJ & Sato -4,068, Los
  Santas -3,736, Rauru -3,220, Mateo Llallire Meza -2,054, Elias & Luis & Steven -2,319, kanra824 -2,728. That is
  130 to 310 a day per team over 15.9 days, of which the public supplied 67 a day.

### 2.3 What the trajectories rule in and out

- **Not "the public walk, 12 days ahead"** (round 14's reading, correct until 12 Dec). A lead that grows 105 a day
  at rank 25 cannot be a constant head start.
- **Not compute alone.** The whole public community without batch releases produces 13 to 43 a day; goodpjw's
  private GPU engine on one machine makes 9 to 16 a day. A gold-zone team nets 60 to 240 a day over the public,
  each, for two weeks. Thirty teams did not each acquire ten times goodpjw's hardware on the same weekend.
- **Consistent with a new move or engine class** that a few dozen teams have: it starts on one date, it is held by
  heuristic-contest specialists and by accounts that look like research groups, new accounts arrive already
  holding it, and its yield has not decayed in 13 days (the public walk's yield decays as CPU^-0.76).
- **Cannot be ruled out: private sharing.** An experienced competitor warned on 23 Dec about solutions being sold
  or leaked through team-ups (771175). Accounts that appear with one submission deep in the gold zone are what
  that would look like. I have no evidence either way and we could not use such material in any case.
- Timing coincidences, each weak: lightningv08 published the "conditional leaf" CUDA search on 12 Dec; goodpjw's
  private CUDA rebuild dates from 5 Dec; a forum thread of 22 Dec shows a new coding model generation in use
  ("Opus 5.6"), and several top competitors say their engines are written by agents.

## 3. Gap anatomy: where the lead probably sits

Nobody in the gold zone has published lengths, so this is inference. Script `scripts/anat.py`, `lead_anat.py`.

Our store today (123,744) by instructions per target and by size:

| class | puzzles | instructions | share | target bits per instruction |
|---|---:|---:|---:|---:|
| under 3.9 per target | 514 | 41,558 | 33.6% | 8.81 |
| 3.9-5 | 135 | 16,253 | 13.1% | 8.32 |
| 5-6 | 150 | 24,281 | 19.6% | 7.56 |
| 6+ | 201 | 41,652 | 33.7% | 7.45 |

| size | puzzles | instructions | share | bits per instruction |
|---|---:|---:|---:|---:|
| 100 or fewer | 340 | 21,506 | 17.4% | 7.88 |
| 101-150 | 329 | 38,764 | 31.3% | 9.02 |
| 151-200 | 222 | 38,758 | 31.3% | 7.62 |
| 201+ | 109 | 24,716 | 20.0% | 7.31 |

The random-like class (5+ per target) is 351 puzzles and 65,933 instructions; all of it is 151+ except 22 puzzles.

Evidence on where teams ahead of the public hold their lead:

| source | date | rank then | lead | share at 5+ per target | share at 151+ |
|---|---|---|---:|---:|---:|
| Su-YongAn release (round 11 / 13) | 30 Nov | about 20 | 1,263 | 96% (1,208 random-like, 55 structured) | not split |
| pawekonrad lengths (DANKU) against our store 9be82df | 12-13 Dec | about 85 | 219 | 71% (155) | 67% (146) |
| yashashmathur01 lengths against store 15f8303 | 16 Dec | about 200 | 115 | 96% (110) | 95% (109) |
| liuzewen123 lengths against store c18b3a4 | 19 Dec | about 170 | 166 | 95% (158) | 94% (156) |
| azusa rationed release (round 17) | 22 Dec | unknown | 200 shown | 100% | 99.5% |
| round 17 gap map, union of 8 files against our store | 23 Dec | frontier | 81 | 88% (71) | - |

- Every private lead we can measure sits at **88 to 100% on the random-like class, almost all on programs of 151 or
  more instructions**. liuzewen123 (the latest and largest of the length files) has 53% of its lead at 201+.
- Sizing. If the gold lead (2,435) is 90% random-like, it is 2,190 of 65,933 = **3.3% of that class, 6.2
  instructions per puzzle**; a 190-instruction program becomes 184. For #5 (4,255): 5.8%, 11 per puzzle. For the
  visible #1 (4,969): 6.8%, 13 per puzzle. The remaining 10% (about 240 for gold) on structured puzzles is 0.4% of
  that class, the softness fleongg's slow cooling already showed (round 15).
- Density check: random-like programs carry 7.3 to 7.6 target bits per instruction, structured 101-150 programs
  9.0. Closing a fifth of that difference is worth about 2,200 instructions. A 3 to 7% saving on random-like is
  physically plausible; it does not need the leaders to be near an optimum (viktorbarbarich's guess: 110k-120k).
- Shape of what must be found, from the public's own exact checks (section 1): single-target rebuilds with up to 2
  new values are exhausted (0 of 26,898); the union of public values is closed under recombination; windows to
  depth 5 are closed. Six a puzzle therefore comes from **values that are in no public program and moves that
  re-route several targets at once**: 54% of instructions are shared helpers. In the 150+ random-like programs the
  cost sits in a layer of about 80 shared 20-bit values (PROGRESS.md, puzzle 0010). A better shared layer, not a
  shorter private chain, is the only place 6 to 13 instructions per puzzle can come from; private chains of 5 or
  more values total 7,709 instructions and are at their exact floor to depth 6.
- By size band the likely split of a 2,435 lead: about 55% on 151-200 (1,300), 35% on 201+ (850), 10% elsewhere.
  The 201+ share needs a walk that respects 48 registers (241 public records use all 48).

## 4. Methods that could explain the lead, ranked by evidence

| # | Method | Evidence | Could we build or run it by 28 Jan? | Expected gain for us |
|---|---|---|---|---|
| 1 | **Joint re-synthesis of the shared layer of a random-like program** (rebuild many targets together around new shared intermediates; "global methods run for a long time") on GPUs or many cores | Size of the lead per puzzle (6 to 13) against the exhaustion of every single-target move; 54% shared helpers; statements "global ones", "unique insight", hope1337's GPU idea, the "GPU pipeline" of a faster team; lightningv08's conditional leaves as the public seed of it on 12 Dec; yield not decaying | Unknown design. Our own attempts at multi-target work (window re-synthesis, CP-SAT recombination, cross-cone scans, divisor-lattice exchange: rounds 4, 6, 11, 13) all returned 0. No public code. A new design with a positive control takes a week at best. | If it worked like the leaders': hundreds. Honest prior that we find the right design in time: under 5%. Range 0 to 300. |
| 2 | **Deep exact rebuild of one cone (6 to 8 instructions) by GPU meet-in-the-middle inside a value-set walk**, with other-lineage entries and gap-guided queues | Documented: goodpjw 9-16 a day on one machine; xaxipirulazo 0.21 per GPU-h with 15 cores; our gpud2 0.11 per T4-h; lightningv08 10 in one run | Yes: `kaggle/engines/gpud2/` exists; the sibling agents `mitm` and `gpudeep` are sizing a deeper version. 60 T4-h a week plus Colab A100. | 3 to 15 a day gross while the reservoir lasts, 100 to 500 by 28 Jan, lasting lead 30 to 150 (the public runs the same move and publishes hourly). Explains at most a tenth of a gold-zone team's daily rate. |
| 3 | **Independent construction plus long cooling, many seeds** (leave the public basin) | fleongg on structured puzzles: 0.34 per CPU-h at first; azusa's programs keep 70% of public values, so not this on random-like; round 18: 0 below the record in 58 runs at 200+ | Running already (slowcool). | 1 to 3 a day, structured class only. No gold relevance. |
| 4 | **Scale alone** (hundreds of cores, weeks) on the public walk | Statements of Nov ("u need cpu power", 3,000 credits); Su-YongAn's decay law | We have about 480 Kaggle vCPU-h a day on two accounts plus 2 TPU hosts for 1-1.5 h. | Round 13: gain grows as CPU^0.24; gold would need about 166,000 CPU-h. 0.02 to 0.06 per CPU-h now: 10 to 30 a day at the very best with everything running, realistic 3 to 8. |
| 5 | **Acquired programs** (merges, sharing, sale) | Churn and one-submission accounts; the 23 Dec warning | Only as a legitimate team merge (path A). | See path A. |

What does not explain it: register tricks (221 of 253 records at 48 registers can be rescheduled lower; three known
"one short" cases total 3 instructions), recombination of public material (proved closed), parameter tuning of the
public engines (wilan, and every round since 11).

## 5. Paths to gold, looked at as hard as I can

**A. Merge with a gold-zone team (the only path with a real probability).** Rules (Meta Kaggle `Competitions.csv`,
25 Dec): team size limit 5, merger deadline 21 Jan 2027 23:59 UTC, mergers allowed. We are two accounts, so a
merge is possible with a team of at most three: 19 of the top 25 qualify (14 solos, 3 pairs, 2 trios). What we
could offer is compute (two Kaggle accounts, Colab Pro) and an hourly verified public merge; our programs add
nothing to theirs (as Freeman Hui told a frontier-level applicant on 10 Dec: "your programs are already covered by
ours on every puzzle"). A solo who is being pushed towards rank 25 from above has a reason to want compute; solos
at ranks 17 to 27 today are gzli929, kanra824, Aaron Peterson, Egor Trushin, fshindo, sonphamorg, cudacoding. This
is a human decision and a human conversation; the brief forbids me to contact anyone and I did not. Probability
that such a request is accepted: low (I would say 5 to 15% per serious approach), but it is the only number in this
section that is not near zero. Kaggle also counts the combined submission total at merge time; check the rule
before approaching anyone.

**B. Build method 2 at full depth on all the GPU quota.** Best measured public yield, scaled to our hardware: 3 to
15 a day. Even at 15 a day for 33 days we would be 500 below the public by 28 Jan if nothing eroded, about rank
140 today. Worth doing for silver (the silver line's lead over the public is 57 and ours is 35). Not gold.

**C. Design method 1 ourselves.** The right target is clear from section 3 (the shared 20-bit layer of 150+
random-like programs, several targets at once, values outside every public program, 48-register-aware). A fair
kill test exists before any build-out: take a random-like puzzle where the public fell by 3 or more in one batch
release (azusa has 11 such puzzles), start from the record before the release, and require the new engine to find
at least 2 of those instructions on at least 2 of 5 puzzles. Every earlier engine of ours failed this kind of
control. I rate success under 5%, and even success gives a rate that then has to reach 125+ a day.

**D. Wait for releases.** Batch releases (fleongg, cosmorin, azusa) moved the public 100 to 250 at a time and the
gold line shrugged them off within a day. A release of a gold-zone store would move everybody equally.

Probability of a gold medal: paths B to D together under 1%; path A a few percent and outside what an agent may do.

## 6. What I recommend the coordinator does with this

1. Tell the user plainly that the gold line is moving away at about 100 a day relative to the public and that the
   lead needed on 28 Jan is 4,200 to 6,000, not 2,400; and that a merge (path A) is the one route that does not
   need a new engine class. Their call.
2. Point the engine work (sibling agents) at **multi-target rebuilds of the shared layer on 151+ random-like
   programs**, not at deeper single-cone searches: the public's exact checks say the single-cone reservoir is
   nearly empty to depth 6, and the size of the leaders' lead says the gains are 6+ per puzzle. Use the control in
   path C before any fleet time.
3. Keep the silver defence as is; every number above says our realistic ceiling is a lead of 100 to 500 over the
   public, which is rank 140 to 300.
4. Re-read the leaderboard lines weekly with `scripts/evo.py` (boruikang's file is refreshed hourly, 79 kB, one
   API call). Two things would change this verdict: the gold lead stops growing (davidlist saw a first sign of
   convergence between the prize ranks and #1 on 21 Dec, not at rank 25), or a gold-zone team publishes.

## 7. Sources and licences

| what | source | licence | date |
|---|---|---|---|
| leaderboard history (full snapshots) | kaggle.com/datasets/mahdiseddigh/santa-2026-leaderboard-history v193, via round 18 | CC0 | to 24 Dec 23:13 UTC |
| leaderboard lines, hourly | kaggle.com/datasets/boruikang/santa-2026-leaderboard-and-baseline-intel v463, `leaderboard_evolution.parquet` | CC BY-SA 4.0 | 6 Dec - 25 Dec 23:02 UTC |
| leaderboard | Kaggle API `competitions/santa-2026/leaderboard/download` | competition data, read only | 25 Dec 23:30 UTC |
| public frontier series | goodpjw2008/santa-2026-dag-lns-programs `public_history_ts.csv`, via round 18 | Apache 2.0 | to 25 Dec 15:17 UTC |
| forum threads 762203, 762023, 761257, 760022, 765436, 767217, 767640, 770774, 771175, 771278 | Kaggle API `competitions/santa-2026/topics/{id}/messages` | forum posts, quoted briefly as information | 26 Nov - 25 Dec |
| topic list (20 of 160) | Kaggle API `competitions/santa-2026/topics` | - | 25 Dec |
| notebooks read as text | viktorbarbarich/100k-is-probably-out-of-reach-trying-to-prove-it v324, ik786786/santa-2026-cheap-rebuilds-is-anything-left v7, lightningv08/124-530-santa-2026-cuda-meet-in-the-middle v6, eldlabl0/santa-s-not-real v56, boruikang/santa-2026-live-intel-frontier-lb-123-907 v462 | Apache 2.0 (Kaggle notebooks) | pulled 25 Dec |
| competition rules fields | kaggle/meta-kaggle `Competitions.csv` | Apache 2.0 | 25 Dec 11:27 UTC |
| length files | round 17 downloads (pawekonrad, yashashmathur01, liuzewen123) | CC0 | 12, 16, 19 Dec |

Nothing from nagiss, tkm2261 exp8d or Amin Ebrahimzadeh's file was opened. Downloads sit each in their own
directory under `dl/`, were read as data with `python3 -I`, and nothing downloaded was executed. `pyarrow` was
installed from PyPI into the session scratch directory to read the two parquet files.

## 8. What I did not establish

- The leaders' method. Method 1 in section 4 is an inference from sizes and from what is exhausted, not a report.
- Forum topics opened after 13 Dec with few votes: the documented endpoint lists only 20 topics. A human reading
  the forum in a browser for 15 minutes could close this (look for posts by wata, Rauru, kanra824, Egor Trushin,
  cudacoding, sonphamorg and for anything titled like a write-up).
- Which team was the #1 at 120,300 on 13 Dec, and the individual trajectories between 10 and 19 Dec: boruikang's
  file has lines, not teams.
- Whether the one-submission accounts are offline pipelines or acquired programs.
- The true (unpadded) scores of the top 10.

## Kaggle request

None.
