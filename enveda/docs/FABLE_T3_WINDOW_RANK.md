# T3: ranking inside the VA window, 2026-12-07

Author: research lead (Fable). Scripts: `scripts/class3_probes/t3_*.py`, outputs in
`scripts/class3_probes/_out/t3_*`. Marking: **[M]** measured today, **[F]** fact with source,
**[I]** inference. Nothing was pushed, published or submitted.

## 0. Verdict

| candidate | result | verdict against +0.02 top-1 on C3h |
|---|---|---|
| A. Seed-differential site localisation | joint 0.2800 -> 0.2809 (+0.0009, CI -0.001 to +0.003) [M]. No positional signal: 0.454 vs 0.436 at random among sibling rows [M] | **KILL** |
| A'. Seed-level spectral similarity (by-product of A) | +0.003 alone, +0.005 with all T3 features (CI +0.001 to +0.009) [M] | below the bar; do not build |
| B. Fine-tuned GLACIER on the top 10 | not measured (GPU). Needs pairwise accuracy of about 0.85 truth-vs-sibling to reach +0.02 (simulation [M]); the author reports 0.841 on easier same-formula sets [F] | **GO for one GPU session** (about 30 min), kill rule in 3.5. Expected +0.005 to +0.015 [I] |

Headroom [M]: the truth is at rank 1 for 910 molecules, in the top 5 for 1,088 and in the top 10 for
1,144 of 3,250. A perfect re-ranker of the top 5 gains +0.055, of the top 10 +0.072. The bar of +0.02 is
65 net molecules.

## 1. Setup shared by A and B

- World C3h, window [-4,8] ppm, cross-fitted joint score from `data/processed/va_score/oof_scores.parquet`.
- Probe set: the 1,144 molecules whose truth is among the top 10 rows (10,804 rows, `t3_prep.py`).
  Molecules outside it cannot change, so top-1 is always reported over all 3,250.
- Fusion: conditional logit on [joint score, new features] over the top-k rows, cross-fitted over the
  folds of `fit_va_score.py` (`t3_eval.py`, `fit_va_score.fit_clogit`). Paired bootstrap for the CI.

## 2. Candidate A: seed-differential site localisation (KILLED)

### 2.1 What was built

1. Anchors (`t3_prep.py`). The tier stores one seed per row and that seed may be masked in C3h, so
   anchors are found afresh: every library structure with spectra, not masked for the molecule (truth
   group and Tanimoto >= 0.75 neighbours), whose mass is a row mass minus a rule delta and whose Morgan
   Tanimoto to a top-10 row is >= 0.4. Each matching rule is run on it with atom tracking
   (`react_atom_idx`, `old_mapno`); products are matched to rows by ik14. This gives (row, anchor, rule,
   site atoms, removed atoms).
2. Fragments (`t3_site.py`). Bond disconnection of the anchor: bridges and ring-bond pairs as cut units,
   one or two units, atom bit masks, H shifts -3 to +3, carrier by adduct class.
3. Evidence. Anchor peaks (all library spectra of one adduct class merged) are annotated with fragments
   at max(5 mDa, 10 ppm), then looked up in the query unshifted and shifted by the edit delta. A fragment
   that holds the whole site should be shifted, one without it unshifted. Features per row: shifted and
   unshifted agreement and contradiction (`a_sh`, `b_sh`, `a_un`, `b_un`), `site` = their contrast,
   `site_rel` = contrast against sibling rows of the same anchor and rule, and seed-level terms
   (`qx` = share of query intensity explained by the anchor, `mx` = share of anchor intensity found).

### 2.2 Numbers [M]

| scorer (cross-fitted) | top-1, k = 5 | top-1, k = 10 | gained / lost (k = 10) |
|---|---|---|---|
| joint alone | 0.2800 | 0.2800 | - |
| joint + w x site | 0.2809 (+0.0009, CI -0.0012 to +0.0031) | 0.2809 | 8 / 5 |
| joint + site relative to siblings | 0.2797 | 0.2797 | 1 / 2 |
| joint + has-anchor flag | 0.2797 | 0.2797 | 3 / 4 |
| joint + seed similarity (has, qx, mx) | 0.2834 (+0.0034) | 0.2831 | 25 / 15 |
| joint + all T3 features | 0.2843 (+0.0043) | 0.2849 (+0.0049, CI +0.0009 to +0.0089) | 31 / 15 |

