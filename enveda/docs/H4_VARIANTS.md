# H4: variant arms STACK-REF and STACK-F2-PB (2026-12-13)

Task (main, 19:30 UTC 12-13): pre-build two variant arms tonight as committed, validated src0 W19 fast commits, so
main can decide at 01:40 UTC 12-14 which of them get the 12-14 slots. H4 does not submit.

- **Task A, STACK-REF:** REF + GL-ft + KEEP1 + MT8, which is H3's stack on the REF base (no NLC cell). REF read 0.531
  against F2's 0.530, so this is the no-NLC final option.
- **Task B, STACK-F2-PB:** STACK-F2 with `zjzdgrzh/casmi26-physbreak-isomer-v1` as a second new scorer inside the KEEP1
  fusion, next to np4ens. It is built only after a static compliance review (section 3).

Builder `scripts/make_h4.py` (ours). It imports `make_fast`, `make_h1_keep1`, `make_mt8`, `make_rrf`, `make_src0` and
`kaggle_common` read-only, and edits none of them. Tests are in `tests/test_make_h4.py` (14 tests). No
`pc_src_mask` / `src_mask`. No NIST. Nothing third-party was executed or imported locally. No submission.

## 0. Answer first

| arm | slug | what | code sha256 (16) | CPU check | GPU fast commit | validate |
|---|---|---|---|---|---|---|
| STACK-REF | `casmi26-h4-stack-ref-src0` | REF v1 + GL-ft + KEEP1 + MT8 (= STACK-F2 minus the NLC cell) | `296de8069c5cdd66` | `h4-cpu-stack-ref` v1 COMPLETE | **v1 COMPLETE** (151 s; KEEP1 preflight on cuda) | **OK rows 400, 25 x 400** |
| STACK-F2-PB | `casmi26-h4-stack-f2pb-src0` | STACK-F2 with KEEP1-PB (np4ens + PhysBreak 0.5 / 0.5 in the 55% neural half) | `7bc8d1038ebce1aa` | `h4-cpu-stack-f2pb` v3 COMPLETE | **v1 COMPLETE** (95 s log; KEEP1-PB preflight on cuda, PhysBreak on cuda) | **OK rows 400, 25 x 400** |

- **Both arms pass make_src0 `check`:** "CHECK OK: no load or use of the source-group column".
- **Structure:**
  - STACK-REF: all 44 REF cells are byte-identical (as whole cell dicts) and in order, with 6 cells inserted at
    STACK-F2's places. STACK-REF equals STACK-F2 minus `nlc-rerank`, cell dict for cell dict.
  - STACK-F2-PB: all 49 other STACK-F2 cells are byte-identical. Only the two KEEP1 cells are replaced, in place.
- **PhysBreak compliance (section 3): passes with one restriction.** We use only the bundle's 5 refit set-transformer
  folds. Their training run is the published `train_physbreak.py` (stage 2, train.parquet only). Licence CC0. No
  NIST, no MassSpecGym test.
  - **The bundle's LightGBM refit trees are not used.** They hold 436-450 trees per fold, so they are the 450-round
    smooth GBDT, not `train_physbreak.py`'s 320-round lambdarank. No published script trains that objective on the
    refit slates or writes it into the bundle.
  - **One gap for main:** the cache-building step (train.parquet -> `cache/scorer_data/*`) is not published (3.3).
- **Weight split (section 4):** np4ens 0.5, PhysBreak 0.5 inside the 55% neural half.
  - This is Iter17's averaging: a weighted mean of the scorers' z columns, with the weights renormalised over the
    scorers that produced a column. Iter17's tuned weights belong to its own 8 scorers; ours are untuned, so equal.
  - Without a PhysBreak column the cell equals H1's KEEP1 exactly (test: 300 / 300 lists).
- **Rerun estimate:** STACK-REF about 5.2-6.4 h; STACK-F2-PB about 5.3-6.5 h. The PhysBreak pass adds about 2-4 min,
  measured on Kaggle. Both are under the 9 h limit. Every late cell has a late-session skip and fails closed (section 6).
