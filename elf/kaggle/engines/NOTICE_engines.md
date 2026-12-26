# Engine sources in this dataset (third-party, Apache-2.0)

- `elfopt.cpp`: value-DAG LNS optimizer by goodpjw2008, from the public Kaggle dataset
  goodpjw2008/santa-2026-dag-lns-programs (Apache 2.0), unchanged. Its design follows the `lns.cpp` of
  prvsiyan's notebook "Santa is not happy" (Apache-2.0), as credited by its author.
- `*.cpp`, `*.inc` (except elfopt.cpp): Wang Jakie's graph-search strategies from the Kaggle notebook
  "Santa 2026 | Arithmetic Recipe Pool and MILP" (Apache 2.0), as extracted in the same goodpjw2008 dataset;
  `anneal_seeded.cpp` / `incremental_seeded.cpp` carry goodpjw2008's one-line seeding edit. See NOTICE_wj.md.
- `programs.csv`: per-puzzle shortest valid programs of our store, mostly public Apache-2.0 / CC0 programs
  (see THIRD_PARTY.md of the project).
- `runner.py`: our driver.
- `anneal_div.cpp`, `incremental_div.cpp` (from kaggle/engines/extra): Wang Jakie's `anneal.cpp` / `incremental.cpp`
  with `improve()` modified by us: donor tapes seed the crossover pool and stay in it, and the archive evicts its
  least distinctive member. The idea follows royalacecat's public "diverse" graph search; the code is ours.
- `elfopt_v.cpp` (from kaggle/engines/extra): goodpjw2008's `elfopt.cpp` plus our `--emit-plateau` option, which also
  prints the last equal-length program of the plateau walk; the runner keeps these as crossover donors.
- `triwalk.cpp` (from kaggle/engines/tri): goodpjw2008's value-set annealer "triwalk", from their public Santa 2026
  work (Kaggle, goodpjw2008/santa-2026-dag-lns-programs and notebooks; Apache 2.0). Run by our runner in
  the elf protocol with goodpjw2008's published annealing flags. Modified by us (marked in its first lines), outputs
  unchanged: an equivalent radix sort in the deep step, and hot-path speed-ups (2026-12-07).
- Speed-up credit: in `triwalk.cpp` and `twspare.cpp`, the sparse reset of the bloom filter, one hash per S1 put, reused
  scratch buffers and flat `users` lists follow johntaylorai's `triwalk2.cpp` from the public Kaggle dataset
  johntaylorai/santa-2026-gpu-io (CC0: Public Domain). Its new search moves are not used.
- `rw_sa.cpp`, `rw_setwalk.cpp`, `santa.hpp`, `search.hpp` (from kaggle/engines/rw): Ross Wade's slack annealing (`sa.cpp`)
  and value-set walk (`setwalk.cpp`) with their headers, from the public Kaggle dataset
  rosswade/santa-2026-elf-calculator-proved (CC0: Public Domain), unchanged except that the two .cpp files are renamed
  with an `rw_` prefix. `setwalk.cpp` credits goodpjw2008's triwalk idea.
- `twspare.cpp` (from kaggle/engines/tri): goodpjw2008's `triwalk.cpp` (Apache 2.0) with a spare-value budget mode added
  by us (`--spare N --shrink S`, after Ross Wade's public description of spare-value annealing); modified file, marked
  as such in its first line. It carries the same speed-ups as `triwalk.cpp`.
- `gpud2.cu`, `gpud2_engine.hpp` (from kaggle/engines/gpud2; run only by the GPU profile `tasks_gpud2`): renamed copies of
  `gpu_d2_triwalk.cu` and `gpjw_engine_ts.hpp` from the public Kaggle notebook by nagendraadisesha (Nagi),
  nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190 (Apache 2.0), which builds on goodpjw2008's triwalk
  (Apache 2.0). The CUDA depth-2 Bloom oracle and its four kernels are unchanged. Modified by us (marked "gpud2 (ours)"):
  the elf protocol in `main` (stdin, `--time`/`--seed`, an R block only when strictly shorter); an exact replay check of
  every program before it counts (at most 48 registers, value limits, all targets); a chain's best replaced only when
  strictly shorter; the schedule refreshed after pruning; a port of our stronger register scheduler from `triwalk.cpp`
  as a fallback; an optional Horner-chain probe kernel (`--horner 1`, X = ((z op b) op a) with a, b start values, z in the oracle's set); a kernel launch
  error check and empty-grid guards; a built-in self-test; and a CPU stand-in for the oracle (`-DGPUD2_CPU_ORACLE`,
  local tests only). `gpud2_build.sh` is ours.
- `gpudeep.cu`, `gpudeep_engine.hpp` (from kaggle/engines/gpudeep; run only by the GPU profiles `tasks_gpudeep_*`): copies of
  our gpud2.cu / gpud2_engine.hpp (nagendraadisesha, Apache 2.0, on goodpjw2008's triwalk, Apache 2.0) with a second,
  deeper meet-in-the-middle oracle added by us (marked "gpudeep (ours)"); `gpudeep_core.hpp`, `gpudeep_oracle.hpp` and
  `gpudeep_build.sh` are ours.
- `mw_twdump.cpp` (from kaggle/engines/mitmwalk; run only by the pydriver profiles `mitmwalk_a` / `mitmwalk_b`):
  research/round11/xcone/src/tw_dump.cpp unchanged and renamed, i.e. goodpjw2008's triwalk (Apache 2.0) with our
  value-set dump option and the speed-ups credited for `triwalk.cpp`. `mw_mitm.cpp`, `mw_sched.cpp`, `mitmdrv.py`,
  `mw_lib.py` are ours (round 19 mitm engine and its driver); `mw_common.py` / `mw_validate.py` are copies of our
  src/common.py and src/validate.py.
- `gcg.cpp` and its headers `avx2.h`, `clock_inc.h`, `common.h`, `deep_inc.h`, `engine.h`, `gc_inc.h`, `repair.h`, `sched2.h`,
  `simd.h`, `walk.h`, with `anneal.cfg` and `reheat.cfg` (from kaggle/engines/slowcool; run only by the profile
  `tasks_slowcool`): fleongg's grand-canonical slow-cooling annealer, from the public Kaggle dataset
  fleongg/santa-2026-slow-cooling-engine-and-programs, version 2 (Apache 2.0; its LICENSE file is kept beside the source
  as `LICENSE`). Unchanged, byte for byte. `slowcool_build.sh` (compiler flags only, `-march` chosen at run time) and the
  driver in `runner.py` (seed schedule, 40% cut, checkpoint resume, reheat, output checks) are ours.
- `cons7.cpp` (from kaggle/engines/cons): our rolling-pool constructor (research/round6/replan); `*.static`: static x86-64-v2 builds of the engines above, used only when a kernel image has no compiler.
