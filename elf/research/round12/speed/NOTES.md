# Round 12 / speed: faster byte-identical triwalk

Task: make `kaggle/engines/tri/triwalk.cpp` >= 1.5x faster with identical search behaviour (PASS >= 1.5x, KILL < 1.25x).

Verdict: PASS, at the threshold. Every measurement is about 1.5x (1.46x to 1.55x geomean, depending on the method and on how
loaded the shared machine was). Outputs are byte-identical in every check (214 runs, see below).

## Setup
- `src/triwalk_ref.cpp` = `kaggle/engines/tri/triwalk.cpp` (md5 9502599d...). Same for `src/twspare_ref.cpp` (2a5bb6cb...)
  and `src/tw_rex_ref.cpp` (= `tw_rex_fast.cpp`, 088e66c3...). Candidates: `src/*_new.cpp`.
- `build.sh [ENGINE] [flags]` builds `bin/<E>_ref`, `bin/<E>_new` (VIRT clock + EQ line, `virt_patch.py`) and
  `bin/<E>_newreal` (real clock, -Wall -Wextra; same 5 warnings as the reference, 6 for tw_rex as in its reference).
- VIRT: every `now()` call advances 100 us, so both builds do exactly the same work. The EQ line (stderr, end of each puzzle)
  holds the rng state, a hash of the final value set, the cost and a hash of the best set (tw_rex: one line per replica).
  `virt_patch.py` also times rebuildMove (thread CPU) into `$SECTF`, for the rebuild / rest split.
- `equiv.py`: byte compare of stdout + stderr with --verbose (all stats counters) on (input, seed, arg set).
  Arg sets: prod `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`, cap2 `--cap 2 --T 0.2 --rb 0.85 --deep 0.4`,
  sp30 / sp40 (fleet twspare arg sets), rex (fleet tw_rex args: `--reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 ...`).
- `bench.py`: CPU time (user+sys) of VIRT runs (identical work), interleaved, nice 15; median of paired ratios per puzzle
  and their geomean; "split" = rebuildMove CPU vs the rest, and prod = 1 / (0.85 / r_rb + 0.15 / r_rest), the speed-up
  of the production time mix (rebuildMove gets rbFrac = 85% of the wall time).
- `realtp.py`: real-clock builds with `--cpu` (budget in process CPU seconds), proposals/s and rebuild moves/s from --verbose.
- Inputs `in/` (`gen_inputs.py`, current store programs): pure 0496 (shared, 104), 0691 (mixed, 119), 0006 (multiplicative,
  107); random-like 0012 (mixed, 169), 0592 (shared, 186), 0331 (independent, 233); round 8 inputs scored_0001 / 0670 / 0879;
  `in_multi.txt` (4 puzzles in one process); `in_pad.txt` (0496 with its last instruction repeated, so the run prints an R
  block: exercises schedule and the program output).
- Machine: 4-core Xeon (AVX-512, 2 MB L2 per core), shared with 4-5 other agents' processes (load 6 most of the time,
  30-40 near the end), no perf. Valgrind cannot run AVX-512 code: callgrind builds used -march=x86-64-v3.

## Profile of the reference (prod flags, VIRT --time 2, rdtsc sections, Gcycles, loaded machine, `prof.sh`)
| puzzle | run | rebuildMove | S1 build | deep sort | tryRemove (main loop) | enumerate | pairs |
|---|---|---|---|---|---|---|---|
| 0496 | 2.19 | 0.80 | 0.35 | 0.03 | 0.63 | 0.27 | 0.17 |
| 0691 | 2.65 | 1.06 | 0.60 | 0.05 | 0.83 | 0.24 | 0.19 |
| 0006 | 2.97 | 0.93 | 0.43 | 0.04 | 0.94 | 0.37 | 0.22 |
| 0012 | 6.78 | 3.26 | 1.95 | 0.41 | 1.61 | 0.40 | 0.40 |
| 0592 | 9.05 | 5.73 | 2.99 | 1.31 | 1.54 | 0.62 | 0.51 |
| 0331 | 9.77 | 6.44 | 3.77 | 1.48 | 1.78 | 0.64 | 0.40 |

Main costs: the S1(K) build in rebuildMove (bloom + membership table + insertion-ordered distinct list, 14k-64k puts per
build), failing tryRemove calls in the main loop (about 98% fail), the deep step's sort (random-like puzzles).

## Changes (all in `triwalk.cpp`; outputs identical)
1. Trap certificates for tryRemove: after a failed full test, the values still lost form a trap of u (non-empty set whose
   every deriving pair meets the set, u, a gone value or SENT). Cached per slot (`trapB` bitset, `trapT` clock) and kept
   valid by a per-slot change clock `chg[]` (bumped on addTri members, slot birth / death, loss of support); stale members
   are re-checked and the trap closed again (all members if freeX or a support-less value is a member); the proposal slot
   counts as an extra member; traps are only stored while no value is gone. 91-95% of tryRemove calls are answered by the
   trap. `-DCHECKFAST` runs both and aborts on any difference.
2. S1(K) build: branch-free row generation (precomputed L / kv[j]), membership table with 8 slots per 64-byte bucket and a
   SIMD compare (AVX-512 / AVX2 / SSE4.1 / scalar), raw fixed buffer for the s1 list, prefetch of bloom word and bucket,
   whole-array clears of bloom and table on big builds.