- **Submit commands:** section 7 (main only).
- **No bank read.** np4ens, and PhysBreak too, trained on train.parquet, which contains every cv178 truth (H1 5).

## 1. STACK-REF (Task A)

### 1.1 Build

- **Base:** REF = `casmi26-0527-swap-fix-src0-fast` v1 (row 18, public 0.531; swap + bug-fix bundle, src0, W19
  fast gate). The local notebook `dist/kaggle/fast/casmi26-0527-swap-fix-src0-fast.ipynb` has code sha256
  `1eb1deff3445bd12`. The code pulled from Kaggle for v1 has the same sha256.
- **Donor:** H3's STACK-F2 `casmi26-h3-stack-f2-src0` v1 (row 24), code `e90c699ccfc133c1`; the pulled v1 code
  matches. Both parents are snapshotted once into `dist/kaggle/h4/parents/`, with their sha256 pinned in the builder.
- **Cells inserted (copied from STACK-F2 as whole cell dicts):**
  - `w1-glft` before the e160 cell `035e4aed` and `w1-glft-audit` after it;
  - `w19-glft-check` and `h1-keep1-check` right before the W19 gate;
  - `h1-keep1` right after `c2-swap`;
  - `h3-mass-top8` right before the proof cell `7b19f7a0`.
  - The builder asserts that each copied cell equals its own builder's output: `make_fast.glft_cells('ft0')`,
    `make_h1_keep1.keep1_text()` / `check_text()` and `make_mt8.cell_source()`.
- **Order:**
  - Full: ... `w1-glft` -> e160 -> `w1-glft-audit` -> ... STRAT -> `c2-swap` -> `h1-keep1` -> `w10-dedup` ->
    `h3-mass-top8` -> proof.
  - Fast prefix: `55ad3d85` -> `w19-glft-check` -> `h1-keep1-check` -> `w19-fast-gate`.
  - This is STACK-F2's order without NLC.
