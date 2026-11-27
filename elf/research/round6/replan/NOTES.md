# Round 6 re-plan - running log

Goal: beat the public frontier on the big random-like puzzles by re-planning large parts of a program with a constructor
(cons5 lineage), then a short triwalk polish. 1 core (nice 19), machine shared with other agents (timings are 2-4x the
quiet-machine numbers of round 5).

Files: rp.py (harness: keep-sets, cons driver, triwalk polish, lineage/store), cons6.cpp (= round-5 cons5),
cons7.cpp (cons6 + Hcub/POP selection + additive recipes + big pool), t2.py / t3.py (single runs), rg.py (group re-plan,
variant b), anat*.py / dbg*.py / outl.py (analysis). Lineages: research/round6/lineages.jsonl.
Benchmark (rp.BENCH): i50 0001 0004 0015 0033 0036 0043; i60 0002 0020 0031 0051 0058 0060; i40 0010 0013 0023 0026;
m60 0003 0016 0088 0089 0106 0111.

## Log (27 Nov, from 18:45 UTC)
- Baseline cons6 (= cons5 exact liveness, seeds.py args) on scored_0001 (frontier 216):
  scratch 235; keep first 25% of the frontier (54 values) 227; 40% 236; 60% 234; 70% 239; 85% 232.
  Keeping MORE of the frontier makes it WORSE: the suffix targets cost 6-7 each where the frontier spends ~4.
  scored_0010 (40-bit, frontier 174): 25% prefix 196, +40 s triwalk 190, +6 min triwalk 188.
- Anatomy (anat2.py): frontier private ops per target 2.9 (0001) / 2.0 (0010); constructed programs 3.6-4.0 / 3.3.
  Frontier = 58 toolkit values (reach >= 9) + 62 hubs (reach 2-8, mostly 29-30-bit x-factors and 21-22-bit y-factors,
  built as families X +- toolkit value) + ~3 private ops per target.
- Register liveness is NOT the bottleneck: cons with REGCAP 10000 (pool 226) gives the same 229 ops as exact liveness.
  With a pool of 226 values the cheapest recipe of a 50-bit target still costs 6-7: the frontier's ~4.8 per target comes
  from hubs designed for several targets, not from a large pool.
- POP / Hcub-style selection (cons7 POPMODE=1: index every target's recipes at cost <= min+PD2, score a candidate by
  ops - LAMBDA * summed drop of the other targets' min costs): 232 / 232 / 228 (PD2 1/2/3) vs greedy 227. The index holds
  only ~2 recipes per target at min+1, so the benefit is almost always 0. Dead in this form.
- One-ply lookahead with score = ops + sum of remaining min costs (look=1, kalt 8, W_POT 1): 234 vs 229, 565 s. Dead.
- Suffix diagnosis (85% prefix, dbg2.py): cons missed frontier cones of 2-4 ops because (1) values >= BIG (= min target / 8)
  are excluded from the pool, so targets and big hubs are never operands; (2) there is no additive recipe T = y +- r
  (x = 1 needed 1 in the pool, which is usually not extendable). Fixed in cons7: ADD1 (separate additive pass,
  y in D0..D2 near T) and BIGSHIFT=-1 (all values in the pool).
  * scored_0010 25% prefix: 196 -> 186 / 184 (seeds 1/2): -6%, now +5.7% over the frontier (before polish).
  * scored_0001: 25% 229, 60% 238, 85% 227 (cons6: 227 / 234 / 232). No gain at 50 bits.
- Variant (b) group re-plan (rg.py; remove the joint exclusive cone of a random group G, re-plan G with cons7 over every
  remaining value, schedule with try_emit2 / sched): scored_0001, 18 groups of 2-8 targets: new ops == JC in 9, worse in 9,
  never better. Ties schedule to 216 and a 30 s triwalk finds nothing.
- Seeds: cons7 on scored_0010 gives 186 / 184 / 184 (seeds 1-3; seeds 2 and 3 identical): the exact-mode tie-break
  (min register extension) leaves almost no randomness, so multi-start alone gives little diversity.
- Frontier outliers (outl.py: residual vs a per-class regression on n targets and bits; independent classes have residual
  SD 3.3-3.7 ops, mixed 12-22): top i40 0412 (+7.3), 0754, 0239; i50 0796 (+8.2), 0702, 0647; i60 0808 (+7.9).
  scored_0412: frontier 172, cons7 25% prefix 181 (+5.2%), +40 s triwalk 179 (+4.1%).
- Frontier recipe profile (40-bit 0010): most targets are T = x*y +- r with x, y 20-bit HUBS (reach 2-9, 0 private ops)
  and r a pool value: 2 private ops per target. Random pools never give such exact hits (probability ~1e-5 per target),
  so these hubs are the product of search, not of a construction rule. Exact products T = a*b: 2 per puzzle.
