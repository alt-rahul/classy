# W1: fine-tuned GLACIER in the fork's e160 cell (GL-ALL, GL-ft)

Builder: `scripts/make_glft.py` (own file; nothing else edited). Base: the swap arm `casmi26-0527-swap` v1 as pushed
(pulled from Kaggle, code sha256 `596f4f3d6b4ee64b...` pinned). All kernels private, GPU T4, internet off, the
fork's Docker image. Nothing is submitted from here.

## 1. Arms

| arm | slug | checkpoint | what changes | status |
|---|---|---|---|---|
| GL-ALL (main) | `casmi26-0527-swap-glall` | PosNeg fold 0 | cell 36 patched (`patch_gl`), audit cell, 5-of-5 swap cell | v1 COMPLETE (section 7); KILLED by the NP gate (section 10), not submitted |
| GL-ft (secondary) | `casmi26-0527-swap-glft` | timsTOF fold 1 | `--ckpt` drop-in on the stock H1N1 inputs | built, not pushed |
| GL-pn (secondary) | `casmi26-0527-swap-glpn` | PosNeg fold 0 | `--ckpt` drop-in on the stock H1N1 inputs | built, not pushed |
| bank job | `w1-glbank-cpu-p0..p2` (CPU) or `casmi26-glft-bank` (GPU) | timsTOF fold 0 and fold 1, stock | scores only (no lists) | waits for `casmi26-0527-bank-v1` output (section 8) |
| gate check | `w1-glgate-cpu-{np,drug1,drug2,drug3}` (CPU) | stock and PosNeg (GL-ALL) | truth among same-formula decoys | done (section 10) |
| GLACIER-ft gate | `w1-glgate-ft0-cpu`, `w1-glgate-ft-cpu` (CPU) | timsTOF fold 0, fold 1 | same test, honest folds | done (section 10a) |

Commands:

    python scripts/make_glft.py notebook --arm glall          # dist/kaggle/glft/casmi26-0527-swap-glall.ipynb
    python scripts/make_glft.py push --arm glall --wait-slot  # lease file, gpu_slots polling (>= 180 s)
    python scripts/make_glft.py wait --arm glall --fetch      # COMPLETE -> fetch -> validation + diff vs swap
    python scripts/wait_bank_local.py --every 120             # no Kaggle API: main's single fetcher lands bank-v1
    python scripts/make_glft.py bank-cpu-push                 # 3 CPU kernels (no GPU), then bank-cpu-wait
    python scripts/make_glft.py bank-push --wait-slot --wait  # GPU alternative, only when the GPU budget allows
    python scripts/make_glft.py bank-fetch                    # -> data/processed/glft/bank_gl_scores.parquet

## 2. Checkpoints (format and architecture)

Downloaded into fresh scratch directories and opened only with `torch.load(..., weights_only=True)`; no third-party
code was executed locally.

| file | kernel output | bytes | sha256 |
|---|---|---|---|
| `glacier_posneg_fold0.pt` | `hukumjailer/casmi26-glacier-posneg-fold0` | 60,521,829 | `c9bb58594512ce5db325662e033f258fb10d6aef41921332349134f8dce91528` |
| `glacier_timstof_fold1.pt` | `hukumjailer/casmi26-timstof-glacier-fold0` | 60,522,099 | `6bc19582030711c61520c9334be2fa63180d1cbd8ec924017072c8f7f53b7fdb` |
| `ckpt/glacier.pt` (stock) | dataset `ahmedberatozer/casmi26-glacier` | 60,531,887 | reference |

Both are `{state_dict, hyper_parameters}`: the same 41 hyper_parameters and the same 264 state_dict tensors (names,
shapes, dtypes) as the stock file; 185 tensors differ. `gl_runner.py` already has `--ckpt` (`load_model` does
`torch.load(ckpt or <pkg>/ckpt/glacier.pt, weights_only=True)`, `JointModel(**hp)`, `load_state_dict(strict=True)`),
so no runner code change is needed for the drop-in. The kernels check the sha256, the hyper_parameters and the
tensor shapes again before use and keep the stock path on any mismatch.