- Usable library spectrum: 48% of top-10 rows have at least one anchor with a spectrum in a matching
  adduct class; 72% of truth rows, 74% of rank-1 rows; 89% of molecules have at least one such row.
  91% of found anchors (6,991 of 7,676) have a usable spectrum.
- Pure position test: groups of sibling rows from one anchor, one rule, one adduct class that contain
  the truth: 224 groups. Site score picks the truth in 0.454, random order gives 0.436.
- Runtime: anchor search 0.8 CPU-s per molecule (372 mass candidates, 34 after Tanimoto), fragments and
  scoring 0.03 CPU-s per molecule. About 6 CPU-minutes for a 400-molecule test.

### 2.3 Why it fails

- Only 224 of 1,144 molecules have a positional sibling of the truth from the same anchor in the top 10.
  The competitors of the truth are mostly products of OTHER seeds and rules, not other sites of one seed.
- Of the 178 molecules with the truth at rank 2 to 5, both the truth and the wrong rank 1 have an anchor
  in 90, and they share one in 23. The site signal can only act on those 23.
- Where it can act, MS/MS at this resolution of fragment annotation does not localise the site (0.454 vs
  0.436). In C3h the near seeds (Tanimoto >= 0.75) are masked, so the remaining anchors are far ones
  (glycosylations, edits of small molecules) whose main fragments do not contain the site.
- Not run after the first numbers, on the coordinator's instruction: robustness variants and C3e.

Decision: do not build `casmi.shiftloc`. Section 4.3 of `FABLE_CLASS3_IDEAS.md` (window top-1 0.25 -> 0.40
from T3) is not supported for library anchors.

## 3. Candidate B: fine-tuned GLACIER on the top-10 rows (spec for one Kaggle GPU session)

### 3.1 What decides the test: leakage

The checkpoint was fine-tuned on every non-NIST positive train spectrum with `fold_identity != 1`
(`train_timstof_glacier.py`, lines 156 to 200) [F]. Our C3h truths are train structures, so about four
fifths of them were seen by the model with their real spectrum, while their window siblings are novel
structures it never saw. On those molecules the test measures memorisation.

- The fine-tuned arm is judged ONLY on truths with `fold_identity == 1` (expected about 230 of the
  1,144 probe molecules [I]). The other folds are reported as a memorisation gauge, never as the result.
- The stock GLACIER and ICEBERG were trained on MassSpecGym, which holds many NP-OTHER truths (MoNA,
  GNPS, MassBank). Their clean subset is NP-TIMS (189 probe molecules, enveda-np-examples) [I].
- The hidden test has no such leak, so the leak-free subsets are the right estimate.

### 3.2 Inputs (built, ready to upload as one private dataset, e.g. `casmi-t3-gl-in`)

`scripts/class3_probes/_out/t3_gl/` (from `t3_gl_input.py`) [M]:

| file | content |
|---|---|
| `gl_in.json` (22.6 MB) | runner input, 1,144 items: `{"mid", "cands": top-10 SMILES by joint score, "spectra": [{"mz", "it", "prec", "adduct", "mode", "instrument", "ce_ev", "ce_orig", "ce_units"}]}`, all query spectra, raw fields |
| `gl_in_h1n1.json` (15.6 MB) | same with the fork's GLACIER input policy (cell 36 `_fw_gl_items_h1n1`): real [M+H]+ spectra only when present, else [M+NH4]+ / [M-H2O+H]+ proxies re-labelled [M+H]+ |
| `rows.parquet` | molecule_id, rank, ik14, smiles, score, is_truth, set, fold, truth_ik14 |

Coverage: 963 of 1,144 molecules have a positive [M+H]+ or [M+Na]+ spectrum (945 under H1N1); 1.9 covered
spectra per molecule; at most 20,671 predictions per arm. Heavy atoms: median 21, p90 33, max 72
(0.4% above the 60 used in the fine-tune, none above the runner limit of 100).

