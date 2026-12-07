# Round 12 decomp: windowed decomposition (large-neighbourhood search) for large random-like programs (7 Dec)

(in progress)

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
