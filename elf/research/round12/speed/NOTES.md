# Round 12 / speed: faster byte-identical triwalk

Task: make `kaggle/engines/tri/triwalk.cpp` >= 1.5x faster with identical search behaviour (PASS >= 1.5x, KILL < 1.25x).

## Setup
- `src/triwalk_ref.cpp` = `kaggle/engines/tri/triwalk.cpp` (md5 9502599d..., = round8 port `triwalk_new.cpp`).
- `src/triwalk_new.cpp` = candidate. `build.sh` builds `bin/{triwalk_ref,triwalk_new}` (VIRT clock + EQ line, see
  `virt_patch.py`) and `bin/triwalk_newreal` (real clock, -Wall -Wextra).
- `equiv.py`: compares stdout + stderr (--verbose stats + `EQ <rng state> <final set hash> <cost> <best set hash>`)
  byte for byte. `bench.py`: CPU time (user+sys) of VIRT runs at a fixed virtual budget = identical work, interleaved.
- Inputs `in/`: 6 benchmark puzzles from the store (gen_inputs.py): pure 0496 (shared, 104), 0691 (mixed, 119),
  0006 (multiplicative, 107); random-like 0012 (mixed, 169), 0592 (shared, 186), 0331 (independent, 233); plus the
  round 8 inputs scored_0001 / 0670 / 0879.
- Machine: 4-core Xeon (Sapphire Rapids, AVX-512), shared with other agents (load 4-8 during this work), no PMU
  (no perf). Valgrind cannot run AVX-512 code: callgrind builds use -march=x86-64-v3.

## Profile of the reference (production flags, VIRT --time 2, rdtsc sections, Gcycles, loaded machine)
