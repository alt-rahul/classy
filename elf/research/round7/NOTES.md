# Round 7 - fresh lineages (27 Nov, 22:20-23:10 UTC)

Question: does a from-scratch program lineage (cons7 build, no frontier values) polished with triwalk reach the public
frontier on weak-frontier (high residual z) puzzles? wilan's public write-up reports about 1 in 25 fresh build+polish runs
below their best and new program sources as the main step source.

- deep.py (build + 300 s triwalk chunks, cycling configs):
  * scored_0879 (multiplicative, frontier 99, top z): cons7 137 -> 104 (5 min) -> 102 (10 min), then flat at 102
    (+3.0%) until 35 min.
  * scored_0670 (mixed, frontier 165): 194 -> 190 -> 189, flat at +14.5% after 15 min.
- sweep.py (build + one 240 s polish), top-z multiplicative: 0563 +13.4%, 0078 +8.2%, 0225 +16.5%, 0872 +4.1%.
- Verdict: fresh lineages stay in their own worse basin (3-16% above). Dead as a lever with these tools; arm B of
  the TPU portfolio was cut to a diversity probe.
- anat.py (frontier anatomy, independent 40-bit scored_0010, 174 ops, 31 targets): 23 small values, 79 values at
  16-23 bits (67 of them shared hubs), 41 non-target values at 32-47 bits, 31 targets. Closings: + big 9, + small 11,
  - small 6, - big 3, * 2. The cost sits in the 20-bit layer the products are built from (2.5 ops per target).
