# vsa engine (kaggle/engines/vsa) - third-party sources and our wrapper

- `vsa.cpp`: moranzavdi's value-set annealer "vsa", from the Kaggle notebook moranzavdi/santa-2026-o-engine-log,
  version 44 (25 Dec 2026), Apache License 2.0 (`LICENSE_vsa`). Unchanged (byte-identical to the notebook cell).
- `vsa_sched.cpp`: moranzavdi's register scheduler `sched.cpp` from the same notebook and version, Apache 2.0.
  Unchanged; renamed only, because the engine dataset is flat and kaggle/engines/leverB already has a `sched.cpp`.
- `vsa_elf.py`, `vsa_build.sh`: ours (round 19 vsapack). The wrapper runs vsa in the elf protocol of
  kaggle/runner.py, hands every shorter value set to the scheduler, checks every program with an exact referee and
  prints the shortest one; the build script compiles both sources as the notebook does (g++ -O3 -march=native,
  -DWW=3..6) and runs the author's self-test mode once.
- The author credits, for ideas only: goodpjw2008's triwalk (value sets with a pair table) and fleongg's slow-cooling
  engine (spare-value annealing, exact droppable sets, near-miss rebuilds, shrinking copies).
