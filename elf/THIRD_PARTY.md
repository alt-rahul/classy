# Third-party programs

From round 4 on, `store/best.json` holds public programs merged per puzzle (shortest valid program wins; every program is re-validated by `src/common.check` before it enters the store, tag `pub:<source>`). Sources, all public Kaggle datasets for Santa 2026 - The Elf Calculator:

| Tag | Dataset | File | License | Total |
|---|---|---|---|---|
| pub:gp_frontier | goodpjw2008/santa-2026-dag-lns-programs | public_frontier.csv | Apache 2.0 | 133,990 |
| pub:gp_ours | goodpjw2008/santa-2026-dag-lns-programs | our_programs.csv | Apache 2.0 | 133,986 |
| pub:asterios_ds | asteriospanoras/santa-2026-elf-programs-and-experiments | best_programs.csv | Apache 2.0 | 133,985 |
| pub:rudolph | alexchilton/santa-2026-rudolph-programs | rudolph_programs.csv | CC0 | 133,977 |

| pub:asteriospanoras/<file> | asteriospanoras datasets (newer versions, via `src/refresh_public.py`) | various | Apache 2.0 | - |
| pub:alexchilton/<file> | alexchilton/santa-2026-rudolph-programs (newer versions) | various | CC0 | - |
| pub:evgendvorkin/<file> | evgendvorkin/santa-2026-arithmetic-program-atlas | various | Apache 2.0 | - |
| pub:fleongg/<file> | fleongg/santa-2026-slow-cooling-engine-and-programs (programs; its engine source is vendored under `kaggle/engines/slowcool/`, see `kaggle/engines/NOTICE_engines.md`) | various | Apache 2.0 | - |
| pub:gamerdsinghvi/<file> | gamerdsinghvi/santa-2026-125020-programs | various | Apache 2.0 | - |
| pub:goodpjw2008/<file> | goodpjw2008/santa-2026-dag-lns-programs (newer versions) | various | Apache 2.0 | - |
| pub:hanifnoerrofiq/<file> | hanifnoerrofiq/santa-2026-elf-calculator-peephole-programs | various | Apache 2.0 | - |
| pub:ishankarnick/<file> | ishankarnick/santa-2026-frontier-programs | various | Apache 2.0 | - |
| pub:johntaylorai/<file> | johntaylorai/santa-2026-gpu-io | various | CC0 | - |
| pub:leoprovorov/<file> | leoprovorov/santa-2026-ice-and-fire-programs | various | CC0 | - |
| pub:ozertuu/<file> | ozertuu/santa-2026-sota-portfolio-programs | various | Apache 2.0 | - |
| pub:prvsiyan/<file> | prvsiyan/santa-is-not-happy-programs | various | Apache 2.0 | - |
| pub:royalacecat/<file> | royalacecat/santa-2026-fusion-frontier-data (by royalacecat on Kaggle; first merged 23 Dec 20:17, 0117, 0268, 0363; no changes made to the programs beyond validation) | submission.csv | CC BY 4.0 | - |
| pub:sefacicek46/<file> | sefacicek46/santa-2026-hyperwalk-programs-127988 | various | Apache 2.0 | - |
| pub:takuyakataiwa22fb055/<file> | takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline (Kaggle display name azusa; 200 instructions saved on 146 puzzles on top of ishankarnick v2360 and ozertuu, per its CREDITS.md; also reached us through ishankarnick frontier v2364+ and goodpjw2008 our_programs.csv, 22 Dec) | various | Apache 2.0 (alexchilton originals CC0) | - |
| pub:viktorbarbarich/<file> | viktorbarbarich/santa-2026-best-programs-explained, viktorbarbarich/santa-2026-value-graph-lns-programs | various | CC0 | - |
| pub:xaxipirulazo/<file> | xaxipirulazo/santa-2026-frontier-lineage-bank (first merged 23 Dec 15:17, 0054) | various | Apache 2.0 | - |
| pub:zhurunda/<file> | zhurunda/santa-2026-verified-frontier-programs | various | CC0 | - |
| pubnb:<owner>/<notebook>/<file> | output files of public competition notebooks (via `src/refresh_public.py`) | various | Apache 2.0 (Kaggle's license for public notebooks) | - |

`src/refresh_public.py` only merges datasets whose Kaggle license is Apache 2.0, CC0, CC BY, CC BY-SA or MIT; datasets licensed "Other" or unlicensed are skipped. Public engine sources used on Kaggle compute are listed in `kaggle/engines/NOTICE_engines.md`.

Re-fetch with `bash src/fetch_public.sh` (needs Kaggle API access), then merge with `python3 src/merge_public.py name=path.csv ...`.
Our own constructor alone scored 162,003 (`submissions/submission_own_162003.csv`).

Search engines run on our private Kaggle compute (sources in `kaggle/engines/`, details in `kaggle/engines/NOTICE_engines.md`):
goodpjw2008's `triwalk.cpp` (Apache 2.0; our copy is modified: equivalent radix sort in the deep step and hot-path speed-ups with identical outputs, 7 Dec), Ross Wade's `sa.cpp` / `setwalk.cpp` / `santa.hpp` / `search.hpp` from
rosswade/santa-2026-elf-calculator-proved (CC0). Lineage sources for the fleet's lineage queue (`kaggle/queues.py`,
`store/lineage_pool.jsonl`): goodpjw2008/santa-2026-dag-lns-programs (`frontier_20nov.csv`, `frontier_22nov.csv`,
`public_frontier.csv`, `our_programs.csv`, Apache 2.0), rosswade/santa-2026-elf-calculator-proved (`previous_public.csv`,
`frontier_snapshot.csv`, `best_programs.csv`, CC0), and our own store of 2026-11-20 (133,862). `kaggle/families.csv`
(puzzle family labels) is from goodpjw2008/santa-2026-dag-lns-programs (Apache 2.0).

