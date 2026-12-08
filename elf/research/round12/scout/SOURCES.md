# Third-party sources (round 12 scout, 7-8 Dec 2026)

All downloads are untrusted data in `dl/` (git-ignored), one folder per source, pulled with plain curl from the Kaggle
API (kernels/pull, datasets/download). Nothing was run from a notebook; only engine sources read in full were compiled
(as copies in `src/`). Licences: public Kaggle notebooks carry Apache 2.0 (Kaggle default); dataset licences are from the
Kaggle API listing (`dl/list/`). Nothing on the skip-lists in src/refresh_public.py was used (no nagiss, no
ag-santa2026-exp8d, nothing naming Ebrahimzadeh). "Other" / "Unknown" licensed datasets were not downloaded.

## Used in code (compiled or ported)
| source | licence | URL | used as |
|---|---|---|---|
| Victor Barbarich, notebook "three free points - fit it into 48 registers" v120, cell 13 (`lns.cpp`, LNS v3) | Apache 2.0 | https://www.kaggle.com/code/viktorbarbarich/three-free-points-fit-it-into-48-registers | `src/vb_lns_v3_orig.cpp` (verbatim), port `src/vblns.cpp` |
| Raunak Dey, dataset `raunakdey07/santa-2026-solver`, `elf_lns.cpp` | Apache 2.0 | https://www.kaggle.com/datasets/raunakdey07/santa-2026-solver | `src/elf_lns_orig.cpp` (verbatim), port `src/elflns.cpp` |
| goodpjw2008 triwalk (our production port `kaggle/engines/tri/triwalk.cpp`) | Apache 2.0 | https://www.kaggle.com/code/goodpjw2008/santa-2026-triwalk-live-annealing-lb-125-041 | reference arm `src/tw_prod.cpp` (copy) |

| rajakalavala, notebook "Santa 2026: fitting a value set into 48 registers" v1, cell 1 (`fit.cpp`) | Apache 2.0 | https://www.kaggle.com/code/rajakalavala/santa-2026-fitting-a-value-set-into-48-registers | `src/fit_rk_orig.cpp` (verbatim), `src/fit_rk.cpp` (2-line attribution header added), driver `src/fitrun.py` (ours) |
| Atakan Aldemir, optimizers from notebook "Santa 2026 / Joint Recipes for Large Puzzles" (elf_multiplier_frontier.cpp and its include chain: elf_multiplier_lanes, elf_whole_graph, elf_global_schedule, elf_window, santa_factor64.h; also elf_interface_closure.cpp chain), as redistributed unchanged by goodpjw2008 in dataset `goodpjw2008/santa-2026-dag-lns-programs` (folder atakan_optimizers/, with NOTICE.md) | Apache 2.0 (notebook and dataset) | https://www.kaggle.com/code/atakanaldemir/santa-2026-joint-recipes-for-large-puzzles ; https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs | `src/atakan/` (verbatim copies + NOTICE.md), built as `bin/frontier`, `bin/closure`; plateau driver `src/atkwalk.py` (ours) using goodpjw2008's three schedule21 frontier profiles |
| goodpjw2008, dataset `santa-2026-dag-lns-programs` (atakan_driver.py, schedule21.sh, loop.sh, ladder.json read as data) | Apache 2.0 | https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs | profiles for `src/atkwalk.py`; nothing run |

## Read (scouting), not compiled
| source | licence | URL |
|---|---|---|
| viktorbarbarich/search-animated-in-3blue1brown-style-125-042 (notebook) | Apache 2.0 | https://www.kaggle.com/code/viktorbarbarich/search-animated-in-3blue1brown-style-125-042 |
| viktorbarbarich/santa-2026-best-programs-explained (dataset; listing only) | CC0 | https://www.kaggle.com/datasets/viktorbarbarich/santa-2026-best-programs-explained |
| viktorbarbarich/santa-2026-value-graph-lns-programs (dataset; listing only) | CC0 | https://www.kaggle.com/datasets/viktorbarbarich/santa-2026-value-graph-lns-programs |
| sefacicek46/santa-2026-hyperwalk-pollard-rho-lb-125-042 (notebook) | Apache 2.0 | https://www.kaggle.com/code/sefacicek46/santa-2026-hyperwalk-pollard-rho-lb-125-042 |
| sefacicek46/santa-2026-beam-dict-open-frontier-lb-125-042 (notebook, beam_dict C++ in cell 4) | Apache 2.0 | https://www.kaggle.com/code/sefacicek46/santa-2026-beam-dict-open-frontier-lb-125-042 |
| sefacicek46/santa-2026-hyperwalk-programs-127988 (dataset: hyperwalk.cpp, mega_lns.cpp, rb_wrs.cpp, co_beam.cpp) | Apache 2.0 | https://www.kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988 |
| avazaku/elf-calc-live-range-compactor (notebook) | Apache 2.0 | https://www.kaggle.com/code/avazaku/elf-calc-live-range-compactor |
| ozertuu/santa-2026-sota-portfolio-lb-125-040 (notebook; its dataset has licence "Unknown": not downloaded) | Apache 2.0 | https://www.kaggle.com/code/ozertuu/santa-2026-sota-portfolio-lb-125-040 |
| boruikang/santa-2026-live-intel-frontier-lb-125-042 (notebook) | Apache 2.0 | https://www.kaggle.com/code/boruikang/santa-2026-live-intel-frontier-lb-125-042 |
| ghazarosbarseghyan91/santa-2026-verified-merge (notebook: hub.py, d3.py, group.py, d4run.py, lns.py, regpress.py, fitseat.py, d4.cpp, copies of triwalk.cpp and fit.cpp) | Apache 2.0 | https://www.kaggle.com/code/ghazarosbarseghyan91/santa-2026-verified-merge |
| alexchilton/rudolph-the-red-nosed-register-allocator (notebook: rudolph beam + Belady allocator, polish.cpp) | Apache 2.0 | https://www.kaggle.com/code/alexchilton/rudolph-the-red-nosed-register-allocator |
| johntaylorai/santa-2026-gpu-io (dataset: cpp/*.cpp incl. vb_lns.cpp, vb_lns_v3.cpp, sin_lns.cpp, alg_refactor.cpp, mitm_cone7.cpp, pebble48_flex.cpp, triwalk2.cpp) | CC0 | https://www.kaggle.com/datasets/johntaylorai/santa-2026-gpu-io |
| sid0sid, santiagozazo, kalidenaiarys, masakane, kindasomethin, mzishran, ranjeet258 (x2), jazivxt, gourabr0y555, zhurunda, chenshiyo, raunakdey07, eldlabl0, mohammedhasanabdulla (notebooks, markdown skimmed) | Apache 2.0 | https://www.kaggle.com/code/<owner>/<slug> (refs in NOTES.md) |
| atakanaldemir/santa-2026-joint-recipes-for-large-puzzles (notebook v56: program tapes only, no source; markdown read) | Apache 2.0 | https://www.kaggle.com/code/atakanaldemir/santa-2026-joint-recipes-for-large-puzzles |
