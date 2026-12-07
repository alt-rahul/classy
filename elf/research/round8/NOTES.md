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

## 7 Dec: profile of the production settings, and the shipped radix sort

Deterministic harness: `tw_ref.cpp` = the public triwalk plus `-DVIRT` (a virtual clock: every now() call advances 100 us),
so two builds can be compared byte for byte (stdout plus the full --verbose stats) at a fixed amount of work.

- Production args (`--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`), callgrind (AVX2 build, VIRT): tryRemove 47%,
  rebuildMove 46%, of which ~30% of all instructions is one std::sort of S1(K) (~80k values) in the deep step.
  Real time, 20 s: rebuildMove 33% (0001), 16% (0879), 33% (0670); deep step 13.5% / 3% / 13.5%.
- tryRemove anatomy (`tw_inst2.cpp`): 98.5% of calls fail, and at a failure almost the whole dependent set stays lost
  (0001: 86.6 of 87.6). Single-value failure certificates catch only ~1% of failures. Caching per-state results would
  hit only 30-43% of the main-loop calls (state changes every ~4 proposals at the production settings). Worth ~10% at
  most; not done.
- Shipped: `radixSort` (LSD, 11-bit digits) replaces the deep step's std::sort in `kaggle/engines/tri/triwalk.cpp`
  and `twspare.cpp`. Byte-identical outputs and stats on 0001 / 0670 / 0879 for triwalk and both twspare arg sets.
  Speed: +2-10% (VIRT wall), ~+9% expected on puzzles where the deep step is busy.
- Verdict: a 2x with identical behaviour is not available cheaply; the remaining cost is spread over the removal test
  and the S1 construction. Stopped here (user: do not focus only on optimisation).
