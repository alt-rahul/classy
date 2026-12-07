# Fable intel 2026-12-07: hidden test, leaders, experiments

Author: intelligence / research lead (Fable). Gathered 2026-12-07 02:45 to 03:10 UTC. Deadline 2026-12-14 23:59 UTC.
Complements `FABLE_PLAN_1207.md` (VA family completion, E1-E7); nothing here repeats that plan.
Marking: **[F]** = fact with source, **[M]** = measured by me today (script in the session scratchpad
`intel2/code/`), **[I]** = inference.

Sources: all 242 forum topics pulled in full through `discussions.DiscussionsService` (125 host / admin comments
extracted), the full public leaderboard (7,025 teams), `kernels/list` and `datasets/list` for 31 top-30 team
members, four small public datasets of top teams, Zenodo, press release copies, arXiv. Read only; nothing posted.

## 0. Seven things to know

1. **[F] A rank-3 team member left a working dataset public.** `ttyn4519/casmi26-aprio3way-oof-lists-20261204`
   (team "Need luck.", 0.561, five members). Its README describes their pipeline: section 3.1.
2. **[F] The host answered the "is an enumerated table de novo" question on 11-28 (topic 761952):** allowed,
   "with enumeration happening either offline or at inference time"; "no additional restrictions on how Class 3
   molecules can be identified"; classes "are used for analysis purposes only". Open item 4 of the plan is closed.
3. **[F] No host comment mentions a disclosure deadline** (0 of 125 host comments). The Dec 7 "disclosure" wave
   started from a participant post (765066). Leader and pjmathematician call it agent noise (765292).
4. **[F] "One submission being disqualified does not automatically disqualify the other"** (Marie Killian,
   756893, 11-22). A reproducible final and an aggressive final can be paired.
5. **[F] The test was built from Enveda's "isolation and profiling platforms": "about 400 molecules represented by
   roughly 2,500 mass spectra, none of which have been published"; "real or potential natural molecules and their
   analogs"** (press release 2026-09-15). The data page says about 1,500 spectra, so cleaning removed about 40%.
6. **[F] Two more top-25 fingerprints:** SpectraAI (rank 16, 0.544 with only 12 submissions) = public 0.524
   notebook + one own forward MS/MS model (MassSpecGym pretrain, fine-tune on train.parquet) (765430).
   Iglovikov (rank 22, 0.541 with 7 submissions) published full fingerprint stores for all 105.9M PubChem-tier
   and all 47.7M VT rows (135 GB and 61 GB, 12-05).
7. **[F] The first public sequence de novo insert lost:** `aideesis/casmi26-522-dn-insert` shows 0.520 on a 0.522
   base; three sibling probes (weak rank 2 / rank 3 / tail, adityaraj0612 group, 12-06) are still unscored.

## 1. Facts

### 1.1 Host and organiser statements

