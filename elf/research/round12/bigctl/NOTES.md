# Round 12 bigctl: large-program control with known slack, regcheck A/B, big_rand tuning (7 Dec)

(in progress)

## Control (src/mk_ctl.py -> in/, control.json)
- 12 random-like puzzles (pclass 'rand', today's store length >= 200), sampled with seed 2026 from the 131 of 132
  whose 20 Nov store program (git 531da57) is 5-25 instructions longer than today's store and valid: 5 of 50-bit,
  6 of 60-bit plus scored_0167 (the think agent's E3 puzzle).
- Inventory (src/inventory.py, inventory.json): slack of the 20 Nov store over today's store is 5-25 for 131 of 132
  (median 12); 25 Nov public (first history version) median 6, 96 of 132 in 5-25.

| puzzle | start (20 Nov) | today | slack | bits | targets | family |
|---|---|---|---|---|---|---|
| scored_0057 | 213 | 202 | 11 | 50 | 30 | independent |
| scored_0104 | 227 | 216 | 11 | 50 | 32 | independent |
| scored_0167 | 250 | 233 | 17 | 60 | 29 | independent |
| scored_0269 | 270 | 258 | 12 | 60 | 32 | independent |
| scored_0445 | 230 | 217 | 13 | 50 | 32 | independent |
| scored_0655 | 255 | 240 | 15 | 60 | 30 | independent |
| scored_0698 | 225 | 203 | 22 | 60 | 31 | mixed |
| scored_0771 | 257 | 242 | 15 | 60 | 30 | independent |
| scored_0784 | 218 | 208 | 10 | 50 | 30 | independent |
| scored_0848 | 245 | 236 | 9 | 60 | 28 | independent |
| scored_0859 | 218 | 207 | 11 | 50 | 30 | independent |
| scored_0932 | 226 | 202 | 24 | 60 | 31 | mixed |
Total slack 170.

## Engines (bin/, ignored; built with g++ -std=c++17 -O3 -march=native)
- bin/tw = kaggle/engines/tri/triwalk.cpp as committed (regcheck patch applied, commit 1ef5d7c), copy in src/triwalk.cpp.
- bin/twx = src/twx.cpp: the same file plus `--ev` (stderr line `E t best` at each new best, t = CPU-s since the engine
  was built), `--chk N` (periodic register check every N accepted swaps for programs >= 150 values; 400 = production),
  `--chkiters I` (cheap check iterations, 4000 = production). Without these flags the search is the same code path
  (diff: 6 lines, only cerr output and the two constants made settable).

## Harness
- src/runq.py JOBS 2: <= 2 processes, nice 15, `--cpu --time T`, CPU per job from wait4 rusage (out/*.cpu).
- src/summ.py PREFIX...: recovered = start - final best per run, rollbacks (back), strong calls, swap/s.
