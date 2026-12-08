# Artefacts

Every artefact under `data/` and `models/` (git-ignored, ephemeral container) with what is needed
to check and rebuild it (PLAN.md section 7, "Artefact persistence"). `scripts/run_all.sh` rebuilds
everything in dependency order; `scripts/package_kaggle.py` bundles them into `dist/`.

Columns:
- artefact: short name (e.g. `np.parquet`, `pubchem shard mass_0350`).
- path: relative to the repo root (`enveda/`).
- rows: row count (or array shape).
- size: on disk, MB or GB.
- sha256: of the file (for sharded outputs, of `_index.json`, which lists per-shard hashes).
- how to rebuild: the exact command, its inputs with source URL and date, wall time and cores.

| artefact | path | rows | size | sha256 | how to rebuild |
|---|---|---|---|---|---|
| PubChem tier (120 shards) | `data/processed/db/pubchem/mass_XXXX.parquet`, `_index.json` | 90,719,171 | 2.30 GB | `eca9537a44fbb1336823d37ab6cfb51b27f7e8fcb4fa5f99a850d787220391fa` (`_index.json`) | `nice -n 10 python3 scripts/build_pubchem.py`; PubChem FTP Compound/Extras (CID-Mass.gz 16 Nov 2026, CID-SMILES.gz 17 Nov 2026, CID-PMID.gz 29 Aug 2025, CID-InChI-Key.gz 17 Nov 2026); about 14 min wall, 2 cores, 7 GB RAM; stage `priors` (R3, six more FTP files) adds the prior columns, see the R3 section |
| NP tier table | `data/processed/db/np/np.parquet` | 854,475 | 35.9 MB | `22b2b72c982ea419b33b9354cdfc3a4e7ab1a1a8317ad6ec84b70e2f5b9d4a87` | `nice -n 10 python -I scripts/build_npdb.py` (stages download, headers, table, fp, priors, check; priors needs `build_pubchem.py --stage priors` first); inputs: the 4 raw NP files below, downloaded 2026-11-18; about 10 min wall after downloads, 2 cores, 2.4 GB RAM peak |
| NP tier fingerprints | `data/processed/db/np/np_fp.npy` | (854,475, 512) uint8 | 437.5 MB | `a526ef2081ad323e26960db128e5902f21785bf6eeb882cd5197e3ad5920f9a9` | same command (`nice -n 10 python -I scripts/build_npdb.py --stage fp` alone redoes it, 11.3 min on 2 cores since the InChI round trip, rebuilt 2026-11-18); row-aligned to np.parquet, recipe in the WP2 section |
| NP raw: COCONUT | `data/external/coconut/coconut_csv-11-2026.zip` | 738,793 | 248.0 MB | `74582c17f34ce33ea8ff27ba721a7bcfb654e2521aa94d6d3caf53f19159187a` | `https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv-11-2026.zip` (2026-11 release), `build_npdb.py --stage download` |
| NP raw: NPAtlas | `data/external/npatlas/NPAtlas_download.tsv` | 36,454 | 33.7 MB | `4fa5ce93cf5e271d65649f7f5c40e031b1e3d59144cb50c12c5fc9ee041cc72b` | `https://www.npatlas.org/static/downloads/NPAtlas_download.tsv` (no version in the URL: a later download may differ) |
| NP raw: LOTUS | `data/external/lotus/structure_metadata.tsv.gz` | 555,952 | 95.8 MB | `ceab19657fa362bf72937c92b6a709e13a2377782a2ac705afa1c0f7c037b51a` | Zenodo record 7534077 (2022-09-16), md5 `a791309a82df1d7ac538624f8f7856dc` |
| NP raw: PubChemLite | `data/external/pubchemlite/PubChemLite_CCSbase_20260925.csv` | 469,602 | 225.3 MB | `f1efd923b72a87ea7aa420ae6d71ea26a5b8cc0a0eea0f10d38a6c09ec02d88e` | Zenodo record 22953182 (2026-09-25), md5 `fd1629808c2cf2896acc502e26e352f0` |

## Source notes

Per-source details (actual column names found, download dates, filter counts) go below,
one section per WP.

<!-- WP3:pubchem:start -->
## PubChem tier (WP3)

- Built 2026-11-18T02:18:04+00:00 by `scripts/build_pubchem.py` (git 763e494). Rebuild: `nice -n 10 python3 scripts/build_pubchem.py`; measured 14 min wall (stage 1 8.4 min, stage 2 2.9 min, stage 3 3.1 min; downloads ran at about 20 MB/s), 2 cores, peak RSS 4.2 GB (DuckDB memory_limit 7GB), peak disk about 8 GB of intermediates (stage 1 parquet is deleted after stage 2, stage 2 after the checks). Resumable via `data/external/pubchem/.stage_*`; `--stage 1|2|3|check|cleanup|docs` runs one stage, `--force` rebuilds from scratch.
- Location: `data/processed/db/pubchem/`, 120 shards `mass_0100.parquet` ... `mass_1290.parquet` (shard XXXX holds 10 * floor(mono_mass / 10) = XXXX), plus `_index.json` (per shard: rows, min and max mass, bytes, sha256).
- Rows: 90,719,171 (one per ik14 within a shard; ik14 is unique across the tier because one ik14 implies one formula). Size: 2.30 GB. sha256 of `_index.json`: `eca9537a44fbb1336823d37ab6cfb51b27f7e8fcb4fa5f99a850d787220391fa`.
- Schema (PLAN.md 2.3): `ik14` string, `smiles` string (PubChem isomeric SMILES of the lowest CID), `formula` string (PubChem Hill formula), `mono_mass` float64 (PubChem monoisotopic mass), `cid` int32 (lowest CID in the ik14 group), `pmid_count` int32 (max over the group of distinct PMIDs per CID, 0 if none), `n_cids` int16 (CIDs collapsed into the ik14, capped at 32767). Rows sorted by mono_mass then cid, row groups of 100,000 rows, zstd level 9, so a pyarrow `filters=[('mono_mass', '>=', lo), ...]` read touches one or two row groups.
- Not done here: RDKit parsing (lazy at inference, PLAN.md 2.2), fingerprints, NP-likeness.
- R3 documentation-prior columns (`sid_count`, `synonym_count`, `pc_patent_count`, `mesh_count`, `n_vendors`, `n_depositors`) are appended by `--stage priors`; see the PubChem documentation priors section below.

Sources (PubChem FTP `Compound/Extras`, streamed, never stored; md5 checked against the published `.md5`):

| File | Last-Modified | Bytes | Lines parsed | Columns found (tab separated, no header) |
|---|---|---|---|---|
| CID-Mass.gz | Mon, 16 Nov 2026 23:58:38 GMT | 1,393,553,069 | 124,863,650 | CID, formula (charged species carry a suffix: `C9H18NO4+`, `C6H5O7-3`), monoisotopic mass, exact mass |
| CID-SMILES.gz | Tue, 17 Nov 2026 00:25:13 GMT | 1,488,799,841 | 124,863,650 | CID, isomeric SMILES |
| CID-PMID.gz | Fri, 29 Aug 2025 09:44:14 GMT | 326,400,588 | 51,878,601 | CID, PMID, type (1 depositor, 2 MeSH, 3 publisher, 4 BioAssay); not sorted by CID; pmid_count = distinct PMIDs per CID over all types |
| CID-InChI-Key.gz | Tue, 17 Nov 2026 00:42:25 GMT | 7,379,931,848 | 124,863,647 | CID, InChI, InChIKey (27 chars); only CID and key[:14] kept |

Filter cascade (rows remaining after each filter, applied in this order, then ik14 dedup):

| Step | Rows | Removed |
|---|---|---|
| cids_in_CID-Mass | 124,863,650 |  |
| has_smiles | 124,863,650 | 0 |
| has_inchikey | 124,863,647 | 3 |
| neutral_formula_no_charge_suffix | 121,537,007 | 3,326,640 |
| elements_CHNOPSFClBrI | 117,055,451 | 4,481,556 |
| at_least_3_C | 116,975,159 | 80,292 |
| mass_100_1300 | 114,934,024 | 2,041,135 |
| single_component_no_dot | 107,307,839 | 7,626,185 |
| no_isotope_spec | 106,915,623 | 392,216 |
| dedup on ik14 (lowest CID kept) | 90,719,171 | 16,196,452 |

Self-check: caffeine found=True (2,495 candidates at 10 ppm), paclitaxel found=True (849 candidates); 20 public-test masses at 10 ppm: candidates min 1,338, median 10,072, max 19,527, slowest query 0.097 s (pyarrow, one shard file read with row-group pruning).
<!-- WP3:pubchem:end -->

<!-- R3:pubchem-priors:start -->
## PubChem documentation priors (R3)

- Built 2026-11-20T21:24:03+00:00 by `nice -n 10 python3 scripts/build_pubchem.py --stage priors` (git cafa7be), 45 min wall (map 6.0, sid 3.7, synonym 1.2, patent 15.8, sidmap 13.7, mesh 0.1, write 4.6 min), 2 cores, peak RSS 4.0 GB including memory-mapped files (anonymous RSS at most about 3 GB), DuckDB memory_limit at most min(6 GB, available - 1 GB). Resumable through `data/external/pubchem/priors/.done_*`; intermediates (cid2g.npy, pair files) are deleted at the end.
- Adds to every shard, after the WP3 columns: `sid_count` int32, `synonym_count` int32, `pc_patent_count` int32, `mesh_count` int32, `n_vendors` int16, `n_depositors` int16. Rows, row order and row groups of every shard are unchanged (row groups copied one by one; checked against `_index.json`).
- Group of an ik14: all PubChem CIDs whose InChIKey (CID-InChI-Key) starts with the ik14; distinct items per group. Groups: 90,719,171 tier rows + 45,190 NP-tier ik14 not in the tier; 108,361,923 CIDs mapped; 9,731,425 groups with more than one CID (max 752). Tier rows with no CID in the newer CID-InChI-Key: 0 (join coverage 100.000 percent).
- Definitions: `sid_count`: distinct SIDs linked by CID-SID (type 1 standardized form, type 2 component); `synonym_count`: distinct case-folded names in CID-Synonym-filtered; `pc_patent_count`: distinct publication numbers in CID-Patent; `mesh_count`: distinct MeSH terms in CID-MeSH; `n_vendors`: distinct depositors (SID-Map, standardized CID) in RDF category Chemical_Vendors; `n_depositors`: distinct depositors (SID-Map, standardized CID), NIST sources excluded. No depositor-category flag is stored; NIST sources are excluded from `n_depositors` and are not vendors. `pmid_count` is the WP3 column, unchanged.
- `np_priors.parquet` (`data/external/pubchem/`, NP ik14 -> the same columns + `n_pubchem_cids`), 854,475 rows, sha256 `5334b44885cc5ecd44bbcc6fe5df46d232a5f6a69098d6f3a416abfe9feccc56`; joined into np.parquet by `build_npdb.py --stage priors`.

Sources (streamed, never stored; md5 checked):

| step | file | Last-Modified | bytes | lines | seconds streamed |
|---|---|---|---|---|---|
| map | CID-InChI-Key.gz | Fri, 20 Nov 2026 12:06:15 GMT | 7,380,360,283 | 124,870,873 | 208.0 |
| sid | CID-SID.gz | Fri, 20 Nov 2026 11:58:53 GMT | 2,037,776,615 | 391,541,715 | 122.4 |
| synonym | CID-Synonym-filtered.gz | Fri, 20 Nov 2026 12:47:25 GMT | 1,081,169,113 | 128,271,932 | 48.7 |
| patent | CID-Patent.gz | Fri, 20 Nov 2026 11:46:09 GMT | 6,598,443,543 | 1,149,202,040 | 331.3 |
| sidmap | SID-Map.gz | Fri, 20 Nov 2026 13:22:44 GMT | 3,612,191,429 | 351,871,142 | 407.1 |
| mesh | CID-MeSH | Fri, 20 Nov 2026 11:13:29 GMT | 3,094,412 | 91,382 | 3.5 |

Vendor categories: `https://ftp.ncbi.nlm.nih.gov/pubchem/RDF/source/pc_source.ttl.gz` (547 Chemical_Vendors records, 1262 names with aliases from `Substance/Extras/Source-Names`).

Distribution over the tier rows (90.7M):

| column | p50 | p90 | p99 | p99.9 | max | mean | fraction zero |
|---|---|---|---|---|---|---|---|
| sid_count | 2 | 7 | 28 | 104 | 124,944 | 3.666 | 0.0 |
| synonym_count | 1 | 3 | 14 | 32 | 2,587 | 1.286 | 0.4272 |
| pc_patent_count | 0 | 3 | 23 | 382 | 877,107 | 7.109 | 0.7064 |
| mesh_count | 0 | 0 | 0 | 0 | 20 | 0.001 | 0.9992 |
| n_vendors | 1 | 3 | 14 | 60 | 202 | 1.558 | 0.4524 |
| n_depositors | 2 | 6 | 22 | 74 | 323 | 2.96 | 0.0392 |

Spot checks (tier rows):

| compound | cid | pmid_count | n_cids | sid_count | synonym_count | pc_patent_count | mesh_count | n_vendors | n_depositors |
|---|---|---|---|---|---|---|---|---|---|
| caffeine | 2519 | 31,835 | 1 | 2,960 | 580 | 31,078 | 5 | 111 | 226 |
| quercetin | 5280343 | 18,204 | 1 | 1,642 | 392 | 104,580 | 2 | 150 | 266 |
| paclitaxel | 4666 | 35,671 | 167 | 2,384 | 668 | 99,528 | 7 | 157 | 265 |

sha256 of `_index.json` (lists the per-shard sha256): `eca9537a44fbb1336823d37ab6cfb51b27f7e8fcb4fa5f99a850d787220391fa`; tier size 2.30 GB.
<!-- R3:pubchem-priors:end -->

<!-- WP1:mkey-cache:start -->
## mkey cache (WP1)

`data/processed/cache/mkey.parquet` (`casmi.metric.default_cache_path()`): not a fixed artefact,
created and extended on demand by `casmi.metric.mkeys(..., cache=True)`; delete it to start over.
Columns: `smiles` (key, unique, file sorted by it), `mkey` (null if none), `status`
(`ok` / `fail` = does not parse / `error` = canonicalisation or InChI failed / `timeout` = plain
InChIKey first block used), `timeout_s` (limit in force when computed, `inf` = none), `rdkit`
(version; rows from another RDKit version are ignored). Written under an fcntl lock via temp file
and rename, so several processes may share it. Timeout rows are recomputed when a later call
allows a longer timeout. On Kaggle (read-only artefacts) it is read if shipped and never written.
<!-- WP1:mkey-cache:end -->

<!-- WP2:np:start -->
## NP tier (WP2)

Built 2026-11-18 by `scripts/build_npdb.py`; every count below is also in
`data/processed/db/np/build_report.json` (with the full filter cascade and checksums).
`mass_disagreements.csv` (same directory) lists filter-passing source rows whose RDKit mass
differs from the source mass by more than 0.001 Da (3 rows, all NPAtlas, all with 4 extra H in
the NPAtlas SMILES; none of them supplies the SMILES of an np.parquet row).

### Columns found in each source (header printed and checked by `--stage headers`)

- COCONUT (`coconut_csv-11-2026.csv` inside the zip, comma separated, quoted, 44 columns):
  `identifier, canonical_smiles, standard_inchi, standard_inchi_key, name, iupac_name,
  annotation_level, total_atom_count, heavy_atom_count, molecular_weight, exact_molecular_weight,
  molecular_formula, alogp, topological_polar_surface_area, rotatable_bond_count,
  hydrogen_bond_acceptors, hydrogen_bond_donors, hydrogen_bond_acceptors_lipinski,
  hydrogen_bond_donors_lipinski, lipinski_rule_of_five_violations, aromatic_rings_count,
  qed_drug_likeliness, formal_charge, fractioncsp3, number_of_minimal_rings, van_der_walls_volume,
  contains_sugar, contains_ring_sugars, contains_linear_sugars, murcko_framework, np_likeness,
  chemical_class, chemical_sub_class, chemical_super_class, direct_parent_classification,
  np_classifier_pathway, np_classifier_superclass, np_classifier_class,
  np_classifier_is_glycoside, organisms, collections, dois, synonyms, cas`.
  There are no organism or citation count columns: `organisms`, `dois` and `collections` are
  `|`-separated lists; counts are distinct items, unioned over all rows with the same ik14.
  `exact_molecular_weight` is the monoisotopic mass (5 decimals).
- NPAtlas (TSV, read with quoting off, 34 columns): `npaid, compound_id, compound_name,
  compound_molecular_formula, compound_molecular_weight, compound_accurate_mass,
  compound_m_plus_h, compound_m_plus_na, compound_inchi, compound_inchikey, compound_smiles,
  compound_cluster_id, compound_node_id, origin_type, genus, origin_species,
  original_reference_author_list, original_reference_year, original_reference_issue,
  original_reference_volume, original_reference_pages, original_reference_doi,
  original_reference_pmid, original_reference_title, original_reference_type,
  original_journal_title, synonyms_dois, reassignment_dois, synthesis_dois, mibig_ids, gnps_ids,
  cmmc_ids, npmrd_id, npatlas_url`.
