# Round 12 decomp: windowed decomposition (large-neighbourhood search) for large random-like programs (7 Dec)

(final, 8 Dec 01:40; verdict at the top)

## Verdict: KILL
Decomposition recovers 2.0 instructions per CPU-h on the bigctl control (main arm: 2 + 2 over two seeds in 7,184 CPU-s;
big-window arm: 2 in 3,588 CPU-s) against 3.1-4.4 for the patched engine on the full program (bigctl pat + sh5 4.4, 7 in
5,760 CPU-s; my same-load 300-s reruns 1.0, 1 in 3,600; pooled 3.08). Ratio 0.65 (90% CI 0.18-2.0). Kill rule < 1.5x: met
(point 0.65; P(<= 4 | 1.5x) = 0.13, P(<= 4 | 3x) = 0.01, so the PASS level is excluded). Step 3 (frontier) and the runner
patch were not done (PASS only).

## Method (src/dlib.py, src/drive.py)
- Full program -> value steps (first definition of each value; dead values dropped: none in the control). Derivation DAG from
  the program's own instructions. anc[t] = computed ancestors of target t (t included).
- Window W (subset of targets): F = union of anc[t] for t outside W; X = all other computed values (needed only by W).
  Sub-problem P-block: starts B + F (program order), targets W \ F, same value_limit, registers |B + F| + |X| (registers
  ignored in the window), initial program = the steps deriving X in program order. Exactness: |X| + |F| = program length on
  all 12 control programs x 7 window sizes x 20 random windows (src/stats.py asserts it).
- Engine: bin/tw = kaggle/engines/tri/triwalk.cpp as committed (regcheck patch, 1ef5d7c), unmodified, -O3 -march=native.
- Splice: S' = F + new window values; order = F at old positions, new values as late as possible (targets at their old
  position); bin/sched (src/sched.cpp = the unmodified engine source included with main renamed) runs loadSet, pruneAll,
  schedule(3 tries, 60k iters) then strongSchedule(1M) (the regcheck retry), 3 reps; on failure a second order (F then new
  values appended). Then src/validate.py run() at 48 registers; accept if shorter, or equal and a different set (--drift 1).
- CPU: os.times() of engine + scheduler children + the driver itself; engine runs `nice -n 15 --cpu --time T`.

## Window statistics (src/stats.py, control programs)
|X| by |W| (random W, mean of 20): 4 targets -> 11-17 values, 8 -> 19-34, 12 -> 36-54, 16 -> 54-76, 20 -> 72-106.
Private cones (values used by one target only): 3-8 per target, 73-116 per program. A 40 / 70 / 100-value window needs
~10 / ~16 / ~20 of the ~30 targets.
- 20 Nov control programs vs today's store: Jaccard 0.07-0.11; of the 113-155 shared (fan-out >= 2) values of the old program
  only 8-17 are in today's program (src/oldnew.py). The control's slack is a different lineage, not a local defect.

## Functional test and window walk (src/t1.py, trace)
- 0167, 12 random targets: |F| 202, |X| 48, 208 starts, 9 targets. The engine reads it (prog 48, set 48) and anneals it at the
  production schedule: trace 48 -> 66 (t 0.5 s) -> 50 at the end of 10 s; never below 48. Rebuild takes 85% of the CPU
  (rbT 8.5 of 10 s, swap/s ~770 against ~2,400 on the full program): with B + F as starts most candidate swaps have no
  removable partner, the loop is fast, and the rebuild move fills its --rb share. The per-move cost does not shrink (all
  |B + F + X| values stay in the pair table), only the set of removable values does.

## Tuning on fixed windows (jobs_t1.txt, jobs_t2.txt; src/mkwin.py, src/summt.py, src/vdiff.py, src/splicetest.py)
12 control programs x 2 random windows per size, 10 CPU-s per window, seed 1. "R" = strictly shorter sub-program;
"V differs" = equal-length end state with a different value set (a drift step); J = Jaccard of the window's values.
| config | size | runs | R windows | V differs | J of differing V | mean end excess | swap/s |
|---|---|---|---|---|---|---|---|
| A prod (rb 0.85, pu 0.02 -> 0.0005) | 70 | 24 | 0 | 5 | 0.61-0.81 | 2.21 | 1,128 |
| B rb 0.3 | 70 | 24 | 0 | 11 | 0.65-0.86 | 1.92 | 5,974 |
| C colder (pu 0.005 -> 0.0001) | 70 | 24 | 0 | 6 | 0.61-0.73 | 1.92 | 1,124 |
| D rb 0.3 + colder | 70 | 24 | 0 | 4 | 0.58-0.76 | 1.50 | 6,321 |
| B rb 0.3 | 40 | 24 | 1 (0269 43 -> 42) | 13 | 0.59-0.80 | 1.50 | 4,205 |
| B rb 0.3 | 100 | 24 | 1 (0269 109 -> 108) | 8 | 0.60-0.74 | 1.88 | 7,672 |
| E rb 0.1 | 70 | 24 | 0 | 12 | 0.59-0.80 | 1.25 | 7,988 |
- 2 R windows in 1,680 CPU-s (2 in 168 window runs), both on scored_0269, and NEITHER fits 48 registers after the splice
  (schedule + strong 1M x 3 reps x 2 orders, ~4 CPU-s each). 0269 is bigctl's wall-heavy puzzle.