| # | fact | source |
|---|---|---|
| H1 | "We are especially excited to be providing spectra for many molecules whose structures have not been previously described." | topic 741359 (welcome, David Healey) |
| H2 | "We will not provide the breakdown of the test set, but our hope is that there are enough novel structures to make it worth working on them." | 745758 (Marie Killian, 10-05) |
| H3 | Class 3 is absent from both PubChem and COCONUT; enumeration-built retrieval databases are allowed, offline or at inference; classes do not affect scoring | 742274, 748552, 761952 |
| H4 | EnvedaDark (226 NPs "not currently found in major databases", MS2Mol preprint) "was not in fact published"; if published it follows the normal external-data rules | 754732 (11-04); chemrxiv 6492507524989702c2b082fc |
| H5 | Enveda-180 Zenodo structures missing from train were "likely filtered out in the train.parquet preparation"; the release is allowed. One team counts about 3,719 out-of-train structures / 14.5k spectra plus CCS and RT columns in v1/v2 | 745148, 765066 |
| H6 | Test set: generated on Enveda's isolation and profiling platforms; about 400 molecules, roughly 2,500 spectra before cleaning; "real or potential natural molecules and their analogs"; winning methods open-sourced, test becomes a persistent benchmark | businesswire 20260915334355 (read through the webull.com copy, news id 15582421858583552) |
| H7 | Competition page wording: "confirmed natural products, hypothesised natural products, natural-product analogs, and synthetic molecules that might plausibly occur in nature" | docs/COMPETITION.md |
| H8 | Metric docstring: "it stays reciprocal rank even if `canonical_ik14s_all` is later extended to accept several indistinguishable isomers"; the solution may hold several accepted SMILES per molecule | metric notebook v13/v14, docs/METRIC_NOTEBOOK.md |
| H9 | Weights need their training code and permitted data; "reasonable delta" reproduction; LLMs not provenanced to their data are not reproducible; GNPS-NIST14-MATCHES allowed | 748882, 756893, 760387, 763616 |
| H10 | Enveda published a same-platform NP example: "The chemotaxonomic map of labdane diterpenoids in Acanthaceae", MS/MS (mgf) of six andrographolide-type labdanes, CC BY, 14 Enveda authors, J. Nat. Prod. 2026 | zenodo.org/records/20772997 |
| H11 | TIMS-Bench (Enveda + UCSD, Zenodo 20816379, 9.1 GB zip, range requests work): `plant_spikein_lib.pq` = 290 spectra of 39 common NPs, `reframe_ms2s_with_ccs.parquet` = 7,219 spectra of 5,356 structures | zenodo.org/records/20816379 |
| H12 | Enveda-180 is Enamine REAL drug-like chemistry (Krettler et al. 2026); its pipeline targets [M+H]+, [M+Na]+, [M+NH4]+, [M+K]+, water losses, [M-H]-, [M+Cl]- and a separate "[M]+ cation mode" | github.com/enveda/enveda-180 README |

### 1.2 Measurements made today