- LOTUS `structure_metadata.tsv.gz` (TSV, 15 columns, one row per stereo-resolved structure, no
  organism links in this file): `structureCleanedSmiles, structureCleanedInchi,
  structureCleanedInchikey, structureCleaned_smiles2D, structureCleaned_inchi2D,
  structureCleaned_inchikey2D, structureCleaned_validatorLog, structureCleaned_molecularFormula,
  structureCleaned_exactMass, structureCleaned_xlogp, structureCleaned_stereocenters_unspecified,
  structureCleaned_stereocenters_total, structureCleaned_cid, structureCleaned_nameIupac,
  structureCleaned_nameTraditional`. So `n_organisms` / `n_citations` come from COCONUT only.
- PubChemLite (CSV, 36 columns): `Identifier, FirstBlock, PubMed_Count, Patent_Count,
  Related_CIDs, Synonym, MolecularFormula, SMILES, InChI, InChIKey, MonoisotopicMass, XLogP,
  CompoundName, AnnoTypeCount, AgroChemInfo, BioPathway, DrugMedicInfo, FoodRelated,
  PharmacoInfo, SafetyInfo, ToxicityInfo, KnownUse, DisorderDisease, Identification, NORMANSLE`
  and 11 `pred_CCS_A2_[adduct]` columns. Already unique on `FirstBlock` (= InChIKey[:14] on
  every row); SMILES carry no stereo.

### Filters and counts

Order: non-empty SMILES, no `.`, no isotope label in the SMILES, RDKit parses, no isotope atom,
net formal charge 0, elements in {C,H,N,O,P,S,F,Cl,Br,I}, at least 3 C, RDKit mono mass in
[100, 1300], then dedup on the source ik14 within the source (COCONUT: highest
annotation_level, then lowest identifier; LOTUS and PubChemLite: lowest CID; NPAtlas: lowest
npaid).

| Source | read | after filters | unique ik14 after filters | distinct ik14 (all rows) | SMILES used in np.parquet | in_<source> true |
|---|---|---|---|---|---|---|
| COCONUT | 738,793 | 710,141 | 460,532 | 479,689 | 460,532 | 460,605 |
| NPAtlas | 36,454 | 35,327 | 32,399 | 33,497 | 124 | 32,424 |
| LOTUS | 555,952 | 538,346 | 284,307 | 295,474 | 46,400 | 284,374 |
| PubChemLite | 469,602 | 419,879 | 419,879 | 469,602 | 347,419 | 421,472 |
| union (np.parquet) | | | 854,475 | | | |

Rows only in one source: COCONUT 201,577, NPAtlas 75, LOTUS 45,047, PubChemLite 347,410.
Membership flags and priors are taken over all rows of a source with that ik14 (before the
filters), so a structure whose COCONUT row is, for example, drawn charged still gets
`in_coconut` when its neutral SMILES came from another source (73 such rows).

### np.parquet

Sorted by (mono_mass, ik14), zstd, row groups of 100k. Columns: `ik14` (source InChIKey
first block; RDKit's InChIKey[:14] agrees on 5,000 of 5,000 sampled rows), `smiles` (as
shipped by the first source in the order COCONUT, NPAtlas, LOTUS, PubChemLite that passes the
filters; stereo kept), `formula` (RDKit `CalcMolFormula`, Hill), `mono_mass` (RDKit
`CalcExactMolWt`, both on the molecule as parsed, i.e. `casmi.chem.formula` / `mono_mass`),
`in_coconut, in_npatlas, in_lotus, in_pubchemlite` (bool), `coconut_annotation_level` (int8),
`coconut_np_likeness` (float32), `n_organisms, n_citations, n_collections` (int32, COCONUT,
null when not in COCONUT), `pubmed_count, patent_count, anno_type_count` (int32, PubChemLite,
null when not in it), `cid` (int64, PubChemLite CID, else LOTUS `structureCleaned_cid`),
`smiles_source` (which source supplied the SMILES), `coconut_id` / `npaid` (id of the row that
supplied the SMILES, null otherwise). `n_collections` (number of COCONUT source collections),
`smiles_source`, `coconut_id`, `npaid` are additions to the PLAN 2.3 schema.
RDKit mass vs the source mass of the supplying row: 854,475 of 854,475 within 0.001 Da.

<!-- R3:np-priors:start -->
### PubChem documentation priors in np.parquet (R3)

`nice -n 10 python -I scripts/build_npdb.py --stage priors` appends `sid_count`, `synonym_count`, `pc_patent_count`, `mesh_count`, `n_vendors`, `n_depositors` (definitions in the R3 PubChem section) by ik14 from `data/external/pubchem/np_priors.parquet` (sha256 `5334b44885cc5ecd44bbcc6fe5df46d232a5f6a69098d6f3a416abfe9feccc56`); 6 s, 1 core. Rows matched 854,475 of 854,475 (100.00 percent; unmatched rows get nulls); rows with at least one PubChem CID 809,505 (94.74 percent; the others are not in PubChem and have zero counts). Existing columns, row order and np_fp.npy alignment unchanged. np.parquet now 35.9 MB, sha256 `22b2b72c982ea419b33b9354cdfc3a4e7ab1a1a8317ad6ec84b70e2f5b9d4a87`. `pmid_count` is not stored in np.parquet (it still comes from the PubChem tier at lookup time, so NP-only lookups such as Baseline 0 are unchanged).

| column | p50 | p90 | p99 | p99.9 | max | mean | fraction zero |
|---|---|---|---|---|---|---|---|
| sid_count | 15 | 91 | 360 | 1283 | 124,944 | 39.769 | 0.0526 |
| synonym_count | 6 | 28 | 94 | 267 | 2,587 | 11.91 | 0.248 |
| pc_patent_count | 0 | 106 | 9005 | 78089 | 877,107 | 453.848 | 0.6408 |
| mesh_count | 0 | 0 | 1 | 3 | 20 | 0.069 | 0.9406 |
| n_vendors | 4 | 49 | 119 | 150 | 202 | 15.183 | 0.3569 |
| n_depositors | 11 | 65 | 150 | 203 | 323 | 23.173 | 0.054 |
<!-- R3:np-priors:end -->

### np_fp.npy recipe (for `casmi.chem.morgan_fp` users)

`np.load(..., mmap_mode="r")`, shape (854,475, 512), uint8, row i = np.parquet row i. Row i is
`casmi.chem.morgan_fp(casmi.chem.fp_mol(Chem.MolFromSmiles(smiles_i)))`, which equals
`casmi.chem.morgan_fps([smiles_i], standardize=True)[0][0]`: WP1 `std_mol` (RemoveHs, metal
disconnection, normalise, reionise, uncharge, remove stereo), then the InChI round trip
`Chem.MolFromInchi(Chem.MolToInchi(mol))` without stereo (`Config.fp_inchi_roundtrip`, default
True; the `std_mol` molecule is kept when the round trip fails or changes the heavy-atom formula,
which happened for none of the 20,000 SMILES of the tautomer proxy in docs/EXPERIMENTS.md), then
`rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)`
(other options at RDKit defaults), `GetFingerprintAsNumPy`, `np.packbits` with bit order "big"
(bit j is `(row[j // 8] >> (7 - j % 8)) & 1`; unpack with
`np.unpackbits(row, count=4096)` or `casmi.db.unpack_fp`). `std_mol` failed on 0 rows (the
build would fingerprint the parsed molecule instead and list the rows in build_report.json).
Spot check in `--stage check`: 1,000 sampled rows recomputed with `chem.morgan_fps`, 0
mismatches (rerun after the InChI round-trip rebuild: all checks passed). If WP1 changes
`std_mol`, `fp_mol` or `morgan_fp`, or a config flips `fp_inchi_roundtrip`, rerun
`build_npdb.py --stage fp`. Before the round trip (std_mol only) the sha256 was
`c14c99ba09e191255ea43ea404f4474d978963cea2c0d532d0d56d7fa4d603a9`.

### Lookup (casmi.db) on this build

Load 0.7 s; the NP frame holds 200 MB (peak RSS during load about 630 MB above baseline). Single NP-tier lookup at 10 ppm: mean 1.6 ms,
max 4.3 ms over 1,000 queries; 400 public-test masses in one `lookup_batch`: 14 ms.
Public-test NP pool sizes (M = median over a molecule's spectra of precursor_mz minus the PLAN
3.1 shift, 400 molecules):

| window | median | p95 | max | fraction empty |
|---|---|---|---|---|
| 5 ppm | 27 | 89 | 651 | 0.005 |
| 10 ppm | 44.5 | 138 | 702 | 0.0025 |
| 20 ppm | 87.5 | 242 | 712 | 0.0025 |

With the PubChem tier as well (10 ppm, 400 molecules, one `lookup_batch`): pool median 10,467,
p95 21,182, max 33,523; 0.5 percent of rows are NP tier; 95.6 percent of NP rows in those windows
are also in the PubChem tier; 34.6 s and 5.2 GB peak RSS for the single 4.6M-row result, so call
`lookup_batch` on batches of about 50 molecules (`Config.batch_molecules`). Single both-tier
lookups (caffeine, paclitaxel, quercetin): 40-50 ms with a cold cache.
<!-- WP2:np:end -->

<!-- WP5:library:start -->
## Spectral library (WP5)

Not built yet: `data/raw/train.parquet` has not arrived. Add the table row (size, sha256 of
`library_info.json`) when `python scripts/build_library.py` has run on train.

Command: `nice -n 10 python scripts/build_library.py` (default source `data/raw/train.parquet`;
`--source data/processed/train/spectra/ --precleaned` reads WP6's already-cleaned files instead,
as `scripts/ingest_train.py --stage library` does: peaks are stored as given, not cleaned again,
and their `n_peaks_raw` / `prec_intensity` (computed from the raw spectra) are kept; `--fake-test`
builds a smoke-test library from `test.parquet` with one fake structure per molecule_id).
`library_info.json` records `precleaned`. Input `n_peaks_raw` / `prec_intensity` columns win
over recomputed values in either mode, because a second cleaning would give the cleaned count
and 0, and `fpmodel` uses both as inputs (test time computes them from raw test spectra).
Cleaning cleaned peaks again is not exactly idempotent: on the synthetic train 1 of 4,134
spectra loses a peak whose relative intensity, stored as float32(0.005) = 0.0049999999, falls
below the 0.5 percent floor.
Output `data/processed/library/` (written to `library.building/`, renamed at the end):

| file | format |
|---|---|
| `peaks_mz.npy`, `peaks_int.npy` | float32, all cleaned peaks (PLAN.md 4.1), base peak 1, memory-mappable |
| `offsets.npy` | int64, n_spectra + 1; spectrum i = `offsets[i]:offsets[i+1]` |
| `meta.parquet` | one row per spectrum in store order: spec_idx, spectrum_id, struct_idx, cons_idx, ik14, precursor_mz, adduct, adduct_family, polarity (+1/-1), instrument_family, instrument_type, ingest_lib, collision_energy (mean eV), n_energies, base_peak_intensity, precursor_error_ppm, prec_intensity, n_peaks_raw, n_peaks, molecule_id, source_row |
| `structures.parquet` | one row per ik14 sorted by (mono_mass, ik14): struct_idx, ik14, smiles, formula, mono_mass, spec_start/spec_end, cons_start/cons_end, n_spectra, n_consensus |
| `consensus_mz.npy`, `consensus_int.npy`, `consensus_offsets.npy` | consensus spectra, same layout |
| `consensus_meta.parquet` | cons_idx, struct_idx, ik14, polarity, adduct_family, instrument_family, ingest_lib, precursor_mz (reference), mono_mass, spec_start/spec_end (member rows), n_members, n_peaks, open_row |
| `open_index_pos.npz`, `open_index_neg.npz` | `scipy.sparse.save_npz` (uncompressed) CSR float32, rows = consensus of that polarity in order, 80,000 columns ([fragment | neutral loss] at 0.05 Da to 2,000 Da) |
| `library_info.json` | counts, drop reasons, cleaning settings, build time |

Scale test on synthetic train-schema data (public test spectra replicated with per-structure
m/z shifts, 150 raw peaks per spectrum, 6 libraries, 1 core under nice):

| input spectra | structures | consensus | wall | peak RSS | on disk |
|---|---|---|---|---|---|
| 500,000 | 83,115 | 368,685 | 13 s | 1.58 GB | 465 MB |
| 1,000,000 | 166,271 | 737,414 | 25 s | 2.01 GB | 926 MB |

Linear extrapolation to 2.5M train spectra: 1 to 2 minutes plus parquet decoding of the 3 GB
file, about 3.5 GB peak RSS, about 2.3 GB on disk (more if train keeps more peaks per spectrum
after cleaning: the cap is 100). Loaded 1M library: 1.1 GB RSS; 400 public-test molecules,
mass search 0.4 s (0.9 s with an exclusion mask); open search 38 ms per consensus query.
<!-- WP5:library:end -->

<!-- WP4:submissions:start -->
## Baseline 0 submissions and inference runs (WP4)

Submissions are tracked in git (`submissions/`), produced by `scripts/predict.py` from
`data/raw/test.parquet` (public test, 1,213 spectra, 400 molecules) on 2026-11-18, 2 mkey worker
processes, under `nice -n 10` with other agents busy (load average about 4):

| file | rows x guesses | bytes | sha256 | command | wall | peak RSS |
|---|---|---|---|---|---|---|
| `submissions/20261118_b0_npdb_prior.csv` | 400 x 25 | 409,015 | `5355da5cfdbeded78ad5e55892a0d03a332791e263bd3fe726510269ef3fcb8a` | `python scripts/predict.py --config configs/b0_npdb.yaml` | 46 s with an empty mkey cache, 4.6 s warm | 0.77 GB |
| `submissions/20261118_b0b_pubchem_prior.csv` | 400 x 25 | 406,945 | `b29a3a540ecb3b6d1649e51cf0e473f0cf31d13c4059c49dc27ae5c756ad515f` | `python scripts/predict.py --config configs/b0b_pubchem.yaml` | 78 s with `mkey_cache: false`, 50 s warm | 1.66 GB |

Each run writes `logs/predict_<tag>_<timestamp>.log` and the per-molecule report
`logs/<file stem>_molecules.csv` (M, M_pool, pool_attempt, pool sizes, guesses by origin, skips,
errors). Runs extend the mkey cache `data/processed/cache/mkey.parquet` (WP1 section); about
12.5k entries after both runs. Cold, warm and cache-off runs give byte-identical files.
<!-- WP4:submissions:end -->

<!-- WP9:fpmodel:start -->
## Fingerprint model (WP9)

Code phase only (2026-11-18): nothing below is built yet, because train has not arrived. Expected
outputs of `scripts/train_fpmodel.py` (sizes measured on synthetic runs of the full-size model):

| artefact | path | rows | size | sha256 | how to rebuild |
|---|---|---|---|---|---|
| holdout model | `models/fp_v1_holdout.npz` | 27.0M params (20000 x 1024 embedding, 2 x 1024 blocks, 4263 outputs) | 108 MB float32 (54 MB with `--float16`) | not built | `nice -n 10 python scripts/train_fpmodel.py --exclude-holdout --hours 4`; needs WP5 library + `splits/holdout_v1.csv`; 3 cores, under 10 GB RAM |
| full refit | `models/fp_v1_full.npz` | as above | 108 MB | not built | `... --all --hours 4` |
| per-bit calibration | `models/fp_v1_calibration.npz` | a, b (4263 each) + info_json | 70 KB | not built | written by the `--exclude-holdout` run (holdout molecules, test adducts, at most 16 spectra each) |
| checkpoints | `models/fp_v1_*_ckpt.pt` | model + AdamW state | 324 MB each | not needed for inference | written every 20 min; `--resume` continues |
| target cache | `data/processed/fp/targets_cache.npz` | one row per (ik14, SMILES hash) | about 170 MB for 275k structures | not built | built on first use (`chem.fp_mol` = std_mol + InChI round trip, Morgan 4096 + MACCS, about 1.5 ms per structure); records `n_morgan`, `radius`, `inchi_roundtrip` and is ignored and rewritten when they differ from the config (caches without `inchi_roundtrip` count as no round trip) |
| loss curves | `logs/fp_<tag>_curve.csv` | one row per 100 steps | small | - | written by every run |

The `.npz` holds float arrays plus `spec_json` (bins, widths, metadata field names, cleaning
settings, training info); load with `casmi.fpmodel.FpModel.load` (numpy only, `allow_pickle=False`).
Only the `.npz` files and the calibration go into the Kaggle bundle.
<!-- WP9:fpmodel:end -->

<!-- WP6:train:start -->
## Train ingestion (WP6) and validation tables (WP7)

Built on the real `data/raw/train.parquet` on 2026-11-20 (3,033,286,496 bytes, 2,539,608 rows,
21 row groups, 18 columns), RUNBOOK steps 1 to 6. The real file has no `spectrum_id` and no
`molecule_id` column (the synthetic file had both): ingestion assigns
`spectrum_id = "t_<row index in train.parquet>"` (= `source_row`, stable in file order), writes
`molecule_id` as null, skips the duplicate-id check, and the public test join matches by
precursor m/z plus peak arrays (all 1,213 public spectra matched, all verbatim enveda-180
rows). Validation query tables reuse these ids. A second full ingest of the same file gave
byte-identical spectra, meta, structures, lib-count and public-test files; `make_splits` run
twice gave a byte-identical holdout. Formats were rehearsed on the synthetic train file
(`scripts/make_synthetic_train.py`, 4,145 rows, 9 row groups, 543 structures, 11 libraries, 21
planted bad rows).

