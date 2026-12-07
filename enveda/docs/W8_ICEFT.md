# W8 ICE-FT: fine-tuned ICEBERG intensity model in the fork's cell 36 (2026-12-07)

Owner: W8. Code: `scripts/make_iceft.py` (patch, arms, bank job, kill test). Lever 3 of docs/FABLE_GOLD_1207.md.

## KILLED: e160 cap (2026-12-07 21:18 UTC, coordinator, pivot rule)

ICE-FT as a drop-in for the fork's ICEBERG is KILLED. Cell 36 uses ICE only in step 6, which locks rank 1 and only
reorders ranks 2-25 inside same-formula groups, at weight 0.25 (0.34 without GLACIER). In our exact replay of step 6
on bank v1 (stock replay = the run's e160 output on 400 / 400 lists), even SIGN-FLIPPING every ICE score moves MRR@25
by only -0.0039 at the e160 stage and **-0.0018 on the fork's final lists** (377 lists changed, 0 rank-1 changes).
No fine-tuned ICE can therefore clear the +0.005 board bar (or the +0.010 pivot line) through e160. Nothing was
submitted; neither arm was pushed; the bank GPU job (casmi26-iceft-bank v1) and the NP CPU job (w8-iceft-np-cpu
v1) were deleted before producing output (GPU / CPU priority), and the NP re-push was cancelled.

Reusable: `e160_input` + `e160_replay` (+ `transport` and `bank_lists_eval`) judge ANY ranks 2-25 reorder of e160 on a
bank run (swap a scorer dict, or change lams) in seconds on CPU, from the run's bank_e160_state.json and
submission_pre_strat.csv; the patch `patch_ice` / `repack_e160` (one decode / encode of cell 36 for several source
patches) and the NP same-formula CPU job (`np-*`) are reusable for other forward models.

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

## 4. Arms (built and tested, never pushed: KILLED)

| arm | slug | base | notebook code sha256 | extra sources |
|---|---|---|---|---|
| iceft | casmi26-0527-swap-iceft | make_swap.build('swap') (= pushed swap v1, 596f4f3d6b4ee64b) | 3357bf4e64134785 | dataset odyssey189/casmi26-c-timsice-t1v5-dens20-v1 |
| ftpair | casmi26-0527-ftpair | same | 41c9a6d40ad0b5f4 | + kernel hukumjailer/casmi26-glacier-posneg-fold0 |

Pushing (only when the main session names the arm, after the bank v1 verdict; GPU budget order of 15:10 UTC):
`python scripts/make_iceft.py push --arm iceft --wait-slot --wait --fetch` (or `--arm ftpair`). The push takes a lease
in logs/gpu_lease/<slug>, waits for a free slot (`gpu_slots.py` rule, max 2), saves PRIVATE with internet off, waits,
fetches into dist/kaggle/output/<slug>_v1, validates (400 rows, ids = sample_submission, 1 to 25 SMILES, no NaN)
and diffs against the swap v1 output (rank-1 / top-5 / any change, ICE score pairs fine-tuned vs stock from
`_audit['iceft']` and ice_out.json). A 15:00 push waiter (yield to nlc-swap, bank-v1, swap-glall) was stopped at
15:12 before it pushed anything; no iceft lease was ever written.

## 5. Bank kill test (`casmi26-iceft-bank`, the only GPU job allowed before the verdict)

- Waiter: `python scripts/make_iceft.py bank-after --tag v1` (log logs/w8_iceft_bank.log) waits LOCALLY on main's
  bank-v1 fetch (`scripts/wait_bank_local.py`, no Kaggle API), then re-execs `bank-push --wait-slot --wait --fetch`
  (lease 20 min, polls every 300 s).
- Kernel (one cell, under 20 min GPU): the stock scores are NOT recomputed; they are the bank run's own
  `w4_icegl.json['ice']` (e160 step 5 on the bank, same runner, same candidates, same spectra). The cell runs only the
  fine-tuned model(s) on exactly those candidates (keys of `w4_icegl['ice']`, i.e. e160's same-formula groups), on
  the covered spectra of casmi-bank-v1 `bank_test.parquet`, budget 780 s split across fine-tuned models, plus a
  parity re-run of STOCK on 6 molecules (150 s) compared with the bank run's values. Stock and fine-tuned files are
  sha256-checked. No truth is read on Kaggle. Writes iceft_bank_raw.parquet and iceft_bank_meta.json.
- Local (`bank-fetch`): `bank_scores` adds metric keys (`casmi.metric.mkeys`, tautomer-canonical InChIKey-14) and
  writes data/processed/iceft/bank_ice_scores.parquet plus one harness parquet per model
  (bank_ice_stock.parquet, bank_ice_ody.parquet: molecule_id, metric_key, score) for
  `python scripts/eval_bank_all.py <bank dir> --ext iceft_ody=data/processed/iceft/bank_ice_ody.parquet`.
  `bank_eval` takes positive molecules whose truth key is in the group, groups = same formula with at least 2
  members scored by every model, ranks by ICE alone (ties by e160 order), and reports rank-1 / MRR per model,
  deltas, 90% bootstrap CIs, wins / losses: data/processed/iceft/bank_ice_eval.json.
- Kill rule: fine-tuned rank-1 minus stock rank-1 at least +0.02, else KILL (no push of iceft / ftpair).
- Tested locally on a synthetic bank (3 groups: one FT win, one FT loss, one tie; negative molecule excluded): OK.
- Note for W1: scripts/make_glft.py names the bank kernel `casmi26-0527-bank`; the bank v1 kernel is
  `casmi26-0527-bank-v1` (scripts/make_rrf_bank.py BANKS['v1']).

## 6. NP job (`w8-iceft-np-cpu`, CPU, coordinator request of 15:58 UTC)

- Why: the bank v1 run is the drug bank (392 of 400 molecules enveda180, out of train), the test is NP-heavy, and
  W6 found GLACIER-PosNeg near chance on NP same-formula sets. So ICE-FT vs stock ICE is also measured on the NP bank
  (data/processed/bank_np, the 250 enveda-np-examples), reported separately from the drug bank.
- Honesty: odyssey's prep excludes the NP250 guard keys at alias level (`prep_t1v4_inputs.py` docstring: "A structure
  is EXCLUDED when it, or any structure of its akey, is a guard key (NP250, ...)"), so the whole NP bank is held out
  for it. For a fold-k checkpoint trained on all of train.parquet (hukumjailer) only identity fold k is honest
  (`np_fold0` subset). Stock ICEBERG is MassSpecGym-trained.
- Candidates (`np_cands`, W6's recipe via `scripts/negl_bank_inputs.py` helpers, read only): truth + same-formula
  PubChem decoys (NP: 10 most popular + 20 most similar to the truth + 10 NP-tier most similar; drug: 5 + 10), dedup
  by metric key, sorted by metric key (nothing marks the truth). Molecules with a covered positive spectrum
  ([M+H]+ / [M+Na]+): NP 211 (6,710 candidates, median 32), drug 378 (6,019, median 16); about 11,400 / 13,800
  ICEBERG predictions per model. Table: data/processed/iceft/np_cands.parquet.
- Kernel: CPU, no GPU lease, no "casmi" prefix; inputs sha256-checked (both bank_test.parquet files = the local ones,
  stock and fine-tuned inten.pt). Chunks of 20 molecules, each scored by stock then by the fine-tuned model (paired
  even when cut by time); NP first (deadline 4.5 h), then drug (8 h). Writes iceft_np_raw.parquet / iceft_np_meta.json.
- Eval (`np-eval`): truth rank by ICEBERG alone among the members every model scored (ties count against the truth),
  rank-1 / MRR@25 per model, random MRR, paired bootstrap 90% CI, wins / losses, PASS iff rank-1 rises by >= 0.02.
  Subsets: np, np_fold0, np_mh_only, np_with_na, drug. Output data/processed/iceft/np_ice_eval.json, np_ice_ranks.parquet.
- Command: `python scripts/make_iceft.py np-push --wait --fetch --tag v1` (log logs/w8_iceft_np.log).

## 7. Log

- 15:05 UTC: arms built; both GPU slots busy (casmi26-0527-swap, casmi26-0527-va-nw-nlc).
- 15:10 UTC: coordinator GPU budget order: build and test iceft / ftpair, push neither before the bank v1 verdict
  (about 21:00 UTC); only the short bank scoring job may run, once the bank output lands. Push waiter stopped.
- 15:15 UTC: bank job redesigned to run the fine-tuned model only (stock from the bank run); tests/test_iceft.py
  3 passed; bank-after waiter running (casmi26-0527-bank-v1 not pushed yet at 15:14).
- 15:55 UTC: casmi26-0527-bank-v1 RUNNING (test-sized, 8-9 h; output about 00:30-01:00 UTC 12-08). The bank-after
  waiter then pushes casmi26-iceft-bank (under 20 min GPU).
- 16:35 UTC: NP job built (section 6); push waits for a CPU session (limit 5 reached by other agents' kernels).
- 16:42 UTC: w8-iceft-np-cpu v1 pushed (private, internet off, CPU) and RUNNING.
- 17:30 UTC: Kaggle 429 storm; coordinator rule: no API polling of bank-v1 (main runs the only poller and fetcher),
  own CPU kernels polled at most every 300 s, no status checks of third-party kernels. Done: the old bank-after
  (API poller) and the hukumjailer waiter are stopped; `bank-after` now waits locally through
  `scripts/wait_bank_local.py` (main's fetch log) and then execs `bank-push --wait-slot --wait --fetch --poll-s 300`;
  every make_iceft poll is now at least 300 s (`--poll-s`); the NP waiter was restarted as `np-wait --fetch`.
  hukumjailer ICEBERG-PosNeg is not checked again until the storm ends (it was still RUNNING at 17:06).
- 20:56 UTC: bank v1 landed (main fetched dist/kaggle/output/casmi26-0527-bank-v1_vcurrent; _v1 symlinked at 20:58).
  Stock ICE on the bank: 378 molecules, 9,813 candidates, 575 s on T4. 20:58: casmi26-iceft-bank v1 pushed (T4,
  private, lease 20 min); QUEUED behind GPU sessions, left queued as asked.
- 21:06 UTC: CPU sessions full (5/5); coordinator asked to free mine for W2's critical path. w8-iceft-np-cpu v1
  DELETED (own kernel; CancelKernelSession needs a session id that SaveKernel never returned, by slug it is 403):
  no NP output. Re-push NP-only (`np-push --only np`, NP deadline 4 h) armed behind W1's w1-glbank-cpu-p0 push line
  in logs/w1/bank_chain3.log (local wait, scratchpad np_after_w1.sh); CPU-limit retries every 300 s.
- 21:12 UTC: list-level board-rule view added (section 8).
- 21:18 UTC: coordinator GPU priority change (W5: the drug-like bank over-reads any added or strengthened scorer
  vote; GL-ALL drug +0.049, NP flat). casmi26-iceft-bank DELETED while QUEUED (never ran), lease removed. Re-push
  only when told (after swap-b and the DreaMS slot-5 arm): `python scripts/make_iceft.py bank-push --wait-slot
  --wait --fetch --poll-s 300`. The NP-only CPU run is the decisive read for ICE-FT.
- 21:18 UTC: KILLED (e160 cap, see the top). NP-only re-push cancelled (waiter stopped, nothing pushed); no
  casmi26-iceft-bank re-push. No W8 kernel is running or queued; no W8 GPU lease remains.

## 8. List-level view (board rule) on bank v1

- e160 step 6 replayed in our own code (`e160_input`, `e160_replay`, `_rerank_groups`): step 6's input is rebuilt
  exactly from the e160 output (each formula group's slots refilled in `ice_cands_by_mid` order). Check: the stock
  replay equals the run's own e160 output (submission_pre_strat.csv) on 400 / 400 lists, while the rebuilt input
  differs from the output on 400 / 400 (the replay is not trivial).
- The fine-tuned replay's permutation (ranks 2-25 only, rank 1 locked) is carried onto the fork's final lists
  (`transport`), judged by eval_bank_all.judge (splits all / npq / weak / nonweak / ice_covered) and W2's fixed rule
  (eval_bank_hj.decide: delta >= +0.005, CI lower > 0, npq CI lower >= -0.005). `bank-fetch` runs it after the kill
  test; alone: `python scripts/make_iceft.py bank-lists`. Output data/processed/iceft/bank_lists_eval.json.
- Scale check (synthetic, before the fine-tuned scores exist): ICE scores sign-flipped (the most extreme change)
  move bank MRR by -0.0039 at the e160 stage and -0.0018 on the final lists (377 lists changed, 0 rank-1 changes).
  ICE only reorders ranks 2-25 of same-formula groups, so ICE-FT alone cannot plausibly reach the +0.005 board bar.