| # | measurement | result |
|---|---|---|
| M1 | Net-charged structures among Enveda-pipeline truths | 0 of 250 enveda-np-examples, 0 of 8,000 enveda-180; riken 1.1%, gnps 0.3%. The test adduct list has no [M]+ |
| M2 | Net-charged or multi-fragment candidates in 198,676 public-pipeline-derived list rows (rank-3 team's OOF lists) | 0.14% of rows; at rank 1 in 0.0% of timsTOF questions. Nothing to gain from a charge filter |
| M3 | Metric key under input variation, 350 riken/gnps NPs | random atom order: 0 changes; InChI round trip: 0 changes; alternative tautomer drawings (up to 4 sampled from RDKit's enumeration): a different key for 1.2% (gnps) and 8.3% (riken) of molecules |
| M4 | Same, by enumerator status | `Completed` (97.4% of molecules): 0.6% unstable; `MaxTransformsReached` (2.0%): 29%; `MaxTautomersReached` (0.6%): 50% |
| M5 | Metric key and charge | acid / anion, amine / ammonium, zwitterion, N-oxide and nitro drawings, phenolate, keto / enol, lactam / lactim: same key. Quaternary vs tertiary amine, and salt vs free acid: different keys |
| M6 | PubChem depositors of the np-examples (126 of 250 looked up through PUG REST, same-connectivity CIDs) | median 184 depositors per compound (min 40); MedChemExpress 98%, Molport 98%, ChEBI 98%, MoNA 100%, TargetMol 94%, HMDB 92%, BioCrick 79%, Sigma 71%, ChemFaces 60% |
| M7 | np-examples vs other train libraries | 250 of 250 are in another train library, 0 in enveda-180 |
| M8 | TIMS-Bench library files vs train | all 5,356 ReFRAME structures and all 39 plant spike-in NPs are already train structures (the ReFRAME spectra carry an `ingest_lib` column, i.e. they are public-library spectra). No new structures; skip it |
| M9 | Board 12-07 02:50 UTC | 0.575, 0.575, 0.561, 0.559, 0.556; rank 10 0.552; rank 24 (gold) 0.540; rank 100 0.528; ranks 200-360 0.526; 520 teams at 0.524, 275 at 0.526 |

### 1.3 Forum facts not in our earlier intel

- Aryan Awasthi (748524): PubChem popularity alone ranks the truth first for 67% of the np-examples but about 0%
  of held-out enveda-180 structures; a popularity prior was +0.50 MRR on the former and +0.075 on the board.
- Bull (748524): inserting PubChem-only candidates at fixed ranks lost on the board (0.295 to 0.288): "we had
  assumed that a fair number of test molecules exist only in PubChem, but there appear to be almost none".
- Antriksh Arya (748029): "almost half of [the public set] are novel"; Bull's fit 28/20/52.
- Toshiko Miyake (755089): Monte Carlo isomer graphs are not less stable (GFN2-xTB) than real NPs, so stability
  filters do not help; a "DB molecule X + modification M -> Y" proposal judged with X's spectrum works better.
- Kino Lutor (750241): Engine 1's generator could produce the truth for 100 of 130 DB-absent molecules given
  suitable parents, but ranked it first only 7 times.
- Georgy Mamarin (755039): precedent for a deliberately shifted private split (Bengali.AI: 88.4% of unseen
  graphemes in private; 13 of the public top 50 stayed in the private top 50).
- 762746: the train `inchikey14` column is not the metric key for 1.82% of structures.
- 765273: consolidated list of every disclosed model (DreaMS, ICEBERG 2.1, GLACIER, MIST, UltraMS, FRIGID, DiffMS,
  CFM-ID 4, FIORA-OS, MS2DeepScore). Nothing unknown to us; no team disclosed a generator that works.

## 2. Inferences about the hidden test

1. **[I] Class 1 is the np-examples kind: catalogue natural products.** The np-examples are heavily commercial
   standards (M6) with public spectra everywhere (M7). Probability 0.8 that test class 1 comes from the same
   purchased standard set.
2. **[I] Classes 2 and 3 come mostly from the isolation platform, in congener series.** Enveda's published
   example is six labdanes of one family from one plant family (H10). "Isolation platform" + "not previously
   described" (H1, H6) + the public network gain (+0.004 to +0.005 from test-test edges) all point to several
   members of the same biosynthetic family being in the test. This supports the plan's VA and E5 lines.
3. **[I] Class 2 is "literature NP", not "popular compound".** Popularity transfers at one seventh of its panel
   value and PubChem-only inserts lose (1.3). Class 2 truths are likely in COCONUT / LOTUS with few vendors.
4. **[I] Part of class 3 may not be biosynthetic at all.** The page lists "natural-product analogs" and "synthetic
   molecules that might plausibly occur in nature" (H7); Enveda's synthetic supply is Enamine (H12), whose
   make-on-demand compounds are mostly not in PubChem. I put 15-25% of class 3 in "synthetic or semi-synthetic
   analog" (amide / ester / ether variations of an NP core). Biotransformation rules do not reach those; an
   acyl / amine / sugar piece swap does (experiment X2).
5. **[I] Many test spectra are near the noise floor.** About 40% of the acquired spectra were removed by the
   base-peak and mass-consistency filters (H6 vs the data page), so the survivors of the same molecules include
   many low-count ones. `base_peak_intensity` is in the test file and is probably under-used.
6. **[I] No permanently charged truths** (M1), but it does not matter in practice (M2).
7. **[I] Some truths are drawn in a tautomer the databases do not use.** The metric is stable to atom order but
   not to the tautomer drawn when RDKit's enumeration is truncated (M3, M4). Exposure is highest for generated
   structures (an edit applied to a database drawing) and for large polyphenols / peptides.
8. **[I] Class mix: design choices of two top teams.** istinetz (rank 11) validates on a 100-molecule set built
   18 / 44 / 38 (C1 / C2 / C3); "Need luck." (rank 3) uses a 7,951-question bank at 19 / 50 / 30. Both sit at the
   low end of the community's class-3 range (39-52%). Use 18 / 44 / 38 and 15 / 35 / 50 as the two weightings
   when comparing final candidates.

## 3. What the leaders do

### 3.1 "Need luck." (rank 3, 0.561) - from their own README [F]

Dataset `ttyn4519/casmi26-aprio3way-oof-lists-20261204` (title says "(private)", it is public, 166 downloads).
- **Validation:** a 7,951-question bank over 5 identity folds, class-tagged (1,536 C1 / 4,007 C2 / 2,408 C3;
  3,483 timsTOF questions), on which the whole public pipeline is rerun with the truth barred
  (`frozen_candidate_evidence.parquet`, `work_barred`, 20 chunks). Every scorer is fold-honest. Their composite
  measured 0.602 on it ("S9 0.602").
- **Base list B\*:** the barred public pipeline + `s9post` (the E180X demotion) + `k3_fz3`, a class-3 insertion:
  their own generator `gen_insert.py: brics_products`, parents = Engine 1's analogs, pieces from a fold pool
  (`pieces_w0`), scored by the pipeline's FPNet z channel. [I] "k3_fz3" reads as "insert at rank 3 when z >= 3".
  A second generated list from a teammate ("GORA's") exists.
- **Final order:** `1/(10+base_pos) + 1/(10+r_fwdlite) + 1/(10+r_d1b)`: reciprocal-rank fusion with k = 10 of the
  base position and two learned candidate scorers ("fwdlite v2", [I] a light forward spectrum model; "D1b", from a
  directory called `c2gap`). "**Ungated**: no instrument, format, library or route condition anywhere".
- **[M] How far that moves rank 1:** in their lists the final rank 1 is the base rank 1 for 75% of C1, 59% of C2
  and 33% of C3 questions. Spearman of final rank with base 0.73, with each scorer 0.79-0.80.
- The file has no truth column and question ids do not map to train rows (tested), so it cannot be used as a
  labelled benchmark. Treat it as intelligence only: it is another team's work product and has no place in a
  submission.

### 3.2 Others in the top 40 [F unless marked]

| team (rank, score, subs) | evidence | reading |
|---|---|---|
| Shehab Alshehabi, pjmathematician (1-2, 0.575) | no notebooks, datasets or method posts; pjmathematician's public datasets are other competitions | unknown |
| istinetz (11, 0.550, 77) | `istinetz/v7c-100mol-val` (12-04, CC0): np-examples with train spectra masked + MetaSci timsTOF Pro 2 standards (MassIVE MSV000101494) + TIMS-Bench + the labdane record; regimes named `express_bypass`, `borderline_lib`, `enveda_np_c2_hard_rk2`, `enveda_np_c3_masked`; asked whether a fine-tuned Qwen 0.8B is legal (host: not without provenance) | tunes the rank-1 decision on hard class-2 cases with real timsTOF data; has a fast path for library hits |
| SpectraAI (16, 0.544, 12) | disclosure 765430: the public 0.524 inputs + "our forward MS/MS fragmentation model" pretrained on MassSpecGym, fine-tuned on train.parquet; member dsadd4 is the UltraMS author | **+0.020 from one forward model fine-tuned on timsTOF data, in 12 submissions** |
| Iglovikov (22, 0.541, 7) | `iglovikov/casmi26-pubchem-fp` (105,875,489 rows) and `casmi26-vt-fp` (47,702,392 rows), same `fp_bits` hash, 12-05, no description | [I] scores every PubChem and VT row with full fingerprints (no ECFP4 pre-shortlist), probably to feed a learned ranker at tier scale |
| Japan OpenData Lab (40, 0.535) | 765066: a fine-tune initialised from ICEBERG / GLACIER; Enveda-180 Zenodo extras; NPAtlas, HMDB | forward-model fine-tune again |
| Halley (3,597, 0.465) | 765388: ISDB-LOTUS in-silico spectra to pretrain a multi-spectrum transformer; FIORA-OS for negative mode | for reference |

### 3.3 Reading [I]

- 0.535 to 0.56 is reached by the public stack plus **own fold-honest candidate scorers (forward models fine-tuned
  on the timsTOF train data) applied to the whole list, rank 1 included**, selected on a private CV that reruns
  the public pipeline with truths barred. The public line does the opposite: six scorers, same-formula groups
  only, rank 1 locked, everything off in the weak group.
- The class-3 device visible at rank 3 is modest: a generated insert at rank 3 behind an FPNet z gate. That is
  the same shape as the plan's E1b. Nothing suggests a neural generator that works; the one public attempt lost.
- The top two (0.575) are 0.014 above rank 3 and silent. I have no evidence on them.

## 4. Experiments (ranked; all on top of the 0.527 fork, appended cells, fail-closed)

Gains are public-board expectations with my range. One molecule from rank 2 to rank 1 is +0.004.

### X1. List-wide k = 10 rank fusion with the fork's own scorers (the rank-3 team's pattern)

- Mechanism: the fork already computes six candidate scorers (jnliang v7 / v9 / v10 / v11, ICEBERG, GLACIER) but
  uses them inside same-formula groups with rank 1 locked and skips the weak group. Re-score all 25 candidates of
  every molecule by `1/(10+pos) + 1/(10+r_fwd) + 1/(10+r_x)`, r_fwd = rank by the mean z of the forward scorers
  (v9, v10; ICEBERG where it ran), r_x = rank by the cross / contrastive scorers (v7, v11). With k = 10 the leader
  falls only when both scorer families put the same other candidate first.
- Arms: (a) ranks 2-25 only; (b) ungated, weak group included; (c) = (b) outside the weak group only.
- Expected: (a) +0.001 (-0.002 to +0.004); (b) +0.004 (-0.008 to +0.015).
- Cheap offline check: on our harness, fuse R8 rank with two fold-honest scorers we own (contrastive encoder,
  MetFrag-lite) by the same formula on the class-2 NP proxy and on C3h + VA rows. Kill (b) if class-2 proxy MRR
  gain is under +0.01 or rank-1 precision of changed leaders is under 0.5.
- Sketch: one cell after the 6-scorer fusion; needs scores for candidates outside same-formula groups, so call
  the already loaded v9 / v10 functions on the top 25 (about 10,000 pairs, minutes on the T4); guard by `NB_T0`.

### X2. Piece-swap generator at inference time (BRICS products)

- Mechanism: the plan's VA tier is one-edit completion (107 rules). The rank-3 team generates by BRICS piece
  recombination from the pipeline's analog parents. For each weak molecule: take the analog channel's parents
  (`analog_cands.json`) and the top VA seeds, cut each at BRICS ester / glycosidic / amide / ether bonds, replace
  one piece by each of the N most frequent pieces of the NP pool (acids, sugars, amines, prenyl-type units;
  N about 500, precomputed with attachment types), keep products in the fork's mass window, drop pool keys,
  score with the VT FPNet z, and insert the best at rank 3 when z >= 3 (their gate, as I read it).
- Why: "replace acyl A by acyl B" is two edits for VA but one move here, and it also covers the synthetic-analog
  share of class 3 (inference 4).
- Expected: +0.003 (0 to +0.010) on top of VA.
- Cheap offline check: on C3h, incremental reach over VA n_seeds >= 1 (0.590) with parents restricted to
  Tanimoto < 0.75 neighbours, and the median number of products in the window. Kill under +0.05 reach or above
  500 rows per window.
- Sketch: `rdkit.Chem.BRICS.BRICSDecompose` on at most 30 parents; 30 parents x 3 sites x 500 pieces = 45,000
  products, mass filter first (piece masses are additive), under 1 s per molecule; pieces table as a small dataset.

### X3. A forward scorer trained on timsTOF data ("fwdlite")

- Mechanism: SpectraAI's whole edge. A NEIMS-style network (fingerprint + adduct + collision energy to a binned
  spectrum at 0.01 Da hashed or 1 Da bins plus neutral-loss bins) trained on train.parquet with enveda-180 and
  np-examples up-weighted; score = entropy similarity to the query; used as `r_fwd` in X1 and for VA / X2 rows.
- Expected: +0.003 (0 to +0.012) through X1 (b).
- Cheap offline check: same-formula isomer AUC and top-1 on the held-out timsTOF NP panel against our encoder
  and MetFrag-lite; kill under AUC 0.75 or if it adds under +0.01 to the X1 offline fusion.
- Sketch: 1 to 2 h on a Kaggle T4 (1.15M timsTOF spectra), weights + training notebook published as our own
  dataset (reproducible). About 1.5 days in total; start only if X1's offline check passes.

### X4. Spectrum-quality filter from `base_peak_intensity`

- Mechanism: give the frozen pipeline a filtered copy of test.parquet: drop a spectrum when its base peak is
  under T and its molecule keeps at least 2 spectra including its best [M+H]+ or [M-H]-. No pipeline code changes.
- Expected: +0.002 (-0.004 to +0.006). Risk: medium (weak-group membership and network edges move).
- Cheap offline check: on the 1,151 np-examples spectra, library cosine and our encoder's top-1 by
  base-peak decile; then harness MRR with and without the bottom quartile. Kill if the bottom quartile is not at
  least 15 points worse per spectrum or the harness gain is under +0.005.
- Sketch: 15 lines before the first pipeline cell; `COMP` path redirected to `/kaggle/working/test_f/`.

### X5. Tautomer-key hedge for generated candidates

- Mechanism (M3, M4): for every inserted VA / VT / analog / X2 candidate at ranks 1-3 and every rank-1 candidate
  whose `TautomerEnumerator` status is not `Completed`, compute the metric keys of up to 8 alternative drawings
  (RDKit enumeration, plus the same edit applied to the parent's other tautomers). Where a second key appears,
  place that drawing directly after the candidate. Also check that VA-compact stores the key of the drawing that
  is submitted.
- Expected: +0.001 (0 to +0.003); cost bounded by one displaced slot on about 3% of molecules.
- Cheap offline check: on C3h, count VA truths that are reached as a compound but missed by key (truth drawing vs
  generated drawing). Skip if under 0.5% of reached truths.

### X6. Labdane anchors and a real timsTOF class-2 check set

- Mechanism: add the six Enveda labdane spectra (Zenodo 20772997, CC BY) as known-structure nodes of the N-1c
  network and to the ExtLib overlay; they are the only public spectra known to come from Enveda's isolation work.
  Use MetaSci MSV000101494 (timsTOF Pro 2 standards; istinetz found class-2-like structures there) as an external
  check set for X1 / X3 rather than as a library.
- Expected: 0 to +0.004 (only if andrographolide congeners are in the test). Effort: 1 h for the anchors.
- Cheap offline check: do the six structures have train spectra (then the anchors add little); count MetaSci
  structures absent from train.

### X7. Commercial-standard prior (low priority)

- Mechanism: MedChemExpress / TargetMol depositor membership as a feature for ranks 2-25 (M6).
- Expected: +0.001 (-0.002 to +0.004); we already carry `n_vendors`, and inference 3 says class 2 is not
  vendor-driven. Offline check: lift over `n_vendors` on the np panel; skip unless clearly above it.

Order: X1 > X2 > X3 > X4 > X5 > X6 > X7. X1 (a), X5 and X6 are safe enough for a conservative final; X1 (b), X2 and
X3 belong in the aggressive one.

## 5. Checked and dropped

- Charge / salt filter on lists (M2): nothing to remove.
- TIMS-Bench as an extra library (M8): no new structures.
- EnvedaDark (H4): never released.
- MassSpecGym de novo state of the art: DiffMS 2.3% top-1, test-time tuning 3.2% (arXiv 2510.23746); one
  workshop preprint claims 31% top-1 with MIST + a fingerprint-to-SMILES decoder (arXiv 2508.04180), no
  checkpoint found, and MolForge-style decoders raise the provenance question the leader raised for ZINC (765273).
  Nothing usable in 7 days.
- Previous CASMI rounds: the 2022 page (fiehnlab.ucdavis.edu/casmi/casmi-2022-results) scores InChIKey first
  blocks like this one; I found no method detail worth acting on. casmi-contest.org returned HTTP 503.

## 6. Not verified

- The meaning of "fwdlite", "D1b" and "k3_fz3" beyond the README text.
- Whether SpectraAI's 0.544 is only the forward model (their disclosure lists nothing else of their own).
- The depositor table is from 126 of 250 np-examples (lookup still running in the session scratchpad).
- MetaSci MSV000101494 content: known only through istinetz's validation manifest.
- Press-release wording was read from a syndicated copy; the businesswire page returned HTTP 403.