| artefact | rows | bytes | sha256 |
|---|---|---|---|
| `data/processed/train/spectra/` (11 files) | 2,505,117 spectra, 66.2M cleaned peaks | 600,891,035 | per file: see `sha256sum` (deterministic) |
| `data/processed/train/meta.parquet` | 2,505,117 | 111,244,880 | `315e26eb87421862d2a2487ceea3cd04f74a51094d2d6d4599302d302c84755b` |
| `data/processed/train/structures.parquet` (with mkey) | 275,775 | 24,092,836 | `2bbdad34721d23b776e4fc3d7b06eb51df69e747b0dcfaf0430731ecb060ec50` |
| `data/processed/train/structure_lib_counts.parquet` | (ik14, lib) pairs | 5,858,383 | `723083e787ba631bd6f2308b496daaf889a21c55c70367656c706eb3c93d9207` |
| `data/processed/train/public_test_truth.parquet` | 400 | 24,684 | `851b38021c9d14f2ba79a6921e5c176c02e8202b43e4dd44cb544571e2ea35cc` |
| `data/processed/train/ingest_info.json` | - | 4,376 | `4e7d16a21832cb53bb1b1f9dc76ca23d9dcf0f8aa0bc075b1a7b6104b2c10069` |
| `data/processed/library/` (WP5 index, precleaned) | 2,505,117 spectra, 275,775 structures, 625,990 consensus | 1,189,617,341 | `library_info.json` `c070c1cc3551898b99faa26ceeecb1312874024e777be17283e79fbfc0939e7e` |
| `data/processed/cache/mkey.parquet` | about 290k SMILES (all train structures + holdout DB rows + b0 guesses) | grows | not fixed |
| `splits/holdout_v1.csv` (tracked) | 6,454 ik14 rows, 6,250 molecules | 531,478 | `fa5f843a8858f1fed999845972bacf266b24aacb97b73df33de538bb18cd065c` |
| `data/processed/validation/queries_info.json` | NP-TIMS 250 / 599 spectra, SYN-TIMS 3,000 / 8,289, NP-OTHER 3,000 / 8,167 | 1,099 | `ad4886fd6ec1d4b83d86c1c9444f542d62f15f06ef41b38fc27976e247e11b3f` |
| `data/processed/validation/truth_keys.parquet` | 6,250 mkeys (np,pubchem) | 221,486 | `7842a632f8116d1a681cb20201dd5bedf9fc73799cb1fba88996a438ee15f234` |

Real-run timings (4 cores, nice 10; a second agent active from about 19:05):

| step | command | wall | peak RSS | notes |
|---|---|---|---|---|
| 1 ingest + audit | `ingest_train.py --stage all --n-jobs 3` | 271 s | 3.18 GB | pass 1 79 s (32,180 rows/s, 1.69 GB), RDKit 275,775 structures in 99 s (2,772/s on 3), PubChem membership 64 s |
| 2 mkey | `--stage mkey --mkey-jobs 4` | 1,083 s | 0.68 GB (+4 x 0.25 GB workers) | 275,775 ok, 0 timeouts; mkey != ik14 for 4,362 |
| 3 library | `--stage library` | 52 s | 3.41 GB | 1.19 GB on disk; loaded 1.8 GB RSS (2.7 GB after 400-molecule searches) |
| 4 splits | `make_splits.py --n-jobs 3` | 985 s | 3.62 GB | holdout 1 s, queries 31 s, truth keys 16 min (NP-TIMS 44 s, SYN-TIMS 9 min, NP-OTHER 6 min); the first attempt, with one PubChem lookup for all 3,000 SYN-TIMS molecules, was OOM-killed at 13.2 GB (now 200 molecules per chunk) |
| 5 audit | `--stage audit` | 11 s | 2.2 GB | |
| 6 evaluate b0 | `evaluate.py --config configs/b0_npdb.yaml --n-jobs 3` | 1,269 s (self check 30 s, cells 1,237 s) | 3.0 GB | cold mkey cache for the guesses: SYN-TIMS C2 376 s, NP-OTHER C1 562 s; warm rerun 214 s (cells 180 s), per-molecule results identical |
| 6b evaluate b0b | `evaluate.py --config configs/b0b_pubchem.yaml --n-jobs 3` | 2,194 s (cells 2,164 s) | 8.27 GB | pools of about 10k ik14 per molecule kept per cell; `ValidationHooks.compact` (added after this run) drops them per chunk |

WP5 build acceptance on this library (1 core): self-search of 1,000 random spectra (seed
`Config.seed`): cosine 1.0 at rank 1 for 1,000, own spectrum 967 plus 18 identical-peak
duplicates plus 14 same-structure ties, 1 single-peak isomer tie (gnps vs massbank, m/z 107.05);
4.3 ms per search. Mass-restricted search for the 400 public test molecules 5.0 s (5.4 s with a
1,000-structure exclusion mask); open search 497 consensus queries in 19.2 s (39 ms each).

`data/processed/train/` (`nice -n 10 python scripts/ingest_train.py --stage all --n-jobs 3`):