- Splice of the 31 differing V blocks of t2: 29 fit 48 registers (most in 0.01-0.08 CPU-s, the cheap schedule) and validate;
  2 do not (0167, 0848; 4 CPU-s each).
- Expected from the full engine at the bigctl baseline (4.4 per CPU-h) in the same 1,680 CPU-s: ~2 instructions. The window
  rate is not visibly higher. Chosen for the A/B: rb 0.3 (more drift steps, ~5x more swaps per CPU-s), drift on, and window
  size / selection / time drawn per window from {40, 70, 100} x {rand, clus} x {5, 10, 20 s} so that the A/B log gives a
  within-arm breakdown (the fixed-window runs have no power to pick among them).

## A/B on the bigctl control (jobs_ab_d1/d2/big/base.txt; src/ab.py, src/stat.py, src/drift.py)
Decomposition arms: 300 CPU-s per puzzle per seed (driver CPU incl. scheduler and Python), engine args production + `--rb 0.3`,
drift on. Main arm "dec": per window size {40, 70, 100} x selection {rand, clus} x time {5, 10, 20 s} drawn at random, seeds 1
and 2. Extra arm "big": size {100, 130}, rand, {20, 30 s}, seed 3. Baseline: bin/tw (patched default, production args), 300
CPU-s per puzzle, seed 31, run in parallel with the dec seed-1 arm (same load); plus bigctl's logged 120-s runs.

Recovered instructions (start - final), (windows, accepted equal-length drift steps):
| puzzle | slack | dec s1 | dec s2 | big s3 | base 300 s s31 | bigctl pat+sh5 (4 x 120 s) |
|---|---|---|---|---|---|---|
| 0057 | 11 | 0 (27, 17) | 0 (25, 18) | 0 (12, 2) | 0 | 0 |
| 0104 | 11 | 0 (26, 3) | 1 (29, 8) | 1 (13, 1) | 0 | 3 |
| 0167 | 17 | 0 (22, 9) | 0 (26, 6) | 0 (13, 0) | 0 | 0 |
| 0269 | 12 | 1 (18, 4) | 1 (22, 15) | 1 (11, 2) | 1 | 3 |
| 0445 | 13 | 0 (27, 14) | 0 (30, 19) | 0 (13, 4) | 0 | 0 |
| 0655 | 15 | 1 (21, 6) | 0 (24, 5) | 0 (13, 1) | 0 | 1 |
| 0698 | 22 | 0 (22, 2) | 0 (24, 1) | 0 (13, 0) | 0 | 0 |
| 0771 | 15 | 0 (25, 6) | 0 (26, 11) | 0 (12, 2) | 0 | 0 |
| 0784 | 10 | 0 (27, 11) | 0 (28, 9) | 0 (12, 2) | 0 | 0 |
| 0848 | 9 | 0 (20, 4) | 0 (26, 18) | 0 (12, 5) | 0 | 0 |
| 0859 | 11 | 0 (31, 3) | 0 (27, 4) | 0 (12, 1) | 0 | 0 |
| 0932 | 24 | 0 (28, 3) | 0 (30, 1) | 0 (13, 0) | 0 | 0 |
| total | 170 | 2 | 2 | 2 | 1 | 7 |
| CPU-s | | 3,597 | 3,587 | 3,588 | 3,600 | 5,760 |
| per CPU-h | | 2.00 | 2.01 | 2.01 | 1.00 | 4.38 |
- Seed spread: dec 2 / 2 (identical); big 2; baseline reruns 1; bigctl pat 4 / 0, sh5 2 / 1.
- Tests (src/stat.py, instructions as Poisson events, conditional binomial): dec (4 in 7,184) vs pooled baseline (8 in 9,360):
  ratio 0.65, 90% CI [0.18, 2.03], P(D <= 4 | 1.5x) 0.13, P(D <= 4 | 3x) 0.010. Against bigctl pat + sh5 alone: 0.46, CI
  [0.13, 1.49], P(<= 4 | 1.5x) 0.049. All decomposition (6 in 10,772) vs all patched 120-s runs + reruns (12 in 12,240): 0.57,
  CI [0.21, 1.41], P(<= 6 | 1.5x) 0.038, P(<= 6 | 3x) 0.0006.
