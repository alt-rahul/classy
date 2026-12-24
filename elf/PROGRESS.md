# Santa 2026 (Elf Calculator) - progress log

Single place to see where we are, what was tried, what worked, what failed and why. Read this first when resuming.
Detailed numbers live in the per-round notes linked below. Last updated 2026-12-07 ~02:30 UTC.

## 1. Status (2026-12-07 ~02:30 UTC, after the 7 Dec check-in)

| Item | Value |
|---|---|
| Store (`store/best.json`, 1,000 validated programs) | **125,057** on 7 Dec 13:50 UTC (= the public frontier) |
| Best Kaggle submission | **125,057** (2026-12-07 13:50 UTC, ref 59495773; rank ~349 of 4,856, bronze; silver line 125,046, bronze line 125,058). Previous: 133,862 (20 Nov). |
| Leaderboard (7 Dec 02:05) | #1 122,585 (Smart Santa), #10 123,642 (Grinch's Ultimatum), #20 123,999 |
| Gap to #10 | ~1,440 (was ~1,850 on 28 Nov). #10 moved ~-177/day over 28 Nov - 7 Dec, the public frontier ~-223/day. |
| Our own gains on top of the public frontier | ~50 instructions merged from Kaggle runs (0.11 per CPU-h), mostly overtaken by public programs since |

7 Dec check-in:
- Harvested the 28 Nov kernels: 445 CPU-h, 50 instructions merged (0.11 per CPU-h). Per arm (merged per CPU-h):
  tw_anneal@lin 0.83 (6 h), tw_anneal@fresh 0.31 (6.6 h), tw_spareL@fresh 0.25 (28 h), tw_live@mul 0.22 (13.5 h),
  tw_live@conv 0.19 (113 h), tw_spareL@lin 0.11 (61 h), build_tw 0.04 (104 h); rw_sa30 / rw_sa30L / rw_setwalk30 /
  tw_polish / tw_spare(600 s) all 0 (~150 h together).
- The TPU session (`elf-t01` v1) ran on an AMD EPYC 7B13 host: 224 vCPUs (112 cores, 2 threads each), 378 GB RAM,
  224 workers (throughput 221 at 112 workers, 290 at 224). It was cut after ~120 min with status cancelAcknowledged
  (cause unknown; possibly Kaggle ending a TPU session that does not use the TPU). Results were kept because the
  kernel writes its outputs every 10 min: 398 CPU-h, 53 kernel gain, 43 merged.
- Public merge: +1,955 (prvsiyan's `own_finds.csv` alone improved 497 puzzles by 1,952; it is a merge of public
  outputs, not a new method), store 127,036 -> 125,081.
- goodpjw2008's published triwalk.cpp is unchanged (md5 dd2073...); their own log shows triwalk annealing decaying to
  701 saved in 176 h (4.0 per hour on a 20-core machine, was 17.8), other lineages 90 in 70 h. Everyone is grinding.
- Fleet re-weighted to the arms that paid (`kaggle/fleet_config.json`, previous copy in the scratchpad): CPU kernels run
  only tw_anneal + tw_spare with 11 h budgets; the TPU portfolio is 30% tw_spareL (fresh, lineages, z) + 70% tw_live
  (lineages, fresh, z); builds and Ross Wade engines dropped.
- Launched `elf-t01` v2 (TPU, 2,272 tasks on 976 puzzles + 1,296 lineages, 517 fresh puzzles, 7.83 h budget), queued
  for TPU capacity at 02:07 UTC. TPU quota this week: 0 of 20 h used, refresh 2026-12-12 00:00 UTC. CPU kernels could
  not launch: the casmi kernels again hold all 5 account sessions. `STOP_LAUNCH` and `STOP_ACCEL` were set again after
  the launch, `STOP` and `STOP_LOCAL` stay set: nothing else launches until the next session.

7 Dec (later, ~05:00 UTC):
- Correction (round 9 scout, `research/round9/SCOUT.md`): the top-10 gap is WIDENING since 3 Dec (1,244 on 3 Dec ->
  1,438 on 7 Dec; #10 ~-114/day, public frontier ~-37/day). #1/#2 hide their real best (submit +11/day only).
  Medal lines on 7 Dec: silver (top 5%) 125,073, bronze (top 10%) 125,086; our store 125,080 = rank ~282 of 4,776.
  No public source holds shorter programs than our store; no team reports a structural trick (own fast walk, many
  close lineages, 50-130 cores for weeks).
- Fleet policy changed from other teams' measurements: lineage queue only within 1 instruction of the best
  (`lin_rel` 0), 390 new close lineages from five open banks (246 -> 636 close lineages on 467 puzzles),
  short-run arm `tw_anneal_s` (180 s), TPU runs 600-900 s, task cap 1,200. Kaggle CPU slots c01/c02 relaunched
  (casmi freed room), local 2-core fleet on the annealing arms, hourly public merge running.
- triwalk: equivalent radix sort shipped (+2-10%); triwalk2 (johntaylorai, CC0) hot-path port, public-merge
  hardening and register-wall landing (3 open value sets 1 shorter needing 49-50 registers) delegated to agents.
- Parallel/GPU design (`research/round9/parallel/DESIGN.md`): exhaustive joint replacement of 2 existing values = 0
  wins on 0010/0879/0001 (positive control passes; certifies local optimality only); layer redesign dead by counting;
  Kaggle GPU sessions are the wrong machine (the 224-thread host is better). Best idea: racing lineage factory +
  replica exchange (unmeasured). Existing data: of ~308 fleet fresh builds, 98 became lineages (22 within 1% at
  entry, 38 now within 1 instruction) and were never walked; the close-only lineage filter now queues them.
- Red team of our negative results (round 9; the agent's report file write was refused by the permission system,
  so its scripts and logs are in `research/round9/redteam/` and the findings are summarised here):
  - Our compute by class (kernel gains per CPU-h): random-like (independent + random-half mixed/shared) 0.017
    (5 in 298 CPU-h), pure shared 0.44 (46 in 104), pure multiplicative 0.13, pure mixed 0.12, < 20 targets 0.016.
    Random-like puzzles hold 78.2k of the score and took 84% of public gains in the last 10 days.
  - Refuted or unsupported: "random-like at the floor" (round 4; those classes fell 5.4% since), "fresh lineages
    dead" (round 7; the 20 Nov public program fails the same polish test), "local search cannot re-base" (annealing
    turns over ~77% of values while improving), "structured at planted cost" (round 5; rested on one puzzle that never
    moved; pure classes then fell 6-8%; ~100-300 slack left). Confirmed: independent targets are uniform random
    (no planted solution; slack only from sharing).
  - Frontier trend on independent puzzles: multiplications -12% in 17 days at constant additive work, more big shared
    non-target values (our constructors are product-centred).
  - Actions: fleet queue split (conv_pure prior 1.0, random-like conv 0.1; TPU sweeps pure puzzles first). Replay
    control running locally (2 cores, `research/round9/replay/`): 2.5 h triwalk live annealing from the 27 Nov
    programs of 4 independent puzzles the public took down by 6-7 each. Recovers about half: random-like needs long
    runs (re-cut the fleet). Recovers ~0: drop random-like from our compute.
- Theory (`research/round9/theory/PLAN.md`): slack is spread thinly over random-like content (last 9 days of public
  descent: independent 47%, mixed 30%, shared 20%, multiplicative 2%); most public gain is catch-up (residual predicts
  later gain, r = 0.70); improvements replace most values (median 80% new on independent). Counting rules out joint
  re-basing, lattice bases, hub scans and exact top-layer optimisation. Primary method: replica-exchange triwalk
  (being built: `research/round9/rex/`), allocated to shared/multiplicative where gains survive public merges (all 5
  of our surviving gains are there). Expected 400-900 net in four weeks of TPU quota; 1,500 only if replica exchange
  gives ~3x (unmeasured). Backup: exact CP-SAT exchange over the divisor lattice (multiplicative / smooth shared).
  Note: targets only have to appear once (validator); triwalk's scheduler already frees them after the last use.
- Benchmark B1 (replay control at scale, queued for the next TPU session, first 45 min): 60 puzzles (30 pure
  structured, 30 random-like) from their 27 Nov programs, the public's later drop as the yardstick; equal CPU per
  puzzle as 20 x 180 s, 6 x 600 s or 1 x 3600 s of tw_live (pool entries `replay: b1`, portfolio part R first,
  no hot re-runs). Analysis: per class, recovered = len0 - len (best per puzzle and schedule) vs the public drop.
  The queued v2 could not be replaced (one TPU batch session per account, no cancel API), so B1 runs in v3.
- Research agents (round 9): theory/slack analysis, other-contest transfer, GPU/large-neighbourhood design, red team
  of our negative results. Reports go to `research/round9/*/`.
- Transfer (`research/round9/transfer/IDEAS.md`, 7 Dec ~03:45 UTC): no literature construction or contest technique is
  a 1.4k lever (Yao/Pippenger/Bos-Coster 250+ vs 163 for 30 x 40-bit targets; digit methods ~10 ops per target vs
  5.38). Every target's exclusive cone is at the exhaustive single-cone floor (5/6/7 at 40/50/60 bits), every pair at
  or below twice the floor: group rebuilds ("lever B") have ~85 instructions left in total. 99% of accepted states are
  new (tabu/hashing pointless). Raising registers to 64-200 gives nothing in 75-150 s. New: on 60-bit puzzles 94-98%
  of feasibility checks fail even 25 swaps from a feasible program, so a shorter set found there is tested once and
  dropped; a heavy scheduler rescues 16 of 49 failed states. This partly contradicts theory E1-E4 (no descent with
  400 registers, 0 lost records in 4 min); both used minutes, a gain event needs hours.
  - Built from it (Opus agents, results pending): P1 register-aware triwalk (`research/round9/p1/`; step 0 = heavy
    re-schedule of lost shorter sets plus a lost-set counter; kill if < 1 lost set per 2 CPU-h on 60-bit), and the
    theory's backup, exact CP-SAT exchange over the divisor lattice for multiplicative / smooth shared puzzles
    (`research/round9/lattice/`; positive control from a weak program first).
  - Not built: P2 plateau potential (register slack at 46 as a tie-breaker, then a learned model on state features);
    CP-SAT local branching over triwalk's candidates. Revisit if P1 / replica exchange show the walk is the bottleneck.
- Local replay verdict (7 Dec 08:10 UTC, `research/round9/replay/`): 2.5 h of tw_live from the 27 Nov programs of
  4 independent puzzles the public later took down by 6-7 each: 0239 167 -> 167, 0702 205 -> 205, 0848 242 -> 242,
  0107 236 -> 236 (the last two cut at 8,040 of 9,000 s by a container restart at 08:11; ~10 CPU-h, 0 recovered; after the first heating the walk stays 4-13 above its start). Decision rule
  applied: random-like puzzles are out of our compute. `skip_classes` is now ["small", "rand"] in tasks, tasks_local
  and tasks_tpu (backup `fleet_config.before_norand.json` in the scratchpad); the 10 random-like B1 replay entries are
  retagged `b1r` (40 CPU-h saved; pool backup `lineage_pool.before_norand.jsonl`). Next TPU session: 294 CPU-h of
  planned tasks, all pure structured (B1 pure 40, lineages 108, conv_pure 76, multiplicative 29, builds 42); the runner
  cycles the list with new seeds after that. Store 125,065 at 08:00, #10 123,582 (gap 1,483), lead over public 0.
- Container restart 7 Dec 08:11 UTC killed all processes (replay, P1 runs, fleet and refresh loops). Restarted per
  section 2 at 08:12: refresh loop, fleet loop, local slot (`local-01`, 2 cores, tasks_local, pure only). P1 agent
  asked to wrap up from its saved runs.
