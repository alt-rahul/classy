# Third-party programs

From round 4 on, `store/best.json` holds public programs merged per puzzle (shortest valid program wins; every program is re-validated by `src/common.check` before it enters the store, tag `pub:<source>`). Sources, all public Kaggle datasets for Santa 2026 - The Elf Calculator:

| Tag | Dataset | File | License | Total |
|---|---|---|---|---|
| pub:gp_frontier | goodpjw2008/santa-2026-dag-lns-programs | public_frontier.csv | Apache 2.0 | 133,990 |
| pub:gp_ours | goodpjw2008/santa-2026-dag-lns-programs | our_programs.csv | Apache 2.0 | 133,986 |
| pub:asterios_ds | asteriospanoras/santa-2026-elf-programs-and-experiments | best_programs.csv | Apache 2.0 | 133,985 |
| pub:rudolph | alexchilton/santa-2026-rudolph-programs | rudolph_programs.csv | CC0 | 133,977 |

| pub:asteriospanoras/<file> | asteriospanoras datasets (newer versions, via `src/refresh_public.py`) | various | Apache 2.0 | - |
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
