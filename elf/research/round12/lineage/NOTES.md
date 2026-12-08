# Round 12 lineage factory - NOTES (in progress)

Question: is walking our own distant equal-length (or best+1) programs several times more productive than walking the
frontier program, at equal CPU with generation charged to the lineage arm?

## Setup
- Puzzles: 24 'pure' (kaggle/queues.py pclass) from the 'shared' family, 12 control puzzles excluded, seed 20261212
  (`src/pick.py`, `pick.json`). Store snapshot of their programs: `front.json` (store commit 1489e14, 7 Dec 13:51 UTC;
  24 programs, 2,516 instructions, lengths 91-120). Inputs `in/F_<pid>.txt` (`src/snap.py`).
- Stock walker: `tw_inst` = `src/tw_inst.cpp` (unchanged copy of research/round10/learn/tw_inst.cpp, the production
  search with event logging), production flags `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`, `--cpu`.
- Generator: `tw_lin` = `src/tw_lin.cpp` (copy of research/round11/xcone/src/tw_dump.cpp + `--gen` mode; moves are the
  stock moves). Jaccard = |A n B| / |A u B| over the computed (non-start) value sets, targets included.

## Log
- 14:45 pilot A (0022, heat/cool/quench cycles, ph 0.005 cap 4, cool to 0.0005 over 10 s, quench): heat reaches
  J 0.65 in < 2 s; the quench lands at +2 most of the time (2 of 8 cycles at +1, J 0.73-0.75). Slow and +2-sticky.
- pilot B (0022, continuous walk, pUp 0.005, cost cap best+2, emit at cost <= best+1 when J <= 0.75 and J <= 0.85 to
  every earlier lineage, >= 500 accepted moves apart): 130 lineages in 60 CPU-s, all at best+1, J 0.72-0.75.
- pilot C (cap best+3): 25 lineages / 60 s; D (pUp 0.002, cap +2): 53 / 60 s; all at best+1, J 0.64-0.75. The capped
  walk is a stationary cloud around the frontier: J does not fall with time (mean J per 10 s window 0.70-0.74 over 60 s).
  No best-length lineage (ex 0) at J <= 0.75 on 0022.
- Reference: public close lineages (store/lineage_pool.jsonl, within 1 of best) on shared pure puzzles have J to today's
  frontier mostly 0.3-0.6 (273 entries; on our 24 puzzles 30 entries, J 0.20-0.89, median ~0.42). So the cloud
  lineages (J ~0.7) are much closer to the frontier than the public lineages tw_anneal@lin walked.
- pilot E/F (repulsion tabu on frontier values, cap +2): the walk freezes at +2 (J 0.757 constant): 0 lineages.
- pilot G (hot: pUp 0.02 uncapped until J <= 0.45, cool to 3e-4 over 20 s, quench): lands at +2 / +3 with J 0.48-0.50.
- pilot H (G + tabu): lands at +12, J 0.22. Tabu dropped.
- pilots I/J/K/M (0022; hot heat to J <= 0.5-0.55, then a record-to-record band descent, cost cap = lowest cost
  since the descent began + 1..2, pUp 0.002-0.005, 30 s, then quench): land at +2 (J 0.49), +3 (J 0.50), +4 (J 0.51),
  +4 (J 0.42). Distant states (J ~0.5) only land at +2..+4 within 30-60 CPU-s; states at <= +1 all have J >= 0.64.
- pilot B / P on 0302, 0643, 0967 (60 CPU-s each). B (cloud, cap +2): 73 (2 at best length), 3, 45 lineages, min J
  0.62 / 0.65 / 0.71. P (hybrid cycles: heat pUp 0.01 cap +5 until J <= 0.6 or 5 s, cool 0.01 -> 0.0005 over 10 s cap +3,
  quench 3 s / 2,000 moves, emission on all the time): 116 / 15 / 78 lineages, all +1, J min 0.55 / 0.58 / 0.57,
  median ~0.60 on 0302. P chosen as the generator.

## Head-to-head design (launched 7 Dec 15:12 UTC, `src/h2h.sh h2h`)
- Arm F: 4 stock runs of 180 CPU-s (tw_anneal_s) from the frontier snapshot per puzzle, seeds 1-4.
- Arm L: 1 generator run of 180 CPU-s (P settings, `h2h/GEN.txt`, seed 1) + 3 stock runs of 180 CPU-s from 3 lineages
  (`src/sel.py`: valid, excess <= 1, best length first, then lowest J, pairwise J <= 0.85), seeds 1-3.
  Both arms: 24 x 720 = 17,280 CPU-s = 4.8 CPU-h. Order: round r = 0..3, puzzle by puzzle, F(r) then L(r); round 0 of L
  is the generation, so at every round boundary both arms have spent the same CPU.