3. Deep step: only the values <= X (plus the 4 smallest above X) are sorted (all positions that are read lie there), with an
   8-bit LSD radix sort that counts all digits in one pass and skips constant digits; lower_bound restricted to that part.
4. K-inverse candidates (`invDK`): K stored as SoA arrays, vector kernel (AVX-512DQ with masked gathers, AVX2 with emulated
   64-bit multiply, scalar fallback) that calls back in the original order.
5. `~Engine()` frees the aligned S1 table (no leak over many puzzles per process).
SIMD paths are chosen at compile time; the fleet compiles on the host with -march=native (runner.py), so AVX-512 is only
used where the build host has it. Builds for -march=x86-64-v3 (AVX2, as on EPYC 7B13), -v2 and plain x86-64 are identical.

Tried and dropped (no gain or slower): partitioned / whole-stream S1 build, bucket fill counts without table clears and
bloom-gated inserts, log-bucket / MSD / 10-, 11-, 16-bit radix sorts, interleaved histograms. PGO: about +4% more, not
adopted (the fleet would need a profile step).

## Equivalence (all byte-identical: stdout + stderr incl. all --verbose counters + EQ lines)
| check | cases |
|---|---|
| CHECKFAST build (trap vs full test on every call), prod + cap2, 9 inputs x seeds 1,2, --time 1 | 36 |
| final build, prod, 9 inputs + multi x seeds 1-4, --time 2 | 40 |
| final build, cap2, 9 inputs + multi x seeds 3,4, --time 2 | 20 |
| long runs, prod, 0496 / 0691 / 0006 / 0012 seed 5, --time 10 | 4 |
| -march=x86-64-v3 / -v2 / x86-64 builds, 5 inputs x 2 seeds | 30 |
| padded input (R block printed), prod + cap2 x 2 seeds | 4 |
| twspare CHECKFAST, sp30 + sp40 + prod, 6 inputs x 2 seeds | 36 |
| twspare final, sp30 + sp40, 6 inputs + multi x seeds 3,4, --time 2 | 28 |
| tw_rex CHECKFAST (rex args), 4 inputs | 4 |
| tw_rex final (rex args), 6 inputs x seeds 2,3, --time 2 | 12 |

Logs: `gen/eq_final_prod.txt`, `gen/eq_final_cap2.txt`, `gen/verify_rest.txt`.

## Throughput, before vs after
Real clock, production behaviour (`realtp.py`, --cpu, prod flags; proposals per CPU second; rebuild moves/s in brackets):
| puzzle | ref prop/s | new prop/s | 3 s x 2 reps (load 6) | 5 s x 3 reps (load 30-40) |
|---|---|---|---|---|
| 0496 | 94k | 143k | x1.51 (x1.52) | x1.42 (x1.43) |
| 0691 | 86k | 131k | x1.52 (x1.51) | x1.56 (x1.56) |
| 0006 | 83k | 129k | x1.55 (x1.55) | x1.53 (x1.53) |
| 0012 | 35k | 57k | x1.60 (x1.57) | x1.65 (x1.65) |
| 0592 | 31k | 47k | x1.50 (x1.50) | x1.40 (x1.40) |
| 0331 | 22k | 36k | x1.64 (x1.63) | x1.53 (x1.54) |
| geomean | | | x1.55 (x1.55) | x1.51 (x1.52) |

Identical work (VIRT, CPU time, `bench.py`, median of paired ratios), final binary, 7 reps, --time 1, load about 6:
0496 x1.42, 0691 x1.63, 0006 x1.51, 0012 x1.51, 0592 x1.46, 0331 x1.47; geomean x1.50; rebuildMove x1.49, rest x1.50,
production mix x1.49. Same at --time 3 x 5 reps under load 30-40: geomean x1.46. Earlier runs of the same code: x1.53, x1.52
and x1.40 (3-5 reps). twspare (sp40 args, 3 reps): geomean x1.43. tw_rex (fleet args, 3 reps): geomean x1.52.
The identical-work numbers include the unchanged start-up and end-of-run work (larger share in short runs) and suffer more
from cache contention with the other agents; the real-clock numbers are the production-relevant throughput.
Logs: `gen/bench_final.txt`, `gen/bench_final2.txt`, `gen/realtp.txt`.

## Deliverables
- `triwalk.cpp` + `triwalk.patch` (unified diff against kaggle/engines/tri/triwalk.cpp, apply with `patch -p1` from the repo root).
- `twspare.cpp` + `twspare.patch`, `tw_rex_fast.cpp` + `tw_rex_fast.patch`: the same diff applied (patch applied cleanly with
  offsets; only the header comment placed by hand); verified as above.
- Build (as runner.py does on the host): `g++ -std=c++17 -O3 -march=native -o triwalk triwalk.cpp` (same for twspare.cpp ->
  twspare, tw_rex_fast.cpp -> tw_rex). No new flags, no new files.
- Equivalence and timing tools: `build.sh`, `virt_patch.py`, `equiv.py`, `bench.py`, `realtp.py`, `prof.sh` / `prof_patch.py`,
  microbenchmarks in `mb/` (S1 build, deep sort on dumped K sets).

CPU used: about 3 CPU hours over the session (one heavy process at a time, nice 15), no GPU.
