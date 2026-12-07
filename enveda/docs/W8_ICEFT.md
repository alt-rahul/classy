# W8 ICE-FT: fine-tuned ICEBERG intensity model in the fork's cell 36 (2026-12-07)

Owner: W8. Code: `scripts/make_iceft.py` (patch, arms, bank job, kill test). Lever 3 of docs/FABLE_GOLD_1207.md.

## 1. How cell 36 runs ICEBERG (static read, nothing executed)

- Cell 36 is packed (`_E160_CELL35_Z`, zlib + base64; decoded as scripts/make_rrf.py `unpack_e160`). Step 5
  ("Run ICEBERG 2.1 + GLACIER") resolves the package by `rglob('fuse.py')` under /kaggle/input (path containing
  "iceberg"), then calls `fuse.run_ice(<pkg>, _items, ...)` at two sites:
  - site-ok branch (`ice_site/.ice_site_ok` exists, the case in the fork's commit log): `run_ice(_ice_pkg, ...)`;
  - compat branch: `_v9_stage_ice_pkg(_ice_pkg, _stg, ...)` symlinks every package entry into a temp dir `_stg`
    (wheels filtered by platform tag, RDKit 2026.3.3 fallback with `--any-rdkit`) and calls `run_ice(_stg, ...)`.
- `run_ice` starts `<pkg>/ice_runner.py <pkg> in.json out.json ...` as a subprocess. The runner has NO checkpoint
  option: `load_model` reads `os.path.join(abspath(pkg), 'ckpt', 'gen.pt' | 'inten.pt')` and builds
  `IntenGNN(**hyper_parameters)` + strict `load_state_dict`. Covered spectra: positive [M+H]+ / [M+Na]+ only.
- ICEBERG scores feed step 6 (same-formula groups, ranks 2-25, rank 1 locked): weight 0.25 (with GLACIER) or 0.34
  (without). Commit run (COMMIT_MODE smoke): ICEBERG ran on 12 molecules (11 scored, 29 s); the effect is in the rerun.
- No other fork cell calls `run_ice` (checked: visible and packed sources of all 41 cells).

## 2. Candidates (checked 2026-12-07 14:45 to 15:05 UTC)

Stock `ahmedberatozer/casmi26-iceberg` `ckpt/inten.pt`: 13,793,037 bytes, sha256 c49e330e...; 80 tensors, 30 hyper-parameters.
Key check: `torch.load(weights_only=True)` of each file in its own scratch directory (no third-party code run).

| candidate | file / sha256 | keys vs stock inten.pt | training code | NIST | authors' held-out numbers |
|---|---|---|---|---|---|
| odyssey189 `casmi26-c-timsice-t1v5-dens20-v1` | `timsice_t1v5_dens20_inten.pt`, 13,792,909 B, 0b281573... (= their manifest) | same 80 names / shapes / dtypes; 68 changed (max abs 0.47); hp equal except learning_rate | public, complete: `odyssey189/casmi26-c-release-1205-code` `producers/timsice_t1v5/` (prep_t1v4/v5_inputs.py, build_timsice_t1v5_nb.py, TIMSICE_T1_v5.ipynb, pkg_tice ftdata / ftrain / t1v5), ms-pred code archive | inputs = train.parquet only (+ decoy structures, no spectra); train.parquet has 0 NIST rows by `ingest_lib` (11 libraries, checked locally); README: "No ... NIST ... data or models were used"; no explicit assert in the trainer | own verdict T1_HOLD. Anion: W +0.079 vs official (n 110, CI 0.046 to 0.114). **Cation R2 (GNPS IM 2026-01 [M+H]+, clean timsTOF, n 2,417): W -0.012, 90% CI -0.019 to -0.005 (whole CI below 0)**; their kernel uses it for negative mode only (`ice_branch_swap: False`). W = same-formula decoy win rate with the kernel's entropy scorer. |
| hjyact `casmi26-timstof-iceberg` | `tims_ft3/best.ckpt` (Lightning, 40,604,769 B, bb42ca97...) | same 80 names / shapes / dtypes; 68 changed (max abs 1.05); hp equal except learning_rate; needs conversion to `{state_dict, hyper_parameters}` | NOT complete: `ice_ft.py` / `ice_rerank.py` are the scorer and rank fusion; only stock ms-pred `train_inten.py` is shipped, no fine-tune data prep, config or launch | stated "competition training spectra" only; no code to check | +0.030 / +0.018 MRR@25 fused onto a list (stock -0.018 / -0.004), own matched-peak cosine scorer over all adducts, not the fork's entropy `ice_ex_mean` |
| hukumjailer `casmi26-iceberg-posneg-fold0` | `iceberg_posneg_fold0/inten_posneg_fold0.pt` (when done) | saved as `{state_dict, hyper_parameters}` with the stock hp (trainer line 861); to check when done | public, complete in the notebook (cell 2 trainer, cell 1 its own runner) | asserts `ingest_lib` contains no "nist" (trainer line 237) | v2 RUNNING at 14:50 UTC, no output or log yet; the log will print EPOCH 0 (stock) vs per-epoch MRR on held-out fold-0 groups (neg_np 350, na_k 200, pos_np 250) |

Choice: **odyssey189 dens20** is the only candidate that is eligible, complete and key-compatible today, so the
iceft arm uses it (`--ck ody`). Caveat, from its own author: on [M+H]+ timsTOF spectra (exactly what cell 36 scores) it
is slightly WORSE than stock (W -0.012, CI below 0). Expected public effect: zero or slightly negative; the bank kill
test decides. hjyact is ineligible as shipped (host rule: third-party weights need their training code).
hukumjailer ICEBERG-PosNeg is the upgrade path: when it completes with pos_np held-out MRR above its epoch-0 (stock)
line, pin its sha256 in `CKPTS['hjpn']` and rebuild with `--ck hjpn` (the bank job then scores it too).

## 3. The patch (`patch_ice(nb) -> nb`)

- Decodes cell 36's CURRENT blob, inserts `_iceft_pkg` before `_zscore_dict`, swaps the first argument at the two
  call sites (`run_ice(_iceft_pkg(_ice_pkg, _is_rerun), ...)` and `_v9_stage_ice_pkg(_iceft_pkg(...), _stg, ...)`),
  adds `_audit['iceft']`, re-encodes, adds one comment line. Reversible text edit (asserted).
- `_iceft_pkg`: finds the file under /kaggle/input, checks sha256, loads both inten files with
  `torch.load(weights_only=True)`, requires equal architecture hp (training-only keys excluded), equal tensor names /
  shapes / dtypes and at least one changed tensor; then stages `<tmp>/iceft_pkg` (symlinks; `ckpt/inten.pt` ->
  fine-tuned file, `ckpt/gen.pt` -> stock). Outside /kaggle/working, so nothing large lands in the output. Any
  mismatch: stock package (commit run raises). Tested locally on a fake package with the real stock and odyssey
  files: applied (68 changed), sha mismatch (stock, commit raises), missing file, identical weights (stock).
- FT-PAIR (`ftpair(nb)`): W1's `make_glft.patch_gl` (GL-ALL, GLACIER-PosNeg `pn`) + ICE-FT. Cell 36 is decoded once
  from the swap notebook, run through `make_glft.patch_e160_source` then `patch_ice_source`, encoded once; W1's two
  inserted cells come from `patch_gl`. Asserted equal to the sequential form (patch_ice on patch_gl's output).
  Anchors do not overlap (W1: `def _run_e143`, `_gl_items` line, `_gl_fuse.run_gl(` x2, `elif _has_g:`, finally
  export; W8: `def _zscore_dict`, the run_ice line, the `_v9_stage_ice_pkg` line, the `n_gl_scored` line).

## 4. Arms

| arm | slug | base | notebook code sha256 | extra sources |
|---|---|---|---|---|
| iceft | casmi26-0527-swap-iceft | make_swap.build('swap') (= pushed swap v1, 596f4f3d6b4ee64b) | 3357bf4e64134785 | dataset odyssey189/casmi26-c-timsice-t1v5-dens20-v1 |
| ftpair | casmi26-0527-ftpair | same | 41c9a6d40ad0b5f4 | + kernel hukumjailer/casmi26-glacier-posneg-fold0 |

## 5. Log

- 15:05 UTC: arms built; both GPU slots busy (casmi26-0527-swap, casmi26-0527-va-nw-nlc).