| file | content |
|---|---|
| `spectra/spectra_<lib>.parquet` | one file per ingest_lib (`lib_file_name`), the 20 train columns with `ms2_mzs` / `ms2_normalized_intensities` replaced by the cleaned peaks (`spectra.clean`, list<float32>), plus `source_row, polarity, adduct_test, adduct_known, instrument_family, mono_mass` (formula mass of `molecular_formula`), `m_spec` (neutral mass from precursor and adduct), `m_err_ppm`, `collision_energy` (mean eV), `n_energies, n_peaks_raw, n_peaks, n_above_precursor, prec_intensity, query_ok`. Own subdirectory so that `Library.build(data/processed/train/spectra/)` reads only spectra |
| `meta.parquet` | one row per kept spectrum, no peaks (`META_COLUMNS` in the script), with `file_row` (row in its spectra file) and `source_row` (row in train.parquet) |
| `structures.parquet` | one row per ik14, sorted by ik14: `smiles` (most frequent normalized_smiles), `formula` / `mono_mass` (RDKit on `chem.std_mol`), `formula_given` / `mass_given`, `charge`, `n_components`, `has_isotope`, `elements`, `elements_ok`, `n_carbon`, `db_filter_ok` (PLAN 2.2), `np_score`, `n_spectra`, `n_lib_<lib>`, `n_inst_<family>`, `n_add_<test adduct>` / `n_add_other` / `n_add_unparsed`, `n_pos`, `n_neg`, `n_query_ok`, `libs`, `n_libs`, `in_np`, `in_coconut`, `in_npatlas`, `in_lotus`, `in_pubchemlite`, `coconut_annotation_level`, `pubmed_count`, `n_citations`, `in_pubchem`, `pmid_count`, `mkey`, `mkey_status` (null until `--stage mkey`) |
| `structure_lib_counts.parquet` | (ik14, ingest_lib): n_spectra, n_test_adduct, n_query_ok, n_query_ok_pos / _neg / _qtof |
| `public_test_matches.parquet`, `public_test_truth.parquet` | public test spectra found in train (by spectrum_id, else precursor within 1e-4 Da plus 90 percent of test peaks within 1e-5 Da) and the label per test molecule (PLAN 5.7; WP8's plumbing check uses the latter as truth) |
| `ingest_info.json`, `tolerance.json` | counts, drop reasons and flags per library, timings; the 3.3 tolerance numbers |

`--stage library` (`--library-out`, default `data/processed/library/`) builds the WP5 index from
`spectra/` with `Library.build(..., precleaned=True)` when `ingest_info.json` records the
config's cleaning settings (otherwise it cleans again, with a warning): the stored peaks are used
as cleaned here and the raw-spectrum `n_peaks_raw` / `prec_intensity` are kept (see WP5 section).

`data/processed/validation/` (`python scripts/make_splits.py`): `queries_<set>.parquet` (the 12
test columns and Arrow types, nothing else), `truth_<set>.parquet`, `queries_info.json` (holdout
sha256, reference distributions), `truth_keys.parquet` (per holdout mkey the NP / PubChem ik14
with that mkey, by tier set), and after each evaluation `results_<tag>.parquet` (per molecule
and condition) and `summary_<tag>.json`. `splits/holdout_v1.csv` (tracked): ik14, mkey, set,
fold, eligible_c1, query_lib, primary, mono_mass, formula.

Measured on synthetic data (1 core, nice 10, machine load 7 to 10 from other agents):

| step | input | wall | peak RSS | throughput |
|---|---|---|---|---|
| ingest pass 1, 20k-row batches, with public test join | 107,245 rows, 3 row groups, 411 MB | 13.1 s | 1.03 GB | 8,167 rows/s |
| same, one 107k-row group, no test join | 107,245 rows, 1 row group | 5.5 s | 0.96 GB | 19,402 rows/s |
| RDKit structure pass (formula, mass, NP score) | 543 structures | 0.7 s | | 808 /s per process |
| PubChem membership scan (ik14 column of 120 shards) | 543 structures | 48 s | 1.9 GB (with NP tier) | fixed cost |
| truth keys (PubChem 1 ppm window, formula, ring count, skeleton, mkey) | 40 NP-OTHER molecules | 13.2 s on 2 processes | | 0.33 s per molecule |
| evaluate b0b (NP + PubChem tiers), 9 cells | 130 molecules x 3 conditions | 48 s | 1.8 GB | 0.12 s per molecule-cell |
| evaluate b0 (NP tier) | same | 7.4 s | 1.2 GB | 0.019 s per molecule-cell |

Projection for the real file (2.5M rows, about 275k structures): pass 1 2.5M / 8-19k rows/s =
2.5 to 5 min; structures 275k / (3 x 800/s) = 2 min; PubChem scan 1 min; aggregation and
audit about 1 min: **ingest about 10 min, peak RSS about 4 GB** (cumulative state measured at
240 B per row: metadata 0.6 GB in Arrow plus 0.6 GB in pandas at the end, 0.2 GB of spectrum
ids; per-batch memory stays flat, also with a single large row group). On disk: spectra files
about 0.9 GB (373 B per row), meta.parquet about 0.1 GB. mkey pass: PLAN estimate 1 to 2 h on 4
processes. Truth keys for about 6,250 holdout molecules: 15 to 35 min on 2 processes, cached.
Evaluation of 6,250 molecules x 3 conditions: b0 about 6 min, b0b about 40 min.
<!-- WP6:train:end -->

<!-- WP14:kaggle:start -->
## Kaggle datasets (WP14)

All private, owner `ograhulrajkumar`, published 2026-11-20 with `scripts/kaggle_publish.py` from
git 9833dad (working tree). Each version holds a generated `MANIFEST.json` (per file: path,
size, sha256); the local copy is `dist/kaggle/<slug>/MANIFEST.json`. Mounted on Kaggle at
`/kaggle/input/datasets/ograhulrajkumar/<slug>/`. See docs/KAGGLE.md.

| slug | version | files | bytes (without manifest) | MANIFEST.json sha256 |
|---|---|---|---|---|
| `casmi-code` | 1 | 25 | 584,159 | `4c834891ad96b34f7a6c41516bff2bee43e697964b73a9fc580d0a1d3682ac3b` |
| `casmi-db-np` | 2 (R3 priors, 2026-11-20) | 4 | 473,377,691 | `7ee92686fe07d07accbdfdb18c6b91a4ca0b537b554ed5fb1f1977bf6799d94b` |
| `casmi-db-pubchem` | 2 (R3 priors, 2026-11-20) | 121 | 2,304,355,184 | `76f2c686183ed69b9dfd0c911f9e822283b2a328a555d00782bcbb6bcb71b68f` |

Upload time: about 10 s for casmi-db-np, 40 s for casmi-db-pubchem (3 parallel uploads), then
20 s and 183 s of Kaggle processing until READY.
<!-- WP14:kaggle:end -->

<!-- ENCODER:start -->
## Contrastive transformer encoder (RESEARCH.md roadmap item 1)

Code: `src/casmi/encoder.py`, `scripts/build_encoder_bundle.py`, `scripts/train_encoder.py`,
`scripts/kaggle_encoder_kernel.py` (generates `notebooks/kaggle_train_encoder.ipynb`).
Results: docs/EXPERIMENTS.md, section "Contrastive transformer encoder v1".

| artefact | path | rows | size | sha256 | how to rebuild |
|---|---|---|---|---|---|
| encoder training bundle v1 (deleted locally 2026-11-27, superseded by v3; still Kaggle `casmi-encoder-bundle` version 1) | was `data/processed/encoder/bundle_v1/` (54 files: spectra, groups, structures, negatives, `eval_np_tims/`, `eval_np_other/`, `info.json`) | 1,963,065 spectra (58.4M peaks), 555,165 groups, 265,499 structures, 34.7M negative links, eval 250 + 3,000 molecules | 856.3 MB | `info.json` `2285fd8fa14b2111...`, `spec_mz.npy` `7bbc53bf24e71e55...`, `st_fp.npy` `216ae3c419d92dc8...`, `neg_idx.npy` `cf8e4813ccde7a7a...`; full list in the Kaggle MANIFEST below | `nice -n 10 python scripts/build_encoder_bundle.py --n-jobs 2` (inputs: library store, train meta/structures, `splits/holdout_v1.csv` sha256 `fa5f843a...cd065c`, NP tier, validation queries/truth/truth_keys); 386 s wall (targets 351 s on 2 busy cores), peak RSS 4.2 GB |

Bundle facts (`info.json`): training rows 2,505,117 library spectra -> 2,190,762 with >= 5
peaks -> 2,186,185 in 100-1300 Da -> 2,186,170 parseable adduct -> 2,105,272 |ppm| <= 20 ->
1,963,065 after `training_exclusion(holdout_v1)` (142,207 rows, 6,454 holdout ik14 / 6,250
mkeys removed). Targets `chem.morgan_fps` of the label SMILES (std_mol + InChI round trip);
for the 31,467 training structures that are also NP-tier rows the target equals the NP-tier
fingerprint for 99.73 percent. Candidate universe = 854,475 NP-tier rows (`np_fp.npy`
sha256 `a526ef20...20f9a9`, not copied) + 234,032 train-only structures. Negatives per
structure within 10 ppm (min 0.002 Da): median 119 (p10 23, p90 302), capped at 256, 18,498
structures topped up to 16 by nearest mass; 45 percent of links point into the NP tier.
Sampling shares per library: enveda-180 0.20, gnps 0.20, riken 0.135, pluskal_ms2 0.12, mona
0.10, msdial 0.07, spectraverse 0.07, massbank 0.065, drug_plus 0.0315, masaryk 0.0085;
inside a library 1 / sqrt(groups of the structure). Eval packs: NP-TIMS 250 molecules / 599
spectra, median NP pool 76.5, truth in pool 100 percent; NP-OTHER 3,000 / 8,167, median pool
49, truth in pool 96.6 percent (M estimated from the spectra by `io.mass_tables`).

Kaggle (all private, owner `ograhulrajkumar`, published with `scripts/kaggle_publish.py`):

| slug | version | content | bytes | MANIFEST.json sha256 |
|---|---|---|---|---|
| `casmi-encoder-code` | 2 | `casmi/` (src/casmi) + `scripts/train_encoder.py` | 672,033 | `51b7b4074e65370289f038a4ca04804c1d099b30867fc3bbfe1d259ceb81aaa4` |
| `casmi-encoder-bundle` | 1 | bundle_v1 | 856,343,566 | `8c6874a8d27fb0f3014a8e9ae6d5c575ec7da326e26780ef98fa724679946e9b` |

Training kernel `ograhulrajkumar/casmi-encoder-train` (private, GPU T4 x2 via machine shape
`NvidiaTeslaT4`, internet off) mounts the two datasets above plus `casmi-db-np` and
`metric/rdkit-2026-3-3-wheel`; outputs are fetched to `dist/kaggle/output/casmi-encoder-train_<stamp>/`.
<!-- ENCODER:end -->

<!-- R4:start -->
## R4 encoder E1: downloaded runs, evaluation files and the score cache (2026-11-27)

Bundle in use: `data/processed/encoder/bundle_v3/` (830 MB; = v1 + positive-mode Enveda m/z
lowered by 0.548 mDa in training spectra and NP-TIMS / SYN-TIMS queries, structures = mkey
groups, C2-PC pack `pc_syn_tims/`; `info.json` sha256 `c7fab8a40da552fa...`; Kaggle
`casmi-encoder-bundle` version 4).

Kaggle outputs fetched to `data/processed/encoder/kaggle_runs/<kernel>/` (kernel source and
metadata in `_kernel_source.txt`, `_kernel_meta.json`; run log `<kernel>.txt`):

| kernel | content | checkpoint sha256 (first 16) | bytes |
|---|---|---|---|
| `casmi-encoder-train` v2 (bundle_v1, 4.5 h per arm) | `encoder/{bce,focal_con}/`: encoder_<arm>.pt, train_log.csv, eval.jsonl, summary.json, stdout.log | bce `549c50cec6aeb5c6`, focal_con `39a5690ecbc2e119` | 90,206,684 / 109,097,779 |
| `casmi-encoder-e1` v1 (bundle_v3, 6.0 h per arm) | same layout | bce `ee5f37a86510a87f`, focal_con `fe058f5ecf1820fc` | 90,206,684 / 109,097,779 |
| `casmi-encoder-e2` v1 (E1 run 2, bundle_v3, 5.0 h per arm) | `encoder/{fc_instdrop,fc_instdrop_np}/` | fc_instdrop `598a9daa51bf5dfb`, fc_instdrop_np `443d853790a67fac` | 109,098,125 / 109,098,900 |
| `elf-c01` .. `elf-c05` | NOT CASMI: Santa 2026 program-shortening runs (competition source `santa-2026`, dataset `elf-compute`, configs `scored_NNNN` = Santa puzzle ids); improved.csv, stats.json, logs. Kept for the record only, never reused | | about 1.2 MB |

Selected checkpoint: `models/encoder/v1/encoder_e1_focal_con.pt` (copy of the casmi-encoder-e1
focal_con export, sha256 `fe058f5ecf1820fcb5d78214ba00761ed3bf257762c9c46b7c93eb1ae7e84398`,
109,097,779 bytes, 27.3M parameters); Kaggle dataset `casmi-encoder-models` version 1 (path
`encoder/v1/encoder_e1_focal_con.pt`). Use it with `enc_infer_instrument: tta` (the default).
Pipeline use: `pipeline_plugins: [casmi.encoder]`, stage `encoder` after `pool` (and after any
stage that adds rows), `enc_model_path: encoder/v1/encoder_e1_focal_con.pt` (relative = under
MODELS), `enc_device: auto` (cuda when available, else cpu), `enc_time_budget_s` guard. The
stage leaves its candidate fingerprints in `state.extras["cand_fp"]` (SMILES -> packed 512 bytes)
for later stages.

Evaluation files (`scripts/eval_encoder.py`, work dir `data/processed/encoder/eval/`, not tracked):

| file | content |
|---|---|
| `truth_keys_v2.parquet` | set, molecule_id, mkey, keys (ik14 group + primary ik14 + same-mkey DB keys) for the 6,250 holdout molecules |
| `enc_<model>@<inst>_fast.npz` | molecule_id, set, mkey, M, z (n, 512) float32, logits (n, 4096) of the fast-panel pack molecules |
| `pool_fps_b1_library_prior.npz` | packed fingerprints of the 433,048 non-NP-tier SMILES of the b1 stored pools (812 s on 2 processes) |
| `pool_scores_b1_library_prior.parquet` | the 918,386 rows of the b1 stored pools (set, cell, molecule_id, ik14, is_truth) + `<model>@<inst>:{con,fpcos,bern}` |
| `packs_fast.json` | NP-tier pool metrics (R4 gate) per model@inst and score |
| `blend_<tag>.json`, `fullpc_<tag>.json` | cross-fitted b1 + encoder blend (curves, weights, proxy report, paired report vs b1); C2-PC over full windows |
| `windows_gates_fast.json` | full-window truth ranks per cell for every model@inst and score (stage cache) |

Also `data/processed/validation/results_v2_b1_enc_{tta,meas,dual}.parquet` and
`summary_v2_b1_enc_*.json` (proxy reports; usable with `evaluate.py --compare`).

Full-window scoring jobs (Kaggle CPU / GPU machines, `scripts/eval_encoder.py windows`, 5 shards
of the fast panel interleaved in mass-sorted blocks of 8 molecules): outputs
`kaggle_runs/casmi-enc-win-0/windows/` (shard 0) and `kaggle_runs/casmi-enc-win-g/windows/`
(shards 1-4): `ranks_<k>of05.parquet` (per molecule: window sizes by source, truth ranks of every
model@inst:score over the window and over its NP-tier rows, suffix `:np`),
`windows_<k>of05.parquet` (per row: molecule_id, set, ik14, src, is_truth, e1_fc / tr_fc
con, fpcos, bern at tta; 12.3M rows over the 1,500 molecules, 80 MB per shard),
`enc_<model>@<inst>_fast_<k>of05.npz` (object string arrays: written before the no-pickle fix,
load only with care; later runs write fixed-width strings). Shard 0: 304 molecules, 85 min on a
4-CPU kernel (65 min of it candidate fingerprints, 2.08M unique); shards 1-4 on the GPU machine
36 to 40 min each. Totals: 506 MB under `kaggle_runs/casmi-enc-win-*`.

### Encoder score cache for R5 / R8: `data/processed/encoder/scores_<cell>.parquet`

Cells C1, C2-NP, C2-PC, C3h of the fast panel (`validation.cell_mask`). Join key
(molecule_id, ik14); molecule ids are unique across sets (NT / NO / ST prefixes). The scores of a
(molecule, candidate) pair do not depend on the cell (no encoder saw any holdout molecule).

| column | type | meaning |
|---|---|---|
| molecule_id | category | validation molecule id |
| cell | category | C1, C2-NP, C2-PC or C3h (constant per file) |
| ik14 | str | candidate InChIKey first block |
| enc_cos | float32 | `Config.enc_cos_score` (fpcos): cosine between the predicted fingerprint probabilities and the candidate's 4096 Morgan bits; e1 focal_con, instrument token tta |
| enc_ll | float32 | Bernoulli log-likelihood of the candidate bits (probabilities clipped to [0.01, 0.99]) |
| enc_con | float32 | contrastive tower cosine |
| enc_fpcos | float32 | = enc_cos with the default enc_cos_score |
| enc_cos_wrank, enc_ll_wrank | float32 | 1-based rank within the molecule's rows of the window (ties by ik14) |
| enc_cos_wz, enc_ll_wz | float32 | z-score within the same rows |
| enc_cos_tims, enc_ll_tims, enc_con_tims, enc_fpcos_tims | float32 | the same with the measured instrument token (timstof on NP-TIMS / SYN-TIMS); ablation only (synthetic prior, see EXPERIMENTS R4); NaN where not computed |
| set | category | NP-TIMS, NP-OTHER, SYN-TIMS |
| src | category | np (NP tier), pubchem (PubChem-only), train (train-library structure in neither tier) |
| is_truth | bool | candidate ik14 is a truth key of the molecule |

The same features at inference come from stage `encoder` (`casmi.encoder.ENCODER_COLUMNS`: enc_cos,
enc_ll, enc_con, enc_fpcos, enc_cos_rank, enc_ll_rank, enc_cos_z, enc_ll_z, with ranks and z
within the actual pool).

Built 2026-11-27 21:32 UTC by `python scripts/eval_encoder.py cache --windows
data/processed/encoder/kaggle_runs/casmi-enc-win-0/windows data/processed/encoder/kaggle_runs/casmi-enc-win-g/windows
--primary e1_fc` (156 s, peak RSS 2.8 GB, streamed one shard at a time): full windows (NP + PubChem
tiers at 10 ppm of the pack's M, plus train-library structures of the bundle universe in neither
tier) plus the stored b1 pool rows that are in no window (LIB rows of holdout-adjacent train
structures; `src` lib, window ranks NaN). Coverage: every row of the b1 stored pools and of the
R5 tables in `data/processed/features/fast/` (C1, C2-NP, C2-PC) is present. The `_tims` columns
exist only for rows of the b1 stored pools (NaN elsewhere); a full-window pass with both tokens
is `eval_encoder.py windows --inst tta --inst measured` (code since casmi-encoder-code v9 writes
both).

| file | rows | molecules | bytes | rows with `_tims` |
|---|---|---|---|---|
| `scores_C1.parquet` | 4,522,509 | 713 | 178.0 MB | 297,234 |
| `scores_C2-NP.parquet` | 6,429,486 | 1,000 | 258.8 MB | 407,051 |
| `scores_C2-PC.parquet` | 5,869,010 | 500 | 229.1 MB | 213,803 |
| `scores_C3h.parquet` | 6,429,486 | 1,000 | 258.8 MB | (as C2-NP; truth and C3h neighbours are NOT removed: R8 joins it onto its own C3h pools) |

<!-- R4:end -->

<!-- WP8:b1:start -->
## Baseline 1: library match plus DB prior (WP8)

No new data artefact: the `lib` stage (`casmi.libmatch`, plugin in `configs/b1_library.yaml`)
reads the WP5 library `data/processed/library/` (built 2026-11-20 18:51 by WP6
`ingest_train.py --stage library`, `library_info.json` sha256 `c070c1cc...939e7e`: 2,505,117
spectra, 275,775 structures, 625,990 consensus spectra). Files b1 reads and their sizes (the
Kaggle notebook needs these as a dataset; `open_index_*.npz` are only for open/analog search,
PLAN 4.3, which b1 does not use):

| file | bytes | needed by b1 |
|---|---|---|
| `peaks_mz.npy`, `peaks_int.npy` | 264,945,508 each | yes (memory-mapped) |
| `offsets.npy` | 20,041,072 | yes |
| `meta.parquet` | 94,896,562 | yes |
| `structures.parquet` | 18,536,089 | yes |
| `consensus_mz.npy`, `consensus_int.npy` | 86,056,488 each | yes (consensus pairs) |
| `consensus_offsets.npy` | 5,008,056 | yes |
| `consensus_meta.parquet` | 22,595,475 | yes |
| `library_info.json` | 605 | yes (cleaning settings check) |
| `open_index_pos.npz`, `open_index_neg.npz` | 263,311,309 / 63,224,181 | no (WP10 analog search) |
| total | 1,189,617,341 (863,081,851 without the open index) | |

Loading costs about 1.75 GB RSS (pandas metadata frames and per-spectrum object arrays; the peak
arrays are mmap'd). Location: `cfg.lib_dir` ("" = `paths.PROCESSED/library`, so
`CASMI_ARTEFACTS/processed/library` on Kaggle). Without a library the stage logs a warning and
the run degrades to Baseline 0 behaviour.

| file | rows x guesses | bytes | sha256 | command | wall | peak RSS |
|---|---|---|---|---|---|---|
| `submissions/20261120_b1_library_prior.csv` | 400 x 25 | 405,959 | `406b36df8a93532ceb7dd04fc4b1cc9c49c3e0bdedd52bf49e5e43943239c760` | `python scripts/predict.py --config configs/b1_library.yaml` (NP + PubChem tiers, 2 mkey workers, warm mkey cache, `nice -n 10`, other agents busy) | 120 s (pipeline 118 s) | 4.85 GB |
<!-- WP8:b1:end -->

## MetFrag-lite fragments (R7)

Code: `src/casmi/fragments.py`; no artefact is needed at inference (fragments are enumerated on
the fly; the cache only saves time). Files written by R7 (all reproducible by the commands in
docs/EXPERIMENTS.md, "R7"):

| file | bytes | sha256 (first 16) | content |
|---|---|---|---|
| `data/processed/cache/fragments/fragments.sqlite` | 432,230,400 | (cache, not checked) | fragment lists of 419,508 SMILES, table `frag_v1_c2_p20000` (key SMILES, zlib(int32 header, float64 masses, uint8 level masks)) |
| `data/processed/fragments/calibration.json` | 64,560 | `0128271a1545cbca` | residual offsets per library, polarity, adduct, m/z bin, per-spectrum quantiles |
| `data/processed/fragments/calibration_residuals.parquet` | 43,360,987 | `05c3079ccaecca5a` | one row per unambiguous peak (7 libraries, up to 40,000 spectra each) |
| `data/processed/fragments/eval_v1_np_tims_C2.parquet` | 3,783,579 | `74b506f168554a80` | scored rows (top 100 by prior + truth), all `fragments.FEATURES` |
| `data/processed/fragments/eval_v1_np_other_C2.parquet` | 38,490,019 | `2f8b629956f559e3` | same, NP-OTHER (299,378 rows) |
| `data/processed/fragments/eval_v1_syn_tims_C2.parquet` | 39,249,531 | `c9026b4cf124ce0c` | same, SYN-TIMS |
| `data/processed/fragments/eval_v1_C2_np_tims_np_other_summary.json` | 25,932 | `67b7206e5599dfc9` | AUC and MRR tables |
| `data/processed/fragments/eval_v1_C2_syn_tims_summary.json` | 17,424 | `ba536475d6959bde` | same, SYN-TIMS |

Cache location: `Config.frag_cache_dir` ("" = `PROCESSED/cache/fragments`; on Kaggle point it at
a writable directory such as `/kaggle/working/fragcache`, or "none"; an unwritable location
falls back to memory with a warning). The table name carries the enumeration version and
settings, so a change of `frag_max_cuts`, `frag_max_pairs` or `ENUM_VERSION` never reads stale
lists. Scoring settings (credits, tolerance, H shifts, offsets) are applied at match time and do
not invalidate the cache.

## Validation protocol v2 (R1)
<!-- R1:v2:start -->

Built by `python scripts/make_splits.py --v2 [--c3h --c3h-pubchem 20] --n-jobs 2` (ROADMAP 2.3;
`casmi.validation.build_holdout_v2`, `casmi.splits.make_holdout_v2`). Deterministic.
`splits/holdout_v1.csv` is unchanged (its 9 columns are byte-identical inside v2).

| file | bytes | sha256 | tracked | notes |
|---|---|---|---|---|
| `splits/holdout_v2.csv` | 799,729 | `f4aa200add6b3655263b1e018b1a77781c5cf0212e5a6bc8b9c72c3a7482fc31` | yes | 6,454 rows, 6,250 molecules; v1 columns + in_np, in_pubchem, pmid_count, sid_count (empty until R3), n_ext_lib (0 until R2), has_public_spectra, c2_cell, w_obs (mix A), fast, w_fast; no C2-ZEN rows yet (R2 hook: `data/processed/validation/truth_c2_zen.parquet`) |
| `splits/holdout_v2.json` | 2,177 | `823796896e41964d52db3e48cfcf6c00168652b86fddad79534ee20a168bce2d` | yes | alpha per mix (A 0.796, B 0.522, C 1.165 = out of range), calibration record, b0 checks, counts |
| `data/processed/validation/train_fp.npy` | 141,196,928 | `135947efa0eb3c368e382bd22fb2dc84f9bfba590fedca899bff83a441cc5636` | no | packed Morgan-2 4096 (`chem.morgan_fps`, as np_fp.npy) of the 275,775 train structures; 600 to 650 s on 2 processes under load |
| `data/processed/validation/train_fp_ik14.parquet` | 4,030,980 | `40d87b481dcbbea9a3655f544be7e6bd8b8f752ec7ff94e614eb4b4483d19ec6` | no | row order of train_fp.npy (ik14 sorted) |
| `data/processed/validation/c3h_neighbours.parquet` | 1,873,036 | `05f02ba1aa979961714ca0c7bc5c5429fea61fe7d82f47d1fc1c981b716da770` | no | (mkey, source train/np/pubchem, thr 0.75, ik14 list) for the 3,250 NP-TIMS + NP-OTHER molecules; PubChem-only window neighbours for 20 NP-TIMS molecules (30 s each) |
| `data/processed/validation/c3h_removed_counts.parquet` | 95,664 | `f9bfc42adabe5e89814bae78a745de4ef6fded441e9ccc0168204bede7615f9c` | no | per molecule: truth keys, neighbours by source, total removed |

Evaluator outputs (`scripts/evaluate.py`, protocol v2 is the default): `results_v2_<tag>.parquet`
(one row per molecule and cell, `validation.RESULT_V2_COLUMNS`), `summary_v2_<tag>.json` (the
proxy report), `pools/<tag>/<set>__<cell>.parquet` with `--store-pools` (scored pools before
assembly: every LIB / NP / GEN row and the truth, PubChem-only rows down to
`val_v2_store_keep` = 300 per molecule; identity columns `validation.POOL_ID_COLUMNS` plus every
numeric feature), `compare_v2_<a>__<b>.json` with `--compare`. Timings and the results are in
docs/EXPERIMENTS.md, "Protocol v2".
<!-- R1:v2:end -->

<!-- A2:fork-merge:start -->
## Track A2: fork merge (scripts/make_fork_merge.py, scripts/sim_fork_merge.py)

Simulator outputs (`python scripts/sim_fork_merge.py --tag b1`, 6 s, 1 core; inputs: the b1 stored
pools `data/processed/validation/pools/b1_library_prior/` and `results_v2_b1_library_prior.parquet`).
The derived notebook embeds the confidence model; `dist/kaggle/fork_merge/` caches the fork source
(`fork_v1.ipynb`, code sha256 `0bf13e6b6690951a...`) and the generated notebook.

| file | bytes | sha256 | tracked | notes |
|---|---|---|---|---|
| `data/processed/fork_merge/confidence_b1.json` | 1,046 | `315b6bd6e639c8cd6b8480ae68614d4820b6b0fe0c1e740d1786ca2091e81ee8` | no | logistic P(our top-1 correct) on 7 pool features (`fork_merge_plugin.FEATURES`); out-of-fold weighted AUC 0.83 on the weak proxy |
| `data/processed/fork_merge/sim_b1.json` | 104,210 | `554d5e06c236ecc54e0b0abbd2df5a17d6ca5a67c4ef54931dc5e89044195aca` | no | scenarios x (start, k, tau) grid, calibration table, weak-group class shares, recommended configuration |
| `data/processed/fork_merge/sim_r8.json` | 63,631 | `3029eec83c41760a270761f5e26d1e5a175923b3be361cbeb700b40f8e3ea390` | no | `--source r8`: R8 calibrated lists (val_preds_<cell>, C3h rebuilt), merge variants a/b/c x scenarios, validation-optimism sensitivity d 0.7 / 0.5 |
<!-- A2:fork-merge:end -->

## R5 feature store and R8 ranker
<!-- R5R8:start -->

Built by `nice -n 10 python scripts/build_features.py --config configs/r5_features.yaml --panel fast`
(`casmi.features.build_tables`: the protocol-v2 cells C1, C2-NP, C2-PC through
`validation.evaluate_v2` with the R5 stages; resumable per (set, cell)). Layout of
`data/processed/features/<panel>/` (not tracked):

| file | content |
|---|---|
| `<set_slug>__<cell>.parquet` | one row per shortlisted candidate: ids (set, cell, molecule_id, ik14, smiles, formula, tier, db_tier, source), every numeric pool column as float32 (mono_mass, query_mass, cid, np_row float64), `score` (b1 fusion on the shortlist), `is_truth`, `pool_rank` |
| `<set_slug>__<cell>__pools.parquet` | per molecule: rows in the full 10 ppm window (`n_full`) and in the shortlist (`n_kept`) |
| `<set_slug>__<cell>__results.parquet`, `base_results.parquet` | the build run's v2 result table (b1 fusion on the shortlist; `in_pool_main` = truth in the full window). NP-TIMS C1 / C2-NP of the fast panel: rows of `results_v2_b1_library_prior` (same molecules and flags; the first build was OOM-killed after those cells, their tables were kept) |
| `_keys.parquet` | metric-key cache of the rescoring (`validation.save_pool_keys`) |

Ranker models: `python scripts/train_ranker.py fit --features data/processed/features/fast --gate`
writes `models/ranker/v1/` (`full_seed<k>.txt`, `base_seed<k>.txt` LightGBM text boosters,
`meta.json` with feature lists, gate threshold, calibration coefficients, training stats).
Out-of-fold ranked candidates with calibrated `p_true` for Track A2:
`data/processed/ranker/val_preds_<cell>.parquet` (molecule_id, set, cell, rank, ik14, smiles,
score, p_true, is_truth, source, fold, mkey; top 50 per (molecule, cell), ik14 de-duplicated;
`p_true` cross-fitted by fold).

Kaggle datasets (private): `casmi-r5-code` (src/casmi, scripts, configs, splits; job code for
the feature builds), `casmi-val-inputs` (validation queries and truth tables, truth_keys,
train structures.parquet, mkey cache; 82.7 MB).

Fast panel build (2026-11-27, `configs/r5_features.yaml`): 989,171 candidate rows, 2,213 (molecule,
cell) groups, 214 columns, 255 MB on disk (`np_tims__C1` 28.3 MB, `np_tims__C2-NP` 28.5 MB,
`np_other__C1` 50.7 MB, `np_other__C2-NP` 84.4 MB, `syn_tims__C2-PC` 61.6 MB). Two builds of the same
cells are byte-identical (checked on 6 molecules per set, every table and results file).

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `models/ranker/v1/full_seed0..4.txt` | 1,086,661 to 1,087,503 each | `459e86d3120daf38` (seed 0) | LightGBM text, 300 trees, 171 features (b1, priors, fragments, analogs, encoder stubs) |
| `models/ranker/v1/meta.json` | 5,121 | `a662ee5bc363b326` | features, seeds, calibration coefficients, importance |
| `data/processed/ranker/val_preds_C1.parquet` | 2,308,712 | `e14ec4107f4a5671` | out-of-fold top 50, p_true |
| `data/processed/ranker/val_preds_C2-NP.parquet` | 3,206,947 | `fa053115ee3224ee` | |
| `data/processed/ranker/val_preds_C2-PC.parquet` | 1,473,471 | `57ef91f9c3465545` | |

Kaggle: `casmi-ranker` v1 (models/ranker/v1, 5.4 MB), `casmi-code` (R5/R8 code, version after 2026-11-27 21:30).
<!-- R5R8:end -->

<!-- R2:extlib:start -->
## External spectral libraries (R2)

Built by `scripts/build_extlib.py` (stages in its docstring; `casmi.extlib` parsers, filters and
dedup; stage `lib_ext` in `casmi.libmatch`). Rebuild from public URLs:
`nice -n 10 python -I scripts/build_extlib.py --stage all --n-jobs 2` (fetch + stage per source,
then finalize, keys, library, calibrate, evaluate, c2zen, holdout, crosscheck, report), then
`--stage extonly` and `--stage cleanup`. Measured (shared machine, load 5 to 11 on 4 CPUs): stage
about 70 min (2026-11-20), finalize 66 s, keys 86 min (146,321 mkeys on 2 cores, cached in
`mkey_cache.parquet`), library 18 s, calibrate 6 min, evaluate 4.4 min, c2zen 8 s, holdout 15 s;
peak RSS 2.1 GB (build stages). Raw downloads (2.6 GB) and staged parts (0.8 GB) were deleted by
`--stage cleanup`; `data/external/extlib/<source>/downloads.json` keeps url, size and sha256 of
every download, `staging/<source>/stage_info.json` the drop counts.

Sources (per-record `licence` and `source_id` columns in every file; `casmi.extlib.SOURCE_INFO`):
MassBank 2026.11 (CC BY, CC BY-SA per record), GNPS libraries of type GNPS / IMPORT (CC0 deposits;
imports keep their licence), GNPS multiplex synthesis library (CC0), MoNA experimental spectra
(CC BY 4.0 default), MSnLib v8 (CC BY 4.0), Enveda-180 Zenodo (CC BY 4.0), MassSpecGym 1.5 (MIT),
`taeyangg4/casmi26-extlib-gnps-full` (CC BY-NC-SA, 54 records left after dedup). NIST: any record
whose provenance names NIST is dropped (MoNA 5,846 dropped); the only NIST-related records kept are
10 spectra of the host-approved GNPS-NIST14-MATCHES library; no other kept record names NIST in
sub_lib, source_id, licence, instrument or spectrum id (checked 2026-11-27).

| source | in | after filters | after dedup | structures | new ik14 | new mkey | new in NP | new in PubChem | instruments |
|---|---|---|---|---|---|---|---|---|---|
| massbank | 144,692 | 83,388 | 5,251 | 477 | 343 | 342 | 243 | 315 | orbitrap 3,954, qtof 1,296, other 1 |
| gnps | 956,703 | 661,806 | 3,980 | 1,758 | 1,113 | 943 | 215 | 336 | orbitrap 3,700, qtof 273, other 7 |
| mona | 1,760,670 | 226,357 | 8,899 | 3,641 | 2,032 | 2,019 | 641 | 1,864 | other 5,784, orbitrap 1,849, qtof 1,266 |
| msnlib | 560,017 | 482,216 | 444 | 84 | 17 | 17 | 2 | 17 | orbitrap 444 |
| gnps_multiplex | 493,935 | 451,208 | 365,304 | 142,440 | 139,582 | 138,509 | 1,082 | 10,573 | orbitrap 365,304 |
| enveda180 | 1,175,202 | 1,143,351 | 68,379 | 20,527 | 3,161 | 3,161 | 6 | 3,065 | timstof 68,379 |
| massspecgym | 231,104 | 184,762 | 3,411 | 416 | 159 | 30 | 82 | 152 | orbitrap 3,097, qtof 249, other 65 |
| kaggle_gnpsfull | 198,581 | 193,648 | 54 | 50 | 24 | 24 | 22 | 24 | orbitrap 36, qtof 18 |
| total | | | 455,722 | 169,116 | 146,321 | 144,944 | 2,191 | 16,240 | |

"Dedup" keeps a spectrum of a train structure only for an (ik14, adduct, instrument family) that
train lacks and when it is not near-identical (cosine >= 0.99) to a train spectrum of the same
(ik14, adduct); across sources the first in `SOURCE_ORDER` wins. 95 percent of the new structures
come from the multiplex synthesis library (combinatorial products, mostly absent from PubChem).
Crosscheck (`crosscheck.json`): of the public dumps' structures absent from train, ours miss 2,250
(taeyangg4) and 4,427 (takumuhata); the 7,608 of samartalwar's MassBank set are EI / GC MS1 records
(not MS2).

| file | bytes | sha256 | notes |
|---|---|---|---|
| `data/processed/extlib/library/` | 365,398,107 | `library_info.json` `c74d4b615c3ccf2c20da33ce98925533e18a35713f10089d3c36d2799aeb2b90` | `Library.build(final files, precleaned=True)`: 455,722 spectra, 169,116 structures, 195,313 consensus, 16.4M peaks; `ingest_lib` = `ext_<source>` |
| `data/processed/extlib/library/ext_structures.parquet` | 5,331,848 | `ff450697c2076461131134a58881dd4277aee35dc89d122a68ce1e4b37395331` | ik14, mkey, in_train, mkey_in_train, in_np, in_pubchem, sources, n_spectra (lib_ext masks) |
| `data/processed/extlib/structures.parquet` | 9,867,714 | `72b25c25cb58c34a8f14b9d1558773344536a606b63175d84d6cf004189bc9c9` | same columns plus smiles, mkey_status |
| `data/processed/extlib/extlib_gnps_multiplex.parquet` | 116,485,671 | `559894e5ff8124a8910b84b6d13d3df23cf689fea1e7d0d915df4dd472a11dca` | final file (FINAL_COLUMNS, peaks cleaned, mkey, licence, source_id) |
| `data/processed/extlib/extlib_enveda180.parquet` | 23,383,763 | `116b65d10843e547d67f48a8ad2697c17159b3ce8cd614bb4378ca183122db1a` | final file |
| `data/processed/extlib/extlib_mona.parquet` | 2,587,180 | `216cada89efa74775514b30d45281dec373c932d3440192f7f463b135eb7aa28` | final file |
| `data/processed/extlib/extlib_gnps.parquet` | 1,706,829 | `d2d5c270411b480f58db17e8e329c84eab87e77041c8cf6f3efb4365336bbdd6` | final file |
| `data/processed/extlib/extlib_massspecgym.parquet` | 823,370 | `67dc9567d65178d6ce4a9e1657384d912191cb2d9c7deb019ec77f6e32cc3629` | final file |
| `data/processed/extlib/extlib_massbank.parquet` | 664,794 | `23295a559bc984e416686e4f7111c427fe2ba5c6f1fac7d4987e48f3c2e86322` | final file |
| `data/processed/extlib/extlib_msnlib.parquet` | 131,243 | `7010ad977a3dbed6faf407fb16d4175bc4db7fa79272a91e0fd8ff98916dbd9c` | final file |
| `data/processed/extlib/extlib_kaggle_gnpsfull.parquet` | 22,921 | `d2a84c566723f68518122d230d0a9339d1b458a7ee52088f929017846f56d0a8` | final file |
| `data/processed/extlib/holdout_ext.parquet` | 240,586 | `ddef8264418ac357cd53d35699c6a5d1065dcee1e752a5d118feb80d211c9ebb` | per holdout_v1 row: ext_sources_any, n_ext_lib_any, n_ext_spectra_any (staged, pre-dedup), n_ext_lib, n_ext_spectra (final); read by `make_splits.py --v2` (R1) |
| `data/processed/validation/queries_c2_zen.parquet` | 20,659,857 | `cc72468cee8df8c65ad8482911dd1b61a2555e382f16e4453ccf3d3b123902aa` | C2-ZEN queries (test schema): 1,500 molecules, 3,928 spectra (2.6 per molecule), raw Zenodo peaks with the test cleaning |
| `data/processed/validation/truth_c2_zen.parquet` | 149,090 | `728fc6797866070d2b5c08eb46901e189f6574bbe5f6a54c0d2a9717d260730a` | TRUTH_COLUMNS; molecules ZE00000..; folds 0-4 (311/287/308/287/307); 1,451 in PubChem, 3 in the NP tier; query_lib `ext_enveda180` |
| `data/processed/extlib/mkey_cache.parquet` | 2,653,238 | `92dc3dfa7b844d2a624457a81df84bb81ecb57925950f57fb8340ec710487ed5` | mkeys of the 146,321 new SMILES (saves 86 min) |
| `data/processed/extlib/*.json` | small | | finalize_info, report, calibration (+ calibration_queries.parquet), evaluation, extonly, variants_r2_extlib, crosscheck, c2zen_info, library_build_info, cleanup_info |

holdout_ext coverage (final / any staged): NP-TIMS 90 / 265 of 265 rows, NP-OTHER 433 / 3,146 of
3,188, SYN-TIMS 312 / 2,924 of 3,001. C2-ZEN and `n_ext_lib` enter `splits/holdout_v2.csv` when
R1 reruns `scripts/make_splits.py --v2` (not done here: R1 owns the split).

Kaggle: private dataset `ograhulrajkumar/casmi-extlib` version 1 (2026-11-27, 546,371,468
bytes, 136 files including MANIFEST.json; the contents of `data/processed/extlib/` after cleanup, plus
`validation/queries_c2_zen.parquet`, `validation/truth_c2_zen.parquet` and
`provenance/<source>/downloads.json`), mounted at `processed/extlib` (`scripts/package_kaggle.py`
ARTEFACTS), so the lib_ext stage finds `processed/extlib/library`. Restore locally by
downloading it into `data/processed/extlib/`.
<!-- R2:extlib:end -->

## Virtual-analog tier (R13)

Design, public comparison and pool schema: `docs/R13_VA.md`.

| artefact | where | size | notes |
|---|---|---|---|
| VA inputs (1,094,128 seeds, train / holdout keys) | `data/processed/va_inputs/`, Kaggle `casmi-va-inputs` v2 | 49 MB | `build_va.py inputs --all-train` |
| shard builds | Kaggle kernels `casmi-va-build-0..3` (CPU, 4.5 to 5.4 h each) | 4 x 708 MB | 103.5M products, 98.6M unique per shard, 879 seeds failed, none cut |
| VA tier v1 | Kaggle dataset `casmi-db-va` v1 (private), output of kernel `casmi-va-build-merge` | 2,348,658,226 bytes (shards 2,302,288,075) | 86,013,802 rows, 120 shards of 10 Da, rows whose only seeds are train_x dropped; `_index.json` (rule table and statistics) sha256 of the local copy below differs only by the `local_compact_copy` block |
| local compact copy | `data/processed/db/va/` | 105 MB | only rows with n_seeds >= 2 (2,198,678 rows, 63 MB) + `seeds.parquet` (sha256 6e412183...) + `_index.json` (sha256 28b0f2a1..., `local_compact_copy` records the filter). The full tier lives only on Kaggle |
| holdout hits | `data/processed/validation/va_holdout_hits.parquet` | 0.3 MB | 17,708 rows, 2,628 holdout mkeys (sha256 c1c205bc...) |
| validation pack | `data/processed/va/valpack/`, Kaggle `casmi-va-val` v1 | 19 MB | molecules, queries, top-20 analog hits |
| reach tables | `data/processed/validation/va_reach_v2.{parquet,json}`, `va_reach_gen_v2.*` | small | section 5 of R13_VA.md |
| GEN candidates (fast panel) | `data/processed/va/gen_{C3h,C3e,C2f}.parquet` | about 40 MB | stage `gen` |
| scored pools | `data/processed/va/pools_{C3h,C3e,C2,C2f}.parquet`, `window_stats.parquet` | see R13_VA.md | stage `windows` (Kaggle `casmi-va-build-win-0..3`) then `pools` |

<!-- X1:listfuse:start -->
## X1 list-wide rank fusion, offline check (2026-12-07)

`python scripts/eval_listfuse.py --oof-nofrag <oof npy>` (53 to 63 s, peak RSS 1.1 GB). Bases: R8 v1 OOF
(`data/processed/features/fast/oof_r8final_all.npy`), R8 retrained without the fragment group (no encoder either:
`train_ranker.py cv --variants all-fragments --save-oof`, 198 s, OOF kept in the session scratchpad only) and the
stored b1 `score`; scorers: `frag_score` and encoder e1 (`scores_<cell>.parquet`). Top 25 from the OOF array is
identical to `val_preds_<cell>.parquet` ranks 1-25 (42,817 rows checked).

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `data/processed/listfuse/offline.json` | 85,341 | `7b215176a806447a` | per base, scorer set, k (5 / 10 / 20) and arm (a / b): MRR, gain + paired 90 % CI, top-1, leader changes, wins / losses, per cell and cell / set |

Verdict: arm (b) killed on every base, arm (a) killed on R8 and R8 without fragments (see the X1 report).
<!-- X1:listfuse:end -->

<!-- T1:anchor:start -->
## T1 test-anchored generation, offline mock (2026-12-07)

`python scripts/make_t1_anchor.py mock --spectra all|val` (about 105 s each, under 1.5 GB RSS). Mock M1: the 250
enveda-np-examples (valpack NP-TIMS), every molecule in turn the class-3 query; anchors oracle (true structure) or
pipeline (R8 rank 1 in C1 / C2-NP / a 16:38:46 C1:C2:C3 mix, 10 draws; anchor = outside the weak group of its world).

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `data/processed/t1_anchor/mock_all.json` | 22,363 | `1717acd0aefc3d18` | 1,184 spectra: network, H1 / H3 / reach / window per anchor mode and ranking order, rank-1 rule grid, kill check |
| `data/processed/t1_anchor/mock_val.json` | 22,307 | `db328718cc0e48c0` | same on the 599 valpack query spectra |
| `data/processed/t1_anchor/mock_rows_{all,val}.parquet` | 74,497 / 55,225 | `1ba77530786f7a33` / `ff6ea0f7f693b0fa` | one row per (mode, query, candidate) with features and truth flag |

Kernel `ograhulrajkumar/casmi26-0527-t1anchor` (private): fork + one cell, notebook `dist/kaggle/t1_anchor/`.
<!-- T1:anchor:end -->

<!-- E2:va_score:start -->
## E2 joint VA score, calibration and E4 check (2026-12-07)

Code: `src/casmi/va_score.py` (Kaggle scorer `VAScorer`, `va_score`), `scripts/fit_va_score.py` (stages encode,
windows, fit, calib, e4, export), `tests/test_va_score.py`. Deployed weights: `configs/va_score.yaml` (2,716 bytes,
sha256 `0ce2649597e6f7d7`; window -4..+8 ppm, feature set "joint", calibration of p(top) on the C3h 60 / C2-NP 40 mix).
Published in Kaggle dataset `casmi-code` version 5 (private); the encoder checkpoint comes from `casmi-encoder-models` v1.

| file (`data/processed/va_score/`) | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `enc_c3h_tta.npz` | 60,021,988 | `659a78946307b8b8` | E1 focal_con encodings (tta) of the 3,250 C3h molecules (valpack queries, encode_frame); 1,700 s on 3 threads |
| `windows.parquet` | 40,910,747 | `cc0a132fe0b0ed78` | 937,642 rows: compact-tier rows within 10.5 ppm of E1's simulated query mass + one virtual truth row per molecule; full / C3h / C3e counts, encoder scores |
| `molecules.parquet` | 291,339 | `c772632b4dd54e28` | molecules with fold, simulated error e_sim and q_sim |
| `fit_report.json` | 11,016 | `6fa5d954b3307ba2` | cross-fitted top-1 / top-5 / MRR per feature set, window, cell; weights |
| `oof_scores.parquet` | 366,478,645 | `627af5a04fc1cefa` | OOF joint scores per world (c3h, c3e, c2) and window |
| `calib_report.json`, `calib_rows.parquet` | 6,011 / 540,988 | `09b1d4e5af209c40` / `a085476821620944` | reliability, precision by threshold, calibration model, per-molecule rows |
| `gain_report.json` | 8,289 | `3a6e9f7382f47c16` | E1 `board_gain` of rank2 / rank3 / replace rules with the calibrated p |
| `e4_report.json` | 35,030 | `5134115c6dccb269` | E4 rank-1 replacement gates on the fast-panel mix (R8 leader stand-in) |
<!-- E2:va_score:end -->

<!-- E5:va_reach:start -->
## E5 VA reach extension: n_seeds >= 1 windows (2026-12-07)

Code: `scripts/fit_va_score.py` stages `full_windows` (streams the 120 shards of the full tier, kernel output
`casmi-va-build-merge/va`, one shard on disk at a time), `full_score` (C3h-masked counts, virtual truth rows, E1 encoder
scores for a random 1,000-molecule subset, seed cfg.seed + 5) and `full_fit` (single tier, two tiers, calibration,
rank-2 gain, Kaggle cost inputs). Not deployed: `configs/va_score.yaml` and casmi-code v5 are unchanged.

| file (`data/processed/va_score/full/`) | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `rows.parquet` | 620,481,238 | `78decc99eea003b7` | 15,320,976 full-tier rows within -4..+8 ppm of the simulated query mass of the 3,250 C3h molecules |
| `test_window_rows.parquet` | 11,289 | `16f5f3e1bb3955cd` | full-tier row counts in the -4..+8 ppm windows of the 400 visible test molecules (1,113,132 rows) |
| `scored.parquet` | 162,812,962 | `1e0e06089fcc51ff` | 4,516,449 rows of the 1,000-molecule subset with C3h counts, virtual truths, tb, rate, encoder scores |
| `score_info.json` | 120 | `38f00a2db5208203` | fingerprint count and time of `full_score` (3,468 s on 3 processes) |
| `e5_report.json` | 17,583 | `d744b6d3f69bed2f` | E5 metrics: single tier, two tiers, calibration, rank-2 gain, window sizes, cost inputs |
| `batches/scored_b000..b044.parquet` + `score_info_b*.json` | 435,522,534 (90 files) | per file | the other 2,250 C3h molecules (10,806,402 rows), `full_score --batch 50`, one checkpoint per batch |
| `e5_ckpt/fold0..4.json`, `all.json` | 11,140 (6 files) | - | per-fold weights of `e5_fit` (reused on a restart when the input files are unchanged) |
| `e5_fit_report.json` | 8,267 | `7cf18a37134bcd82` | final E5 fit on all 3,250 molecules: top-1 0.3145 / top-5 0.3935 / MRR 0.3496 vs E2 0.280 / 0.3348 / 0.3042; calibration, rank-2 gain |
| `e5_calib_rows.parquet` | 289,983 | `fbf4572482c8b029` | per molecule of the C3h 60 / C2 40 mix: best row, calibration features, OOF p |
| `../gain_nw_report.json` | 7,251 | `83842eaecd58b563` | VA-NW gain check (non-weak fork q 0.6, r2 0.15, r3 0.03; rank 2 at p >= 0.5, rank 3 at 0.10..0.5) for E2 and E5 |

Deployed: `configs/va_score_e5.yaml` (3,018 bytes, sha256 `d2b29b39f1e17778`; `one_flag: true`, `min_seeds: 1`) in
Kaggle dataset `casmi-code` version 6 (private, 80,240,180 bytes, of which 78 MB is another agent's
`scripts/class3_probes/_out`). `configs/va_score.yaml` and the v5 behaviour are unchanged
(`tests/test_va_score.py::test_v5_outputs_byte_identical` against `tests/data/va_score_v5_ref.py`, the v5 file).
Windows on Kaggle: `casmi.va_score.load_windows(VATier("/kaggle/input/casmi-db-va"), masses)` (dataset
`casmi-db-va` v1, 2,348,658,226 bytes).
<!-- E5:va_reach:end -->

<!-- BANK:v1:start -->
## Labelled bank v1 for offline fork runs (2026-12-07)

`scripts/build_bank.py` (`fetch`, `build`, `score`): a fake test set in the exact `test.parquet` schema (column
names, order and arrow types checked against `data/raw/test.parquet`) of 400 molecules absent from train by
metric key and by plain InChIKey14. Sources: 392 Enveda-180 Zenodo out-of-train structures (Bruker timsTOF Pro 2,
CC BY 4.0) and 8 molecules of `istinetz/v7c-100mol-val` (CC0; 7 MetaSci MSV000101494 standards, 1 Enveda labdane;
their collision energies are unknown and base_peak_intensity is null, as published). Peaks are the RAW Zenodo
peaks: the public test spectra are exactly the Zenodo peaks with m/z rounded half-up to 4 decimals and divided by
the largest one (918 of 1,213 rebuilt exactly; the Zenodo peaks already end at precursor + 2.19 Da, so a 2.0 Da cut
would remove peaks the test keeps). Filters: adducts of the public test only, raw base peak >= 1,000, precursor
error <= 5 ppm, >= 4 peaks; molecules with >= 2 [M+H]+ / [M-H]- spectra, equal quotas over mass bins, NP_Score
first inside a bin; 3 to 4 spectra per molecule picked for new polarity and CE class. Result: 1,294 spectra
(3.2 per molecule), [M+H]+ 89 percent, [M-H]- 9 percent, 66 molecules with both polarities, mass 182 to 468 Da
(the Enveda pool has nothing heavier), NP_Score median -1.46 (drug-like library; 15 molecules NP-like), 387 of 400
in our PubChem tier, 9 in the NP tier.

Leakage (`leakage.json`): bank keys against the structures of the spectral libraries the 0.527 fork can read,
by InChIKey14 and by metric key (keyed for same-formula non-train structures): taeyangg4 extlib-gnps-full 0,
samartalwar MassBank harmonised 4 (MetaSci molecules, dropped), DreaMS Enveda-180 index of the v4g assets 0 (it is
the 1,153,785 train rows), NP knowledge table external reference spectra 0, sanpier catalogue panel 0, sanpier
spectrum-model molecules 0. Scorer models (sanpier v1, bgunshui v2, x1full, popwenman v80, fr3to25, fold-safe
FPNets) are trained on train.parquet only by their configs; jnliang v7 to v11 by their kit docstrings.

Our b1 (`configs/b1_library.yaml`) on the bank: MRR@25 0.012 (Enveda part 0.0006, 1 of 392 in the top 25; v7c part
0.56), median 11,000 candidates per molecule.

| file (`data/processed/bank/`) | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `bank_test.parquet` | 5,439,816 | `ab002a9a58469c9a` | test schema; molecule_id `m_` + 6 hex, spectrum_id `s_` + 8 hex, none in the public test |
| `bank_truth.parquet` | 44,322 | `9937ed8bfdf93c6f` | molecule_id, smiles, ik14 (metric key), ik14_plain, source, np_like, np_score, class_tag, in_pubchem, in_np, formula, mono_mass, n_spectra, n_available |
| `bank_sample_submission.csv`, `bank_info.json`, `leakage.json` | 43,619 / 3,856 / 1,572 | | format example, build statistics, per-library hits |
| `zen_raw_subset.jsonl.gz` | 29,424,064 | | the 14,513 raw Zenodo records `build` reads (`fetch` output) |
| `b1_bank_v1.csv`, `b1_bank_v1_score.json`, `b1_bank_v1_molecules.csv` | | | b1 run and score |

Kaggle: private dataset `ograhulrajkumar/casmi-bank-v1` version 1 (bank_test, bank_truth, sample submission,
info, leakage, MANIFEST). Never attach it to a kernel that is submitted: bank_truth is inside.
<!-- BANK:v1:end -->

<!-- FWD:v1:begin -->
## X3 forward MS/MS model (2026-12-07)

Code: `src/casmi/fwdmodel.py` (model, `score`, `score_lists`, training loop), `scripts/build_fwd_data.py`,
`scripts/train_fwdmodel.py`, `scripts/eval_fwdmodel.py`, `scripts/kaggle_fwd.py`, `tests/test_fwdmodel.py`; config
block "Forward MS/MS model" (`fwd_*`) in `src/casmi/config.py`. NEIMS-style MLP: Morgan count FP (r2, 4096) plus 16
descriptors, FiLM meta (adduct, polarity, CE, instrument, precursor), forward, reverse (neutral loss) and gate heads
over 1,500 nominal bins plus per-bin mass defect; score = mean over the molecule's spectra of the cosine between the
predicted and measured binned spectra (`fwd_sigma_da` defect kernel). Training data: encoder bundle_v3 (Kaggle
`casmi-encoder-bundle` v4, holdout molecules excluded), library shares `fwd_train_lib_shares`; structures with
hash(ik14) % 50 == 0 kept out for the validation loss.

Run: one private CPU kernel `ograhulrajkumar/casmi-fwd-train` (internet off, no GPU), arm `cpu` (hidden 768, 3
blocks), 41,022 steps in 217 min; validation cosine 0.47 (train 0.70), flat after step 13,000. CPU scoring: about
2,700 pairs/s in the kernel; 9,999 pairs (9 spectra x 1,111 SMILES, with featurising) in 6.2 s locally.

Gate (`models/fwd/v1/gate_report.json`): isomer AUC 0.885 NP-TIMS / 0.815 NP-OTHER (encoder 0.924 / 0.833,
MetFrag-lite 0.733 / 0.764); eval_listfuse lists (1,713) in-list MRR 0.401, top-1 0.230 (encoder 0.449 / 0.288, base
0.839 / 0.788); every fusion arm is <= 0 MRR on the pooled lists (k-RRF and weighted RRF, arms a and b); cross-fitted
R8 + w*z(fwd) per cell -0.0066 to +0.0059 (pooled about 0). Within-list Spearman with the encoder 0.37. Killed; not
used by any pipeline.

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `data/processed/fwd/train_struct.npz` | 132,960,860 | `5d940116d03fc90d` | structure features of bundle_v3 structures (CSR counts, desc, ok, in_np, ik14); holdout rows disabled |
| `data/processed/fwd/eval_struct.npz` | 103,652,554 | `205034ad1a2fbc6e` | structure features of the evaluation candidates (row = `srow` of eval_smiles) |
| `data/processed/fwd/eval_smiles.parquet` | 4,423,492 | `5d7afc4b730d4d61` | srow, smiles of the evaluation candidates |
| `data/processed/fwd/eval_iso.parquet` | 13,950,743 | `9ab8431454f14c39` | same-formula isomer panel (NP-TIMS, NP-OTHER) with frag_score, enc_cos, enc_ll, score, is_truth |
| `data/processed/fwd/eval_r8.parquet` | 7,026,627 | `933ea0ce0a2b40cd` | R8 OOF lists C1, C2-NP, C2-PC |
| `data/processed/fwd/info.json` | 1,227 | `864e4e854acc0148` | build statistics |
| `data/processed/fwd/scores_v1/scores_iso.parquet`, `scores_r8.parquet` | 10,481,640 / 4,221,124 | `307b5378597de11b` / `5ec3b7c302b66c41` | v1 model scores (in-kernel) of the two panels |
| `models/fwd/v1/fwd_model.npz` | 22,130,842 | `5bf2c430b6a2a997` | float16 weights plus spec_json; `train_log.csv`, `summary.json`, `gate_report.json` beside it |

Kaggle (all private): dataset `ograhulrajkumar/casmi-fwd-data` v1 (the `data/processed/fwd` build), dataset
`ograhulrajkumar/casmi-fwd-model` v1 (fwd/v1 weights and logs, `code/casmi`, `code/scripts`, README), kernel
`ograhulrajkumar/casmi-fwd-train` v1 (output: model, logs, scores).
<!-- FWD:v1:end -->

<!-- NLC:cell:start -->
## NLC weak-tail rerank arm (2026-12-07)

What: one CPU cell appended after the last cell of our 0.527 fork (after STRAT and the proof cell). For each molecule
with `library_max < 0.50` (`frozen_candidate_evidence.parquet`, max over its rows) and >= 2 candidates it scores
every candidate by structure-conditioned neutral-loss consistency (NLC: share of MS2 intensity at precursor minus a
named loss that the candidate's structure can lose, positive charge-1 views only, native [M+H]+ first) and, inside
each same-formula group, re-sorts the members into the group's own slots by `z(1/rank) + 0.5 * z(NLC)`. Rank 1 is
hard-locked; rows outside the gate stay byte-identical (asserted); the 553k catalogue tail fill of the original is
disabled (its dataset is private). Guards: skipped when the notebook has run > 8.5 h at entry (NB_T0 or process
start), 900 s budget, any error keeps the fork's `submission.csv` (the commit run re-raises after restoring it; the
scoring rerun never raises). Log line `[nlc] {elapsed_h, weak, changed, rank1_changed, seconds, status, ...}`, report
`nlc_report.json`, pre-cell copy `submission_pre_nlc.csv`.

Provenance: a port of cell 45 of the public notebook `ctfxiao/cas-dec06-c2-0524-formal-v2` (adapter
`c2-wave-s1-20261206-r2`, Apache 2.0, credit ctfxiao). Control evidence: the same author's verbatim omer code
`ctfxiao/cas-dec06-c1-0524-clean` scores 0.524, the same code plus this cell 0.527 (docs/PUBLIC_FRONTIER_1207B.md
sections 0, 3.1, 4). The bundle was decoded statically and never executed; the scoring and rerank functions were
copied after a line-by-line review (no network, no credential reads, writes only under `/kaggle/working`). Not copied:
the base64/lzma bundle loader, the RDKit `pip install` subprocess path and its thread-count environment overrides,
the catalogue fill and its R3 table, receipts / report writers, and five bundle modules the adapter never imports.

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `scripts/nlc_cell.py` | 27,611 | `a9112c5f8b0d8aed` | the cell, inlined verbatim (settings header + file + call) |
| `scripts/make_nlc_cell.py` | 25,215 | `1d3a0fe174927ea5` | notebook / stack / push / status / fetch / check / local |
| `tests/test_nlc_cell.py` | 13,652 | `6029c3ea2df24640` | 18 offline tests (rank-1 lock, formula groups, HCOV, guards, fail closed, stacking, validation) |

Stacking: `python scripts/make_nlc_cell.py stack --nb dist/kaggle/va_insert/<va arm>.ipynb` inserts the NLC cell right
before the `va-insert` cell (base and VA cells unchanged, `va_insert` metadata kept, so
`make_va_insert.py push --nb dist/kaggle/nlc/<va arm>-nlc.ipynb --slug <va arm>-nlc` accepts it). Built:
`casmi26-0527-va-joint-nlc`, `casmi26-0527-va-joint2-nlc` (not pushed).

Kernel `ograhulrajkumar/casmi26-0527-nlc` v1 (private, GPU T4, internet off, the fork's Docker image, 23 datasets and kernel
source, no extra dataset; COMMIT_MODE smoke), pushed 08:34 UTC, COMPLETE after 2,842 s. Output
(`dist/kaggle/output/casmi26-0527-nlc_v1/`): `submission.csv` 400 rows, molecule_id set equal to
`data/raw/sample_submission.csv`, 1-25 guesses each, no NaN (sha256 `b124cfc959ab23b9`); `submission_pre_nlc.csv` is
byte-identical to the unpatched fork's smoke `submission.csv`, and the output equals a local run of the same cell on
that file. Log: `[nlc] {"elapsed_h": 0.77, "weak": 388, "changed": 4, "rank1_changed": 0, "seconds": 0.49,
"status": "applied", "exercise": true, "active": 12, "candidates": 300, "scored": 275, "rdkit": "2026.03.3"}`.
The commit run is a placeholder (12 smoke lists, enveda-180 training spectra, all library hits; the 388 'weak' lists
hold one entry), so with the commit exercise the 4 changed lists only prove the plumbing; the scoring rerun gates on
`library_max < 0.50` only.
<!-- NLC:cell:end -->

<!-- VAPC:start -->
## VA-PC offline test (2026-12-07)

Question: should one-edit products that ARE PubChem compounds (3.9M of the 103.5M VA products, dropped by the
novelty filter) go back into the VA windows? Go rule: top-1 on PubChem-only NP-like molecules >= 0.10 AND C3h
top-1 falls by no more than 0.01.

**Verdict: KILL.** Both conditions fail. PubChem-only top-1 is 0.019; the ceiling is the reach of 0.147, and a
leak-free estimate of the full joint score gives 0.062. C3h joint top-1 falls from 0.280 to 0.242 with the E2
weights (-0.038) and to 0.246 after a cross-fitted refit (-0.034). No n_seeds gate meets either condition. The VA
cell, `configs/va_score*.yaml` and casmi-code stay unchanged.

### Sources

- **(a) VT `ishankarnick/casmi26-vt0`.**
  - Only on Kaggle (4.54 GB). Locally there is nothing but `vt_tf_names.json` and `derive.py.txt`.
  - Read in kernel `casmi-vapc-vt`: 47,702,392 rows.
  - Our 7,702 query windows (-4.5..+8.5 ppm) hold a median of 1,184.5 VT rows. Of these, 13 are PubChem and 1 is
    PubChem with npar >= 2 (25,029 such rows over all windows).
  - 81 to 84 percent of those rows are also in (b). (b) has 3 to 5 times more rows per window (C3h median 9
    against 2). Spearman between our n_seeds and VT npar: 0.52 to 0.62.
  - VT reaches 0.26 percent of the PC-train truths without masking, against 54.6 percent for (b). The truths are
    train structures, which VT may leave out.
  - So (a) is a sparse subset of (b) and cannot be scored on the PubChem-only queries. The test uses (b).
- **(b) Our products with the PubChem filter inverted.**
  - Targeted enumeration: only the (seed, rule) pairs whose product mass (seed mass + rule delta) lands in a query
    window, -4.5..+8.5 ppm.
  - Size: 985,182 seeds, 25,762,544 pairs, 21.9M products, 1,063,640 PubChem product rows (NP-tier and train
    flags kept), 120,204 failed products.
  - Ran on Kaggle CPU kernels `casmi-vapc-enum-0..2`, 4 workers each, 3,851 to 4,430 s per kernel.
  - Window rows follow the VA rules:
    - NP-tier and train rows are dropped, except the query's own truth keys.
    - Rows made only by train_x seeds are dropped.
    - The gate is n_seeds >= 2, as for the compact tier.

### Queries and world

- **C3h**: the 3,250 E2 molecules.
  - Truth keys and their Morgan-2 4096 Tanimoto >= 0.75 neighbours (NP tier plus train) are masked from the seeds.
    The truth enters as a virtual row with masked counts.
  - VA-PC rows that are the truth's own PubChem keys (1,437 rows in 1,357 windows: other drawings or tautomers of
    the truth) are removed, so they count neither as hits nor as decoys.
