# W2: hukumjailer fold-honest scorers in k = 10 rank fusion (the "Need luck." recipe)

Agent W2, 2026-12-07. Arm `casmi26-0527-swap-hjrrf` (and the conservative `-c`) = our 0.527 fork + sanpier's swap
cell + one cell that reorders every non-library final list by
`1/(10 + base_pos) + 1/(10 + r_dreams) + 1/(10 + r_fwd)`.
Code: `scripts/hj_cell.py` (the cell), `scripts/make_hjrrf.py` (builder, push, fetch, check, bank scoring),
`tests/test_hj_cell.py`. Third-party code was read as text only on this machine; it ran only inside our Kaggle
kernels.

## 0. Answer first

- **Step 1 (hukumjailer's OOF pool, regenerated; 1,045 queries; paired bootstrap 90%): the literal recipe (DreaMS +
  forward-MS2, K = 10, equal weights, rank 1 free) loses on the stronger base proxy: B3 (non-channel LTR + stock
  GLACIER, MRR 0.642) -0.024 [-0.040, -0.009], rank 1 +92 / -140; NP stratum -0.037. On the weaker B1 (MRR 0.594) it
  is flat, +0.008 [-0.009, +0.023].** Per the brief the recipe arm is stopped (built, not pushed).
- The culprit is forward-MS2 (alone: -0.061 on B1, -0.089 on B3; its single-channel MRR in their log is 0.318).
  DreaMS-GINE alone wins on both proxies: W 1 +0.046 / +0.016, W 0.5 +0.037 / +0.021 [+0.012, +0.029] (B3 NP stratum
  +0.012), and keeping rank 1 on the half of the lists with the largest base margin: +0.044 / +0.028.
- Eligibility: eligible (section 2).
- Bank v1 decides (coordinator: no GPU push before it). Pre-registered primaries for `scripts/eval_bank_hj.py`
  (accepted 12-07): hj_free (the recipe), hj_dreams_w05, hj_dreams_mlock50. Board rule, fixed before the bank
  landed: delta >= +0.005 against the fork's final lists, paired 90% CI lower bound > 0, NP-stratum CI lower bound
  >= -0.005 with NP = npq (top quarter of the bank by NP_Score, about 100 molecules; coordinator 12-07; np_like, 15
  molecules, and in_np, 9, are information only). Otherwise the best secondary is reported, not boarded.
