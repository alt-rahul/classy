# Round 8 - speeding up the public triwalk engine (28 Nov)

Our triwalk.cpp is byte-identical to the latest public one (goodpjw2008/santa-2026-dag-lns-programs v424, md5 dd2073...).
goodpjw reports their recent gains come from newer, faster private builds, so engine speed is the "build on top" lever.

- PGO (-fprofile-generate/-use, 25 s training runs): prop/s 18,719 -> 18,322 (0001), 60,800 -> 58,927 (0879). Nothing.
- gprof (-O2 -pg): tryRemove 51%, onState 24% (inlined code attributed to callers). Scheduling itself is negligible
  (schedT 0.03 s of 30 s). rebuildMove takes ~40% of the time with --rb 0.85 (rbT 12.2 s / 30 s on 0001).
- tw_fast.cpp: cached clock in the run loop: +5% prop/s (19,399 -> 20,363; 61,584 -> 63,868). The 1.2e9 now() calls
  in the -fno-inline profile were a profiling artifact.
- Verdict: no cheap speed-up; a 2x needs a rewrite of tryRemove / rebuildMove. Deferred until TPU / Kaggle runs show
  triwalk yields positive gains at scale (a 2x then doubles those yields).