ms_pred's `ion2onehot_pos` (the runner's adduct table) contains all 10 targets of the PosNeg `ADDUCT_MAP`
(`[M+H]+, [M+Na]+, [M+K]+, [M-H2O+H]+, [M+NH4]+, [M-H4O2+H]+, [M+CHO2]-, [M-H]-, [M+Cl]-, [M-H2O-H]-`).

## 3. No NIST data (evidence)

- PosNeg trainer `train_glacier_posneg.py` line 210, on the full `train.parquet` read before any filtering:
  `assert int(df["ingest_lib"].astype(str).str.lower().str.contains("nist", na=False).sum()) == 0, "NIST detected!"`.
  The run finished and saved the checkpoint, so the assertion held. `training_result.json` audit: val_fold 0,
  986,493 train spectra, 212,730 molecules, overlap 0.
- timsTOF trainer `train_timstof_glacier.py` lines 192-193: `nist_mask = ...contains("nist")`,
  `assert int(nist_mask.sum()) == 0`; its `compliance_report.json` has `nist_rows_removed: 0`.
- Our local `data/raw/train.parquet`: 0 rows whose `ingest_lib` contains "nist".

## 4. Why lists are ICE-blind (goal B)

Measured on `data/raw/test.parquet` (400 molecules, 1,213 spectra) with the cell's own gates (ICE: positive
`[M+H]+` / `[M+Na]+`; GLACIER H1N1: positive `[M+H]+` or the `[M+NH4]+` / `[M-H2O+H]+` proxies):

| molecules | ICE | GLACIER H1N1 | GL-ALL | why |
|---|---|---|---|---|
| 366 | yes | yes | yes | |
| 27 | no | no | yes | negative-only (`[M-H]-` 193, `[M+CH2O2-H]-` 31, `[M+Cl]-` 2 spectra) |
| 5 | yes | no | yes | `[M+Na]+` / `[M+K]+` only |
| 2 | no | yes | yes | `[M+NH4]+` only (proxy) |

- Cause: polarity. All 27 ICE- and GLACIER-blind molecules are negative-only. No list is blind because of its
  adduct alone (the Na-only lists have ICE, the NH4-only lists have the GLACIER proxy).
- Budget: not binding. The commit run measured ICE 42.3 predictions/s (29.3 s for 12 molecules, 543 jobs) and
  GLACIER 83.1 predictions/s (22.6 s, 12 s of it model load). Scaled to 400 molecules that is about 4 to 6 min per
  model against a cap of 1,500 s each.
- List-size gates: lists with fewer than 2 candidates or without a same-formula group (2 or more members in the
  top 25) are not scored by any model, but the swap needs a same-formula challenger, so they are irrelevant to it.
- Library-protected lists (library max >= 0.825) are skipped by the swap's own guard in the rerun.
- Commit-run check: 1 of the 12 real lists was blind (`n_neg_fused` 1), consistent with 27 / 400.
- Expected in the scoring rerun: about 27 ICE-blind lists (6.75%, about 8 public), all negative-only; fewer reach
  step 6 (same-formula group needed).

icecov verdict: no widenable budget or gate. Opening ICE's gate to negative spectra with the stock positive-only
ICEBERG weights would score with an untrained adduct embedding, so `casmi26-0527-swap-icecov` was not built. The
coverage lever is GL-ALL (section 5), which covers all 1,213 test spectra (every test adduct is in the PosNeg map).

## 5. GL-ALL (`patch_gl`)

`patch_gl(nb, ckpt="pn") -> nb` in `scripts/make_glft.py` returns a new notebook; W8 composes FT-PAIR from it.

