# H3: the MASS-TOP8 cell on both finals candidates (2026-12-13)

Task (main, silver push): add the MASS-TOP8 cell (docs/H2_INTEL.md 4A) to final 2 (F2,
`casmi26-0527-swap-fix-nlc-src0`) and to NOSWAP (`casmi26-0527-fix-nlc-noswap-src0`) as src0 W19 fast-commit arms,
read it on G8's honest bank, and hand over submit commands. The decision is main's; this doc gives the build, the
checks, the bank read and the commands.

Files: `scripts/h3_mt8_cell.py` (the cell, our own code), `scripts/make_mt8.py` (builder, bank read, Kaggle),
`tests/test_h3_mt8_cell.py` (19 tests). Notebooks in `dist/kaggle/mt8/`. Logs in `logs/h3/`. No `pc_src_mask` /
`src_mask`, no NIST data, no weights, nothing third-party executed locally, no submission, no forum post.

## 0. Answer first

- **Bank read (decision rule: proceed).**
  - **Honest cv178: +0.0000 [+0.0000, +0.0000] (90% and 95% CI), +0 / -0** for both F2 + MT8 vs F2 and NOSWAP + MT8
    vs NOSWAP. The cell reorders 3 of the 178 scored lists (4 of 222). In all 3 the truth is already at rank 1, so
    no truth moves. The rule is not clearly negative (delta < -0.002 or losses > wins by 3+): proceed.
  - **Bank v1 (400 drug-like, crash test): +0.0011 [+0.0002, +0.0024] (90%), [+0.0000, +0.0027] (95%), 3 improved
    / 0 worsened**, rank 1 +0 / -0 (locked by construction). 29 lists reordered. Identical for both bases (the swap
    only touches rank 1 and 2, MT8 never touches rank 1, so their effects are disjoint).
  - bank-np 222 (leaky): +0.0000, +0 / -0, 4 lists reordered.
  - Why the effect is small: our pipeline already applies a mass prior on ranks 2-25 (Stage 5 `MASS_PEN`, centre
    -1.5 ppm) and the dual-mode mass sync. Only 21 of 1,554 window slots (positions 2-8) on the NP bank and 97 of
    2,800 on bank v1 are out of band. The truths sit in band: 577 of 578 bank truths are within 7 ppm of -1.5 ppm
    (median truth ppm -1.54 on cv178, -2.08 on bank v1). The one exception (m_59c239, -8.6 ppm, at position 6) is
    not touched: its whole window is out of band, because same-formula isomers share the exact mass. MT8 only
    separates different formulas.
- **Both arms are built, CHECK OK, CPU-checked and GPU fast-committed (section 4).**
  - **F2-MT8 = `casmi26-0527-swap-fix-nlc-mt8-src0` v1**, code sha256 `e689488d8caf8ab4`.
  - **NOSWAP-MT8 = `casmi26-0527-fix-nlc-noswap-mt8-src0` v1**, code sha256 `80758ab87181f29b`.
  - Each is its parent as pushed plus one cell (`h3-mass-top8`) between the W10 dedup and the V66AG proof cell. All 45
    parent cells are byte-identical, and the notebook metadata only gains an `h3_mt8` record.
  - The two arms differ from each other only in the swap cell's run guard (G11's one line).
- **Submit commands (main only): section 6.**
- Expected board effect: about zero. On public it fires on a few lists, positions 6-8 mostly (2 of the 12 ranked
  visible-test lists in our smoke-run outputs). jacquesbuis's port read flat on the 0.532 code (H2 4A).

## 1. The cell

`scripts/h3_mt8_cell.py`, our own implementation written from H2's spec and a static reading of the public port.
Rule per list:

- **Neutral mass** `nm` = median over the molecule's spectra of `precursor_mz - adduct offset`. The offsets are our
  Stage 5 mass-prior table (`_ADD` in cell 14, 11 adducts). Rows with an unknown adduct or nm <= 50 Da are dropped.
  This is exactly the neutral mass behind our `MASS_PPM`. Parity with Stage 5's pandas code: 400 / 400 molecules on
  the visible test parquet.