### 3.3 Kernel

Private notebook, GPU T4, internet off. Do not publish.

Sources:
- datasets `ahmedberatozer/casmi26-glacier` (gl_runner.py, gl_fuse.py, ckpt/glacier.pt),
  `ahmedberatozer/casmi26-iceberg` (fuse.py, ice_runner.py, wheels), `metric/rdkit-2026-3-3-wheel`,
  `dmitriigluzdov/casmi26-identity-disjoint-validation-folds` (structures.parquet: inchikey14,
  fold_identity), and the private input dataset of 3.2;
- kernel source `hukumjailer/casmi26-timstof-glacier-fold0`
  (output `timstof_glacier_fold1/glacier_timstof_fold1.pt`, 60.5 MB).

Steps (each in try / except, write a `run_summary.json` whatever happens):

1. Locate as cell 36 of the 0.527 fork does: `gl_pkg` = parent of the shortest `rglob('gl_runner.py')`
   path containing "glacier"; `ice_pkg` = parent of the shortest `rglob('fuse.py')` path containing
   "iceberg"; put both on `sys.path`; `import gl_fuse, fuse as ice_fuse`.
   `ckpt = next(Path('/kaggle/input').rglob('glacier_timstof_fold1.pt'))`.
2. Wheel staging: copy the fork's `_v9_stage_ice_pkg(ice_pkg, staging, '/kaggle/input')` verbatim (cell 36,
   decoded lines 154 to 178). It links the wheels that match the image's Python and returns
   `xargs = ()` or `('--any-rdkit',)`. Use `stg` as the ICEBERG package and `stg/wheels` as `wheels`.
3. Fail-closed check of the checkpoint: `torch.load(ckpt, map_location='cpu', weights_only=True)`; its
   `hyper_parameters` (keys not starting with "_") must equal those of `gl_pkg/ckpt/glacier.pt`. If not,
   skip the fine-tuned arms and say so.
4. Runs, one workdir each (run_gl deletes old outputs in its workdir), shared `site='/kaggle/working/ice_site'`,
   `device='cuda'`, `budget_s=1500`:

   ```python
   items   = json.load(open(IN / 'gl_in.json'))
   items_h = json.load(open(IN / 'gl_in_h1n1.json'))
   ice     = ice_fuse.run_ice(stg, items, workdir=W/'ice', device='cuda', budget_s=1500, site=site, extra_args=xargs)
   gl_base = gl_fuse.run_gl(gl_pkg, items, workdir=W/'gl_base', device='cuda', budget_s=1500, site=site,
                            wheels=f'{stg}/wheels', extra_args=xargs)
   gl_ft   = gl_fuse.run_gl(gl_pkg, items, workdir=W/'gl_ft', device='cuda', budget_s=1500, site=site,
                            wheels=f'{stg}/wheels', extra_args=list(xargs) + ['--ckpt', str(ckpt)])
   gl_ft_h = gl_fuse.run_gl(gl_pkg, items_h, workdir=W/'gl_ft_h', ..., extra_args=list(xargs) + ['--ckpt', str(ckpt)])
   ```

   ICEBERG first: it fills the site directory (marker `.ice_site_ok`) that the GLACIER runs reuse.
   `run_gl` builds `python gl_runner.py <pkg> gl_in.json gl_out.json --device cuda --budget S --site DIR
   [--wheels DIR] <extra_args>`; `--ckpt` is argument line 768 of gl_runner.py [F]. Each call returns
   `{mid: {smiles: score or None}}` (score = `gl_ex_mean`: mean entropy similarity over the molecule's
   covered spectra) and never raises.
5. Fold table: join `rows.parquet.truth_ik14` to `structures.parquet.inchikey14`, write
   `truth_folds.parquet` (truth_ik14, fold_identity; missing = not in the table).
6. Outputs in `/kaggle/working`: `ice_out.json`, `gl_base_out.json`, `gl_ft_out.json`,
   `gl_ft_h1n1_out.json`, a copy of each `*_out.json.meta.json` (status, n_scored, pred_per_s),
   `truth_folds.parquet`, `run_summary.json`.