1. Cell 36 (the packed e160 cell): unpacked, patched at five asserted anchors, repacked (source sha256
   `767b33c3bba141b2` -> `c7bdd3bdfc97ee51`); `_ice_fuse.run_ice(` is not touched, so a run_ice patch can be applied
   before or after (unpack, patch, repack; `patch_gl` refuses an already GL-ALL-patched source).
   - Helpers inserted before `def _run_e143():` (`_GLALL_*`, `_glall_setup`, `_glall_passthrough`, `_glall_items`,
     `_glall_run_gl`).
   - Setup: finds `glacier_posneg_fold0.pt` under `/kaggle/input`, checks sha256, compares hyper_parameters and
     tensor shapes with `ckpt/glacier.pt` (weights_only), stages `<ROOT>/glall_pkg` (symlinks to the GLACIER package
     plus a copy of `gl_runner.py` whose `is_covered` accepts exactly the 10 mapped adducts, both polarities; one
     line changed, one constant added, compiled before use). Any failure: status `fallback: ...` and the stock
     H1N1 path, unchanged.
   - Inputs: `_fw_gl_items_h1n1` is still computed (fallback), then replaced by a pass-through of every spectrum
     whose adduct is in the trainer's `ADDUCT_MAP` (aliases such as `[M+CH2O2-H]-` -> `[M+CHO2]-`), unmapped
     dropped; positive spectra get m/z and precursor - 0.000548579909 Da (the trainer's `ELECTRON_MASS` line).
     Lists that had H1N1 spectra go first, so a binding budget costs the new lists first.
   - Both `run_gl` call sites: staged runner, `--ckpt <PosNeg>`, budget re-derived from `NB_T0` at call time in
     the rerun (`min(cell budget, max(120, (left - 360) * 0.45))`, left = 8.75 h - elapsed - 300 s). A run that
     scores nothing falls back to the stock H1N1 run.
   - Step 6: a list with GLACIER scores, no ICE scores and no H1N1 spectrum before is fused with
     GL 0.30, V10 0.34, V9 0.15, CP (V7 CrossPhys, `_cd`) 0.11, V11 0.10 (`_gd, _v10d, _v9d, _cd, _v11d`), rank 1
     locked, ranks 2-25, same-formula groups. Lists that had ICE but gain GLACIER (the 5 Na / K-only lists) use the
     cell's existing six-scorer branch. Lists with H1N1 GLACIER before keep their branch, now with PosNeg scores.
   - `finally`: the swap state (`_C2_E160_STATE['_gl_out']`) gets the stock coverage (new lists removed); the full
     GL-ALL scores are kept in `_GLALL['gl_out_full']`.
2. Cell after cell 36: `glall_audit.json`; the commit run asserts status `applied` and at least one list scored.
3. Cell after the swap cell: 5-of-5 rule. A list fired by swap arm a that GL-ALL newly covers keeps its swap only if
   GLACIER-PosNeg scores the challenger above the old leader (both finite); otherwise its row comes back from
   `submission_pre_c2probe.csv` (rerun; atomic replace; count asserted). Commit run: dry run. `glall_swap5_audit.json`.

Needs kernel source `hukumjailer/casmi26-glacier-posneg-fold0` (its output has no `gl_runner.py`, so the cell's
package lookup is unchanged). W6's negative-only cell is separate and was not merged.

Runtime: GL-ALL adds the 254 non-[M+H]+ spectra (226 negative, 22 Na, 2 K, 4 NH4 native instead of proxy) to
about 960 positive ones, about 1.3x the GLACIER jobs: about 1 to 2 min more in the rerun (stock GLACIER step about
4 to 5 min at 83 predictions/s), plus about 2 s setup. Hard upper bound: the 1,500 s GLACIER cap, recomputed from
`NB_T0`.

Local tests (stub runner, real checkpoints loaded weights_only, runner text patched and compiled, not run): the
pass-through, the setup (applied in 1.7 s), the staged runner's `GLALL_COV` (10 adducts), budget re-derivation,
the all-null fallback, the sha256 and anchor fallbacks, the 5-of-5 revert (rerun) and dry run (commit), the audit.

## 6. Positive adducts: timsTOF fold 1 vs PosNeg fold 0 (W6 question)

Author logs, held-out same-formula groups (different folds, different panels):

| checkpoint | panel | stock MRR / r1 | fine-tuned MRR / r1 |
|---|---|---|---|
| timsTOF fold 1 | 500 positive groups | +0.024 MRR, +0.032 r1 over stock | |
| PosNeg fold 0 | 250 positive NP | 0.755 / 0.608 | 0.776 / 0.652 (SWA 0.775 / 0.648) |
| PosNeg fold 0 | 350 negative NP | 0.597 / 0.386 | 0.728 / 0.580 (SWA 0.721 / 0.569) |
| PosNeg fold 0 | 200 Na / K | 0.572 / 0.400 | 0.656 / 0.510 (SWA 0.663 / 0.520) |

On positive adducts the two are within noise of each other (MRR +0.024 vs +0.021); PosNeg is the only one that
covers the blind lists, so GL-ALL uses it and both drop-ins are built. The bank score file (section 8) decides
between them on our own data.

## 7. Results

`casmi26-0527-swap-glall` v1: pushed 15:10 UTC (before the 15:35 GPU budget rule), COMPLETE after 2,884 s (commit run;
smoke mode, 12 real lists, 388 placeholders). Output in `dist/kaggle/output/casmi26-0527-swap-glall_v1`.

- Validation: 400 rows, 400 unique ids = sample_submission, 1 to 25 SMILES per row, no NaN, columns
  `molecule_id, smiles`, no duplicate SMILES and no duplicate metric key (`casmi.metric.mkey`) inside any list.
- GL-ALL setup `applied` (checkpoint found under `/kaggle/input/notebooks/hukumjailer/...`, sha256 as pinned);
  GLACIER run 27.5 s (stock arm: 22.6 s) for 12 lists, 293 candidates, 41 spectra (13 negative; the stock H1N1
  input had 28), 80.6 predictions/s, every candidate scored. `n_gl_scored` 11 -> 12: the one negative-only real list
  (`m_06e13d`) got GLACIER scores and the five-scorer fusion (`n_glall_fused` 1, `n_neg_fused` 1 -> 0).
- Swap: arm a sees the same single blind list as before (no isomer, nothing fired); the 5-of-5 cell ran its dry
  run (0 fired on new lists, 0 vetoed).
- Diff against the plain swap arm (`casmi26-0527-swap` v1 output): 12 real lists; rank 1 differs on 0, top-5 order
  differs on 1, top-5 set differs on 0, some change in ranks 2-25 on all 12 (the PosNeg scores replace the stock
  ones on every covered list). GLACIER PosNeg-with-shift vs stock scores on the same 271 candidate pairs: corr 0.901,
  mean 0.228 vs 0.246.
- Rerun estimate: about 1.3x the stock GLACIER jobs, about 1 to 2 min more than the swap arm's rerun, capped by the
  1,500 s GLACIER budget recomputed from `NB_T0`.

## 8. Bank score file

Candidates = the bank kernel's final 25-lists (`casmi26-0527-bank-v1` `bank_lists_final.csv`, else
`submission.csv`), spectra from `casmi-bank-v1`. Since 18:00 (GL-ALL killed, section 10; W2 asked for GLACIER-ft)
the passes are the pool's `gl_timstof` channel plus stock:

