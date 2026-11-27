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
- LNS with constructor repair (lns.py: destroy JC(G) for a random group or the reach set of a random hub, re-plan with
  cons7 over the rest (no liveness) + schedule, accept ties and gains, RANDTIE 0.5 for diversity, triwalk 30 s every
  8 moves), own lineage of scored_0412: 179 -> 177 in 29 moves / 6 min (the gain came from the polish after tie moves).
  Without RANDTIE the ties rebuild identical cones (0-4 values differ from the input).
- Recombination (recomb.py, coordinator request): union of the frontier (172) and our 177/179/181 programs for
  scored_0412 = 339 values, 1648 recipes. Greedy shrink in random orders: 189-236 (200 orders, unbiased); biased toward
  keeping frontier/popular values: 187-221. Greedy shrink on a union of DIFFERENT programs is far worse than either
  parent (it locks in mixed derivations early). CP-SAT (es.solve, 60 s, frontier hint, ub 172): 172 feasible, bound 55.
- LNS from the FRONTIER (the community recipe "re-plan part + short polish"):
  * scored_0412 (172), ties only: 63 moves / 14 min: 38 ties, 25 worse (new = JC+1..+4), 0 gains; 7 polishes found nothing.
  * scored_0010 (174), SA variant (SLACK 1, accept +1 with p 0.25 while within best+2): walks 174-176, every polish returns
    to 174; after 80 moves the current program differs from the frontier in 23 values. 0 gains.
  * Exact recombination of the frontier with 4 drifted 174-lineages (union 207 values, 928 recipes): CP-SAT OPTIMAL 174
    (proved: no shorter program inside the union).
  * scored_0010 final: 169 moves / 42 min: new-JC 0: 109, +1: 40, +2: 12, +3: 7, +4: 1; 10 polishes, all back to 174;
    final drift 30 values. CP-SAT on union of frontier + 9 drifted lineages (265 values): 174 feasible, bound 110 (240 s).
  * scored_0001 (216, 50-bit) SA-LNS: 58 moves / 29 min (28 s per move): new-JC 0: 15, +1: 1, +2: 19, +3: 4, +4: 10, +5..10: 9.
    At 50 bits cons7 is a much weaker repair than the frontier's local structure (most moves lose 2-5 ops).
  * own lineage (0412, 179 start) LNS: 31 moves, 0: 20, +1: 9, +2: 2; 179 -> 177.

## Verdict (27 Nov 21:45)
No variant beat or matched-below the frontier on any benchmark puzzle; nothing came within 2% except as a tie
(LNS walks started from the frontier). Best fresh constructions after short polish: +2.9% (0412: 177 vs 172),
+4.1% (0412 before LNS), +5.7% (0010 pre-polish 184 vs 174), +5% (0001: 227 vs 216). No FLEET_SPEC written (no yield).
The one real constructor gain (cons7: additive recipes + big values in the pool, -6% at 40 bits vs cons5) is reusable for
anyone building programs from scratch (e.g. puzzles without a public frontier), not for beating this one.
