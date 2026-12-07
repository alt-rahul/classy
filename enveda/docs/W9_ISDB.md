# W9: ISDB-RESCUE (ISDB-LOTUS in-silico spectra as a second candidate source), 2026-12-07

Lever 5 of docs/FABLE_GOLD_1207.md (DragonDu, rank 27, 0.540, topic 765672). Verdict: **KILLED at the kill test.**
No notebook was built or pushed; nothing was submitted.

## Asset

- `hemantkumarbk/isdb-np-insilico-msms-library` (CC BY 4.0; ISDB v5.0.0, Zenodo 14887271, on LOTUS): 298,084 CFM-ID 4
  spectra ([M+H]+ and [M-H]-, three energies summed) of 148,935 structures.
- Downloaded file by file (not the 1.1 GB zip) into `data/external/isdb_np/` (gitignored): `isdb_spectra.parquet`
  (225.6 MB), `precursor_index.parquet` (31.8 MB), README, SOURCES, LICENSE, adducts.csv, three build scripts, search_demo.py.
  sha256 of both Parquet files equal the published ones. The 807 MB PubChem key file was not needed.
- The starter notebook `hemantkumarbk/isdb-np-casmi-starter` was read as text only (never run). The dataset README states that
  ISDB added to a top public notebook did not raise the board (0.459 without, 0.450 with).
- Data quirk: 1,046 neg rows store the structure as the anion (charge -1, precursor = anion mass - 1.007276). They are
  over-represented among phenolic / acidic NPs (flavonoids, phenolic acids). The index ships only neutral rows, so a
  plain `precursor_index` lookup never sees them. Our script maps them back to the neutral mass (anion + proton): this
  put 23 more np-example truths in the window (171 -> 194 of 204) and changed no verdict.

## Method (scripts/eval_isdb.py, CPU, about 1 min for all panels)

- Our own code only: `casmi.spectra.clean` / `clean_flat` (PLAN 4.1 defaults) on query and ISDB spectra, and
  `casmi.similarity.entropy_batch` (weighted entropy, tol 0.01 Da).
- Window: ISDB neutral mass within 10 ppm of the query's neutral mass (from precursor m/z and adduct), polarity matched
  (positive adducts against the [M+H]+ spectra, negative adducts against [M-H]-).
- Per molecule: candidate score = max entropy over its spectra; truth rank among the distinct ISDB keys in the window
  (ties count half). The truth matches on the canonical key or the source-file key (and, for validation sets, any DB
  key of its mkey).
- "Typical candidate list": the fork's own bank run does not exist yet, so stored per-molecule results of three of our
  own pipelines on the same molecules (condition C2: the truth's own library spectra masked, truth in the DB) stand in
  for it: r8final (our best), b1_library_prior, b0_npdb_prior (prior only, the weakest list).
- Kill statistic: share of molecules whose truth is NOT in the list's top 25 but IS in the ISDB top 10. Stop under 3%.

## Results (`data/processed/isdb/kill_v2all.json`, per-molecule `kill_v2all_molecules.parquet`)

| panel | n | truth in ISDB | in window | ISDB top-1 | top-3 | top-10 | ISDB-only MRR@25 |
|---|---|---|---|---|---|---|---|
| np-examples (validation NP-TIMS) | 250 | 204 (81.6%) | 194 | 81 (32.4%) | 119 | 162 (64.8%) | 0.427 |
| np-examples (bank_np queries) | 250 | 204 | 199 | 87 | 126 | 165 | 0.450 |
| NP-OTHER (other libraries, C2) | 3,000 | 1,045 (34.8%) | 972 | 299 (10.0%) | 482 | 682 (22.7%) | 0.141 |
| bank (out-of-train timsTOF, drug-like) | 400 | 3 (0.75%) | 3 | 1 | 1 | 1 | 0.003 |

Kill statistic (missing from the list top 25 AND in the ISDB top 10):

| panel | list | n | list misses | misses in ISDB | ...and ISDB top 10 | ...top 3 | ...top 1 | share |
|---|---|---|---|---|---|---|---|---|
| np-examples | r8final / b1 / b0 | 250 | 0 / 0 / 0 | 0 | 0 | 0 | 0 | **0.0%** |
| NP-OTHER | r8final | 750 | 55 | 35 | 8 | 4 | 3 | **1.07%** |
| NP-OTHER | b1 | 3,000 | 527 | 128 | 32 | 16 | 9 | **1.07%** |
| NP-OTHER | b0 (prior only) | 3,000 | 560 | 117 | 35 | 18 | 9 | **1.17%** |
| bank | b1 (misses 98%) | 400 | 393 | 1 | 0 | 0 | 0 | **0.0%** |

Sensitivity (20 ppm, 0.02 Da; `kill_v2_tol02_ppm20.json`): np-examples 0.0%; NP-OTHER 2.27% (r8final, 17 / 750),
1.77% (b1), 1.40% (b0). Every cell is under 3%.

Reading:
- ISDB is a decent stand-alone scorer on the np-examples (rank 1 for a third of them), but even a prior-only list
  already holds every np-example truth in its top 25, so there is nothing for a second candidate source to rescue.
- On the harder NP-OTHER panel, the lists miss 7 to 19% of truths, but about two thirds of those truths are not in
  ISDB at all, and CFM-ID ranks only a quarter of the rest in its top 10. The share stays at about 1%, and the share
  that would reach ranks 3-5 (ISDB top 3) is 0.5%.
- The fork's pool already contains LOTUS (train + COCONUT + LOTUS + PubChem tier), and the fork's lists are stronger
  than b0 / b1. Its share can only be lower. Public value: about 1% of 124 = 1.3 molecules, almost all at ranks
  16-25, so under +0.001.
- The bank is drug-like: 0.75% of its truths are in ISDB. It cannot judge this lever either way.

## Reverse use (ISDB score as a re-ranking feature): not built, parked

- On the np-examples, an ISDB top 1 whose entropy beats the runner-up by >= 0.2 is the truth in 23 of 25 cases, and
  by >= 0.1 in 35 of 43. That is a high-precision vote, but only on easy, high-margin lists that the fork most likely
  already gets right. Its value over the fork can only be read from fork lists with truth.
- Ready for that: `data/processed/isdb/ext_isdb_bank_np.parquet` (and `_bank`, `_np_tims`, `_np_other`): molecule_id,
  key (both ISDB keys of each candidate), score (max entropy). It is the external-scorer format of
  `scripts/eval_bank_all.py --ext isdb=...`. Run it once the casmi26-0527-bank-np fork output exists. Gate: the
  PORTFOLIO bank rule (+0.005 MRR, 90% CI above 0).
- Caveat: the public README of the asset reports a board loss when ISDB was added to a public notebook (0.459 -> 0.450).

## Files

- `scripts/eval_isdb.py` (new): the kill test and the ext-scorer export.
- `data/external/isdb_np/` (gitignored): the downloaded asset files.
- `data/processed/isdb/` (gitignored): kill_v2all.json, kill_v2all_molecules.parquet, kill_v2_tol02_ppm20.json,
  kill_v2_tol02_ppm20_molecules.parquet, ext_isdb_{bank,bank_np,np_tims,np_other}.parquet.