- **ppm** = `(RDKit ExactMolWt(s) - nm) / nm * 1e6` (MASS_PPM's definition). Unparsable SMILES count as out of
  band.
- **Partition.** In band means `|ppm - (-1.5)| <= 7`. Positions 2 to 8 are stable-partitioned: in-band candidates
  first, then the rest, each group in its old order.
  - Position 1 never moves: there is no rank-1 arm at all, so there is no `_MT8_LEAD` switch to leave on.
  - Positions 9 to 25 never move, and nothing is added or dropped.
  - Lists without a neutral mass, and windows that are all in band or all out of band, are kept.
  - The rule is idempotent (tested).
- **Our notebook state.** The generated call passes `ROOT`, `COMP`, `IS_RERUN` (or `KAGGLE_IS_COMPETITION_RERUN`),
  `PIPELINE_DONE`, `NB_T0`, `MASS_PPM` and `MASS_CENTER`.
  - `MASS_CENTER` (-1.5, config cell) must equal the cell's centre, or the cell keeps the file.
  - `MASS_PPM` is cross-checked: the audit counts compared and differing candidates. This is information only.
- **Fails closed.** In each of these cases `submission.csv` stays byte for byte:
  - `H3M_ON` is off, or `PIPELINE_DONE` is false;
  - the session is past 8.90 h (the W10 dedup's start bound), or there is no `NB_T0`;
  - the 120 s work budget is exceeded;
  - any guard fails. The guards check that ids and order are kept, that each row keeps its answer multiset, rank 1
    and positions 9-25, that lists hold at most 25 answers, and that unchanged rows stay byte-identical;
  - any other error.

  In the scoring rerun the cell never raises (the driver catches, and the call has a second guard). A commit run
  raises, as the W10 dedup does, but the W19 fast commit never reaches the cell. A changed file is written
  atomically, after `submission_pre_h3mt8.csv` and before `h3_mt8_audit.json`.
- **Cost.** Under 1 s for 400 lists (0.15-0.32 s on the bank parities, 0.01 s on the smoke outputs).

Static review of the third-party port. `jacquesbuis/casmi26-t1-lineage` `M8__mt8_cell_n532.py` (239 lines) and
`M8__PORT_DIFF.txt` were downloaded as data into the scratchpad. They were read only, never executed or imported.
What the port does:
- it reads `COMP/test.parquet` and `submission.csv`;
- it writes `submission.csv` atomically, `submission_pre_mass_top8.csv` and `mass_top8_audit.json`;
- it has no network, subprocess or exec calls;
- its `_mt8_rank` with `lead=False` is the same stable partition as ours.

Our deliberate differences:
- our adduct table, a superset with the same values (every test adduct is among the port's 7);
- no rank-1 code path;
- the placement after our W10 dedup;
- the start bound 8.90 h instead of 8.85 h;
- the extra guards (positions 9-25, length, MASS_CENTER);
- `PIPELINE_DONE`, which the port also requires.

## 2. Placement

Our chain ends STRAT -> NLC -> swap (on in F2, off in NOSWAP) -> W10 dedup -> proof. The W10 dedup is the last cell
that writes the lists: it drops metric-key duplicates and backfills at the tail. MT8 goes right after it, before the
proof cell (`7b19f7a0`). MT8 never changes a list's set, so the dedup result stays valid. The proof cell then
records the final file's sha256 as before.

Nothing else in the notebook names any `H3M_` / `_h3m_` name: 0 hits over every decoded layer (`diff_report`). The
cell reads the notebook's globals and binds only its own names.

## 3. Checks (local)

- `python3 scripts/make_src0.py check dist/kaggle/mt8/<slug>.ipynb`: **CHECK OK: no load or use of the source-group
  column** on both arms (PRIMARY or GROUP uses 0, INFO uses 0).
- `python3 scripts/make_mt8.py smoke --arm all`: OK on both arms.
  - `diff_report`: 46 cells, MT8 at index 44 between `w10-dedup` and `7b19f7a0`, every parent cell equal as a dict,
    metadata + `h3_mt8` only.
  - The fast prefix (cells 0-9, gate included) and the COMMIT_MODE reads are equal to the parent's.
  - src0 scan: 209 layers, 0 uses. Static checks: 0.
  - W19 gate stubs: fast writes the placeholder and registers the skip transformer; rerun does nothing.
  - twin: F2-MT8 vs NOSWAP-MT8 differ only in `c2-swap`, by G11's one line.
- Cell parity: the generated cell text, executed on a temp working dir with each bank's lists as `submission.csv`,
  equals the offline replay on every list: 400 / 400 (v1), 222 / 222 (honest, leaky), both bases. Unchanged rows stay
  byte-identical.
- Crash test on real visible-test lists: our smoke-run outputs `casmi26-0527-swap-fix_v1` and
  `casmi26-0527-nlc-swap_v1` (12 ranked lists, 388 one-entry rows). Status `applied`, 2 lists changed (positions
  6-8), 0.01 s.
- `tests/test_h3_mt8_cell.py` (19 tests): partition, band edges, no-op cases, NaN / unparsable, 300 random lists
  (rank 1 and tail locked, idempotent), neutral mass, RDKit masses, the guard (5 tamper cases + tail), the driver
  (apply, idempotent, byte-identical other rows, MASS_PPM check, 5 fail-closed paths, a bad file kept in a rerun and
  raised in a commit), the arms (parent + one cell; tampering with another cell, the order or the metadata fails),
  dist notebooks = builder, lint.
- Full `pytest -q` (H1's untracked `tests/test_make_h532.py` excluded): **782 passed, 1 skipped** (12-13 18:43-18:53 UTC; the skip is the real-IPython-kernel test, no ipykernel).

## 4. Kaggle

All kernels are private, with internet off. They use the parents' Docker image, the same 23 datasets, the
competition, and the `popwenman/casmi26-scorer-train-v80` kernel source (make_fast's body, `mr.fork_notebook()`).

| kernel | type | pushed (UTC) | status | log | `validate_submission.py` |
|---|---|---|---|---|---|
| `h3-mt8-cpu-f2` v1 | CPU, no accelerator | 18:40 | COMPLETE | 30 s | OK rows 400, 25 guesses x 400, unparsable 0 |
| `h3-mt8-cpu-noswap` v1 | CPU, no accelerator | 18:40 | COMPLETE | 37 s | OK rows 400, 25 guesses x 400, unparsable 0 |
| `casmi26-0527-swap-fix-nlc-mt8-src0` v1 | GPU T4, fast commit | 18:43:15, QUEUED 10 min, deleted (own kernel, status checked first) 18:53:18, re-pushed 18:53:46 | **COMPLETE** (first poll after the re-push) | 33 s | **OK rows 400, 25 guesses x 400, unparsable 0** |
| `casmi26-0527-fix-nlc-noswap-mt8-src0` v1 | GPU T4, fast commit | 18:44:09 | **COMPLETE** (first poll, 300 s) | 36 s | **OK rows 400, 25 guesses x 400, unparsable 0** |

- Before the GPU pushes: GPU quota 30.0 h, `gpu_slots` 0/2 then 1/2 busy, and leases in `logs/gpu_lease/`. Each
  lease was removed at COMPLETE. GPU quota after both runs: 29.95 h.
- F2-MT8's first push sat with status '' (QUEUED) for 10 min while a slot was free. The waiter re-checked the
  status, deleted our own kernel (`DeleteKernel`) and pushed it fresh. The re-push is version 1 again, with the same
  code sha256 (checked on the pulled kernel: `e689488d8caf8ab4` and `80758ab87181f29b`).
- All logs show final 2's Stage 0 line: `[w19] fast commit: Stage 0 ok (pipeline source sha256 cb9e98a1d1bbee95,
  8 modules, bundle casmi_spectrum_model_v1); submission.csv placeholder 400 rows x 25 guesses, sha256
  dcbae0ebd972ad2a; every later cell is skipped`. No traceback.
- The placeholder is byte-identical to final 2's and NOSWAP's. The MT8 cell runs for the first time in the scoring
  rerun. Never submit a fast commit's own output file.
- Outputs are in `dist/kaggle/output/<slug>_v<N>/`. The push log is `dist/kaggle/mt8/pushes.jsonl`.

## 5. Bank read

`python3 scripts/make_mt8.py bankread --boot 5000` (about 1 min). Output: `logs/h3/bankread.txt` and
`logs/h3/bankread.json`.

- Bases are the bank kernels' own lists, via G8's chain (`g8_honest_bank.stacks`):
  - F2 = NLC + swap a15 replayed. It equals the kernel's `bank_lists_final.csv` on every list.
  - NOSWAP = the kernel's `bank_lists_nlc.csv` (as in G11).
- Neutral masses come from each bank's spectra (`bank_np/run222/bank_test.parquet`, `bank/bank_test.parquet`).
- The W10 fix bundle is not on the banks (it sits upstream). MT8 never changes a list's set.
- MassSpecGym split: G9's `splits/g9_glice_subsets.csv`.
- Paired bootstrap, 5,000 resamples, seed 0.

| bank | pair | split | n | delta [90% CI] | 95% CI | rank 1 +/- | improved / worsened | lists changed |
|---|---|---|---|---|---|---|---|---|
| honest cv178 | F2 + MT8 vs F2 | all | 178 | **+0.0000 [+0.0000, +0.0000]** | [+0.0000, +0.0000] | +0/-0 | +0/-0 | 3 |
| honest cv178 | F2 + MT8 vs F2 | msg_train | 156 | +0.0000 | | +0/-0 | +0/-0 | 2 |
| honest cv178 | F2 + MT8 vs F2 | off_train | 22 | +0.0000 | | +0/-0 | +0/-0 | 1 |
| honest cv178 | NOSWAP + MT8 vs NOSWAP | all | 178 | **+0.0000 [+0.0000, +0.0000]** | [+0.0000, +0.0000] | +0/-0 | +0/-0 | 3 |
| bank-np 222 (leaky) | F2 + MT8 vs F2 | all | 222 | +0.0000 [+0.0000, +0.0000] | [+0.0000, +0.0000] | +0/-0 | +0/-0 | 4 |
| bank-np 222 (leaky) | NOSWAP + MT8 vs NOSWAP | all | 222 | +0.0000 [+0.0000, +0.0000] | [+0.0000, +0.0000] | +0/-0 | +0/-0 | 4 |
| bank v1 400 (crash test) | F2 + MT8 vs F2 | all (= off_train) | 400 | **+0.0011 [+0.0002, +0.0024]** | [+0.0000, +0.0027] | +0/-0 | **+3/-0** | 29 |
| bank v1 400 (crash test) | NOSWAP + MT8 vs NOSWAP | all (= off_train) | 400 | **+0.0011 [+0.0002, +0.0024]** | [+0.0000, +0.0027] | +0/-0 | **+3/-0** | 29 |

MRR:

| bank | F2 | F2 + MT8 | NOSWAP | NOSWAP + MT8 |
|---|---|---|---|---|
| honest cv178 | 0.8350 | 0.8350 | 0.8464 | 0.8464 |
| bank-np 222 | 0.8542 | 0.8542 | 0.8589 | 0.8589 |
| bank v1 400 | 0.6048 | 0.6059 | 0.6023 | 0.6034 |

Where it fires:
- **honest cv178** (same lists for both bases):
  - m_3f0f12: moves 6->7, 7->8, 8->6;
  - m_a21bf3: the same moves;
  - m_b0f891: moves 7->8, 8->7;
  - m_4dcae0 (not in cv178): moves 4->8 and 5..8 up one.

  In all three scored lists the truth is at rank 1 before and after.
- **bank v1** (29 lists reordered). The truth moves up in 3 and down in none:
  - m_73ceed: 1/7 -> 1/4;
  - m_f2b721: 1/4 -> 1/3;
  - m_fd1f1a: 1/4 -> 1/2.

How fair the read is:
- G12's bias is against rank-1 movers. MT8 never moves rank 1, so the bank's high leader-right rate (0.80) only
  means few of its truths sit in positions 2-8 to be helped. The honest NP read is therefore close to blind (0 of 178
  truths moved), not negative.
- The mechanism holds on every bank: the truths are in band (577 / 578), and the cell only demotes out-of-band
  candidates. A truth is harmed only when it is out of band, at positions 2-8, with an in-band candidate below it.
  The bank shows 1 truth in 578 out of band (m_59c239, -8.6 ppm, at position 6). Its window has no in-band
  candidate (isomers share the mass), so its list is unchanged.
- Prior evidence (H2 4A):
  - author offline +0.0015 (400 molecules) and +0.0018 (750);
  - cosmorin holdout +0.0011 [0.0000, +0.0028];
  - public read flat (jacquesbuis, 0.532 code).

## 6. Submit commands (main only; H3 never submits)

Submit only versions that are COMPLETE and validated (section 4). The local score is the bank read: the fast commit
ranks nothing, and the rerun is the parent's code plus the MT8 cell.

F2-MT8:

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-nlc-mt8-src0 --version 1 --config swap_fix_1234_nlc_mt8_src0 --local-score "n/a (fast commit; rerun = final 2 swap-fix-nlc-src0 v1 + MASS-TOP8 cell after the W10 dedup; honest NP bank cv178 vs final 2 +0.0000 [+0.0000, +0.0000] +0/-0 (3 lists reordered, truth at rank 1); bank v1 +0.0011 [+0.0002, +0.0024] 3 improved / 0 worsened)" --message "final 2 + MASS-TOP8 (positions 2-8 stable-partitioned by the timsTOF mass band, centre -1.5 ppm, band 7 ppm, rank 1 locked): 0527 swap + bug-fix bundle + NLC + MT8, src0; fast commit (H3)"
```

NOSWAP-MT8:

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-fix-nlc-noswap-mt8-src0 --version 1 --config fix_1234_nlc_noswap_mt8_src0 --local-score "n/a (fast commit; rerun = NOSWAP fix-nlc-noswap-src0 v1 + MASS-TOP8 cell after the W10 dedup; honest NP bank cv178 vs NOSWAP +0.0000 [+0.0000, +0.0000] +0/-0 (3 lists reordered, truth at rank 1); bank v1 +0.0011 [+0.0002, +0.0024] 3 improved / 0 worsened)" --message "NOSWAP (final 2 without the sanpier swap) + MASS-TOP8 (positions 2-8 by the timsTOF mass band, centre -1.5 ppm, band 7 ppm, rank 1 locked): 0527 bug-fix bundle + NLC + MT8, src0; fast commit (H3)"
```

Run `python3 scripts/kaggle_submit.py --check` first (5 per UTC day).

## 7. Residual risk

- **The fast commit does not run the pipeline**, as for every W19 arm. The scoring rerun is the first run of the MT8
  cell inside the full notebook.
  - Its inputs are the notebook's standard globals and files: `ROOT`, `COMP`, `NB_T0`, `PIPELINE_DONE`, `IS_RERUN`,
    `MASS_PPM`, `MASS_CENTER`, `submission.csv` and `COMP/test.parquet`.
  - Every failure keeps the parent's file byte for byte. The worst case equals the parent's score.
- **Format.** The cell rewrites only the changed rows, with `csv.writer` (`\n` endings, minimal quoting). That is the
  pandas format the earlier cells write. The guard re-parses before and after the write.
- **Rerun time.** Under 1 s. The start bound is 8.90 h, as for the dedup.
- **Board effect.** Expected about zero on public (few lists fire), and small positive on private if the mass band
  holds there as it does on every bank.

## 8. Files and commands

| item | value |
|---|---|
| cell | `scripts/h3_mt8_cell.py` (cell sha16 `5949c27c8173bd12` with the generated call) |
| builder | `scripts/make_mt8.py` |
| tests | `tests/test_h3_mt8_cell.py` |
| notebooks | `dist/kaggle/mt8/casmi26-0527-swap-fix-nlc-mt8-src0.ipynb` (code sha256 `e689488d8caf8ab4...`), `dist/kaggle/mt8/casmi26-0527-fix-nlc-noswap-mt8-src0.ipynb` (`80758ab87181f29b...`) |
| parents | final 2 v1 code `1dbedfc69b11d8db`, NOSWAP v1 code `13f607fb7488edb4` (pinned in the builder) |
| GPU kernels | `casmi26-0527-swap-fix-nlc-mt8-src0` (config `swap_fix_1234_nlc_mt8_src0`), `casmi26-0527-fix-nlc-noswap-mt8-src0` (config `fix_1234_nlc_noswap_mt8_src0`) |
| CPU copies | `h3-mt8-cpu-f2`, `h3-mt8-cpu-noswap` |
| logs | `logs/h3/` (bankread.txt / .json, gpu_push_*.log, pytest_full.txt) |

```
python3 scripts/make_mt8.py notebook --arm all
python3 scripts/make_mt8.py smoke --arm all
python3 scripts/make_src0.py check dist/kaggle/mt8/casmi26-0527-swap-fix-nlc-mt8-src0.ipynb
python3 scripts/make_src0.py check dist/kaggle/mt8/casmi26-0527-fix-nlc-noswap-mt8-src0.ipynb
python3 -m pytest -q tests/test_h3_mt8_cell.py
python3 scripts/make_mt8.py bankread --boot 5000
python3 scripts/make_mt8.py cpu-push --arm all ; python3 scripts/make_mt8.py cpu-fetch --arm ARM --version-tag v1
python3 scripts/make_mt8.py push --arm ARM --wait --fetch      # quota >= 0.3 h, gpu_slots, lease; requeue after 8 min QUEUED
python3 scripts/validate_submission.py dist/kaggle/output/<slug>_v<N>
```
