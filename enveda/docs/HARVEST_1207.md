# Harvest 2026-12-07: public assets since 12-03 that could add a signal to the 0.527 fork

Snapshot 2026-12-07 03:20 to 04:10 UTC. Read-only: nothing was submitted, pushed, posted, voted or run.
Third-party code was read as text only. Complements `PUBLIC_FRONTIER_1207.md` (notebooks) and
`FABLE_INTEL_1207.md` (forum, leaders); only what those two do not cover is reported here.

## 0. Answer first

- **No public asset posted since 12-03 carries board evidence of +0.003 (or of any gain) on the 0.527 stack.**
  Every dataset owner in the list sits at or below 0.527 on the board, except three that give no code
  (iglovikov rank 21, ttyn4519 rank 3, istinetz rank 11). No public notebook attaches any of the new model
  datasets and scores above its base. No interim note was sent for that reason.
- **One new plug-in with offline evidence and full public training code**: a GLACIER checkpoint fine-tuned on
  the competition train spectra (`hukumjailer/casmi26-timstof-glacier-fold0`, notebook output, 60.5 MB). It is a
  drop-in for `gl_runner.py --ckpt`, which the fork's fusion cell already calls. Held-out same-formula isomer MRR
  0.727 -> 0.752, rank-1 0.574 -> 0.606. It is the public version of what SpectraAI (rank 15, 0.544) and Japan
  OpenData Lab (rank 39, 0.535) disclose as their own edge (a forward model fine-tuned on `train.parquet`).
  Not scored on the board by anyone.
- **Two reproducibility assets that cost no score**: byte-identical retrains of two scorers of the base with
  training code (`ryotakaki/casmi26-own-scorer-v1`, `-v80`), and a public trainer for the analog ranker whose
  original training code is unreachable (`jtheyogi/casmi26-analog-ranker-train-public`).
- Notebooks since 12-07 01:00: two new, neither relevant (`xinghe0124/casmi26-v152-omer524-vtc1zero`,
  unscored; `ccuuuuy/casmi26-0-520-from-peaks-to-structures`, 0.520). No page score changed since the frontier
  snapshot; banany338's NB 16 / weight arms still show 0.526 best.
- Forum since 12-05: nothing new beyond `FABLE_INTEL_1207.md`. No host comment since 12-04. New topics are
  disclosure lists from teams at rank 178 or lower, two eligibility questions without answer (765548, 765556).

## 1. Method

- Datasets: `datasets/list` with 35 search terms sorted by update time (casmi, casmi26, enveda, spectra, scorer,
  ms2, timstof, glacier, iceberg, pubchem, coconut, ...), then `datasets/view`, the file list and single small
  text files (README, JSON, .py) through `datasets/download/<ref>/<file>`. Nothing above 1 MB was downloaded.
- Notebooks: `kernels.KernelsService/ListKernels` (competitionId 143318), SCORE_DESCENDING page 1 (page 2
  returns HTTP 500) and DATE_RUN pages 1 to 10: 1,000 rows, newest 12-07 02:27 UTC. Each row's `dataSources` was
  inverted to "which notebook mounts which dataset". Twelve notebooks were pulled into
  `data/external/kaggle_notebooks/`. For six training notebooks the run log and the output file list were read
  through `ListKernelSessionOutput` (no output file was downloaded).
- Forum: `GetTopicListByForumId` (242 topics) and `GetForumTopicById` for the 48 topics with activity since
  12-04 12:00; authors mapped to board rank.
- Board: `leaderboard/download` at 03:28 UTC (7,025 teams) and `medal_lines.csv` of
  `carsonrodrigues/kaggle-medal-line-tracker`.
- "In base" = in the dataset or kernel sources of kozykappa 0.527 v36 (25 sources).

## 2. Asset table

Value: A = worth a slot or a merge, B = useful without a slot, C = reference only, D = skip.
"Training code" answers the host rule (weights need their training code and public, free data).
"Used by" lists public notebooks that mount the asset, with page score.