- Primary 4 (added 12-07 before any bank data, now the lead): DreaMS W 0.5 + GLACIER-ft (W1's gl_timstof channel)
  W 0.5, K 10, margin lock q 0.5, lists without GLACIER-ft scores DreaMS-only. Pool B3: **+0.037 [+0.029, +0.046]**,
  NP stratum +0.038 [+0.027, +0.049], positive NP +0.043, rank 1 +58 / -15 (free: +0.039 [+0.030, +0.049], +79 / -31);
  B1: +0.057 (free +0.068).
- Its board arm `casmi26-0527-swap-dreams-glft` is built and smoke-tested, not pushed (section 4.4); it waits for
  the bank v1 verdict.
- 12-09 stack arms (built, smoke-tested, NOT pushed; section 4.5): `casmi26-0527-swapb-dreams` (swap-b base +
  the DreaMS cell of `casmi26-0527-swap-dreams`), `casmi26-0527-swapb-fix-dreams` (the same + W10's fix bundle
  swap_fix_1234) and, only if primary 4 wins its tiebreak, `casmi26-0527-swapb-fix-dreams-glft`. Bank v1 estimate
  (section 5.2): swap-b + DreaMS +0.0432 [+0.0309, +0.0563] vs the fork (+26 / -2), +0.0338 [+0.0230, +0.0452] over
  swap-b alone, but only +0.0013 [-0.0042, +0.0071] over the pushed swap-dreams: the two levers mostly re-lead the
  same lists (13 of swap-b's 22 swaps are lists DreaMS alone also re-leads).
- SWAP-LAST (section 4.6 / 5.3; replaces swapb-dreams for 12-09): swap a, DreaMS + LIB-TAIL, then the swap-b cell
  last. `casmi26-0527-dreams-swapb-last` (+ `fix-` with swap_fix_1234): bank +0.0119 [+0.0050, +0.0200] over
  swap-dreams, rank 1 +6 / -0, npq +0.032. Final-2 hedge `casmi26-0527-[fix-]dreams-swapb-last-lo` (DreaMS W 0.25,
  union lock): -0.0038 [-0.0113, +0.0041] vs swap-dreams, 0 rank-1 losses vs the fork. Built, smoke-tested, not
  pushed; primary-4 versions built, to push only if primary 4 passes and wins its tiebreak.
- **Primary 4 (12-08 01:25): FAIL** on the deciding control rule: minus DreaMS + stock GL +0.0051 [-0.0011,
  +0.0116], npq +0.0099 [+0.0016, +0.0207]; tiebreak not won; SWAP-LAST on its lists loses one npq rank-1 truth
  (fable's kill). The glft arms stay unpushed (section 5.1).

## 1. Step 1: labelled evidence

### 1.1 What hukumjailer published

- `hukumjailer/casmi26-phase4-oof-meta-ranker` v7 (GPU, 46 min): output = the fitted stackers (CatBoost / LightGBM,
  5 folds, with and without priors), `ablation_report.json`, `msagg_ref_pack.npz` and the module sources.
  **The OOF candidate table itself (32,497 rows, 1,045 queries, per-channel scores + truth) is built in memory and
  not written.** No earlier output, dataset or other kernel of the author holds it.
- Their log (ablation report): pool = DreaMS-GINE top-40 of a +-15 ppm window over LOTUS / NPAtlas + fold
  structures, 2 x 600 stratified queries of identity folds 0 and 1 (70 % documented NP, 30 % undocumented), each
  channel fold-honest (fold-k model on fold-k queries). Truth in the 40-pool: 91.1 %. Single channels, MRR@25 over all
  1,045 queries: GLACIER-ft 0.604, DreaMS-GINE 0.542, forward-MS2 0.318, MS-AGG library neighbour 0.298;
  stack of 54 features 0.706 (0.667 without the 4 popularity priors).
- Fold kernels (outputs read: configs, split audits, training results): DreaMS-GINE fold 0 val MRR@25 0.642 (2,000
  identity-fold-0 queries, SWA), forward-MS2 fold 0 composite MRR 0.554 (neg NP 0.574, Na/K 0.476, pos NP 0.597).

### 1.2 The pool, regenerated

Our private CPU kernel `ograhulrajkumar/w2-hjpool-cpu` (slug outside `casmi*` so that `scripts/gpu_slots.py` does
not count it) runs hukumjailer's phase-4 notebook v7 verbatim (cells 1-2, same data sources and the same six
kernel sources) plus one patch cell that inserts, right after the OOF table is built, a dump of the table
(`oof_pool.parquet`) and the query strata (`q_meta.json`) and returns before the stacker fits.
Evaluation: `<scratchpad>/w2hj/code/eval_pool.py` (our code, data only).

Base proxies (the pool has no public-pipeline position; these are the closest stand-ins it supports):
- **B1**: OOF LightGBM lambdarank (5 folds by query) on every non-channel feature: the 4 priors, MS-AGG library
  neighbours, MAGMa / MS2Analyzer physics, mass / formula, query context. No DreaMS, GLACIER or forward-MS2 input
  (the 4 DreaMS-derived Tanimoto columns and `magma_glacier_rank_delta` excluded).
- **B3**: B1 + stock GLACIER (the fork's base also carries stock GLACIER / ICEBERG and four jnliang scorers).
- **B2**: priors only (in LOTUS / NPAtlas, then log references).
List = base top 25 of the 40-pool; RRF ranks the channels inside that list (unscored at the median rank).

The pool rerun reproduces theirs exactly (32,497 rows, 1,045 queries, 952 with the truth in the 40-pool, 91.1 %).
Pool order = the DreaMS-GINE ranking score cos / 0.06 + 0.6 fp_aux (checked: monotone in 100 % of queries; MRR@25 of
the pool order 0.545), the same score the cell computes; channel "dreams" = pool position, "fwd" = fwd_ms2_sim,
"glft" = gl_timstof_sim (GLACIER-ft, W1's), "glpre" = gl_pre_sim (stock GLACIER).

### 1.3 Results (MRR@25 delta against the base, all 1,045 queries, paired bootstrap 90%, rank 1 gained / lost)

| variant (K 10 unless noted) | B1 (0.594) | B3 (0.642) | B3 rank 1 +/- |
|---|---|---|---|
| **recipe: dreams + fwd, W 1 / 1, free** | +0.008 [-0.009, +0.023] | **-0.024 [-0.040, -0.009]** | +92 / -140 |
| recipe, agree (leader changes only if first in both) | +0.015 [+0.006, +0.024] | +0.004 [-0.004, +0.011] | +23 / -23 |
| recipe, K 5 / 20 / 60 | +0.012 / -0.002 / -0.009 | -0.019 / -0.037 / -0.047 | |
| recipe, margin lock 50 % (rank 1 kept on the half with the largest base margin) | +0.027 | +0.012 [-0.000, +0.025] | +73 / -57 |
| fwd alone, free | -0.061 | -0.089 | +67 / -198 |
| **dreams alone, W 1, free** | +0.046 [+0.033, +0.060] | +0.016 [+0.002, +0.029] | +89 / -73 |
| dreams alone, W 1, agree | +0.043 | +0.017 [+0.008, +0.028] | +56 / -38 |
| **dreams alone, W 0.5, free** | +0.037 [+0.028, +0.047] | +0.021 [+0.012, +0.029] | +53 / -28 |
| **dreams alone, W 1, margin lock 50 %** | +0.044 [+0.033, +0.055] | +0.028 [+0.018, +0.038] | +69 / -32 |
| dreams 1 + fwd 0.5, free / margin lock 50 % | +0.035 / +0.041 | +0.011 / +0.029 | |
| dreams 1 + fwd 0.25, free | +0.044 | +0.015 [+0.002, +0.030] | |
| GLACIER-ft + dreams, free (W1's channel, for reference) | +0.084 | +0.040 | +113 / -64 |
| **primary 4: dreams 0.5 + GLACIER-ft 0.5, margin lock q 0.5** (no GLACIER-ft score: dreams only) | +0.057 | **+0.037 [+0.029, +0.046]** | +58 / -15 |
| primary 4, free | +0.068 | +0.039 [+0.030, +0.049] | +79 / -31 |

Strata (B3): the recipe loses on documented NP queries (n 711) -0.037 [-0.056, -0.019], is flat on undocumented
(n 334) +0.004 and wins on negative mode (n 316) +0.043; DreaMS W 0.5: NP +0.012 [+0.000, +0.023], undocumented
+0.041, negative mode +0.046.

Caveats: the pool's candidates are DreaMS-GINE's own top 40 (a different candidate generator from the fork), and
neither proxy contains the fork's four neural scorers, which may overlap with DreaMS; the fork's base is stronger
than B3. Hence the bank v1 run (out-of-train molecules, the fork's own lists) is the deciding test.

## 2. Eligibility (static reading of the trainers)

| model (kernel, version read) | weights from | training data | NIST | code |
|---|---|---|---|---|
| forward-MS2 fold 0 / fold 1 (`casmi26-forward-ms2-alladduct-fold0` v4 / `-fold1` v3) | from scratch ("external_weights": NONE) | `train.parquet` rows of identity folds != k (dmitriigluzdov folds), np-examples panel keys excluded; NP keys from the LOTUS / NPAtlas knowledge table (sampling only) | regex `\bnist\b` over ingest_lib, mode, instrument, adduct asserted 0; compliance PASS | `train_forward_ms2.py` (24.7 KB) + `forward_ms2_model.py` + `gine_encoder.py` in the outputs; notebook public |
| DreaMS-GINE fold 0 (`casmi26-dreams-gine-fold0` v2) | warm start from `casmi26-dreams-v2-isomer-hardened-dual-encoder` v1, itself from `casmi26-dreams-v1-multifp-dual-encoder` v3, itself from the official DreaMS SSL checkpoint (Zenodo 10997887, sha256 4b73da58..., via `ahmedberatozer/casmi26-dreams-ssl-readiness-v1`) | `train.parquet` (2,390,383 kept spectra; fold 0 = 55,107 molecules held out), panel keys excluded | regex over every string column; 0 rows removed; compliance PASS at every step | prepare + train scripts in every kernel of the chain; all public |
| DreaMS-GINE fold 1 (`casmi26-dreams-gine-fold1` v4) | warm start from `casmi26-dreams-v3-fold1-isomer-hardened` v1, itself from the DreaMS SSL checkpoint | same, fold 1 held out | same | same |

- `train.parquet` itself: no row of ours names NIST in any string column (checked: ingest_lib, instrument_type,
  adduct_orig, collision_energy_orig(_units), ionization_mode: 0 matches; the 11 libraries are enveda-180,
  pluskal_ms2, riken, gnps, massbank, mona, spectraverse, msdial, drug_plus, enveda-np-examples, masaryk). The
  trainers' NIST filter is therefore vacuous but present. There is no provenance column that would let anyone drop
  more rows; nothing beyond the competition file and the three dmitriigluzdov tables enters training.
- DreaMS: host-approved model (KAGGLE_INTEL 5); code pinned to pluskal-lab/DreaMS commit dbec3a0b (MIT); weights
  CC-BY-4.0, self-supervised on GeMS (unannotated MassIVE spectra). Its pretraining config lists a NIST20 / MoNA
  probing set for validation metrics only (no gradient into the backbone); the host's DreaMS approval covers it.
- The enveda-np-examples (the 250 "panel" structures) are excluded from every fit, so the NP bank is honest for
  these models too.
- Licence: the hukumjailer notebooks state none; public Kaggle notebooks are Apache 2.0 by Kaggle's default. Parts:
  DreaMS code MIT, DreaMS weights CC-BY-4.0, GLACIER MIT. Data tables: dmitriigluzdov datasets "Other (specified in
  description)" (LOTUS CC0, NPAtlas CC BY-NC).
- Reproducibility: complete public training code for every link of both chains (5 trainers for DreaMS-GINE, 1 per
  forward fold). For a final, the safe route is to re-run the two forward trainers (about 1.1 h each on a T4) and the
  fold-1 DreaMS chain (SSL -> v3 -> GINE) under our account and mount our own outputs.

**Verdict: eligible** (no NIST rows, nothing trained on NIST, public and complete training code, permissive
licences), with the usual caveat that the weights are someone else's until we re-run the trainers.

## 3. The cell (`scripts/hj_cell.py`)

- Scoring: the four models are found under `/kaggle/input` by directory name (`dreams_gine_scorer`,
  `dreams_gine_fold1_scorer`, `forward_ms2_fold0_scorer`, `forward_ms2_fold1_scorer`), accepted only when
  `config.json` and every model source match pinned sha256; the sources are copied to `hj_code/` and imported.
  Inference follows hukumjailer's `run_phase4_oof.py`: DreaMS score = mean over the molecule's spectra (at most 6,
  highest base peak first) of cos(z_spec, z_mol) / temperature + fp_weight * fp agreement; forward score = mean of
  0.5 (0.7 entropy + 0.3 cosine) on the fragment and neutral-loss grids. GPU if available (fp16 autocast), CPU
  retry per model on error, CPU fallback when no GPU.
- Fusion per list: z per model, family = mean z of its fold models, rank 1..m, unscored at (m + 1) / 2;
  `s = 1/(K + pos) + W_dreams/(K + r_dreams) + W_fwd/(K + r_fwd)`, K = 10, W = 1 (step 1 decides).
- Policies: `free` (the recipe; rank 1 can change), `agree` (ranks 2-25 the same; rank 1 changes only when the
  fused leader is first in both families) and `mlock` (free, but rank 1 kept where the fork's top-1 margin >= a
  threshold: `HJ_MLOCK_Q` = q, the q-quantile of the margins of this run's eligible lists computed at runtime
  (preferred: an absolute threshold fitted on the bank need not transfer to the hidden test), or the absolute
  `HJ_MLOCK_THR`; margin = mean over the fork's six e160 scorers of z(rank 1) - z(rank 2) within the list, read from
  sanpier's `_C2_E160_STATE` export that the swap arm already carries; mlock fails closed without it). Every run
  writes `submission_hj_free.csv`, `submission_hj_agree.csv` and, with a threshold, `submission_hj_mlock.csv`, so one
  GPU run can be submitted under any policy (`kaggle_submit.py --file`).
- Guards: library lists (library_max >= 0.825, from frozen_candidate_evidence + LIB_MAX) untouched; lists with
  fewer than 2 or more than 25 candidates untouched; each family must cover >= 50 % of the eligible lists; every
  rewritten list is asserted to be a permutation of its original and every other list byte-identical; any error,
  missing model / spectra, the 1,800 s budget or the 8.6 h session guard leaves submission.csv as it was
  (restored from an in-memory snapshot). The commit run lifts the library guard (the 12 smoke lists are all
  library lists) and raises on failure, as W4's cell does.
- External families (12-07, for primary 4): `HJ_EXT_MODELS` maps a model key to (scorer, output tag), the scorer
  is passed as `_hj_run(..., ext_scorers={'glft': _w1_glft_score})`. GLACIER-ft = W1's cell (a separate notebook
  cell before ours, `scripts/make_glft.py glft_scorer_cell`, not copied): the fork's own `gl_runner.py` through
  `gl_fuse.run_gl` with `--ckpt`, fold 0 `glacier_timstof.pt` -> gf0, fold 1 `glacier_timstof_fold1.pt` -> gf1,
  family glft = mean z of both, as for dg0 + dg1. It runs after DreaMS under its own deadline: at most
  `HJ_EXT_BUDGET_S` (1,500 s, split over the checkpoints, 300 s per checkpoint kept for the runner's kill grace),
  never past `HJ_SESSION_END_S` (8.6 h). `HJ_OPTIONAL_FAMILIES` = ('glft',): no 50 % cover floor; in the scoring
  rerun a missing scorer, an exception or no time left drops only gf0 / gf1, so every list falls back to
  DreaMS-only (`hj_audit.json` `ext` says why); in the commit run it raises. Families without gf* keys never call it.
- Outputs: `submission_pre_hj.csv`, `submission_hj_{free,agree[,mlock]}.csv`, `hj_scores.json`, `hj_audit.json`
  (rank-1 changes per policy, their base positions, coverage, locked count, timings).
- Options added 12-07 late (both default off, so every earlier arm is unchanged): `HJ_LIB_TAIL` (library lists of
  2-25 entries are scored with the others and get ranks 2..n by s, rank 1 kept under every policy; outside the
  cover, margin and quantile computations; not in the commit's exercise, which covers them already; audit
  `lib_tail`) and `HJ_MLOCK_V109` (union lock: 'mlock' also keeps rank 1 where the fork's v10 and v9 both score it
  highest, `_hj_v109_agree`, ties to the earlier position; the quantile is still over every eligible margin; audit
  `mlock.v109_only`).
- Mount safety: the fork's one broad `final_model.pt` search (`_seed_folders`, cell 9) also matches the DreaMS-GINE
  directories (they hold `config_used.json`), but it ranks `casmi26-scorer-train-v80` first and the fork mounts it,
  so its choice is unchanged; every other lookup is path-qualified or hash-pinned. The check compares
  `submission_pre_hj.csv` with the swap arm's output.

## 4. Runs

### 4.1 CPU test kernel `ograhulrajkumar/w2-hjcell-cpu` (private, no GPU)

`python scripts/make_hjrrf.py push --arm test --wait --fetch`: the cell verbatim, the four hukumjailer kernels
mounted, the competition's visible test, our fork's commit output (`casmi26-kozykappa-0527-fork`) as list source.
- v1: run A applied; run B failed closed ("module name gine_encoder already taken": the second call in one
  process). Fixed: a module already imported is reused only if its file matches the pinned sha256.
- v2 (`dist/kaggle/output/w2-hjcell-cpu_v2`, CHECK OK): run A = commit path, the fork's 12 smoke lists, library
  guard lifted: applied, CPU, 36.9 s (dg 9.5 + 8.7 s, fw 2.4 + 2.3 s), rank 1 changed free 9 / agree 4. Run B =
  rerun path, 400 synthetic 25-lists drawn from 301 SMILES: applied, CPU, 366 s (dg 170 + 160 s, fw 17 + 17 s),
  rank 1 changed free 322 / agree 39 (random lists carry no base signal, so the free counts are not indicative).
  Both: coverage 1.0 per family, every list a permutation, untouched lists byte-identical.
- So the CPU fallback alone fits the 1,800 s budget for 400 lists; on the T4 it is a fraction of that.

### 4.2 GPU arms (built, not pushed)

`dist/kaggle/hjrrf/casmi26-0527-swap-hjrrf.ipynb` (`free`) and `casmi26-0527-swap-hjrrf-c.ipynb` (`agree`): 42 cells,
`make_swap.build("swap")` plus the HJ cell at index 40 (after the swap cell, before the proof cell). Mounts: the
fork's `popwenman/casmi26-scorer-train-v80` + the four hukumjailer kernels. Held back by the coordinator (GPU
budget) until the bank v1 verdict.

### 4.3 Bank scoring (`--arm bank`, CPU)

`python scripts/make_hjrrf.py push --arm bank --wait --fetch` once `casmi26-0527-bank-v1` has its output: mounts
that output, the bank dataset and the four models; candidates = the ordered union of every stage's lists
(submission_pre_rrf.csv first, then bank_lists_final / submission / the other stages); writes
`hj_bank_scores.parquet` (molecule_id, smiles, base_pos, dg0, dg1, fw0, fw1, dreams, fwd; families = mean
within-list z over that union) and `hj_<col>.parquet` (molecule_id, smiles, score); the fetch adds `mkey`
(casmi.metric.mkeys) for `scripts/eval_bank_all.py --ext`.

Verdict script: `python scripts/eval_bank_hj.py dist/kaggle/output/casmi26-0527-bank-v1_<tag>
dist/kaggle/output/w2-hjbank-cpu_<tag>/hj_bank_scores.parquet --md <out.md>` replays the cell's own fusion
(`hj_cell._hj_list`, `_hj_fork_margin`) on the bank's fork lists and judges with `eval_bank_all.judge` (MRR delta,
paired bootstrap 90% CI, rank-1 gained / lost, per split): hj_free, hj_agree, hj_lock, hj_mlock_q25/q50/q75 (quantile mode,
HJ_MLOCK_Q = 0.25 / 0.5 / 0.75), hj_mlock_x50 (absolute mode, cross-fitted: each half of the molecules takes the
other half's median margin as a fixed threshold), hj_lmlock50, single families (free, agree, mlock q 0.5 / q 0.25 /
q 0.75 / x50, W 0.5, W 0.5 + mlock q 0.5), forward-MS2 down-weighted (0.5, 0.25), and a subset after the bank run's
own final lists (fork + NLC + swap, `bank_lists_final.csv`). Splits: all, npq, np, in_np, weak, nonweak, lib; the
decision table applies the fixed rule to the four primaries. Primary 4 needs W1's GLACIER-ft bank scores:
`--ext gf0=data/processed/glft/glbank_gl_ft0.parquet --ext gf1=data/processed/glft/glbank_gl_ft.parquet` (both
fold checkpoints, the board arm's family) or `--ext glft=PATH` (one file); without them its row says pending. The harness's single-scorer `ext:` arms cannot express the two-family recipe, hence this
script; no third-party code runs in it.

### 4.4 Board arm for primary 4: `casmi26-0527-swap-dreams-glft` (built, smoke-tested, NOT pushed)

- Builder: `python scripts/make_hjrrf.py notebook --arm dreams-glft` writes
  `dist/kaggle/hjrrf/casmi26-0527-swap-dreams-glft.ipynb` (43 cells = `make_swap.build("swap")` + W1's GLACIER-ft
  scorer cell `w1-glft-scorer` at index 40 + our cell `w2-hjrrf` at index 41, after the swap cell and before the
  proof cell). Settings are fixed in `ARMS["dreams-glft"]` (the CLI weight / lock overrides do not touch it):
  `HJ_MODE 'mlock'`, `HJ_MLOCK_Q 0.5`, `HJ_W {'dreams': 0.5, 'glft': 0.5}`, `HJ_FAMILIES` dreams (dg0, dg1) + glft
  (gf0, gf1), K 10, `HJ_BUDGET_S` 2,700 s, `HJ_EXT_BUDGET_S` 1,500 s. It also writes `submission_hj_free.csv`
  (primary 4 free) and `submission_hj_agree.csv`.
- Checkpoints (= the pool's gl_timstof channel; W1 checks each in the kernel: sha256, stock hyper_parameters and
  tensor shapes with `weights_only`, skipped on mismatch):
  - fold 0 `glacier_timstof.pt`, kernel output `hukumjailer/casmi26-timstof-glacier-fold0-np` (v2), sha256
    `72b891f88ffba5bb781ff91522dc63288bea2298d4916fd57879ed410e894d63`;
  - fold 1 `glacier_timstof_fold1.pt`, kernel output `hukumjailer/casmi26-timstof-glacier-fold0` (v7), sha256
    `6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb`.
  Both trainers assert 0 NIST rows (W1, docs/W1_GLACIER_FT.md).
- Inputs per list (W1's pool policy): real positive [M+H]+ spectra, else the e160 H1N1 proxies of [M+NH4]+ /
  [M-H2O+H]+ plus [M+Na]+; negative-only lists get no GLACIER-ft score and stay DreaMS-only. Candidates = every
  member of every eligible final list (non-library, 2-25 candidates).
- Mounts: the fork's sources (its GLACIER / ICEBERG packages included) + `hukumjailer/casmi26-dreams-gine-fold0`,
  `-fold1` + the two GLACIER-ft kernels (the forward-MS2 kernels are not needed).
- Fail-closed: the 8.6 h refusal at the start of the cell; DreaMS + GLACIER-ft inside the cell's deadline
  (min(start + 2,700 s, 8.77 h)), GLACIER-ft additionally inside its own (at most 1,500 s, never past 8.6 h);
  GLACIER-ft failing alone -> DreaMS-only for every list; any other error restores submission.csv byte for byte.
- Runtime (T4): GLACIER-ft 80-83 predictions/s, model load about 12 s per checkpoint (W1, measured in our arms with
  the same runner); 400 molecules x about 23 candidates x about 1.9 spectra = about 17k predictions -> about 3.5-4 min
  per checkpoint, about 8 min for both; DreaMS 1-3 min. The cell adds about 10-12 min to the hidden-test rerun
  and under 2 min to the commit run (12 smoke lists); the commit run of the swap base takes about 50 min.
- Offline smoke (`python scripts/make_hjrrf.py smoke --arm dreams-glft`, also `tests/test_make_hjrrf.py`): W1's
  cell and ours executed from the built notebook in a fresh namespace, DreaMS and GLACIER-ft stubbed with W1's real
  signature (inspect.bind) and pins checked; commit path applied (exercise); rerun applied, quantile lock on 18 of
  35 eligible lists, GLACIER-ft on 23 lists (rank 1 changes only there, as the arithmetic says); GLACIER-ft raising
  in the rerun gives exactly the DreaMS-only file; no e160 export / session guard / DreaMS error -> kept, file
  byte-identical; GLACIER-ft raising in the commit run -> raises, file kept.
- CPU test (run D of `w2-hjcell-cpu` v4): the same settings with W1's real scorer on the fork's 12 smoke lists,
  commit path, CPU; see 4.1 when it has run.
- Push (only after the bank passes primary 4; GPU lease protocol, slot wait, private):
  `python scripts/make_hjrrf.py push --arm dreams-glft --wait --fetch --poll-s 300`. The fetch check validates
  submission.csv (400 rows, ids = sample, 1-25 SMILES, no NaN), the permutation of `submission_pre_hj.csv`, and
  prints `hj_audit` (mode, eligible, rank-1 changes, cover dreams / glft, mlock, ext status).

### 4.5 12-09 stack arms (built and smoke-tested, NOT pushed; main pushes after the 12-08 readouts)

Builder `scripts/make_hjrrf.py` (`base_notebook()`: the base by name, our cell right after the swap cell, or after
W10's dedup cell when the fix bundle is in; the proof cell must be the last cell and follow it, else the build fails).

| arm (`--arm`) | slug | base | cell order (tail) | our cell | mounts added |
|---|---|---|---|---|---|
| swapb-dreams | `casmi26-0527-swapb-dreams` | `make_swap.build('swap-b')`, checked cell for cell against the pushed `casmi26-0527-swap-b` notebook | c2-swap, w2-hjrrf, proof (42 cells) | DreaMS W 0.5, mlock q 0.5 | the four hukumjailer kernels (as swap-dreams) |
| swapb-fix-dreams | `casmi26-0527-swapb-fix-dreams` | `make_fix.apply_fixes(swap-b, (1, 2, 3, 4))` = W10's swap_fix_1234 | c2-swap, w10-dedup, w2-hjrrf, proof (44) | the same | the same |
| swapb-fix-dreams-glft (only if primary 4 wins the tiebreak, 5.1) | `casmi26-0527-swapb-fix-dreams-glft` | the same | c2-swap, w10-dedup, w1-glft-scorer, w2-hjrrf, proof (45) | primary 4 (DreaMS 0.5 + GLACIER-ft 0.5, mlock q 0.5) | DreaMS fold 0 / 1 + the two GLACIER-ft kernels |

Checks done:
- Our DreaMS cell equals the one in W12's `casmi26-0527-swap-dreams` except the header comment and the git line
  (4 diff lines); the glft variant's cell equals `casmi26-0527-swap-dreams-glft`'s except the git line.
- swapb-fix-dreams differs from W12's `casmi26-0527-swap-fix-dreams` in exactly one cell, the swap cell (arm b6
  instead of a); the dedup cell is identical; its swap cell is identical to swap-b's.
- Order: the cell runs after the swap cell (and after W10's dedup cell, which rewrites submission.csv in place);
  the proof cell after it only reads submission.csv. So the cell's eligible set, its fork margins and the q 0.5
  threshold are computed on the final lists, the swapped ones included (hj_cell `_hj_apply` reads submission.csv
  at its own run time; `_hj_fork_margin` is z(rank 1) - z(rank 2) on that order). On bank v1 that moves the
  threshold from 0.539 (fork lists) to 0.631 (swap-b lists), since a swapped list's new leader carries a unanimous
  scorer margin: 16 of swap-b's 22 swapped lists are then locked (swap kept), 13 other lists flip lock state, and 2
  unswapped lists end differently from DreaMS-only (section 5.2).
- Push bodies dry-built (no network): private, GPU T4, internet off, the fork's sources + the mounts above.
- Smoke (`python scripts/make_hjrrf.py smoke --arm ARM`; `tests/test_make_hjrrf.py`): DreaMS-only arms: commit path
  applied (exercise, 40 lists); rerun applied, 35 eligible, lock on 18, rank 1 changes free 35 / mlock 17 (the stub
  sends the base leader last, so rank 1 moves on every list of 4 or more); no e160 export / session guard / DreaMS
  error -> kept, file byte-identical. The glft variant passes the same smoke as 4.4.
- Runtime: the swap-b and fix cells as in their pushed arms; our cell as in swap-dreams (DreaMS 1-3 min), plus about
  8 min of GLACIER-ft for the glft variant.

Commands (main pushes; GPU lease, slot wait, 300 s polling):

    python scripts/make_hjrrf.py notebook --arm swapb-dreams          # rebuild + base check
    python scripts/make_hjrrf.py smoke --arm swapb-dreams
    python scripts/make_hjrrf.py push --arm swapb-dreams --wait --fetch --poll-s 300
    python scripts/kaggle_submit.py --kernel casmi26-0527-swapb-dreams --version 1 --config swapb_dreams_w05_mlock50 \
        --local-score 0.6460 --message "swap-b + DreaMS W0.5 mlock q0.5"
    python scripts/make_hjrrf.py push --arm swapb-fix-dreams --wait --fetch --poll-s 300
    python scripts/kaggle_submit.py --kernel casmi26-0527-swapb-fix-dreams --version 1 \
        --config swapb_fix1234_dreams_w05_mlock50 --local-score n/a --message "swap-b + fix 1-4 + DreaMS W0.5 mlock q0.5"
    # only if primary 4 wins the tiebreak (5.1):
    python scripts/make_hjrrf.py push --arm swapb-fix-dreams-glft --wait --fetch --poll-s 300
    python scripts/kaggle_submit.py --kernel casmi26-0527-swapb-fix-dreams-glft --version 1 \
        --config swapb_fix1234_dreams_glft_w05_mlock50 --local-score n/a --message "swap-b + fix 1-4 + DreaMS + GLACIER-ft"

(--local-score = bank v1 MRR@25 of the stack, 0.6460 vs the fork's 0.6028; the fix bundle cannot be replayed on the
bank, hence n/a.)

### 4.6 SWAP-LAST, LIB-TAIL and the low-dose final 2 (docs/FABLE_NEXT_1207.md levers 2, 3, 4d; built and smoke-tested, NOT pushed)

SWAP-LAST = swap arm a (the casmi26-0527-swap cell, unchanged, so `_C2_E160_STATE` and our quantile are as in
swap-dreams), then our cell, then the swap-b cell (`make_swap.swap_cell_source('b6')`: arm a re-run cap 15 + arm b
6-of-6 cap 10, byte-identical to the cell pushed in casmi26-0527-swap-b, id `w2-swapb-last`) as the last
list-changing cell, then the proof cell. The second swap cell reads submission.csv after our cell and the same
e160 export; it only overwrites the first pass's `submission_pre_c2probe.csv` backup (read by no later cell) and
writes its own `c2ab_real_audit.json`; its 8.80 h / 8.90 h guards are kept. Bases are rebuilt and checked cell
for cell against the pushed casmi26-0527-swap / casmi26-0527-swap-fix notebooks.

| arm (`--arm`) | slug | base | our cell | cells (tail) |
|---|---|---|---|---|
| dreams-swapb-last | `casmi26-0527-dreams-swapb-last` | swap | DreaMS W 0.5, mlock q 0.5, LIB-TAIL | c2-swap, w2-hjrrf, w2-swapb-last, proof (43) |
| fix-dreams-swapb-last | `casmi26-0527-fix-dreams-swapb-last` | swap-fix (W10 swap_fix_1234) | the same | c2-swap, w10-dedup, w2-hjrrf, w2-swapb-last, proof (45) |
| dreams-swapb-last-lo (final 2) | `casmi26-0527-dreams-swapb-last-lo` | swap | DreaMS W 0.25, union lock, LIB-TAIL | as dreams-swapb-last |
| fix-dreams-swapb-last-lo (final 2) | `casmi26-0527-fix-dreams-swapb-last-lo` | swap-fix | the same | as fix-dreams-swapb-last |
| dreams-glft-swapb-last (only if primary 4 passes and wins) | `casmi26-0527-dreams-glft-swapb-last` | swap | primary 4 + LIB-TAIL | c2-swap, w1-glft-scorer, w2-hjrrf, w2-swapb-last, proof (44) |
| fix-dreams-glft-swapb-last (same condition) | `casmi26-0527-fix-dreams-glft-swapb-last` | swap-fix | primary 4 + LIB-TAIL | (46) |
| fix-dreams-glft-swapb-last-lo (same condition) | `casmi26-0527-fix-dreams-glft-swapb-last-lo` | swap-fix | DreaMS 0.25 + GLACIER-ft 0.25, union lock, LIB-TAIL | (46) |

Mounts: the DreaMS-only arms the four hukumjailer kernels (as swap-dreams); the glft arms DreaMS fold 0 / 1 + the
two GLACIER-ft kernels. Push bodies dry-built: private, GPU T4, internet off. Smoke (`smoke --arm ARM`,
`tests/test_make_hjrrf.py`): the post cell sits between ours and the proof cell and equals the swap-b cell (not
run: sanpier's code); our cell's commit, rerun and fail-closed paths pass; LIB-TAIL reorders the 5 library lists
with rank 1 kept; the union lock adds 5 lists in the '-lo' smoke. Per fable, SWAP-LAST replaces swapb-dreams in
the 12-09 plan (do not spend a slot on both orders).

Commands (main pushes; GPU lease, slot wait, 300 s polling):

    python scripts/make_hjrrf.py notebook --arm dreams-swapb-last && python scripts/make_hjrrf.py smoke --arm dreams-swapb-last
    python scripts/make_hjrrf.py push --arm dreams-swapb-last --wait --fetch --poll-s 300
    python scripts/kaggle_submit.py --kernel casmi26-0527-dreams-swapb-last --version 1 \
        --config swap_dreams_w05_mlock50_libtail_swapblast --local-score 0.6567 --message "swap a, DreaMS W0.5 mlock q0.5 + LIB-TAIL, swap-b last"
    python scripts/make_hjrrf.py push --arm fix-dreams-swapb-last --wait --fetch --poll-s 300
    python scripts/kaggle_submit.py --kernel casmi26-0527-fix-dreams-swapb-last --version 1 \
        --config swap_fix_1234_dreams_w05_mlock50_libtail_swapblast --local-score n/a --message "swap a + fix 1-4, DreaMS + LIB-TAIL, swap-b last"
    python scripts/make_hjrrf.py push --arm fix-dreams-swapb-last-lo --wait --fetch --poll-s 300   # or dreams-swapb-last-lo
    python scripts/kaggle_submit.py --kernel casmi26-0527-fix-dreams-swapb-last-lo --version 1 \
        --config swap_fix_1234_dreams_w025_union_libtail_swapblast --local-score n/a --message "final 2: low dose, union lock"
    # dreams-swapb-last-lo: --config swap_dreams_w025_union_libtail_swapblast --local-score 0.6410
    # if primary 4 passes and wins: --arm dreams-glft-swapb-last / fix-dreams-glft-swapb-last / fix-dreams-glft-swapb-last-lo,
    #   configs swap[_fix_1234]_dreams_glft_w05_mlock50_libtail_swapblast and swap_fix_1234_dreams_glft_w025_union_libtail_swapblast

(--local-score = bank v1 MRR@25 of the stack, fork 0.6028; fix arms cannot be replayed on the bank.)

## 5. Bank v1 verdict (12-07, `casmi26-0527-bank-v1`, 400 molecules, 347 eligible lists; npq n 100, np 15)

Scores: `w2-hjbank-cpu` v1 (CPU, 15 min): 9,846 SMILES, dg0 / dg1 / fw0 / fw1 on all 400 lists, no error
(`dist/kaggle/output/w2-hjbank-cpu_v1`). Verdict: `python scripts/eval_bank_hj.py dist/kaggle/output/casmi26-0527-bank-v1_v1
dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --ext gf0=data/processed/glft/glbank_gl_ft0.parquet --ext
gf1=data/processed/glft/glbank_gl_ft.parquet --ext glst=data/processed/glft/glbank_gl_stock.parquet --md OUT.md`.
Rules, all fixed before the numbers: the gain rule (section 0), the harm filter (12-07 21:30: the bank flatters
v10 / v9, so the fork's order is inflated) and the redundant-vote control (12-07: W5 found any extra RRF vote gains
here; stock GLACIER as an extra vote vs the fork: W 0.5 +0.023, W 0.5 mlock +0.025, W 1 mlock +0.031); the control
is the deciding one: arm minus the same arm with stock GLACIER (W1's `glbank_gl_stock`, 326 lists active) in
DreaMS's place, paired, pass = diff >= +0.005, CI lower > 0, npq CI lower >= -0.010.

| arm | vs fork (90% CI), rank 1 +/- | npq vs fork | vs stock-GL control (90% CI) | npq vs control | control rule |
|---|---|---|---|---|---|
| hj_free (the recipe) | -0.0373 [-0.0609, -0.0126], +29 / -57 | -0.0384 | | | (fails every rule) |
| DreaMS W 0.5 free | +0.0372 [+0.0235, +0.0508], +27 / -7 | +0.0374 [+0.0063, +0.0716] | +0.0138 [+0.0015, +0.0263] | +0.0122 [-0.0149, +0.0421] | no (npq) |
| DreaMS W 1, mlock q 0.5 | +0.0322 [+0.0172, +0.0471], +25 / -10 | +0.0394 | +0.0012 [-0.0145, +0.0165] | -0.0017 | no |
| **DreaMS W 0.5, mlock q 0.5** | **+0.0419 [+0.0304, +0.0536], +24 / -1** | +0.0474 [+0.0211, +0.0767] | **+0.0174 [+0.0074, +0.0275]** | +0.0222 [+0.0005, +0.0464] | **YES** |
| same, after the bank's NLC + swap lists | +0.0399 [+0.0279, +0.0522], +24 / -2 | +0.0549 | | | |

Where DreaMS's changes land (DreaMS W 0.5 mlock vs fork, by whether v10 and v9 rank the fork's rank 1 first): both
agree (n 169) -0.0030 [-0.0089, 0.0000], 2 rank-1 changes (+0 / -1); one agrees (n 45) +0.0371, +2 / -0; neither
(n 186) +0.0839 [+0.0628, +0.1069], +22 / -0. The free W 0.5 arm loses 5 where both agree, which the lock prevents;
the recipe loses -0.132 there.

OOF-pool control, the same comparison (scratchpad `code/eval_pool4.py`; stock GL = gl_pre_sim, same coverage as
GLACIER-ft): B3 (contains stock GL like the fork) DreaMS W 0.5 mlock minus stock-GL W 0.5 mlock +0.018 [+0.010,
+0.026], NP +0.011 [+0.001, +0.022]; DreaMS W 0.5 free +0.017 [+0.008, +0.026]; primary 4 minus DreaMS + stock GL
(mlock) +0.011 [+0.005, +0.016], NP +0.013 [+0.006, +0.021] (free +0.015). B1: DreaMS W 0.5 mlock +0.013 [+0.005,
+0.022]; primary 4 +0.003 [-0.001, +0.008].

runtime.swap_end_h on bank v1 = 4.949 h (bank_stage_times.json; plus about 1 min of start-up): 3.65 h before the
cell's 8.6 h guard; the dreams-glft cell needs about 12 min.

Primary 4 (DreaMS + GLACIER-ft): FAIL on the deciding control rule, CI lower -0.0011 (section 5.1).

### 5.1 Primary 4 verdict (12-08 01:25 UTC): FAIL on the deciding control rule (narrowly)

Inputs: W1's `glbank_gl_ft0` / `glbank_gl_ft` (GPU job casmi26-glft-bank v1, 01:21 UTC; 9,475 keys, 379 of 400
lists, the 21 missing lists negative-only; GLACIER-ft active on 327 of 347 eligible lists) and `glbank_gl_stock`
(326 active). Outputs: scratchpad `w2hj/bank_hj_final.{json,md}` and `w2hj/bank_stack_hj_glft.{json,md}`.

| comparison (W 0.5 per family, mlock q 0.5, paired 90% CI) | diff | CI | rank 1 +/- | npq diff | npq CI |
|---|---|---|---|---|---|
| **primary 4 minus DreaMS + stock GL (deciding rule)** | +0.0051 | **[-0.0011, +0.0116]** | +5 / -3 | +0.0099 | [+0.0016, +0.0207] |
| primary 4 free minus DreaMS + stock GL free | +0.0051 | [-0.0034, +0.0141] | | +0.0099 | [-0.0067, +0.0282] |
| primary 4 minus DreaMS-only (fable lever-1 rule) | +0.0073 | [-0.0011, +0.0157] | +7 / -7 | +0.0097 | [-0.0074, +0.0270] |
| primary 4 vs fork | +0.0492 | [+0.0354, +0.0630] | +29 / -6 | +0.0571 | [+0.0326, +0.0842] |
| DreaMS-only vs fork (for reference) | +0.0419 | [+0.0304, +0.0536] | +24 / -1 | +0.0474 | [+0.0211, +0.0767] |

- Deciding rule (12-07: diff >= +0.005, CI lower > 0, npq CI lower >= -0.010): diff and npq pass, CI lower
  -0.0011 does not: **FAIL** (`notes.decision_ctl.board` false). The free variant fails the same way.
- Tiebreak: npq MRR +0.0097 above DreaMS-only (>= -0.005: ok), but winning needs a pass: **not won**.
- Fable's lever-1 harm filter (docs/FABLE_NEXT_1207.md 1, also fixed before the numbers) would pass: +0.0073 >=
  -0.002 with CI lower -0.0011 >= -0.008, npq +0.0097 with CI lower -0.0074 >= -0.012, minus control +0.0051 >= 0.
  Reported as information; the coordinator named the control rule as deciding. No threshold or arm changed.
- Where it differs from DreaMS-only: v109_none +0.026 [+0.012, +0.040] (+6 / -2), v109_one -0.043 [-0.085,
  -0.007] (+0 / -4), v109_both 0.000.
- Stack kill checks on the primary-4 lists (reference: swap a15 + primary 4): SWAP-LAST (swap-b cell last)
  +0.0067 [+0.0013, +0.0129], rank 1 +6 / -1, npq +0.0167, but npq rank 1 +4 / -1: it loses one npq rank-1 truth,
  so fable's pre-registered SWAP-LAST check **KILLS** it on the primary-4 lists (b6 alone: +0.0033, npq +2 / -1,
  killed too). LIB-TAIL with primary 4's families +0.0031 [+0.0013, +0.0051] vs +0.0022 DreaMS-only: **passes**
  (not below by more than 0.002). Full table: `notes.variants_glft`.
- Consequence: the glft arms (dreams-glft, *-glft-swapb-last*) stay built and unpushed; the 12-09 SWAP-LAST arms
  are the DreaMS-only ones (`casmi26-0527-dreams-swapb-last`, `casmi26-0527-fix-dreams-swapb-last`).

Commands (re-run as is; CPU only, local, a few minutes each; no kernel):

    python scripts/eval_bank_hj.py dist/kaggle/output/casmi26-0527-bank-v1_v1 \
        dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --bank v1 \
        --ext gf0=data/processed/glft/glbank_gl_ft0.parquet --ext gf1=data/processed/glft/glbank_gl_ft.parquet \
        --ext glst=data/processed/glft/glbank_gl_stock.parquet --out OUT_P4.json --md OUT_P4.md
    python scripts/eval_stack_hj.py dist/kaggle/output/casmi26-0527-bank-v1_v1 \
        dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --bank v1 \
        --ext gf0=data/processed/glft/glbank_gl_ft0.parquet --ext gf1=data/processed/glft/glbank_gl_ft.parquet \
        --ext glst=data/processed/glft/glbank_gl_stock.parquet --out OUT_STACK.json --md OUT_STACK.md

What decides (all fixed before the numbers):
- Control rule (deciding, 12-07): `notes.decision_ctl["hj_dreams_glft_w05_mlock50"]` = primary 4 minus DreaMS +
  stock GL (`ctl_dreams_glst_w05_mlock50`), paired: pass = diff >= +0.005, CI lower > 0, npq CI lower >= -0.010.
  Also report the free variant (`hj_dreams_glft_w05` vs `ctl_dreams_glst_w05`) and the vs-fork rows
  (`notes.decision`, `notes.decision_harm`).
- Tiebreak: primary 4 beats DreaMS-only only if it passes the control rule above AND
  `notes.tiebreak["hj_dreams_glft_w05_mlock50"]["vs"]["hj_dreams_w05_mlock50"]["npq_ok"]` (its npq MRR minus
  DreaMS-only's >= -0.005). Note: that entry's own `beats_dreams_only` pairs npq_ok with the older gain rule
  (`passes_rule`) and `beats_dreams_only_harm` with the harm filter; the control rule is the deciding one.
- Fable's lever-1 harm filter (docs/FABLE_NEXT_1207.md 1): primary 4 minus DreaMS-only (same lock) delta >= -0.002
  with CI lower >= -0.008, npq >= -0.005 with CI lower >= -0.012, primary 4 minus control >= 0 (point); KILL if
  the CI upper bound is below 0 or npq <= -0.010.
- Stack checks on the primary-4 lists (`OUT_STACK.json` `notes.variants_glft`): SWAP-LAST killed if the post pass
  loses any rank-1 truth in npq or its delta drops below 0; LIB-TAIL killed if the primary-4 tail is below the
  DreaMS-only tail (5.3) by more than 0.002.
- If primary 4 passes and wins: push the glft arms of 4.4 / 4.5 / 4.6 (`dreams-glft`, `dreams-glft-swapb-last`,
  `fix-dreams-glft-swapb-last`, `fix-dreams-glft-swapb-last-lo`), all built and smoke-tested; else the DreaMS-only
  ones.

### 5.2 The stack on bank v1: swap then DreaMS (W 0.5, mlock q 0.5)

`python scripts/eval_stack_hj.py dist/kaggle/output/casmi26-0527-bank-v1_v1
dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --bank v1 --md OUT.md` (`tests/test_eval_stack_hj.py`).
The swap is our static reimplementation (`eval_arbiter_bank.sanpier_arm`, caps scaled per 400 lists); it matches
the bank kernel's own uncapped picks exactly (arm a 12 / 12, arm b 49 / 49, same order), and swap_ab reproduces
eval_bank_all's swap_ab (+0.0124, +9 / -0). DreaMS runs on the post-swap lists, threshold included. W10's fix
bundle changes the fork's earlier cells and cannot be replayed on the bank.

| arm | vs fork (90% CI) | npq vs fork | rank 1 +/- |
|---|---|---|---|
| DreaMS alone (= swap-dreams without the swap) | +0.0419 [+0.0304, +0.0536] | +0.0474 [+0.0211, +0.0767] | +24 / -1 |
| swap_a15 (casmi26-0527-swap) | +0.0025 [-0.0008, +0.0067] | +0.0120 | +2 / -0 |
| swap_a15 + DreaMS (casmi26-0527-swap-dreams) | +0.0419 [+0.0305, +0.0539] | +0.0549 [+0.0270, +0.0863] | +24 / -1 |
| swap_ab (a 15 + b 15) | +0.0124 [+0.0051, +0.0209] | +0.0230 | +9 / -0 |
| swap_ab + DreaMS | +0.0430 [+0.0306, +0.0563] | +0.0577 [+0.0285, +0.0904] | +26 / -2 |
| swap_b6 (casmi26-0527-swap-b) | +0.0094 [+0.0032, +0.0168] | +0.0233 | +7 / -0 |
| **swap_b6 + DreaMS (casmi26-0527-swapb-dreams)** | **+0.0432 [+0.0309, +0.0563]** | +0.0583 [+0.0291, +0.0910] | +26 / -2 |

Paired: swap_ab + DreaMS minus swap_ab +0.0306 [+0.0204, +0.0415] (npq +0.0347 [+0.0114, +0.0605]); swap_b6 +
DreaMS minus swap_b6 +0.0338 [+0.0230, +0.0452] (npq +0.0349 [+0.0118, +0.0608]; v109_none +0.066, v109_both
-0.0030, one lost rank 1). Against DreaMS alone the swap adds +0.0011 [-0.0062, +0.0088] (ab) / +0.0013 [-0.0054,
+0.0085] (b6); against the pushed swap-dreams, swapb-dreams is +0.0013 [-0.0042, +0.0071] (npq +0.0033 [-0.0100,
+0.0200]). Sub-additive: swap_b6 +0.0094 and DreaMS +0.0419 sum to +0.0513, the stack gives +0.0432.

Overlap (same lists):

| base | swapped lists | DreaMS alone also re-leads (same new leader) | locked after the swap | after DreaMS: swap kept / back to fork leader / other | rank-1 truths on the swapped lists: fork, swap, DreaMS alone, stack |
|---|---|---|---|---|---|
| swap_a15 | 12 | 6 (1) | 6 | 11 / 0 / 1 | 0, 2, 2, 2 |
| swap_ab | 27 | 17 (6) | 21 | 26 / 0 / 1 | 0, 9, 8, 9 |
| swap_b6 | 22 | 13 (5) | 16 | 21 / 0 / 1 | 0, 7, 6, 7 |

Reading: on the bank, DreaMS and arm b fix largely the same lists: DreaMS alone already finds 6 of swap-b's 7 rank-1
gains, so the stack adds about one rank-1 truth. DreaMS never undoes a swap (0 reverted); the swapped lists mostly
lock because their new leader has a unanimous margin. The stack is safe (no list where the swap helped is lost) but
on this bank it is not separable from swap-dreams; any difference on the board will come from the lists the bank
does not resemble.

### 5.3 SWAP-LAST, LIB-TAIL and the union lock on bank v1 (verified with `scripts/eval_stack_hj.py`)

Same command as 5.2 plus `--ext glst=data/processed/glft/glbank_gl_stock.parquet` (the LIB-TAIL control);
`notes.variants`. Reference = swap a15 + DreaMS W 0.5 mlock q 0.5 (= casmi26-0527-swap-dreams); paired, 90% CI.
Every number of docs/FABLE_NEXT_1207.md sections 2 and 3 reproduces.

| arm | vs swap-dreams | rank 1 +/- | npq | vs fork (rank 1) | post-pass fires (revert / re-swap / new) |
|---|---|---|---|---|---|
| built order: swap-b, then DreaMS (swapb-dreams) | +0.0013 [-0.0042, +0.0071] | +3 / -2 | +0.0033 [-0.0100, +0.0200] | +0.0432 (+26 / -2) | |
| SWAP-LAST, b6 alone (cap 10) | +0.0064 [+0.0008, +0.0130] | +4 / -0 | +0.0163 [+0.0000, +0.0333] | +0.0483 (+28 / -1) | 10 (1 / 0 / 9) |
| SWAP-LAST, swap-b cell (a re-run + b6 cap 10) | +0.0097 [+0.0031, +0.0175] | +6 / -0 | +0.0297 [+0.0067, +0.0543] | +0.0517 (+30 / -1) | 12 (1 / 2 / 9) |
| same, b6 cap 15 (dose check) | +0.0093 [+0.0021, +0.0174] | +7 / -1 | +0.0230 [-0.0017, +0.0497] | +0.0512 (+31 / -2) | 17 |
| LIB-TAIL alone (53 library lists) | +0.0022 [+0.0007, +0.0040] | 0 / 0 | +0.0023 [-0.0003, +0.0053] | +0.0442 | |
| LIB-TAIL control (stock GL in the tail) | +0.0008 [-0.0006, +0.0024] | 0 / 0 | +0.0008 | +0.0428 | |
| **dreams-swapb-last** (swap-b cell last + LIB-TAIL) | **+0.0119 [+0.0050, +0.0200]** | **+6 / -0** | +0.0320 [+0.0093, +0.0573] | +0.0539 (+30 / -1) | 12 (1 / 2 / 9) |
| W 0.5 union lock (no post pass) | +0.0013 [+0.0000, +0.0037] | +1 / -0 | +0.0050 [+0.0000, +0.0150] | +0.0432 (+24 / -0) | |
| W 0.25 union lock | -0.0131 [-0.0198, -0.0067] | +1 / -7 | -0.0122 [-0.0298, +0.0033] | +0.0288 (+17 / -0) | |
| **dreams-swapb-last-lo** (W 0.25 union + LIB-TAIL + swap-b cell last) | -0.0038 [-0.0113, +0.0041] | +4 / -5 | +0.0013 [-0.0185, +0.0218] | +0.0382 (+22 / -0) | 10 (0 / 0 / 10) |

- Union lock on the fork's own lists vs the fork (fable 4a: W 0.5 +0.0407, +22 / -0; W 0.25 +0.026, +15 / -0):
  ours W 0.5 +0.0432 [+0.0320, +0.0546], +24 / -0, 210 of 347 locked; W 0.25 +0.0272 [+0.0186, +0.0364], +16 / -0.
- SWAP-LAST: the post pass spends its cap on lists DreaMS left alone (9 of 12) and never loses a rank-1 truth at
  cap 10; at cap 15 the first loss appears, so cap 10 stays. Every post fire on the bank lies in v109_none.
- The W 0.5 union lock removes swap-dreams' only rank-1 loss (+0.0013, +1 / -0); it could ride on final 1 too.
- The low-dose stack keeps 0 rank-1 losses against the fork (+22 / -0) but sits -0.0038 below swap-dreams on the
  bank: the hedge costs about a third of DreaMS's bank gain, recovered in part by SWAP-LAST.
- Not replayed: W10's fix bundle; the primary-4 versions (`variants_glft` appears once W1's gf0 / gf1 files are
  passed with --ext).