| pass | checkpoint | source |
|---|---|---|
| `gl_ft0` | `glacier_timstof.pt`, sha256 `72b891f8...` (fold 0) | kernel `hukumjailer/casmi26-timstof-glacier-fold0-np` v2 |
| `gl_ft` | `glacier_timstof_fold1.pt`, sha256 `6bc19582...` (fold 1) | kernel `hukumjailer/casmi26-timstof-glacier-fold0` v7 |
| `gl_ft_mean` | mean of the two (null unless both scored) | computed locally |
| `gl_stock` | stock `ckpt/glacier.pt` | `ahmedberatozer/casmi26-glacier` |

hukumjailer's phase-4 OOF (`run_phase4_oof.py`) scores fold-k queries with the fold-k file; both files come from the
same trainer (val_fold 0 / 1, 0 NIST rows asserted). Inputs follow the pool's policy (`BANK["policy"] = "pool"`):
the real `[M+H]+` spectra, else the e160 H1N1 proxies (`[M+NH4]+`, `[M-H2O+H]+` mapped to `[M+H]+`) plus `[M+Na]+`.
Two input differences from the phase-4 in-process code remain: the runner cleans each spectrum (the fork's own
runner path), and a NaN collision energy goes through the runner's summed-CE prediction instead of CE 30.
Negative-only lists are unscored (null).