- **PC-train**: the doc's PubChem-only NP-like train structures, 3,492.
  - Selection: np_score > 0.5, 200-700 Da, not enveda-180, in PubChem, not in the NP tier, db_filter_ok. That gives
    3,523, minus 31 holdout keys.
  - Same masking (each molecule's own neighbours).
  - Query mass: mono mass plus an NP-TIMS ppm error draw.
  - The E1 encoder trained on their spectra, so its terms are leaky on this set. It is scored with the E2 family
    terms only (ls, lpp, rate, tb), plus the transfer estimate below.
- **PC-syn**: 960 SYN-TIMS holdout molecules that are PubChem-only (222 NP-like). This was meant as the leak-free
  set for the encoder, but it is unusable: reach is 0.001 even unmasked, and 0.0 in VT.
- **Score**: the E2 conditional logit with the same features. VA-PC rows get the compact-row features, and encoder
  z-scores are taken within each window (-4..+8 ppm).
  - Cross-fitted over 5 folds: the E2 folds for C3h, `int(ik14[:6], 36) % 5` for the PC queries.
  - Refits use the same folds.

### Results (`eval_report.json`, `sens_report.json`)

| measure | without VA-PC rows | with, E2 weights | with, refit |
|---|---|---|---|
| C3h joint top-1 / top-5 / MRR | 0.280 / 0.335 / 0.304 | 0.242 / 0.314 / 0.274 | 0.246 / 0.315 / 0.277 |
| C3h family-terms top-1 | 0.224 | 0.171 | 0.171 |
| C3h n_seeds-only top-1 | 0.202 | 0.162 | 0.162 |
| PC-train reach | 0 | 0.147 | 0.147 |
| PC-train top-1 / top-5 / MRR (family terms) | 0 / 0 / 0 | 0.019 / 0.045 / 0.032 | 0.019 / 0.046 / 0.032 |

- **C3h windows**:
  - Reach stays at 0.422, because VA-PC rows add only decoys there.
  - VA-PC rows per C3h window (masked counts): median 7.5, mean 37.9, p90 103, 82 percent of windows nonzero. The
    compact rows have median 82, mean 258.
  - Also removing the VA-PC rows that are Tanimoto >= 0.75 neighbours of the truth changes nothing (0.2418 with
    or without).
- **Gate on the VA-PC rows** (keep only n_seeds >= k):

  | k | C3h top-1 | PC-train reach | PC-train top-1 | VA-PC rows per C3h window (mean) |
  |---|---|---|---|---|
  | 2 | 0.2418 | 0.147 | 0.0191 | 37.9 |
  | 3 | 0.2437 | 0.064 | 0.0160 | 15.2 |
  | 4 | 0.2458 | 0.030 | 0.0093 | 7.6 |
  | 5 | 0.2520 | 0.013 | 0.0050 | 4.4 |
  | 8 | 0.2622 | 0.002 | 0.0004 | 1.2 |

- **Transfer estimate (full joint score on PC-train)**:
  - Inputs: C3h P(top-1 | reached) by truth n_seeds (2: 0.349, 3: 0.409, 4-5: 0.608, 6-9: 0.681, 10+: 0.814),
    weighted by the bins of the 513 reached PC-train truths (291 / 118 / 83 / 16 / 5), times the reach 0.147.
  - Result: 0.062.
  - Reaching 0.10 needs P(top-1 | reached) >= 0.68. C3h gets there only for truths with n_seeds >= 6, which is 4
    percent of the reached PC-train truths.
  - PC-train windows are smaller (median 92 rows against 252), but not by enough to close the gap.
- **Mixture refit with a VA-PC indicator**: the indicator weight is -4.89 and C3h is 0.2794. The fit pushes every
  VA-PC row below the compact rows, so it is the same as leaving them out.
- **Masking caveat**: unmasked, PC-train reach would be 0.546. That world is leaky (the truth's train analogues
  act as seeds) and is not the agreed C3h world.
- **Cost, for any retry**: the targeted enumeration for the 400 visible test molecules is about 2.9M pairs, about
  29 CPU-min.

### Artefacts

| file (`data/processed/va_score/pc/`) | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `queries.parquet` | 1,005,805 | `ba9d71f5e31ba6b4` | 7,702 queries (C3h 3,250, PC-train 3,492, PC-syn 960): q_sim, fold, ik14_group, mkey, np_like |
| `targets.parquet`, `targets_info.json` | 311,083 / 167 | `3cb20ed7e93f21c7` / `192b18e77e26f9c9` | enumeration windows (-4.5..+8.5 ppm); 985,182 seeds, 25,762,544 pairs |
| `enum/pc_s{0,1,2}_p00{0,1}.parquet`, `enum/enum_info_s*.json` | 43,073,156 (9 files) | per file | 1,063,640 PubChem product rows: seed_id, ik14, smiles, formula, mono_mass, rule, n_rules, in_np, in_train |
| `vt/vt_pc_rows.parquet`, `vt/vt_window_counts.parquet`, `vt/vt_info.json` | 705,492 / 142,053 / 536 | `700526be4c354544` / `2c426da00209e4a3` / `fd4a6a67f2b66920` | VT PubChem rows with npar >= 2 in our windows; per-window VT counts |
| `vt/vt_pc_rows_ik14.parquet` | 599,822 | `59dfe42098bba8a7` | the same rows with InChIKey14 (vtcmp cache) |
| `pc_neighbours.parquet`, `masks.parquet` | 23,464,185 / 37,279,653 | `4167b56c9c2217e9` / `b425c37a275956bc` | Tanimoto >= 0.75 neighbours of the PC queries; masked seed ids for all queries |
| `rows_pc.parquet` | 26,756,682 | `c54942ef57a508a6` | 717,142 VA-PC window rows: n_seeds / n_pairs (all and masked), preferred seed and rule, ppm, is_truth, excl |
| `compact_pc.parquet` | 23,504,928 | `e88962ea3f8bc6fd` | 605,125 compact-tier rows of the PC queries with masked counts |
| `rows_pc_scored.parquet`, `compact_pc_scored.parquet` | 36,356,851 / 25,082,940 | `e1359119d69f498c` / `d993f2a6dd292a94` | plus encoder scores (enc_con, enc_fpcos, enc_bern), tan_truth, fp_ok |
| `enc_pcsyn_tta.npz`, `fps.npz` | 17,730,268 / 242,816,261 | `5068f26df8518150` / `e5ca5ccff949c9a4` | encoder output for the 960 PC-syn queries; fingerprint cache |
| `eval_report.json`, `sens_report.json`, `vtcmp_report.json` | 11,105 / 2,418 / 1,058 | `1977d56857136f7a` / `cf4bf7cddb5ef001` / `441db3017b125044` | results above |
| `kernels/` | 44,054,343 | - | kernel logs and outputs (the enum and vt files above are copies) |

### Code and Kaggle

- **Code**:
  - `src/casmi/va_pc.py`: targeted rule selection, the enumeration worker, window rows with masked counts.
  - `src/casmi/va.py`: `seed_products(..., codes=)` restricts a seed to a rule subset.
  - `scripts/eval_va_pc.py`: stages targets, enum, vt, push, fetch, rows, score, eval, vtcmp, sens.
  - `tests/test_va_pc.py`: 7 tests.
- **Kaggle** (all private): dataset `casmi-vapc-code` (the code plus `vapc/targets.parquet`, commit `18dff9ab6965`).
- **Kernels**: CPU, internet off.
  - `casmi-vapc-enum-0..2` (datasets casmi-va-inputs and casmi-db-pubchem).
  - `casmi-vapc-vt` (dataset `ishankarnick/casmi26-vt0`).
<!-- VAPC:end -->

<!-- W9ISDB:start -->
## W9 ISDB-LOTUS in-silico library (2026-12-07)

Kill test for FABLE_GOLD lever 5 (docs/W9_ISDB.md): KILLED, no Kaggle artefact made.

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `data/external/isdb_np/isdb_spectra.parquet` | 225,561,569 | `02d91f107e8b4724` | `hemantkumarbk/isdb-np-insilico-msms-library` (CC BY 4.0, ISDB v5.0.0 Zenodo 14887271); equals the published sha256 |
| `data/external/isdb_np/precursor_index.parquet` | 31,790,105 | `b5d6beb635f14fd8` | same source; equals the published sha256 |
| `data/processed/isdb/kill_v2all.json`, `kill_v2all_molecules.parquet` | | | `scripts/eval_isdb.py --tag v2all` |
| `data/processed/isdb/ext_isdb_{bank,bank_np,np_tims,np_other}.parquet` | | | molecule_id, key, score: `eval_bank_all.py --ext` format |
<!-- W9ISDB:end -->

## W6 NEG-GL: GLACIER-PosNeg on negative-only lists (2026-12-07)

See docs/W6_NEGATIVE.md. Kaggle (all private): dataset `ograhulrajkumar/casmi-w6-negl-bank` v1 (negl_items.json +
negl_items_manifest.json), CPU kernel `w6-negl-bank-cpu`, GPU arm `casmi26-0527-swap-negl`. Kernel source
`hukumjailer/casmi26-glacier-posneg-fold0`, `glacier_posneg_fold0.pt` sha256 `c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528`.

| file | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `data/processed/negl/bank_inputs/negl_items.json` | 2,326,340 | `2629fe01b3679118` | `scripts/negl_bank_inputs.py`: 222 runner items (negative spectra, truth + same-formula decoys) |
| `data/processed/negl/bank_inputs/cands.parquet` | 358,308 | `6b65bf9363baf207` | bank, molecule_id, smiles, is_truth, source, mkey, fold, polarity |
| `data/external/dmitriigluzdov_identity_folds/structures.parquet` | 23,795,229 | `7c16c4968a15956e` | copy of dataset `dmitriigluzdov/casmi26-identity-disjoint-validation-folds` (fold map) |
| `data/processed/negl/negl_{bank,banknp}_glacier_posneg_fold0[_honest].parquet` | | | molecule_id, mkey, score: `eval_bank_all.py --ext` format (`make_negl.py bank-scores`) |
<!-- W6NEGL:end -->

<!-- BANK:v2:begin -->
## Labelled bank v2 (prepared, not published; 2026-12-07)

`scripts/build_bank_v2.py` (`build`, `score`, `commands`; imports `scripts/build_bank.py`, which is unchanged) builds
NEW out-of-train timsTOF molecules, disjoint from bank v1, with v1's sources, cleaning and spectrum filters (test
adducts only, raw base peak >= 1,000, precursor error <= 5 ppm, >= 4 peaks), up to 4 spectra per molecule, NP-like
first, then drug-like by mass bin in tiers (>= 2 [M+H]+ / [M-H]- spectra, >= 2 spectra, 1 spectrum), cut into shards
of up to 400 (at most 3) dealt round-robin. The truth is written outside the shard directories.