- **NLC independence (static):** REF's 44 cells equal F2's cells as whole dicts, and F2 has one more cell,
  `nlc-rerank`. KEEP1 reads only `_C2_E160_STATE` (e160's member-score dicts), submission.csv,
  `frozen_candidate_evidence.parquet` and `analog_audit.csv`. MT8 reads `MASS_PPM` (Stage 5). None of these is written
  by NLC.
- **Data sources:** STACK-F2's, unchanged: the fork's 23 datasets + np4ens, the fork's kernel source + the GL-ft
  checkpoint's training kernel `hukumjailer/casmi26-timstof-glacier-fold0-np`, the fork's Docker image. Private,
  internet off.
- **Notebook:** `dist/kaggle/h4/casmi26-h4-stack-ref-src0.ipynb`, 50 cells, 997,868 bytes as sent (42,516 under the
  builder's 1 MiB - 8 KiB bar, 50,708 under 1 MiB), code sha256 `296de8069c5cdd66`.

### 1.2 Checks

- `python3 scripts/make_h4.py smoke --arm stack-ref`: OK. `diff_report_ref` proves:
  - the REF cells are byte-identical and in order;
  - the placements are as above;
  - the inserted cells are STACK-F2's;
  - STACK-REF == STACK-F2 minus `nlc-rerank` (cell dicts);
  - the metadata adds only `h4`;
  - the COMMIT_MODE reads and the fast prefix (preflights aside) are REF's;
  - the src0 scan finds 214 layers and 0 uses, and the static checks find 0;
  - the gate stubs pass (fast commit: placeholder written, later cells skipped; rerun: inert).
- `python3 scripts/make_src0.py check dist/kaggle/h4/casmi26-h4-stack-ref-src0.ipynb`: **CHECK OK**.
- `tests/test_make_h4.py::test_stack_ref_structure_and_tamper`: passes. Four tampers are each caught: a base cell
  edited, MT8 moved before KEEP1, KEEP1 switched off, metadata added.

### 1.3 Kaggle

| kernel | type | pushed (UTC) | status | preflights | `validate_submission.py` |
|---|---|---|---|---|---|
| `h4-cpu-stack-ref` v1 | CPU check | 19:32:26 | COMPLETE (69 s log) | `[w19] GL-ft preflight ok` (sha256 `72b891f88ffba5bb`, 264 tensors, 185 differ); `[h1] KEEP1 preflight ok` (device cpu, 3 scored) | OK rows 400, 25 x 400, unparsable 0 |
| `casmi26-h4-stack-ref-src0` v1 | GPU T4 fast commit | 19:32:44 | **COMPLETE** after 151 s (47 s log) | the same GL-ft line; `[h1] KEEP1 preflight ok`: **device cuda**, 3 scored, 12 spectra, 3 invalid, written, 7.4 s | **OK rows 400, 25 x 400, unparsable 0** |

- Both logs have the Stage 0 line: pipeline pins `cb9e98a1d1bbee95`, placeholder sha256 `dcbae0ebd972ad2a` (400 rows
  x 25, as every earlier fast commit), and no Traceback.
- Pulled code of both kernels: `296de8069c5cdd66` = local. Private, internet off.

## 2. STACK-F2-PB (Task B): build

- **Base:** H3's STACK-F2 v1 (pinned, as in 1.1).
- **Edit:** two cells replaced in place, nothing else changed.
  - `h1-keep1` -> `h4-keep1pb` (KEEP1-PB);
  - `h1-keep1-check` -> `h4-keep1pb-check` (its fast-commit preflight).
- **Order:** ... STRAT -> NLC -> `c2-swap` -> `h4-keep1pb` -> `w10-dedup` -> `h3-mass-top8` -> proof. The fast prefix
  is `55ad3d85` -> `w19-glft-check` -> `h4-keep1pb-check` -> `w19-fast-gate`.
- **The KEEP1-PB cell** (our code, 20,692 chars, sha256 (16) `83659e0d91d96869`):
  - It is H1's KEEP1 cell with renamed symbols (`_h4k_` / `H4K_`, so nothing collides with or depends on H1's
    names) and the second scorer added.
  - The np4ens child script is H1's `SCORER`, verbatim, with the same sha256 pins (asserted).
  - The PhysBreak child script is ours, `make_h4.PB_SCORER`:
    - it puts the dataset folder first on `sys.path`, imports `physbreak_features` and `physbreak_model`, and asserts
      that both came from that folder;
    - it loads `physbreak_v1_bundle.pt` with `torch.load(weights_only=True)`, allowlisting only numpy's array
      reconstructor, `ndarray`, `dtype`, the numpy dtype classes and `_codecs.encode`, so no pickle code runs;
    - it builds the 5 `st_folds_refit` set-transformers (`strict=True`) and features each list with
      `extract_slate_phys_features(spectra, top25, tims_ppm_offset=-1.5)`, the author's inference setting;
    - its score is the mean logit over the 5 folds, and a candidate PhysBreak cannot featurise gets None;
    - one list's error leaves that list without a PhysBreak column.
  - sha256 pins are checked on Kaggle before each run, for `physbreak_v1_bundle.pt` (`1a591163...`),
    `physbreak_features.py` (`78b62fb6...`) and `physbreak_model.py` (`7184f0ef...`). They equal the dataset's own
    `sha256.json` and our download.
- **The preflight** follows H1's pattern and is inert when `RUN_PIPELINE`.
  - The KEEP1-PB text is embedded as zlib + base64 (the plain repr would break the 1 MiB limit). The cell asserts
    its sha256, the builder asserts it decodes to the cell, and make_src0 decodes and scans the blob.
  - The text is executed with `H4K_SELFTEST` set (definitions only), then `_h4k_run` runs end to end on a synthetic
    submission of 3 visible test molecules. This covers both children, the fusion, KEEP1 and the CSV round trip.
  - It asserts `pb_scored == 3` and `neural_columns == {'2': 3}`.
  - A timing probe then runs the PhysBreak child alone on 20 test molecules x 25 distinct train.parquet structures
    (500 structures, so no cache reuse).
- **Data sources:** STACK-F2's + `zjzdgrzh/casmi26-physbreak-isomer-v1` (25 datasets). Private, internet off, GPU T4.
- **Notebook:** `dist/kaggle/h4/casmi26-h4-stack-f2pb-src0.ipynb`, 51 cells, 1,033,255 bytes as sent. That is 7,129
  bytes under the builder's 1 MiB - 8 KiB bar and 15,321 under 1 MiB, against STACK-F2's 1,027,254.

## 3. PhysBreak compliance review (static only)

Downloaded as data on 12-13 19:27 UTC into a new empty directory,
`scratchpad/h4/physbreak_dl/` (the session scratchpad, outside the repo).

- **Dataset:** `zjzdgrzh/casmi26-physbreak-isomer-v1`, current version 2 (updated 12-13 06:32 UTC), 11 files,
  39.6 MB. Every sha256 equals the dataset's own `sha256.json`.
- **How it was read:** no file was executed or imported. The `.py` files were read as text. The `.pt` was read with
  `pickletools.genops` (an opcode listing) and a symbolic stack walk that never imports or calls anything. The tools
  are in `scratchpad/h4/tools/`.
- **Where it runs:** only inside our Kaggle kernels.

### 3.1 What the bundle holds (symbolic walk of `physbreak_v1_bundle.pt`)

| key | content | writer in the dataset | used by us |
|---|---|---|---|
| `arch`, `in_dim`, `d_model`, `n_layers`, `n_heads` | `PhysBreakIsomerNetV1`, 64, 128, 3, 4 | `train_physbreak.py` | yes (asserted / architecture) |
| `st_folds_refit` | 5 set-transformer state dicts | `train_physbreak.py` stage 2 (full `in_train` refit) | **yes** |
| `st_folds_cv` | 5 state dicts | `train_physbreak.py` stage 1 (strict CV) | no |
| `lgb_folds_refit` | 5 compiled tree sets, **437 / 450 / 436 / 448 / 447 trees** | none matches (see 3.2) | **no** |
| `lgb_folds_cv` | 5 compiled tree sets, 450 / 449 / 447 / 442 / 450 trees | `upgrade_physbreak_gbdt.py` fits this objective on the CV slates, but writes it to a separate npz | no |
| `provenance` | "Competition train.parquet ONLY (EXTLIB_NIST_CLEAN=True, zero external spectra, zero NIST)"; TimNP-CV-500 MRR 0.66861, ENP-206 MRR 0.41011 | `train_physbreak.py` | no |
| `npx_trees` | 3 compiled tree sets (NP-likeness classifier) | `npx_features_and_train.py` (LOTUS / COCONUT / NPAtlas structures vs train non-NP) | no |
| `metaphys_pl_weights`, `msgym_clean_pl_w_m2`, `msgym_clean_pl_w_m3` | 14 / 15 / 15 floats (meta weights over other models' scores) | no published writer (`verify_forum_upgraded_models.py` prints, does not save; it imports unpublished `verify_cv_gain`) | no |

The pickle has 8 globals in total: `_codecs.encode`, `collections.OrderedDict`, `numpy.dtype`, `numpy.ndarray`,
`numpy._core.multiarray._reconstruct`, `torch.FloatStorage`, `torch.LongStorage` and `torch._utils._rebuild_tensor_v2`.
That makes it loadable with `weights_only=True`. A self-made file of the same shape loads locally with our allowlist,
and the real bundle loads on Kaggle (CPU v3).

### 3.2 Checks

| check | finding | verdict |
|---|---|---|
| weights come with their training code | `train_physbreak.py` (slate builder, 5-fold scaffold-disjoint training, stage 2 refit, `torch.save` of the bundle), `physbreak_features.py` (64 features, numpy + RDKit only, no file or network access), `physbreak_model.py` (torch only) are published, and `train_physbreak.py` writes `st_folds_refit`. **But `lgb_folds_refit` (436-450 trees per fold) cannot be `train_physbreak.py`'s lambdarank (`num_boost_round=320`)**: it is the smooth binary GBDT of `upgrade_physbreak_gbdt.py` (450 rounds), which that script fits only on the strict-CV slates and never writes into the bundle. The README's "smooth GBDT weights (`lgb_folds_refit`)" therefore come from an unpublished run. | **pass for `st_folds_refit` only**; the LightGBM refit trees and the three meta-weight lists are not used |
| training data = train.parquet (+ public structure lists) | `st_folds_refit`: slates from the timsTOF spectra of `in_train` molecules; every decoy is drawn from `in_train` molecules (same formula, then mass neighbours). Structure lists (LOTUS / COCONUT / NPAtlas) feed only `npx_trees` (not used). TimNP-CV-500 and ENP-206 (np-examples) are evaluation only in this script | pass |
| no NIST, no MassSpecGym test | no NIST file or library in any script; the bundle states "zero NIST". "MassSpecGym" appears only as "MassSpecGym-clean" meta weights fitted without the ICEBERG / GLACIER columns (not used). train.parquet's host-approved GNPS-NIST14-MATCHES rows are host data | pass |
| licence CC0 | Kaggle licence "CC0: Public Domain"; README "CC0-1.0" | pass |
| network, subprocess, dynamic code in what runs on Kaggle | `physbreak_features.py` and `physbreak_model.py`: no `open`, `os`, `sys`, `subprocess`, `eval` / `exec`; no file or network access | ok |

### 3.3 Gap for main (not a fail of the stated checks)

`train_physbreak.py` reads a pre-built cache, `cache/scorer_data/`:
- `mol_meta.parquet` (smiles, formula, mass, scaffold, is_np, in_train);
- `spec_meta.npz`, `spec_is_tims.npy`, `spec_ptr.npy`, `peak_mz.npy`, `peak_int.npy`;
- `timnp_cv500_meta.npz`.

The script that builds this cache from train.parquet is not in the dataset. The script names every array it reads,
and all of them are train.parquet fields plus RDKit scaffolds and formulas. Re-running the training would still need
that preprocessing rewritten.
- np4ens publishes its `prepare_fast.py`. cosmorin's neon scorers have no training code at all.
- Main decides whether this gap matters for the finals. STACK-F2-PB is built so that dropping it costs nothing:
  STACK-F2 is the same notebook without PhysBreak.

## 4. The fusion and the weight split

Per list (top 25, library_max < 0.80, at least 3 candidates; rank 1 locked; 26+ untouched):

```
valid   = candidates np4ens scores (as in H1)
c_np    = z(np4ens) over valid
c_pb    = z(PhysBreak) over valid and PhysBreak-featurised   (only if >= 2 such values with spread; else no column)
neural  = z( sum_s w_s c_s / sum_s w_s )      w = {np4ens: 0.5, physbreak: 0.5}, sum over the columns present
jn4     = z(0.48 z(v10) + 0.22 z(v9) + 0.16 z(cp) + 0.14 z(v11))          (H1's bridge, e160's cached dicts)
lin     = 0.55 neural + 0.45 jn4
sig     = z(0.75 z(lin) + 0.25 z(RRF_k4 over [c_np, c_pb, jn4 columns]))
score   = -log1p(rank index) + 0.31 sig ; ranks 2-25 sorted by score (stable)
```

- **Why 0.5 / 0.5:** Iter17 computes `comb_self = sum_k norm_w[k] * col_k`, with `norm_w = w / sum(w)` over the
  scorers that ran (cell `ae3e92ec`, lines 1577-1606 of the extracted cell). Its own weights (fragdiff_emformer 0.21, atompeak_bridge 0.11, fragdiff_bridge 0.10,
  molgraph_2d 0.07, ...) were
  tuned for those 8 checkpoints and say nothing about ours. With no tuned weights, equal weights are the rule's
  neutral form.
- **Renormalisation:** Iter17 renormalises once per run, over the scorers that succeeded. We do it per list, so a
  list PhysBreak cannot score gets np4ens at weight 1. The two agree when both scorers score every list, which they
  did in the Kaggle preflight and the timing probe (20 / 20).
- **RRF:** it runs over every column, as in Iter17 (`mat = cols_self + jn_cols`).
- **The fallback is H1 exactly:** with no PhysBreak column, `0.5 c_np / 0.5 = c_np` (exact in floating point) and the
  RRF matrix is `[c_np] + jn4`.
  - `test_without_physbreak_equals_h1_keep1`: `_h4k_order(top, nps, None, jn)` equals H1's `_h1k_order` on 300 random
    lists, as do a constant and an all-None PhysBreak column.
  - `test_two_scorer_fusion_matches_reference_and_keeps_rank1`: with PhysBreak, it equals an independent reference
    on 300 lists (over 280 with two neural columns, over 100 reordered), and rank 1 never moves.

## 5. Checks (Task B)

Local:
- `python3 scripts/make_h4.py smoke --arm stack-f2pb`: OK.
  - `diff_report_pb`: the order is STACK-F2's with the two cells replaced in place, and every other cell is
    byte-identical as a dict.
  - The cell text and the guard (only the bridge `if` and the run guard execute at top level) are checked. The
    preflight is inert and embeds exactly the cell.
  - The np4ens child is H1's; the pins are as above.
  - The metadata adds only `h4`; the COMMIT_MODE reads and the fast prefix are STACK-F2's (preflight aside).
  - Size is under the bar.
  - The src0 scan finds 217 layers and 0 uses; static checks 0; the gate stubs pass.
- `python3 scripts/make_src0.py check dist/kaggle/h4/casmi26-h4-stack-f2pb-src0.ipynb`: **CHECK OK**.
- `tests/test_make_h4.py`: 14 passed. Beyond the fusion tests, the stub-scorer runs on real test ids (4 modes) check:
  - PhysBreak ok: 2 neural columns, rank 1 and the multisets kept, library-shielded / short / unscored lists
    untouched, and PhysBreak asked only for the lists np4ens scored;
  - PhysBreak fails, starts late (7.95 h) or has no bundle: the output file equals H1's KEEP1 output **byte for byte**;
  - a commit run raises on a PhysBreak failure.
  - Other tests cover the session guard and rerun fail-closed path, clean texts (no `weights_only=False`; only
    `ck['st_folds_refit']` read), the pins against the static download, the structure and tamper cases for both
    arms, and dist = builder.
- Full `python3 -m pytest -q`: **822 passed, 1 skipped** (11 min; `logs/h4/pytest_full.log`).

Kaggle (private, internet off):

| kernel | type | pushed (UTC) | status | `[h4] KEEP1-PB preflight ok` | timing probe | `validate_submission.py` |
|---|---|---|---|---|---|---|
| `h4-cpu-stack-f2pb` v1 | CPU check | 19:37:36 | ERROR: `weights_only` refused `numpy.dtypes.Int32DType` (numpy 2) | - | - | - |
| `h4-cpu-stack-f2pb` v2 | CPU check | 19:40:06 | COMPLETE (superseded: the scorer still used the LightGBM refit trees, removed after 3.2) | device cpu, np4ens 3 scored, PhysBreak 3 scored, 2 neural columns | 20 / 20 lists, 10.1 s | OK 400 x 25 |
| `h4-cpu-stack-f2pb` v3 | CPU check (final code) | 19:43:07 | **COMPLETE** | device cpu; np4ens 3 scored, 12 spectra, 3 invalid; PhysBreak 3 scored, 0 failed, 3 invalid, 4.3 s; `neural_columns {"2": 3}`; written | 20 / 20 lists, 500 structures, 57 spectra, child 10.6 s wall (6.9 s scoring) | OK rows 400, 25 x 400, unparsable 0 |
| `casmi26-h4-stack-f2pb-src0` | GPU T4 fast commit | 19:43:18; QUEUED 602 s twice, each time deleted (own kernel, status '' re-checked first: 19:53:22, 20:06:21) and re-pushed fresh (19:53:48, 20:06:48) | **v1 COMPLETE** at about 20:09 (95 s log) | **device cuda**; np4ens 3 scored, 12 spectra, 3 invalid, 11.9 s; PhysBreak 3 scored, 0 failed, 3 invalid, **pb_device cuda**, 4.3 s; `neural_columns {"2": 3}`; written | 20 / 20 lists, 500 structures, 57 spectra, child 9.0 s wall (5.5 s scoring, cuda); 400 lists about 180 s | **OK rows 400, 25 x 400, unparsable 0** |

- GPU log: `[w19] GL-ft preflight ok` (sha256 `72b891f88ffba5bb`, 264 tensors, 185 differ), the Stage 0 line (pins
  `cb9e98a1d1bbee95`, placeholder sha256 `dcbae0ebd972ad2a`, the same as every earlier fast commit), 0 Tracebacks.
- Pulled code of the GPU kernel and of the CPU copy v3: `7bc8d1038ebce1aa` = local. The GPU lease file is released
  (`gpu_slots.py`: busy 0/2 afterwards).

## 6. Rerun time and the late-session guards

| part | STACK-REF | STACK-F2-PB |
|---|---|---|
| base pipeline (G4 projection for this lineage) | 5.1 to 6.3 h (REF has no NLC cell; NLC is seconds) | 5.1 to 6.3 h |
| GL-ft drop-in | about 0 (same GLACIER jobs, other checkpoint) | about 0 |
| KEEP1 np4ens child (H1) | about 1 to 3 min | about 1 to 3 min |
| PhysBreak child | - | about 2 to 4 min: the GPU fast commit's probe took 9.0 s wall (5.5 s scoring) for 20 lists x 25 new structures, so about 180 s for 400 lists (CPU copy: 10.6 s / 6.9 s); the RDKit features are CPU-bound |
| MASS-TOP8 | under 1 s | under 1 s |
| **total** | **about 5.2 to 6.4 h** | **about 5.3 to 6.5 h** |

Late-session guards. Each one fails closed and keeps the lists the previous cell left:
- **GL-ft:** in the rerun, a missing checkpoint or package means stock GLACIER (W1).
- **KEEP1 (STACK-REF, H1's cell):**
  - skipped if it starts after 8.0 h;
  - the np4ens child is killed at min(1,500 s, 8.6 h - elapsed);
  - any error keeps the swap's lists.
- **KEEP1-PB (STACK-F2-PB):**
  - The whole cell has the same 8.0 h skip and np4ens timeout as H1's cell.
  - PhysBreak starts only if the session is under 7.9 h when np4ens is done. Its child is killed at
    min(1,200 s, 8.6 h - elapsed).
  - A PhysBreak error, timeout, late start, missing bundle or sha256 mismatch drops only the PhysBreak column, and
    the lists then equal STACK-F2's KEEP1 output (test above).
  - Any other error keeps the swap's lists.
- **W10 dedup / MT8:** skipped after 8.90 h, as in STACK-F2.

## 7. Submit commands (main only; H4 never submits)

Submit only versions that are COMPLETE and validated (sections 1.3 and 5). Run `python3 scripts/kaggle_submit.py
--check` first (5 per UTC day).

STACK-REF:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h4-stack-ref-src0 --version 1 --config swap_fix_1234_glft0_keep1np4_mt8_src0 --local-score "n/a (fast commit; rerun = REF swap-fix-src0-fast v1 + GL-ft drop-in glacier_timstof.pt 72b891f8 + KEEP1 ranks 2-25 fusion np4ens + jnliang e160 4P + MASS-TOP8 = STACK-F2 without the NLC cell; not bank-read: np4ens trained on bank molecules; parts: GL-ft honest 0.0000, MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "REF + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 locked in both late cells: 0527 swap + bug-fix bundle (no NLC), src0; fast commit (H4 stack-ref)"
```

STACK-F2-PB:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h4-stack-f2pb-src0 --version 1 --config swap_fix_1234_nlc_glft0_keep1np4pb_mt8_src0 --local-score "n/a (fast commit; rerun = STACK-F2 casmi26-h3-stack-f2-src0 v1 with KEEP1-PB: np4ens + PhysBreak refit set-transformer folds, 0.5 / 0.5 in the 55% neural half, Iter17 rule; PhysBreak fail-closed to STACK-F2; not bank-read: both scorers trained on bank molecules)" --message "final 2 + GL-ft drop-in + KEEP1-PB ranks 2-25 fusion (np4ens + PhysBreak 0.5/0.5 + jnliang e160 4P) + MASS-TOP8, rank 1 locked: 0527 swap + bug-fix bundle + NLC, src0; fast commit (H4 stack-f2pb)"
```

## 8. Residual risk

- **The fast commit does not run the pipeline.** The rerun is the first time KEEP1-PB (and STACK-REF's KEEP1 on the
  REF lists) runs on real lists. Every component has run on Kaggle through the preflights, on synthetic lists and the
  real test spectra.
- **No board or honest offline read of PhysBreak in this role.** Its own card numbers (TimNP-CV-500 0.669, ENP-206
  0.410) are for the 0.55 / 0.45 set-transformer + GBDT ensemble re-ranking a different base, not for our use. H2 4B
  noted that adding ICEBERG and GLACIER to the same fusion read 0.531 (767339), so the fusion is sensitive to what is
  added.
- **We use the set-transformer half only** (section 3.2). The author's ensemble also had the GBDT half, so this is not
  the configuration the author validated.
- **PhysBreak features use the incoming order:** a "same top formula" feature reads the first 8 incoming candidates.
  We pass the swap's order, as the author passed his base order.
- **Licences:** PhysBreak is CC0. np4ens weights are CC BY-NC 4.0 (inherited from H1; prize licensing only).
- **The 3.3 gap** (unpublished cache builder) is main's call.
- **Source size:** STACK-F2-PB is 15 KB under Kaggle's 1 MiB limit. Any later edit to it must stay compressed.

## 9. Files and commands

| item | value |
|---|---|
| builder | `scripts/make_h4.py` (arms `stack-ref`, `stack-f2pb`) |
| tests | `tests/test_make_h4.py` (14) |
| parents (snapshots, sha256 pinned) | `dist/kaggle/h4/parents/casmi26-0527-swap-fix-src0-fast.ipynb` (`1eb1deff...`), `dist/kaggle/h4/parents/casmi26-h3-stack-f2-src0.ipynb` (`e90c699c...`) |
| notebooks | `dist/kaggle/h4/casmi26-h4-stack-ref-src0.ipynb` (`296de8069c5cdd66`), `dist/kaggle/h4/casmi26-h4-stack-f2pb-src0.ipynb` (`7bc8d1038ebce1aa`) |
| GPU kernels | `casmi26-h4-stack-ref-src0` v1, `casmi26-h4-stack-f2pb-src0` v1 |
| CPU copies | `h4-cpu-stack-ref` v1, `h4-cpu-stack-f2pb` v3 |
| outputs | `dist/kaggle/output/<slug>_v<N>/` |
| push ledger, logs | `dist/kaggle/h4/pushes.jsonl`; `logs/h4/gpu_push_stack_*.log` |
| static review tools | `scratchpad/h4/tools/` (`dl_dataset.py`, `pt_static.py`, `pt_symbolic.py`, `fake_bundle.py`) |

```
python3 scripts/make_h4.py notebook --arm all
python3 scripts/make_h4.py smoke --arm stack-ref ; python3 scripts/make_h4.py smoke --arm stack-f2pb
python3 scripts/make_src0.py check dist/kaggle/h4/casmi26-h4-stack-ref-src0.ipynb
python3 scripts/make_src0.py check dist/kaggle/h4/casmi26-h4-stack-f2pb-src0.ipynb
python3 -m pytest -q tests/test_make_h4.py
python3 scripts/make_h4.py cpu-push --arm ARM ; python3 scripts/make_h4.py cpu-fetch --arm ARM --version-tag vN
python3 scripts/make_h4.py push --arm ARM --wait --fetch      # gpu_slots, lease; own kernel deleted + re-pushed after 8 min QUEUED
python3 scripts/make_h4.py pulled --arm ARM                   # pulled code sha256 vs local
python3 scripts/validate_submission.py dist/kaggle/output/<slug>_v<N>
```
