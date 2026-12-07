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
- `cons7.cpp` (from kaggle/engines/cons): our rolling-pool constructor (research/round6/replan); `*.static`: static x86-64-v2 builds of the engines above, used only when a kernel image has no compiler.