Pool: the Enveda-180 Zenodo extras hold 3,161 out-of-train structures, but only 777 have a spectrum with a test
adduct (the other 2,384 have only in-source-fragment or dimer annotations: [M-H2O+H]+ 2,784 spectra, [M-H2N]+ 992,
[M-2H2O+H]+ 920, ...). Bank v1 took 392 of the 777, so bank v2 is ONE shard of 385 molecules (1,223 spectra), not
3 x 400. Its adduct mix is far from the test: 260 molecules are [M+NH4]+ only (869 spectra, 71 percent; the public
test has 4 of 1,213), 41 [M+Na]+, 27 [M+CH2O2-H]-, 11 [M+K]+, 7 [M+Cl]-, and only 39 have an [M+H]+ / [M-H]-
spectrum (truth column `regime`). NP-like: 4 (NP_Score >= 0; 0 in our NP-DB); NP_Score median -1.35; mass 241 to
399 Da; 375 in our PubChem tier; 30 single-spectrum molecules. Extras checked and not added (no new honest timsTOF
molecule): Enveda labdane record (all train or v1), v7c (all v1 or leaked), MetaSci MSV000101494 (peak lists not on
disk; 10 clean candidates, 9 in our NP-DB, mostly under 200 Da, would need the 163 rate-limited MGF downloads).

