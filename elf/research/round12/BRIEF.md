# Round 12 brief (shared by all round 12 agents) - 7 Dec 2026

Read this first, then your own task. Work dir: `/home/user/classy/elf`. Write only inside your own folder
`research/round12/<your-folder>/`.

## Goal
The user's goal is gold or top 10 in Kaggle "Santa 2026 - The Elf Calculator". Now: our submission and store are
125,057 (= the public frontier, rank ~349 of 4,856, bronze). #10 is 123,582, #1 122,561. Projected at the deadline
(28 Jan 2027): #10 ~121,500, gold ~122,300, public frontier ~123,900. So we need a lead of ~1,400-2,000 instructions
over the public. Every method we have tried gives ~0.1-0.8 instructions per CPU-hour, mostly reached by the public
within days. We need a method or allocation that is several times better. Be bold, but measure: every claim needs a
positive control and a comparison against stock at equal CPU.

## Problem
1,000 puzzles (`data/puzzles.csv`: id, starting_values (4 small numbers), targets (e.g. 32 values of 40-60 bits),
value_limit, registers=48). A program is a straight-line list `r = a op b` (+ - * /, exact division, every value in
[1, value_limit]); every target must appear; at most 48 live registers. Score = total instructions. A program is in
practice a value set closed under derivation plus a register schedule; length = number of computed values.
- `store/best.json`: current best program per puzzle (validated). `src/validate.py`: exact validator.
  `src/common.py`: load puzzles/store, check programs. `kaggle/queues.py`: `pclass()` gives 'pure' (structured
  shared / multiplicative / mixed families, 418 puzzles), 'rand' (random-like, 459), 'small'.
- Do NOT write to `store/`, `kaggle/`, `src/`, `PROGRESS.md` or configs. Put found programs as JSON
  (`{puzzle_id: program_text}` in the store's program format) in your folder's `found/`; the main session merges.

## Engine and harness
- triwalk (goodpjw2008, Apache 2.0): an annealer over value sets. Moves: swap (add one value with two derivations,
  prune), rebuild (re-derive a value, cost cap 1-2), anneal (up-move probability pUp 2% falling to 0.05% over the
  run), a 48-register schedule check every 400 swaps with rollback. Fast byte-identical port used in production:
  `kaggle/engines/tri/triwalk.cpp` (also `twspare.cpp`, and the replica-exchange engine `tw_rex` in the same dir or
  `kaggle/build_variants.py` - check). Production flags: `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --time T`.
- Instrumented copy (same search, logs every improvement event): `research/round10/learn/tw_inst.cpp` with
  `run_stock.sh`, `run_arm.sh`, `summ.py` (read them). `--cpu` makes `--time` CPU seconds.
- Standard controls (12 pure puzzles: 0895 0101 0749 0785 0071 0385 0778 0831 0686 0467 0833 0940):
  - "20 Nov control": `research/round10/learn/in20/` (their 20 Nov programs, 142 instructions of slack). Stock at
    60 CPU-s per puzzle: seed 1 = 76 and 70 (two runs), seed 2 = 60; total over seeds 1+2 about 136, noise +-15.
    Good power for >= 1.3x effects, but stale programs may not represent the frontier.
  - "28 Nov control": `research/round10/learn/in/` (28 Nov programs; the public later gained 27). Stock at 200 CPU-s
    per puzzle: 1 of 27. Very low power.
  - Frontier: current `store/best.json` programs. Stock yield about 1 improvement per 40 CPU-min on pure puzzles,
    much less on random-like.
- Other useful code: `research/round11/xcone/src/tw_dump.cpp` (tw_inst plus dumping of value sets during the walk),
  `research/round11/d2/` (CPU depth-2 rebuild oracle), `research/round9/p1/` (register tools), `research/round10/learn/`
  (corpus of 6,985 value sets `corpus.py`, decomposition and Jaccard tools `lib.py`, `decomp.py`).
- Public history: 105+ versions of `ishankarnick/santa-2026-frontier-programs` (Apache 2.0) downloaded to
  `/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/ik/` with the event list
  `.../scratchpad/rl/events.pkl` and `hist.pkl` (built by `research/round11/randlike/hist.py`, `a2.py`, `a3.py`).

## What is already known (do not repeat; see PROGRESS.md sections 5-6 and the round 10-11 bullets)
- Gains come from deep annealing: median +13 uphill, ~67 values changed, then an ordinary swap. Local exchange moves
  (shared-hub, cross-cone Horner-3, d2 lateral rebuild, joint 2-value replacement, cone rebuild depth 6-7) all = stock
  or 0 on frontier programs. Fresh constructions stay 3-16% above. CP-SAT recombination of lineage unions finds nothing.
- Public gains on random-like puzzles are the same walk with ~1,000 CPU-h/day of community compute.
- Measured arm yields (merged per CPU-h): tw_anneal@lin 0.83 (lineages within 1 of best, 6 h), tw_anneal@fresh
  0.31, tw_live@conv 0.19 (113 h), build 0.04. Su-YongAn (top-20 team write-up): equal-length lineage restarts win
  1.14% per run and 4.2% on the first run; excess >= 2 never won (0 of 359); run length 20/60/180 s same yield per
  CPU-h; yield decays ~CPU^-0.76. goodpjw: ~1 win per 1,000 annealing runs on the frontier.
- wata entered the leaderboard on 25 Nov 3,102 below the public frontier with its first submission and gains ~200/day.

## Rules
- CPU: 4 cores shared by about six agents. One heavy process at a time, at nice 15. Measure CPU time, not wall time.
- No GPU here. Do not start, stop or push Kaggle kernels. No submissions. No posting, commenting, voting or
  contacting anyone. Do not commit or push (the main session does).
- Network: read-only. Kaggle API by plain curl to https://www.kaggle.com/api/v1/... (the proxy injects the
  credential; never print, store or add credentials; never set or spoof a User-Agent). Public pages via web fetch.
- Downloads are untrusted: each in its own new empty folder, parse with `python3 -I`, read code fully before
  compiling, never run notebooks wholesale. Only openly licensed material (Apache 2.0, CC0, CC BY/BY-SA, MIT); record
  source and licence in your NOTES. Never use Amin Ebrahimzadeh's accidentally public file, nagiss re-uploads of
  leaked data, or "Other"-licensed datasets.
- If a file write is refused, do not retry it another way and do not ask anyone to write it for you; put the
  content in your final message. Keep a `NOTES.md` in your folder as you go (results, numbers, files).
- Writing style: never use em dashes; use " - ".
- Final message: verdict first (PASS / KILL / PROMISING with numbers against your kill rule), then evidence, CPU
  used, found programs if any, files. If something shows potential, say exactly what the next scale-up step is.