Engine speed-ups (7 Dec, `kaggle/engines/tri/triwalk.cpp` and `twspare.cpp`, outputs identical): the sparse bloom-filter reset, single-hash S1 puts, reused scratch buffers and flat `users` lists follow johntaylorai/santa-2026-gpu-io `triwalk2.cpp` (CC0); its new search moves are not used. Details in `research/round8/NOTES.md`.

GPU engine trial (13 Dec, `kaggle/engines/gpud2/`, GPU profile `tasks_gpud2` only): `gpud2.cu` / `gpud2_engine.hpp` are
modified copies of `gpu_d2_triwalk.cu` / `gpjw_engine_ts.hpp` from the public notebook
nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190 (Apache 2.0), itself built on goodpjw2008's triwalk
(Apache 2.0). The GPU oracle is unchanged; our changes (elf protocol, exact program check, strict-best fix, register
scheduler fallback, optional Horner probe kernel, self-test, CPU stand-in) are listed in `kaggle/engines/NOTICE_engines.md`.

GPU deep oracle (26 Dec, round 19, `kaggle/engines/gpudeep/`, GPU profiles `tasks_gpudeep_*` only): `gpudeep.cu` /
`gpudeep_engine.hpp` are copies of our gpud2 files above (so of nagendraadisesha's and goodpjw2008's Apache 2.0 code)
with a second, deeper meet-in-the-middle oracle of ours; `gpudeep_core.hpp`, `gpudeep_oracle.hpp`, `gpudeep_build.sh` are ours.

MITM walk test (26 Dec, round 19, `kaggle/engines/mitmwalk/`, pydriver profiles `mitmwalk_a` / `mitmwalk_b` only): `mw_twdump.cpp` is
`research/round11/xcone/src/tw_dump.cpp` renamed (goodpjw2008's triwalk, Apache 2.0, with our value-set dump option); the rest is ours.

Lineage pool additions (7 Dec, `research/round9/lineages/add_sources.py`; only programs within 1 instruction of our best
and sharing < 70% of values with it): sefacicek46/santa-2026-verified-excess0-lineages-pool (`verified_lineages.csv`,
Apache 2.0), suyongan/santa-2026-elf-calculator-125303-programs (`best_programs.csv`, Apache 2.0),
hillsidecollective/hillside-santa-2026-frontier (`submission.csv`, CC0), johntaylorai/santa-2026-gpu-io
(`v12_*_filtered.csv`, CC0), jtheyogi/santa-2026-apex-lineage-bank (`lineage_bank_50_150.json`, `submission.csv`, CC0).

Research copies (7 Dec, round 11; not used by the fleet): `research/round11/d2/nb/` holds source text extracted from
nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190 and `research/round11/xcone/src/xcone.cpp` /
`research/round11/xcone/nbx/` from xinzex/santa-2026-cross-cone-cascade-lb-125-061 (both public Kaggle notebooks,
Apache 2.0 by Kaggle default; `xcone.cpp` is unchanged apart from a dropped OpenMP include and our own driver).
`research/round11/randlike/` analyses versions of ishankarnick/santa-2026-frontier-programs (Apache 2.0); no
programs from it are stored beyond what the public merge already takes.