Leakage (`leakage.json`): 0 everywhere. Train (metric key and plain InChIKey14 both ways) 0, bank v1 0; the six
`build_bank.LIBS` libraries 0 each; our staged public libraries (GNPS, GNPS multiplex, MassBank, MassSpecGym, MoNA,
MSnLib, Kaggle GNPS-full) 0; scorer training sets: train.parquet-trained scorers 0, sanpier spectrum model 0,
DreaMS Enveda-180 index 0, stock ICEBERG / GLACIER (MassSpecGym 1.5 structures kept by our extlib staging) 0.

| file (`data/processed/bank_v2/`) | bytes | sha256 (first 16) | notes |
|---|---|---|---|
| `shards/casmi-bank-v2-s1/bank_test.parquet` | 6,012,254 | `b39c0e5af01b0ab7` | exact test schema; ids disjoint from the test, bank v1 and the NP bank |
| `shards/casmi-bank-v2-s1/bank_sample_submission.csv`, `bank_info.json` | 41,984 / 817 | `75adc988e910d40d` / `0554f3ad9685e528` | the Kaggle dataset casmi-bank-v2-s1 is this directory (no truth) |
| `truth/bank_truth_v2.parquet` (= `truth/bank_truth_s1.parquet`) | 44,989 | `3e36f2fe23df7e07` | v1's columns plus shard, tier, core_spectra, adducts, regime |
| `leakage.json`, `bank_info.json`, `COMMANDS.txt` | 3,972 / 6,001 / 931 | `29ede30081a312a3` / `4ead171950450929` | per-library hits, build statistics, the commands below |