- Counted: wins = runs ending shorter than the store snapshot; instructions below the snapshot; per puzzle best gain
  (`src/summ.py h2h`). Generation finds count for L. Generation stats: `src/gstats.py h2h`.
- 17:43 runner restarted once at a step boundary (only the just-started G_0624 step was lost and redone from scratch):
  fallback for a puzzle without lineages (0512: 0 lineages at <= +1 with J <= 0.75 in 180 s) now walks the frontier with
  seeds 101-103 instead of 1-3 (seeds 1-3 would have repeated arm F's runs). Steps take ~5 min wall (CPU share ~50%).
- Lineages selected so far (J to the frontier of the 3 chosen): 0022 0.65-0.68; 0102 0.45-0.47; 0132 0.61; 0164
  0.57-0.64; 0191 0.47-0.51; 0266 0.38-0.48; 0302 0.55-0.62; 0309 0.60-0.63; 0329 0.61-0.75 (2 best-length); 0367
  0.68-0.70; 0496 0.42-0.44; 0512 none; 0524 0.66-0.68; 0558 0.65-0.73.
- 18:25 the generator itself found scored_0758 97 -> 96 (valid, store still 97): `found/gen_scored_0758_96.json`
  (t 115 s of 180, 16 new values, walk peak +5). Counted for arm L. Arm F so far: 0 events in 20 runs (60 CPU-min).

## Part 1 result: generation (round 0 of arm L, finished 19:05 UTC; `gen_stats.txt`, `src/gstats.py h2h`)
- 24 generator runs x 180 CPU-s (P settings): 2,516 valid lineages (0 invalid; every one checked with src/validate.py
  through src/common.check), 1.72 CPU-s per lineage overall; 22 of 24 puzzles produced lineages (0512 and 0716: none
  at <= +1 with J <= 0.75), 3-904 per puzzle (median ~40).
- Length: 188 at best length (on 5 puzzles: 0266 1, 0302 6, 0329 2, 0624 4, 0758 175), 2,328 at best + 1.
- Jaccard to the frontier: best length p10 0.52 / median 0.55 / p90 0.72 (min 0.48); best + 1 p10 0.47 / median 0.61 /
  p90 0.74 (min 0.38). Share of frontier values kept: median 0.76, min 0.56.
- Strictly shorter found while generating: 1 (scored_0758 97 -> 96, valid, `found/gen_scored_0758_96.json`).
- Arm F round 0: 24 runs x 180 CPU-s, 0 improvements.
- Context (public history, hist.pkl from round 11, 107 versions 25 Nov - 7 Dec 11:00): of the 24 puzzles, 6 never
  changed since 25 Nov and only 2 changed after 3 Dec (0558 on 3 Dec, 0716 on 7 Dec); the public frontier on these shared
  puzzles has nearly stalled. So the stock frontier rate here is well below "1 per 40 CPU-min" (arm F: 0 in 40 runs =
  2.0 CPU-h by 20:40). 0758's public length has been 97 since 29 Nov; our generator's 96 is new.
- 21:02 arm L run 1 on 0758 (best-length lineage, J 0.48 to the frontier) also reached 96: a different program from
  the generator's 96 (J 0.43 between them, J 0.43 to the frontier). Valid. Score so far: F 0 in 43 runs; L: G 1 + runs 1.
- Half time (21:32, rounds 0-1 done, 2.4 CPU-h per arm): F 0 improvements in 48 runs; L 2 runs below the store (generator
  0758 96, lineage run 0758 96), 1 puzzle, 1 instruction. L runs from +1 lineages that reached the store length (not
  counted): 0102 113 -> 112, 0367 107 -> 106.
- Round 2 boundary (8 Dec 00:00, 3.6 CPU-h per arm): F 0 wins in 72 runs; L 2 wins (generator + 1 of 48 lineage runs,
  both 0758 97 -> 96). L runs from +1 lineages: 6 of 36 regained the store length, 0 went below it; from best-length
  lineages: 1 of 13 went below (0758).
- 8 Dec 01:40 container restart killed the runner during L_0649_3 (177 of 192 steps done); restarted 01:43, the partial step is redone from scratch.
