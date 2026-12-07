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

## 7 Dec (2): hot-path speed-ups with identical outputs, partly ported from johntaylorai's triwalk2.cpp

`kaggle/engines/tri/triwalk.cpp` and `twspare.cpp` now do the same work about 2x faster. Behaviour is unchanged: the
rng call order, the iteration orders, the outputs and the --verbose stats are all the same. Work files are in
`research/round8/port/`. `triwalk_new.cpp` and `twspare_new.cpp` there are the shipped files. `build.sh`, `equiv.py`
and `bench.py` are the harness, `gen_twspare.sh` derives twspare, and `prof_patch.py` adds rdtsc section timers.

Ported from johntaylorai/santa-2026-gpu-io `triwalk2.cpp` (CC0). Only its pure speed-ups were taken. Its new search
moves (depth-3 64-bit chains, the Euclidean check, the coalition bridge) are not used.
- The 2^21-bit `bits_` bloom filter is reset sparsely. Only the 512-byte blocks that were written get cleared, where
  every rebuild used to assign all 256 KB. The S1 hash table is now also cleared by dirty block. The original
  cleared it slot by slot from a list of positions.
- Each S1 put computes one hash. The bloom bit and the table slot both come from the same `hsh`.
- rebuildMove's scratch buffers (`Rm`, `qu`, `added`, `undo`, `Wn`) are members reused across calls. So is pruneAll's
  list.
- annealOrder's `users` lists are member arrays cleared on each call. initSchedule's flags are stack arrays.

Ours:
- **tryRemove fast path.** Whether u can be removed does not depend on the order in which lost values are
  re-derived, because the re-derived set is a least fixpoint. So the yes/no answer is computed without regard to
  order:
  - The lost set comes from `kids` lists: the values whose support triple contains v. Every support change goes
    through `setSup`, which keeps these lists current.
  - Re-derivation uses partner pairs stored next to each `inc` entry (the other two members of the triple).
  - The first 4 entries of each list are stored inline and padded with a sentinel value that is always lost, so
    short lists need no branches.

  98% of calls fail and return at this point. On a success the original algorithm reruns, so the order of `ns` is
  unchanged, and so is every later rng call. The original's phase 1 now reads support masks: bit p of `smask[t]` is
  set iff triple t supports its p-th member. A `-DCHECKFAST` build checks on every call that the fast answer equals
  the original's.
- **Division-free exact divisibility tests.** Each value keeps a Granlund-Montgomery modular inverse in `avd`,
  parallel to `av`. These replace divisions in enumerate, pairs, the S1 build and the deep chains. The test
  `x <= L / a` is replaced by a 128-bit product test.
- **S1(K) build.**
  - The hash table is sized from |K|: 2^12 to 2^19 slots, growing at 5/8 load. It keeps the original's
    196,608-value cap from the 2^18-slot table. `s1` keeps insertion order, so the table size cannot change any
    output.
  - Each row of candidate values is hashed first, and the bloom and table slots are prefetched 16 puts ahead.
- **Pair table.** Entries are packed as (key, count, position) and prefetched 8 values ahead in `pairs`.
- **Deep step.** The stride loop over `sorted_` moves a monotone pointer instead of running a fresh lower_bound for
  each B. It also stops at B > X or at 20,000 checks. Neither stop changes anything, since the original did no
  further work in either case.

Equivalence. Built with `-DVIRT`, a virtual clock where every now() call advances 100 us, so both builds do equal
work. stdout plus stderr with --verbose were compared byte for byte against c25dca7 + VIRT.
- Matrix: 3 inputs (0001, 0670, 0879) x seeds 1-4 x these arg sets:
  - triwalk a0 = `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`;
  - triwalk a1 = `--cap 2 --T 0.2 --rb 0.85 --deep 0.4`;
  - twspare a0 = `--spare 30 --shrink 0.2 --rb 0.6 --deep 0.2`;
  - twspare a1 = `--spare 40 --shrink 0.3 --rb 0.85 --deep 0.4`;
  - twspare run with the triwalk a0 args.

  Results: 60/60 identical. The CHECKFAST build also gives 60/60, with no fast/exact mismatch. The static
  x86-64-v2 build (the dataset's `.static` fallback), seed 5: 15/15 identical. Runs 3x longer (--time 6), seed 7:
  15/15 identical.
- `gen_twspare.sh` generates twspare_new.cpp mechanically: the reference twspare plus the triwalk diff. Its
  spare-mode difference from triwalk is the same as before.
- With -Wall -Wextra the only warnings are the same 5 -Wmisleading-indentation as in the original. A plain
  `g++ -std=c++17 -O3 -march=native` build prints nothing.

Speed. Measured with `bench.py`: VIRT --time 2, seed 1, ref and new interleaved, 5 reps, median wall time and median
CPU time. Load on the machine was 6-7 on 4 cores, so absolute times are inflated, but the wall and CPU ratios agree.

| engine | args | 0001 wall / cpu | 0670 wall / cpu | 0879 wall / cpu |
|---|---|---|---|---|
| triwalk | a0 (production) | x1.96 / x2.00 | x1.82 / x1.83 | x2.29 / x2.30 |
| triwalk | a1 (cap 2) | x2.00 / x1.94 | x2.04 / x2.06 | x2.22 / x2.20 |
| twspare | a0 (spare 30) | x1.93 / x2.07 | x2.21 / x2.12 | x2.05 / x2.09 |
| twspare | a1 (spare 40) | x2.09 / x2.00 | x2.43 / x2.40 | x2.38 / x2.16 |

The median over the cells is x2.02 for triwalk and x2.15 for twspare (wall time). An earlier 5-rep run gave x1.71
to x2.33, with medians x2.02 and x2.09. Real-clock runs therefore make about 2x as many proposals per second.

Section profile (rdtsc). 0001, triwalk a0, Gcycles, median of 6 interleaved runs on the loaded machine.

| section | ref | new | speed-up |
|---|---|---|---|
| whole run | 13.2 | 6.8 | x1.95 |
| tryRemove | 7.3 | 1.8 | x4 |
| S1 build | 2.9 | 2.3 | x1.3 |
| deep step | 1.3 | 1.1 | x1.2 |

The S1 build is memory-bound at about 25-30 cycles per put, and it suffers most from the shared L3. On a quieter
machine it went from 3.19 to 1.65 Gcycles. In the new build, tryRemove is about 26% of the run, the S1 build about
34% and the deep step about 16%.

How the gain splits between the port and our own changes: the first candidate measured x0.99 on 0001 and x1.08 on
0879. That candidate had the four ported ideas plus the division-free tests, the support masks, the packed pair
table and the lower_bound change. So nearly all of the 2x comes from the tryRemove fast path and the S1 table
sizing and prefetch.

Measured and dropped:
- other radix digit widths;
- a bucketed 4-slot S1 probe;
- branch-free S1 row generation;
- branch-free enumerate;
- other prefetch distances.