Commands (nothing run): publish `python scripts/kaggle_publish.py --name casmi-bank-v2-s1 --title casmi-bank-v2-s1
--src data/processed/bank_v2/shards/casmi-bank-v2-s1 --message "bank v2 s1: test-schema bank, no truth"`; notebook
`python scripts/make_rrf_bank_v2.py notebook --dataset casmi-bank-v2-s1` (built: identical to the v1 bank notebook
but for the dataset); push `python -u scripts/make_rrf_bank_v2.py push --dataset casmi-bank-v2-s1 --wait --fetch
--max-requeue 1`; score `python scripts/eval_bank_all.py dist/kaggle/output/casmi26-0527-bank-v2-s1_v1 --truth
data/processed/bank_v2/truth/bank_truth_s1.parquet --test data/processed/bank_v2/shards/casmi-bank-v2-s1/bank_test.parquet`.
`scripts/make_rrf_bank_v2.py` registers the bank in make_rrf_bank.BANKS and its kernel in make_rrf.OWN_SLUGS at
run time (neither file is edited). Tests: `tests/test_build_bank_v2.py` (8).

GPU time per shard, from the bank v1 run (`casmi26-0527-bank-v1` vcurrent, T4, COMPLETE; `bank_stage_times.json`):
4.95 h wall for 400 molecules / 1,294 spectra (17,815 s summed over 45 cells). Nearly all of it scales with the
molecule count: the frozen 0.465 pipeline cell 3.19 h (engine lists 0.89 h, PubChem lists 0.90 h, GLACIER + ICEBERG
0.82 h, fusion / overlays 0.15 h, neural scorers 0.1 h), the VT virtual tier 0.69 h (CPU), cell 36 e160 with ICE /
GL 0.37 h, p5tail 0.33 h, the analog library 0.12 h, the rest 0.25 h. About 44.5 s per molecule, so the 385-molecule
v2 shard needs about 4.8 h (less if the forward models skip its [M+NH4]+ spectra); plan a 5 h GPU slot.
<!-- BANK:v2:end -->

## W12 DreaMS-only RRF arms (2026-12-07)

Built by `python scripts/make_dreams_arm.py validate --arm all` (18:05, git 7aa1b23, embedding scripts/hj_cell.py sha256
`63fa68c45b80486cf616c66d6c93a593e196d08d78be57a5dae99ab9432b7d22`, i.e. after W2's DreaMS-only import patch and his additive GLACIER-ft change; the
metadata carries the git hash, so a rebuild changes the sha256). Not pushed (GPU budget). Settings: HJ_FAMILIES dreams (dg0, dg1), HJ_W 0.5, HJ_MODE
'mlock', HJ_MLOCK_Q 0.5. Mounts: the base's sources + the four hukumjailer kernels (make_hjrrf.HJ_KERNELS).

| artefact | path | cells | size | sha256 | how to rebuild |
|---|---|---|---|---|---|
| swap + DreaMS | `dist/kaggle/dreams/casmi26-0527-swap-dreams.ipynb` | 42 (DreaMS at 40) | 954 KB | `ea72dbf90b1d98a9fe6fa5bf8ef0c3449e01c10932aac4799881de58f8d3774f` | `make_dreams_arm.py notebook --arm swap`; base = make_swap.build('swap'), checked equal to the pushed casmi26-0527-swap |
| nlc-swap + DreaMS | `dist/kaggle/dreams/casmi26-0527-nlc-swap-dreams.ipynb` | 43 (DreaMS at 42) | 983 KB | `f34004f80dccd08106b613c5b23a0517e5f07bb975067c27074fc1c43606de27` | `--arm nlc-swap`; base = make_swap.build('nlc-swap') |
| swap-fix + DreaMS | `dist/kaggle/dreams/casmi26-0527-swap-fix-dreams.ipynb` | 44 (DreaMS at 42, after dedup) | 962 KB | `1d1e6654c67518054ad89bdd64ed615b5c956fcb136456287554c482d3e1c512` | `--arm swap-fix`; base = make_fix.build('fix') |
| CPU timing kernel | `dist/kaggle/dreams/w12-dreams-cpu.ipynb` | 4 | 40 KB | `47a01b49ef843f35f4492285d46e5ab3d7648dae7594b4fa160339e9bc84cf1a` | `make_dreams_arm.py cpu-push` (private CPU kernel w12-dreams-cpu; built 17:17 on the cell before W2's patch; push answered HTTP 429, not confirmed) |

## W12 own DreaMS-GINE training notebooks (2026-12-07)

Built by `python scripts/make_dg_train.py validate` (git 5a22993; the header carries the git hash, so a rebuild changes
the sha256). Not pushed (GPU budget). Sources: the author's notebooks in `data/external/kaggle_notebooks/`
(hukumjailer casmi26-dreams-v3-fold1-isomer-hardened v1 `7fbd1475...`, casmi26-dreams-gine-fold0 v2 `1c8bff47...`,
casmi26-dreams-gine-fold1 v4 `22a91a9f...`; GetKernel text, pinned in the builder). Jobs and purpose:
docs/W12_DREAMS.md section 7.

| job | path | size | sha256 |
|---|---|---|---|
| v3-full | `dist/kaggle/dg_train/casmi26-w12-dg-v3-full.ipynb` | 75 KB | `c18c6b48db24aeba2f5562800a4fff004a79e234ff6cad553ef8277faf0fd824` |
| v3-f1 | `dist/kaggle/dg_train/casmi26-w12-dg-v3-f1.ipynb` | 75 KB | `eaafea853614486f4e95698103acd45f912cac997af5a1b7cc503043d9284e06` |
| gine-full | `dist/kaggle/dg_train/casmi26-w12-dg-gine-full.ipynb` | 82 KB | `940622810cd4e65517f7814a5997684ae95862e8243181f0c9317394188f77ef` |
| gine-full-hj | `dist/kaggle/dg_train/casmi26-w12-dg-gine-full-hj.ipynb` | 82 KB | `b9ecb802786493082940a38c46f10731947998dd8e3775a9374ff1d4dd73af48` |
| gine-f0 | `dist/kaggle/dg_train/casmi26-w12-dg-gine-f0.ipynb` | 80 KB | `797cc47bbfb3b7c2f0e70a80b0f59a7e248b64bd7a6e8eec709523383d5ca3dc` |
| gine-f1 | `dist/kaggle/dg_train/casmi26-w12-dg-gine-f1.ipynb` | 80 KB | `35d1049c17abf47de59255fc45d88480793c97c0f08090881056c1a8f4d10f5e` |
| gine-f1-own | `dist/kaggle/dg_train/casmi26-w12-dg-gine-f1-own.ipynb` | 80 KB | `d17820d827fc7be43acfecbb7556714dc84139770bcfdfe3d60a0b3212c5abad` |

## W19 fast-commit board notebooks (2026-12-08)

Built by `python scripts/make_fast.py notebook --arm <arm>` (docs/W19_FAST_COMMIT.md). The metadata carries the git
hash, so a rebuild changes the file sha256; the code sha256 (all code cells concatenated) is stable. File sha256 =
the text as last pushed (push time in `dist/kaggle/fast/pushes.jsonl`).

| arm | notebook | cells / gate | size | file sha256 (as pushed) | code sha256 (16) | pushed |
|---|---|---|---|---|---|---|
| swap-fix-b-src0 (final 1) | `dist/kaggle/fast/casmi26-0527-swap-fix-b-src0.ipynb` | 44 / 9 | 946 KB | `10cc3440ac81414f2840953564c9774591f67d1c4f548b4083e074653e65da99` | `1c19d8deb31cee44` | GPU v1 10:34 (after the CPU copy w19-fast-cpu-b v1) |
| swap-fix-nlc-src0 (final 2) | `dist/kaggle/fast/casmi26-0527-swap-fix-nlc-src0.ipynb` | 45 / 9 | 975 KB | `4c7017c260e0be1ea7721c05e1e4ae97a3d3919d1847bba23cc742efc245431f` | `1dbedfc69b11d8db` | GPU v1 11:05 (CPU copy w19-fast-cpu-nlc v1) |
| swap-fix-src0-fast (reference) | `dist/kaggle/fast/casmi26-0527-swap-fix-src0-fast.ipynb` | 44 / 9 | 946 KB | `0f68fc0e75356dec35555f0d77adfe7d6f1c6303cfc2115d7b45436f69ea51e8` | `1eb1deff3445bd12` | CPU copy w19-fast-cpu-plain v1 only |
| swap-fix-nlc-glft-src0 (final 2 + GL-ft fold 0) | `dist/kaggle/fast/casmi26-0527-swap-fix-nlc-glft-src0.ipynb` | 48 / 10 | 983 KB | `6687835446cb70bffc60d77c44b121d506ef5b5688e2521c0fc1f514ce665cbd` | `bf2eaa64e7099604` | CPU copy w19-fast-cpu-glft v1 only |

Gate cell `w19-fast-gate` sha256 (16) `d0ea50a2e88e4a55`. GL-ft checkpoint: `glacier_timstof.pt`, 60,520,479 bytes,
sha256 `72b891f88ffba5bb781ff91522dc63288bea2298d4916fd57879ed410e894d63`, kernel output
`hukumjailer/casmi26-timstof-glacier-fold0-np` v2 (public; trainer `train_timstof_glacier.py` in the kernel, sha256
(16) `1bbe6b92662b975e`). Fetched outputs: `dist/kaggle/output/w19-fast-cpu-{b,nlc,plain,glft}_v1/` (submission.csv
placeholder sha256 (16) `dcbae0ebd972ad2a`, run log with times, output file list).

## G4 arm-b cap 15 fast-commit notebooks (2026-12-08)

Built by `python scripts/make_fast.py notebook --arm <arm>` (docs/G4_RERUN_COMPUTE.md section 5). As for W19, the
metadata carries the git hash (`5d4e7aa` as pushed), so the file sha256 changes on a rebuild; the code sha256 (all
code cells concatenated) is stable. Analysis tables: `python scripts/g4_caps.py --json OUT.json`.

| arm | notebook | cells / gate | size | file sha256 (as pushed) | code sha256 (16) | pushed |
|---|---|---|---|---|---|---|
| swap-fix-b15-src0 (final 1, arm-b cap 15) | `dist/kaggle/fast/casmi26-0527-swap-fix-b15-src0.ipynb` | 44 / 9 | 946 KB | `89fb2f947c47c84f11f1f5185527e101acf5d2b7215c7d325b165242829f72a3` | `bd3e49084ed487e7` | CPU copy g4-fast-cpu-b15 v1 19:10 UTC; no GPU version |
| swap-fix-nlc-b15-src0 (final 2 + swap-b cell, arm-b cap 15) | `dist/kaggle/fast/casmi26-0527-swap-fix-nlc-b15-src0.ipynb` | 45 / 9 | 975 KB | `e42bceb90db05846e272364fb53d3cf7970998818042d32ee78f572b69227444` | `cd4b9689b61a3240` | CPU copy g4-fast-cpu-nlcb15 v1 19:10 UTC; no GPU version |

## G8 honest NP bank (2026-12-08)

Built by `python scripts/g8_honest_bank.py assemble --nparts 2` from the CPU rescore kernels `g8-npcv-cv-p0` /
`-cv-p1` v1 (docs/G8_HONEST_BANK.md). Not in git (dist/ and data/processed/ are ignored); rebuild with the commands
in section 6 of that doc.

| artefact | size | sha256 |
|---|---|---|
| `dist/kaggle/output/casmi26-0527-bank-npcv_v1/` (bank-np's files, four scorer dicts replaced, lists from e160 on replayed; `g8_manifest.json`) | 22 MB, 59 entries | see manifest |
| `.../bank_lists_final.csv` (= submission.csv) | | `b3eeb1dc62c8cc3b57f84000e024dc4055bcd55e3cf9f14be806db2ef5913fb8` |
| `.../bank_lists_nlc.csv` | | `dc0cfd8e82ccd4805cc13bdef421923cc87a5d45cc3ba82b07c5ed83cd723482` |
| `.../bank_lists_fork.csv` (= submission_pre_rrf.csv) | | `9793c5692864efc864a103d6b868d8be5863d6b6a7ab809c54e2622acdbde37d` |
| `.../w4_scores.json` (Stage-1 CV dicts, 222 lists) | | `275e57d90ea553c16e207f2ecab10bef1cb9bbc1087d7c4e1be7a8ec0dddb0e2` |
| `dist/kaggle/output/g8-npcv-cv-p0_v1/g8_scores_cv_p0.json` | | `324b9f71685095407fda3c4677e9051bd7d2909aa1a5dc03a5cb461bb7caaf99` |
| `dist/kaggle/output/g8-npcv-cv-p1_v1/g8_scores_cv_p1.json` | | `b6e97b737e80064e9e09b15a63233c3fe76216a2aa5e8d1dd8a2631f20e47f19` |
| `data/processed/bank_np/cv178/bank_truth.parquet` (178) | | `17180d152fac632b47733487dc9e5a0af1c9c43a174222d169b3092590e1cc65` |
| `data/processed/bank_np/cv178/bank_test.parquet` (440 spectra) | | `a0506e83bd73ff3c819035cde04bc5222c96cc211840b4602be449009eb034fe` |

jnliang lists (data, `data/external/jnliang_training_code/`): `timnp_cv500_inchikey14.csv` (500),
`cv_excluded_train_inchikey14.csv` (7,718), `val1000_inchikey14.csv`, `checkpoint_configs.json` (12 checkpoints,
sha256 pins in `scripts/g8_honest_bank.py` PINS).

## G10 MassSpecGym-train board probes (2026-12-08)

Built by `python scripts/g10_msg_probe.py notebook --arm all` (docs/G10_MSG_PROBE.md). The metadata carries the git
hash at write time, so the file sha256 changes on a rebuild; the code sha256 (all code cells concatenated) is stable.
Kaggle's committed sources equal these files cell for cell.

| arm | notebook | cells (preflight / gate / probe) | size | file sha256 (as pushed) | code sha256 (16) | Kaggle |
|---|---|---|---|---|---|---|
| P1 swap-fix-src0-probe-msgtrain | `dist/kaggle/g10/casmi26-0527-swap-fix-src0-probe-msgtrain.ipynb` | 46 (9 / 10 / 45) | 956 KB | `58bce4bef4076363b702510e64574f3920484dd394415832992b3dd6a687af0b` | `844ec9aade752573` | v1 COMPLETE (GPU fast commit) |
| P2 swap-fix-src0-probe-msgother | `dist/kaggle/g10/casmi26-0527-swap-fix-src0-probe-msgother.ipynb` | 46 (9 / 10 / 45) | 956 KB | `3f3f3ea87df35ea2a31d0d908e16c2b969ed91c4479ed143b15cf7ab62f6c6ab` | `5dae752bc265a5a0` | v1 COMPLETE (fresh re-push after 5 min QUEUED) |

Private dataset `ograhulrajkumar/casmi-g10-msg` v1: G9's `splits/g9_msg_ik14.csv.gz` (391,594 bytes, sha256
`2cba62307a8f5ae40942ec1e684f7537e68219da1fa3fdd7af246f5192904858`), stored by Kaggle decompressed as
`g9_msg_ik14.csv` (1,548,457 bytes, sha256 `cb8e2b31688816f9eb1d69e0b1f863cec889ecdc4eb0855d0522a890d0061c16`, the pin
in both cells), plus `MANIFEST.json`. Bank read: `logs/g10/bank.json` (not in git). Fetched outputs:
`dist/kaggle/output/g10-probe-cpu-{msgtrain,msgother}_v2/`, `dist/kaggle/output/casmi26-0527-swap-fix-src0-probe-{msgtrain,msgother}_v1/`
(placeholder submission.csv sha256 (16) `dcbae0ebd972ad2a`, run log, output file list).

## G11 no-swap twin of final 2 (2026-12-08)

Built by `python scripts/make_noswap.py notebook` (docs/G11_NOSWAP.md): final 2 (`casmi26-0527-swap-fix-nlc-src0` v1,
code sha256 `1dbedfc69b11d8db3506be1771c04488f8c9ff37c798506ae2fd17020ff05ba1`) with the swap cell's run guard off
(one line). As for W19, the metadata carries the git hash, so the file sha256 changes on a rebuild; the code sha256
is stable.

| arm | notebook | cells / gate | size | file sha256 (as pushed) | code sha256 (16) | pushed |
|---|---|---|---|---|---|---|
| fix-nlc-noswap-src0 (final 2 without the sanpier swap) | `dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb` | 45 / 9 | 975 KB | `79021cd80f86510f52777d2aeb2def2f11482a89e5c4c0484cdc79df8ce72d12` | `13f607fb7488edb4` | CPU copy g11-noswap-cpu v1 20:41 UTC COMPLETE; GPU v1 20:47 UTC COMPLETE |

Switch line sha256 (16) `1c2132acbb30204d`. Fetched outputs: `dist/kaggle/output/g11-noswap-cpu_v1/`,
`dist/kaggle/output/casmi26-0527-fix-nlc-noswap-src0_v1/` (placeholder submission.csv sha256 (16) `dcbae0ebd972ad2a`,
run log, output file list). Replay: `logs/g11/replay.{txt,json}` (not in git).
