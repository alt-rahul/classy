# Round 11 xcone: cross-cone scan on triwalk plateau variants (kill test)

## Provenance and licence
- Scan: `cascade_horner3_standalone.cpp` from the public Kaggle notebook xinzex/santa-2026-cross-cone-cascade-lb-125-061
  (version 2). Licence: Apache 2.0, Kaggle default for public notebooks (the API shows no explicit licence field).
  Its ValueSetEngine follows goodpjw2008's triwalk (Apache 2.0). The notebook JSON was parsed with `python3 -I`; only
  cell 6 (the C++ source, as text) was used. No notebook code was executed; it was not given network access.
- `nbx/` holds the notebook's cells as inert text (`cellNN.md`, `cellNN.py.txt`, the C++ as `cascade_horner3_standalone.cpp.txt`).
- `src/xcone.cpp`: the notebook's C++ verbatim (OpenMP include dropped) above a new driver (ours): one thread,
  deterministic, takes programs (P blocks) or value-set variants (`id tag n v1..vn`), counts equal-length rewrites,
  logs every strict gain with its set and, if it fits 48 registers, a C++-verified program.
- `src/tw_dump.cpp`: copy of `research/round10/learn/tw_inst.cpp` (same search) plus `--dump/--dump1/--dgap/--dmax`
  (dumping uses no random numbers, so the walk is unchanged).

## Method
- Positive control (`pc/`): scored_0799 at 218 from store snapshot 4ff875d.
- Puzzles (`pick.json`, `src/pick.py`, seed 20261207): 50 'rand' + 50 'pure' by kaggle/queues.py pclass, current store programs.
- Variants (`src/run.sh`): stock triwalk moves (`--rb 0.85 --deep 0.4`), dump the set at cost == best every >= 2,000
  accepted moves (max 50, <= 45 CPU-s per puzzle), and at best + 1 (secondary).
- Deviation from "stock settings": the stock schedule (up-move probability 0.02 -> 0.0005) heats the walk to best + 2..13
  and it does not return; at-best variants were 1-8 per CPU-minute in pilots (`pilot/`), and at the schedule floor
  (0.0005, cap 2) about 15 per puzzle in 60 CPU-s (first 10 puzzles, `var_p05/`, `scan_p05/`). The rebuild move's
  +1 allowance (cap 2) is what lifts the walk, so the main run holds the up-move probability at 2e-5 with cap 0: the
  walk then stays on the best plateau (consecutive dumps differ in 10-16 values).
- Scan: notebook settings (min-mffc 6, cap 40). Each variant gets one DAG (one random derivation per value from the
  engine's guided closure); the store-program scan gives the same cone density through either path.

## Results (7 Dec 2026)
Verdict: KILL. 0 strictly shorter programs from 4,477 at-best variants (4,305 distinct) plus 3,012 best + 1 variants;
the scan never even produced a candidate on them. 0 per CPU-h (main run 1.02 CPU-h) vs ~0.3 per CPU-h for triwalk.
- Positive control: scored_0799 218 (4ff875d) -> 217, valid (src/validate.py), identical to the store's 217
  (-6 values incl. helper 192,838, +5 incl. 15,379). Through the variant path (value set, random derivations): 10 of 10.
- Whole-frontier control (`front/`, 4ff875d, 1,000 programs, 127 CPU-s): 241 programs with a cone >= 6, 971 cones,
  395k outer reductions, exactly 1 inner candidate in total (scored_0799) and it is the hit. So "1 per 1,000" is
  "1 candidate per 1,000 programs"; the scan is an exact-coincidence filter (C = (Q +- r1) / B in K u D1(K)).
- Main run (`var/`, `scan/`, `summ_main.txt`): rand 2,206 at-best variants (median 18 values differ from the store set),
  3,595 cones, 1.49M outer reductions, 0 candidates; pure 2,271 variants (median 6 differ), 0 cones (no pure target has
  an exclusive cone of >= 6 nodes, also on the store programs). best + 1: 1,729 cones, 0 candidates. Equal-length
  rewrites 0. CPU: generation 3,334 s, scan 334 s.
- First attempt (`var_p05/`, 10 rand puzzles, cap 2, pu 0.0005): 147 + 520 variants, 689 cones, 0 candidates.
- Sensitivity (`sens/`, min-mffc 4, 10 at-best variants per puzzle): 980 variants, 5,080 cones, 2 candidates
  (1 equal-length rewrite, 1 identity), 0 strict. Store programs at min-mffc 4: 518 cones, 0 candidates.
- Why: plateau variants keep a median 90% (rand) and 94% (pure) of the frontier's values (min 80%), so K u D1(K) and its arithmetic
  coincidences barely change; the frontier itself had no candidate on these 100 puzzles.
- Total CPU of this test including pilots and controls: ~1.4 h. Nothing written to store/; `found/` is empty.