7. In-kernel sanity (print only): per arm, share of covered candidates scored (expect >= 0.95) and the
   mean within-molecule z of the truth (must be > 0).

Budget: 3 GLACIER arms x 20.7k predictions at 88 per s = 4 min each; ICEBERG at 42 per s = 8 min; model
loads 18 to 29 s each (rates from the fork log, T4, `submission_pipeline.log` lines 173 to 199) [F].
About 25 to 30 GPU minutes in all.

### 3.4 Comparison arms: yes, run stock GLACIER and ICEBERG in the same session

- Cost is 12 GPU minutes, and the wheels and site are already set up.
- Fine-tuned minus stock on fold 1 is the cleanest reading of what the fine-tune adds on novel siblings.
- The stock models are what the fork already runs, so if a stock arm passes on NP-TIMS, the va-joint
  kernel can use it with no new asset and no reproducibility question.
- The forum finding that ICEBERG gains vanish outside MassSpecGym gets tested on our own windows.

### 3.5 Fusion and kill test (local, `t3_gl_eval.py`)

```
python scripts/class3_probes/t3_gl_eval.py --folds OUT/truth_folds.parquet \
    --arm gl_ft=OUT/gl_ft_out.json --arm gl_ft_h=OUT/gl_ft_h1n1_out.json \
    --arm gl_base=OUT/gl_base_out.json --arm ice=OUT/ice_out.json
```

- Feature per arm: z of the score inside the molecule's top-k rows (missing = 0) and a covered flag.
  Conditional logit on [joint, z, covered], cross-fitted over our folds, k = 5 and 10.
