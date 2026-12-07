# W7: public MS/MS libraries the 0.527 fork does not read

Status 2026-12-07: done, time-boxed. Verdict: the fork plus train already cover nearly every free public LC-MS/MS
library. On the 400 visible test molecules the new rows give 0 rank-1 changes (6 strong matches, all rejected by the
fork's own 15 ppm mass check). No GPU kernel was pushed. The cell and the private dataset exist so the arm can ride in a
stacked final, but on this test it is a no-op.

## 1. How the fork matches libraries

Decoded statically from data/external/kaggle_notebooks/kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12.ipynb.
Nothing third-party was executed.

- **Engine 1** (frozen 0.465 base, cell 6, casmi.engine of the v4g assets) scores each candidate by entropy
  similarity against the train spectra. The search uses the same polarity and a neutral-mass window. The train spectra
  are extended with the NP knowledge table's 751 external spectra (469 keys, all train structures). The maximum over
  candidates is `library_max` in frozen_candidate_evidence.parquet. The library structure enters the base list
  through Engine 1's ranker features.
- **Gates on library_max**:
  - 0.90 or more (EXTLIB_LIB_TAU) shields rank 1 from ExtLib, N1C, APRIOR and the provenance stage.
  - 0.825 or more defines the non-weak group in STRAT (cell 37, `_weak_group`) and the VT notrestpos stratum.
- **ExtLib overlay** (cell 17, `_apex_extlib_overlay`, "Stage 7").
  - Libraries:
    - Source A: taeyangg4/casmi26-extlib-gnps-full. Rows whose source_library names NIST are dropped. That leaves
      198,464 references, 194k of them from the GNPS multiplex synthesis library.
    - Source B: samartalwar MassBank harmonised minus `is_casmi_subset`. Every row is treated as [M+H]+ or [M-H]-. This
      adds 124,160 references.
    - Source C (nakhun ext2) is disabled.
  - Query: every test spectrum (the competition test.parquet, all 400 molecules even in the commit), with peaks at or
    below precursor + 0.5.
  - Matching:
    - Precursor window of 10 ppm + 0.002 Da, same polarity.
    - sqrt-intensity cosine with greedy one-to-one matching at 0.015 Da.
    - At least 4 matched peaks. The best match over all of a molecule's spectra is kept.
    - The match's exact mass must be within 15 ppm of the query's neutral mass.
  - Promotion:
    - Cosine 0.80 or more: the match goes to rank 1 and the old rank 1 to rank 2 (moved if already in the list,
      otherwise inserted, then cut to 25).
    - Cosine from 0.72 to 0.80: rank-2 hedge.
    - Keys are tautomer-canonical InChIKey14.
  - Later stages (P5, FR325, APRIOR, UNIQ, NPX, E180X, VT, e160, STRAT, swap) still act on the list.
  - In the commit smoke run it made 0 hits on 400 molecules.
- **Fork structure set**: 426k unique InChIKey14, made of train (275,775), Source A (142,525 not in train) and Source
  B (7,927 not in train). A structure is NEW when neither its InChIKey14 nor its metric key is in that set.

## 2. Inventory

NP means the structure is in COCONUT, LOTUS or NPAtlas. "New" means new against the fork's structure set.

| source | URL / id | licence | size, modes, instrument | new vs fork | new NP | verdict |
|---|---|---|---|---|---|---|
| MoNA export (casmi-extlib v1, NIST-flagged and in-silico records removed) | mona.massbank.us/downloads | CC BY 4.0 (MoNA default), some CC BY | 8,899 MS2 rows after staging; both modes; mixed (Orbitrap, QTOF) | 1,930 | 404 | in the dataset; the NP part is mostly acyl-CoAs, dipeptides and DNA adducts (about 20 real NP library records) |
| GNPS libraries (casmi-extlib v1; GNPS2 export of 2026-03-29, nothing newer exists) | external.gnps2.org/gnpslibrary | CC0 | 3,980 rows | 70 | 24 | in the dataset |
| MassBank (casmi-extlib v1) | github.com/MassBank/MassBank-data | CC BY / CC BY-SA | 5,251 rows; Eawag, BAFG, MSSJ | 114 | 6 | in the dataset |
| MassSpecGym 1.5 | huggingface.co/datasets/roman-bushuiev/MassSpecGym | MIT | 3,411 rows | 29 | 17 | in the dataset |
| MSnLib v8 (Zenodo 21105617; 24776847 is a derived MS1-window copy) | zenodo.org/records/21105617 | CC BY 4.0 | 444 rows | 17 | 1 | in the dataset; train's pluskal_ms2 already covers it |
| Enveda-180 Zenodo out-of-train extras | casmi-extlib v1 `extlib_enveda180` | CC BY 4.0 | 68,379 rows; Bruker timsTOF Pro 2 | 3,161 (1,922 after filters) | 0 | in the dataset; drug-like; the bank is built from it (392 of 400 bank molecules), so the bank cannot measure it |
| MS-DIAL MSP kit VS19 (BMDMS-NP, MassBank, Vaniya-Fiehn, GNPS, PlaSMA, ReSpect) | zenodo.org/records/13261737 | CC BY 4.0 | 367,674 rows (16,202 structures) | 80 (5 after filters) | 6 | in the dataset |
| Enveda labdanes (J. Nat. Prod. 2026) | zenodo.org/records/20772997 | CC BY | 6 spectra | 0 after filters (train structures, [2M+H]+, or unresolved names) | 0 | staged, nothing kept |
| BMDMS-NP via MoNA | MoNA download | CC BY | 2,578 structures; ESI-Orbitrap | 12 | 0 | no gain |
| HMDB via MoNA | MoNA download | HMDB terms | 2,367 structures; QQQ, GC, EI; no precursor | 43 | 32 | unusable: no precursor |
| TIMS-Bench (Enveda + UCSD) | zenodo.org/records/20816379 | open | 7,219 + 290 spectra | 0 | 0 | no gain (FABLE_INTEL M8) |
| RIKEN PlaSMA / ReSpect | MS-DIAL kit, train `riken` | CC BY | | 0 | 0 | already train |
| NIH NPAC / NCATS NP | GNPS NIH libraries, MSnLib nihnp | CC0 / CC BY | | 0 | 0 | covered |
| MetaSci MSV000101494 (Thessaloniki ring trial, timsTOF Pro 2) | massive.ucsd.edu MSV000101494 | MassIVE public | 165 MetaboScape CSVs + 163 MGF; 117 CSVs read: 610 annotated features, 460 names (exposome standards such as carvone, adrenaline, carnitine) | not finished | | NOT included: MassIVE rate limits (HTTP 429) kept the download under 50 % inside the time box; the names are common metabolites that train almost certainly has |

Union of the sources in the dataset, without the multiplex-only and Enveda-only structures: about 2,160 new
structures, about 450 of them in NP databases (about 100 to 150 truly NP-like).

## 3. NIST provenance rule

The host rule allows any free public data except NIST and anything derived from it. GNPS-NIST14-MATCHES is
host-approved.

How it was checked:

- **Every row**: a provenance text is built from sub-library, record id, licence, instrument, comments, authors and
  MoNA tags. The row is dropped when the regex `\bNIST` (case-insensitive) matches it, unless the text names
  GNPS-NIST14-MATCHES. This is `nist()` in scripts/build_libswap.py; casmi.extlib `nist_flag` is the same rule.
- **casmi-extlib v1**: built with that flag, so 0 rows were dropped again at build time.
- **MS-DIAL VS19**: no record mentions NIST. Its sub-libraries are listed in the table.
- **Fork's own Source A**: its NIST-named rows are also removed before the novelty test, as the fork does.

## 4. The dataset and the cell

- **Dataset**: PRIVATE Kaggle dataset `casmi26-libswap` v1 (READY, 3.6 MB), built by scripts/build_libswap.py.
  - 11,861 spectra of 4,041 new structures: enveda180 1,922, mona 1,886, massbank 114, gnps 70, massspecgym 29,
    msnlib 17, msdial_vs19 5.
  - 450 of the structures are in NP databases.
  - Drops by filter are recorded in build_info.json. The two largest are 430,585 rows already in the fork by
    InChIKey14 and 912 by metric key.
  - Files: libswap_meta.parquet, libswap_offsets.npy, libswap_mz.npy, libswap_in.npy, libswap_structures.parquet,
    build_info.json.
- **Cell**: scripts/libswap_cell.py, cell id `w7-libswap`.
  - It repeats the Stage 7 search with the fork's constants (0.80 / 0.72 / K 4 / LIB_TAU 0.90 / 15 ppm).
  - It searches the union of Sources A + B and the new rows (A + B are loaded lazily, only when a new-row match passes
    the gate). It acts only when the union's best match comes from the new rows, which is what the fork would do if
    the new rows were appended to its library.
  - Commit run: dry run, writing libswap_dryrun.csv.
  - Rerun: backs up submission_pre_libswap.csv, then replaces submission.csv atomically.
  - Audit: libswap_audit.json, with one record per strong match.
  - Errors: an error raises in the commit; in the rerun, submission.csv is kept.
- **Builder**: scripts/make_swaplib.py.
  - `add_libswap(nb)` inserts the cell before the proof cell.
  - `add_dataset(sources, owner)` adds the dataset.
  - `notebook` writes dist/kaggle/swaplib/casmi26-0527-swap-lib.ipynb (swap notebook + cell at index 40, 42 cells).
  - `offline` runs the cell on local files.
  - The builder never pushes a kernel.
- **Tests**: tests/test_libswap_cell.py (8 tests).

## 5. Measurements (offline, the cell itself via `make_swaplib.py offline`)

| query set | lists | new-row actions | detail |
|---|---|---|---|
| visible test (data/raw/test.parquet, fork smoke submission and evidence) | 400 | 0 rank-1, 0 rank-2 | 6 strong matches (cos 0.78 to 0.97), all mass-rejected |
| bank_np (250 np-examples, truth at rank 1; every new-row action would be a false positive) | 250 | 0 | 1 strong match (MassSpecGym, cos 0.905) lost to Source B (0.906); with the union rule off it would be 1 FP |
| bank v1 (Enveda queries, truth at rank 1; sanity only, same spectra as the Enveda-180 rows) | 400 | 0 changes | 390 already_rank1, 1 already_top2, 1 mass-rejected: the matcher finds true structures |

Source A peaks are not on local disk (only ext_meta.parquet), so the offline A + B comparison used Source B alone. With
Source A, the action count can only stay the same or fall.

The commit count of a pushed arm would be 0 by construction: the commit queries the same 400-molecule test.parquet. The
rerun count would also be 0 if the hidden test holds the same spectra.

Observation, not pursued: the 6 mass-rejected test matches are near-identical Enveda-180 spectra with the same
precursor to 4 decimals.
- In five of them the Enveda-180 record annotates the ion as [M-H2O+H]+ of a structure 18.011 Da heavier than the test
  molecule.
- In the sixth (m_d1ecad) it annotates the ion as [M+NH4]+ of a structure 17.027 Da lighter.
- The test molecules are m_1b1573, m_3ba5ce, m_5da1ef, m_6ebcf9, m_bda18e and m_d1ecad.
- These look like co-pooled annotations of one feature. They say nothing direct about the test structure.

## 6. Scratch (not durable)

/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/w7 holds:
- the decoded fork sources (fork_src/);
- the staging scripts (code/);
- out/fork_keys.parquet and out/extlib_v1_new_vs_fork.parquet;
- staged/msdial_vs19.parquet;
- the dataset build (libswap_v0/);
- the offline runs (off_test/, off_np/, off_b1/);
- the untrusted downloads (dl_untrusted/).