- Same puzzles as the full engine: every gain is on 0104 / 0269 / 0655, three of bigctl's four "movers"; the 8 puzzles that
  never moved in 96+ full-engine runs did not move in any of their 24 decomposition runs either (0771, bigctl's fourth mover,
  moved only in cap1 there and not here).
- Gains come in the first windows: 6 of 7 R windows were window 0-3 of their run (the 7th window 20), then nothing more in
  the remaining ~20 windows. Decomposition takes the same one easy instruction the full walk takes, then stalls the same way.
- Window breakdown (main arm, 611 windows): R windows by size 40 / 70 / 100: 0 / 2 / 2 (0 / 3.1 / 2.9 per CPU-h of window
  CPU); big arm 100 / 130: 1 / 2. By selection rand 3, clus 1. By time 5 / 10 / 20 s: 0 / 1 / 3 (per CPU-h 0 / 1.8 / 2.7).
  So: larger and longer windows are no worse, small ones (40, 5 s) find nothing; no cell is above the full engine.
- Registers (ignored inside the window, checked at the splice): of 244 differing R / V blocks spliced, 223 fit 48 registers
  and validate (91%), 21 do not (1 R on 0269 at size 130 - dumped to out/ab_big_s3_0269.walls - and 20 drift V blocks). The
  splice is rarely the binding constraint, so a register budget inside the sub-problem (which has no well-defined meaning:
  the engine holds every start, i.e. all of F, live from step 0) was not built.
- Drift: 217 accepted equal-length steps in 36 runs, all valid; after 300 s the program is at J 0.73-0.95 to its start (1.00 for the 3 big-arm runs without a drift)
  (src/drift.py) and keeps 90-99% of its shared (fan-out >= 2) values. The window walk re-arranges private values around the
  frozen shared layer, the same cloud as the full walk (think E6: J 0.70-0.78). It does not produce distinct lineages.

## Why it does not work (mechanism)
- The window walk has the full walk's pathology at a smaller scale: traced on 0167 (|X| 48) it climbs to +18 and ends at +2,
  never below the start; the mean end excess over 168 fixed-window runs is +1.25..+2.2 for every schedule tried (A-E).
- The window does not make moves cheaper: B + F stay in the engine's value set as starts, so every enumerate / pairs / rebuild
  step still costs O(|S|) or O(|S|^2) as on the full program; only the removable set shrinks. With --rb 0.85 the rebuild move
  takes 85% of window CPU (swap/s 770 vs 2,400 on the full program); --rb 0.3 gives 5x more swaps but no more R windows.
- The slack of this control is a different lineage (Jaccard 0.07-0.11 to today's program, 90%+ of its shared layer replaced),
  while a window can only change values private to its targets with F frozen. The local defects that exist (0104, 0269, 0655)
  are found by both methods in the first minutes.

## Found programs
None. The best decomposition results are 1 below the 20 Nov control start (9-24 above today's store); all final programs
validate (src/drift.py: 36 of 36 valid). found/ is empty.

## Not done (KILL)
Frontier runs (step 3) and the runner patch (kind 'decomp' in kaggle/runner.py run_once): only on PASS. If ever revived,
the pieces are src/dlib.py (sub-problem + splice), src/sched.cpp (scheduler over a value set, includes triwalk.cpp) and
src/drive.py (window loop); a fleet kind would need sched.cpp as a second engine source with triwalk.cpp as an include.

## CPU used
16,153 CPU-s = 4.49 CPU-h (at most 2 engine processes, nice 15, --cpu budgets): fixed-window tuning 1,680 (168 runs x 10 s),
decomposition arms 10,772 (36 runs x 300 s), baseline reruns 3,600 (12 x 300 s), tests and splice checks ~100.

## Files
src/dlib.py (program -> value DAG, windows, sub-problem P-blocks, splice order, scheduler call, validation), src/drive.py (window
driver), src/sched.cpp (bin/sched: the engine's schedule + strongSchedule over a given value set), src/triwalk.cpp (copy of the
engine, bin/tw), src/stats.py, src/oldnew.py, src/t1.py, src/mkwin.py, src/runq.py, src/dq.py, src/summt.py, src/vdiff.py,
src/splicetest.py, src/ab.py, src/stat.py, src/drift.py; jobs_*.txt; out/*.jsonl (one line per window + summary),
out/*.final.json (final program per run), out/q/ (tuning and baseline engine logs), logs/.