- Subsets: all; fold 1; other folds; NP-TIMS. The delta of a subset is scaled so that +0.02 is always
  the bar (net gain of 5.7% of the subset's probe molecules); the printed "joint" level is only
  meaningful for "all".
- PASS (ship in va-joint): fine-tuned arm on fold 1 with delta >= +0.02, or delta >= +0.012 with a CI
  lower bound above 0 and NP-TIMS not negative (fold 1 has about 230 probe molecules, so the CI is about
  +-0.012). For a stock arm: the same on NP-TIMS.
- KILL: delta on the leak-free subset < +0.008, or a gain only in the leaked folds.
- Calibration of the bar [M] (synthetic scorer, independent of the joint score): pairwise accuracy 0.71
  gives +0.007, 0.80 gives +0.015, 0.87 gives +0.025, 0.92 gives +0.035 (k = 5 to 10). The author's
  pairwise accuracy on same-formula NP isomer sets is 0.841 (stock 0.819) [F]; one-edit siblings are
  harder and the score is correlated with our encoder, hence the estimate of +0.005 to +0.015 [I].

### 3.6 Rows per second and k at test time

- Cost per row: one prediction per distinct (adduct, instrument token, CE bucket) of the molecule's
  covered spectra, about 2 [M, fork log: 1,599 predictions for 793 candidates].
- T4 rate 88 predictions per s on drug-like placeholders (about 25 heavy atoms); the batch shrinks as
  32 x 1600 / N^2, so plan with 40 per s for NP sizes [I].
- Weak group of about 260 molecules: k = 10 is 5,200 predictions, 1 to 2 min; k = 25 is 3 to 5 min; the
  whole window (median 113, p90 705 rows) is 60k to 130k predictions, 15 to 55 min.
- So speed does not limit k up to 25. The limits are coverage (positive [M+H]+ / [M+Na]+, proxies for
  [M+NH4]+ and [M-H2O+H]+; 84% of our probe molecules) and precision: each extra row is one more chance
  for a false winner, and the truth is in ranks 11 to 25 for only 2.6% of molecules. Use k = 10, at most
  25; never the full window.

## 4. Recommended scorer for the next va-joint version

1. Keep the joint score (`configs/va_score.yaml`) as the window ranker. Add nothing from candidate A.
2. Seed similarity (A', +0.003 to +0.005) is real but small, needs the library peak store inside the
   kernel and 6 CPU-minutes; hold it unless B fails and nothing else is queued.
3. If B passes: after `VAScorer.rank`, take the top 10 rows, call `gl_fuse.run_gl` once for all weak
   molecules (items in the format of 3.2, checkpoint via `--ckpt` if the fine-tuned arm passed, stock
   otherwise), and re-order the top 10 by `w_s x joint + w_z x z_gl + w_c x covered` with the weights
   printed by `t3_gl_eval.py` (fit on the leak-free subset only). Uncovered molecules keep the joint order.
   Recompute p(top row correct) with the calibration refit on the fused order before any rank-1 or rank-2
   insert decision.
4. For a final submission the fine-tuned weights must be our own re-run of the public trainer (T4, 3.6 h;
   `HARVEST_1207.md` 4.1 step 5).
5. Where the remaining error is [M]: 178 molecules with the truth at rank 2 to 5; the wrong rank 1 beats
   it by a median 0.9 score units and comes from another seed family. The lever is a better likelihood
   between families (a forward model, or more seeds per family), not site evidence within a family.

## 5. Files

- `scripts/class3_probes/t3_prep.py` (anchors, 5 min on 3 cores), `t3_site.py` (11 s), `t3_eval.py`
- `scripts/class3_probes/t3_gl_input.py`, `t3_gl_eval.py` (tested with a synthetic arm)
- `_out/t3_rows_c3h.parquet`, `t3_anchors_c3h.pkl`, `t3_site_c3h.parquet`, `t3_eval_c3h.json`, `t3_gl/`

## B results

Run 2026-12-07 by the implementation agent. Kernel `casmi26-t3-gl-window` (private, GPU T4, internet off, image
pinned to the 0.527 fork), inputs in the private dataset `casmi-t3-gl-inputs`. Nothing was submitted or published.
Marking as above: **[M]** measured here, **[I]** inference.

### B.0 Verdict

| arm | leak-free subset | delta top-1, k = 10 (95% CI), gained / lost | rule of 3.5 |
|---|---|---|---|
| GLACIER fine-tuned (`gl_in.json`) | fold 1 (243 probe molecules) | +0.0116 (+0.000 to +0.023), 13 / 5 [M] | neither PASS (CI not above 0) nor KILL (>= +0.008) |
| GLACIER fine-tuned (`gl_in_h1n1.json`) | fold 1 | +0.0159 (+0.004 to +0.029), 15 / 4; NP-TIMS +0.013 [M] | PASS (>= +0.012, CI above 0) |
| GLACIER stock (`gl_in.json`) | NP-TIMS (189) | +0.0130 (+0.002 to +0.026), 9 / 2 [M] | PASS at k = 10 (k = 5: +0.0093, CI from 0) |
| ICEBERG stock (`gl_in.json`) | NP-TIMS | +0.0168 (+0.006 to +0.028), 9 / 0 [M] | PASS (k = 5: +0.0149, CI +0.004 to +0.028) |
| ICEBERG + GLACIER stock | NP-TIMS | +0.0168 (+0.006 to +0.030), 10 / 1 [M] | PASS |

- **The fine-tune adds nothing over stock GLACIER.** Paired, same molecules, fused with the joint score: fine-tuned
  minus stock on fold 1 is -0.003 at k = 10 (CI -0.010 to +0.004, 2 better / 4 worse) and 0.000 at k = 5; on
  NP-TIMS +0.002 (CI -0.004 to +0.007) [M]. The fine-tuned arm with the H1N1 input is +0.001 over stock on fold 1
  (CI -0.006 to +0.009) [M], so its formal PASS comes from the input policy or noise, not from the fine-tune.
  Decision: do not ship the fine-tuned checkpoint and do not spend the 3.6 h retrain on it.
- **The forward-model signal itself is real and passes with the stock models**, which need no new asset (3.4):
  every arm gives +0.012 to +0.017 on a leak-free subset, about 9 to 15 net molecules. No arm alone reaches +0.02.
  On all 3,250 molecules, ICEBERG + stock GLACIER gives 0.280 -> 0.296 (+0.016, CI +0.011 to +0.022, 69 / 17) [M].
- No memorisation signature: the fine-tuned arm gives +0.0129 on the folds it saw and +0.0116 on fold 1 [M].
- The measured gain is at the top of the 3.1 estimate (+0.005 to +0.015). The calibration of 3.5 (pairwise 0.85 ->
  +0.02) overstates it, as expected for a score that is correlated with the joint score [I].

### B.1 Arms alone inside the window top 10 [M]

Molecules with the truth scored and at least 2 scored rows. Pairwise = truth vs each sibling, both scored, tie 0.5,
micro over pairs. In-list top-1 = the arm's best row is the truth; joint top-1 on the same molecules alongside.

| subset | arm | molecules / pairs | pairwise accuracy | in-list top-1 | joint top-1, same molecules |
|---|---|---|---|---|---|
| fold 1 | GLACIER fine-tuned | 204 / 1,755 | 0.858 | 0.681 | 0.843 |
| fold 1 | GLACIER fine-tuned, H1N1 input | 207 / 1,782 | 0.869 | 0.705 | 0.845 |
| fold 1 | GLACIER stock | 204 / 1,755 | 0.855 | 0.681 | 0.843 |
| fold 1 | ICEBERG | 204 / 1,755 | 0.837 | 0.672 | 0.843 |
| NP-TIMS | GLACIER fine-tuned | 153 / 1,366 | 0.895 | 0.693 | 0.876 |
| NP-TIMS | GLACIER stock | 153 / 1,366 | 0.909 | 0.706 | 0.876 |
| NP-TIMS | ICEBERG | 153 / 1,366 | 0.908 | 0.647 | 0.876 |
| all | GLACIER fine-tuned | 950 / 8,199 | 0.838 | 0.657 | 0.794 |

The forward models alone are well below the joint score at rank 1. They help only as a tie-breaker inside the top
10: 2.5 to 4 molecules gained per molecule lost (B.2).

### B.2 Fusion (conditional logit, cross-fitted, `t3_gl_eval.py`) [M]

| subset | joint + arm | k = 5 delta (CI) | k = 10 delta (CI) |
|---|---|---|---|
| fold 1 | GLACIER fine-tuned | +0.0116 (+0.000, +0.025) | +0.0116 (+0.000, +0.023) |
| fold 1 | GLACIER fine-tuned, H1N1 | +0.0159 (+0.004, +0.028) | +0.0159 (+0.004, +0.029) |
| fold 1 | GLACIER stock | +0.0116 (+0.000, +0.023) | +0.0145 (+0.004, +0.026) |
| fold 1 | ICEBERG | +0.0087 (-0.002, +0.020) | +0.0058 (-0.004, +0.017) |
| fold 1 | ICEBERG + GLACIER stock | +0.0130 (+0.001, +0.026) | +0.0174 (+0.006, +0.029) |
| NP-TIMS | GLACIER fine-tuned | +0.0093 (-0.002, +0.021) | +0.0149 (+0.004, +0.028) |
| NP-TIMS | GLACIER stock | +0.0093 (+0.000, +0.021) | +0.0130 (+0.002, +0.026) |
| NP-TIMS | ICEBERG | +0.0149 (+0.004, +0.028) | +0.0168 (+0.006, +0.028) |
| NP-TIMS | ICEBERG + GLACIER stock | +0.0130 (+0.002, +0.026) | +0.0168 (+0.006, +0.030) |
| other folds (leaked for the fine-tune) | GLACIER fine-tuned | +0.0086 | +0.0129 |
| all | ICEBERG + GLACIER stock | +0.0135 (+0.008, +0.019) | +0.0160 (+0.011, +0.022) |

Deltas are on the scaled denominator of 3.5 (+0.02 = 5.7% of the subset's probe molecules). Stock models on fold 1
are not leak-free (MassSpecGym holds NP-OTHER truths). The fine-tuned model inherits the same pretraining, so the
fine-tuned vs stock contrast on fold 1 is still a fair reading of what the fine-tune adds.

### B.3 Recommended fusion for va-joint (stock ICEBERG + stock GLACIER, k = 10)

Re-order the top 10 by `w_s x joint + w_i x z_ice + w_g x z_gl`. z is the score's z inside the molecule's top 10
(missing = 0, fewer than 2 scored = 0). Uncovered molecules keep the joint order. The covered flag gets weight 0
in every fit, so drop it.

| fit on | w_s (joint) | w_i (z ICEBERG) | w_g (z GLACIER) | ratio w_i / w_s, w_g / w_s |
|---|---|---|---|---|
| NP-TIMS (leak-free for stock; use this) | 1.374 | 0.893 | 0.687 | 0.65, 0.50 |
| fold 1 | 1.236 | 0.636 | 0.762 | 0.51, 0.62 |
| all 1,144 | 1.170 | 0.689 | 0.565 | 0.59, 0.48 |

Rounded: joint 1.0, z_ice 0.6, z_gl 0.5 (joint in its raw units, as in `configs/va_score.yaml`). Run both models
with the 3.2 item format on positive [M+H]+ / [M+Na]+ spectra. Then refit the p(top row correct) calibration on
the fused order before any rank-1 / rank-2 insert decision (section 4, step 3). The H1N1 input policy is worth at
most a few molecules (paired +0.001 to +0.004, CI across 0), so use whichever input the va-joint cell already builds.

### B.4 Run facts [M]

- Kernel time 1,552 s (25.9 min) on T4, queued about 1 minute (pushed 06:11, running 06:12, complete 06:38 UTC).
  ICEBERG 716 s (24,574 predictions, 38.6 per s, load 45 s); GLACIER fine-tuned 293 s (94.6 per s); GLACIER stock
  281 s (97.0 per s); GLACIER fine-tuned H1N1 236 s (20,806 predictions, 99.9 per s). Peak GPU memory 4.6 GB
  (ICEBERG), 0.45 GB (GLACIER).
- Every arm scored 100% of the covered candidates (963 molecules, 9,174 rows; H1N1 945 molecules, 8,987 rows).
  Mean within-molecule z of the truth: ICEBERG 1.36, GLACIER stock 1.37, fine-tuned 1.42, fine-tuned H1N1 1.50.
- Fail-closed checks passed:
  - `hyper_parameters` equal the stock checkpoint's.
  - Same 264 tensors and shapes; 185 tensors differ.
  - sha256 `6bc19582...`, 60,522,099 bytes.
  - 92% of the fine-tuned scores differ from the stock run on the same rows.
- The pinned image runs Python 3.13. So `_v9_stage_ice_pkg` staged the RDKit 2026.03.3 wheel and passed
  `--any-rdkit` (not panel-exact), the same branch the 0.527 fork takes on this image.
- Fold table: all 1,144 truths found, no inchikey14 with two folds. Probe molecules by fold: 214 / 243 / 220 / 237
  / 230. Fold 1 holds 39 of the 189 NP-TIMS molecules.
- Caveat: the fine-tune picked its best epoch on 500 fold-1 NP isomer groups (`training_result.json`, winner
  "best"). If anything, this favours the fine-tuned arm on fold 1, which makes "no gain over stock" stronger.

### B.5 Files

- `scripts/class3_probes/t3_gl_kernel.py`: notebook builder, gated push and watch (deletes and re-creates only its
  own kernel when it stays queued for more than 20 minutes), and fetch.
- `scripts/class3_probes/_out/t3_gl_kernel_out/`: `ice_out.json`, `gl_base_out.json`, `gl_ft_out.json`,
  `gl_ft_h1n1_out.json` (+ `.meta.json`), `arm_scores.parquet` (one score column per arm), `truth_folds.parquet`,
  `run_summary.json`, kernel log.
- `scripts/class3_probes/t3_gl_eval.py` now also prints the arms alone (B.1), paired arm vs stock GLACIER, and
  ICEBERG + one GLACIER arm. Output: `_out/t3_gl_eval.json`.
- `scripts/class3_probes/t3_gl_input.py`: the proxy cut is now 1.5 Da, as in cell 36 (`_FW_CUT`); it was 0.5.
  Only `gl_in_h1n1.json` changed.