- P1 register-aware triwalk (`research/round9/p1/`, Opus, ~3 CPU-h): KILLED, nothing shipped. The agent's REPORT.md
  write was refused by the harness; not written on its behalf; summary here. Built `tw_p1.cpp` (on the old 1x triwalk;
  VIRT build 48/48 byte-identical to production when no event fires): step 0 heavy re-schedule (8 x 1M) of lost
  strictly shorter sets, step 4 frequent warm feasibility checks (`--chk`), steps 1-3 a live register-aware walk at
  47 effective registers (`--live`). 18 step-0 runs on 12 independent 60-bit puzzles from 27 Nov programs: lost
  shorter sets on 1 of 12 puzzles only (105 on 0638, all 1 shorter), heavy rescue 0 of 105; offline fit48 1 of 25
  (a 261 on 0638, but the store is 249 today). Every lost set is 1 shorter, so rematerialisation (+1) cannot gain.
  A/B on 0638 (600 CPU-s): prod 342 lost sets, chk 31 (95% of checks fail, it mostly blocks the walk), live 216 with
  the closest misses (peak 49); none shorter. Positive control (6 puzzles, 13 CPU-min each): 0 gained vs the public's
  later 6-13. Lead parked (random-like is out of our compute): dump the live walk's peak-49 sets and fit them offline
  (stronger fitter or CP-SAT recombination as in suyongan's public notebook), only from today's frontier programs.
  Data: scratchpad `p1/runs/`, `p1/fit/`.
- Round 10 started (7 Dec 08:20 UTC): Fable agent "learn from public rewrites" (`research/round10/learn/`): diff
  the value sets of pure structured programs the public shortened since 28 Nov (git store snapshots), classify the
  rewrite mechanisms, design one targeted move, positive control on >= 10 pure puzzles from their 28 Nov programs vs
  stock triwalk at equal CPU (kill if not strictly better). Also checked: goodpjw2008's dataset still ships the same
  triwalk.cpp (md5 dd2073...); their size table: 33,856 annealing runs, 32 shorter (1 per 1,000); their newer builds
  are private. Leaderboard 08:05: #1-#3 at 122,583-122,586, #10 123,582, #20 123,949.
- Round 10 verdict (7 Dec ~10:50 UTC): KILLED, no targeted move. The agent's REPORT.md write was refused by the
  permission system, so the findings are summarised here; scripts and logs are in `research/round10/learn/`
  (binaries and pickles git-ignored).
  - What the public rewrites are (133 pure puzzles, 279 instructions since 28 Nov): not short edits. Per puzzle
    66-79% of intermediates are replaced (~53 out, ~51 in) for ~2.1 instructions. Signature: single-use private
    products vanish, targets become sums/differences of values several targets share (type A "private cones
    shrink, shared layer same or larger": 88 of 133 puzzles, 165 of 279 instructions). 57% of added values are
    2+ steps from the old set; we hold no parent/child pair one move apart (2,747 pairs checked).
  - Why triwalk finds them slowly (instrumented copy, 76 improvement events from 20 Nov programs): the last step
    is ordinary (61 of 76 are a swap adding one value), but reaching it needs a median +13 uphill peak and a set
    that already differs in ~67 values after ~11.6k accepted moves. Not division, not register failures
    (0 of 88 schedule calls failed on pure puzzles), not product near-misses.
  - Move tested, "shared-hub rebuild" (one new value through which 2+ private-cone values are re-derived):
    one-shot scan 0 gains on 22,676 / 31,696 / 53,253 verified candidates (28 Nov, 20 Nov, all 418 current pure);
    inside triwalk = stock (28 Nov control: 1 vs 1 of 27; 20 Nov control: 139 vs 136 over two seeds, seed noise
    15-16). Gains come from deep annealing, not a local exchange a proposal generator can aim at.
  - Untested hint: on 20 Nov programs 73 of 76 events came while the up-move probability was above ~0.002 (first
    two thirds of the schedule). Not acted on: Su-YongAn measured equal yield per CPU-h for 20/60/180 s runs, and
    our compute cannot resolve a 1.5x effect (frontier events ~1 per 40 CPU-min).
- Round 11 started (7 Dec ~11:05 UTC), three agents in parallel (`research/round11/`):
  - `d2/` (Opus): CPU port of the public GPU d2 lateral rebuild (nagendraadisesha, Apache 2.0); one-shot scan on
    frontier and 28 Nov programs, then walk + d2 laterals vs stock on the 20 Nov / 28 Nov controls. Kill unless it
    finds strict gains on frontier programs or is >= 1.5x stock; if it passes, estimate yield per T4-hour so the
    user can decide on Kaggle GPU time.
  - `randlike/` (Fable): where the public's random-like gains (84% of public gains, 78.2k of the score) come from:
    sources, Jaccard old/new, register-schedule wins vs search wins; one test only if a lever is reproducible.
  - `scope/` (Fable): outside scan since 7 Dec 05:00, wider literature, leaderboard model to the deadline from the
    LB history, at most three bets worth >= 1,000 instructions with kill tests, or "none clears the bar".
  - State at launch: store 125,062 (= public frontier), LB #1 122,567, #10 123,582; TPU `elf-t01` v2 queued since
    02:07 UTC (no capacity yet); Kaggle c01 v7 / c02 v4 running; local-01 running (2 cores, pure only).
- Round 11 scope verdict (Fable, 7 Dec ~11:20 UTC; scripts and outputs in `research/round11/scope/`, no report file
  written): NO bet clears the bar (>= 1,000 instructions by the deadline or >= 3x triwalk yield).
  - Deadlines (API): final 2027-01-28 23:59 UTC; team merger and new entrants close 2027-01-21 23:59 UTC.
  - Leaderboard now (4,836 teams): silver line (5%, rank 241) 125,052, bronze (10%) 125,064; our store (~125,060)
    sits at the bronze line, so silver needs a lead of ~10 now and 50-100 to be safe at the end. Projection to
    28 Jan: public frontier ~123,900 (123,000-124,500); #10 ~121,500 (lead needed ~2,000, range 1,500-3,000);
    gold ~122,300 (lead ~1,400). Public frontier speeding up slightly (33/day over 7 d, 60-65/day over 1-2 d).
  - Outside since 05:00: only one new method, xinzex "cross-cone cascade" (same-size Horner-3 rewrite of one
    target's private cone T = r0 +- A*(r1 +- B*C), then pruning; 1 strict gain per 1,000 frontier programs;
    plus a register-wall landing for scored_0774 via equal-length basin hopping). Both gains already in our store.
    Open register-wall sets: scored_0450 (258 at 50 registers), scored_0470 (239 at 49). New GPU d2 x d2 notebook
    (yashanathaniel) unverified, attaches an "Other"-licensed dataset (do not reuse). goodpjw annealing now 3.8 saved
    per hour on 20 cores.
  - Literature (population annealing, flat histogram, learned proposals, very large constant multiplication,
    integer complexity): nothing with a transferable number.
  - Oddities: #1 Smart Santa answers wata within a minute (visible #1 is an upper bound); wata gains ~100 per
    12 h; most fast risers are reveals or merges.
  - One cheap test launched as `research/round11/xcone/` (Opus): the cross-cone scan on ~5,000 equal-length triwalk
    plateau variants of 100 puzzles (50 pure, 50 random-like); pass at >= 5 strictly shorter valid programs, kill
    at <= 1. Estimated ~10% to pass.
- Round 11 random-like verdict (Fable, 7 Dec ~11:40 UTC; `research/round11/randlike/`, no report file written): the
  public's random-like gains are the same value-set walk with far more compute; no lever reproducible at small
  compute, no test run. Keeping random-like out of our compute stands.
  - Timeline rebuilt from 105 versions of `ishankarnick/santa-2026-frontier-programs` (Apache 2.0), all re-validated.
    Su-YongAn's release (30 Nov 01:58 UTC) = 1,200 of 1,817 random-like public instructions since 27 Nov (66%);
    their lead was 1,208 on 298 random-like puzzles vs 55 on 47 pure: weeks of private walking (85 threads + GPUs).
  - Steady state since 1 Dec: 187 random-like instructions in 6.46 days (29/day, vs 23 total on pure); 81% single
    steps, median Jaccard 0.655 to the predecessor, ~31 never-seen values per step (deep-annealing signature).
    At Su-YongAn's late 0.03 per CPU-h that is ~1,000 CPU-h/day of public compute; our 0.017 is within noise.
  - Not scheduler or recombination wins: 0 of 676 events have a value set within 2 values of any earlier program,
    0 are covered by the union of earlier programs; register-tight puzzles gained the same share as slack ones
    (2.26% vs 2.07%). "Needs all 48" is mostly an allocation-order artifact (fit48 sample: 30 of 56 old programs
    peak at 48 in given order, 11 after a 3 s refit).
  - Attribution trap: our store tags credit most random-like gains to `pub:prvsiyan/own_finds.csv`, a merge file.
    The latest public frontier version (v1076) is shorter than our store on 0 puzzles: the merge misses nothing.
- Round 11 xcone verdict (Opus, 7 Dec ~13:00 UTC; `research/round11/xcone/NOTES.md`): KILLED. Cross-cone scan
  (xinzex) on 4,477 at-best plateau variants (4,305 distinct) + 3,012 best+1 variants of 100 puzzles: 0 strictly
  shorter programs, 0 equal-length rewrites, 0 candidates. Positive controls pass (scored_0799 218 -> 217 found; the
  whole 1,000-program frontier gives exactly 1 candidate, which is that hit). The scan fires only on an exact
  arithmetic coincidence; plateau variants keep 90-94% of the frontier's values, so the coincidences do not change.
  Pure puzzles never have a target cone of >= 6 nodes, so the scan does not apply there. Note: stock triwalk settings
  climb to best+2 and rarely return; at-best plateau variants need up-move probability ~2e-5 with cap 0.
- Submission (7 Dec 13:50 UTC, user-approved): store 125,057 (validated, invalid 0) via `src/kaggle_submit.sh`,
  ref 59495773, scored 125,057. Leaderboard download at 13:50: rank ~349 of 4,856; silver (5%, rank 242) 125,046,
  bronze (10%, rank 485) 125,058, #10 123,582. User rule (7 Dec): submissions are allowed with no time
  restriction as long as they clear the user's threshold (a >= 5k improvement over the previous submission).
- Round 11 d2 verdict (Opus, 7 Dec ~14:00 UTC; `research/round11/d2/`, `s1/summary.txt`, `s2/summary.txt`): KILLED.
  CPU port of the GPU d2 lateral rebuild (exact oracle; notebook's own islands schedule). Stage 1: 0 strict gains
  on 35 frontier programs (5,270 values, 367 searched exhaustively); on every searched value the best rewrite used
  no fewer new values than the existing chain (frontier chains sit at the d2 limit). Planted 6-chains found.
  Stage 2 with a free oracle at the notebook's T4 call rate: 20 Nov control 146 vs stock 136 (1.07x, needs 1.5x;
  same-day stock rerun 70 vs 76 shows +-6-15 noise); 28 Nov 2 vs 1 of 27. 72% of accepted d2 moves need <= 3 new
  values (triwalk's own rebuild covers them). The notebook's checkpoint programs are not shorter than our store.
- Round 11 conclusion: all four bets killed (d2 lateral, xcone plateau scan, random-like anatomy, scope scan). Engine
  research stops unless new outside evidence appears. Remaining time goes to: hourly public merge, fleet compute on
  pure structured puzzles, TPU sessions when capacity allows, first passes on freshly changed random-like puzzles in
  the last ~10 days, and resubmitting the merged store (subject to the user's submission rule).
- User direction (7 Dec ~14:10 UTC): the goal stays gold or top 10; speed up massively, use all resources, many agents
  in parallel, scale up anything that shows potential, pivot from what does not.
- Round 12 started (7 Dec ~14:15 UTC), seven agents in parallel, shared brief `research/round12/BRIEF.md`; local
  fleet paused (`kaggle/STOP_LOCAL`) so research gets the 4 local cores (Kaggle c01/c02 keep running the fleet):
  - `lineage/` (Opus): lineage factory - generate our own distant equal-length programs and walk them vs walking the
    frontier at equal CPU (24 pure puzzles); PASS at >= 2x with >= 6 events.
  - `speed/` (Opus): triwalk hot-path rewrite, byte-identical search; PASS at >= 1.5x throughput.
  - `learn/` (Fable): learned proposal distribution for the swap move; offline lift >= 2x, then >= 1.4x on the
    20 Nov control.
  - `accept/` (Opus): acceptance-rule sweep (late acceptance, record-to-record, cost caps, restarts, tabu); PASS at
    >= 1.3x over three seeds and not worse on frontier programs.
  - `regwall/` (Opus): strong 48-register scheduler + equal-length basin hopping to land public shorter-but-unfit
    sets (scored_0450 258@50, scored_0470 239@49, others).
  - `alloc/` (Fable): predictor of which puzzles improve next (time-split on public history); PASS at top-10% lift
    >= 3x, then steer the fleet with it.
  - `think/` (Fable): first-principles analysis of how top teams can be 2,000+ ahead; up to five concrete proposals
    with kill tests.
- User decisions (7 Dec ~14:35 UTC): (1) Kaggle GPU approved (T4 x2, 30 h/week) -> round 12 `gpu/` agent (Opus):
  CUDA triwalk-style annealer, one chain per warp, host-side register check; tests on private `elf-g*` kernels,
  <= 6 GPU-h this week; PASS at >= 10x a CPU core-hour, KILL < 3x. (2) Santa may use every free Kaggle CPU session
  (up to 5) when casmi is not using it: `max_kernels` 5, slots c03-c05 on profile `tasks` with 4 h budgets
  (`slot_budget_s`, new in `kaggle/fleet.py`) so freed room returns to casmi quickly; casmi kernels never touched.
  (3) Resubmit whenever the store beats our best Kaggle score: `src/resubmit_loop.sh` (hourly; submits only if
  valid, strictly better, nothing pending and >= 300 min since the last submission; stop with `src/STOP_RESUBMIT`;
  log `store/logs/resubmit_loop.log`). This replaces the old "no automatic submissions" rule.
- Round 12 alloc verdict (Fable, `research/round12/alloc/NOTES.md`): KILL as a predictor (top-10% lift 2.5-2.9x for
  public events, all from class + recency, which the fresh queue already covers; a 17-feature model is worse than
  recency; public hazard is 87% random-like where our engine makes 9x less per CPU-h). Rand hazard after a change:
  0.46/day within 6 h, 0.21 at 6-12 h, 0.12 at 12-24 h, then 0.02-0.05. One own-data signal kept: on the 27 Nov TPU
  session, pure puzzles with size residual < -0.5 gave 1 hit in 61 (0.04 per CPU-h) vs 21 in 111 (0.42); shared
  family 0.43 vs multiplicative 0.13 / mixed 0.15. Applied (7 Dec ~15:10 UTC): `kaggle/queues.py` `size_resid()`
  and profile key `demote_resid` -0.5 (profiles `tasks`, `tasks_local`) put those puzzles last in `conv_pure`
  (164 of 301 today; they still run when the queue empties). Re-measure hits per CPU-h by residual group after
  ~100 CPU-h of `conv_pure`.
- Round 12 think verdict (Fable, `research/round12/think/NOTES.md`): KILL for a 2,000-instruction lever from first
  principles; nothing shorter found. Independent puzzles obey L = T b / log2(5T) within ~2% (7.2 bits per
  instruction; frontier at 70-74% of a counting bound); targets are uniform random (no planted structure). The walk
  never touches the shared layer (96 of 139 non-target values rigid on scored_0010; Jaccard to start 0.70-0.78 all
  run), while 41% of public wins replace >= 10 shared values. Basin hopping by single knock-outs (e8/tw_bh.cpp),
  colder schedules, shorter cycles, recomputation / register relaxation, small-constant layer, alternative arithmetic
  forms: all killed. Compute law (Su-YongAn): gain ~ CPU^0.24, so +2,000 needs ~280k CPU-h against our ~36k; a 2x
  engine is worth 1.18x. Only routes to 2,000 by that arithmetic: a team merger before 21 Jan or 100k+ CPU-h.
  PROMISING (allocation): random-like programs of length >= 200 (132 puzzles, 29.6k instructions, 23.8% of score)
  get 2.3% of goodpjw's public runs with no lower per-run win rate, and catch up 3x slower; our `skip_classes`
  removed exactly them. Applied (7 Dec ~16:10 UTC): `kaggle/queues.py` reserved queue `big_rand` (profile key
  `big_rand` {min_len 200, share 0.3, engine tw_anneal, secs 1800} in `tasks` / `tasks_local`; 32 tasks = 16
  CPU-h per CPU kernel) and portfolio source `bigrand` (TPU part D, share 0.3, P cut to 0.5, cycled up to 6 seeds).
  Kill test: < 0.005 merged per CPU-h after 100 CPU-h. Fixed on the way: TPU part D ('zrand') had been empty since
  'rand' joined skip_classes. Side output: think/variants/equal_length_variants.json (11 validated equal-length
  programs). Next from this verdict: a shared-layer turnover proxy as a gate for engine variants, then tw_rex on it.
- User decision (7 Dec ~16:30 UTC): no team merger. Focus on improving the solution implementation (engines,
  search methods); compute comes later (the user has Colab Pro, so GPU / high-CPU runtimes may be added). The GPU
  agent was told to keep its CUDA annealer portable to A100 / L4 / T4.
- Kaggle GPU blocked (7 Dec ~16:40 UTC): batch GPU session limit 2 is taken by casmi (the user's other project);
  quota 17.3 h used + 11.9 h reserved of 30 h until 12 Dec 00:00 UTC. The GPU agent may push elf-g01 only if a
  slot is free and free quota after reservations >= session + 0.5 h (never eat casmi's time); retries stop after
  2 h. Fallback: a self-contained Colab test package in research/round12/gpu/colab/ for the user to run on Colab Pro.
- Round 12 speed verdict (Opus, `research/round12/speed/NOTES.md`): PASS, ~1.5x (geomean x1.46-1.55 over 6 puzzles
  by method and machine load; identical-work VIRT clock x1.50; twspare x1.43, tw_rex x1.52), outputs byte-identical in
  214 runs (stdout, stderr, --verbose counters, rng state, final and best set hashes; CHECKFAST build checks the new
  shortcut against the full test on every call; -march native / x86-64-v3 / v2 / x86-64). Changes: cached failure
  certificates for tryRemove with per-slot change clocks (answer 91-95% of calls), faster S1(K) build (branch-free
  rows, 8-slot SIMD membership table, prefetch), partial radix sort in the deep step, vectorised K-inverse candidates,
  and a 4 MB per-puzzle leak fix (~Engine frees S1). My spot check with new seeds (7, 8) on scored_0001 / 0331: 4 of 4
  identical. Applied (7 Dec ~17:05 UTC) to `kaggle/engines/tri/{triwalk,twspare,tw_rex_fast}.cpp` (old sources in the
  scratchpad, engines_before_speed/); builds with -march=x86-64-v3 checked. Every fleet engine (tw_anneal, tw_anneal_s,
  tw_live, build_tw, tw_spare(L), tw_rex) gets it with the next dataset version. Not adopted: PGO (+4%, needs a
  profile step). Worth ~1.1-1.2x in gain by the think agent's CPU^0.24 law, more on puzzles that are run-limited.
- Round 12 regwall verdict (Opus, `research/round12/regwall/NOTES.md`): PROMISING for scored_0450, KILL for 0470; no
  program landed. New exchange walk (land48 --mode xwalk: swap 1-3 values alive across the peak steps one-for-one,
  0.5 CPU-s reschedule, accept by score) took 0450's 258-set from 50 registers (14 steps over) to 49 x 2 in 421 CPU-s,
  then stalled 900 CPU-s; 0470 stayed 49 x 4 in 3,000 CPU-s (41 of 43 peak-live values have readers with no other
  derivation). Superset annealer and inject-collapse modes: no movement. Key side finding: the scheduler is very
  noisy; the known-fitting 0774 set scored 49 x 1 / 50 / 49 x 2 after 0.5 CPU-s from three orders and fitted only
  after ~5 CPU-s. CC0 viktorbarbarich / zhurunda datasets: 0 programs shorter than the store. ~2.05 CPU-h. Best sets:
  regwall/logs/best_{0450,0470,0774}_xwalk2.json. Follow-up launched: `research/round12/regcheck/` (Opus) tests
  whether triwalk's cheap register check (1 try x 4,000 iterations every 400 swaps for nal >= 150, rollback on
  failure; onState drops c < best states whose 3 x 60,000 schedule fails) throws away fitting states on large
  programs, which would throttle exactly the big random-like puzzles that now get 30% of compute.
- Round 12 learn verdict (Fable, `research/round12/learn/NOTES.md`): KILL. A 27-feature GBT predicting whether a
  swap candidate is in the next shorter program has offline lift 5.1x at top 10% (2.7x within swap-feasible
  candidates; pure 3.6x, random-like 1.7x), but as a rejection filter in front of the swap move it gave 1.07x stock
  on the 20 Nov control (145 vs 133-136, inside noise; needed >= 1.4x); cheap model 0.94x, up-move bias 0.87x. Oracle
  guide (values of the known frontier program) gives 1.51-1.55x and reaches stock's 60 s level 4-7x faster, so the
  mechanism works with a coherent guide; the model enriches frontier members 4.4% vs 1.1% uniform (oracle 9.8%) but
  pulls toward individually typical values of incompatible programs. Not scaled; guide-from-other-lineage variant
  rated low (lineage-union recombination already found nothing). ~2.1 CPU-h.
- Round 12 anatomy verdict (Fable, `research/round12/anatomy/NOTES.md`): KILL. 152 public random-like steps (gain 200):
  median 34 values removed / 33 added / 27 kept re-derived; 139 of 152 have one winning component (79% of changed
  values); 53% remove >= 10 shared values. New values: 30% one swap from A, 43% one new operand, 27% both new; 52%
  at depth >= 3 inside the new group. No arithmetic relation ties removed to added values (re-basing 6.7% vs 7.2%
  control, scaling 1.6% vs 2.4%); only a direction (fewer mid-size product operands, more big sums). Essential diff
  (CP-SAT in A u B) where solved: 0-14 added values. Replay of a group knock-out macro-move (tw_gk.cpp) from the
  before program, 8 CPU-s: oracle group 0 / 20 wins (removable 11 / 20, best excess 0), essential removed set
  0 / 20 (13 / 20 removable), random and stock 0 / 20. A step is defined by its coherent add-group of 4-14 values,
  ~70% of which need another new value first; removal-side moves cannot supply it. ~28 CPU-min.
- Ops (7 Dec 19:05 UTC): the container restarted ~14:34 UTC and the fleet loop and refresh loop did not come back
  (only resubmit_loop.sh was restarted then), so there was no harvest / dataset version / public merge from 14:02 to
  19:05. Both restarted (`nohup python3 kaggle/fleet.py loop --every 300`, `nohup bash src/refresh_loop.sh`); dataset
  versioned 19:05 with the round 12 speed engines. After any container restart check all three loops with
  `ps -eo pid,args | grep -E "fleet.py|refresh_loop|resubmit_loop"`. Account shows 17 batch CPU sessions in use (the
  user's other projects), so extra slots c03-c05 still wait.
- Round 12 gpu verdict (Opus, `research/round12/gpu/NOTES.md`): UNDECIDED, no GPU session ran (push_retry.py tried
  every 5 min 16:00-18:01 UTC, always "Maximum batch GPU session count of 2 reached" by the user's other project;
  0 GPU-h used). CPU-side done: one-lane reference of the exact GPU algorithm matches stock per proposal on the
  20 Nov control (63 vs stock 76 / 60 with deep; 46 vs 43 without); 32-lane SIMT emulation found and fixed a real lane
  race (missing __syncwarp at four phase starts, real on Volta+), then 288 / 288 slice checks ok. Estimate (not
  measured): 0.3-1.5M proposals/s on a T4 (4-17x a stock core), A100 3-5x a T4; the deep step is ~60-85% of GPU time.
  Ready: kern/elf-g01.py (30 min Kaggle test, push only with a free slot and >= 1 h quota after reservations; weekly
  refresh 12 Dec) and a one-cell Colab bundle `research/round12/gpu/gpu_colab.zip` (colab/run_colab.py: compiles
  for the detected GPU, device invariant check must say `0 bad`, throughput vs stock on the same machine, validated
  yield on the 20 Nov control). Kill rule unchanged: PASS >= 10x a CPU core-hour, KILL < 3x after optimising deep.
- Round 12 proxy verdict (Opus, `research/round12/proxy/NOTES.md`): KILL. "States within +1 of best that replaced
  >= 5 shared values, per CPU-s" ranks variants roughly opposite to their wins: Spearman -0.77 (6 variants) / -0.64
  (8) on the 20 Nov control, -0.37 on 28 Nov; best secondary +0.52 / +0.58. Cause: the count is driven by time at
  excess <= 1; bad descenders (no deep, no rebuild, one-value rebuild) sit there 23-38% of the time in one distant
  basin, stock only 12-14% (mean excess ~3.6). Useful by-product: win counts on the 20 Nov control already rank
  variants with Spearman 0.87 at 6 CPU-min per variant, so the stale control is a cheap, reliable A/B for variants
  with the same moves (frontier transfer unknown). tw_rex on 4 random-like frontier programs (150 CPU-s per arm):
  0 wins either engine. Fast-engine win A/B on the 20 Nov control (6 puzzles x 60 s): stock 37, tw_rex 25 (0.68x),
  tw_spare 16 (0.43x), noise +-6, at far below their design lengths (1800 s / 600 s). ~2.2 CPU-h.
- Round 12 regcheck verdict (Opus, `research/round12/regcheck/NOTES.md`): PROMISING, APPLIED. On 6 random-like frontier
  programs (0002, 0167, 0612, 0748, 0004, 0255; 150 CPU-s each, production args) triwalk's cheap 48-register check
  (1 try x 4,000 iterations every 400 swaps for nal >= 150) failed 905 of 1,153 times and every failure rolled back:
  86% of walk time thrown away (on 0002 / 0167 the walk was reset to the start each time it got within +1). At least
  72% of failures were false negatives (649 of 905 failed sets fit 48 registers with a 100k-iteration scheduler, all
  649 programs pass src/validate.py; by program 0-97%, 0255 is a real wall). Variant: on failure only, a stronger
  scheduler (strongSchedule, own rng stream, CPU capped at --strongshare 0.25 of the run) gets 100k iterations at the
  periodic check and 1M in onState; still-failing shorter sets are kept as up to 8 "walls" printed as
  `W id cost n v1..vn`. Rollbacks -65% / -74%, wasted time 86% -> 46%, states kept within +1 of best 3.3x,
  throughput +2% / -5%; 0 wins in either arm over 3,600 CPU-s (no power at ~0.03 wins per CPU-h). 20 Nov control:
  strong scheduler called 0 times (stock code path). Applied (7 Dec ~20:00 UTC) `regcheck.patch` to
  kaggle/engines/tri/{triwalk,twspare,tw_rex_fast}.cpp (on top of the speed patches; previous sources in the
  scratchpad, engines_before_regcheck/). My check: VIRT builds before / after on 0496, 0691, 0006, scored_0001 x seeds
  3, 9: stdout identical, stderr identical apart from the new `strong a/b strongT t walls n` stats fields; all three
  build with -march=x86-64-v3. runner.py parse_elf reads only R / V blocks, so W lines are ignored for now (a later
  step could collect them for regwall/land.py). Affects programs with >= 150 values (all big_rand tasks). Measure:
  big_rand wins per CPU-h and distinct V programs over the next sessions.
- Round 12 accept verdict (Opus, `research/round12/accept/NOTES.md`): KILL. 20 Nov control, 12 puzzles x 60 CPU-s,
  stock 72 / 70 / 74 (seeds 1-3) on the same binary. Seed 1 ratios vs stock: cost cap 2 / 4 / 8 0.64 / 0.92 / 0.83;
  pUp floor 0.002 / 0.005 / 0.01 1.04 / 1.14 / 1.06 (0.005 over three seeds 225 vs 216 = 1.04x); threshold accepting
  with return-to-best 0.29-0.48 (stopped early); late-acceptance hybrids 0.74 / 0.96; restarts to best / near-best
  snapshot 0.93 / 0.88; tabu 0.72 / 0.00; sticky best level 0.81; descent momentum 0.92. Walk statistics: a new best
  is the tail end of a descent (median peak +10 since the previous best; median 11 proposals after arriving at the
  best level); time at the best level does not pay (4-8x more of it lost 19%); anything that limits height or
  turnover cuts descents. ~4.1 CPU-h. With learn and proxy, this closes acceptance / proposal / gating work on the
  stock move set.
- Round 12 bigctl verdict (Opus, `research/round12/bigctl/NOTES.md`): weak PASS for the regcheck patch; large programs
  barely descend. Large-program control: 12 random-like puzzles (today >= 200) from their 20 Nov store programs
  (git 531da57), slack 5-24 each, 170 total (control.json, in/). 12 x 2 seeds x 120 CPU-s: old check 0 / 24 runs,
  patched 4, strongshare 0.5 3, --cap 1 4 (11 vs 0 over 72 vs 24 runs; P(old = 0 | equal rates) = 0.042; bootstrap 5%
  lower bound on the ratio 2.0). But the absolute yield is ~0.15 instructions per 120 s run (~4.4 per CPU-h, fresh
  runs 1.6), ~75x lower than the 20 Nov pure control (~340 per CPU-h), all from 4 of 12 puzzles; in the cold half the
  walk is >= 3 above its best 56-70% of the time and ~2/3 of CPU goes to rebuild moves. Run length 120 / 300 / 900 s
  equal per CPU within noise. Recommended: keep shipped defaults; no tuning resolvable (1.3x needs ~25 CPU-h per arm).
  The 30% big_rand share rests on the public under-running these puzzles, not on our engine descending there.
  Follow-up launched: `research/round12/decomp/` (Opus): anneal sub-problems (a window of targets, with every value
  the rest of the program needs given as a free start value) with the unmodified engine at its efficient size,
  then splice and re-schedule; measured on this control.
- Submission (7 Dec 23:38 UTC, ref 59514499): 125,040 (store = public frontier 125,042 merged by refresh_public.py
  plus our own 2). Earlier today: 125,057 (13:50) and 125,048 (19:40, resubmit loop). Submitted by hand 237 min after
  the last one (loop gap 300) under the user's "resubmit whenever better" approval, because 125,048 had dropped out
  of bronze. Leaderboard 23:37 UTC (4,918 teams): #1 122,523, #10 123,558, gold cutoff (#19) 123,881, silver (#245)
  125,027, bronze (#491) 125,043; 119 teams tie at 125,042 (the public frontier). 125,040 = rank ~326 (bronze);
  silver needs 13 more, gold 1,159, top 10 1,482. User goal (7 Dec 23:40): at least gold.
- 8 Dec ~00:00 UTC: a teammate is joining the team; their Kaggle account is to be used only for compute. This
  environment holds one Kaggle credential (www.kaggle.com, Authorization = the user's), so the teammate's account
  needs either a separate controller setup or teammate-run notebooks (asked the user). Only the username constant
  kaggle/kapi.py OWNER is account-specific in the fleet code. New agents: `research/round12/scout/` (Opus: recent
  public engines and register-fitting tools, measured on the 20 Nov and bigctl controls) and `research/round13/`
  (Fable strategist: next 2-3 step-change bets, especially coherent added-group generators for large programs).
- Teammate controller (8 Dec ~00:00 UTC, user-approved): new personal cloud environment "Elf teammate Kaggle"
  (env_01QAKjtMxY3smSxUZpnrcJuo; hosts www.kaggle.com, storage.googleapis.com) holds only the teammate's Kaggle key,
  and a second session (session_019wgmNAvmrQcYYVFopaoVNH, branch claude/teammate-fleet) runs the same fleet on the
  teammate's account: `KAGGLE_OWNER=<teammate> FLEET_CONFIG=kaggle/fleet_config.teammate.json
  FLEET_STATE=store/kaggle_state_teammate.json` (5 CPU slots, TPU slot, no local slots), plus the GPU test elf-g01.
  It never submits. Programs flow both ways through git: `src/peer_sync_loop.sh <peer> <own> <session>` (hourly:
  src/sync_peer.py re-validates and merges the peer branch's store/best.json, then commits and pushes our own);
  running here for peer claude/teammate-fleet (log store/logs/peer_sync.log). Handoff: `TEAMMATE_SESSION.md`. One
  environment = one Kaggle identity because the proxy overwrites the Authorization header for www.kaggle.com.
- Teammate fleet up (8 Dec 00:30 UTC, account Preeth980; the new-style key works as Bearer, Basic gave 401): dataset
  Preeth980/elf-compute, elf-c01..c05 running (11 h), elf-t01 (TPU) queued, GPU test elf-g01 queued for a T4.
  Work split (8 Dec 00:35): `kaggle/queues.py` parity_out() + profile key `parity` [2, rem] keeps non-fresh work
  (conv queues, lineages, big_rand, TPU z / build / bigrand parts) on puzzles whose number % 2 == rem; ours rem 0,
  teammate's rem 1 (fleet_config.teammate.json); fresh puzzles run in both fleets.
- Round 12 gpu verdict, measured (8 Dec ~01:30 UTC, teammate account, elf-g01 on 2x T4, 17.6 min): KILL. Device check
  48 chains 0 bad. Throughput per T4: 389-421k proposals/s (deep 0.4), 570k (deep 0), 1.39M (no rebuild), 781-901k on
  frontier inputs, vs stock triwalk 91-126k per core on the same host. But per proposal the GPU walk finds ~4x less
  (0.28 vs ~1.0 per M proposals): 20 Nov control 38 / 44 recovered in 240 s per T4 vs ~50 expected for 4 stock
  core-minutes; frontier front24a/b 600 s per T4: 0 / 0. One T4 ~0.8-1x a CPU core, a 2-T4 session ~2x, < 3x even with
  a free deep step. 0.29 GPU-h used; elf-g02 not run. Outputs: teammate branch elf/store/kaggle_out/elf-g01_v1/.
- Round 12 decomp verdict (Opus, `research/round12/decomp/NOTES.md`): KILL. Windowed decomposition (target window,
  everything else frozen as free start values, unmodified engine on the window, splice + 48-register check) on the
  bigctl control: 2.0 instructions per CPU-h (6 in 10,772 CPU-s over three arms; windows of 40-130 values, 5-30 s)
  vs 3.1-4.4 for the full patched engine: ratio 0.65 (90% CI 0.18-2.0); P(<= 4 | 3x) = 0.010. Gains on the same 3 of
  the 4 bigctl movers, mostly in the first four windows, then stall. Windows behave like the full walk (climb to +18,
  end +1.25 to +2.2); frozen start values keep every move as costly as on the full program; drift stays at Jaccard
  0.73-0.95 to start. Encoding exact (12 x 7 x 20 cases); 91% of changed windows fit 48 registers at the splice.
  Key fact: the bigctl slack is another lineage; the 20 Nov programs have Jaccard 0.07-0.11 to today's store (only
  8-17 of 113-155 shared values survive), so large-program gains came from different lineages, not from descent.
  4.49 CPU-h.
- Ops (8 Dec 01:42 UTC): second container restart. Restarted fleet, refresh, resubmit and peer sync loops; resumed
  the lineage, scout and round 13 strategist agents (their files were intact). After any restart check:
  `ps -eo pid,args | grep -E "fleet.py loop|refresh_loop|resubmit_loop|peer_sync_loop"` (4 processes).
- Round 13 strategist verdict (Fable, `research/round13/PLAN.md`, `NOTES.md`): no step-change bet. Coherent-group
  generator built as an exact "hub exchange" scan (src/hub.cpp: one new hub from the kept pool with <= 4 new values,
  re-deriving 1-2 existing values): positive control reproduced (public step 114, 4 added / 5 removed, 5 CPU-s), but
  1 win in 76 public "before" states (that step) and 0 in 349 standing states (store, pool lineages at store length,
  xcone plateau variants, 20 Nov control). Lateral generator, add-side kick, banned-removal chained kick: all fail
  (the walk undoes kicks; a shared value costs >= 1 even when its replacement group is supplied). Size vs class on
  20 Nov programs: random-like 129-165 recover ~40 per CPU-h (8 events, one seed) vs pure ~340 and random-like 200+
  ~4.4. Plan: (1) hub scan on freshly changed programs (5-15 lasting by the deadline; not built, too small),
  (2) measure random-like < 180 (257 puzzles, 36,850 instructions, 29.5% of score), which the fleet skipped
  entirely, (3) wider joins only if (1) passes. ~1.5 CPU-h.
  Applied (8 Dec ~02:00 UTC) bet 2 as a measured allocation: `kaggle/queues.py` reserved queue loop now also builds
  'mid_rand' (profile key mid_rand {min_len 100, max_len 180, share 0.15, engine tw_anneal, secs 900} in tasks /
  tasks_local of both fleet configs: 32 tasks = 8 CPU-h per CPU kernel) and TPU part E (bigrand source with
  max_len 180, q 'mid_rand', share 0.15; P 0.5 -> 0.4, D 0.3 -> 0.25). Fixed on the way: reserved queues now test
  busy0 (busy_k includes the skipped 'rand' class). Kill test: tw_anneal@mid_rand merged gain per CPU-h < 1/3 of
  the lin / conv_pure arms after ~50 CPU-h across both fleets.
- Allocation / endgame (`research/round9/alloc/PLAN.md`, Fable, 7 Dec ~05:00 UTC). Key facts:
  - Our lead over the public today is 0-1 instruction. All 56 instructions (28 puzzles) of the 28 Nov fleet run were
    reached by public programs, 25 of 28 within three days (`out_own.txt`). E8's "5 surviving gains" are ties.
  - Gross yield 28 Nov: pure structured 0.28 per CPU-h, random-like 0.025, small 0 (51 CPU-h).
  - Modelled retention to the deadline: gain made today 0.43 (pure) / 0.10 (random-like); made on 21 Jan 0.92 / 0.78.
  - Projection (median, 10-90%): final lead ~117 (65-203), final ~123,780; #10 projected ~121,760 (needs a lead of
    ~2,100), gold ~122,430 (~1,470). Top 10 and gold in 0 of 4,000 draws; silver ~85-90%, but only if the merged
    store is submitted (our best submission is 133,862, rank ~2,988). Allocation barely moves this (yield decays
    ~CPU^-0.76, measured by other teams; ours is unmeasured). Routes to top 10: a new method or a team merge before
    21 Jan, both the user's call.
  - Config faults found and fixed (verified by replaying `queues.py` read-only, `simq.py`):
    1. `drop_rate` 0.3 was above every arm's yield (CPU kernels would have been left with no arms after 20 CPU-h):
       now 0.02 with `drop_hours` 60.
    2. TPU portfolio: part A (tw_spareL) took every puzzle and lineage, so the 70% tw_live part got 0 tasks. New
       `keep_shares` step in `build_portfolio` caps parts at the share of the part that ran out of work. Portfolio
       now: R (B1, first), P 75% (tw_live x2 + tw_spareL; fresh, lineages, pure longest first), B 15% (cons7 builds
       on multiplicative pure, `fams`/`pure` options; 43 of 59 such builds landed within 1 and 3 won), D 10%
       (random-like probe, new `zrand` source). Dry run: one cycle = 248 CPU-h, shares hold, runner cycles it.
    3. `skip_classes: ["small"]` (11-12% of CPU at yield 0) in all task profiles.
  - B1 cut from 180 to 60 CPU-h: 10 pure + 10 random-like puzzles with the largest public drops
    (`research/round9/replay/b1_keep20.json`; the others retagged `b1x` in the pool). The runner now runs `nohot`
    (benchmark) tasks only in the first cycle of the list.
  - Lead ledger: `src/refresh_public.py` now keeps the shortest valid public program length per puzzle in
    `store/public_best.json` (seeded from the store; our 21 own-tagged entries seeded as ties) and prints our lead
    over the public each run. Next: credit fleet arms with retained lead instead of merged gain.
  - Not done yet: tagging tasks by pass number to measure our own yield decay (first 3-5 TPU sessions); budget_s
    6,900 if v2 is cut at ~2 h again.
- Engine speed-up shipped (7 Dec ~05:30 UTC, commit ef7b6ae): `kaggle/engines/tri/triwalk.cpp` / `twspare.cpp` now do
  identical work ~2x faster (median x2.02 / x2.15, cells x1.82-2.43). Speed-ups taken from johntaylorai's
  `triwalk2.cpp` (CC0; sparse bloom reset, single-hash S1 puts, reused buffers, flat `users` lists; its new search moves
  not used) plus ours (order-free tryRemove check with the original rerun on success, division-free divisibility,
  prefetched S1 and pair tables, monotone pointer in the deep step). Equivalence: the port agent's VIRT matrix 60/60,
  a checking build 60/60, static and 3x-length runs 15/15; my independent re-check on other puzzles and seeds 48/48
  byte-identical plus a 60-bit run with 11 schedule failures identical. The static fallbacks in
  `kaggle/engines/static/` are still the 27 Nov builds (used only if compiling fails on Kaggle).
- Register wall (`research/round9/regwall/NOTES.md`): none of the three shorter sets fits 48 registers (0774 and
  0470 need 49 at best, 0450 needs 50; an equal-length exchange walk stalls at 49 with overflow on 4 steps; CP-SAT
  proves small windows infeasible, larger ones time out). The bottleneck is exactly one register: freeing any one of
  ~20-30 long-lived values would fit. Store unchanged. Reusable tool: `fit48.py PID --prog|--steps|--values FILE
  [--offer --tag regwall:<src>]`, `walk.py ... --chains --offer`.
- Divisor-lattice exact exchange (theory backup, `research/round9/lattice/`, Opus): KILLED. Positive control failed on
  6 of 6 multiplicative hard puzzles (kill rule: more than half of 10): from weak programs 21-30% above the store,
  neither the global CP-SAT model (145-370k directed recipes after restricting additive triples to ones touching an
  anchor; the literal spec gives 2-15M) nor an exact LNS over the same universe came within 2% (1 instruction gained
  in total, 240 s each). Reasons: the universe built around a weak program holds only 35-70% of the stored program's
  non-target values (the two share 0-4); multiplicative programs are additive webs over small/medium constants, not
  divisor-lattice products (real non-target divisors are 15-20 of 40-60 values; divu.py's 62% counted targets and
  small constants); the universe is dense even 1-2 steps out (4-13k values), so it cannot be cut to CP-SAT size
  without becoming local (SX's failure). Pipeline sanity check passed (a degraded stored program recovers 73 -> 67
  in 60 s). The public LNS takes 0855 from 74 to 71 in 5 s by swapping 16 values out and 13 in. ~1.3 CPU-h.
  Code: `lat.py` (standalone; `--lns` for the exact LNS), `control.py`, `cover2.py`; raw logs `control_runs.jsonl`,
  `control.log`, `cover2.log`. The agent's REPORT.md write was refused by the harness; not written on its behalf.
- Replica-exchange triwalk (`research/round9/rex/tw_rex.cpp`, NOTES.md): built and validated. 6 replicas on one core,
  pUp ladder 3e-4..3e-2 with an adaptive ladder (the fixed one gave 0% top-pair acceptance on 0026; adaptive 27-61%),
  pUp swaps every 4000 iterations, register check only in the 2 coldest replicas. One replica == stock triwalk byte
  for byte (12 cases, virtual clock); all outputs pass `common.check`. Pilot (27 Nov programs, 6 puzzles, 150 s,
  2 seeds, 1.47 CPU-h): triwalk 1 gain, tw_rex 0, exploration equal at best cost and +9% at best+1: too short to
  separate (expected ~0.4 events per arm). It was built on the pre-speed-up triwalk, so an Opus agent is rebasing it
  onto the 2x engine (`tw_rex_fast.cpp`, equivalence both ways) before a TPU A/B at equal CPU against tw_live.
  Fleet flags: `--time 1800 --rb 0.85 --deep 0.4 --reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 --chkcold 2 --adapt 1`.
  - Rebased (`tw_rex_fast.cpp`, md5 088e66c3...): 1 replica == current triwalk 42/42, production flags == old tw_rex
    14/14 (virtual clock), test_rex ALL OK, 1.89x work per CPU-s. My check: through `runner.run_once` it returns valid
    programs (0220, 0879). Shipped as engine `tw_rex` (1800 s): TPU part P is now tw_live / tw_rex / tw_spareL at
    about 40 / 40 / 20% CPU (dry run: 95.8 vs 96.0 CPU-h per cycle), an arm in the CPU kernels' Thompson sampler, and
    B1 gets a tw_rex 1 x 3600 s arm on the same 20 start programs (pool lids `rpb1:<k>:tw_rex:3600:0`, 20 CPU-h).
- Local replay (2.5 h tw_live from 27 Nov programs, old 1x engine, ~70% of a core each), first two: scored_0239
  167 -> 167 (public later 160), scored_0702 205 -> 205 (public 198): nothing recovered. The trace: after the
  initial melt the walk sits 5-13 above best for the whole run and never returns, even at pUp 5e-4 at the end.
  Probe (7 Dec 06:20, fast engine, 300 s on 0702 from its 27 Nov program): ending at pu1 1e-5 (the engine's own
  default) instead of the fleet's 5e-4 ends at the same cost (207 vs 207, best 205); the cold walk freezes in a
  basin at +1/+2. So the end temperature is not the problem; no tw_cold arm. Register checks failed 213 of 230
  (cold) and 89 of 90 (hot) on this 15-digit puzzle: the register wall again (P1).
- Register wall is the identified blind spot (SCOUT.md A3, re-read 7 Dec 06:40): suyongan's team landed 77 wins on
  register-bound puzzles with CP-SAT recombination of the incumbent and stored repairs plus a portfolio of compile
  seeds (removing the fence then repairing: 0 wins); triwalk's author reports 86-100% failed register checks and says a
  register-aware walk is their next step (so the public may close this gap soon); viktorbarbarich rescheduled 188 of
  223 programs at 48 live registers to 47 or fewer (headroom). Calibration: triwalk's author wins ~1 in 1,000 runs on
  100-199 instruction programs; equal-length lineage restarts win 1.14% per run, 4.2% on the first run (suyongan).
  Pointers passed to the P1 agent.

## 2. How to resume

```
cd /home/user/classy/elf
python3 kaggle/fleet.py poll && python3 kaggle/fleet.py arms     # harvest only (safe while the STOP files exist)
nohup bash src/refresh_loop.sh > /dev/null 2>&1 &                 # hourly merge of openly licensed public programs
rm -f kaggle/STOP kaggle/STOP_LAUNCH kaggle/STOP_LOCAL kaggle/STOP_ACCEL
nohup python3 kaggle/fleet.py loop --every 300 >> store/logs/kaggle_fleet.out 2>&1 &   # full fleet (launches again)
python3 kaggle/fleet.py status                                    # slots, arms, per-arm gains
```
Then: read the per-arm results of `elf-t01` (TPU) and `elf-c01/c02` in `store/logs/kaggle_compute.md`; that decides
whether compute on the public engines pays at all (see section 6).
Do not restart `src/submit_daemon.sh`; automatic resubmission now runs only via `src/resubmit_loop.sh` (user-approved 7 Dec: resubmit whenever the store beats our best Kaggle score).

## 3. Standing decisions and constraints (from the user, or from the permission system)

- Goal: top 10 on the leaderboard. Pivot away from anything that, after testing, would improve the score by less than ~5k.
  Do not work on tuning with marginal benefit. Build on the best public methods and programs, not from scratch.
- Submissions: only when our own gains on top of the public frontier are substantial. A plain public-merge submission
  (127,239) was refused by the permission classifier as an unwanted action; do not retry that.
- Compute: Santa may use at most 2 Kaggle batch CPU slots, only when the account has free room. The `casmi-*` kernels
  are the user's other project and are never touched. Santa may use all Kaggle TPU hours (approved 27 Nov). GPU use
  needs asking (shared with casmi). No paid compute (declined 27 Nov). No gcloud credentials exist; do not set any up.
- Local fleet stays at 2 cores: raising it to 4 (`fleet_config.json` `profiles.tasks_local` workers 4 / nice 10) was
  blocked by the permission system; needs the user's direct approval.
- Agents: ease up on expensive agents. Agents never submit.
- Privacy and safety: never send the user's email or details anywhere. The Kaggle credential is injected by the proxy
  for www.kaggle.com; never print or store it; plain curl only (a spoofed browser User-Agent was refused). Everything on
  Kaggle stays private; no posts, comments or votes.
- Third-party material: only openly licensed (Apache 2.0, CC0, CC BY/BY-SA, MIT; Kaggle notebooks default to Apache 2.0),
  attributed in `THIRD_PARTY.md`. Skip "Other"/unlicensed (royalacecat "Other" datasets, Hansen0223 repo). Never use the
  file Amin Ebrahimzadeh says was accidentally public. Downloads are untrusted: separate dirs, read code before running,
  parse with `python3 -I`, never run notebooks wholesale.

## 4. Score history

| Date | Stage | Total |
|---|---|---|
| 18 Nov | Sample baseline / tiny puzzles exact | 1,490,379 / 1,462,369 |
| 18-19 Nov | Round 1: greedy cheapest-target-next engine, repair, restarts (README) | 170,375 |
| 19-20 Nov | Round 2: regret ordering, warm-up, second configs (README) | 162,152 |
| 20 Nov | Public merges + our LNS/fleet (4 submissions 133,977 -> 133,862) | 133,862 |
| 20-27 Nov | Paused | |
| 27 Nov 18:15 | Merge of public frontier (ishankarnick +6,622 et al.) | 127,239 |
| 28 Nov 00:50 | Hourly public merges (pause) | 127,086 |

## 5. What was tried (results, verdicts)

Round 1-2 (own constructor engine, 18-20 Nov): see `README.md`. Greedy cheapest-target-next with a large pool gave ~8x
over baseline; regret ordering ~-4.4k; warm-up for few-start puzzles ~-1.9k. Beam over target order, random orders,
hidden-base seeding, deeper levels: no gain. The own engine ended ~27% above the public frontier of the time.

Round 3 (generator reverse engineering, `research/round3/*/NOTES.md`): five families (independent, mixed, shared,
multiplicative, small/tiny). Shared: targets = M*(B+a)+c off hidden bases built from a reused small pool. Multiplicative:
smooth reused multipliers times one private cofactor; forced seeding harmful (+10%). Independent: targets are uniform
random (peel hit rate 0%). Seeding mined constants into our constructor: -4.7% vs our baseline, still far above public.

Round 4 (`research/round4/beyond`, `headroom`): exact wide-pool cone rebuild at depth 6-7 is dead (< 50 instructions);
no lever above ~0.4k found; public programs for random-like puzzles sit at the floor of single-cone moves.

Round 5 (`research/round5/constructor`, `structured`): exact-liveness rolling-pool constructor 236 vs store 227 on
scored_0001 (public constructors 265-291). Hub injection on top of stored programs: 0. SX exact multi-exchange: no
gains, but the positive control failed (it also calls a 30%-worse program locally optimal), so local optimality says
nothing about global slack. Structured puzzles: public programs already sit at the planted (generator) cost.

Round 6 (27 Nov, after resuming; `research/round6`, `research/round6/replan/NOTES.md`):
- Lever B group rebuilds 0.61 per CPU-h (retired); public engines on the converged frontier 0 in 60 CPU-h (retired).
- triwalk on converged programs 32 x 60 s = 0; triwalk annealing 8 x 300 s = 0; twspare (triwalk + spare-value budget,
  ours) 20 x 180 s = 0.
- CP-SAT exact shrink of annealer supersets = greedy shrink (no gain); on lineage unions no improvement.
- Re-plan constructors (cons6/cons7: keep part of the frontier, re-plan the rest): best +2.9% above the frontier
  (0412: 177 vs 172); cons7 is -6% vs cons5 at 40 bits. Re-plan LNS from the frontier: only ties, polish returns to the
  frontier. Recombination: CP-SAT proves the frontier optimal inside unions of drifted lineages.
Round 7 (`research/round7/NOTES.md`): fresh lineages (cons7 from scratch + up to 35 min triwalk polish) stall 3-16%
above the frontier (0879 +3.0%, 0872 +4.1%, 0078 +8.2%, 0563 +13.4%, 0225 +16.5%, mixed 0670 +14.5%). Dead.
Frontier anatomy (0010, 40-bit independent): cost sits in a layer of ~80 values of 20 bits that products are built from.
Round 8 (`research/round8/NOTES.md`): our triwalk is byte-identical to the latest public one. PGO: no gain. Cached
clock: +5%. A 2x speed-up needs a rewrite of tryRemove / rebuildMove; deferred until compute shows triwalk yields.

Kaggle fleet (`kaggle/`, `store/logs/kaggle_compute.md`): Thompson-sampling fleet over (engine, queue) arms.
Local shards 1-2 (27 Nov 19:09 - 28 Nov 00:50, 2 cores): 0 merged in 11.2 CPU-h. Per arm (fresh / multiplicative
converged): rw_setwalk30 (900 s) 4.0 / 0.3 h, rw_sa30 (900 s) 3.3 / 0.3 h, tw_spare (600 s) 2.5 / 0.6 h; tw_polish@lin
(60 s) 0.3 h (15 lineages walked to equal-length variants). All 0. Kaggle CPU: blocked 18:30-23:30 by casmi holding 5/5
sessions; 2 slots freed at 23:33. Kaggle GPU sessions were checked and skipped: only 4 vCPUs (2 physical cores), the
same CPU as a batch CPU session.

## 6. What we learned (read before planning the next step)

1. The race is compute plus private engines. #1 (Amin Eb) says CPU, ~3,000 credits spent; #2 (hope1337) uses GPUs with
   an unpublished idea; wilan (#22) runs one 16-core box 24/7. wilan's public write-up (177 experiments,
   `wilanw/santa-2026-claude-coding-lb-128524`): by day five every method pays ~1 instruction per worker-hour; new
   program sources move the score, tuning does not; best-of-several deep lineages beats deeper polish of one.
2. The public frontier is a monoculture (~85% of puzzles in one basin) built from the same public engines
   (triwalk, Wang Jakie value-graph search, Ross Wade annealers, Atakan optimizers). Running those same engines on the
   same programs finds what the community finds hours later: our marginal yield is ~0.
3. goodpjw's measured yields (`santa-2026-triwalk-live-annealing`, section 4): converged programs ~1.2 per hour;
   freshly changed programs ~10.7 per hour (9x); triwalk whole-program annealing ~18 per hour on a 20-core machine
   with newer private builds of triwalk.
4. Local search cannot re-base a program; fresh constructions stay in worse basins (3-16% above after polish).
   Exact recombination of lineages finds nothing (proved optimal within the union).
5. Information view: frontier independent programs realise ~6.9 bits per instruction (12.17-bit counting cap);
   private chains of 5-7 ops sit at the information floor (GPU exhaustive rebuilds by Ross Wade and wilan: 0 hits).
6. Negative results need a positive control (SX lesson, and wilan's four false "exhausted" conclusions).
7. Our compute: 4 local cores (fleet uses 2), Kaggle CPU 2 slots when casmi leaves room, Kaggle TPU v5e-8 host
   (~224 vCPUs if Kaggle exposes them all) 20 h/week = ~4,500 vCPU-h/week, about 7x the local machine running all week
   (an earlier "100x" claim was wrong).
8. Public gains in the last 12 h came from: b05204047elias basin-lineage programs 27, asteriospanoras 20,
   hanifnoerrofiq peephole 14, ishankarnick 10, alexchilton 6 (all merged hourly by `src/refresh_public.py`).

## 7. Next steps (in order, as of 7 Dec)

1. Each check-in (cheap, about 15 minutes): `python3 kaggle/fleet.py poll` to harvest, one `src/refresh_public.py`
   merge, then relaunch the TPU session (remove `STOP_LAUNCH` / `STOP_ACCEL`, one `fleet.py poll`, set them again).
   TPU sessions get cut after ~2 h, so the 20 h/week quota is only used if a session relaunches them; at the measured
   ~0.11-0.13 merged per CPU-h a 2 h session (~400 CPU-h) is worth ~50 instructions.
2. Compute test verdict: the public engines pay 0.1-0.8 per CPU-h (best: triwalk annealing on lineages and fresh
   programs). That cannot close the ~1,440 gap by itself (even 10 TPU sessions a week would be ~500).
3. If we commit to weekly TPU cycles: rewrite triwalk's hot paths for 2x+ (tryRemove, rebuildMove; equivalence check
   against the original). It doubles the yield of every session; worth it only together with regular relaunching.
4. The gap is narrowing by itself (public frontier ~46/day faster than #10 over 28 Nov - 7 Dec). Keep merging; submit
   when our own gains on top are substantial or when the merged store would place near the top 10 (user's call).
5. Beyond that: a genuinely new method (none found in rounds 3-8), or a team merge with a stronger team before the
   merger deadline (the user's decision; we never post or contact anyone).
6. Only with the user's approval: Santa on 4 local cores; 2 real Kaggle CPU slots for Santa by capping casmi at 3.
- 2026-12-08 01:46 UTC ops: teammate confirmed mid_rand on claude/teammate-fleet (tasks, tasks_local, tasks_gpu; TPU E 0.15). Both containers restart about nightly and kill the loops; teammate runs an hourly :45 restart check, and our side now has an hourly :17 scheduled health check (trig_01XNC5zCTxbaJkv63Mymu1Ai) that restarts any missing loop (fleet, refresh, resubmit, peer sync). Store 125,033; Kaggle best 125,040.
- Round 12 lineage verdict (Opus, `research/round12/lineage/NOTES.md`): KILL as a lever (formally INCONCLUSIVE, < 3 events
  per arm). Equal CPU 4.8 CPU-h per arm, 24 pure shared puzzles: F (stock from frontier) 0 wins in 96 runs; L (generator
  tw_lin2 + 3 distant lineages) 2 wins, both scored_0758 97 -> 96 (ties: our fleet's conv_pure arm found a third 96 and the
  store already holds 96). Generator: 2,516 valid lineages at 1.72 CPU-s each, but only 188 at best length (5 puzzles);
  +1 lineages: 10 of 54 runs regain the store length, 0 go below. Public frontier on these 24 puzzles has nearly stalled
  (6 unchanged since 25 Nov). Random-like probe (6 programs of 260-265): the walk reaches best length at J 0.72-0.75 on 4
  of 6, but 53 of 54 such states fail the 48-register schedule: on large random-like programs registers, not distance,
  block lineages. ~10.1 CPU-h.
- Round 12 scout verdict (Opus, `research/round12/scout/NOTES.md`, sources and licences in SOURCES.md): KILL. 20 Nov
  control, 12 x 60 CPU-s x 2 seeds: production triwalk 440 per CPU-h; viktorbarbarich LNS v3 port 17.5 (0.04x);
  raunakdey07 elf_lns 2.5 (0.006x); Atakan multiplier frontier 0. Large-program control: all 0. rajakalavala fit.cpp vs
  land48 on shuffled store sets: fit.cpp fits 2 of 3, land48 1 of 3 (complementary); near-miss sets 0450 / 0470 / 0774
  stay at 49 registers in both (confirms regwall). Keep fit.cpp (src/fitrun.py) as a second fitter for any future landing
  step. ~3.45 CPU-h. Nothing added to the fleet.
- 8 Dec 02:30 UTC observation: fleet merged gain on 7 Dec = 1 instruction in 329 CPU-h (~0.003 per CPU-h), 10x below the
  0.03-0.04 Su-YongAn reports at ~28.6k private CPU-h; our private lead over the public frontier is ~9 (store 125,033 vs
  125,042). Launched a yield audit (Fable, `research/round13/yield/`): explain the gap and propose one fleet A/B.
- 8 Dec 02:46 UTC teammate ops: its container stops shortly after each turn, so background loops die; it now runs one
  foreground `fleet.py poll` + one `sync_peer.py` pass at each hourly :45 check-in (launch / harvest / sync hourly).
  Store 125,033 there too; c01-c05 and g11 running, t01 queued for TPU.
- Round 13 yield audit verdict (Fable, `research/round13/yield/NOTES.md`): KILL for a several-hundred lever; the premise
  was wrong. Fleet CPU actually spent is 998 CPU-h (kaggle_state total_cpu_s 3.59M; 52 merged, 91 kernel gain), not
  ~36k (that was the nominal budget to the deadline in round 12 think). Triwalk fleet ran twice: 27/28 Nov 434 CPU-h, 61
  kernel gain (0.14 per CPU-h, but the public later passed 24 of 30 of those rows by 62 more), and 7-8 Dec 449 CPU-h,
  2 gain (0.0045). Lead over the public ledger: 2. Su-YongAn spent ~29x more CPU and started when the public was
  thousands higher; their process (20-180 s jobs from the incumbent, changed first, lineages at +1) is the same as
  ours. Projection, all arms ~0.002-0.005 lasting per CPU-h: today's delivery (~450 CPU-h/day/account, 2 accounts) =
  90-230 lasting by 28 Jan; both TPU quotas fully delivered (~110k CPU-h) = 220-550. Delivery is the binding constraint:
  TPU delivered 3.2 of 40 quota hours (sessions queued 6-12 h, two ended cancelAcknowledged at 70 / 120 min), and our
  account's 5 batch CPU sessions are shared with the user's other projects (log shows 17/5 in use; elf held 2-4).
  Allocation faults (tens each): fresh queue dead for random-like (skip class), slot 1 takes all pure work, big_rand
  ~70% of running CPU (0 wins in 22 CPU-h), lineage arms 63% of 7-8 Dec CPU for 1 win, 33 arms too many to rank.
- Applied (8 Dec ~03:20 UTC) the audit's optional A/B: `kaggle/queues.py` reserved queue `hot_rand` (random-like,
  length >= 100, program changed within 24 h per s['fresh'], newest first, ignore_busy, all_parity, 3 rounds, 900 s,
  tw_anneal) and profile `tasks_hot` (hot_rand share 0.7, big_rand share 0, mid_rand 0.15) on elf-c03 / elf-c04;
  c01 / c02 / c05 stay on `tasks` as control. Dry run: 90 tasks, 54 hot_rand on 28 puzzles (13.5 CPU-h of 19.3).
  Kill rule (fixed in advance): after >= 150 CPU-h of tw_anneal@hot_rand, kernel gain <= 2 -> KILL; >= 5 -> keep, and
  switch it on fully for the last 5 days; 3-4 -> one more 24 h. Record time until the public reaches each win.
  Backups: scratchpad queues.before_hotrand.py, fleet_config.before_hotrand.json.
- 8 Dec 03:25 UTC manual submission 125,033 (ref 59524170, scored 125,033): the bronze line had moved to 125,036 (#491),
  dropping our 125,040 to rank ~627. 125,033 = rank ~351 of 4,933 (bronze). Leaderboard now: #1 122,516, #10 123,558,
  gold (#19) 123,854, silver (#245) 125,020, bronze (#491) 125,036; 27 teams sit at the public frontier 125,042.
- 8 Dec 03:30 UTC user instruction: all Kaggle compute moves to the teammate account (Preeth980), none on
  ograhulrajkumar, to free its slots for the user's other projects. Done on our side: `kaggle/STOP_LAUNCH` (local
  only, excluded in .git/info/exclude so the teammate checkout never gets it), STOP_LOCAL already set,
  dataset_every_s 1e9 (no dataset re-versions). Our fleet loop keeps running only to harvest the kernels still out:
  elf-c03 / c05 end ~04:30 UTC, c04 ~05:20, c01 / c02 (11 h budgets) ~11:40; elf-t01 is queued for a TPU (7.8 h if it
  starts). No API to cancel them from here; the user can stop them in the Kaggle UI. Teammate session asked to drop the
  parity split (cover all puzzles), to run the hot_rand A/B on its c03 / c04 (c01 / c02 / c05 control, same kill rule),
  and to keep TPU and GPU host slots on full quota. Our side keeps the public refresh, peer sync and submissions.
- 8 Dec 03:35 UTC teammate applied the handover: parity removed (its fleet covers all 1,000 puzzles); queues.py with
  hot_rand taken as is; profile tasks_hot on its elf-c03 / c04 from their next relaunch (~11:20), c01 / c02 / c05
  control; its fresh list merged with ours (last 24 h). Hot list limits the arm: 26 puzzles x 3 rounds = 19.5 CPU-h per
  hot kernel per 11 h cycle, so the 150 CPU-h kill checkpoint arrives after ~2 days (accepted). t01 queued for TPU, g11
  on, g12 back at 11:35.
- Round 13 rtune verdict (Opus, `research/round13/rtune/NOTES.md`): PROMISING but marginal; NOT deployed. Control: 20
  random-like puzzles (5 per band 110-199) from their 20 Nov programs (278 slack). Stock 30 per CPU-h at 60 s and 120 s
  (seed noise 2x, 14 of 20 never move); pure of similar length 383 (class factor ~12x, not size). Diagnosis: near-best
  down-moves 2x rarer per proposal and 1.5-2x fewer proposals per CPU-s (rebuild S1 37.5k vs 15-24k, hits 13% vs
  26-46%); 77% of new bests in the first half of a run, then the walk freezes at +2-3. `--cycles 2` (one mid-run
  restart) 1.41x on movers, 1.60x on the full control with fresh seeds (combined 1.49x, 95% 1.04-2.14), but 4 cycles at
  120 s 0.91x, pure 0.81x, fleet 900 s tasks unmeasured. 14 other variants (cap, pfloor, schedules, rebuild / deep /
  big rates, tw_rex, tw_spare) <= 1.2x. 0 programs below the store. ~5.9 CPU-h. Why parked: by the compute law a 1.5x
  engine on random-like is worth ~1.5^0.24 = 1.10x of that band's gain (a few to ~20 lasting instructions by the
  deadline), below the user's bar. Ready-made A/B if wanted: rtune/fleet/mid_rand_profile.json (engine tw_cyc = shipped
  triwalk + `--cycles 2`, 60 s, on mid_rand only); patches/triwalk_cyclen.patch adds an optional `--cyclen S`.
- 8 Dec 05:17 UTC container restart (up 0 min at the hourly check): all 4 loops were down, restarted (fleet loop still harvest-only under STOP_LAUNCH). Store 125,030 (public merges); c03 / c05 harvested 0 gain.
- 8 Dec 06:18 UTC our container now also stops soon after each turn (up 0 min at the 05:17 and 06:17 checks; loops
  dead). New `src/hourly_pass.sh` does one foreground pass: fleet poll (harvest only), public refresh, peer sync,
  resubmit check (GAP 300), commit and push. The hourly scheduled check (trig_01XNC5zCTxbaJkv63Mymu1Ai, :17) now runs
  it instead of restarting loops. First pass: store 125,026, submission held (173 min since the last; next after 08:25).
- 8 Dec 08:26 UTC submission 125,022 (ref 59535790, scored 125,022): rank ~324 of 4,965 (bronze). Lines now: gold (#19) 123,823, silver (#245) 125,009, bronze (#491) 125,026. The bronze line fell 10 in 5 h; we are 4 inside it.
- 8 Dec 10:45 UTC teammate harvest: elf-g11 v1 (GPU host CPUs) 31.3 CPU-h, 0 gain (big_rand 0 / 22.1 CPU-h, fresh 0 / 9.2). big_rand total now 0 wins in ~85 CPU-h across both fleets (62.6 ours). g11 relaunched with mid_rand (23 tasks); first mid_rand data ~18:40. t01 still queued (10.6 h). Store 125,020.
- 8 Dec 11:36 UTC teammate harvest c01-c05 (219.7 CPU-h) + g11 (31.3) = 251 CPU-h, merged gain 4 (0.016 per CPU-h,
  ~3.5x our 7-8 Dec rate): 0891 101->100 (tw_spare@conv_mul), 0737 101->100 (tw_rex@lin), 0087 232->231 and 0552
  208->207 (tw_anneal@big_rand). Per queue: big_rand 2 / 138 CPU-h (0.014), conv_mul + conv_pure 1 / 75, lin 1 / 29.1,
  fresh 0 / 9.2. Relaunched: c01 / c02 / c05 tasks (control), c03 / c04 tasks_hot (81 hot_rand tasks, ~40 CPU-h per
  round toward the 150 CPU-h checkpoint); g12 restored. Teammate store 125,008.
- 8 Dec 11:46 UTC teammate: elf-t01 still queued for TPU (11.6 h); left queued (no cancel API, re-push behaviour over a queued TPU session unknown). g11 v2 and g12 v1 queued for GPUs; c01-c05 running.
- 8 Dec 13:27 UTC submission 124,998 (ref 59548003, scored 124,998): rank ~247 of 5,012, 1 short of silver (#245 124,997); bronze (#491) 125,011, gold (#19) 123,796. Store gains since 08:26: 24 (public merges + teammate fleet +4).
- 8 Dec 14:50 UTC teammate found two fleet bugs. (1) elf-t01 v1 got a TPU after 14.5 h and died at start: pushed 2 s
  after the dataset was created, so the dataset was not attached (same cause as its c01 v1). (2) harvest() downloads
  into store/kaggle_out/<slot>_v<ver> and reads whatever is there, so with shared git and equal slot names it read our
  7 Dec elf-t01_v1 outputs as its own (merged 0, store unaffected; teammate corrected its state). Fixed in
  kaggle/fleet.py (backup: scratchpad fleet.before_harvestfix.py): OUT is per account (store/kaggle_out for
  ograhulrajkumar, store/kaggle_out_<owner> otherwise); a non-empty dest is renamed *.stale.<t> before a download;
  after a dataset create / version the cycle waits 40 s, then polls dataset_status until 'ready' (max 10 min) before
  any Kaggle launch, else launches wait a cycle. Teammate to take fleet.py as is.
- 8 Dec 17:25 UTC check for the user: all elf kernels on ograhulrajkumar are finished (c01-c05 complete, harvested; elf-t01 v3 started on a TPU ~10:59 and ended cancelAcknowledged before 12:17, harvested +3). Nothing elf is running or queued there; STOP_LAUNCH in place. All competition compute is on Preeth980.
- 8 Dec 18:28 UTC submission 124,958 (ref 59560889, scored 124,958): rank ~230 of 5,060, SILVER (#245 124,960, 2 inside). Bronze (#491) 124,974, #100 124,831, gold (#19) 123,767. Store gain since 13:27: 40.
- 8 Dec 22:45 UTC teammate harvest c01-c05 round 2 (219.5 CPU-h): merged 2 (scored_0407 149->147, tw_anneal@mid_rand);
  c02 kernel gain 1 (lin) already beaten by public merges. Round: mid_rand 2 / 44.2 CPU-h (first data, 0.045), big_rand
  0 / 64.0, hot_rand 0 / 46.9, lin 1 kernel / 30.1. Cumulative teammate fleet: merged 6 / 470.8 CPU-h (0.013);
  big_rand 2 / 202 (0.010), mid_rand 2 / 44.2, hot_rand 0 / 46.9 (checkpoint 150 CPU-h at ~2nd harvest after 09:50).
  mid_rand passes its kill test so far (> 1/3 of lin / conv_pure); revisit shifting big_rand share to mid_rand at
  ~100 CPU-h of mid_rand. Store 124,945.
- 8 Dec 23:29 UTC submission 124,943 (ref 59570562, scored 124,943): rank ~242 of 5,081, exactly on the silver line (#245 124,943; ties broken by submission time). Bronze 124,955, #100 124,812, gold 123,760.
- 9 Dec 03:46 UTC teammate: g11 v2 + g12 v1 (62.6 CPU-h) gain 0 (mid_rand 0 / 26.9, big_rand 0 / 19.5). Cumulative: mid_rand 2 / 71 CPU-h, big_rand 2 / 221.5, fleet merged 6 / 533 CPU-h (0.011). GPU quota nearly spent for the week (g11 v3 at 4.47 h, g12 waits for the 12 Dec reset). elf-t01 v2 started on a TPU after 13 h queued (803 tasks, 7.83 h, harvest ~11:45); c01-c05 harvest ~09:50. Store 124,933.
- 9 Dec ~04:25 UTC PAUSE (user instruction "Pause all agents", relayed by the teammate session). Main side: hourly trigger trig_01XNC5zCTxbaJkv63Mymu1Ai disabled; the pending 04:30 resubmit (store 124,930) was killed at 04:28:45 before it ran, so the last Kaggle submission stays 8 Dec 23:29 at 124,943; no fleet, refresh, peer-sync or hourly-pass processes and no subagents running. Teammate side: check-in disabled, STOP_LAUNCH + STOP_ACCEL set; kernels already running (c01-c05, t01 v2) finish on their own and stay unharvested until resume. Store 124,930 is ready to submit on resume.
- 13 Dec 18:16 UTC RESUME (user typed "continue"). Hourly trigger re-enabled; teammate session asked to resume (flags off, check-in on, harvest, relaunch). Leaderboard at 18:16: 5,733 teams; a new public frontier landed 12-13 Dec (about 850 teams submitted today; mode 124,486). Our 124,943 had fallen to rank 1,843. Lines: #1 120,500, #10 122,831, gold (rank 21) 123,309, #100 124,317, silver (rank 286) 124,479, bronze (rank 573) 124,488.
- 13 Dec 18:17 public refresh: +450 (252 puzzles) from viktorbarbarich/santa-2026-best-programs-explained v182 (CC0), store 124,930 -> 124,480; the other 169k public programs added nothing new. Our lead over the public frontier is now only 5 instructions: nearly all fleet gains to date are matched by public work. THIRD_PARTY.md now lists every public dataset that won puzzles in the store.
- 13 Dec 18:18 UTC submission 124,480 (ref 59823318, scored 124,480): about rank 287, 1 instruction short of silver (124,479).
- 13 Dec 18:21 UTC Round 14 launched: one research agent (frontier forensics, research/round14/frontier/). It will diff the store before and after the 12-13 Dec public jump, identify the public methods behind it (open licenses only), bench the best candidate engine against triwalk locally (4 cores, about 60 min) and give a verdict on the gold gap (1,171 instructions). The teammate session was told about the 124,480 store and asked to pull it and re-version the fleet dataset before relaunching.
- 13 Dec 18:18 teammate harvest after the pause (from its report): merged 7, 0 rejected. t01 v2 (TPU, cut after ~1 h / 234 CPU-h) gave 4 (lin 1, fresh 3; big_rand 0 / 55.3, mid_rand 0 / 33.2). g11 v3 gave 1 (lin). c01-c05 round 3 (219.5 CPU-h) gave kernel gain 3, all hot_rand, merged 0. hot_rand A/B: 121.7 CPU-h, kernel gain 3, merged 0. Cumulative: mid_rand 2 / 141 CPU-h, big_rand 2 / 326, fleet 11 / 1,005 CPU-h. Relaunched t01 v3 and g11 v4 (GPU quota reset), apparently before it heard about the 124,480 store; c01 / c02 / c05 at its next cycle.
- 13 Dec 18:22 hourly pass: peer sync +5 (3 puzzles), store 124,480 -> 124,475 (4 under the current silver line). Not submitted (300-min gap; the next chance is ~23:18 UTC via the hourly trigger).
- 13 Dec 18:22 BUG in src/kaggle_submit.sh, now fixed. Kaggle answered the submissions-list call with 429. The script read empty values, each bash comparison errored as false, and it went on to request an upload URL 4 min after the last submission. That request also got 429, so nothing was submitted. Fix: the list call must return HTTP 200, and LOCAL, BEST, AGE and PENDING must all be integers, else exit without submitting. Tested: syntax check, the guard on '', 'abc' and '12', and a live run correctly refused on the gap.
- 13 Dec 18:23 teammate: pulled the 124,480 store; its store is 124,475, the same as ours after the 18:22 sync. Dataset force-versioned and confirmed ready. c01 v5, c02 v4, c05 v4 and g12 v2 launched on the new programs. t01 v3, g11 v4 (queued) and c03 / c04 v4 (running hot_rand on 2 puzzles) were pushed at 18:17 with the old programs: compute on stale starts, but harvest keeps only programs that beat the store. The new CPU kernels are thin (29-64 tasks) until the TPU kernel's ~500 puzzles come back.
- 13 Dec ~19:25 UTC Round 14 frontier verdict: NO VIABLE PATH TO GOLD (research/round14/frontier/NOTES.md, 3.6 CPU-h local bench).
  - The 12-13 Dec "jump" was not a new method. It was 4.6 days of normal public progress, merged in one step after our pause: 98/day, against 92/day on 7-9 Dec.
  - 252 puzzles improved, 442 of 450 on random-like puzzles, mostly lengths 151-300. The shorter programs rebuild one large target's private chain 6-7 instructions deep with an exact GPU meet-in-the-middle (goodpjw inside triwalk, CUDA private).
  - The only public CUDA engine for the move is nagendraadisesha's gpu-d2-lateral-rebuild notebook (Apache 2.0; not nagiss).
  - Bench: triwalk and viktorbarbarich's value-set LNS v3, 30 s per puzzle on 108 improved puzzles, gave 0 gains from the current programs and 0 from the old ones (214 instructions of known slack). Neither open CPU engine finds these moves.
  - Gold gap: the gold line runs about 1,180 below the public frontier, steady (1,191 on 8 Dec, 1,177 now), about 12 days of the whole community's output held privately. Estimated best case for a T4 depth-2 oracle engine: 25-60 gross per week, a lasting lead of 50-200 by 28 Jan. That is at least 6x short of gold.
  - Recommendation: no new CPU engine. A GPU d2 oracle trial would be silver insurance only (kill test: one 9 h T4 run on 150-179 programs, kill at <= 3 gains). The hourly public merge matters most: the pause cost 450.
  - Status: awaiting the user's decision.
- 13 Dec ~20:30 UTC USER DECISION: "Run GPU trial" (silver insurance; gold judged unreachable). Implementation agent (round 14 gpud2) launched to build nagendraadisesha's depth-2 GPU oracle walk (Apache 2.0, on goodpjw triwalk) as fleet engine kaggle/engines/extra/gpud2/. The build includes a CPU-oracle fallback for a local end-to-end test, an nvcc compile check, and a GPU-only profile (workers 1, random-like puzzles 150-179). The operator request will go to kaggle/requests/gpud2_trial.md. Plan: 20-30 min smoke session, then one 9 h kill-test session (kill at <= 3 strict kernel gains; 9-15 expected). Teammate asked to hold at least 10 h of this week's GPU quota for it.
- 13 Dec 21:17 teammate: GPU hold in place (GPU accel slots set to none until the gpud2 trial has run). Quota: 2.9 of 30 GPU-h used this week, reset 19 Dec 00:00 UTC. g12 v2 is running (~5 h left) and g11 v4 is queued (7.8 h); worst case about 14 h stays free for the trial.
- 13 Dec ~22:05 UTC gpud2 engine READY (implementation agent; reviewed).
  - Files: kaggle/engines/gpud2/ (gpud2.cu, gpud2_engine.hpp, gpud2_build.sh), research/round14/gpud2/ (profile_tasks_gpud2.json, run_local.py, test outputs) and kaggle/requests/gpud2_trial.md (operator steps).
  - Changes to upstream: elf protocol; exact in-engine replay (48 registers, value limits, all targets); regcheck strong-scheduler fallback; a fix so a chain's best is replaced only by a strictly shorter program (upstream could take a longer one); Horner kernel (--horner 1); --selftest; -DGPUD2_CPU_ORACLE stand-in for local tests.
  - Build: gpud2_build.sh never falls back to CPU and prints "GPUD2 BUILD FAILED: <reason>".
  - runner.py: opt-in log_engine() helper (10 lines plus 2 call sites), used only by engines with log_tag (only gpud2). Existing engines are unaffected.
  - nvcc 12.6 locally: fat binary with sm_60 and sm_75 cubins plus compute_60 PTX (checked with cuobjdump). The self-test fails loudly without a driver, as intended.
  - Local CPU-fallback end-to-end through the real runner: 5 tasks x 40 s, exit 0, built engines ['gpud2']; a padded 180-instruction program came back at 178 and validated; invalid 0.
  - Profile tasks_gpud2: gpu, workers 1, 150 s tasks, random-like puzzles 150-179, all parity, other queues off; 138 tasks on 138 puzzles.
  - Plan: smoke on elf-g12 (1500 s), then 9 h (32400 s). Kill rule: kernel gain <= 3 kill; 4-8 or >= 9 report and wait for the user.
  - Risks not retired locally: real GPU speed, Kaggle nvcc and driver match, P100 vs T4.
- 13 Dec 21:53 teammate: gpud2 trial set up on claude/teammate-fleet. It took only the gpud2 engine files, runner.py, NOTICE_engines.md, THIRD_PARTY.md and the request from dc766d0. Profile tasks_gpud2 added verbatim; dry run 138 tasks on 138 puzzles; dataset re-versioned with the gpud2 sources. GPU slots: smoke entry only (elf-g12, budget 1500 s); tasks_gpu stays held. The smoke run launches after g12's current tasks_gpu session ends (~02:15 UTC), so ~02:46 at the teammate's check-in. Its check-in prompt now carries the trial steps (smoke checks, 9 h session only if clean, kill rule, never a second 9 h session).
- 13 Dec 23:18 UTC submission 124,471 (ref 59832411, scored 124,471): rank 274 of 5,767, SILVER (silver line rank 288 at 124,474; bronze 124,483; gold rank 21 at 123,307; #10 122,698; #1 120,300). Store gains since the 18:18 submission: peer +5, public +4.
- 14 Dec 02:46 UTC gpud2 smoke LAUNCHED on the teammate account: elf-g12 v3 [tasks_gpud2/gpu], 12 tasks (mid_rand 150-179), budget 0.42 h; smoke entry removed, no GPU entry active. elf-g12 v2 (tasks_gpu) harvested first: 0 / 31.3 CPU-h (big_rand 0 / 20.8, mid_rand 0 / 5.8, fresh 0 / 4.8). Smoke check due ~03:25.
- 14 Dec 03:26 UTC gpud2 SMOKE FAILED AT BUILD (teammate): Kaggle's GPU image now has CUDA 13.0 (nvcc 13.0), which dropped Pascal; our fixed gencode list asked for compute_60, so nvcc stopped with "Unsupported gpu architecture 'compute_60'" even though the GPU was a T4 (7.5). Engine never ran; ~0.2 GPU-h used. Teammate stopped the trial per the request (no 9 h entry, tasks_gpu still held). GPU quota left this week ~19 h.
- 14 Dec 03:35 FIX gpud2_build.sh: the gencode list is built from `nvcc --list-gpu-code` / `--list-gpu-arch`: sm_60, sm_75 and the detected GPU, each only if supported, plus PTX for the lowest supported (fixed old list kept as fallback for an nvcc without those flags). Tested with local nvcc 12.6 (60 + 75, compute_60 PTX), a CUDA 13 test double (skips sm_60, builds sm_75 + compute_75 PTX) and a simulated T4 (same); each compiled and reached the self-test, which fails here only for lack of a GPU. This was a build bug, not a result, so the approved smoke is being retried.
- 14 Dec 03:31 UTC gpud2 smoke RETRY launched (teammate): elf-g12 v4 [tasks_gpud2/gpu], 12 tasks, 0.42 h, with the fixed build script; dataset re-versioned, no GPU entry active. Log check ~04:10.
- 14 Dec 04:19 UTC submission 124,462 (ref 59845067, scored 124,462): rank 285 of 5,785, silver by 2 (silver line rank 289 at 124,464; bronze 124,475; gold rank 21 at 123,302). The silver line fell 10 in 5 h, about as fast as our store (public +9 in the same time): we hold silver only by merging hourly.
- 14 Dec 05:20 teammate: gpud2 smoke retry elf-g12 v4 is still QUEUED on Kaggle (no GPU assigned since 03:31); elf-g11 v4 (tasks_gpu, launched before the hold) is running until ~06:15. The excerpt follows after harvest.
- 14 Dec 05:46 teammate harvest: c01-c05 (219.6 CPU-h, mostly on the post-frontier store) gain 0 (big_rand 0 / 59.9, mid_rand 0 / 71.8, hot_rand 0 / 87.9). Cumulative: mid_rand 2 / ~213 CPU-h, big_rand 2 / ~386, fleet merged 11 / 1,256 CPU-h. The CPU fleet now yields ~0, as round 14 predicted.
- hot_rand checkpoint reached: 209.6 CPU-h, kernel gain 3, merged 0. Decision (main session): one more 24 h, since c03 / c04 v5 are the first round with a real fresh list (148 tasks each), judged on MERGED gains. At ~15 Dec 04:30: merged <= 2 kill (c03 / c04 back to standard tasks), >= 5 keep, 3-4 report.
- gpud2 smoke retry still queued for a GPU (2.3 h); g11 v4 frees the other slot ~06:15.
- 14 Dec 06:46 teammate: elf-g11 v4 (tasks_gpu, 31.3 CPU-h, conv_mul / conv_pure) gain 0. The gpud2 smoke retry has been queued 3.3 h with no other GPU session of ours running, so the wait is Kaggle T4 capacity. hot_rand extension acknowledged (decision ~15 Dec 05:00 on merged gains).
- 14 Dec 08:47 UTC gpud2 SMOKE CLEAN (elf-g12 v4 on a Tesla T4).
  - Results: built engines ['gpud2']; 10 runs of 150 s, dev=Tesla_T4_cc7.5 on every run, invalid 0, no exit or timeout lines; Horner hits 44-424 per run; 1,300-1,850 oracle calls per run.
  - qms median 57.5 ms, about 2x upstream's 20-35 ms. Not a correctness issue.
- 14 Dec 08:47 UTC 9 h kill-test session launched (elf-g12 v5, 9.00 h) with a SETUP DEFECT: only 9 tasks on 9 puzzles. The CPU kernels relaunched at 05:48 had taken most 150-179 random-like puzzles through their mid_rand queues, so they were busy. It cannot be cancelled.
- Decision (main session):
  - Let v5 run and report its gains per puzzle.
  - After the CPU kernels end (~16:50), relaunch them with mid_rand share 0 (it gave 2 / 213 CPU-h on CPU), then run ONE extra 4.0 h gpud2 session on elf-g11 on the freed pool (aim > 90 tasks). It uses this week's remaining ~4.4 GPU-h, which would otherwise expire on 19 Dec.
  - tasks_gpu stays held (0 / 62.6 CPU-h in its last two sessions).
  - Kill rule over both sessions: total strict kernel gains <= 3 kill; otherwise report and wait for the user. No further GPU sessions without the user.
- 14 Dec 08:48 teammate: acknowledged v5 runs to the end, tasks_gpu held and the qms note. It declined the extra 4 h gpud2 session without the user's explicit approval (beyond "one smoke + one 9 h"); a fair reading. The question is put to the user; without a yes before ~16:50 UTC, v5 is read alone with the 9-puzzle caveat.
- 14 Dec 09:20 UTC submission 124,457 (ref 59858691, scored 124,457): rank 298 of 5,822. The silver line (rank 291) is now exactly 124,457 and ties go to the earlier submission, so we are just outside silver (bronze 124,468; gold rank 21 at 123,249). The line moved 7 in 5 h, as fast as our public merges; staying in silver needs a few instructions of our own lead.
- 14 Dec 14:21 UTC submission 124,456 (ref 59871835, scored 124,456): rank 315 of 5,871, bronze. Silver (rank 293) is now 124,453, 3 below us; bronze 124,467; gold (rank 21) 123,189. Public merges gave only +1 in 5 h while the silver line moved 4: the frontier near silver is now made of private work we can't merge.
- 14 Dec 16:50 UTC: no user answer on the extra 4 h gpud2 session, so it does not run. The 9 h session elf-g12 v5 (9 puzzles, ends ~17:50) is judged alone with the 9-puzzle caveat. Store 124,454 at 17:18 (public +1 per hour lately).
- 14 Dec 17:46 teammate harvest: c01-c05 (219.7 CPU-h) gain 0 (big_rand 0 / 63.0, mid_rand 0 / 42.8, hot_rand 0 / 74.0 in extension round 1 of 2, lin / conv 0 / ~40). Relaunched with the usual config.
  - Since the 13 Dec frontier merge the fleet has merged 0 in ~600 CPU-h; fleet total 11 / 1,507.5 CPU-h.
  - elf-g12 v5 (gpud2, 9 h, 9 puzzles) has NOT started: it has waited 9 h in Kaggle's T4 queue (the "launched 08:47" meant pushed). t01 v3 (TPU) has been queued 23.5 h.
  - Kaggle accelerator capacity, not our quota, now limits the GPU trial.
- 14 Dec 17:50 UTC RESUBMIT GAP 300 -> 55 min (src/hourly_pass.sh and the hourly trigger prompt). The 300 min was our own conservative choice, not a Kaggle limit: the competition allows 100 submissions a day (maxDailySubmissions 100). The user's rule is "resubmit whenever better", and leaderboard ties are broken by submission time, so prompt submission matters at the silver line.
- 14 Dec 17:50 UTC submission 124,454 (ref 59881097, scored 124,454): rank 312 of 5,900, bronze; silver (rank 295) 124,451, 3 away; bronze 124,465; gold (rank 21) 123,174.
- 14 Dec 19:19 UTC submission 124,453 (ref 59884425, scored 124,453): rank 314 of 5,911, bronze; silver (rank 295) 124,451, 2 away; gold (rank 21) 123,173.
- 14 Dec 22:18 UTC hourly pass: public refresh +1 (store 124,453 -> 124,452), peer 0. Submitted (ref 59889387, scored 124,452): rank 316 of 5,930, bronze. Lines: gold (rank 21) 123,172, silver (rank 296) 124,449, bronze (rank 593) 124,463. Silver is 3 away; the public frontier keeps moving the silver line about 1/h.
- 15 Dec 03:18 UTC hourly pass: public refresh +1 (store 124,452 -> 124,451), peer 0; the four passes from 23:17 to 02:17 found nothing (refresh checked: working, 0 public-best updates, our lead over the public still 10). Submitted (ref 59899563, scored 124,451): rank 329 of 5,962 (6 teams tie at 124,451; the latest submission ranks last among ties), bronze. Lines: gold (rank 21) 123,156, silver (rank 298) 124,446, bronze (rank 596) 124,462. Silver is 5 away and drifting: the silver line moved 124,449 -> 124,446 in 5 h while public merges gave us 1.
- 15 Dec 04:46 UTC GPUD2 9 H SESSION HARVESTED (teammate report). elf-g12 v5 ran 19:45-04:45 after 11 h in Kaggle's T4 queue. Kernel gain G = 1, merged M = 1: scored_0010 167 -> 166 at 349.5 min. 215 runs on only 9 puzzles (0010, 0030, 0231, 0234, 0318, 0322, 0422, 0849, 0864; 23-25 runs each, vs 138 puzzles planned, because the CPU mid_rand queues had claimed the 150-179 puzzles); invalid 0; Tesla T4 cc7.5 on all runs; median qms 63.3 ms (50.3-126.2); Horner hits 40,221 in total; 9.0 CPU-h. Kill rule G <= 3 -> KILLED: the teammate removed profile tasks_gpud2 from fleet_config.teammate.json (engine files kept in kaggle/engines/gpud2/). Caveat: only 9 puzzles were covered. GPU quota ~4.4 h left until the 19 Dec reset; tasks_gpu still held.
- 15 Dec 04:49 UTC off-schedule pass to merge the gpud2 gain promptly (ties break by submission time): peer +1 (store 124,451 -> 124,450). Submitted (ref 59902091, scored 124,450): rank 331 of 5,975 (9 teams tie at 124,450), bronze. Lines: gold (rank 21) 123,129, silver (rank 298) 124,445, bronze (rank 597) 124,462. Silver 5 away.
- 15 Dec 05:01 UTC HOT_RAND KILLED (teammate report, checkpoint rule merged <= 2). The 24 h extension merged 0 in 148 CPU-h of tw_anneal@hot_rand (c03/c04 v5 + v6). Whole A/B: 357.6 CPU-h, kernel gain 3 (all in round 3), merged 0. slot_profiles elf-c03/elf-c04 are back to "tasks"; c03/c04 v7 (launched 05:00 on tasks_hot with 36 hot_rand tasks each, ~9 CPU-h) run out as is. This round's harvest (c01 v7, c02-c05 v6; 219.5 CPU-h): 0 (big_rand 0/48, mid_rand 0/36.1, hot_rand 0/74, lin/conv 0/~61). Since the 13 Dec frontier merge the whole fleet has merged 1 (gpud2's 0010) in ~1,200 CPU-h. Cumulative CPU mid_rand 2/~292, big_rand 2/~497. The CPU fleet costs no money (free Kaggle CPU on the teammate account) but is not producing; whether to stop it is still the user's open question (default: keep running).
- 15 Dec 06:18 UTC hourly pass: public refresh +1 (store 124,450 -> 124,449; our lead over the public now 11), peer 0. Submitted (ref 59905159, scored 124,449): rank 329 of 5,987 (8 teams tie at 124,449), bronze. Lines: gold (rank 21) 123,125, silver (rank 299) 124,445, bronze (rank 598) 124,461. Silver 4 away.
- 15 Dec 08:18 and 09:18 UTC hourly passes: store 124,449 (public 0, peer 0); no submission needed. Both times the submissions-list call got HTTP 429 and kaggle_submit.sh failed closed as designed. A probe showed the limit clears within ~20 s: it is Kaggle's burst limit, used up by the public refresh's API calls just before (the refresh itself now logs 3 notebook listing failures per run and defers notebooks, 21 carried to the next run; they are delayed, not lost).
- 15 Dec 09:25 UTC FIX src/kaggle_submit.sh: retry HTTP 429 on the list call and on the upload-url call, up to 4 tries 45 s apart; any other failure still fails closed, and a list that never returns 200 still means no submission. Tested: syntax; stubbed curl 429,429,200 proceeds; 429 x4 refuses (rc 1); live run refused correctly (store not better).
- 15 Dec 10:18 UTC hourly pass: public refresh +1 (store 124,449 -> 124,448), peer 0; the list call returned 200 first time. Submitted (ref 59914034, scored 124,448): rank 343 of 6,028 (9 teams tie at 124,448), bronze. Lines: gold (rank 22) 123,099, silver (rank 301) 124,442, bronze (rank 602) 124,460. Silver 6 away (the silver line moved 124,445 -> 124,442 in 4 h while we gained 1).
- 15 Dec 13:18 UTC hourly pass: public refresh +1 (store 124,448 -> 124,447), peer 0. Submitted (ref 59920367, scored 124,447): rank 348 of 6,062 (7 teams tie at 124,447), bronze. Lines: gold (rank 22) 123,053, silver (rank 303) 124,441, bronze (rank 606) 124,459. Silver 6 away.
- 15 Dec 14:18 UTC hourly pass: public refresh +2 (store 124,447 -> 124,445; our lead over the public 11), peer 0. Submitted (ref 59922987, scored 124,445): rank 341 of 6,068 (5 teams tie at 124,445), bronze. Lines: gold (rank 22) 123,051, silver (rank 303) 124,439, bronze (rank 606) 124,457. Silver 6 away.
- 15 Dec 16:46 UTC teammate harvest (c01 v8, c02-c05 v7; 219.6 CPU-h): merged 1, scored_0821 89 -> 88 (tw_rex@lin on c02). Per queue: big_rand 0/64, mid_rand 0/45.3, hot_rand 0/27 (last tasks_hot runs), lin+conv 1/~83. Fleet total merged 13 / 1,956 CPU-h; since the 13 Dec frontier merge 2 merged (0010 gpud2, 0821 lin) in ~1,420 CPU-h. The random-like CPU queues have produced nothing since 13 Dec; lin produces the occasional gain.
- 15 Dec 16:49 UTC off-schedule pass to merge it promptly: peer +1 (store 124,445 -> 124,444). Submitted (ref 59928693, scored 124,444): rank 342 of 6,086 (6 teams tie at 124,444), bronze. Lines: gold (rank 22) 123,051, silver (rank 304) 124,438, bronze (rank 608) 124,457. Silver 6 away.
- 15 Dec 16:55 UTC DECISION (tuning within the existing fleet, no new compute): asked the teammate to move the CPU share from big_rand/mid_rand to lin/conv (keeping a small mid_rand probe), since the random-like queues gave 0 in ~560 CPU-h since 13 Dec and lin gave the only CPU gain. Whether to stop the fleet altogether is still the user's open question.
- 15 Dec 16:51 UTC re-weight done by the teammate (pushed): profile tasks big_rand share 0.3 -> 0, mid_rand 0.15 -> 0.10 (probe), the rest to lin/conv (queue_prior lin 1, conv_pure 1, conv_mul 0.5). Dry run per kernel: 359 tasks = mid_rand 22 / 5.5 CPU-h, lin 137 / 22.0, conv_pure 83 / 11.3, conv_mul 117 / 14.3. Applies from the next launches (the current five end ~03:50 UTC 16 Dec). lin/conv supply: 810 close lineages (<= 1 of best) in a pool of 3,636, 84 untried, 133 with <= 1 try; 418 pure puzzles, 176 with < 1 CPU-h of coverage (median 1.13 CPU-h). Not dry yet.
- 15 Dec 20:18 UTC hourly pass: public refresh +2 (store 124,444 -> 124,442; 3 public-best updates, our lead over the public now 9), peer 0. Submitted (ref 59935071, scored 124,442): rank 347 of 6,106 (5 teams tie at 124,442), bronze. Lines: gold (rank 22) 123,051, silver (rank 305) 124,434, bronze (rank 610) 124,454. Silver 8 away (the silver line moved 124,438 -> 124,434 in 3.5 h while we gained 2).
- 15 Dec 23:18 UTC hourly pass: public refresh +1 (store 124,442 -> 124,441), peer 0. Submitted (ref 59939323, scored 124,441): rank 363 of 6,119 (8 teams tie at 124,441), bronze. Lines: gold (rank 22) 123,043, silver (rank 305) 124,432, bronze (rank 611) 124,450. Silver 9 away; bronze margin 9.
- 15 Dec 23:46 UTC TPU harvest (teammate report): elf-t01 v3 started ~22:45 after 52.5 h in the queue and was cut ("cancelAcknowledged") after ~1 h, the same cut as t01 v2 (13 Dec) and our 7 Dec run. 224 threads = 241.6 CPU-h in that hour. Kernel gain 2 (build_tw@build 1/31.7 h, tw_live@big_rand 1/67.0 h), merged 0: its task payloads were built at launch, 52 h earlier, from pre-frontier programs, and the store was already better. Other arms 0: lin 0/98.8 (tw_live/tw_rex/tw_spareL), mid_rand 0/40.0, fresh 0/3.8; +40 new lineages to the pool. Note lin 0/98.8 on TPU tempers the CPU lin result (1/83). t01 v4 auto-relaunched with only 11 tasks on 5 puzzles (the CPU kernels hold the rest); expect little. Pattern: the TPU gives ~240 CPU-h per ~2-day wait, cut at ~1 h, and its payloads go stale while queued.
- 16 Dec 01:18 UTC hourly pass: public refresh +1 (store 124,441 -> 124,440), peer 0. Submitted (ref 59943440, scored 124,440): rank 374 of 6,129 (9 teams tie at 124,440), bronze. Lines: gold (rank 22) 123,000, silver (rank 306) 124,430, bronze (rank 612) 124,448. Silver 10 away; bronze margin 8 (it held at 11-13 from 14 Dec 22:18 to 15 Dec 20:18, then fell 4 in 5 h; noisy, but 43 days remain to the 28 Jan final deadline, so bronze is not safe on public merges alone).
- 16 Dec 02:18 UTC hourly pass: public refresh +1 (store 124,440 -> 124,439), peer 0. Submitted (ref 59945459, scored 124,439): rank 374 of 6,135 (11 teams tie at 124,439), bronze. Lines: gold (rank 22) 123,000, silver (rank 306) 124,429, bronze (rank 613) 124,448. Silver 10 away; bronze margin 9.
- 16 Dec 03:18 UTC hourly pass: public refresh +1 (store 124,439 -> 124,438), peer 0. Submitted (ref 59947650, scored 124,438): rank 373 of 6,138 (10 teams tie at 124,438), bronze. Lines: gold (rank 22) 123,000, silver (rank 306) 124,426, bronze (rank 613) 124,446. Silver 12 away; bronze margin 8.
- 16 Dec 04:46 UTC teammate harvest (c01 v9, c02-c05 v8; 219.5 CPU-h, last round on the old weights): merged 0. big_rand 0/61.5, mid_rand 0/48, lin 0/~65, conv_pure+conv_mul 0/~45, fresh 0/0.8. Problem with the first re-weighted launch: c01 v10 took 411 tasks (292 puzzles + 133 lineages) and c02 v9 376 (184 + 192), which emptied the free lin/conv pool (busy puzzles and lineages are exclusive per kernel, and tw_anneal_s tasks run only 180 s), so c03/c04/c05 v9 got only the 22 mid_rand probe tasks each and will cycle them for 11 h (can't be cancelled). Supply is fine: 849 close lineages, 124 untried, 155 with <= 1 try; 418 pure puzzles, 97 with < 1 CPU-h (median 1.71 CPU-h).
- 16 Dec 04:50 UTC DECISION: max_tasks ~150 in profile tasks from the ~15:50 UTC launches, so each kernel takes about a fifth of the pool and cycles it with new seeds; big_rand stays at 0 (0 in ~620 CPU-h since 13 Dec, useless as filler). Review rule: if lin/conv merges 0 over the next two harvests on the new weights (~440 CPU-h), take the fleet question back to the user with that number.
- 16 Dec 04:49 UTC cap applied by the teammate (pushed): profile tasks max_tasks 150, big_rand 0. Sequential dry run of 5 launches: 150/150/150/150/108 tasks on 141/119/97/115/56 puzzles; every kernel gets 22 mid_rand + 36-128 lin + conv tasks. Applies from the ~15:50 UTC launches.
- 16 Dec 05:18 UTC hourly pass: public refresh +1 (store 124,438 -> 124,437), peer 0. Submitted (ref 59951403, scored 124,437): rank 385 of 6,145 (12 teams tie at 124,437), bronze. Lines: gold (rank 22) 122,999, silver (rank 307) 124,425, bronze (rank 614) 124,445. Silver 12 away; bronze margin 8.
- 16 Dec 06:18 UTC hourly pass: public refresh +1 (store 124,437 -> 124,436), peer 0. Submitted (ref 59953530, scored 124,436): rank 390 of 6,156 (13 teams tie at 124,436), bronze. Lines: gold (rank 22) 122,976, silver (rank 307) 124,423, bronze (rank 615) 124,444. Silver 13 away; bronze margin 8. Ties are growing (13 teams at our score): many teams track the same public frontier, and the latest submission ranks last among them.
- 16 Dec 07:18 UTC hourly pass: public refresh +6 (store 124,436 -> 124,430; goodpjw2008/santa-2026-dag-lns-programs v986, Apache 2.0, improved 5 puzzles by 6; our lead over the public now 7), peer 0. Submitted (ref 59955611, scored 124,430): rank 347 of 6,163 (8 teams tie at 124,430), bronze. Lines: gold (rank 22) 122,929, silver (rank 308) 124,421, bronze (rank 616) 124,444. Silver 9 away; bronze margin 14.
- 16 Dec 08:18 UTC hourly pass: public refresh +1 (store 124,430 -> 124,429), peer 0. Submitted (ref 59957910, scored 124,429): rank 362 of 6,170 (6 teams tie at 124,429), bronze. Lines: gold (rank 22) 122,929, silver (rank 308) 124,417, bronze (rank 617) 124,438. Silver 12 away (the line jumped 4 in an hour as other teams merged the same goodpjw2008 update); bronze margin 9.
- 16 Dec 13:18 UTC hourly pass: public refresh +1 (store 124,429 -> 124,428; the four passes 09:17-12:17 found nothing), peer 0. Submitted (ref 59967396, scored 124,428): rank 398 of 6,212 (10 teams tie at 124,428), bronze. Lines: gold (rank 22) 122,929, silver (rank 310) 124,409, bronze (rank 621) 124,436. Silver 19 away (it moved 8 in 5 h while public merges gave us 1); bronze margin 8.
- 16 Dec 14:18 UTC hourly pass: public refresh +2 (store 124,428 -> 124,426), peer 0. Submitted (ref 59969604, scored 124,426): rank 389 of 6,217 (12 teams tie at 124,426), bronze. Lines: gold (rank 22) 122,924, silver (rank 310) 124,407, bronze (rank 621) 124,436. Silver 19 away; bronze margin 10.
- 16 Dec 16:46 UTC teammate harvest (c01 v10, c02-c05 v9; 219.5 CPU-h, first round on the new weights, with the uneven launch): merged 0. lin 0/25.3, conv_pure+conv_mul 0/49.8, mid_rand 0/144.7 (c03-c05 cycled their 22 puzzles for 11 h), fresh 0, big_rand off. Supply: 848 close lineages (84 untried, 150 with <= 1 try); 418 pure puzzles (81 with < 1 CPU-h, median 1.91 CPU-h). Relaunched with max_tasks 150: c01 v11, c02-c05 v10, 150 tasks each on 101-139 puzzles + 25-64 lineages, every kernel mixed. Next harvest ~03:50 UTC 17 Dec (~180 CPU-h of lin/conv). Two-harvest rule tally: lin/conv 0 merged over 75 CPU-h so far.
- 16 Dec 18:18 UTC hourly pass: public refresh +3 (store 124,426 -> 124,423), peer 0. Submitted (ref 59977941, scored 124,423): rank 399 of 6,244 (11 teams tie at 124,423), bronze. Lines: gold (rank 22) 122,839, silver (rank 312) 124,401, bronze (rank 624) 124,432. Silver 22 away; bronze margin 9.
- 16 Dec 23:18 UTC hourly pass: store 124,423 (five quiet passes since 18:18; public 0, peer 0). Leaderboard check: rank 404-419 of 6,265 (16 teams tie at 124,423), bronze. Lines: gold (rank 22) 122,839, silver (rank 313) 124,396, bronze (rank 626) 124,431. Silver 27 away; bronze margin 8.
- 17 Dec 00:17 UTC hourly pass: Kaggle API returned HTTP 429 on every call for our account (dataset search, notebook listings, submissions list x4 over ~2 min, and a probe of 3 calls at ~00:22). The refresh scanned nothing this hour (it will catch up next pass); store 124,423 unchanged; no submission was needed anyway. This is a sustained account-level limit, not the burst limit of 15 Dec; our own passes make ~50 calls an hour, so the likely cause is other API use on the same account (the user's other projects, which we leave alone). The fail-closed submit and the retry worked as designed.
- 17 Dec 01:17 UTC hourly pass: second hour of Kaggle HTTP 429 on every call (refresh scanned nothing; list x4 refused; store 124,423, nothing to submit anyway). The 429 carries Retry-After (210 s at 01:20). Waiting out each window with no calls of ours still got 429 with a fresh Retry-After (55 s at 01:24, 25 s at 01:25), so another consumer keeps the window open: other API use on our Kaggle account or a limit on the shared proxy egress. Not ours to change; the hourly pass keeps failing closed and retries each hour. Risk: while it lasts we are blind to public gains and cannot submit.
- 17 Dec 02:18 UTC hourly pass: the Kaggle 429s had cleared (about 2 h in all, ~00:15 to before 02:17). Public refresh +1 (store 124,423 -> 124,422), peer 0. Submitted (ref 59989441, scored 124,422): rank 415 of 6,279 (9 teams tie at 124,422), bronze. Lines: gold (rank 22) 122,823, silver (rank 313) 124,394, bronze (rank 627) 124,430. Silver 28 away; bronze margin 8.
- 17 Dec 04:46 UTC teammate harvest (c01 v11, c02-c05 v10, 219.6 CPU-h, second round on the lin/conv weights, capped at 150 tasks and evenly mixed): merged 0. lin + conv_pure + conv_mul 0 / ~140 CPU-h, mid_rand 0 / 78.9, fresh 0 / 1.1. TWO-HARVEST RULE TRIGGERED: lin/conv merged 0 over ~215 CPU-h on the new weights (75 + 140). Since the 13 Dec frontier the whole fleet merged 2 in ~2,060 CPU-h (about 0.001 per CPU-h, under 1 instruction a day); fleet total 13 / 2,857 CPU-h. The fleet's own arm-drop rule (profile tasks: drop_hours 60, drop_rate 0.02 merged per CPU-h) has now retired every lin and conv_pure arm (best: tw_rex@lin 3 / 172.7 h = 0.017), so the relaunch is thin: c01 v12 140 conv_mul tasks, c02-c05 v11 22 mid_rand each. Supply is not the cause (848 close lineages, 84 untried; 418 pure puzzles). Decision (mine, pending the user's fleet answer): no retuning of drop_hours / drop_rate (that would be tuning for marginal gain); the bandit retires the last arms by its own rule and the fleet idles when none is left. Kaggle CPU has no quota, so this costs nothing. Fleet question brought back to the user with these numbers.
- 17 Dec 04:48 UTC teammate ack: drop rule unchanged; no launches once no arm is left; harvest-only check-ins and dataset versioning continue. The teammate removed the TPU accel slot from fleet_config.teammate.json (it had auto-relaunched elf-t01 after every session); t01 v4 (queued since 15 Dec 23:46, 11 tasks) can't be cancelled and may still run once (~1 h); it will be harvested. No GPU entries. The teammate also put the fleet question to the user in its own chat.
- 17 Dec 06:18 UTC hourly pass: public refresh +2 (store 124,422 -> 124,420; ozertuu/santa-2026-sota-portfolio-programs v118, Apache 2.0, 2 puzzles; our lead over the public 7), peer 0; the 03:17-05:17 passes found nothing. Submitted (ref 59996713, scored 124,420): rank 417 of 6,310 (7 teams tie at 124,420, ranks 411-417), bronze. Lines: gold (rank 22) 122,771, silver (rank 315) 124,391, bronze (rank 631) 124,429, #10 122,028, #1 119,639. Bronze margin 9, silver 29 away, gold 1,649 away.
- 17 Dec 08:18 UTC hourly pass: public refresh +1 (store 124,420 -> 124,419; viktorbarbarich/santa-2026-best-programs-explained v221, CC0), peer 0. Submitted (ref 60001630, scored 124,419): rank 428 of 6,323 (10 teams tie at 124,419, ranks 419-428), bronze. Lines: gold (rank 22) 122,766, silver (rank 316) 124,388, bronze (rank 632) 124,427, #10 122,010. Bronze margin 8, silver 31 away, gold 1,653 away.
- 17 Dec 11:18 UTC hourly pass: public refresh +2 (store 124,419 -> 124,417; sefacicek46/santa-2026-hyperwalk-programs-127988 v330, Apache 2.0, 2 puzzles), peer 0; the 09:17 and 10:17 passes found nothing. Submitted (ref 60007713, scored 124,417): rank 431 of 6,346 (9 teams tie at 124,417, ranks 423-431), bronze. Lines: gold (rank 22) 122,761, silver (rank 317) 124,386, bronze (rank 634) 124,426, #10 121,977. Bronze margin 9, silver 31 away, gold 1,656 away.
- 17 Dec 12:18 UTC hourly pass: public refresh +1 (store 124,417 -> 124,416; ishankarnick/santa-2026-frontier-programs v1933, Apache 2.0), peer 0. Submitted (ref 60010068, scored 124,416): rank 434 of 6,354 (13 teams tie at 124,416, ranks 422-434), bronze. Lines: gold (rank 22) 122,754, silver (rank 317) 124,384, bronze (rank 635) 124,424, #10 121,957, #1 119,579. Bronze margin 8, silver 32 away, gold 1,662 away.
- 17 Dec 15:18 UTC hourly pass: public refresh +1 (store 124,416 -> 124,415; viktorbarbarich/santa-2026-best-programs-explained v224, CC0), peer 0; the 13:17 and 14:17 passes found nothing. Submitted (ref 60017031, scored 124,415): rank 435 of 6,374 (9 teams tie at 124,415, ranks 427-435), bronze. Lines: gold (rank 22) 122,737, silver (rank 318) 124,383, bronze (rank 637) 124,423, #10 121,957. Bronze margin 8, silver 32 away, gold 1,678 away.
- 17 Dec 16:46 UTC teammate harvest (c01 v12, c02-c05 v11, 219.6 CPU-h): merged 0 (conv_mul 0 / 26.3, mid_rand 0 / 191.9, fresh 0 / 1.4); no errors. Relaunched c01 v13 (139 tasks: conv_mul 117, mid_rand 22) and c02-c05 v12 (22 mid_rand each), ending ~04:50 UTC 18 Dec. Arms still active: tw_anneal@conv_mul (27 h), tw_anneal_s@conv_mul (35 h), tw_rex@conv_mul (50 h, likely dropped after this run), tw_anneal@mid_rand. Fleet total 13 / 3,076.5 CPU-h; since the 13 Dec frontier 2 / ~2,280 CPU-h. t01 v4 still queued (41 h). Store 124,415. Keep-or-stop still with the user.
- 17 Dec 17:46 UTC teammate note: mid_rand (and big_rand) get a fixed share in kaggle/queues.py build_tasks before the bandit and never consult dropped_arms(), so the drop rule would never retire them; tw_anneal@mid_rand is at 2 merged / ~780 CPU-h (0.003 per CPU-h, far below 0.02) and still got 22 tasks on each of c02-c05. Decision (mine; the 0.10 share was my re-weighting choice): mid_rand.share 0 in profile tasks from the next launch, so every arm follows the same drop rule; running kernels finish and are harvested. conv_mul continues until dropped; then the fleet launches nothing. The keep-or-stop question stays with the user.
- 17 Dec 17:47 UTC verified on claude/teammate-fleet (771bc05, 8a2f18f): profile tasks now has big_rand 0 and mid_rand 0; the unused profiles (tasks_local, tasks_gpu, tasks_hot) keep their old shares. From the next launch only non-dropped conv_mul arms get work.
- 17 Dec 18:18 UTC hourly pass: public refresh +2 (store 124,415 -> 124,413; viktorbarbarich/santa-2026-best-programs-explained v225, CC0, 2 puzzles), peer 0; the 16:17 and 17:17 passes found nothing. Submitted (ref 60022688, scored 124,413): rank 437 of 6,388 (10 teams tie at 124,413, ranks 428-437), bronze. Lines: gold (rank 22) 122,732, silver (rank 319) 124,380, bronze (rank 638) 124,421, #10 121,957. Bronze margin 8, silver 33 away, gold 1,681 away.
- 17 Dec 19:18 UTC hourly pass: BIG PUBLIC JUMP. ishankarnick/santa-2026-frontier-programs v1957 (Apache 2.0, already attributed) improved 56 puzzles by 88 (store 124,413 -> 124,325; our lead over the public still 7). Peer 0. Submitted (ref 60024434, scored 124,325): rank 320 of 6,391 (3 teams tie at 124,325, ranks 318-320). The silver line (rank 319) is exactly 124,325, so we are one tie-break place outside silver (ties go to the earlier submission). Lines: gold (rank 22) 122,712, bronze (rank 639) 124,395, #10 121,957, #1 119,579. Bronze margin 70 until the other teams merge v1957 (expect that within hours); gold 1,613 away. Any +1 of our own would put us inside silver for now.
- 17 Dec 19:30 UTC USER DECISION: "Start research round" (aim: a gold-level method; gold line 122,712, store 124,325, gap ~1,613). Round 15 launched with three Fable research agents (research/round15/): density (global structure of random-like programs and a constructive scheme aimed at the bits-per-instruction gap: random-like 7.3-7.7 bits per instruction vs pure 9.08), shapes (per-target derivation shapes and operator use, exact optima on small random-like sub-problems to measure true slack), jump (forensics of today's ishankarnick v1957 +88 on 56 puzzles and a survey of public methods since 13 Dec). Opus implements anything that passes. Bar: a measured prototype pointing to several hundred lasting instructions or more by 28 Jan.
- 17 Dec 19:42 UTC USER DECISION (in the teammate session, verified in that session's transcript): "keep going? why would wind down or stop the fleet, keep using compute to improve the score as much as possible." This answers the fleet question and supersedes my wind-down and mid_rand-0 decisions. Teammate applied 7e3bdc8: tasks.drop_rate 0 (the bandit still weights arms by merged rate, none excluded), mid_rand.share back to 0.10, accel slots restored (t01 TPU tasks_tpu, g11 GPU tasks_gpu, g12 GPU gpud2). Launched g11 v5 (20 big_rand/mid_rand tasks, 3.2 h, the rest of this week's GPU quota: 25.1 of 30 h used); g12 waits for the weekly reset; t01 v4 still queued (TPU 1.3 of 20 h). CPU c01-c05 relaunch on all arms at ~04:50 UTC. I told the teammate I have no better measured engine or mix yet (hot_rand, fresh random-like walking, stays killed); round 15 results will be sent if one passes.
- 17 Dec 20:18 UTC hourly pass: public refresh +1 (store 124,325 -> 124,324; sefacicek46 hyperwalk v336, Apache 2.0; 56 public-best updates, our lead over the public now 6), peer 0. Submitted (ref 60026009, scored 124,324): rank 342 of 6,398 (6 teams tie at 124,324, ranks 337-342), bronze. Lines: silver (rank 319) 124,321, bronze (rank 639) 124,331, gold (rank 22) 122,691. The field merged the v1957 jump within the hour: bronze margin 7, silver 3 away, gold 1,633 away.
- 17 Dec ~21:00 UTC Round 15 density verdict (Fable, research/round15/density/NOTES.md): KILL, expected lasting gain 0. (1) The density premise is wrong: the 9.08 bits per instruction on pure puzzles is planted structure. With the whole frontier program as a free pool, a random number of the same size costs 4.1-4.5 new instructions against 3.3-3.6 all-in for the real targets, which explains the 17-20% gap. (2) The frontier already encodes random targets at about the free-pool marginal cost: an exact oracle (all derivations up to 5 new instructions) puts one more random 39-bit target on scored_0023's 152-value program at 5 instructions in 7 of 8 cases, never 4 or fewer (0 of 60 on two puzzles); the frontier's all-in cost there is 5.21 per target. Over nine random-like puzzles (19-39 bits) the frontier all-in cost is 0.87 to ~1.1 times that marginal cost. (3) Global schemes on paper (shared-base Horner, two-hub lattice forms, simultaneous Diophantine hubs, exact division, tables) all cost more than the frontier or need more than 48 registers. (4) Prototypes, all checked with common.check: HUBSCAN +13.1% on six 19-bit puzzles (251 vs 222) and +29% on scored_0773; GSEL (CP-SAT selection) 40 vs 26 on scored_0701. Controls: the oracle reproduced 165 of 165 known private cones (4 or fewer), but the prototypes failed their slack-recovery controls, so the KILL rests on the measurements in (1)-(2), not on the prototypes. 1.3 CPU-h, no downloads, no API calls.
- 17 Dec ~22:00 UTC Round 15 shapes verdict (Fable, research/round15/shapes/NOTES.md): KILL, expected lasting gain 0. (1) No shape beats the generic step: on live pools of 24 frontier programs (mean 45 live values) the first instruction of a derivation resolves 9.8 bits and each further one 6.5, whatever the shape (Horner chains are just the largest sub-family; trees +0.17 bits; division and sum-of-products shapes add 2-3% more values). (2) Division is not under-used (1.9-2.1% of instructions vs a 2-3% share of supply); the value limit is only 1-4x the largest target, so overshoot-and-divide has no room. (3) The frontier is already a dense shared DAG (54-56% of instructions combine two shared values) and spends 5.8 / 7.4 instructions per target (150-199 / 200+), below what private chains from a free 45-value pool would need (6.2 / 7.8). (4) Frontier lengths on 215 independent puzzles follow one linear law in target bits, starts and targets with residual sd 1.95 instructions (0.99%): no per-puzzle slack signal. (5) Exact solver: reaches ~7 helpers from 3 starts, or 2 new helpers from a 30-80 value pool in 6 CPU-s; on 9 mini instances it never beat the walk (proved it optimal on 2). (6) Prototype exhaustive window rebuild: 0 gains on the 24 smallest random-like programs, but its positive control also failed (0 of 50 known slack on older programs), so the KILL rests on (1)-(4). triwalk recovered 18 of 32 known slack on the 10 smallest older programs in 2 x 20 s and 0 from current programs: slack is reached by drifting the whole value set, not by local shapes. (7) #1's ~6% must come from more sharing (joint search), the regime rounds 12-14 sized at a lasting 50-200 for us. ~3.3 CPU-h, no downloads, no API calls.
- 17 Dec 21:18 UTC hourly pass: public refresh +3 (store 124,324 -> 124,321; viktorbarbarich/santa-2026-best-programs-explained v227, CC0, 2 puzzles), peer 0. Submitted (ref 60027984, scored 124,321): rank 350 of 6,403 (9 teams tie at 124,321, ranks 342-350), bronze. Lines: silver (rank 320) 124,315, bronze (rank 640) 124,331, gold (rank 22) 122,690. Bronze margin 10, silver 6 away, gold 1,631 away.
- 17 Dec ~22:30 UTC Round 15 jump verdict (Fable, research/round15/jump/NOTES.md): NEW PUBLIC METHOD, a silver defence, not a step towards gold. All 56 puzzles / 88 instructions of ishankarnick v1957 come from fleongg (dataset fleongg/santa-2026-slow-cooling-engine-and-programs, Apache 2.0, published 17 Dec 18:07-18:20 UTC; notebook santa-2026-slow-cooling-eda-lb-124-331), about 3 days of one desktop PC (about 50 from the new engine on ~150 desktop CPU-h = 0.34 per CPU-h, vs our fleet's 0.011-0.016). Method: CPU-only C++ grand-canonical annealing over value sets (spare values as temperature, one slow geometric cooling, rebuild moves with up to 2 new values plus near-miss product rebuilds up to 5 new values, shrink while cool), started from rough independent programs (their constructor is not published), 8 seeds per puzzle, stop weak seeds at 40%. Gains sit in mixed and shared puzzles of 100-150 instructions; per their tables 1.15 per puzzle-pass at 3.9-5 instructions per target, 0.39 below 3.9, 0 on random-like 5+ per target (53% of all instructions). Reservoir on the 509 untried puzzles under 5 per target: ~250 (120-350), which the public will collect within 1-2 weeks. Bench (2.0 CPU-h, 1 core, 8 of 8 valid): positive control passed (from their starts, 1 seed of 900 s at or below the pre-jump record on 4 of 4 small puzzles); our late-November store works as starts (scored_0769 94 vs pre-jump 95); one seed on two untried 130-150 puzzles ended 3.6% and 8.4% above the record (as predicted for a single seed); nothing below the current store. Expected for us: ~75 gross (50-90), nearly all in the first week; lasting lead 5-25. Gold: the gold line fell ~150 a day over 13-17 Dec (its lead over the public grew from ~1,180 to ~1,620) and the engine fails on the class holding most of that gap. 14 other new notebooks since 13 Dec: no new method. Round 15 overall: density KILL, shapes KILL, jump = silver defence only.
- 17 Dec ~22:35 UTC DECISION (mine, under the user's 19:42 instruction to use the fleet's compute to improve the score as much as possible): replace the fleet's near-zero-yield work with fleongg's engine on all 5 CPU slots from the ~04:50 UTC 18 Dec relaunch, untried 3.9-5 zone first. Kill test: after the first full 12 h round on 5 kernels, kill if gross merged (strictly below the store at harvest) is 5 or fewer; otherwise run the untried list for up to 5 days, then stop. Opus implementation agent launched to vendor the engine (kaggle/engines/slowcool/), build starts from older stores, add the recipe to runner.py, a tasks_slowcool profile and kaggle/requests/slowcool_trial.md, with a local end-to-end test; due 03:30 UTC. THIRD_PARTY.md: added pub:fleongg row.
- 17 Dec 22:18 UTC hourly pass: public refresh +1 (store 124,321 -> 124,320; ishankarnick v1967, Apache 2.0), peer 0. Submitted (ref 60029656, scored 124,320): rank 361 of 6,407 (7 teams tie at 124,320, ranks 355-361), bronze. Lines: silver (rank 320) 124,310, bronze (rank 640) 124,328, gold (rank 22) 122,679. Bronze margin 8, silver 10 away, gold 1,641 away. src/hourly_pass.sh now commits only PROGRESS.md THIRD_PARTY.md store research src submissions, so in-progress kaggle/ code (the slowcool agent) is never auto-committed; kaggle/ code is committed by hand.
- 17 Dec 22:40 UTC slowcool package done (Opus): kaggle/engines/slowcool/ (fleongg's 13 engine files, byte-identical to dataset v2, plus LICENSE and slowcool_build.sh, which picks x86-64-v4 only when the CPU has the AVX-512 flags, else v3, falling back to haswell), kaggle/slowcool/ (sc.py build/exclude/status/dryrun/localtest; queue.json 509 puzzles; exclude.json = fleongg's 107 tried + 57 credited; profile_tasks_slowcool.json), kaggle/requests/slowcool_trial.md (operator steps), runner.py run_slowcool (only for an engine of kind slowcool), queues.py build_slowcool (only for a profile with a slowcool key); existing engines and profiles unchanged (reviewed: the diff only adds, apart from the import line). Starts: one per puzzle from the 108 git versions of store/best.json, never the record: oldest program 7-16% above the record (235 puzzles, 194 of them from store_531da57), then 16-25% (66), 3-7% (89), > 25% (119, our own constructor); median +12.6%. Tier 1 = the 96-puzzle untried 3.9-5 zone. Recipe: 9 puzzles per kernel, 4 processes, 8 seeds per puzzle, seeds cut at 40% and ranked with --finish, best 2 resumed to the end, 600 s reheat for 1-3 above the record in the idle tail, cooling 3,600 s (25 desktop-min x 2.4, fitted to 11 h), deadline kill-finish-save; every program validated in the kernel. Tests: 2 puzzles at 240 s (both done, valid), deadline path, build fallback, offline harvest_tasks, dryrun --slots 5 (5 x 9 tasks, no overlap). Risks: the x2.4 speed factor (likely 1.9-3.5), same-lineage starts tested only in bench arm B, AMD hosts untested (AVX2 build with self-test). The local test found scored_0292 45 vs the store's 46 (valid): merged as tag slowcool_local (store 124,320 -> 124,319).
- 17 Dec 22:45 UTC teammate applied slowcool (claude/teammate-fleet 2c6ca27): diff check passed (runner.py and queues.py additive, fleet.py unchanged), tasks_slowcool on c01-c05 from the relaunch after the current kernels (~04:50 UTC), GPU/TPU unchanged; sc.py exclude: 55 fleongg puzzles, 107 tried; dryrun 5 x 9 tasks, 0 overlap, 0 invalid starts, T 3600 s. Two doc issues it reported, fixed here: the checkout list now includes research/round15/jump/data (needed by sc.py exclude), and sc.py build now refuses with fewer than 50 git versions of store/best.json (on the teammate clone it had rebuilt queue.json to 61 puzzles; the teammate restored the committed 509-puzzle queue before pushing anything).
- 17 Dec 23:18 UTC hourly pass: public 0, peer 0; the store carried our slowcool local find (scored_0292 46 -> 45). Submitted (ref 60031158, scored 124,319): rank 369 of 6,407 (11 teams tie at 124,319, ranks 359-369), bronze. Lines: silver (rank 320) 124,307, bronze (rank 640) 124,327, gold (rank 22) 122,679, #1 119,533. Bronze margin 8, silver 12 away, gold 1,640 away; our lead over the public 7.
- 17 Dec 23:46 UTC teammate harvest: g11 v5 (tasks_gpu, last 3.2 h of this week's GPU quota) merged 0 over 12.7 CPU-h (big_rand 0 / 9.8, mid_rand 0 / 2.8), no errors. GPU quota exhausted until the weekly reset (19 Dec 00:00 UTC); g12 gpud2 launches after it. c01-c05 still running; slowcool relaunch ~04:50 UTC.
- 18 Dec 00:18 UTC hourly pass: public refresh +2 (store 124,319 -> 124,317; ishankarnick v1974, Apache 2.0, 2 puzzles), peer 0. Submitted (ref 60033999, scored 124,317): rank 366 of 6,412 (8 teams tie at 124,317, ranks 359-366), bronze. Lines: silver (rank 320) 124,303, bronze (rank 641) 124,326, gold (rank 22) 122,677. Bronze margin 9, silver 14 away, gold 1,640 away.
- 18 Dec ~02:20 UTC NEW CONTAINER (the platform replaced it; the branch was intact and in sync with origin). Recreated: kaggle/STOP_LAUNCH (and /elf/kaggle/STOP_LAUNCH in .git/info/exclude), and commit_safe.sh in the new scratchpad. Lost and rebuilt on the fly: store/refresh_public_cache.json (git-ignored; the refresh rescans). src/hourly_pass.sh now finds commit_safe.sh with a glob over /tmp/claude-0/*/scratchpad and /tmp/claude-0/s/*/scratchpad, so a new scratchpad path no longer breaks it. To recreate commit_safe.sh: cd /home/user/classy/elf; git add -A the given paths (default PROGRESS.md THIRD_PARTY.md store research kaggle src submissions); unstage any staged file that is an ELF binary or over 20 MB, append it to .gitignore.local_skip and to ../.git/info/exclude as /elf/<path>; git commit -q with the message plus the session's attribution trailer; git push -u origin claude/focused-maxwell-je3f5i with up to 4 retries.
- 18 Dec 02:18 UTC hourly pass (first in the new container; the refresh rebuilt its cache): public refresh +1 (store 124,317 -> 124,316; notebook goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-323, Apache 2.0), peer 0; the 01:17 pass found nothing. Submitted (ref 60038281, scored 124,316): rank 381 of 6,424 (11 teams tie at 124,316, ranks 371-381), bronze. Lines: silver (rank 321) 124,300, bronze (rank 642) 124,324, gold (rank 22) 122,677. Bronze margin 8, silver 16 away, gold 1,639 away.
- 18 Dec 04:18 UTC hourly pass: public refresh +1 (store 124,316 -> 124,315; ishankarnick v1988, Apache 2.0), peer 0; the 03:17 pass found nothing. Submitted (ref 60042274, scored 124,315): rank 393 of 6,430 (12 teams tie at 124,315, ranks 382-393), bronze. Lines: silver (rank 321) 124,294, bronze (rank 643) 124,323, gold (rank 22) 122,677. Bronze margin 8, silver 21 away, gold 1,638 away.
- 18 Dec 04:46 UTC teammate harvest (c01 v13, c02-c05 v12, 219.6 CPU-h): merged +1 (scored_0085 85 -> 84, tw_anneal@conv_mul; conv_mul total 1 / 32.9 h, mid_rand 0 / 186.7 h), no errors. Fleet total 14 / 3,308.9 CPU-h; teammate store 124,314. SLOWCOOL ROUND 1 launched 04:48 UTC: c01 v14, c02-c05 v13, 9 puzzles each, 45 puzzles, no overlap (sc.py status: running 45, left 464, tier 1 left 51), 11 h budget, ends ~15:50 UTC; exclude refreshed just before (55 fleongg, 0 new). Kill test at that harvest: gross merged <= 5 -> stop.
- 18 Dec 05:18 UTC hourly pass: peer +1 (store 124,315 -> 124,314; the teammate fleet's scored_0085 85 -> 84, tw_anneal@conv_mul), public 0. Submitted (ref 60044219, scored 124,314): rank 399 of 6,433 (13 teams tie at 124,314, ranks 387-399), bronze. Lines: silver (rank 321) 124,290, bronze (rank 643) 124,322, gold (rank 22) 122,677. Bronze margin 8, silver 24 away, gold 1,637 away.
- 18 Dec 06:18 UTC hourly pass: public refresh +1 (store 124,314 -> 124,313; goodpjw2008/santa-2026-dag-lns-programs v1014, Apache 2.0), peer 0. Submitted (ref 60046496, scored 124,313): rank 399 of 6,438 (9 teams tie at 124,313, ranks 391-399), bronze. Lines: silver (rank 321) 124,289, bronze (rank 643) 124,322, gold (rank 22) 122,677. Bronze margin 9, silver 24 away, gold 1,636 away.
- 18 Dec 07:18 UTC: hourly pass merged a public +1 (ishankarnick/santa-2026-frontier-programs v1998, Apache 2.0, credited). Submitted 124,312 (ref 60049214): rank 400 of 6,450 (8 ties, ranks 393-400), bronze. Lines: gold (rank 22) 122,677, silver (rank 322) 124,289, bronze (rank 645) 124,321, #10 121,957, #1 119,533. Bronze margin 9, silver 23 away, gold 1,635 away. Lead over the public: 8. Slowcool round 1 still running (ends ~15:50 UTC).
- 18 Dec 08:17 UTC: hourly pass merged a public +3 on 2 puzzles (goodpjw2008/santa-2026-dag-lns-programs v1018, Apache 2.0, credited). Submitted 124,309 (ref 60052251): rank 397 of 6,458 (6 ties, ranks 392-397), bronze. Lines: gold (rank 22) 122,642, silver (rank 322) 124,285, bronze (rank 645) 124,318, #10 121,957, #1 119,533. Bronze margin 9, silver 24 away, gold 1,667 away. Slowcool round 1 still running (ends ~15:50 UTC).
- 18 Dec 11:46 UTC (teammate report): elf-t01 v4 (tasks_tpu) ran ~1 h after 59 h queued, then the usual TPU cut. Kernel gain 1, merged 0 (not below the store at harvest), 240.1 CPU-h-equivalent (tw_live@mid_rand 1/70.0 h, others 0). Relaunched elf-t01 v5 (tasks_tpu, 7.8 h budget, 2,143 tasks on 680 puzzles). Slowcool c01-c05 still running, due ~15:50 UTC. Store 124,309.
- 18 Dec 12:17 UTC: hourly pass merged a public +1 (viktorbarbarich/santa-2026-best-programs-explained v234, CC0). Submitted 124,308 (ref 60061007): rank 435 of 6,496 (13 ties, ranks 423-435), bronze. Lines: gold (rank 22) 122,612, silver (rank 324) 124,277, bronze (rank 649) 124,316, #10 121,957, #1 119,490. Bronze margin 8, silver 31 away, gold 1,696 away. The public frontier is pooling at our score (13 teams); silver is moving faster than we are.
- 18 Dec 14:17 UTC: hourly pass merged a public +1 (sefacicek46/santa-2026-hyperwalk-programs-127988 v351, Apache 2.0). Submitted 124,307 (ref 60065703): rank 441 of 6,511 (14 ties, ranks 428-441), bronze. Lines: gold (rank 23) 122,586, silver (rank 325) 124,274, bronze (rank 651) 124,316, #10 121,953, #1 119,490. Bronze margin 9, silver 33 away, gold 1,721 away.
- 18 Dec 15:46 UTC (teammate report): **slowcool round 1 harvested: merged 17 over 201.6 CPU-h (0.084 per CPU-h, about 6x the old fleet's 13 over ~3,000 CPU-h).** Per kernel: c01 v14 +8 (scored_0605 148->146, 0861 147->146, 0194 146->144, 0157 144->141), c02 v13 0, c03 v13 +6 (0934 134->130, 0843 133->131), c04 v13 +2 (0644 131->130, 0838 130->129), c05 v13 +1 (0528 122->121). 0 rejected. All 5 kernels: smoke ok on the x86-64-v3 build (no AVX-512 hosts), T 3,600 s, 9 of 9 passes done, no partials, ~625-635 min each. **Kill test: CONTINUE (17 > 5).** Round 2 launched 15:48 (c01 v15, c02-c05 v14), due ~02:50 UTC 19 Dec. Queue: done 45, running 45, left 419; tier 1 (untried 3.9-5 zone) left only 6, so from round 3 the starts are +50-63% excess and then the <3.9 zone; yield may drop.
- 18 Dec 15:49 UTC: early pass to take the slowcool gains: peer sync 9 puzzles, store 124,307 -> 124,290. Submitted 124,290 (ref 60069348): rank 362 of 6,524 (5 ties, ranks 358-362), bronze. Lines: gold (rank 23) 122,584, silver (rank 326) 124,273, bronze (rank 652) 124,315, #10 121,953, #1 119,490. Bronze margin 25, silver 17 away, gold 1,706 away.
- 18 Dec 15:52 UTC: slowcool showed real potential, so per the standing directive two Fable research agents were launched on it (round 16): **scplan** (research/round16/scplan/: which puzzles, starts and parameters for rounds 3+ once tier 1 runs out, from round 1's per-puzzle logs; kill rule and the 5-day cap) and **sccap** (research/round16/sccap/: more CPU for slowcool - run it on the GPU slots g11/g12 and the TPU slot t01 instead of their 0-yield profiles, processes per kernel, build flags, driver idle time). Both are design and local measurement only; implementation goes to an Opus agent afterwards. GPU quota resets 19 Dec 00:00 UTC, so a g11/g12 change is wanted before then.
- 18 Dec 17:17 UTC: hourly pass merged a public +1 (goodpjw2008/santa-2026-dag-lns-programs v1021, Apache 2.0). Submitted 124,289 (ref 60072178): rank 364 of 6,536 (7 ties, ranks 358-364), bronze. Lines: gold (rank 23) 122,521, silver (rank 326) 124,272, bronze (rank 653) 124,314, #10 121,844, #1 119,490. Bronze margin 25, silver 17 away, gold 1,768 away.
- 18 Dec 17:26 UTC: **round 16 sccap (Fable) reported** (research/round16/sccap/NOTES.md). Facts: the TPU kernel has 224 logical CPUs (EPYC 7B13, 378 GB) and is cut at 70-80 min (3 of 3 runs; outputs written before the cut survive); GPU kernels have 4 vCPU (Xeon 2.0 GHz), same as CPU; GPU quota is 30 h/week shared by g11 and g12. Proposals: (1) TPU on slowcool (224 workers, 49 puzzles, budget 3,900 s, T ~2,400 s): one session ~ one fleet round of puzzle passes, ~+20% passes at 3 sessions/week; risks: g++ 14 on the TPU image untested, puzzles held while the TPU kernel waits 13-59 h in the queue. (2) g11 on slowcool, drop g12: +3.5% passes. (3) Keep 4 processes per kernel (1.2-1.3x the work of 2). (4) x86-64-v3 is right without AVX-512; clang may add 5-10% (later). (5) Driver waste small (idle tail 3-5%). (6) Skip the B phase when all 8 seeds agree (saves ~3.6% CPU). (7) Reheat ties and gains too (reheat_lo -99; expect 0-1 per round). (8) Probe phase later (~30% less CPU on short puzzles; low-medium confidence). (9) Second-pass queue hooks (repeat / skip_first); a second pass ~0.3-0.5x a first pass (low confidence). Expected total from (1)+(2): +5 to +15 merged per week, low confidence; the remaining first-pass queue holds only ~42 instructions at round-1 calibration.
- 18 Dec 17:26 UTC: Opus implementation agent launched (scimpl): reheat_lo -99, GPU and TPU slowcool profiles, clang++ fallback in the build, repeat / skip_first in build_slowcool with cross-profile reservation, skip-B rule, operator doc kaggle/requests/slowcool_accel.md. Target: g11 change ready before the 19 Dec 00:00 UTC GPU quota reset. scplan (Fable) still running.
- 18 Dec 17:46 UTC: **round 16 scplan (Fable) reported** (research/round16/scplan/NOTES.md, data/round3_plan.json).
  - Round 1: instructions per target is the predictor. 4.35-5 gave 16 in 34 puzzles (0.105 merged/CPU-h); 3.9-4.35 gave 1 in 11. Length does not matter (drop the 150+ penalty in E); no start-lineage effect shown; 12 of 17 already there at the 40% cut; reheat 0 in 21.
  - Ranked options (merged/CPU-h, all low or medium-low confidence):
    - multiplicative first pass (113 puzzles, 28+ targets) at T 1,200 s: 0.17 (0.05-0.27); the same at T 3,600 s: 0.06;
    - second pass on the 19 round-1 near misses: 0.08;
    - fleongg's 25 top-cell puzzles with our own-solver starts: 0.055;
    - current queue order: 0.02; shared below 3.9: 0.005.
    - No untried top-cell puzzle is left after round 2.
  - Round 3 plan, expected ~25 merged (8-40):
    - kernels 1-2: reruns + fleongg puzzles at 3,600 s;
    - kernels 3-4: multiplicative at 1,200 s;
    - kernel 5: multiplicative at 3,600 s as the control.
  - Pass rules simulated at about +25% yield: gate a puzzle if the best of its first 4 seeds is 4+ above the record at the cut; resume only seeds at most 2 above; reheat off; 14 puzzles per kernel.
  - Prediction for round 2: about 7 (3-12).
  - Cap: lift the 5-day cap. Kill rule per group: drop below 0.03 merged/CPU-h after 80 CPU-h; slots back to "tasks" after two rounds in a row with 5 or fewer merged.
- 18 Dec 17:46 UTC: decisions:
  - adopt scplan's runner rules and round-3 layout;
  - reheat off (both agents found ~0 from reheats), overriding sccap C1;
  - TPU proposed to take the rest of the multiplicative list at T 1,200 s (~114 puzzles per 65-min session);
  - 5-day cap replaced by scplan's per-group kill rule.
  The addendum was sent to the Opus implementation agent. The teammate was asked to hold g11/g12 at the 00:00 UTC GPU reset and not to relaunch t01 on tasks_tpu, until the slowcool profiles arrive (by the round-2 harvest, ~02:50 UTC).
- 18 Dec 17:46 UTC (teammate): accel slots held (accel_slots [] with the old entries under accel_slots_held), so no g11/g12/t01 launch at the GPU reset. elf-t01 v5 (tasks_tpu) still queued. Reply: when the TPU slowcool profile arrives, cancel v5 if still queued and launch the slowcool TPU kernel instead; if v5 is already running, let it finish.
- 18 Dec 17:52 UTC: shipped the GPU part of the slowcool expansion (commit da821ef), reviewed by the main session:
  - runner skips the B phase when all 8 seeds agree;
  - build_slowcool has skip_first / repeat, and puzzles are reserved across every slowcool profile and queue file;
  - slowcool_build.sh falls back to clang++ (the g++ path is unchanged) and the kernel logs its compiler;
  - reheat off in tasks_slowcool;
  - new tasks_slowcool_gpu: 9 puzzles, T 3,600 s, 11 h, skip_first 6 to pass over the 6 far-start shared puzzles, so g11 takes queue positions 96-104, all multiplicative;
  - operator doc kaggle/requests/slowcool_accel.md sections 1-3.
  The teammate was asked to apply it before the 00:00 UTC GPU reset (g11 on slowcool, g12 removed), working from its parked accel_slots_held list. Round-3 profiles and the TPU (sections 4-5) are still in progress with the Opus agent.
- 18 Dec 17:53 UTC (teammate): sections 1-3 applied from da821ef (blob ids matched, fleet.py/kapi.py unchanged, exclude/queue not taken). Dryrun: g11 gets 9 tasks (scored_0270, 0429, 0575, 0695, 0027, 0938, 0259, 0052, 0078; starts +3 to +29%), invalid 0, T 3,600 s on 4 workers, kernel text 89 KB. accel_slots = [g11 tasks_slowcool_gpu, 11 h]; g12 dropped; TPU still held. tasks_slowcool reheat off. g11 launches at the 00:00 UTC quota reset.
- 18 Dec 18:17 UTC: hourly pass merged a public +2 (ishankarnick/santa-2026-frontier-programs v2036, Apache 2.0). Submitted 124,287 (ref 60074338): rank 363 of 6,545 (4 ties, ranks 360-363), bronze. Lines: gold (rank 23) 122,521, silver (rank 327) 124,271, bronze (rank 654) 124,312, #10 121,844, #1 119,490. Bronze margin 25, silver 16 away, gold 1,766 away. (Also corrected this afternoon's PROGRESS timestamps 15:52-17:53 to the commit times; some had been written ahead of the clock.)
- 18 Dec 18:40 UTC: **Opus implementation agent (scimpl) finished round 3**. Reviewed and shipped as 32dcee5.
  - runner.py pass rules, all off by default:
    - seeds_first 4 / gate_above 4: a puzzle is "gated" (counts as done) if the best of its first 4 seeds is 4+ above the record at the cut;
    - resume_above 2;
    - per-seed starts [a, b] with the start index logged.
  - queues.py: per-item max_passes and fleongg_ok; one pass counted per (tag, puzzle).
  - sc.py: `round3` builder (from research/round16/scplan/data/round3_plan.json + git history starts, all checked) and dryrun/localtest --queue.
  - New profiles:
    - tasks_slowcool_l12: c01-c02, 14 per kernel, T 3,600 s;
    - tasks_slowcool_l3: c03-c04, 36, T 1,200 s;
    - tasks_slowcool_l3ctl: c05, 14, T 3,600 s;
    - tasks_slowcool_tpu: 224 workers, 65 min, T 1,200 s.
  - Operator doc sections 1b, 1c, 4 and 5.
  - Tests: test_skipb, test_queues (a fleet cycle gives 164 distinct puzzles across t01, c01-c05 and g11) and test_round3 all pass; localtests on the real engine OK.
  - Decision: built the four queue files now from the teammate store (FETCH_HEAD ~18:40), so the TPU can queue ~8 h sooner and nothing waits on the main session at 02:50:
    - L12 28 (19 round-1 near misses with two starts and max_passes 2, plus 9 fleongg top-cell);
    - L3 72; L3ctl 14;
    - TPU 85 (L3 rest 27, L3b 23, plus the 35 L5 mixed <3.9 probes at 1,200 s: idle TPU capacity otherwise).
    - Round-2 near misses will go into a round-4 rebuild of L12.
  - Unverified: g++ 14 / clang on the TPU image; TPU text size at 85 puzzles.
  - Teammate asked to apply 1b, 1c, 4 and 5 before the round-2 harvest and to cancel t01 v5 if it is still queued.
- 18 Dec 18:42 UTC (teammate): 32dcee5 applied (blob checks matched; 4.2 and 5 snippets ran clean).
  - Dry runs, invalid starts 0 everywhere:
    - l12: 14 + 14 tasks (14 and 5 with two starts), T 3,600 s, 113 / 106 KB;
    - l3: 36 + 36 tasks, T 1,200 s, 116 / 112 KB (the first 9 are g11's, reserved once g11 launches);
    - l3ctl: 14, 95 KB;
    - TPU: 85 tasks, T 1,200 s on 224 workers, 145 KB.
  - Config: slot_profiles c01-c02 l12, c03-c04 l3, c05 l3ctl; accel_slots = g11 tasks_slowcool_gpu + elf-t tasks_slowcool_tpu (3,900 s).
  - t01 v5 could not be cancelled (no documented cancel call). Decision (b): move the slowcool TPU entry to a new slug elf-t02 so it queues now; v5 may still run and cost about 1.3 h of the 20 h/week TPU quota. If Kaggle refuses a second TPU kernel, revert to waiting for v5.
- 18 Dec 18:44 UTC (teammate): TPU option (b) refused by Kaggle at push: "Maximum batch TPU session count of 1 reached" (the queued t01 v5 counts). Reverted to (a): the slowcool TPU kernel launches on slot elf-t01 after v5 is harvested. Lesson: only one batch TPU session (queued or running) per account; a queued TPU kernel cannot be replaced without a cancel call.
- 18 Dec 20:17 UTC: hourly pass merged a public +2 on one puzzle (viktorbarbarich/santa-2026-best-programs-explained v237, CC0). Submitted 124,285 (ref 60077724): rank 363 of 6,551 (no ties), bronze. Lines: gold (rank 23) 122,521, silver (rank 327) 124,268, bronze (rank 655) 124,311, #10 121,844, #1 119,490. Bronze margin 26, silver 17 away, gold 1,764 away.
- 18 Dec 21:17 UTC: hourly pass merged a public +1 (leoprovorov/santa-2026-ice-and-fire-programs v173, CC0). Submitted 124,284 (ref 60079448): rank 369 of 6,556 (5 ties, ranks 365-369), bronze. Lines: gold (rank 23) 122,521, silver (rank 327) 124,267, bronze (rank 655) 124,309, #10 121,844, #1 119,490. Bronze margin 25, silver 17 away, gold 1,763 away.
- 19 Dec 00:01 UTC (teammate): GPU slowcool launched after the quota reset: elf-g11 v6 [tasks_slowcool_gpu/gpu], 9 puzzles, 11 h budget, 93 KB; due ~11:05 UTC. elf-t01 v5 (tasks_tpu) still queued (12.2 h). Round 2 c01-c05 due ~02:50 UTC.
- 19 Dec 00:17 UTC: hourly pass merged a public +1 (ishankarnick/santa-2026-frontier-programs v2056, Apache 2.0). Submitted 124,283 (ref 60084930): rank 382 of 6,568 (2 ties, ranks 381-382), bronze. Lines: gold (rank 23) 122,484, silver (rank 328) 124,264, bronze (rank 656) 124,308, #10 121,770, #1 119,490. Bronze margin 25, silver 19 away, gold 1,799 away.
- 19 Dec 02:17 UTC: hourly pass merged a public +1 (viktorbarbarich/santa-2026-best-programs-explained v240, CC0). Submitted 124,282 (ref 60088990): rank 391 of 6,576 (3 ties, ranks 389-391), bronze. Lines: gold (rank 23) 122,484, silver (rank 328) 124,260, bronze (rank 657) 124,307, #10 121,687, #1 119,490. Bronze margin 25, silver 22 away, gold 1,798 away.
- 19 Dec 02:47 UTC (teammate report): **slowcool round 2 harvested: merged 15 over 199.9 CPU-h** (scplan predicted ~7, range 3-12), 0 rejected, 9/9 passes on every kernel.
  - Per kernel:
    - c01 v15 +7 (scored_0940 112->111, 0291 153->151, 0378 78->76, 0898 74->72);
    - c02 v14 +3 (0336 140->139, 0726 137->135);
    - c03 v14 +4 (0546 136->134, 0274 129->128, 0079 128->127);
    - c04 v14 +1 (0350 50->49);
    - c05 v14 0.
  - Slowcool total: 32 merged over 401.6 CPU-h (0.080 per CPU-h). Kill rule: continue (15 > 5).
  - Round 3 launched 02:47 UTC (exclude refreshed, 0 new), due ~13:50 UTC:
    - c01 v16 and c02 v15 on l12 (14 tasks each);
    - c03 v15 on l3 (36) and c04 v15 on l3 (27, since g11 holds 9 of L3);
    - c05 v15 on l3ctl (14).
  - g11 v6 running since ~00:05; t01 v5 still queued (15 h). queue.json: done 90, running 114, left 333.
- 19 Dec 02:48 UTC: early submit for the round-2 gains (GAP 20 instead of 55, since this was a 15-instruction jump, not a tie): peer sync 10 puzzles, store 124,282 -> 124,267. Submitted 124,267 (ref 60089992): rank 350 of 6,578 (4 ties, ranks 347-350), bronze. Lines: gold (rank 23) 122,484, silver (rank 328) 124,260, bronze (rank 657) 124,306, #10 121,662, #1 119,490. **Silver 7 away**, bronze margin 39, gold 1,783 away.
- 19 Dec 02:55 UTC: round 3 uses up every r3 queue file (L12 28, L3 72 incl. g11's 9, L3ctl 14), so at the round-3 harvest (~13:50 UTC) the CPU slots would relaunch on empty lists. Launched a Fable agent (research/round16/r4plan/) to analyse round 2 by cell, apply the per-group kill rule, and build round-4 queue files (L12/L3/L3ctl/tpu, plus g11's next session) from the teammate store, due by 12:00 UTC.
- 19 Dec 03:10 UTC: **r4plan (Fable) reported** (research/round16/r4plan/NOTES.md), 19 minutes after launch.
  - Round 2 by cell (merged per CPU-h):
    - mixed 4.6-5: 2 in 4 puzzles (0.111);
    - shared 4.35-5: 5 in 12 (0.094);
    - independent: 5 in 7 (0.161);
    - mixed 3.9-4.35: 1 in 10 (0.022);
    - shared 3.9-4.35: 2 in 12 (0.038).
  - Kill rule, cumulative: drop mixed 3.9-4.35 (2 in 93 CPU-h); no other group qualifies. Far starts 0 in 9, so queue positions 90-95 stay unqueued.
  - 14 round-2 puzzles meet the L1 rule.
  - Round 4, expected c01-c05 about 13 (4-25), plus g11 4.2 and TPU ~2 per session:
    - g11: the 14 round-2 near misses;
    - c01: fleongg top-cell 12 + 2;
    - c02: L4 (rounds 1-2 ended 2-4 above);
    - c03: L3 rest, fleongg multiplicative, small independent, L3b;
    - c04: L3b + L5;
    - c05: independent 5-5.3 probe + L3 rest;
    - TPU: shared below 3.9, 70 per kernel.
  - Files: queue_r4_{L12 71, L3 244, L3ctl 66, tpu 253}, supersets of r3 (unreached round-3 puzzles first). Dry runs: invalid 0, CPU kernels 100-112 KB, TPU 154 KB at 70.
  - Shipped as 4a86b59 (queue files + reference profiles repointed). The teammate was asked to run the section-5 snippet now: profiles repointed to queue_r4_*, TPU per_kernel 70, g11 on the l12 queue and pass rules. At the round-3 harvest, run scripts/r3eval.py and then scripts/r4build.py --prev kaggle/slowcool/queue_r4 --prefix queue_r5 (NOTES section 6).
- 19 Dec 03:09 UTC (teammate): round 4 applied (teammate commit 3108e40): the four queue_r4 files only, section-5 snippet clean. Dry runs: gpu 14 tasks (scored_0291, 0726, ...), invalid 0, 107 KB; tpu 70 tasks, invalid 0, 154 KB on 224 workers. g11 v6 due ~11:05, round 3 due ~13:50, t01 v5 still queued.
- 19 Dec 03:17 UTC: **public jump +67 on 41 puzzles** from ishankarnick/santa-2026-frontier-programs v2066 (Apache 2.0). Its sources.csv credits all 41 to ozertuu (Apache 2.0, already credited; not on the skip list). Many are the same puzzles slowcool just improved (e.g. scored_0194 144 -> 140, 0605 146 -> 144), so others are running the same engine on the same cells. Store 124,267 -> 124,200.
- 19 Dec 03:19 UTC: submitted 124,200 early (GAP 20; ref 60091071): **rank 284 of 6,583, SILVER** (cut rank 329). Lines: gold (rank 23) 122,484, silver 124,216, bronze (rank 658) 124,301, #10 121,631, #1 119,490. Silver margin 16; gold 1,716 away. Caveat: the +67 is public, so every team that merges it moves the same way and the silver line will fall; keeping silver depends on our own gains (slowcool).
- 19 Dec 05:17 UTC: hourly pass merged a public +3 on 3 puzzles (viktorbarbarich/santa-2026-best-programs-explained v242, CC0). Submitted 124,197 (ref 60095094): rank 314 of 6,596 (2 ties, ranks 313-314), silver. Lines: gold (rank 23) 122,299, silver (rank 329) 124,204, bronze (rank 659) 124,220, #10 121,606, #1 119,490. Silver margin 7 (was 16 two hours ago): the public +67 is being merged widely; the bronze line fell 81 in two hours.
- 19 Dec 06:17 UTC: hourly pass merged a public +2 (ishankarnick/santa-2026-frontier-programs v2076, Apache 2.0). Submitted 124,195 (ref 60097521): rank 316 of 6,600 (3 ties, ranks 314-316), silver. Lines: gold (rank 23) 122,299, silver (rank 330) 124,202, bronze (rank 660) 124,218, #10 121,606, #1 119,490. Silver margin 7, gold 1,896 away.
- 19 Dec 07:17 UTC: hourly pass merged a public +2: notebook gamerdsinghvi/santa-2026-triwalk-live-annealing-lb-124-215 (+1; covered by the pubnb row of THIRD_PARTY.md) and sefacicek46/santa-2026-hyperwalk-programs-127988 v366 (+1, Apache 2.0). Submitted 124,193 (ref 60099682): rank 321 of 6,607 (3 ties, ranks 319-321), silver. Lines: gold (rank 23) 122,299, silver (rank 330) 124,198, bronze (rank 660) 124,216, #10 121,606, #1 119,490. Silver margin 5.
- 19 Dec 08:17 UTC: hourly pass merged a public +1 (ishankarnick v2083, Apache 2.0). Submitted 124,192 (ref 60102289): **rank 331 of 6,612, one place outside silver** (cut rank 330, line 124,191). Bronze (rank 661) 124,214, gold (rank 23) 122,299, #10 121,606, #1 119,490. The silver line moved 7 in an hour as teams merge the public +67.
- 19 Dec 08:30 UTC: **refresh starvation bug fixed** in src/refresh_public.py.
  - Cause: notebooks still being re-run are never cached, so in list order the first ~50 used the whole 50-call budget every hour, and the remaining ~57 notebooks (incl. the "top 40 by score" part of the list) were never checked.
  - Fix: notebooks are now checked least recently checked first (a kchk:<ref> timestamp in the refresh cache).
  - Two extra refreshes ran: the first checked 10 (+0), then the Kaggle API rate limit hit (listing failures, then 0 listed). No more extra refreshes; the hourly pass continues the rotation.
- 19 Dec 09:17 UTC: hourly pass merged 2 from public sources (sefacicek46 hyperwalk v370 Apache 2.0 -1, leoprovorov ice-and-fire v185 CC0 -1); peer sync 0. The refresh rotation fix works: 50 notebooks checked, 12 new output files, 57 left for the next run, 0 listing failures. Submitted 124,190 (ref 60104776): tied at ranks 330-335 of 6,627; as the latest of 6 ties we sit at 335, 4 ranks outside silver (silver line rank 331 = 124,190, so 124,189 gets back in). Bronze line (rank 662) 124,213; gold (rank 23) 122,299; #10 121,606; #1 119,490.
- 19 Dec 09:46 UTC: g11 v6 (GPU slowcool, 9 L3 puzzles, T 3,600 s, old gpu recipe so no pass-rules line) harvested by the teammate: +1 (scored_0259 98 -> 97), 36.0 CPU-h (0.028 merged per CPU-h), 0 rejected, 565 min. Build g++ 13.3.0 at -march=x86-64-v4, smoke test ok. 6 of 9 ended equal to the record; 0575 ended 1 above it. Relaunched as g11 v7: 14 round-2 near misses from queue_r4_L12 (108 KB, budget 11 h). GPU quota about 9.4 h used of 29 h this week. Teammate store 124,189, which is 1 inside the 09:17 silver line (124,190); it goes out in the 10:17 hourly pass. g11 is at 36 of the 80 CPU-h before the kill rule applies. t01 v5 still queued (22 h).
- 19 Dec 10:17 UTC: hourly pass merged 2 from sefacicek46 hyperwalk v372 (Apache 2.0) and 1 from peer sync (g11 v6, scored_0259). Refresh: 50 notebooks checked, 11 new output files, 56 left. Submitted 124,187 (ref 60107424): rank 338 of 6,635 (tied 335-338, latest). The silver line (rank 331) dropped to 124,186 in the hour, so we are still 1 outside it. Bronze line (rank 663) 124,210; gold (rank 23) 122,299; #10 121,545; #1 119,490. The silver line is moving about as fast as our hourly gains (about 3 an hour), so only a round harvest (round 3 due about 13:50) gets us clear of it.
- 19 Dec 11:17 UTC: hourly pass merged 1 from ishankarnick frontier v2093 (scored_0206 140 -> 139; sources.csv credits goodpjw2008 DAG-LNS, already attributed); peer sync 0. Refresh: 50 notebooks checked, 39 new output files, 29 left. Submitted 124,186 (ref 60109867): rank 342 of 6,644 (tied 341-342, latest). The silver line (rank 332) fell 4 more in the hour to 124,182, so we are 4 outside it. Bronze line (rank 664) 124,208; gold (rank 23) 122,299; #10 121,545.
- 19 Dec 12:17 UTC: hourly pass merged 1 from ishankarnick frontier (scored_0040 161 -> 160; sources.csv credits goodpjw2008 DAG-LNS, already attributed); peer sync 0. Refresh: 50 notebooks checked, 21 new output files, 23 left. Submitted 124,185 (ref 60112408): rank 348 of 6,648 (tied 345-348, latest). Silver line (rank 332) 124,179, 6 below us; bronze (rank 664) 124,207; gold (rank 23) 122,275 (moved for the first time in a day); #10 121,500.
- 19 Dec 12:46 UTC: round 3, first harvest: c04 v15 (L3 short cooling, T 1,200 s, 27 puzzles, new pass rules logged) merged 0 in 38.4 CPU-h, 0 gated, 0 rejected, 585 min. Build g++ 13.3.0 at -march=x86-64-v3, smoke test ok. Near misses by 1 on 0467, 0135, 0831, 0339 and 0806 (rest equal to the record). Relaunched as c04 v16 on 36 round-4 L3 puzzles (102 KB, budget 11 h). Exclude list refreshed (44 fleongg, 0 new). If c03 (also L3, due about 13:50) is also near 0, the L3 short-cooling group reaches the 80 CPU-h kill-rule check with almost nothing merged.
- 19 Dec 13:46 UTC: **round 3 harvested (teammate): merged 9 over 201.9 CPU-h (0.045 per CPU-h; kernel gain 12).** c01 v16 l12 +2 (0861 146 -> 144), c02 v15 l12 +5 (0644 130 -> 127, 0838 129 -> 128, 0528 121 -> 120; 0238 and 0193 also gained at the kernel but the store already had them), c03 v15 l3 +1 (0879 96 -> 95), c04 v15 l3 0, c05 v15 l3ctl +1 (0949 78 -> 77). All builds g++ 13.3.0 at x86-64-v3, smoke test ok, 0 rejected. The l12 gate works (7 and 8 of 14 gated). Round 4 relaunched at 13:48 on the queue_r4 files (c04 v16 since 12:46).
- 19 Dec 13:48 UTC: peer sync +9 (124,185 -> 124,176), submitted early (ref 60116108): 124,176, rank 333 of 6,659. Tied with one other team at ranks 332-333 and the silver line is rank 332 = 124,176, so we are 1 place outside silver. Bronze (rank 665) 124,206; gold (rank 23) 122,273; #10 121,468; #1 119,490.
- 19 Dec 14:15 UTC: **round-3 evaluation and round-5 queues** (r3eval.py, r4build.py with --prev queue_r4, NOTES section 6 rules). Per group (merged at the kernel per CPU-h):

  | Group | Puzzles | Gain | CPU-h | Per CPU-h | Verdict |
  |---|---|---|---|---|---|
  | L1 second passes (T 3,600 s) | 19 | 10 | 61.6 | 0.162 | keep |
  | L2 fleongg top cell (T 3,600 s) | 9 | 0 | 16.6 | 0 | too little CPU for the rule; moved behind L4 (rule 7) |
  | L3 multiplicative, T 1,200 s | 57 | 1 | 80.2 | 0.012 | drop T 1,200 s (below 0.03 after 80 CPU-h) |
  | L3 multiplicative, T 3,600 s | 19 | 2 | 74.0 | 0.027 | keep (better than T 1,200 s; not yet at 80 CPU-h) |

  - Decisions: (1) round 3 merged 9 (6 or more): slowcool continues. Even the weakest group is about 4x the old "tasks" fleet (0.003 per CPU-h). (2) Start test: start 0 mean best +2.53 vs start 1 +1.17, gains 3 vs 4; the gap is under 1.5, so both starts stay. (3) T control: T 3,600 s hits per puzzle at 0.11 vs 0.02, so the l3 profile goes to T 2,400 s with per_kernel 20 (rule 4). (4) Third passes: L1 is at 0.10 or more and 4 of the 9 round-1 gainers (0861, 0644, 0838, 0528) gained again in round 3, so those 4 get a third pass (max_passes 3; starts: the round-1 result and the round-3 result, i.e. the record).
  - Fix found by the dry run: the round-5 L12 list ran empty (c01 1 task, c02 none), since round 4 holds every remaining L12 item. The L12 file now has the 4 third passes first, then the whole L3 file in its order (the 21 round-3 near misses first, which then run at T 3,600 s instead of 2,400 s), then the old L12 items. The L3ctl file got the L12 file appended after its own items, since it had only 7 tasks for c05.
  - Final files (verify.py: 0 problems): queue_r5_L12 235, queue_r5_L3 187, queue_r5_L3ctl 247, queue_r5_tpu 274. The reference profiles point at queue_r5_*; l3 is now T 2,400 s with per_kernel 20.
  - Dry run at the round-4 harvest: l12 14 + 14 (third passes, then near misses), l3 20 + 20 (L5, L3 rest and far starts), l3ctl 14, TPU 70; 0 invalid starts. g11 v7 (harvest about 20:50 UTC) takes the head of the L12 file first.
- 19 Dec 13:54 UTC: teammate applied round 5 (claude/teammate-fleet c9262c5). The live l12, l3, l3ctl, tpu and gpu slowcool objects match the 1041ffb reference copies (dict compare); 0 invalid starts in every dry run. Live in time for g11 v7 (about 20:50), c04 v16 (about 23:50) and the round-4 harvest (about 00:50). Expected launch order: g11 takes the 4 third passes and 10 near misses (T 3,600 s); c04 takes the other 11 near misses plus 9 L5 items (T 2,400 s); c01 and c02 take what follows in the L12 file.
- 19 Dec 14:17 UTC: hourly pass merged 2 from ishankarnick frontier v2103 (scored_0350 49 -> 48 credited to ozertuu, scored_0694 140 -> 139 credited to goodpjw2008 DAG-LNS; both already attributed). The pass skipped submitting (29 min since the 13:48 submission), so I submitted early with GAP 20 because 124,174 crosses the silver line: ref 60117651, **rank 332 of 6,665, back in silver** (tied 327-332, latest; silver line rank 333 = 124,175). Bronze (rank 666) 124,204; gold (rank 23) 122,273; #10 121,453.
- 19 Dec 16:17 UTC: hourly pass merged 3 from sefacicek46 best_programs.csv (Apache 2.0; scored_0400 210 -> 208 and scored_0677 211 -> 210, which ishankarnick credits to alexchilton CC0 and goodpjw2008 DAG-LNS, all attributed); peer sync 0. Submitted 124,171 (ref 60122670): **rank 331 of 6,685, in silver** (tied 330-331, latest). Silver line (rank 334) 124,173, 2 above us; bronze (rank 668) 124,203; gold (rank 23) 122,220; #10 121,443.
- 19 Dec 18:17 UTC: hourly pass merged 1 from ishankarnick frontier (scored_0658 158 -> 157, credited to goodpjw2008 DAG-LNS, attributed); peer sync 0 (17:17 pass: no change). Submitted 124,170 (ref 60126864): rank 344 of 6,699 (tied 340-344, latest), **out of silver again**: the silver line (rank 334) fell 6 in two hours to 124,167, 3 below us. Bronze (rank 669) 124,199; gold (rank 23) 122,220; #10 121,428.
- 19 Dec 20:17 UTC: hourly pass merged 1 from goodpjw2008 our_programs.csv (Apache 2.0; scored_0202 108 -> 107); peer sync 0 (19:17 pass: no change). Submitted 124,169 (ref 60130768): rank 350 of 6,709 (tied 347-350, latest). Silver line (rank 335) 124,165, 4 below us; bronze (rank 670) 124,198; gold (rank 23) 122,220; #10 121,394.
- 19 Dec 21:04 UTC: g11 v7 (GPU slowcool, 14 round-2 near misses from queue_r4_L12, T 3,600 s) harvested by the teammate: merged +1 (scored_0336 139 -> 138), kernel gain 2 (0350 reached 48, which the public merge already had), 42.1 CPU-h, 0 rejected; 10 done (1 gated), 1 partial, 3 not started. Several round-2 near misses ended above records that public merges had lowered meanwhile (0291 156/150, 0726 136/134, 0546 137/134, 0666 139/136): public progress makes our near misses go stale. g11 total 2 merged in 78.1 CPU-h (0.026 per CPU-h), so it reaches the kill-rule check at the next harvest. Relaunched as g11 v8 on the head of queue_r5_L12 (the 4 L1 third passes and 10 round-3 near misses), budget 7.91 h = the rest of this week's GPU quota. t01 v5 still queued (33 h).
- 19 Dec 21:17 UTC: hourly pass merged 2 from ishankarnick frontier (scored_0034 157 -> 156 and scored_0694 139 -> 138, both credited to goodpjw2008 DAG-LNS, attributed) and 1 from peer sync (g11 v7, scored_0336 139 -> 138). Submitted 124,166 (ref 60132711): rank 348 of 6,712 (tied 344-348, latest). Silver line (rank 335) 124,162, 4 below us; bronze (rank 671) 124,194; gold (rank 23) 122,220; #10 121,394.
- 19 Dec 22:46 UTC: round-4 l12 harvested early by the teammate: c01 v17 merged 3 (0080 135 -> 133, 0629 140 -> 139), 33.4 CPU-h, 9 of 14 gated; c02 v16 merged 0, 33.4 CPU-h, 9 of 14 gated (starts far from records that public merges had lowered, e.g. 0900 157/147, 0609 141/137). 0 rejected. Both relaunched at 22:48 on queue_r5_L12 (c01 v18 14 tasks, c02 v17 14 tasks). Peer sync +3 (124,166 -> 124,163), submitted at once (90 min since the last submission; ref 60134705). Result: rank 347 of 6,715 (tied 344-347, latest). Silver line (rank 335) 124,159, 4 below us; bronze (rank 671) 124,194; gold (rank 23) 122,181; #10 121,383.
- 19 Dec 23:46 UTC: c04 v16 (round 4, l3 at T 1,200 s) harvested by the teammate: merged 0 in 42.5 CPU-h, 35 passes done (0 gated), mostly ending equal to the record (0930 76/76, 0431 75/75). That puts L3 at T 1,200 s at 1 merged in about 123 CPU-h, confirming the drop. Relaunched as c04 v17 on queue_r5_L3 at T 2,400 s (20 tasks, 100 KB). c03 and c05 due about 00:50.
- 20 Dec 00:17 UTC: hourly pass merged 1 from ishankarnick frontier (scored_0549 100 -> 99, credited to ozertuu, attributed); peer sync 0 (23:17 pass: no change). Submitted 124,162 (ref 60138376): rank 355 of 6,721 (tied 350-355, latest). The silver line (rank 336) fell to 124,154, now 8 below us (5 in the last 90 minutes); bronze (rank 672) 124,193; gold (rank 23) 122,170; #10 121,383.
- 20 Dec 00:46 UTC: **round 4 finished (teammate): merged 7 over about 194 CPU-h (0.036 per CPU-h)**: c01 v17 +3, c02 v16 0, c03 v16 +2 (0625 86 -> 85, 0503 76 -> 75), c04 v16 0, c05 v16 +2 (0672 50 -> 48, an L6 probe). 0 rejected. All 5 CPU slots now run round 5 (c01 v18 and c02 v17 since 22:48, c04 v17 since 23:46, c03 v17 and c05 v17 since 00:48); g11 v8 is on the L1 third passes; t01 v5 still queued (37 h). Teammate store 124,158.
- 20 Dec 00:55 UTC: r3eval.py over rounds 3 and 4 together (merged at the kernel per CPU-h):

  | Group (T) | Puzzles | Hits | Gain | CPU-h | Per CPU-h |
  |---|---|---|---|---|---|
  | L1 second passes (3,600) | 19 | 7 | 10 | 61.6 | 0.162 |
  | L6 independent 5-5.3 probes (3,600) | 6 | 1 | 2 | 12.4 | 0.161 |
  | L2 fleongg top cell (3,600) | 21 | 2 | 3 | 45.2 | 0.066 |
  | N second passes, round-2 near misses (3,600) | 10 | 2 | 2 | 38.8 | 0.052 |
  | L3 multiplicative (1,200) | 75 | 3 | 3 | 104.6 | 0.029 |
  | L3 multiplicative (3,600) | 26 | 2 | 2 | 100.0 | 0.020 |
  | L4 second pass, other lineage (3,600) | 17 | 0 | 0 | 41.4 | 0 |
  | L3b (1,200) | 22 | 0 | 0 | 23.5 | 0 |
  | L5 (1,200) | 17 | 0 | 0 | 20.0 | 0 |

  - Multiplicative is now below 0.03 at both T after 80+ CPU-h, so the rule drops it, and round 5 (already running) is mostly multiplicative near misses. The rule's fallback "tasks" measured 0.003 per CPU-h, so the slots stay on slowcool with the groups that pay.
  - The L6 probe hit (0672 -2) opens the independent 5-5.3 cell (NOTES section 6 rule 10). A second batch of 6 L6 probes is running on c05 v17 now.
  - Round 6 launches from about 09:50 UTC (c01 v18 / c02 v17 harvest). A Fable agent (research/round16/r6plan/) builds the round-6 queue files from these numbers.
- 20 Dec 01:10 UTC: **r6plan (Fable) reported** (research/round16/r6plan/NOTES.md, 14 min). Findings beyond the table:
  - The L6 hit (0672) was the only 10-target probe; the other 5 probes have 32 targets and were all gated at +7 to +11, and every puzzle left in that cell has 28+ targets. What pays is small independent puzzles (10-18 targets: 5 hits in 13 passes, 0.139 per CPU-h), and that cell has no first passes left. So the agent did not open the large L6 cell; the 22 sit at the tail as a fallback (`r6build.py --open-l6` would put them first). I agree: the hit says nothing about 32-target puzzles.
  - Repeat passes at T 3,600 s: after a pass that gained, 6 hits in 17 passes (0.151 per CPU-h); after one that did not, 3 in 29 (0.036). Repeat after a gain is now the main rule.
  - The neighbouring cells I suggested are empty or closed (independent 4.8-5 and mixed 4.35-4.6 fully passed; independent 5.3-5.6 is all 28+ targets). The one untested neighbour is shared 3.5-3.9 (101 free puzzles).
  - Round 6 by slot (dry6.py, staggered launch order):
    - c01 (about 09:50): repeats after gains (0350, 0336, 0672, 0629, 0080, 0238, 0193) and the last 4 L2 (0045, 0055, 0105, 0911).
    - c02 (about 09:50): 2 near-miss second passes, 4 small independent probes (0773, 0478, 0867, 0797), 4 of fleongg's small independents (fleongg_ok), then third passes of near misses.
    - c04 and c03 (about 10:45 and 11:50, T 2,400 s): 10 multiplicative near misses without a second pass, 5 L5 near misses, then shared 3.5-3.9 (L7h) from the 3.9 end.
    - c05 (about 11:50): fleongg 3.9-4.35 (7) and third passes of puzzles that ended 2 above.
    - TPU: 70 shared below 3.9.
  - Profiles: l12 per_kernel 14 -> 11 (repeats from the record are rarely gated, so with 14 the last 3 sit held and unrun); l3 stays at T 2,400 s with 20; l3ctl 14 at T 3,600 s; tpu unchanged; gpu reads queue_r6_L12 with 11 (out of quota until 26 Dec).
  - Checks: verify.py 0 problems in all four files (I reran it); dry4 --unreached 0: l12 14 + 14, l3 20 + 20, l3ctl 14, tpu 70, 0 invalid starts; largest kernel text 112 KB. Every item in exclude.json carries fleongg_ok.
  - Expected: about 7 merged (range 2-13) over about 210 CPU-h, about 0.03 per CPU-h; c01 and c02 carry most of it. The agent's round-7 warning: if the probes, L7h, the multiplicative second passes and the fleongg 3.9-4.35 group all close, only the repeat rule pays (about 1 kernel per round), and the other four slots need a different idea.
- 20 Dec 01:12 UTC: installed queue_r6_{L12 287, L3 219, L3ctl 287, tpu 204} in kaggle/slowcool/ and updated the reference profiles; sent the changes to the teammate. A rebuild on a fresh extract after the g11 v8 harvest (about 05:00) can pick up its third-pass results (`r6build.py --tree <X> --out <dir> --launch-in-h 5`, then verify.py and dry6.py).
- 20 Dec 01:05 UTC: teammate applied round 6 (claude/teammate-fleet ed17881): 5 queue_file values r5 -> r6, l12/gpu per_kernel 14 -> 11; live objects identical to the f64194f reference copies. Dry runs (0 invalid starts): l12 c01 11 tasks (0350, 0336, 0672, 0629, 0080, 0045, 0055, 0105, 0911, 0238, 0193), c02 11 (0276, 0854, 0773, 0478, 0867, 0797, ...), l3 20 + 20 at T 2,400 s, l3ctl 14, tpu 70 (149 KB). Round-5 kernels unaffected.
- 20 Dec 01:17 UTC: hourly pass merged 1 from goodpjw2008 our_programs.csv (Apache 2.0; scored_0206 139 -> 138) and 4 from peer sync (round 4: 0503 76 -> 75, 0625 86 -> 85, 0672 50 -> 48). Submitted 124,157 (ref 60140392): rank 344 of 6,724 (tied 343-344, latest). Silver line (rank 336) 124,152, 5 below us; bronze (rank 672) 124,193; gold (rank 23) 122,170; #10 121,383.
- 20 Dec 02:17 UTC: hourly pass merged 2 from sefacicek46 best_programs.csv (Apache 2.0; scored_0229 132 -> 131 and scored_0739 135 -> 134, credited by ishankarnick to goodpjw2008 DAG-LNS); peer sync 0. Submitted 124,155 (ref 60142706): rank 347 of 6,726 (tied 346-347, latest). Silver line (rank 336) 124,149, 6 below us; bronze (rank 672) 124,190; gold (rank 23) 122,170; #10 121,383.
- 20 Dec 03:17 UTC: hourly pass merged 4 from goodpjw2008 our_programs.csv (Apache 2.0; scored_0287 173 -> 172, 0290 131 -> 130, 0341 112 -> 111, 0673 152 -> 151); peer sync 0. Submitted 124,151 (ref 60145263): rank 344 of 6,732. Silver line (rank 336) 124,146, 5 below us; bronze (rank 673) 124,186; gold (rank 23) 122,170; #10 121,383.
- 20 Dec 04:57 UTC: **g11 v8 (GPU, head of queue_r5_L12, T 3,600 s, budget 7.91 h) harvested by the teammate: merged +4 in 30.0 CPU-h (0.133 per CPU-h)**: third passes 0861 144 -> 143 and 0528 120 -> 119 (both gained for the third time), near misses 0879 95 -> 94 and 0078 97 -> 96 (the latter in a partial pass). 0644 and 0838 third passes ended 1 above (128/127, 129/128). 6 done, 1 partial, 7 not started. The GPU quota is used up until the weekly reset (Monday 00:00 UTC per the teammate). Peer sync +4 (124,151 -> 124,147), submitted (ref 60148563).
- 20 Dec 05:15 UTC: **round-6 files rebuilt (v2) on a fresh extract**, so the repeats include g11 v8's gains. Changes:
  - New option `--repeat-multi` in research/round16/r6plan/scripts/r6build.py: the repeat-after-a-gain groups (A, B, D) also take multiplicative puzzles. 0879 gained at T 1,200 and again at T 3,600 s; 0625 and 0503 gained in round 4. The repeat rule is our best measured one (0.151 per CPU-h), whatever the family.
  - dry6.py simulates the g11 harvest; with g11 v8 already in the extract, that counted its passes twice, so it ran with `--unreached-g11 14`.
  - Not covered: 0078 gained in a partial pass, and the builder counts only completed passes, so it gets no repeat.
- New round-6 lists (verify.py 0 problems; dry6 0 invalid starts):
  - c01 (about 09:50): 0861, 0528, 0350, 0336, 0879 (repeats, gained twice), 0672, 0629, 0080, 0625, 0503 (second passes after a gain), 0045.
  - c02: 0055, 0105, 0911 (L2 rest), 0238, 0193 (repeats), 0276, 0854 (near misses), 0773, 0478, 0867, 0797 (small independent probes).
  - c04 (about 10:45): multiplicative near misses incl. the 7 g11 did not reach.
  - c03 (about 11:50): shared 3.5-3.9.
  - c05 (about 11:50): third passes of near misses, then fleongg 3.9-4.35.
  - Files: research/round16/r6plan/v2/ (queues, build.log, dry6.log, verify.log), installed over the v1 queue_r6 files in kaggle/slowcool/; the profiles are unchanged.
- 20 Dec 05:02 UTC: teammate applied the round-6 v2 queue files (profiles untouched). Dry runs, 0 invalid starts: l12 c01 0861, 0528, 0350, 0336, 0879, 0672, 0629, 0080, 0625, 0503, 0045; c02 0055, 0105, 0911, 0238, 0193, 0276, 0854, 0773, 0478, 0867, 0797; l3 20 + 20 at T 2,400 s; l3ctl 14; tpu 70. 0625 and 0503 are also in the L3 file (multiplicative second pass); c01 relaunches first and holds them, so the reservation keeps c04 off them. Teammate commit a8feb2d.
- 20 Dec 05:17 / 06:17 UTC: the 05:17 pass merged 1 from ishankarnick frontier (scored_0829 158 -> 157, credited to goodpjw2008 DAG-LNS) but did not submit (18 min after the g11 submission); the 06:17 pass submitted 124,146 (ref 60151521): rank 351 of 6,751 (tied 348-351, latest). Silver line (rank 337) 124,142, 4 below us; bronze (rank 675) 124,184; gold (rank 23) 122,112 (moved 58 since yesterday); #10 121,383; #1 119,366 (a new leader, 124 better than the old #1).
- 20 Dec 07:17 UTC: hourly pass merged 2 from goodpjw2008 our_programs.csv (Apache 2.0; scored_0012 168 -> 166); peer sync 0. Submitted 124,144 (ref 60153968): rank 349 of 6,755 (tied 348-349, latest). Silver line (rank 337) 124,139, 5 below us; bronze (rank 675) 124,184; gold (rank 23) 122,112; #10 121,383.
- 20 Dec 08:17 UTC: hourly pass merged 2 from ishankarnick frontier (scored_0291 150 -> 149 and scored_0544 161 -> 160, credited to goodpjw2008 DAG-LNS); peer sync 0. Submitted 124,142 (ref 60156807): rank 350 of 6,764 (tied 348-350, latest). Silver line (rank 338) 124,137, 5 below us; bronze (rank 676) 124,180; gold (rank 23) 122,112; #10 121,383.
- 20 Dec 09:17 UTC: hourly pass merged 2 from ishankarnick frontier (scored_0038 136 -> 134, credited to ozertuu); peer sync 0. Submitted 124,140 (ref 60159243): rank 350 of 6,768. Silver line (rank 338) 124,134, 6 below us; bronze (rank 676) 124,178; gold (rank 23) 122,097; #10 121,325.
- 20 Dec 09:46 UTC: round-5 l12 harvested by the teammate: **c01 v18 0 in 43.6 CPU-h, c02 v17 0 in 42.4 CPU-h.** These ran my round-5 hand edit (the 21 round-3 multiplicative near misses moved to T 3,600 s); most ended equal to the record (0657 87/87, 0686 85/85, 0128 98/98, 0084 37/37). Lesson: multiplicative puzzles that ended equal to the record at T 1,200 s do not convert at T 3,600 s either (0 in 86 CPU-h). g11 v8's 0879 and 0078 were the exceptions. That agrees with dropping multiplicative near misses, and the repeat-after-a-gain rule stays the main one. Both relaunched at 09:46 on round-6 v2 (c01 v19 and c02 v18, 11 tasks each). t01 v5 still queued (46 h).
- 20 Dec 10:47 UTC: c04 v17 (round 5, l3 at T 2,400 s: L5, L3 rest and far starts) harvested: merged 0 in 42.9 CPU-h, 17 done (1 gated), 1 partial, 2 not started; ties such as 0874 27/27 and 0567 95/95. Round 5 so far: 4 merged (all g11 v8) in about 159 CPU-h. Relaunched as c04 v18 on round-6 v2 L3 (20 tasks, 114 KB). c03 and c05 due about 11:50.
- 20 Dec 11:17 UTC: hourly pass merged 3 from the public refresh (0154 143 -> 141 and 0826 186 -> 185, both via ishankarnick's submission.csv, origin ozertuu, already attributed); refresh 50 checked, 90 new output files, 45 left. Submitted 124,137 (ref 60163772): rank 350 of 6,781 (tie 350-351). Silver line 124,130 (rank 339), 7 away; bronze 124,175; gold 122,097; #1 119,366.
- 20 Dec 11:46 UTC Round 5 finished (teammate b91e36b, checked against the fleet log): c03 v17 [l3, T 2400] merged 1 (0093 96 -> 95, group "carried L7 shared <3.9", 42.1 CPU-h); c05 v17 [l3ctl] merged 3 (0588 125 -> 122, group "carried N second pass", 39.6 CPU-h, 7 of 14 passes gated). Round 5 CPU total 4 merged over ~211 CPU-h (0.019 per CPU-h; c01, c02, c04 all 0) plus g11 v8 4 over 30 CPU-h (0.133), 0 rejected. Overall 8 over ~241 CPU-h. c03 v18 (20 tasks) and c05 v18 (14 tasks) relaunched on round-6 v2 at 11:46, so all 5 CPU slots are on round 6; t01 v5 still queued (48 h); g11 waits for the Monday 00:00 reset. For the round-7 build: neither 0588 nor 0093 is in a round-6 kernel (0588 sits at index 20 of queue_r6_L12/L3ctl with the stale 143 start), so both need a repeat pass from their new records (the r6plan rule: a repeat after a gain pays 0.151 per CPU-h), together with 0078 (partial-pass gain, not counted by r6build).
- 20 Dec 12:17 UTC: hourly pass merged 4 from the peer sync (round-5 c03/c05 gains 0093 96 -> 95 and 0588 125 -> 122, our own slowcool, no provenance check needed); refresh 50 checked, 9 new output files, 0 gains, 42 left. Submitted 124,133 (ref 60165799): rank 348 of 6,786 (tie 346-348). Silver line 124,127 (rank 339), 6 away; bronze 124,175; gold 122,097; #1 119,366.
- 20 Dec 17:17 UTC: fifth hourly pass in a row with no gain (store 124,133; public refresh 50 checked, 31 new output files, 0 gains; peer 0). Leaderboard: rank 366 of 6,817, silver line 124,119 (rank 340), 14 away and widening about 2-3 an hour; bronze 124,175; gold 122,093. Round-6 harvests start ~20:40 UTC.
- 20 Dec 18:17 UTC: hourly pass merged 1 from the public refresh (0150 154 -> 153 via sefacicek46 best_programs.csv, origin ozertuu per ishankarnick sources.csv, both already attributed); refresh 50 checked, 16 new output files, 41 left. Submitted 124,132 (ref 60178455): rank 364 of 6,829 (tie 363-364). Silver line 124,119 (rank 341), 13 away; bronze 124,175; gold 122,038 (fell 55 in an hour); #1 119,366.
- 20 Dec 18:46 UTC TPU (teammate, checked against the fleet log): the old t01 v5 [tasks_tpu] finally started after ~53 h queued and ended cancelAcknowledged; harvest: kernel gain 2 (tw_live@lin 1, tw_rex@lin 1), merged 0, 239.9 CPU-h, 228 lineages updated, +35 fresh-build lineages (pool 3,711). The fallback "tasks" profile stays at ~0 per CPU-h, as measured before. t01 v6 [tasks_slowcool_tpu] launched at once on queue_r6_tpu: 70 tasks, budget 3,900 s by profile design (224 workers, about 240 CPU-h at T 1,200), 149 KB pushed without error. CPU round 6 still running; store 124,132.
- 20 Dec 19:17 UTC: hourly pass merged 1 from the public refresh (0291 149 -> 148 via ishankarnick submission.csv, origin alexchilton Rudolph programs CC0, already attributed); refresh 50 checked, 47 new output files, 38 left. Submitted 124,131 (ref 60180795): rank 365 of 6,836 (tie 364-365). Silver line 124,116 (rank 341), 15 away; bronze 124,173 (42 behind us); gold 122,038; #1 119,366.
- 20 Dec 20:46 UTC Round-6 l12 harvest (teammate 94b726b, checked against the fleet log): c01 v19 merged 2 (0336 138 -> 136, its third gain), 39.4 CPU-h, 11 passes (3 gated), 0861 and 0528 did not gain again; c02 v18 merged 1 (0193 112 -> 111), 40.4 CPU-h, 11 passes (2 gated). 3 over 79.8 CPU-h (0.038 per CPU-h). c01 v20 and c02 v19 relaunched at once on queue_r6_L12 (G and H items, 11 each). Store 124,128 on the teammate branch.
- 20 Dec ~21:05 UTC Interim queue update (round-6 v3, research/round16/r7i/): five repeats after a gain are at the head of queue_r6_L3ctl and queue_r6_L12 (T 3,600 s), so c05 (~22:50) and g11 (00:00) take them before the round-7 evaluation: 0336 (4th pass), 0193 (4th), 0588 (3rd) from r6build's A/D rules on a fresh extract, plus two manual items the rules leave out: 0078 (gained on a partial g11 v8 pass) and 0093 (gained on its first pass at T 2,400 s, shared 3.1 per target, outside the top cells). Each: starts [last pass's start, today's record], max_passes = passes + 1. verify.py 0 problems; none excluded. The full r6build run on this extract (r7i_build.log) is kept only as a reference; the round-7 build waits for the c03 / c04 / c05 harvests (~21:50-22:50).
- 20 Dec 20:49 UTC The teammate applied 712d308 (aac601a; both files checked identical to ours). l3ctl dry run: c05 v19 will take 0336, 0193, 0588, 0078 and 0093 first, then nine r6 items (0216, 0778, 0961, 0018, 0736, 0599, 0603, 0462, 0406); 0 invalid starts, T 3,600 s, 101 KB.
- 20 Dec 21:17 UTC: hourly pass merged 3 from the peer sync (round-6 l12 gains 0336 138 -> 136 and 0193 112 -> 111, our own slowcool); refresh 50 checked, 24 new output files, 0 gains, 34 left. Submitted 124,128 (ref 60184119): rank 364 of 6,843 (tie 363-364). Silver line 124,116 (rank 342), 12 away; bronze 124,173; gold 122,019; #1 119,366.
- 20 Dec 21:46 UTC Round-6 harvest (teammate, checked against the fleet log): c04 v18 [l3, T 2,400 s, multiplicative near misses] merged 1 (0872 97 -> 96), 43.2 CPU-h, 14 passes done, 1 partial, 5 not started; c05 v18 [l3ctl] merged 0, 35.8 CPU-h, finished early (541 min), 14 passes (9 gated). Round 6 so far 4 over 159 CPU-h (0.025 per CPU-h); c03 v18 due ~22:50. Relaunched at once: c04 v19 [l3] 20 tasks from queue_r6_L3; c05 v19 [l3ctl] 14 tasks, the five repeats (0336, 0193, 0588, 0078, 0093) plus nine more (0023, 0122, 0234, 0551, 0633, 0658, 0688, 0832, 0990). Store 124,127.
- 20 Dec ~21:55 UTC Round-7 planning agent launched (Fable, research/round16/r7plan/): applies r6plan NOTES section 8 to the round-6 results (including c03 v18 at ~22:50), builds queue_r7_* with an r7build.py that also counts gains on partial passes, runs verify.py and a dry run, and, if cells close, counts the slot-rounds left without rule-backed work and ranks options for them from measured rates only. Deadline 23:35 UTC, before g11's 00:00 relaunch. I install and commit.
- 20 Dec 22:17 UTC: hourly pass merged 3 (0293 175 -> 174 via ishankarnick, origin ozertuu; 0764 180 -> 179 via ishankarnick, origin goodpjw2008 DAG-LNS; both already attributed; 0872 97 -> 96 from the peer sync, our own c04 v18). Refresh 50 checked, 23 new output files, 42 left. Submitted 124,125 (ref 60185956): rank 358 of 6,845 (tie 355-358). Silver line 124,116 (rank 342), 9 away; bronze 124,171; gold 122,019; #1 119,366.
- 20 Dec 22:46 UTC Round-6 c03 v18 [l3, T 2,400 s] harvested (checked against the fleet log): merged 0, 42.1 CPU-h, 16 passes done, 4 not started (ties at the record). Round 6 CPU total: 4 over ~201 CPU-h (0.020 per CPU-h): c01 +2, c02 +1, c03 0, c04 +1, c05 0. c03 v19 relaunched at once from queue_r6_L3 (20 tasks). Store 124,125.
- 20 Dec ~22:50 UTC Round-7 plan (Fable, research/round16/r7plan/NOTES.md; extract 3a571b1 with c03 v18, store 124,125). Rounds 3-6 by group, applying r6plan NOTES section 8 literally:

  | Group | Passes | Gain | CPU-h | Per CPU-h | Decision |
  |---|---|---|---|---|---|
  | Repeats after a gain (A, D; pooled rounds 3-6) | 34 | 15 | 128.2 | 0.117 (third and later 0.110; round 6 alone 0.064) | keep, no cap |
  | E (one pass, within 1 of the record) | 15 | 6 | 51.2 | 0.117 | keep |
  | B (round 6) | 5 | 0 | 18.6 | 0 | - |
  | F near-miss third passes | 6 | 0 | 20.2 | 0 | close |
  | S / S2 small independent probes | 8 | 0 | 24.4 | 0 | close |
  | G fleongg 3.9-4.35 | 4 | 0 | 6.4 | 0 (all gated) | close |
  | L6 large independent | 11 | 0 | - | 0 (all gated) | close |
  | Multiplicative second passes | 28 | 2 | 100.2 | 0.020 | finished (except repeats after a gain) |
  | L7h / shared below 3.9 (pooled) | - | - | 113 | 0.009 | close for round 7 |

  Rule 10 applies: only the repeat rule pays. queue_r7_{L12, L3, L3ctl} hold the same 18 items (0872 R; 0079, 0940, 0259, 0949 R2 = repeats the old builder left out because their seeds converged; the five repeats held by c05 v19, carried; seven K = near misses right after a gain, 0 in 2 so far; 0708 E); tpu 113, all held. r7build.py counts gains on partial passes and writes no closed groups or filler. verify.py 0 problems (also against our store), dry7 0 invalid starts. Dry run: g11 at 00:00 takes 11 (0872, 0079, 0940, 0259, 0949, 0861, 0350, 0838, 0644, 0672, 0238); c01 at 07:30 takes 2; c02, c03, c04, c05 and the next TPU round get nothing: about 205 CPU-h per round without rule-backed work. Its ranked proposal for those slots: (1) a parallel second run of every live repeat on another kernel (needs a held-set bypass for marked items and a seed offset in the runner), 0.06-0.10 per CPU-h, about 10 puzzles = 1 kernel; (2) second passes for 0773 and 0989 (E class; rule 3 says no), ~0.09, 9 CPU-h; (3) nothing else reaches 0.03 (multiplicative 0.012, shared below 3.9 0.009, "tasks" engines 0.003). Expected from the round-7 list itself: g11 about 2 (range 0-5), c01 about 0.4. A repeat that gains on a running kernel only re-enters through a rebuild, so the queues must be rebuilt at each harvest (`research/round16/r7plan/scripts/run.sh X/elf`).
- 20 Dec ~22:55 UTC Installed queue_r7_{L12, L3, L3ctl, tpu} in kaggle/slowcool/ and pointed only the gpu profile at queue_r7_L12 (g11 at 00:00). The CPU and TPU profiles stay on queue_r6 for now (its remaining items are low-rate filler, better than idle because Kaggle CPU time is free); the CPU filler decision is due before c01/c02 relaunch at ~07:30.
- 20 Dec ~23:00 UTC Sent a606474 to the teammate (four queue_r7 files plus the gpu profile only). Implementation agent launched (Opus, research/round16/r7twin/): a double-seed profile for repeats after a gain (16 seeds instead of 8, fewer tasks per kernel), so the kernels without rule-backed work spend their CPU on the only class that pays. If 8 seeds gain 44% of the time and seeds are roughly independent, 16 gain ~69%; the extra seeds are worth an estimated 0.06-0.10 per CPU-h against ~0.01 for filler. Design A needs only a new profile and queue file if the runner gives 16 distinct seeds; design B (a held-set bypass plus a seed offset) only if A cannot work. Deliverables: local dry run and a short smoke test, by 06:00 UTC, before c01/c02 relaunch at ~07:30.
- 20 Dec 22:50 UTC The teammate applied a606474 (a5aec65; the four queue_r7 files and the gpu profile checked identical to ours). g11 dry run: 11 tasks 0872, 0079, 0940, 0259, 0949, 0861, 0350, 0838, 0644, 0672, 0238, all with two starts, 0 invalid starts, T 3,600 s on 4 workers, 99 KB; launch at the 00:00 quota reset. l12, l3, l3ctl and tpu stay on queue_r6.
- 20 Dec ~23:15 UTC Double-seed result (Opus, research/round16/r7twin/NOTES.md): design A works with no fleet code change. In the runner (kaggle/runner.py 1109-1331) 16 seeds are 16 distinct numbers (each launch draws a random base, fleet.py:299), seed j uses starts[j*2//16] (8 per start), the gate still runs after 4 seeds and the best 2 of 16 are resumed; T stays 3,600 s; 5 puzzles plan to 10.29 of 10.80 h. New profile tasks_slowcool_rep16 (l3ctl with seeds 16, per_kernel 5) and queue_r7_rep16.json (11 items, verify 0 problems): the R, R2 and carried repeats with max_passes + 1, so each gets one 16-seed pass right after its 8-seed round-7 pass (all are held now), and 0708 (E). Smoke test (T 150 s, under 0.5 CPU-h): 16 distinct seeds, 8 per start, gate passed on 0949 and fired on 0708, 22 programs valid. Dry run of 21 Dec: c02 (rep16) takes the five carried repeats at ~08:50 after c05 v19's harvest (idle from ~07:30), c03 (rep16) the R / R2 five at ~11:00 after g11's harvest (idle from ~09:50). An empty rep16 slot launches nothing and retries at every poll. c04 and c05 still have no rule-backed work. Caveats: a twin whose 8-seed pass gained still runs from the old starts; the 8-seed "live" test in r7build.py and r3eval.py must be scaled before it reads a 16-seed pass; build_rep16.py must not be rerun as is on a later file.
- 20 Dec ~23:20 UTC Plan for 21 Dec: c02 and c03 -> tasks_slowcool_rep16; c01 (l12) -> new queue_r7_L12f.json (the 18 round-7 items, then the 274 other queue_r6_L12 items as free-compute filler; verify 0 problems), so c01 takes 0629 and 0708 first; c04 and c05 stay on queue_r6 filler (Kaggle CPU time costs nothing); g11 stays on queue_r7_L12.
- 20 Dec 23:17 UTC: hourly pass merged 1 from the public refresh (0451 104 -> 103 via viktorbarbarich best_programs.csv, CC0, already attributed; ishankarnick lists the origin as alexchilton CC0). Refresh 50 checked, 22 new output files, 39 left. Submitted 124,124 (ref 60187448): rank 358 of 6,848. Silver line 124,112 (rank 342), 12 away; bronze 124,171; gold 122,019; #1 119,366.
- 21 Dec 00:02 UTC The teammate reported that g11 did NOT launch: Kaggle's GPU quota week resets on Saturday 00:00 UTC, not Monday, and 28.17 of 30 h are used, so g11 cannot run again before Sat 26 Dec. The 11 round-7 items meant for g11 are free, and ba5ff31 (which relied on g11 holding them) was not applied.
- 21 Dec ~00:30 UTC Revised CPU plan for 21 Dec (dry run research/round16/r7twin/dry2.log with scripts/drytwin2.py on a fresh extract; verify.py 0 problems on all three new files):
  - c01 -> tasks_slowcool_rep16 on queue_r7_rep16b.json (R 0872 and R2 0079, 0940, 0259, 0949 get their round-7 pass at 16 seeds, max_passes as in queue_r7_L12; the carried five keep max_passes + 1): ~07:30, 5 tasks.
  - c05 -> tasks_slowcool_rep16: ~08:50 after its own v19 harvest, 5 tasks (0336, 0193, 0588, 0078, 0093 at 16 seeds).
  - c02 stays on l12, now queue_r7_L12g.json (the seven K items and 0708, then filler): ~07:30, 11 tasks.
  - c03 and c04 stay on l3, now queue_r7_L3f.json (0773 and 0989 second passes, r7plan's rank-2 proposal, then filler): c04 ~08:50 takes 12 tasks; c03 ~09:50 finds nothing.
  - queue_r6_L3 is exhausted and the r6 filler tail has only ~13 eligible items left. c03 from ~09:50 and c01 after ~18:30 will wait with nothing to launch (an empty slot launches nothing and retries at every poll), which keeps them free for repeats that a rebuild adds after a gain. The old "tasks" fallback (0.003 per CPU-h) is not worth blocking a slot for 11 h.
  - The ba5ff31 files queue_r7_rep16.json and queue_r7_L12f.json are superseded and not used.
- 21 Dec 00:05 UTC The teammate applied plan (b) (51585c5; the six files checked identical to d41331d; live config: c01 rep16, c02 l12, c03 l3, c04 l3, c05 rep16; rep16 has seeds 16, per_kernel 5, queue_r7_rep16b). Its dry runs: rep16 slot 1 5 tasks (0872, 0079, 0940, 0259, 0949, 90 KB), slot 2 none until c05 v19's harvest; l12 11 tasks (0861 ... 0850, 104 KB); l3 15 tasks from 0773, 0989 (per-profile view, without cross-profile holds). Idle slots stay idle. Next: at each harvest, rebuild repeat items for new gains (r7plan scripts/run.sh, with the 16-seed caveats of r7twin NOTES section 8).
- 21 Dec 00:17 UTC: hourly pass merged 1 from the public refresh (0353 135 -> 134 via ishankarnick, origin ozertuu, already attributed); refresh 50 checked, 17 new output files, 40 left. Submitted 124,123 (ref 60190851): rank 361 of 6,853 (tie 359-361). Silver line 124,106 (rank 342), 17 away; bronze 124,169; gold 122,019; #1 119,366.
- 21 Dec 03:17 UTC: hourly pass merged 2 from the public refresh (0040 160 -> 159, origin goodpjw2008 DAG-LNS; 0384 132 -> 131, origin ozertuu; both via leoprovorov public_merge.csv, all already attributed). The 02:17 refresh had been rate-limited (HTTP 429, 0 notebooks). Refresh 50 checked, 12 new output files, 29 left. Submitted 124,121 (ref 60197294): rank 371 of 6,864 (tie 370-371). Silver line 124,102 (rank 343), 19 away; bronze 124,167; gold 121,999; #1 119,366.
- 21 Dec 05:17 UTC: hourly pass merged 2 from the public refresh (0408 143 -> 142, origin ozertuu; 0973 96 -> 95, origin goodpjw2008 DAG-LNS; both via ishankarnick, already attributed); refresh 50 checked, 55 new output files, 50 left. Submitted 124,119 (ref 60201687): rank 371 of 6,876 (tie 370-371). Silver line 124,100 (rank 343), 19 away; bronze 124,165; gold 121,935; #1 119,366. Note: 0408 is held by c01 v20 (an H third pass); that pass now needs 141 or better to count.
- 21 Dec 05:46 UTC c01 v20 [l12, r6 G and H items] harvested early (checked against the fleet log): merged 0, 33.0 CPU-h, 11 passes (4 gated; e.g. 0437 and 0740 ended on the record). First 16-seed kernel launched at once: c01 v21 [tasks_slowcool_rep16], 5 tasks (0872, 0079, 0940, 0259, 0949), budget 11 h. Store 124,119.
- 21 Dec 06:46 UTC c05 v19 [l3ctl; the five repeats at the head, 8 seeds] harvested early (checked against the fleet log): merged 1 (0193 111 -> 110, its third gain in four passes), 30.8 CPU-h, 14 passes (11 gated). The five repeats: 0193 gained; 0093 ended on the record (95); 0078 1 above (97 vs 96); 0336 4 above and 0588 5 above (gated). Repeats after a gain since 20 Dec: 0336 +2, 0193 +1, +1; 0588, 0078, 0093 0. c05 v20 [rep16] launched at once on the same five at 16 seeds (queue_r7_rep16b, as planned). 0336 and 0588 will most likely gate after 4 seeds, which ends them early; 0193 runs from slightly stale starts (its second start, 111, is now 1 above the record). No rebuild: both rep16 slots are busy until ~17:00, and 0193 is already in c05 v20. Store 124,118.
- 21 Dec 07:17 UTC: hourly pass merged 1 from the peer sync (0193 111 -> 110, our own c05 v19); refresh 50 checked, 27 new output files, 0 gains, 49 left. Submitted 124,118 (ref 60206192): rank 373 of 6,888 (tie 372-373). Silver line 124,099 (rank 344), 19 away; bronze 124,165; gold 121,935; #1 119,366.
- 21 Dec 07:46 UTC c02 v19 [l12, r6 filler] harvested: merged 0, 38.4 CPU-h, 11 passes (1 gated); 8 of 11 ended on the record, 0509 and 0512 1 above. c02 v20 [l12, queue_r7_L12g] launched at once with the K items and 0708 (0861, 0350, 0838, 0644, 0672, 0238, 0629, 0708, 0689, 0231, 0850), due ~18:30. A rebuild with r7build.py on a fresh extract (scratch only) gives no new items: only the 10 carried repeats, all held now; the c02 v19 ties are either not live (seeds collapsed on one value) or below the top cells (0509, 0895: rule 5). So c04 (~08:50) and c03 (~09:50) keep queue_r7_L3f as installed. Store 124,118.
- 21 Dec 08:46 UTC c04 v19 [l3, T 2,400 s, r6 L3] harvested (checked against the fleet log): merged 3 (0141 113 -> 112, 0236 100 -> 98), 42.6 CPU-h, 15 passes done, 1 partial, 4 not started. c04 v20 [l3, queue_r7_L3f] relaunched at once with 16 tasks. Store 124,115. r7build.py on a fresh extract (research/round16/r7twin/r7build_0848.log) gives two new repeats after a gain: 0141 (mixed, 3.61 per target, max_passes 3) and 0236 (shared, 3.50, max_passes 2), each with starts [last start, record]. Put at the head of queue_r7_L3f (verify 0 problems) so c03 takes them at its ~09:50 relaunch, at the T 2,400 s they gained at.
- 21 Dec 08:49 UTC The teammate applied 4ad5ae5 (06f35ec; queue_r7_L3f checked identical). l3 dry run: 2 tasks (0141, 0236), 0 invalid starts, T 2,400 s, 87 KB; no filler is eligible beyond them (c04 v20 holds the rest). c03 v20 takes these two at ~09:50 and will finish early.
- 21 Dec 09:17 UTC: hourly pass merged 4 (0141 113 -> 112 and 0236 100 -> 98 from the peer sync, our own c04 v19; 0408 142 -> 141 via ishankarnick, origin goodpjw2008 DAG-LNS, already attributed). Refresh 50 checked, 40 new output files, 47 left. Submitted 124,114 (ref 60211463): rank 374 of 6,897 (tie 373-374). Silver line 124,098 (rank 344), 16 away; bronze 124,163; gold 121,870 (fell 65 since 05:17); #1 119,366.
- 21 Dec 09:46 UTC c03 v19 [l3, T 2,400 s, r6 L3] harvested (checked against the fleet log): merged 0, 43.6 CPU-h; 15 passes done, 2 partial, 3 not started; 15 of the 17 finished puzzles ended exactly on the record (ties), 0539 1 above. c03 v20 [l3, queue_r7_L3f] relaunched at once with 5 tasks: the repeats 0141 and 0236, plus 0132, 0479 and 0785 (c03 v19's unstarted items, freed by the harvest). All 5 CPU slots busy: c01 v21 and c05 v20 (rep16, to ~17:00), c02 v20 (K items, ~18:30), c04 v20 (L3f, ~19:40), c03 v20 (short). Store 124,114.
- 21 Dec 10:17 UTC: hourly pass merged 2 from the public refresh (0415 141 -> 140 and 0483 157 -> 156, both viktorbarbarich best_programs.csv, CC0, already attributed); peer sync 0. Submitted 124,112 (ref 60214164): rank 378 of 6,898 (tied with apricot7 at 377, who submitted first). Lines: silver 124,094 (rank 345, 18 away), bronze 124,161, gold 121,870, #1 119,366.
- 21 Dec 14:17 UTC: hourly pass merged 2 from the public refresh (0468 143 -> 142 and 0608 136 -> 135, both via ishankarnick submission.csv; sources.csv gives origins ozertuu and goodpjw2008 DAG-LNS, both already attributed). No fleet harvest since 09:46; peer sync 0. Submitted 124,110 (ref 60223401): rank 383 of 6,931 (tied at 124,110 with PrizeHunter and So, who submitted first). Lines: silver 124,086 (rank 347, 24 away), bronze 124,159, gold 121,855, #1 119,366.
- 21 Dec 14:46 UTC c03 v20 [l3, 5 tasks, queue_r7_L3f] harvested early (241 min; checked against the fleet log, teammate d6957c4): merged 0, 14.7 CPU-h; 5 passes done: 0141 112/112 and 0236 98/98 (both repeats tied their new records), 0785 94/94, 0132 91/91, 0479 105/104. c03 idle (no eligible l3 work). r7build.py --repeat-multi on the d6957c4 extract: the only rule-backed items not held by a running kernel are 0141 and 0236 (K: one more pass after their first pass without a gain since the gain; mp 4 and 3, starts [129, 139] and [108, 117]). Added both at the head of queue_r7_rep16b (16 seeds, T 3,600 s; verify.py 0 problems on rep16b, L3f, L12g) and asked the teammate to put c03 on the rep16 profile. Everything else rebuilt is closed (rules 2, 5, 6) or held by c01, c02, c04, c05.
- 21 Dec 14:50 UTC The teammate applied c89f0c2 (530f8af; queue_r7_rep16b checked identical) and moved c03 to rep16: c03 v21 [rep16] launched with 2 tasks (0141, 0236), due ~23:50. slot_profiles: c01, c03, c05 rep16; c02 l12; c04 l3.
- 21 Dec 15:17 UTC: hourly pass merged 3 from the public refresh (0040 159 -> 158 and 0708 136 -> 134, both sefacicek46 best_programs.csv, already attributed); peer sync 0. 0708 is the E item c02 v20 is running, so that pass now needs 133 or better to count. Submitted 124,107 (ref 60226175): rank 382 of 6,939 (tied with AAA Powerhouse, who submitted first). Lines: silver 124,084 (rank 347, 23 away), bronze 124,156, gold 121,845, #1 119,366.
- 21 Dec 15:46 UTC harvests (checked against the fleet log, teammate 5c6ad63): c02 v20 [l12, queue_r7_L12g] merged 0, 30.4 CPU-h (11 passes, 6 gated; K items 0861 147/143, 0350 50/48, 0838 128/128, 0644 132/127, 0672 49/48, 0238 132/128, 0629 140/139; E 0708 137 against the new public record 134). c04 v20 [l3, L3f] merged 1 (0360 114 -> 113), 26.4 CPU-h (16 passes, 11 gated; 0773 39/38, 0989 79/75, 0591 111/110). c05 v20 [rep16, first 16-seed harvest] merged 1 (0588 122 -> 121), 32.0 CPU-h (0336 140/136 gated, 0193 111/110, 0078 96/96, 0093 95/95). c02, c04 and c05 idle. Teammate store 124,105.
- 21 Dec ~16:00 UTC Rebuild for the idle slots. r7build.py now scales the live test with the seed count (`< 6 * seeds // 8`, r7twin NOTES section 8). On the 5c6ad63 extract it gives three rule-backed items: R 0588 (mp 5, starts [143, 121]), R 0360 (mp 2, [127, 113]), K 0193 (mp 6, [131, 125]); all else is closed (rules 2, 5, 6) or held. Three items for three idle slots: new profile rep64 (rep16 with seeds 64, keep 4, per_kernel 1, queue_r7_rep64.json; planned 7.2 h per kernel by sc_plan) so each kernel works one puzzle at 64 seeds instead of one kernel taking all three at 16 and two slots idling. verify.py 0 problems (rep64, rep16b, L3f, L12g). Smoke test (sc.py localtest, T 150 s, 0360): 64 distinct seeds, 32 per start, gate passed, kept 4, valid output, state done (research/round16/r7twin/smoke64.log). Commit 0ec123f; asked the teammate to put c02, c04, c05 on rep64.
- 21 Dec 16:09 UTC The teammate applied the rep64 plan (ade0438; profile and queue checked identical): c02 v21 (0588), c04 v21 (0360), c05 v21 (0193) launched on rep64, one puzzle each, due ~23:30. Same poll: c01 v21 [rep16] harvested (checked against the fleet log): merged 0, 38.0 CPU-h, 5 passes, 0 gated: 0872 96/96, 0079 128/127, 0940 111/111, 0259 98/97, 0949 78/77. r7build on ade0438: K 0940 (mp 3, starts [127, 148]) and K 0079 (mp 3, one start 132) are eligible; 0872, 0259, 0949 closed (multiplicative, rule 6). Both added to queue_r7_rep64 (verify.py 0 problems); asked the teammate to move c01 and c03 to rep64 (c01 takes 0940 now, 0079 goes to the next free slot, c03 at ~23:50).
- 21 Dec 16:11 UTC The teammate applied 917d5ae (0a35298; queue_r7_rep64 checked identical) and moved c01 and c03 to rep64: c01 v22 [rep64] launched with 0940 (due ~23:30). 0079 waits for c03 (rep16 v21 running, ~23:50). All five CPU slots busy.
- 21 Dec 16:17 UTC: hourly pass merged 3: the peer sync brought our own fleet gains 0360 114 -> 113 (c04 v20) and 0588 122 -> 121 (c05 v20); the public refresh brought 0839 159 -> 158 via ishankarnick submission.csv (sources.csv: alexchilton, CC0, already attributed). Submitted 124,104 (ref 60228531): rank 380 of 6,943 (tied with Morylov Yehor, who submitted first). Lines: silver 124,082 (rank 348, 22 away), bronze 124,155, gold 121,845, #1 119,366.
- 21 Dec 16:46 UTC rep64 flaw (reported by the teammate, checked against the fleet log c3f8ed7): c02 v21 (0588) was gated after 25 min, 1.6 CPU-h. The pass-rule gate (seeds_first 4, gate_above 4) reads only the first 4 seeds, and with 64 seeds and two starts those all come from start 0 (the rough start, 143 for 0588: 131, 127, 130, 133 against 121), so the record start never ran and the pass was spent. My 16:00 smoke test missed it because localtest's default base=start makes the kernel record the start, so the gate cannot fire. (rep16 has the same order: seeds 0-7 from start 0.) c04, c05, c01 passed their gates and are still running. c02 relaunched at 16:46 as v22 on 0079 (one start, 132).
- 21 Dec ~16:55 UTC Fix: gate off in rep64 (seeds_first and gate_above null; every seed runs) and 0588 mp 5 -> 6 for one ungated pass; it waits for the next free slot (~23:30). Checked with localtest --base store --set seeds=8 on 0588: no gate, 8 seeds (4 per start), state done (appended to research/round16/r7twin/smoke64.log). At the cut, the record-start seeds gave 123-124 and the rough-start seeds 132-137. verify.py 0 problems.
- 21 Dec 16:52 UTC The teammate applied c80d374 (ae50eef; rep64 profile and queue checked identical): gate off for future rep64 launches, 0588 (mp 6) waits for the next free slot.
- 21 Dec 19:46 UTC c03 v21 [rep16, 0141 and 0236 K passes] harvested (checked against the fleet log): merged 0, 15.2 CPU-h, 2 passes done (0 gated), 253 min: 0141 113/112, 0236 98/98. Both now have two passes in a row without a gain (rule 2: closed). c03 v22 [rep64, gate off] relaunched at once on 0588 (its ungated pass, mp 6), due ~03:00. Queue rep64 now has nothing else eligible; c01 (0940), c02 (0079), c04 (0360), c05 (0193) due ~23:30-00:00.
- 21 Dec ~19:55 UTC New lead and a research agent (Fable, research/round16/r8fresh/). Over all harvested slowcool passes on the teammate branch, passes whose second start was the current record gained 13 of 49 times (27%) versus 7 of 77 when the second start was an older lineage, and the final best mostly came from the record-start seeds (strong selection bias: those are mostly repeats after a gain). Hypothesis "P class": a slowcool pass seeded from the record of a puzzle that a public source just improved pays like the repeat class (goodpjw: freshly changed programs ~9x converged ones); the round-7 classes only look at our own pass history, so this was never tested. The agent checks earlier rounds, quantifies the evidence and, if it holds up, builds a test queue and a gate-off 16-seed profile for the four kernels that go idle at ~23:30-00:00.
- 21 Dec 20:05 UTC r8fresh agent (Fable) report, research/round16/r8fresh/NOTES.md. Verdict: test the P class for one round on the 4 kernels that go idle tonight; expectation 2-5 instructions (0.02-0.04 per CPU-h), most likely below the keep line. Evidence: the 27% lead is selection (all 49 record-start passes ran on puzzles that had just gained, 45 right after a gain). Inside the same passes, top cell: 15 of 104 record-start seeds below the record at the cut against 3 of 104 rough-start seeds, so a slowcool-made record start is worth about 5 rough seeds; the effect is fading (12/64 earlier, 3/124 later, 1/64 in 16-seed passes). Only 3 passes ever used a public record as a start (12 seeds, 0 below). Freshness alone from rough starts: 0.036 per CPU-h over 63 passes (fleet average 0.043 over 580 passes, 1,664.5 CPU-h). No earlier slowcool test from fresh public records in rounds 9-16; nearest: hot_rand (triwalk from records under 24 h old) merged 0 in 358 CPU-h, killed; round 13 tw_spareL on the fresh queue 0 in 44 CPU-h. Built: queue_r8_p16.json (24 items: 16 P = top-cell puzzles whose record a public source lowered in the last 72 h, starts [previous record, record]; 4 controls = same cell, public record unchanged 7+ days; 4 spares), profile tasks_slowcool_p16 (16 seeds, keep 2, gate off, 5 per kernel; 10.29 h planned of 10.92 h); about 156 CPU-h. verify.py 0 problems; smoke on 0708 ok. Decision rule (P items, merged per CPU-h): 0.10+ keep with the repeats; 0.05-0.10 idle slots only; 0.03-0.05 filler; below 0.03 close; 2+ control hits in 4 would mean record starts work on converged records too. Deploy at the ~23:46 harvests after a rebuild (scripts/run.sh on a fresh extract); R items from those harvests go to rep64 first.
- 21 Dec 21:17 UTC: hourly pass merged 3 from the public refresh (0257 171 -> 170, 0860 130 -> 129, 0875 152 -> 151, all from the output of viktorbarbarich's public notebook search-animated-in-3blue1brown-style-124-152; public notebook outputs are Apache 2.0, covered by THIRD_PARTY.md line 27). Submitted 124,101 (ref 60237182): rank 384 of 6,966. Lines: silver 124,078 (rank 349, 23 away), bronze 124,152, gold 121,798, #1 119,119 (moved from 119,366).
- 21 Dec 22:17 UTC: hourly pass merged 2 from the public refresh (0660 161 -> 159, output of goodpjw2008's public notebook santa-2026-gap-guided-gpu-rebuild-lb-124-150, Apache 2.0, THIRD_PARTY.md line 27). Submitted 124,099 (ref 60238930): rank 383 of 6,968 (tied at 124,099 with nady_researcher and __yktm31__, who submitted first). Lines: silver 124,075 (rank 349, 24 away), bronze 124,151, gold 121,798, #1 119,119.
- 21 Dec 22:46 UTC Kaggle rate-limited the teammate account (HTTP 429 on the dataset status call, checked in the fleet log; Retry-After ~5,290 s, to ~00:15). Kernel status calls still worked; harvests and relaunches due ~23:30-00:00 may slip. The teammate added a 00:20 check-in. The P-class deployment waits for those harvests.
- 21 Dec 23:17 UTC: hourly pass merged 3 from the public refresh (0860 129 -> 128, 0878 139 -> 138, 0900 147 -> 146, output of viktorbarbarich's public notebook search-animated-in-3blue1brown-style-124-147, Apache 2.0, THIRD_PARTY.md line 27). Submitted 124,096 (ref 60240836): rank 381 of 6,969. Lines: silver 124,072 (rank 349, 24 away), bronze 124,147, gold 121,787, #1 119,119.
- 22 Dec 00:32 UTC rep64 harvests (delayed by the teammate's Kaggle 429s; checked against the fleet log, teammate 23638e1): c01 v22 0940 111/111, c02 v22 0079 127/127, c04 v21 0360 113/113, c05 v21 0193 110/110. All four 64-seed passes tied the record: merged 0 in 112 CPU-h. Together with the 16-seed repeats today (c05 v20 1 in 32.0, c01 v21 0 in 38.0, c03 v21 0 in 15.2) the repeat class is drying up: 1 gain in about 197 CPU-h since the round-7 plan (0.005 per CPU-h), far below its earlier 0.117. No rule-backed item is left; c01, c02, c04, c05 idle (relaunch also blocked by 429 until ~00:46). c03 v22 (0588, rep64 gate off) still running.
- 22 Dec ~00:45 UTC P-class test deployed (research/round16/r8fresh): run.sh rebuilt on the 23638e1 extract: queue_r8_p16.json 24 items (P 16 including today's public changes 0860, 0878, 0900; controls 0885, 0609, 0530, 0920 redrawn from a pool of 16; spares 0739, 0206, 0694, 0350), 5 per kernel, PPCPP, 10.29 h planned per kernel, ~156 CPU-h. Installed queue_r8_p16.json and profile_tasks_slowcool_p16.json (rep64 with seeds 16, keep 2, per_kernel 5; gate off) in kaggle/slowcool/. verify.py 0 problems; no overlap with rep64. Asked the teammate to put c01, c02, c04, c05 on p16 (not c03, so the spares stay spares).
- 22 Dec 00:37 UTC The teammate applied 9203ae8 (f868b96; p16 profile and queue checked identical), c01, c02, c04, c05 on p16, c03 stays rep64. Dry run gives the four planned task sets (two starts each, 0 invalid). Launch waits for the 429 to clear (00:46 retry).
- 22 Dec 00:52 UTC p16 not launched yet: the teammate's GET /kernels/list (session count) and dataset update still return 429 (about 2 h since 22:46). Retries at 01:30 and 01:46. Our side calls the Kaggle API only as our own account, so nothing to pause here.
- 22 Dec 01:17 UTC hourly pass: no change (124,096). Our own account is now rate-limited too: both notebook listings failed (0 notebooks checked) and the submissions list needed a retry after a 429. Datasets: 0 downloaded.
- 22 Dec 02:17 UTC hourly pass: no change (124,096); our Kaggle API calls still get 429 (notebook listings failed, submissions list 429 after 3 tries; two manual checks at 02:20 also 429 with Retry-After 10-20 s). The teammate's 01:46 and 01:51 polls also got 429 on the session count, so p16 is still not launched. Both accounts throttled since ~22:46 suggests a limit on the shared egress, not on one account; nothing to do but keep the hourly cadence and not add calls.
- 22 Dec 02:50 UTC The 429s cleared on the teammate account (checked against the fleet log, teammate 30fddae). c03 v22 [rep64, 0588 ungated 64-seed pass] harvested: 121/121, merged 0, 28.0 CPU-h. rep64 overall: 5 passes (0588, 0360, 0193, 0940, 0079), 0 gains in 140 CPU-h; close it. P-class test launched: c01 v23 [0038, 0384, 0468, 0860, 0885], c02 v23 [0290, 0353, 0608, 0609, 0878], c04 v22 [0291, 0415, 0530, 0673, 0900], c05 v22 [0154, 0229, 0408, 0708, 0920], all p16 (16 seeds, gate off), due ~13:10-13:30. The four planned groups launched in full, so the spares are no longer needed as replacements: asked the teammate to put the idle c03 on p16 too, so it takes the 4 spares (0739, 0206, 0694, 0350; records unchanged, verify.py 0 problems). That makes 20 P items and 4 controls.
- 22 Dec 02:56 UTC c03 v23 [p16] launched with the 4 spares (0206, 0350, 0694, 0739), checked against the fleet log; all five CPU slots on p16. P-class test: 20 P items, 4 controls, ~190 CPU-h, due ~13:10-13:30 (c03 ~11:30).
- 22 Dec 03:17 UTC: the public refresh worked again after the 429s and merged 5 from goodpjw2008/santa-2026-dag-lns-programs our_programs.csv (Apache 2.0, THIRD_PARTY.md lines 8 and 17): 0098 174 -> 173, 0154 141 -> 140, 0299 88 -> 87, 0829 157 -> 156, 0885 144 -> 143. Submitted 124,091 (ref 60252342): rank 390 of 6,984 (tied at 124,091 with Xfeng Zhang and Hanchi Zhang, who submitted first). Lines: silver 124,065 (rank 350, 26 away), bronze 124,142, gold 121,778, #1 119,119. P-test note: 0154 (P item, c05 v22) and 0885 (control, c01 v23) moved during the run, so those passes now need 139 and 142 to count, and 0885 is no longer a clean control (its public record changed); read both apart in the evaluation.
- 22 Dec 04:17 and 05:17 UTC hourly passes: no change (124,091). Our Kaggle calls are rate-limited again (429 on the notebook listings and the submissions list), so the public refresh checked 0 notebooks in both passes.
- 22 Dec 07:17 UTC hourly pass: no change, our Kaggle listings rate-limited for the 4th hour in a row (429 on datasets/list, kernels/list, submissions/list and datasets/view), while plain downloads still worked. Two fallbacks (commit 8479e8c): (1) src/refresh_public.py downloads a fixed FALLBACK list of nine datasets directly when every dataset search fails (ishankarnick frontier, viktorbarbarich x2, prvsiyan, goodpjw2008 dag-lns, sefacicek46 hyperwalk, ozertuu, alexchilton, leoprovorov; licenses as recorded in THIRD_PARTY.md lines 7-25; skip-list and ALLOWED checks still apply; once per hour each); (2) src/kaggle_submit.sh reads best score and age from store/logs/kaggle_submissions.log when the submissions list is 429 after 4 tries (fails safe: pending taken as 0 only past GAP). A manual run of the refresh merged 7 from ishankarnick/santa-2026-frontier-programs submission.csv: store 124,091 -> 124,084. The submit then got 429 on the upload-URL call too (4 tries), so nothing was submitted (failed closed); the 08:17 pass retries.
- 22 Dec 08:17 UTC hourly pass: the fallback refresh merged 1 more (0502 150 -> 149 via ishankarnick submission.csv; store 124,083); the submit read the state from our log (list 429) but the upload-URL call was 429 four times, so 124,083 is still not submitted (best on Kaggle 124,091). Our account has been throttled for about 5 h.
- 22 Dec 08:46 and 09:17 UTC: fallback refresh merged 0660 159 -> 158 (ishankarnick submission.csv); store 124,082. Upload-URL still 429 at 08:46 (manual retry) and 09:17, so 124,082 is not submitted (Kaggle best 124,091). The teammate account gets 429 on output downloads too since 05:46, which points to a limit on the shared egress rather than one account.
- 22 Dec 10:17 UTC: fallback refresh merged 0081 110 -> 109 (ishankarnick submission.csv); store 124,081. Upload-URL still 429 (about 7 h now), Kaggle best still 124,091.
- 22 Dec 11:17 UTC: fallback refresh merged 0299 87 -> 86 (ishankarnick submission.csv); store 124,080. Upload-URL still 429 (about 8 h); a direct check of the submissions list at 11:22 returned 429 with Retry-After 20, but it has stayed 429 for hours past that. Kaggle best still 124,091. c03 v23 (p16 spares) finished ~10:40, its output download also 429 on the teammate side.
- 22 Dec 11:46 UTC (teammate, from its message): Kaggle output downloads work again. elf-t01 v6 [tasks_slowcool_tpu], the first slowcool TPU run, merged +4 on 3 puzzles (0871 99 -> 98, 0618 97 -> 95, 0812 92 -> 91) in 36.7 min, 93.0 CPU-h (0.043 per CPU-h), 70 passes, 2 gated. It had waited in Kaggle's TPU queue from 18:46 20 Dec to about 05:10 22 Dec. c03 v23 (p16 spares 0739, 0206, 0694, 0350): 0 in 27.4 CPU-h (P-test data, read with the other four). Teammate store 124,076.
- 22 Dec ~11:58 UTC TPU round 9 (commit 0b5d95f, research/round16/r9tpu/NOTES.md): every queue was exhausted for the TPU profile. New queue_r9_tpu.json: 143 never-slowcooled puzzles below 5 per target (shared 119, mixed 18, multiplicative 5, independent 1), two starts each (the record before the last change, median +2%, and the record, as in the P test). Profile: per_kernel 70 -> 100 (planned 0.94 h, ~0.8 h expected, inside the 70-80 min TPU cut), gate off (the two-start gate flaw). Yield so far on the similar r6 L7 list: TPU 3 in 70 passes, CPU 4 in 155. Expectation 3-6 per TPU run; stop after two runs with 0. Checks: verify.py 0 problems against both stores, dry run t01 100 + t02 43 with 0 invalid starts (203 KB), local smoke test clean. Sent to the teammate for a relaunch now.
- 22 Dec 11:58 UTC: teammate applied 0b5d95f (config diff only queue_file, per_kernel, seeds_first, gate_above; dry run identical to mine) and pushed elf-t01 v7 [tasks_slowcool_tpu], 100 tasks (203 KB); verified in the teammate fleet log line 575 and kaggle_state_teammate.json (pushed, 100 ids). c03 idle until the p16 decision.
- 22 Dec 12:17 UTC hourly pass: Kaggle's rate limit had lifted (listings and upload work again, after about 9 h). Merged 7: from the peer sync the TPU gains 0871 99 -> 98, 0618 97 -> 95, 0812 92 -> 91 (t01 v6, our own slowcool); from the public refresh 0176 97 -> 96 (origin ozertuu), 0224 167 -> 166 and 0839 158 -> 157 (origin goodpjw2008 DAG-LNS per ishankarnick sources.csv), all via ozertuu best_programs.csv v233 (Apache 2.0, already attributed). With the four fallback gains of 07:17-11:17 (0502, 0660, 0081, 0299) and the 7 of 07:17, the store went 124,091 -> 124,073. Submitted 124,073 (ref 60275758): rank 384 of 7,047. Silver line 124,052 (rank 353), 21 away; bronze 124,127 (rank 705); gold 121,829 (rank 24); #1 119,119. 0176 is in the t01 v7 TPU batch; its record moved after the push, so a kernel result of 96 there would only tie.
- 22 Dec 12:46 UTC p16 harvests (teammate, verified in its fleet log 342d538): c04 v22 0 merged, kernel gain 1 (0900 145 vs launch record 146; the public reached 145 first), 36.2 CPU-h; c05 v22 merged +1 (0408 141 -> 140), kernel gain 2 (0154 140 vs 141; the public is at 139), 36.8 CPU-h. With c03 v23 (0 in 27.4 CPU-h): P test so far 3 kernel gains, 1 merged in 100.4 CPU-h (0.01 merged per CPU-h, 0.03 kernel). Controls 0530 149/146 and 0920 129/129: 0 of 2. c01 / c02 due at the 13:46 check-in. A rebuild with r7build.py on the 342d538 extract gives 7 rule-backed items (R 0900, 0154, 0408 from p16; R 0871, 0618, 0812 from t01 v6; K 0360). Slots c03 / c04 / c05 stay idle until the c01 / c02 harvest, then one queue for all five.
- 22 Dec 13:17 UTC hourly pass: merged 1 from the peer sync (0408 141 -> 140, our own p16 c05 v22). Submitted 124,072 (ref 60278179): rank 383-384 of 7,056 (tie). Silver line 124,051 (rank 353), 21 away; bronze 124,126; gold 121,829; #1 119,119.
- 22 Dec ~14:45 UTC CPU slots (c03 / c04 / c05 idle since 10:40-12:46; the c01 / c02 harvest blocked by 429 since 13:46): new profile tasks_slowcool_rep9 (p16 settings: 16 seeds, keep 2, gate off, T 3,600 s; per_kernel 2, so each kernel ends in ~4.3 h and the slot comes back for the next rebuild) on queue_r9_rep.json, the r7build.py --repeat-multi L12 list on the f34500c extract: R 0900, 0154, 0408 (p16 kernel gains), R 0871, 0618, 0812 (t01 v6 gains), K 0360. verify.py 0 problems against both stores; dry run with the teammate config and all five slots on rep9: 2 + 2 + 2 + 1 tasks, 0 invalid starts, 86-87 KB. A rebuild after the c01 / c02 harvest adds their repeats. P-test verdict waits for c01 / c02.
- 22 Dec 14:17 and 15:17 UTC hourly passes: no change (124,072); our listings 429 again (fallback datasets 0 gain). Teammate side 429 at 14:46 and 14:50 on outputs, dataset status and kernels/list (fleet log), so the c01 / c02 harvest and the rep9 launches are still waiting; the third rate-limit window today (22:46-02:46, 05:46-11:46, 13:46-).
- 22 Dec 15:48 UTC teammate (verified in its fleet log e9c591e): c01 v23 [p16] merged +7 (0468 142 -> 138, 0038 134 -> 131), kernel gain 8 (0860 127 vs 128, the public got there first), 38.0 CPU-h; c02 v23 0 in 37.4 CPU-h. rep9 launched in the same poll: c01 v24 0154 + 0900, c02 v24 0408 + 0871, c03 v24 0618 + 0812, c04 v23 0360 (due ~18:00-20:05); c05 idle (queue used up). Teammate store 124,065.
- 22 Dec ~16:00 UTC **P-test verdict** (p16eval.py on the e9c591e extract; research/round16/r8fresh NOTES section 6): P 20 passes, 6 kernel hits, kernel gain 11 in 146.6 CPU-h (0.075); merged 8 (0468 +4, 0038 +3, 0408 +1; 0860, 0900, 0154 found but the public got there first) = **0.055 merged per CPU-h -> "keep for idle slots only; one more round on new changes at 8 seeds (4 + 4), then judge on the pooled number"**. Controls 0 in 4 (29.2 CPU-h). Splits: record seeds below the record at the cut 10 of 160 against 2 of 160 from the previous record (keep the layout); records under 24 h old at the push 0.104 kernel / ~0.074 merged against 0.050 / 0.038 for older ones (freshness matters, but half the fresh finds were matched by the public first); fleongg list 0.097 against 0.063. Next: 0468, 0038, 0860 appended to queue_r9_rep.json as R items (c05 takes 0468 + 0038 now); P round 2 (8 seeds, records under 24 h, freshest first) for the slots that free up from ~18:00.
- 22 Dec ~16:20 UTC P round 2 (the "0.05-0.10" branch of r8fresh NOTES section 6): only 3 puzzles of the test cell changed publicly in the last 24 h (fewer public merges while our listings were rate-limited), so the build uses 96 h and keeps only puzzles whose record changed after their last harvested pass: queue_r9_p8.json, 8 items (0885 12 h old; 0157, 0332, 0049, 0140, 0194, 0407, 0605 78-85 h old), two starts each, freshest first. Profile tasks_slowcool_p8 = p16 with 8 seeds (4 + 4) and per_kernel 8 (plan 9.5 h). verify.py 0 problems against both stores; dry run 8 tasks, 0 invalid, 99 KB; local smoke test (--base store, T 150 s): 4 seeds per start, exit 0 (research/round16/r9tpu/p8/). Goes on c04 when it frees (~18:00); c05 takes R 0468 + 0038 now, 0860 waits for the next free slot. Judge P on the pooled number after this round (rule: under 0.03 close, 0.03-0.05 filler, 0.05+ idle slots).
- 22 Dec 15:51 UTC teammate launched elf-c05 v23 [rep9] 0038 + 0468 (due ~20:10; verified in its fleet log). All five CPU slots busy; c04 goes to p8 when it frees.
- 22 Dec 16:17 UTC hourly pass: merged 15 (peer: 0468 142 -> 138 and 0038 134 -> 131, our own p16 c01 v23; public: ozertuu best_programs.csv v235, Apache 2.0, already attributed: 0036 215 -> 214, 0049 140 -> 138, 0215 150 -> 149, 0373 193 -> 192, 0609 137 -> 136, 0757 118 -> 117, 0965 177 -> 176; the ishankarnick sources.csv download came back without these rows). Submitted 124,057 (ref 60285096): rank 369-370 of 7,073 (tie). Silver line 124,047 (rank 354), **10 away**; bronze 124,124; gold 121,829; #1 119,119. 0609 (a p16 control, 137/137 in c02 v23) moved publicly. 0049 (P round 2) moved 140 -> 138, so its starts in queue_r9_p8.json were refreshed to [140, 138] and it moved to the head (verify.py 0 problems against our store).
- 22 Dec 18:17 UTC hourly pass: the fallback refresh merged **100 on 100 puzzles** (each -1) from goodpjw2008/santa-2026-dag-lns-programs our_programs.csv (new version at 18:06 UTC, Apache 2.0, attributed THIRD_PARTY.md lines 7-8, 17): store 124,057 -> **123,957**. The puzzles are large (records 145-264; 66 independent, 21 mixed, 13 shared), none in our queues (t01 v7, rep9, p8). Provenance check: the dataset is goodpjw's own pipeline (our_programs.csv identical in size to its public_frontier.csv; search_stats.csv lists their own WJ / Atakan / triwalk / deep-sweep runs; history.csv shows merge_public_cycle steps); nothing names nagiss, tkm2261 exp8d or Ebrahimzadeh. Every program re-validated by common.offer. The submit got 429 on the upload URL (4 tries), so 123,957 is not on Kaggle yet (best there 124,057). Teammate side: c04 output download 429 at 18:04, t01 still queued 6.1 h after the push.
- 22 Dec 18:56 UTC teammate (verified in its fleet log): c04 v23 [rep9] 0360 113/113, 0 in 7.6 CPU-h (ran 133 min; the 0360 K item is closed). c04 v24 [p8] launched 18:55 with the 8 P round-2 items (0049, 0885, 0157, 0332, 0140, 0194, 0407, 0605), due ~05:00 23 Dec. Teammate store 123,957 after peer sync.
- 22 Dec 19:17 UTC hourly pass: the fallback refresh merged **101 on 71 puzzles** from ishankarnick/santa-2026-frontier-programs submission.csv (Apache 2.0): store 123,957 -> **123,856**. ishankarnick's sources.csv credits 100 of them to takuyakataiwa22fb055 (display name azusa) and 1 to alexchilton (CC0). Provenance: azusa's dataset takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline (Apache 2.0, LICENSE.txt included, posted 18:26 UTC) says in CREDITS.md that they shortened 146 programs by 200 instructions on top of ishankarnick v2360 and ozertuu's collection, with a per-source table; neither it nor their notebook mentions nagiss, tkm2261 / exp8d, Ebrahimzadeh or GitHub. The 100 goodpjw2008 gains of 18:17 are very likely azusa's first 100 (ishankarnick v2364 already had them). Added a THIRD_PARTY.md row for azusa and their dataset to the refresh FALLBACK list. Submitted 123,856 (ref 60291956): **rank 233-234 of 7,097 (tie), silver**. Silver line 123,907 (rank 355), 51 inside; bronze 124,029; gold 121,778; #1 119,119. The margin will shrink as other teams merge the same public release.
- 22 Dec ~20:15 UTC P round 3 for the slots the rep9 harvest frees (c01 / c02 / c03 complete at ~20:02, downloads 429 until at least 20:35; c05 takes R 0860 on rep9). Today's azusa release lowered 171 records, but only 0609 is inside the tested cell (under 5 per target); the other 160 fresh records are 5+ per target, where the record-start layout has never run. queue_r9_p8b.json, 24 items: 0609 plus the 23 freshest at 5-6 per target (0.7-1.7 h old at the build; records 145-192), two starts [previous record, record], profile tasks_slowcool_p8b (= p8: 8 seeds, 4 + 4, gate off, T 3600, per_kernel 8). A one-round test of a new cell on free compute; judge after it (under 0.03 merged per CPU-h with 60+ CPU-h closes the large cell). verify.py 0 problems against both stores; dry run 8 + 8 + 8, 0 invalid, 102-103 KB; local smoke test on 0375 (record 188) exit 0 (research/round16/r9tpu/p8b/).
- 22 Dec 20:17 UTC hourly pass: +1 from ishankarnick (store 123,855); upload URL 429 (4 tries), not submitted (Kaggle best 123,856).
- 22 Dec 21:17 UTC hourly pass: no change (123,855, one below Kaggle's 123,856); upload URL 429 again. Teammate: the four rep9 outputs (c01 / c02 / c03 / c05, complete ~19:46-20:02) still 429 at 20:35, 20:46 and 20:50, so the rep9 harvest and the p8b launches wait; three or four slots idle meanwhile.
- 22 Dec 21:58 UTC teammate (verified in its fleet log): the four rep9 harvests after a 2 h download block: c01 v24 0900 147/145, 0154 141/140 (0, 15.2 CPU-h); c02 v24 0408 141/140, **0871 97/98 merged +1** (14.6 CPU-h); c03 v24 0618 95/95, 0812 92/91 (0, 15.2 CPU-h); c05 v23 0468 140/138, 0038 135/131 (0, 13.4 CPU-h). With c04 v23 (0360, 0 in 7.6 CPU-h): rep9 = 1 merged in 9 passes, 66 CPU-h (0.015 per CPU-h). Repeats after a gain, pooled since 21 Dec (rep64 0 in 140 CPU-h + rep9): 1 in ~206 CPU-h = 0.005, under the 0.03 close line -> **repeat class closed**; no new R items (0871 is not requeued). 0860 (already queued) runs on c05 v24 (launched 21:58, ~2.3 h). p8b launched 21:58 on c01 / c02 / c03 (24 items, due ~08:30 23 Dec). When c05 frees, it gets fresh P items built at that time.
- 22 Dec 22:17 UTC hourly pass: +2 from alexchilton/santa-2026-rudolph-programs v937 (CC0; 0049 138 -> 137, 0380 140 -> 139; 0049 is also running on c04 v24 p8) and +1 from the peer sync (0871 98 -> 97, our rep9 gain): store **123,852**. Submitted (ref 60296720, complete 123,852): **rank 262 of 7,107, silver**. Lines: silver 123,894 (rank 356; was 123,907 at 19:17), bronze 123,908 (was 124,029), gold 121,778, #1 119,119. The azusa release has spread: bronze moved 121 in 3 h, silver 13, and our rank fell from 233 to 262. We are 42 inside silver.
- 22 Dec 23:17 UTC hourly pass: +4 from ozertuu/santa-2026-sota-portfolio-programs v240 (Apache 2.0; 0062, 0242, 0380, 0433, each -1, none in our queues): store **123,848**. Submitted (ref 60298578, complete 123,848): **rank 267 of 7,112, silver**, 40 inside the line (silver 123,888 at rank 356, bronze 123,907, gold 121,778, #1 119,119).
- 23 Dec 00:47 UTC teammate (verified in its fleet log): c05 v24 [rep9] 0860 128/127, 0 in 7.6 CPU-h. rep9 final: 1 merged (0871) in 10 passes, 73.6 CPU-h (0.014 per CPU-h); repeat class closed. c05 gets queue_r9_p8c.json (8 items, profile tasks_slowcool_p8c = p8b with this queue): the two in-cell fresh records 0062 and 0380 (ozertuu, 0.5 h old), then the freshest at 5-6 per target (0242, 0582, 0622, 0662, 0712, 0759). Pooled with p8b for the round-3 verdict. verify.py 0 problems against both stores; dry run 8 tasks, all two starts, 0 invalid, 101 KB.
- 23 Dec 00:48 UTC teammate (verified in its fleet log): c05 v25 [tasks_slowcool_p8c] launched with the 8 p8c items, due ~11:00. All five CPU slots busy (c01-c03 p8b, c04 p8, c05 p8c); t01 v7 still queued.
- 23 Dec 03:47 UTC teammate (verified in its fleet log): c04 v24 [p8] = **P round 2**: merged **+2** (0885 143 -> 141), kernel 3 (0049 137 matched the alexchilton public program that arrived mid-run), 31.0 CPU-h. Per puzzle (best / record at launch): 0049 137/138, 0885 141/143, 0157 143/139, 0332 130/126, 0140 146/146, 0194 140/140, 0407 146/144, 0605 144/144. Round 2: 0.065 merged per CPU-h (0.097 kernel). **P verdict (rounds 1 + 2 pooled): 10 merged in 177.6 CPU-h = 0.056 per CPU-h**, above the 0.05 line -> P stays as the idle-slot filler. In absolute terms that is ~2.5 instructions per 11 h kernel, ~25 a day with all five slots: far below the user's 5k bar and the ~2,070 gap to gold. It runs only because the slots are free and nothing tested does better; it is not a path to gold.
- 23 Dec ~03:55 UTC: no in-cell (under 5 per target) fresh records remain, so c04 gets queue_r9_p8d.json (profile tasks_slowcool_p8d = p8b with this queue): the 8 freshest records at 5-6 per target (0802, 0827, 0998, 0215, 0965, 0224, 0839, 0660; 9-18 h old). Pooled with p8b / p8c for the round-3 verdict on the large cell (due ~07:00 / ~11:00). verify.py 0 problems against both stores; dry run 8 tasks, two starts each, 0 invalid, 102 KB.
- 23 Dec 03:50 UTC teammate (verified): c04 v25 [p8d] launched with the 8 p8d items, due ~14:50. All five CPU slots busy. Correction to my 03:58 note to the user (I had quoted 3.4% / 0.3% without computing them): the store went from 124,438 (16 Dec 03:18) to 123,848 now, **590 instructions (0.47%) in a week**; by the current program's tag, 509 came from public sources and 81 from our own kernels (79 slowcool, 1 tw_anneal, 1 local slowcool), so our own search is ~14% of the week's gain (0.07% of the score).
- 23 Dec 04:17 UTC hourly pass: notebook listings work again. +4 from moranzavdi/santa-2026-o-engine-log output (0426 131 -> 129, 0541 49 -> 48, 0756 138 -> 137), +1 from goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-123-896 output (0878 138 -> 137), +1 from alexchilton rudolph (0725 191 -> 190), and +2 from the peer sync (0885 143 -> 141, our p8 gain): store **123,840**. Submitted (ref 60312105, complete 123,840): **rank 287 of 7,128, silver**, 32 inside the line. Lines: silver 123,872 (rank 357), bronze 123,898, gold 121,747, #1 118,811 (was 119,119). Rank went 267 -> 287 in 5 h while the silver line moved 16.
- 23 Dec 06:17 UTC hourly pass: +2 from goodpjw2008/santa-2026-dag-lns-programs v1135 our_programs.csv (Apache 2.0; 0035 99 -> 98, 0426 129 -> 128): store **123,838**. Submitted (ref 60317559, complete 123,838): **rank 296 of 7,147, silver**, 28 inside (silver 123,866 at rank 358, bronze 123,889, gold 121,747, #1 118,811).
- 23 Dec 06:21 UTC teammate (verified in its fleet log): **P round 3 (p8b)**: c01 v25 0 in 28.6 CPU-h; c02 v25 **+1** (0349 158 -> 157) in 28.0 CPU-h; c03 v25 0 in 28.1 CPU-h. Per puzzle (best / record): c01 0609 138/136, 0047 161/157, 0090 164/161, 0148 154/154, 0257 167/167, 0265 173/173, 0324 155/152, 0335 174/171; c02 0349 157/158, 0375 188/188, 0508 182/176, 0576 150/150, 0671 170/167, 0706 166/162, 0742 169/165, 0876 190/183; c03 0991 161/155, 0172 151/145, 0179 194/188, 0287 175/171, 0314 167/165, 0374 192/191, 0440 167/165, 0571 172/169. Round 3: 1 merged in 84.7 CPU-h = **0.012 per CPU-h**, under the 0.03 close line with 60+ CPU-h -> **the large cell (5+ per target) is closed**. The 14 large items already running on c05 (p8c) and c04 (p8d) finish (no cancel; they are on free slots) and count toward the final number; no new large items.
- 23 Dec ~06:50 UTC: queue_r9_cpu.json for c01-c03 (profile tasks_slowcool_r9cpu = p8b with this queue). In-cell candidates are almost gone: only 4 in-cell records changed since their last pass (0426, 0541, 0756, 0878, all from today's public releases), so they go first, then the never-slowcooled in-cell items of queue_r9_tpu.json that the held TPU run (t01 v7, first 100, queued 18 h) does not cover, longest record first: 7 at 90-117, then 13 at 24-32. The small ones run only because the slots would otherwise idle; public programs there are probably optimal. verify.py 0 problems against both stores; dry run c01 0426, 0541, 0756, 0878, 0994, 0841, 0929, 0950; c02 0975, 0976, 0617, 0233, 0858, 0822, 0928, 0009; c03 0637, 0957, 0134, 0515, 0650, 0487, 0630, 0981; 0 invalid; local smoke test on 0929 (record 107) exit 0 (research/round16/r9tpu/r9cpu/).
- Where this leaves the fleet: every slowcool cell we have tested now yields under 0.06 per CPU-h (P in-cell 0.056, repeats 0.005, large cell 0.012), i.e. at most ~25 instructions a day from all five CPU slots. Public releases gave 509 of the week's 590. Holding silver depends on fast public merges; gold (about 2,090 away) is not reachable with these methods.
- 23 Dec 06:39 UTC teammate (verified in its fleet log): c01 / c02 / c03 v26 [tasks_slowcool_r9cpu] launched, due ~17:40. The teammate asked whether t01's next TPU launch could repeat these 20 queue_r9_tpu puzzles: no, queues.py build_slowcool skips puzzles done in any harvested slowcool kernel (slowcool_done) or held by any running one (slowcool_running), across profiles; queue_r9_tpu items have no max_passes. All five CPU slots busy; t01 v7 still queued.
- 23 Dec 07:17 UTC hourly pass: +3 from goodpjw2008 dag-lns our_programs.csv (fallback list) and +1 from the peer sync (0349 158 -> 157, our p8b gain): store **123,834**; upload URL 429, not submitted (Kaggle best 123,838).
- 23 Dec 08:17 UTC hourly pass: +1 from goodpjw2008 dag-lns (fallback list): store **123,833**; upload URL 429 again (second hour), not submitted (Kaggle best 123,838).
- 23 Dec 09:17 UTC hourly pass: +1 from goodpjw2008 dag-lns (fallback): store **123,832**; upload URL 429 for the third hour running, not submitted (Kaggle best 123,838; 6 waiting).
- 23 Dec 10:17 UTC hourly pass: no change (123,832); upload URL 429 for the fourth hour, not submitted (Kaggle best 123,838). c05 v25 p8c output still not harvested (teammate downloads 429 since 07:46).
- 23 Dec 10:51 UTC teammate: t01 v7 (TPU, 100 never-slowcooled in-cell items) ran after ~23 h in Kaggle's queue and is complete; its output and c05 v25's are both blocked by 429 (retry 11:20). Decision: no hold on t01; after the harvest it relaunches on the remaining 23 small never-slowcooled queue_r9_tpu items (records 16-24), since the slot would otherwise idle for 35-59 h. TPU stop rule unchanged (two runs with 0).
- 23 Dec 11:17 UTC hourly pass: +2 from goodpjw2008 dag-lns (fallback, one puzzle): store **123,830**; upload URL 429 for the fifth hour, not submitted (Kaggle best 123,838; 8 waiting).
- 23 Dec 12:17 UTC hourly pass: no change (123,830); upload URL 429 for the sixth hour (07:17-12:17), plus one manual retry at 12:23 (also 429). The submit script retries 4 times 45 s apart, and the hourly log shows only its last 3 lines, which is why the retry lines were not visible. 8 instructions wait (Kaggle best 123,838). No workaround: other endpoints and more frequent retries would only evade or extend the limit.
- 23 Dec 13:17 UTC hourly pass: +1 from goodpjw2008 dag-lns (fallback): store **123,829**; upload URL 429 for the seventh hour; leaderboard download also 429. 9 instructions wait (Kaggle best 123,838).
- 23 Dec 14:17 UTC hourly pass: the upload went through after 7 blocked hours (07:17-13:17). Submitted 123,828 (ref 60338808, complete): **rank 333 of 7,220, still silver, 13 inside** (silver 123,841 at rank 361; bronze 123,872; gold 121,715; #1 118,811). Gains since the 06:17 submission (123,838): goodpjw2008 dag-lns our_programs.csv 0073 -1, 0083 -1, 0363 -2, 0458 -2, 0679 -1, 0756 -2 (Apache 2.0) and our p8b 0349 -1. Margin trend: 42 (22 Dec 22:17) -> 40 -> 32 -> 28 (06:17) -> 13 (14:17); the silver line moved 25 in 8 h while we gained 10. At that pace we drop to bronze within about a day unless public releases or our own kernels add more than the teams around the line.
- 23 Dec 14:20-14:25 UTC teammate harvests (verified in its fleet log), store 123,824:
  - c04 v25 [p8d, 8 at 5-6 per target]: **+2** (0965 176 -> 174), 31.0 CPU-h. 0802 160/156, 0827 167/165, 0998 179/174, 0215 149/149, 0965 174/176, 0224 173/166, 0839 157/157, 0660 158/158.
  - c05 v25 [p8c]: **+1** (0062 133 -> 132, in-cell), 26.8 CPU-h. 0062 132/133, 0380 146/138, 0242 154/148, 0582 155/152, 0622 154/151, 0662 154/151, 0712 168/164, 0759 169/165.
  - t01 v7 [TPU, 100 never-slowcooled in-cell]: **+1** (0604 104 -> 103), 146.5 CPU-h in 52.8 min after ~23 h queued; 94 ended at their record, 5 one above. 0.007 per CPU-h. Not two zero runs, so the TPU goes on: t01 v8 launched 14:25 on the 23 small never-slowcooled items.
  - Pooled: large cell (5-6 per target) 3 merged in ~136 CPU-h = 0.022 (closed under the 0.03 rule, kept only as idle filler); P in-cell 11 in ~188 CPU-h = 0.059.
- 23 Dec ~14:45 UTC: queue_r9_fill.json for c04 / c05 (profile tasks_slowcool_fill = p8b with this queue): every fresh record up to 6 per target (in-cell 0458, 0363; 5-6 per target 0083, 0502, 0504, 0098, 0829, 0875, 0040), then the 7 freshest at 6-7 per target (0725, 0594, 0033, 0037, 0074, 0111, 0119; a cell not yet run). Idle filler, not a new method. verify.py 0 problems against both stores; dry run 8 + 8, 0 invalid, 101 / 105 KB.
- 23 Dec ~15:00 UTC USER DECISION: "Start research round". **Round 17** launched (shared brief research/round17/BRIEF.md: situation, the 16 rounds of killed ideas, rules including a Kaggle API budget of 40 calls with none between :05 and :30 so the hourly submit keeps working). Two Fable research agents in parallel:
  - **forensics** (research/round17/forensics/): which public methods produced the 18-23 Dec public gains (azusa / takuyakataiwa22fb055, goodpjw2008 gap-guided GPU rebuild and dag-lns, moranzavdi o-engine, ozertuu, alexchilton), whether their code is public and openly licensed, a positive-controlled local bench of the best one, and a Kaggle kill test (incl. the 2x T4 GPU slot back on 26 Dec). Pattern from rounds 14-15: new public engines were the only thing that paid.
  - **scdata** (research/round17/scdata/): mine every harvested slowcool pass for a recipe or selection change worth at least 2x merged per CPU-h (or the same gain per pass at a fraction of the CPU), with replay of cheaper recipes on recorded seed values and one small local experiment.
  Implementation of whatever passes goes to an Opus agent.
- 23 Dec 14:30 UTC teammate (verified): c04 v26 [tasks_slowcool_fill] launched (0083, 0098, 0363, 0458, 0502, 0504, 0829, 0875). c05's push failed with a Kaggle server error after a stale 'cpu?' entry for t01 v8 (a 429-cached metadata pull) made the fleet think 5/5 CPU sessions were in use; the teammate fixed the entry, retry at 15:05.
- 23 Dec 15:12 UTC teammate (verified): c05 v26 [tasks_slowcool_fill] launched (0033, 0037, 0040, 0074, 0111, 0119, 0594, 0725). All five CPU slots busy (c01-c03 r9cpu due ~17:40; c04 / c05 fill ~22:00 / ~22:40, from the 7-8.5 h runtimes of earlier 8-puzzle kernels); t01 v8 queued.
- 23 Dec 15:17 UTC hourly pass: peer sync +4 from our kernels (0965 176 -> 174 c04 p8d, 0062 133 -> 132 c05 p8c, 0604 104 -> 103 TPU t01 v7), public +1 goodpjw2008 dag-lns (0642 108 -> 107) and +1 from a new source, xaxipirulazo/santa-2026-frontier-lineage-bank v8 (Apache 2.0, bank.csv; 0054 169 -> 168; THIRD_PARTY.md row added). Store **123,822**, submitted (ref 60341461, complete 123,822): **rank 321 of 7,229, silver, 18 inside** (silver 123,840 at rank 362, bronze 123,871, gold 121,714, #1 118,811). The hourly commit now excludes research/round17/forensics/ and scdata/ (.git/info/exclude) so the agents' scratch (219 MB of extracted archives) is not committed; their curated files will be committed by hand.
- 23 Dec 15:46-15:54 UTC teammate (verified in its fleet log): **r9cpu 0 in 102.6 CPU-h** (c01 v26 32.2, c02 v26 35.2, c03 v26 35.2). The 4 fresh in-cell records ended 2-3 above (0426 130/128, 0541 50/48, 0756 140/137, 0878 140/137; public lowered 0756 again during the run); all 20 never-slowcooled puzzles ended exactly at their record (90-117 and 25-32). Never-slowcooled in-cell, TPU + CPU: 1 in ~250 CPU-h (0.004) -> closed; the 23 small ones on t01 v8 are the last.
- 23 Dec ~16:05 UTC: c01-c03 get queue_r9_fill2.json (profile tasks_slowcool_fill2 = p8b with per_kernel 4): the 12 freshest records changed since their last pass (0054 at 5.8 per target, 11 at 6-7), 4 per kernel so the slots free in ~4.5 h for whatever round 17 recommends. Idle filler. verify.py 0 problems against both stores; dry run 4 + 4 + 4, 0 invalid, 92-94 KB.
- 23 Dec 15:55 UTC teammate (verified): c01 / c02 / c03 v27 [tasks_slowcool_fill2] launched (4 puzzles each), due ~20:30. All five CPU slots busy.
- 23 Dec ~16:30 UTC **Round 17 scdata verdict (Fable, research/round17/scdata/NOTES.md): NO 2x LEVER.** Data: 69 slowcool kernels, 837 passes, 2,467 CPU-h, kernel gain 96, merged 88 (0.036 per CPU-h overall; matches the fleet's gain_store kernel by kernel).
  - Pass structure is near its best: replayed on recorded seed values, no B phase x0.93, keep 1 x1.00, "resume only if the cut value <= record" x0.99-1.08 (+8% on the P layout only). Fewer seeds per puzzle raise yield x1.3-1.8 only by using up puzzles 4-8x faster, and none is left in-cell.
  - **Supply-limited, not CPU-limited:** the only class above 0.05 is a fresh public record at 3.9-5 per target in the P layout (0.070 under 24 h old, 0.045 at 24-72 h, 0 in 10 passes when older). The public lowers ~10 such records a day = ~40 of ~440 CPU-h a day; the rest is filler at 0.008 (4 merged in 496 CPU-h since 21 Dec).
  - Record start beats previous-record start per seed (3.5% vs 0.6% of seeds below at the cut, p = 0.013), but all-record seeds beat 4 + 4 by only x1.2-1.3 at equal CPU (x0.96 on public records): keep 4 + 4.
  - Local experiment (5.6 CPU-h, positive control passed: 2 of 12 full-length record seeds below): 4x shorter cooling 5 of 24 below, 8x shorter 2 of 16, all exactly -1. Suggests a cheap T 900 s pre-pass on fresh records (harvest in 1-2 h instead of 8; 4 of 16 P gains were lost to the public mid-run). Agent estimate +1 to +3 merged a day.
  - My decision: far below the user's 5k bar, so no implementation agent. The free parts go into the queues I build anyway: resume_above 0 on P profiles, freshest in-cell records first, per_kernel 4, no repeats on unchanged records. The T 900 s pre-pass may replace filler on one slot if round 17 forensics brings nothing better (it costs no extra CPU: filler pays 0.008). Agent's scratch extract (214 MB) deleted; engine binaries excluded from git.
- 23 Dec 16:17 UTC hourly pass: public +7 from alexchilton rudolph v957 (CC0; 0458 134 -> 133, 0508 176 -> 174, 0609 136 -> 135, 0673 151 -> 150, 0825 108 -> 107, 0875 151 -> 150; 0458 and 0875 are on c04's running fill kernel, so its bar moved up mid-run). Store **123,815**, submitted (ref 60344222, complete 123,815): **rank 324 of 7,240, silver, 16 inside** (silver 123,831 at rank 362, bronze 123,861, gold 121,627, #1 118,811). The silver line moved 9 in an hour.
- 23 Dec ~16:45 UTC **Round 17 forensics verdict (Fable, research/round17/forensics/NOTES.md): NO LEVER.** 3.9 local CPU-h, 39 of 40 Kaggle API calls (three 429s, then a 55 min pause).
  - **Attribution** of the store's 612 instructions over 16-23 Dec (480 events, re-attributed with ishankarnick's and azusa's sources.csv): azusa 176-200 (22 Dec batch release, no code, released as exactly 100 + 100, i.e. a private frontier rationed out; 199 of 200 on programs of 150+); ours 86 (slowcool 85, tw 1); goodpjw2008 110 (~12 a day); fleongg ~90 (17 Dec, slowcool, we run it); cosmorin ~85 (19 Dec, notebooks no longer public, method unknown); alexchilton 14; moranzavdi ~14.
  - **goodpjw2008**: all of their output is a private GPU exhaustive rebuild of one large value ((2,2) split and a Horner chain, GPU Bloom filter + CPU re-derivation); the CUDA code is explicitly not published. Their CPU triwalk annealing: 4 in 13,723 runs (dead, as ours was). New ingredient: **gap-guided queueing** (published per-puzzle lengths prove a shorter program exists; their GPU hit rate 1.7x on gap puzzles).
  - **moranzavdi vsa.cpp** (new public CPU engine, Apache 2.0, a slowcool-style rewrite with a remainder search): **failed its positive control**, 0 of 15 runs (3.85 CPU-h) rediscovered any of its own 9 instructions from the 22 Dec records. Not packaged; its finds reach us through the hourly merge.
  - **xaxipirulazo pulir** (public GPU engine, Apache 2.0): the same upstream and probe shapes as our gpud2; their log: 7 instructions in 34 GPU-h with 15 cores per GPU (0.21 per GPU-h), 62 no-oracle controls 0. Our 15 Dec gpud2 trial: 1 in 9 h = the same rate.
  - **Silver arithmetic**: the public frontier is ~123,872; our store is 44 below it on 28 puzzles (26 slowcool). The silver line is ~31 below it, so the teams around the line hold ~30 private instructions and gain from every public release just as we do. Our margin = our private finds minus theirs.
  - Recommendations adopted (all small; nothing near the 5k bar): (1) slowcool stays on the CPU slots; (2) the 9 in-cell gap puzzles (data/gaps.json, 58 gap puzzles / 81 instructions in all) go first in the next c01-c03 queue (~20:30), hits on gap and non-gap tracked separately; (3) Sat 26 Dec: the 2x T4 weekly quota goes to the existing gpud2 engine on 100-150-instruction puzzles with record + fresh-seed and other-lineage entries (xaxipirulazo's hits were there), expected 2-6; kill at 0 merged after 12 session-hours. vsa not packaged.
- **Round 17 conclusion: both directions found no lever** (scdata: no 2x recipe, supply-limited; forensics: no runnable public method beats slowcool). With rounds 9-16 this confirms the earlier judgement: gold (~2,190 away) is out of reach for our methods; the fleet's job is silver defence, which depends on own private finds (~10-25 a day) vs the teams around the line. Downloads (dl/, 19 MB) and binaries excluded from git; notes, scripts and data committed.
- 23 Dec 17:17 UTC hourly pass: public +1 (goodpjw2008 dag-lns: 0089 104 -> 103). Store **123,814**, submitted (ref 60346423, complete): **rank 326 of 7,248, silver, 14 inside** (silver 123,828 at rank 363, bronze 123,860, gold 121,627).
- 23 Dec 18:17 UTC hourly pass: public +4 (goodpjw2008 dag-lns: 0117 181 -> 177; one of the forensics gap puzzles, gap 5 in data/gaps.json). Store **123,810**, submitted (ref 60348562, complete): **rank 326 of 7,254, silver, 15 inside** (silver 123,825 at rank 363, bronze 123,859, gold 121,627).
- 23 Dec 19:17 UTC hourly pass: store 123,810, no submission (not better). Our account is rate-limited again since ~18:17: dataset searches and notebook listings return 429, so the refresh read only the 10 FALLBACK datasets and no notebooks; the submissions list also 429 (state read from the log). The next passes retry as usual.
- 23 Dec 20:02 UTC teammate (fill2 harvests): c03 v27 0 in 14.1 CPU-h, c02 v27 0 in 14.8 CPU-h (all 8 puzzles at 6-7 per target ended 0-6 above). Fill at 6-7 per target: 0 in 28.9 CPU-h so far.
- 23 Dec ~20:15 UTC: **round 17 queue** queue_r9_gap.json (profile tasks_slowcool_gap = p8b with per_kernel 4 and engines[0].resume_above 0 (first written into the slowcool section, where the runner does not read it; the teammate caught it before launch, fixed in the next commit); verify.py 0 problems against both stores; dry run 4/4/4/4/3, 0 invalid, 90-92 KB). 19 items in blocks of 4, all two starts [record before the last change, record], max_passes = passes so far + 1:
  - fresh in-cell records (changed after their last pass): 0673, 0756, 0049, 0609 (0609 also a gap puzzle);
  - forensics gap puzzles in-cell (a published length file shows a shorter program): 0105, 0606, 0936, 0275, 0016;
  - gap puzzles at 5-6 per target, mostly first passes: 0117, 0508, 0110, 0441, 0442, 0482, 0497, 0915, 0979, 0964.
  Gap vs non-gap hits will be tallied separately (forensics: judge the lift after ~40 gap passes). Not in it: 0174 (3.6 per target, outside the cell), 0629 (our own record), 0363 (on c04 now).
- 23 Dec 20:04 UTC teammate (verified, incl. engines[0].resume_above 0 in its config): c02 v28 [tasks_slowcool_gap] 0049, 0609, 0673, 0756 (fresh in-cell) and c03 v28 0105, 0275, 0606, 0936 (in-cell gap) launched; all five slot_profiles -> tasks_slowcool_gap (c01 ~20:30 takes 0016, 0117, 0508, 0110; c04 / c05 the last two blocks).
- 23 Dec 20:17 UTC hourly pass (listings working again): public +3 from a new source, royalacecat/santa-2026-fusion-frontier-data v60 (**CC BY 4.0**, attribution row added to THIRD_PARTY.md): 0117 177 -> 176 (now at the published gap length; it is in c01's next gap block), 0268 179 -> 178 (on c01's running fill2 kernel), 0363 139 -> 138 (on c04's running fill kernel). Store **123,807**, submitted (ref 60352539, complete): **rank 332 of 7,266, silver, 10 inside** (silver 123,817 at rank 364, bronze 123,850, gold 121,627). The silver line moved 8 in 2 h.
- 23 Dec 21:22 UTC teammate (verified): c01 v27 fill2 0 in 15.2 CPU-h (0054 173/168, 0204 192/188, 0251 189/188, 0268 179/179; 0268 was lowered by the public during the run). **fill2 total 0 in 44.1 CPU-h; fill at 6-7 per target is closed.** c01 v28 [tasks_slowcool_gap] launched with 0016, 0110, 0117, 0508.
- 23 Dec 21:46 UTC teammate (verified): c04 v26 fill **+1 merged (0363 138 -> 137**, below the published gap length 138; kernel 137 vs launch record 139), kernel gain 3 in 28.0 CPU-h; 0458 reached 133 vs launch 134 but alexchilton had already published 133. The other 6 (fresh records at 5.5-6.2 per target from the fill list) ended 2-8 above. c04 v27 [tasks_slowcool_gap] launched with 0441, 0442, 0482, 0497. Store 123,806 (teammate).
- 23 Dec 22:17 UTC hourly pass: peer +1 (0363 138 -> 137, c04 fill) and public +4 from sefacicek46's notebook santa-2026-hyperwalk-pollard-rho-lb-123-844 (0426 128 -> 127, 0520 162 -> 161, 0628 196 -> 194). Store **123,802**, submitted (ref 60355724, complete): **rank 333 of 7,271, silver, 12 inside** (silver 123,814 at rank 364, bronze 123,847, gold 121,591).
- 23 Dec 23:17 UTC hourly pass: public +3 from siemmebrahtu's notebook lb-123-840-verified-public-merge-what-changed (0407 144 -> 143, 0520 161 -> 160, 0710 100 -> 99). Store **123,799**, submitted (ref 60357661, complete): **rank 333 of 7,275, silver, 11 inside** (silver 123,810 at rank 364, bronze 123,843, gold 121,591).
- 23 Dec 23:17 UTC teammate (verified): c05 v26 fill 0 in 30.0 CPU-h (8 puzzles at 6-7 per target, a new cell: 0-8 above). Fill queue total +1 in 58.0 CPU-h; with fill2 (0 in 44.1), the 6-7 per target cell gave 0 in 74 CPU-h -> closed. c05 v27 [tasks_slowcool_gap] launched with 0915, 0964, 0979: all five gap blocks are running (c02 / c03 from 20:05, c01 21:22, c04 21:47, c05 23:17).
- 23 Dec 23:46 UTC teammate (verified): first gap harvests. **resume_above 0 took effect** (header "resume seeds at most 0 above"; e.g. 0673 "kept [] (none within 0 of the record: no B phase)"), so 4-puzzle kernels end in ~3.2-3.6 h instead of 4.9 h. c02 v28 (fresh in-cell) **+1 merged: 0756 135 -> 134** in 14.0 CPU-h (0673 154/150, 0049 140/137, 0609 138/135). c03 v28 (in-cell gap puzzles) 0 in 12.8 CPU-h (0105 137/136, 0606 145/144, 0936 139/135, 0275 137/135).
- 24 Dec ~00:05 UTC: next queues for c02 / c03 (fresh extract; only 3 in-cell records changed after their last pass):
  - c02 -> **tasks_slowcool_p9** (= tasks_slowcool_gap with queue_r9_p9.json): 0407, 0426 (in-cell, lowered 0.5-1.5 h ago), 0520, 0875 (5.3 per target, lowered 0.5 and 7.5 h ago).
  - c03 -> **tasks_slowcool_short**: round 17 scdata's T 900 s pre-pass, run as filler on one slot (cool_s 900, end_repair_s 120, per_kernel 24, resume_above 0; runner plan 7.5 h for 24 puzzles, ~30 CPU-h) on 23 never-passed records at 5-6 per target (freshest first, 61-245 h old) plus 0458. Kill test as stated by scdata: at 5+ per target drop it if 60 passes merge 0 or 1 (one kernel = 24 passes); also count record-start seeds below the record at the cut.
  verify.py 0 problems for both against both stores; dry runs 4 tasks (91 KB) and 24 tasks (T 900 s), 0 invalid.
- 23 Dec 23:50 UTC teammate (verified): c02 v29 [tasks_slowcool_p9] (0407, 0426, 0520, 0875) and c03 v29 [tasks_slowcool_short] (24 puzzles, T 900 s, 141 KB) launched. c01 / c04 / c05 stay on the exhausted gap profile and will hold when they free (~00:45-03:00) until I send their next queue.
- 24 Dec 00:17 UTC hourly pass: peer +1 (0756 135 -> 134, c02 gap) and public +2 (goodpjw2008: 0606 144 -> 143, a gap puzzle c03 had just passed at 145/144; 0991 155 -> 154). Store **123,796**, NOT submitted: the upload URL request got 429 four times (our account rate-limited again; notebook listings also 0). The 01:17 pass retries (last submission 123,799).
- 24 Dec 01:17 UTC hourly pass: public +2 (goodpjw2008 our_programs.csv, FALLBACK list only: listings still 429). Store **123,794**, NOT submitted: upload URL 429 again (second hour; last submission 123,799 at 23:17).
- 24 Dec ~02:00 UTC teammate: gap kernels c01 v28, c04 v27, c05 v27 complete but their output downloads hit 429 (retries 02:20 / 02:46); the three slots are idle. Next queues (fresh extract; only 3 in-cell records changed after their last pass):
  - c01 -> **tasks_slowcool_p10** (queue_r9_p10.json, = gap profile): 0332, 0363, 0606 (in-cell, lowered by goodpjw2008 0.5-1.5 h ago) and 0991 (5.3 per target).
  - c04, c05 -> **tasks_slowcool_short2** (queue_r9_short2.json, = short profile with per_kernel 20; runner plan 6.2 h): the remaining 39 never-passed records at 5-6 per target (247-631 h old), 20 + 19. With c03 v29's 24 that is ~63 pre-passes at 5+ per target, the size of scdata's kill test (b): drop the pre-pass if they merge 0 or 1. All these slots would otherwise idle or run closed filler (0-0.008).
  verify.py 0 problems for both queues against both stores; dry runs 4 (90 KB) and 20 + 19, 0 invalid.
- 24 Dec 02:17 UTC hourly pass: the upload went through again after two blocked hours. Public +2 this hour (royalacecat v65, CC BY 4.0: 0257 167 -> 166, 0609 135 -> 134, both gap puzzles). Store **123,792**, submitted (ref 60367779, complete): **rank 342 of 7,295, silver, 8 inside** (silver 123,800 at rank 365, bronze 123,833, gold 121,591). The silver line moved 10 in 3 h; we moved 7.
- 24 Dec 02:22 UTC teammate (verified): gap harvests c01 v28 **+2 merged (0117 176 -> 174**, 2 below the published gap length) in 15.2 CPU-h (0016 120/120, 0508 177/174, 0110 153/151); c04 v27 0 in 12.8 (gap 5-6 first passes 0441, 0442, 0482, 0497 ended 3-6 above); c05 v27 0 in 9.6 (0915, 0979, 0964 ended 3-4 above). **Round 17 gap queue total: +3 merged in 64.4 CPU-h = 0.047 per CPU-h** (fresh in-cell block +1 / 14.0; gap blocks +2 / 50.4, i.e. 1 hit in 15 gap passes, 0117, a record lowered by the public 3 times that day). Launched: c01 v29 [tasks_slowcool_p10] (0332, 0363, 0606, 0991), c04 v28 and c05 v28 [tasks_slowcool_short2] (20 + 19 at T 900 s). All five CPU slots busy; store 123,790 (teammate).
- 24 Dec 03:17 UTC hourly pass: public +3 from royalacecat v66 (CC BY 4.0): 0117 176 -> 174 (the same length c01 v28 found 1 h earlier; the public file reached the store before the peer sync, so the store tags it royalacecat) and 0273 166 -> 165. Store **123,789**, submitted (ref 60370596, complete): **rank 343 of 7,303, silver, 8 inside** (silver 123,797 at rank 366, bronze 123,828, gold 121,591).
  - Leak check, since a public file matched our fresh 0117 within the hour: kapi.py creates the fleet dataset and kernels with isPrivate True; the teammate dataset Preeth980/elf-compute answers 403 to our account; the elf-c01 kernel reports isPrivate True (our account can pull it, presumably as a collaborator, which is not public). 6 older own records (0038, 0079, 0085, 0131, 0274, 0336) are matched by public files at equal length, consistent with independent finds; 0117 is a heavily worked gap puzzle (181 -> 177 -> 176 -> 174 within 9 h). No sign of a leak.
- 24 Dec 03:46 UTC teammate (verified): c02 v29 p9 0 in 12.8 CPU-h (0407 145/143, 0426 130/127, 0520 165/160, 0875 154/150; resume_above 0 again cut it short). c02 -> **tasks_slowcool_p11** (queue_r9_p11.json, = gap profile): the only 3 records changed after their last pass, 0609 (in-cell), 0273, 0257 (5.2 and 5.7 per target), all lowered by royalacecat 0.5-1.5 h ago. Supply-limited as scdata predicted: 3 fresh records in 4 h.
- 24 Dec 03:49 UTC teammate (verified): c02 v30 [tasks_slowcool_p11] launched (0257, 0273, 0609). All five CPU slots busy.
- 24 Dec 04:17 UTC hourly pass: public +3 (royalacecat v67, CC BY 4.0: 0275 135 -> 133, 0609 134 -> 133; 0609 is on c02's running p11 kernel, so its bar moved). Store **123,786**, submitted (ref 60373176, complete): **rank 346 of 7,307, silver, 8 inside** (silver 123,794 at rank 366, bronze 123,825, gold 121,591).
- 24 Dec 05:17 UTC hourly pass: public +2 (royalacecat v68: 0217 206 -> 205, 0257 166 -> 165; 0257 is on c02's running p11 kernel). Store **123,784**, submitted (ref 60375946, complete): **rank 349 of 7,310, silver, 7 inside** (silver 123,791 at rank 366, bronze 123,823, gold 121,591).
- 24 Dec 05:50 UTC teammate: c01 v29 (p10) and c03 v29 (short, done in under 6 h) complete; downloads 429 (retry 06:20 / 06:46). Only 1 in-cell record changed since its last pass (0275); 5-6 per target none; the rest is 6-7 per target (closed). c01 / c03 held until the harvest, which decides whether the short pre-pass continues.
- 24 Dec 06:50 UTC teammate: all five CPU kernels complete (c01 v29 p10, c02 v30 p11, c03 v29 short, c04 / c05 v28 short2; the short kernels finished well inside their plans), but every output download and dataset status call has returned 429 since 05:46 (6 tries). All five slots idle until the harvests land (a new push would replace the unharvested output); retries 07:20 / 07:46.