Jobs: `bank-push` (GPU `casmi26-glft-bank`, 360 s runner cap per pass, under 20 min) or, with no GPU, `bank-cpu-push`
(three CPU kernels `w1-glbank-cpu-p{0,1,2}`, about 10 predictions/s). `bank-fetch` / `bank-cpu-wait` run
`bank-scores`, which writes `data/processed/glft/bank_gl_scores.parquet` (molecule_id, rank, e160_rank, smiles,
metric_key, ik14, one column per pass, n_gl_spectra, n_all_spectra, adducts, modes) and the W5 `--ext` files
`data/processed/glft/glbank_<gl_ft0|gl_ft|gl_ft_mean|gl_stock>.parquet` (molecule_id, mkey, score; max over SMILES
of one key). Stub-tested locally (data flow, policy, columns). No Kaggle API use for bank-v1 itself (12-07 18:00 rule): a detached chain
(`logs/w1/bank_chain.log`) waits with `scripts/wait_bank_local.py` for main's single fetcher, pushes the three CPU
parts one by one (retry every 300 s on the CPU session limit), then `bank-cpu-wait`, which watches each part by one
no-retry output listing every 300 s (`wait_out`, a status call only every fourth poll) and runs `bank-scores`.

Run (12-08): the CPU parts never started (the account's 5-session CPU cap was full from 21:00 to 00:35 with
sessions outside our kernels), so main approved the 20-min GPU job. `casmi26-glft-bank` v1 was pushed 00:35 (W1
clock), queued 35 min, and ran about 10 min (COMPLETE 01:20): mounted lists `bank_lists_final.csv` sha256
`155a2973...` (= main's local bank v1 copy), 400 lists, 10,000 candidates, 379 lists with positive spectra;
gl_ft0 273 s, gl_ft 242 s, 21,250 predictions each, 0 failures, model load 43 s.

| file | rows (keys) | molecules | source |
|---|---|---|---|
| `glbank_gl_ft0.parquet` | 9,475 | 379 | `glacier_timstof.pt` (fold 0), pool inputs |
| `glbank_gl_ft.parquet` | 9,475 | 379 | `glacier_timstof_fold1.pt` (fold 1), pool inputs |
| `glbank_gl_ft_mean.parquet` | 9,475 | 379 | mean of the two |
| `glbank_gl_stock.parquet` | 9,265 | 378 | bank v1 kernel's own stock GLACIER (`bank_e160_state.json` `scorers['gl']`, H1N1 inputs), final-list members only |

Checks: every candidate of the 379 covered lists is scored (379 x 25 = 9,475), no NaN, no duplicate
(molecule_id, mkey). The 21 unscored lists are negative-only (GLACIER covers positive spectra only). The
stock keys are a subset of the ft keys. The 210 ft-only keys are `m_688d10` (25; its only positive spectrum is
[M+Na]+, which e160's H1N1 policy drops) plus 185 final-list members across 122 lists that e160's stock run never
scored (members added after e160). Correlation on common keys: ft0 vs stock 0.933, ft vs stock 0.929, ft0 vs ft
0.995. The top-1 key equals stock's on 234 (ft0) and 223 (ft) of 378 lists.

### 8a. In-notebook GLACIER-ft scorer (W2 board arm `casmi26-0527-swap-dreams-glft`)

`scripts/make_glft.py` `glft_scorer_cell()` (text in `dist/kaggle/glft/w1_glft_scorer_cell.py`) defines only
`_w1_glft_score(cands_by_mid, test_df, root, budget_s=900, device='cuda', nb_t0=None, is_rerun=False)`, which
returns `{'gl_ft0', 'gl_ft', 'gl_ft_mean': {mid: {smiles: score or None}}, 'meta'}`. It checks each checkpoint
(sha256, hyperparameters and shapes against the stock file, `weights_only=True`), builds pool-policy items, and runs
the fork's `gl_fuse.run_gl` with `--ckpt` (cell 36's `ice_site` when present, else it stages the wheels once). In
the rerun the budget comes from `NB_T0` (600 s reserve, split over the checkpoints). Kernel sources:
`hukumjailer/casmi26-timstof-glacier-fold0-np` and `hukumjailer/casmi26-timstof-glacier-fold0`. T4 speed (measured
in the swap arms, same runner): 80 to 83 predictions/s, about 12 s model load; about 17k jobs for 400 full 25-lists,
so about 3.5 to 4 min per checkpoint.

## 9. Public ICEBERG timsTOF fine-tunes (report only)

- `hjyact/casmi26-timstof-iceberg` (dataset, MIT, 10-28): `tims_ft2` / `tims_ft3` Lightning intensity checkpoints
  and the training code `ice_tree/kag/ice_ft.py` (with a vendored ms-pred tree).
- `odyssey189/casmi26-c-timsice-t1v5-dens20-v1` and `...-ft0twin-v1` (datasets, MIT): intensity weights only
  (`*_inten.pt`, 13.8 MB, `{hyper_parameters, state_dict}`) plus manifests; producer code in a separate dataset.
- `hukumjailer/casmi26-iceberg-posneg-fold0` (kernel, 12-07 13:00): trainer present, no output when checked.

## 10. Gate check: GL-ALL vs stock GLACIER on truth + same-formula decoys

Requested after W6's bank result (PosNeg on negative NP spectra: MRR 0.235, top-1 0.07, random 0.11). Rule: if
GL-ALL is not clearly better than stock GLACIER on NP positive spectra, GL-ALL is killed and swap-glall is not
submitted.

Method (W6's, `scripts/negl_bank_inputs.py` helpers reused read-only): every bank molecule with positive spectra;
candidates = truth + 15 most popular + 25 most similar same-formula PubChem isomers (+ 10 most similar NP-tier
isomers on the NP bank), keys deduplicated; one runner item per adduct group (`h` = `[M+H]+` spectra, `nak` =
`[M+Na]+` / `[M+K]+`). Drug bank: 378 molecules, 380 items, 15,301 candidates (all out of train, honest). NP bank:
211 molecules, 232 items, 8,448 candidates; honest for the fold-0 checkpoint only on identity fold 0. Scorers:
`gl_stock` (stock runner, `ckpt/glacier.pt`, spectra as given) and `gl_all` (the GL-ALL helpers verbatim: PosNeg,
staged runner, positive m/z - 0.000548 Da). Rank of the truth = 1 + number of other keys scoring >= it (ties
against the truth); MRR counts ranks <= 25 (W6's rule). Negative-mode rows are W6's (same checkpoint, no shift);
stock GLACIER and stock ICE do not score negative spectra. Stock ICE on these items: not run (CPU-only budget).

Items: private dataset `casmi-w1-glgate` v1; kernels `w1-glgate-cpu-{np,drug1,drug2,drug3}` (CPU, private, no
GPU quota). Commands: `gate-inputs`, `gate-publish`, `gate-push`, `gate-wait` (fetch + report), `gate-report`.
Outputs: `data/processed/glft/glgate_report.json`, `glgate_ranks.parquet`, `glgate_scores.parquet`, and W5 `--ext`
files `glgate_<bank>_<h|nak>_<gl_all|gl_stock>[_honest].parquet` (molecule_id, mkey, score).

Results (all four parts, `gate-report v1`; random MRR about 0.10; paired d = GL-ALL - stock over the same molecules):

| subset | group | n | stock GL MRR / top-1 | GL-ALL MRR / top-1 | paired d_mrr (se) | better / worse |
|---|---|---|---|---|---|---|
| drug (all honest) | [M+H]+ | 377 | 0.696 / 0.544 | 0.745 / 0.613 | +0.049 (0.014) | 94 / 64 |
| drug (all honest) | Na / K | 3 | 0.444 / 0.333 | 0.417 / 0.333 | -0.028 (0.028) | 0 / 1 |
| NP fold 0 (honest) | [M+H]+ | 46 | 0.440 / 0.261 | 0.439 / 0.217 | -0.0005 (0.048) | 21 / 13 |
| NP fold 0 (honest) | Na / K | 5 | 0.239 / 0.200 | 0.223 / 0.200 | -0.016 (0.011) | 1 / 2 |
| NP all | [M+H]+ | 207 | 0.498 / 0.329 | 0.496 / 0.300 | -0.0025 (0.022) | 74 / 67 |
| NP all | Na / K | 25 | 0.180 / 0.080 | 0.236 / 0.160 | +0.056 (0.048) | 9 / 8 |

Negative mode (W6, PosNeg, no stock GLACIER or ICE counterpart): drug 0.628 / 0.471 (n 87), NP fold 0
0.218 / 0.036 (n 28), NP all 0.235 / 0.067 (n 135).

Verdict: GL-ALL is not better than stock GLACIER on NP positive spectra (fold 0 honest -0.0005, all -0.0025), so by
the rule GL-ALL is killed and `casmi26-0527-swap-glall` is not submitted (main agreed 12-07 18:00). The gain is on the
drug side only (+0.049, se 0.014).


### 10a. GLACIER-ft (the pool's timsTOF fine-tunes) vs stock GLACIER

Asked 12-07 18:00 to check primary 4's GLACIER channel the same way. Same items, candidates and rank rule as above,
`[M+H]+` items only, honest subsets only: each fold-k file (trainer `val_fold` k, identity-disjoint, 0 NIST rows) is
scored on NP identity fold k and on the drug part-1 items (drug bank molecules are out of `train.parquet`, the
trainer's only data). `glacier_timstof.pt` (fold 0, sha256 `72b891f8...`): NP fold 0 (46) + drug part 1 (129).
`glacier_timstof_fold1.pt` (fold 1, sha256 `6bc19582...`): NP fold 1 (42) + drug part 1. Engine: the stock runner on
the spectra as given plus `--ckpt`; the stock scores are the GL-ALL gate's `gl_stock` pass (same items).
Kernels `w1-glgate-ft0-cpu`, `w1-glgate-ft-cpu` (CPU, private). Commands `gate-ft-notebook`, `gate-ft-push`,
`gate-ft-wait`, `gate-ft-report`. Outputs `data/processed/glft/glgateft_report.json`, `glgateft_ranks.parquet` and
W5 files `glgate_<bank|banknp>_h_<gl_ft0|gl_ft>_honest.parquet`.

Results (`gate-ft-report v1`; NP 393 s / 348 s and drug part 1 about 1,080 s of CPU runner time per file):

| checkpoint | subset ([M+H]+) | n | stock MRR / top-1 | ft MRR / top-1 | paired d_mrr (se) | d_top1 | better / worse |
|---|---|---|---|---|---|---|---|
| `glacier_timstof.pt` (fold 0) | NP fold 0 (honest) | 46 | 0.440 / 0.261 | 0.473 / 0.304 | +0.033 (0.060) | +0.043 | 25 / 14 |
| `glacier_timstof.pt` (fold 0) | drug part 1 (honest) | 129 | 0.707 / 0.543 | 0.801 / 0.698 | +0.094 (0.023) | +0.155 | 37 / 13 |
| `glacier_timstof_fold1.pt` (fold 1) | NP fold 1 (honest) | 42 | 0.470 / 0.286 | 0.478 / 0.310 | +0.008 (0.049) | +0.024 | 12 / 14 |
| `glacier_timstof_fold1.pt` (fold 1) | drug part 1 (honest) | 129 | 0.707 / 0.543 | 0.779 / 0.659 | +0.073 (0.024) | +0.116 | 31 / 17 |
| both, pooled | NP folds 0 + 1 (honest) | 88 | 0.454 / 0.273 | 0.475 / 0.307 | +0.021 (0.039) | +0.034 | 37 / 28 |

Reading: the timsTOF fine-tunes are clearly better than stock GLACIER on drug same-formula sets (+0.07 to +0.09
MRR, +0.12 to +0.16 top-1) and weakly positive but not significant on NP same-formula sets (pooled +0.021, se
0.039). Primary 4's NP pool gain (+0.038) therefore does not rest on GLACIER-ft alone (DreaMS and decorrelation
carry part of it).

API note: from about 18:00 `GetKernelSessionStatus` returned 429 for about 2 h. The four kernels were found
complete with single no-retry `ListKernelSessionOutput` calls and fetched; all W1 status polling stopped.