| # | asset (owner board rank, score) | what it is | training code | in base | used by (page score) | evidence | effort | value |
|---|---|---|---|---|---|---|---|---|
| 1 | `hukumjailer/casmi26-timstof-glacier-fold0` kernel output `timstof_glacier_fold1/glacier_timstof_fold1.pt` (owner not on the board) | GLACIER (MIT, 15.1M params) fine-tuned 15 epochs on 858,867 positive non-NIST train spectra of 198,575 molecules (identity fold 1 held out), entropy loss + same-formula contrastive loss; saved in the format of `ckpt/glacier.pt` | yes: the whole trainer is in the notebook (`train_timstof_glacier.py`, 695 lines), inputs are `train.parquet`, `ahmedberatozer/casmi26-glacier`, `dmitriigluzdov/casmi26-identity-disjoint-validation-folds`; 3.6 h on a T4 | no | `hukumjailer/casmi26-phase4-oof-meta-ranker` (unscored) | offline only: 500 held-out NP isomer groups, MRR 0.727 -> 0.752, rank-1 0.574 -> 0.606, pairwise 0.819 -> 0.841, entropy similarity to the true spectrum 0.383 -> 0.429. In the author's 1,045-query OOF pool it is the best single channel (MRR 0.604 vs DreaMS-GINE 0.542, forward-MS2 0.318) | low: one cell before the fusion cell (section 4.1) | **A** |
| 2 | `ryotakaki/casmi26-own-scorer-v80` (1,087, 0.523) | re-run of `popwenman/casmi26-scorer-train-v80` on a Colab T4; `final_model.pt` sha `c08d2101...` byte-identical to the popwenman output and to `bgunshui/casmi26-scorer-v2-model` | yes (kit of `sanpier/casmi-spectrum-model-v1`, Apache-2.0, config in the dataset; `train.parquet` only) | the same bytes are (popwenman kernel + bgunshui dataset) | none | proves that the two base inputs are reproducible bit for bit; licence Apache-2.0 where bgunshui's is unknown (olehrcl dropped bgunshui for that reason, topic 765179) | low: add the dataset, keep or drop bgunshui | **B** |
| 3 | `ryotakaki/casmi26-own-scorer-v1` | retrain of `sanpier/casmi-spectrum-model-v1`, `final_model.pt` sha `44436b2d...` byte-identical (the pipeline's `MODEL_PINS` value) | yes (`prepare.py`, `train.py`, `model.py`, `features.py`, config) | same bytes are | none | reproducibility proof only | none | B |
| 4 | `jtheyogi/casmi26-analog-ranker-train-public` (649, 0.524), output `analog_ranker_public.txt` | LightGBM lambdarank analog ranker retrained from `train.parquet` with the open `analog_core` modules; 527 query groups, 300 trees | yes, in the notebook | no (base packs `analog_ranker3.txt`, sha `83ee5eab...`, whose training code sits in a dataset that can no longer be opened: topic 765140, no host answer) | none | 5-fold OOF analog MRR@25 0.762 (rank-1 0.657) vs 0.270 for the max-score baseline; not compared with `analog_ranker3.txt`; different file (sha `c216ff05...`), so the lists change | medium: swap `ANALOG_MODEL`, needs a scored A/B | B (eligibility fallback) |
| 5 | `hukumjailer/casmi26-dreams-gine-fold0/1`, `casmi26-forward-ms2-alladduct-fold0/1` kernel outputs | DreaMS + GINE dual encoder (238 MB) and an all-adduct forward MS2 scorer (39.8 MB), fold models, with trainers in the notebooks | yes | no | `casmi26-phase4-oof-meta-ranker` (unscored) | offline: DreaMS-GINE val MRR@25 0.642 on 2,000 queries; forward-MS2 0.554 composite; stack of all channels 0.706 on 1,045 OOF queries (0.667 without popularity priors). No board score | high (new scorer families, 20 to 30 min GPU each) | C |
| 6 | `istinetz/v7c-100mol-val` (11, 0.550) | 100-molecule validation set in the test format with truth and class tags (18 / 44 / 38), real timsTOF spectra from public sources | not applicable (data, CC0) | no | none | a top-11 team tunes on it; covered in `FABLE_INTEL_1207.md` 3.2 | low: offline check set for our appended cells | B |
| 7 | `vaibhav486/casmi26-foldsafe-c3-inputs` (1,485, 0.521) | fold-safe class-3 test bed: fold map of 277,566 molecules, v2 pool keys recomputed with RDKit (6.6 %, 47,193 of 710,701 shipped keys do not match their SMILES), editor, results | yes (measurement code, CC0) | no | none | negative result with lists: a 9-edit analog editor reaches the truth for 4.5 % of 312 honest class-3 molecules, never at rank 1 among siblings; merging generated children unguarded costs the class-2 control -0.480 MRR@25 | low: use `pool_keys_rdkit.parquet` to audit our "already in pool" filter | B |
| 8 | `develuse/casmi26-ultrams-head-20261206` + `-evidence-20261206` (4,485, 0.385) | head on frozen UltraMS-Unsupervised embeddings (834 MB backbone, Apache-2.0, not included) + molecule tower, CLIP + fingerprint loss | no: weights and config only, training code "in the team repository" | no | none public; own probe V39z on a 0.385 base, result not posted | dev panels inside their own LightGBM ranker: +0.015 (CI crosses 0), +0.038, +0.105 on blind queries; alone the channel is 0.06 to 0.09 below their raw ranker | high, and not reproducible by us | D |
| 9 | `sid0sid/casmi26-v15-assets` (683 MB), `-v14-assets`, `-v13-spec2fp` (1,091, 0.522, 10 submissions) | Spec2FP v2/v3, a DreaMS fine-tune, a pickled 213-feature ranker bundle, and a copy of the public `analog_core` (sha equals the dennis6886 file) with `analog_ranker3.txt` | no: no trainer, no model definitions; the ranker is a pickle (not safe to load) | no (analog files are) | `sid0sid/casmi26-v15-assets-verification-model-card` (unscored, hashes only) | self-reported 427-molecule OOF 0.704; "Class3_NovelOOV" 0.60 is not credible as stated; no board link | high | D |
| 10 | `iheng88/casmi26-e033-vt-meta-lgbm` (488, 0.525) | 5 fold LightGBM files re-ranking the VT tier from 16 features of three scorers ("base", "e30", "e31") | no; e30 / e31 are not public | no | none | OOF 0.553 -> 0.911 (one feature carries 80 % of the gain, reads as leakage); external panels 0.36 -> 0.59 and 0.46 -> 0.70 | not usable (inputs missing) | D |
| 11 | `aideesis/casmi26-dn-model-v1` (1,304, 0.522) | de novo MS/MS-to-SMILES transformer, 410 MB | no (inference code only) | no | `aideesis/casmi26-522-dn-insert` 0.520 on a 0.522 base; three exp48x probes unscored | board: -0.002 | medium | D |
| 12 | `keithtyser/casmi26-ver30-frontier-trainers-src` (1,841, 0.515) | four trainer sources (bond-cleavage forward simulator, FPNet v9, set-isomer cross-attention, MIST-style GINE), 50 to 114 KB each | code only; reads a private pack (`denovo_v4_pack`); no weights; licence field "Unknown" | no | none | none (docstrings quote own failure fixes, e.g. an instrument embedding that cost them -0.030) | high | C (two design notes: no instrument embedding, drop [2M+X] dimers) |
| 13 | `keithtyser/casmi26-open-pubchem-tier-v1` (41.8 GB) | 94.3M PubChem + LOTUS + COCONUT structures with 10,226-bit packed fingerprints and NLM counts; no MEGx, no NPAtlas | reader only (`fingerprint_index.py`); no builder | no | none | none; it answers the "tier without a builder" question of topic 764288 only partly, since its own builder is missing | very high | D |
| 14 | `iglovikov/casmi26-pubchem-fp` (135 GB), `casmi26-vt-fp` (23.9 GB) (21, 0.541, 7 submissions) | full fingerprint stores of the public PubChem tier and the VT rows, plus small "delta" and "growth" stores | no, no description | no | none | owner is in gold range; no method known | very high | D (intel) |
| 15 | `ttyn4519/casmi26-aprio3way-oof-lists-20261204` (3, 0.561) | OOF lists of the rank-3 team | no | no | none | covered in `FABLE_INTEL_1207.md` 3.1; another team's work product, not for a submission | - | C (intel) |
| 16 | `arkadiybagdsaryan/casmi-secondary-search-assets` (402, 0.526), 896 MB | "private inference package": FIORA-OS, MS2DeepScore 2.0, fitted rankers in opaque `*.tar.bin` | no | no | none | none | high | D |
| 17 | `develuse/casmi26-own-extclean-primary` | 589,203 spectra: GNPS multiplex synthesis library (492,373, CC0) + MassBank 2026.11 (commercially usable licences only), NIST text removed | manifest with sources and hashes; no builder script | the multiplex structures are (through `taeyangg4/casmi26-extlib-gnps-full`, 194,652 spectra) and in our own extlib | none | none | medium | D (more spectra per structure, no new structures expected) |
| 18 | `christianakenyeres/coconut-external-pool`, `pubchemlite-for-exposomics` (5,483, 0.244) | COCONUT 12-2026 (466,123 keys) and PubChemLite 3.3.0 (446,244 keys) as mass-indexed pools | description names a build script, not included | COCONUT and PubChemLite are, in older builds | none | none | medium | D |
| 19 | `lingxiaojun/casmi26-x1full-own` (1,926, 0.514) | retrain of `ishankarnick/casmi-scorer-x1full` (210 epochs), not byte-identical | yes (kernel `lingxiaojun/casmi26-x1full-train`, MIT) | the original is | none | none | low | C (fallback if x1full is ruled out) |
| 20 | `lugal39995/enveda-casmi26-sota-models` (2,509), `antoniabeatrizsoler/pretrained-models-casmi26-...` (5,829), `evgendvorkin/ranker` (copy of `analog_ranker3.txt`), `koba35/...control-inputs`, `cherie01/casmi26-rlite-generation-code` (code for the owner's own notebooks, "does not run as is"), `scarttish/...`, `syrmez/glacier-checkpoint` (plain GLACIER copy) | weights without code, copies, or code for other pipelines | no / partial | no | `evgendvorkin/spectra-to-structures-deep-eda-molecular-clues` 0.526 (= e160 with the same ranker file) | none | - | D |
| 21 | `jnliang/casmi26-scorer-v9 / v10 / v11` | forward-fragment and isomer cross scorers | kits in the datasets | **yes** | 30 notebooks, best 0.527 | already the +0.002 of e160 | - | in base |
| 22 | `carsonrodrigues/kaggle-medal-line-tracker`, `korokke3/kaggle-live-leaderboard-snapshots` | daily medal lines | - | - | - | used in section 5 | - | B |

## 3. Notebooks and forum: what is new since the two 12-07 documents

- `xinghe0124/casmi26-v152-omer524-vtc1zero` (12-07 02:27, unscored): VT `c1` set to 0 on the 0.524 base. A knob.
- `ccuuuuy/casmi26-0-520-from-peaks-to-structures` (12-07 01:27, page 0.520): the e014 line with
  `ozertuu/casmi26-analog-channel`; below our base.
- `listenj/casmi26-coconut`, `-orderexp`, `-finalmass` (0.510): private bundle (dataset with an empty name).
- `yulongpeng1/casmi26-train-multice`: trains a small multi-collision-energy contrastive model on 60,000
  structures (12 epochs, in-batch top-1 0.61), output `multice_v2.pt`; no evaluation, no consumer.
- No notebook with a different base reaches 0.525, and there is no new scored A/B pair on the 0.527 code.
- Forum: the only top-40 statements remain SpectraAI (765430) and Japan OpenData Lab (765066), both read in
  `FABLE_INTEL_1207.md`. The leaders (ranks 1 and 2) only commented that the disclosure wave is "agents posting"
  (765292). Open and unanswered: analog ranker eligibility (765140), per-file eligibility of the public inputs
  (762314, 764288), "one reproducible + one non-reproducible final" (765548; the 11-22 host answer in 756893
  already says one disqualified submission does not disqualify the other).

## 4. Top 3 plug-in actions for the fork

### 4.1 A/B the fine-tuned GLACIER checkpoint (asset 1)

Why: the only new public signal that matches a disclosed top-40 method, with training code. GLACIER carries
0.25 of the positive-mode fusion weight on ranks 2 to 25 in same-formula groups. Expected +0.001
(-0.002 to +0.004); one molecule moved from rank 3 to rank 2 is +0.0013.

Recipe (one cell placed before cell 36, the e160 fusion cell; fail-closed):
1. Add kernel source `hukumjailer/casmi26-timstof-glacier-fold0` to the fork's `kernelDataSources`.
2. In the new cell: find the checkpoint with `rglob('glacier_timstof_fold1.pt')` under `/kaggle/input`; find the
   GLACIER package the same way cell 36 does (`rglob('gl_runner.py')` with "glacier" in the path), put it on
   `sys.path`, `import gl_fuse`, and wrap `gl_fuse.run_gl` so that it appends `['--ckpt', path]` to `extra_args`.
   Cell 36 imports `gl_fuse` from `sys.modules`, so both of its `run_gl` call sites get the argument.
   `gl_runner.py` has `--ckpt` (line 768) and `run_gl` forwards `extra_args` (checked in the dataset files).
3. If the file is missing or its `hyper_parameters` differ from the stock checkpoint, leave `run_gl` untouched.
4. Arms: (a) base; (b) checkpoint swap. Arm (b) changes only the GLACIER scores, so the audit counters
   (`n_gl_scored`, `n_5p_reranked`) must stay in the same range on the visible run.
5. For a final: re-run the trainer ourselves (T4, 3.6 h; set the held-out fold to none or keep fold 1) and
   publish weights + notebook, so the weights are ours and reproducible. Same base-checkpoint provenance as the
   stock GLACIER the fork already uses (MIT, MassSpecGym pretraining; question 1 of topic 765066 is unanswered).
Risks: the fine-tune is positive mode only (same as the stock use); the validation set of the author is NP
isomers of fold 1, i.e. in-distribution for train libraries, not Enveda isolation chemistry.

### 4.2 Make the reproducible final cleaner at zero score cost (assets 2, 3, then 4 and 19 as fallbacks)

1. Add `ryotakaki/casmi26-own-scorer-v80` and `-v1` to the fork's datasets and cite them in the disclosure as
   the reproduction proof of the `popwenman` / `bgunshui` / `sanpier` checkpoints (same sha256, Apache-2.0,
   training kit included). No code change is needed while the originals stay mounted; if bgunshui has to go,
   the pipeline's hash pin still matches the ryotakaki copy.
2. Keep `jtheyogi/casmi26-analog-ranker-train-public` ready as the replacement of `analog_ranker3.txt` if the
   host rules that file out (765140). It changes the analog scores, so score it once before relying on it:
   set `ANALOG_MODEL` to `analog_ranker_public.txt` and unpack from the kernel output instead of the packed cell.
3. `lingxiaojun/casmi26-x1full-own` is the same kind of fallback for `ishankarnick/casmi-scorer-x1full`.

### 4.3 Use the two public check sets before spending slots (assets 6 and 7)

1. Run our appended cells (X1 list fusion, VA insert) offline on `istinetz/v7c-100mol-val` (truth included,
   classes 18 / 44 / 38, real timsTOF spectra) as a second opinion next to our harness.
2. Join our pool filter against `vaibhav486/.../pool_keys_rdkit.parquet`: any generated candidate we drop or keep
   because of a shipped pool key that is wrong (6.6 % of rows) is a silent error in the class-3 path.
3. Carry over the measured warning of asset 7 into the VA gate: generated candidates never ranked first among
   their siblings and cost -0.48 MRR when merged without a lock, so rank 1 stays locked and inserts start at 3.

Not recommended for a slot: assets 8 to 20 (no code, no board link, or negative on the board).

## 5. Medal lines

Board at 2026-12-07 03:28 UTC, 7,025 teams (about 90 new teams per day; the gold rank becomes 25 at 7,500).

| line | rank | score | tie block |
|---|---|---|---|
| top | 1, 2 | 0.575 | rank 3 0.561, rank 5 0.556, rank 10 0.552 |
| gold | 24 | 0.540 | 0.540 holds ranks 22 to 24; rank 25 is 0.539 |
| silver | 351 | 0.526 | 285 teams at 0.526, ranks 164 to 448: the line cuts through the block, ties go to the earlier submission |
| bronze | 702 | 0.524 | 518 teams at 0.524, ranks 501 to 1,018 |
| our fork level | 109 to 163 | 0.527 | 55 teams; 0.528 holds ranks 92 to 108, 0.530 ranks 65 to 78 |

Movement (tracker dataset, one row per day):

| date | gold | silver | bronze | best public notebook (approximate, from our notes) |
|---|---|---|---|---|
| 11-27 | 0.522 | 0.509 | 0.509 | 0.509 |
| 12-01 | 0.529 | 0.512 | 0.511 | 0.514 |
| 12-03 | 0.533 | 0.516 | 0.514 | 0.520 |
| 12-05 | 0.537 | 0.522 | 0.521 | 0.524 |
| 12-07 | 0.540 | 0.526 | 0.524 | 0.527 |

- Gold moves +0.0018 per day over ten days, +0.0015 per day over the last two. Linear to 12-14: 0.550 to 0.553.
- Silver equals the best public notebook with a lag of one to two days (it is one step, 0.001, behind today);
  bronze trails it by 0.003. A public 0.528 would put the 0.527 block (ranks 109 to 163 today) at the silver
  edge within two days. The public frontier gained 0.007 in the last four days.
- These are public-board lines (31 % of the test). Medals are decided on the private board.

## 6. Not verified

- The fine-tuned GLACIER checkpoint was not downloaded or loaded; its size, format check and metrics are from the
  author's run log. No board score exists for it on any base.
- `ryotakaki` byte-identity is the author's statement (hash prefixes in the description); the files were not
  hashed by us.
- SCORE_DESCENDING page 2 of the notebook list failed (HTTP 500); scores below the top 100 come from the
  DATE_RUN pages (runs since about 11-24).
- Dataset search is keyword based; a model dataset with an unrelated title would be missed.
