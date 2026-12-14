# H3: the MASS-TOP8 cell on both finals candidates (2026-12-13)

Task (main, silver push): add the MASS-TOP8 cell (docs/H2_INTEL.md 4A) to final 2 (F2,
`casmi26-0527-swap-fix-nlc-src0`) and to NOSWAP (`casmi26-0527-fix-nlc-noswap-src0`) as src0 W19 fast-commit arms,
read it on G8's honest bank, and hand over submit commands. The decision is main's; this doc gives the build, the
checks, the bank read and the commands.

Files: `scripts/h3_mt8_cell.py` (the cell, our own code), `scripts/make_mt8.py` (builder, bank read, Kaggle),
`tests/test_h3_mt8_cell.py` (19 tests). Notebooks in `dist/kaggle/mt8/`. Logs in `logs/h3/`. No `pc_src_mask` /
`src_mask`, no NIST data, no weights, nothing third-party executed locally, no submission, no forum post.

## 0. Answer first

- **GM arms (12-14, section 10):** GL-ft + MT8 without KEEP1 on four bases: `casmi26-h3-gm-f2-src0`,
  `casmi26-h3-gm-noswap-src0`, `casmi26-h3-gm-ref-src0` and `casmi26-h3-gm-ref-noswap-src0`, all v1.
  - All four are CHECK OK, CPU-checked, GPU fast-committed with the GL-ft preflight ok, and validated.
  - Submit commands are in 10.4.
- **STACK (later request, section 9):** GL-ft + KEEP1 + MT8 on both bases, `casmi26-h3-stack-f2-src0` v1 and
  `casmi26-h3-stack-noswap-src0` v1. Both are CHECK OK, CPU-checked, GPU fast-committed with the GL-ft and KEEP1
  preflights passing on Kaggle, and validated. Submit commands are in 9.5. Rerun estimate about 5.2 to 6.4 h of 9 h.
  Every late cell fails closed.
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

## 9. STACK: GL-ft + KEEP1 + MASS-TOP8 on both finals bases

Main's request (12-13 evening): MT8 alone reads too flat to spend a slot on, so it rides in a stack. Two arms:

- **STACK-F2** = final 2 + GL-ft drop-in + KEEP1 ranks 2-25 fusion + MT8;
- **STACK-NOSWAP** = NOSWAP + GL-ft drop-in + KEEP1 + MT8.

Builder `scripts/make_stack.py` (ours; H1's `scripts/make_h1_keep1.py` is neither imported nor edited), tests
`tests/test_make_stack.py` (5 tests).

### 9.1 Build

- **Parents:** H1's KEEP1 notebooks as pushed, `casmi26-h1-keep1-f2-src0` v1 (code sha256 `8db1b8af87a05aa4`) and
  `casmi26-h1-keep1-noswap-src0` v1 (`66ddadea0a26e6a4`). They are snapshotted once into `dist/kaggle/stack/parents/`
  with the sha256 pinned in the builder, so later edits by H1 cannot change these arms.
- **Data sources:** H1's, unchanged (the fork's 23 datasets + `c0nn1e/casmi26-spectrum-scorer-np4ens`, the fork's
  kernel source `popwenman/casmi26-scorer-train-v80`, the fork's Docker image), plus the GL-ft checkpoint's public
  training kernel `hukumjailer/casmi26-timstof-glacier-fold0-np` (`glacier_timstof.pt`, sha256 `72b891f8...`), as in
  the submitted twin `casmi26-0527-swap-fix-nlc-glft-src0` v1. Private, internet off, GPU T4.
- **Edits (4 cells inserted, nothing else changed):**
  - `w1-glft` right before the e160 cell (`035e4aed`) and `w1-glft-audit` right after it: `make_fast.glft_cells('ft0')`,
    the same text as the GL-ft twin;
  - `w19-glft-check` (fast commit only) right before H1's `h1-keep1-check`, which stays right before the W19 gate;
  - `h3-mass-top8` (section 1's cell, the same generated text as the MT8 arms) right after the W10 dedup and right
    before the proof cell `7b19f7a0`.
- **Order (checked by `smoke` and the tests):** ... `w1-glft` -> e160 -> `w1-glft-audit` -> ... STRAT -> NLC ->
  `c2-swap` (F2: on; NOSWAP: G11's switch, off) -> `h1-keep1` -> `w10-dedup` -> `h3-mass-top8` -> proof. **MT8 is
  the last list writer and runs after KEEP1.** The fast prefix is `55ad3d85` -> `w19-glft-check` -> `h1-keep1-check`
  -> `w19-fast-gate`.
- **What `diff_report` proves (both arms):**
  - every H1 cell is byte-identical (as a cell dict);
  - the stack minus `h1-keep1`, `h1-keep1-check` and `h3-mass-top8` equals the GL-ft twin cell for cell (for NOSWAP,
    with G11's one switch line in `c2-swap`);
  - the stack minus the three GL-ft cells and H1's two cells equals the MT8 arm of the same base;
  - the metadata adds only `h3_stack`;
  - the COMMIT_MODE reads equal H1's;
  - the notebook source is under Kaggle's 1 MiB limit with 8 KiB to spare.
- **Notebooks:** `dist/kaggle/stack/casmi26-h3-stack-f2-src0.ipynb` (51 cells, code sha256 `e90c699ccfc133c1`,
  1,027,254 bytes) and `dist/kaggle/stack/casmi26-h3-stack-noswap-src0.ipynb` (51 cells, `9cf053ace688121c`, 1,027,793
  bytes).
- **Interaction check (static):** KEEP1 reads only e160's V10 / V9 / CP / V11 member-score dicts from
  `_C2_E160_STATE` (H1's bridge). GL-ft changes GLACIER's scores (`_gl_out`) and e160's lists, not those four dicts.
  So under GL-ft, KEEP1 sees the same scorer inputs and re-orders ranks 2-25 of GL-ft's lists. The swap + GL-ft
  interaction is the same as in the submitted GL-ft twin. MT8 then partitions positions 2-8 by mass, rank 1 locked.

### 9.2 Checks

- `python3 scripts/make_stack.py smoke --arm all`: OK on both.
  - the src0 scan finds 215 layers and 0 uses; static checks find 0;
  - the gate stubs pass;
  - the twin comparison differs only in `c2-swap`.
- `python3 scripts/make_src0.py check dist/kaggle/stack/<slug>.ipynb`: **CHECK OK** on both.
- `python3 -m pytest -q tests/test_make_stack.py`: 5 passed (structure of both arms, tamper detection, dist equals the
  builder plus the twin).
- Full `python3 -m pytest -q`: 808 passed, 1 skipped (the real-IPython test).

Kaggle (private, internet off; GPU T4 for the fast commits):

| kernel | type | status | `[w19] GL-ft preflight ok` | `[h1] KEEP1 preflight ok` | `validate_submission.py` |
|---|---|---|---|---|---|
| `h3-stack-cpu-f2` v1 | CPU check | COMPLETE (pushed 19:04:30, 73 s log) | sha256 `72b891f88ffba5bb`, pkg `ahmedberatozer/casmi26-glacier`, 264 tensors, 185 differ (= the GL-ft twin's log) | device cpu, 3 molecules scored, status written | OK rows 400, 25 x 400, unparsable 0 |
| `h3-stack-cpu-noswap` v1 | CPU check | COMPLETE (pushed 19:04:37, 70 s log) | same | device cpu, same | OK rows 400, 25 x 400, unparsable 0 |
| `casmi26-h3-stack-f2-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 19:07:06, COMPLETE by 19:12, 56 s log; pulled code `e90c699ccfc133c1`, private, internet off) | same as the CPU check | **device cuda**, 3 scored, 12 spectra, 3 invalid candidates, written, 6.8 s | **OK rows 400, 25 x 400, unparsable 0** |
| `casmi26-h3-stack-noswap-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 19:11:44 after three HTTP 429 retries, COMPLETE by 19:17, 55 s log; pulled code `9cf053ace688121c`, private, internet off) | same as the CPU check | **device cuda**, 3 scored, 12 spectra, 3 invalid candidates, written, 7.1 s | **OK rows 400, 25 x 400, unparsable 0** |

Every log has the Stage 0 line (pipeline pins `cb9e98a1`, placeholder sha256 `dcbae0eb`, 400 rows x 25) and no
Traceback. The MT8 cell has no Kaggle preflight: it sits after the gate. Its code was run in the generated form on
the bank lists (section 3) and is byte-identical to the MT8 arms' cell.

### 9.3 Rerun time and the late-session guards

Rough estimate for the hidden scoring rerun (Kaggle limit 9 h):

| part | time |
|---|---|
| base (final 2 / NOSWAP lineage; G4 projection) | 5.1 to 6.3 h |
| GL-ft drop-in (same GLACIER jobs, a different checkpoint; W1 measured 273 s for 21,250 predictions with ft0 on the bank) | about 0 extra (checkpoint load seconds) |
| KEEP1 np4ens pass (one child process, at most 400 x 25 candidates; H1) | about 1 to 3 min |
| MASS-TOP8 | under 1 s |
| **total** | **about 5.2 to 6.4 h** |

Every late cell is fail-closed (an error, a timeout or a late start keeps `submission.csv` as the previous cell left
it):

- **GL-ft:** in the rerun, if the checkpoint or the package is not found, or the run scores nothing, e160 runs
  stock GLACIER (the commit run raises instead). The GLACIER budget is re-derived from `NB_T0` at call time.
- **KEEP1:** skipped if the cell starts after 8.0 h; the np4ens child is killed at min(1,500 s, 8.6 h - elapsed);
  any error keeps the swap's lists (H1).
- **W10 dedup:** skipped if it starts after 8.90 h; it stops at 8.95 h and leaves the lists it did not reach as they
  are.
- **MASS-TOP8:** skipped if it starts after 8.90 h; work budget 120 s; any guard failure keeps the file byte for
  byte.

Each failure falls back to the lists the cell before it left:
- GL-ft not applied: stock GLACIER in e160, so the run equals H1's KEEP1 arm + MT8;
- KEEP1 skipped or failed: the GL-ft twin's lists + MT8;
- MT8 skipped or failed: GL-ft + KEEP1.

### 9.4 Read

No bank read of the stack as a whole. KEEP1's np4ens trained on every train.parquet molecule, and all cv178 truths
are in train.parquet, so a bank read is leak-inflated (H1, docs/H1_532.md 5). The parts read separately: GL-ft honest
delta 0.0000 (W20); MT8 honest cv178 +0.0000, bank v1 +0.0011 (section 5). Expected board effect: KEEP1's (no honest
read) plus about zero from the other two.

### 9.5 Submit commands (main only; H3 never submits)

Submit only versions that are COMPLETE and validated (9.2). Both are v1 (no re-push was needed).

STACK-F2:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-stack-f2-src0 --version 1 --config swap_fix_1234_nlc_glft0_keep1np4_mt8_src0 --local-score "n/a (fast commit; rerun = final 2 swap-fix-nlc-src0 v1 + GL-ft drop-in glacier_timstof.pt 72b891f8 + KEEP1 ranks 2-25 fusion np4ens + jnliang e160 4P + MASS-TOP8; stack not bank-read: np4ens trained on bank molecules; parts: GL-ft honest 0.0000, MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "final 2 + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 locked in both late cells: 0527 swap + bug-fix bundle + NLC, src0; fast commit (H3 stack)"
```

STACK-NOSWAP:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-stack-noswap-src0 --version 1 --config fix_1234_nlc_noswap_glft0_keep1np4_mt8_src0 --local-score "n/a (fast commit; rerun = NOSWAP fix-nlc-noswap-src0 v1 + GL-ft drop-in glacier_timstof.pt 72b891f8 + KEEP1 ranks 2-25 fusion np4ens + jnliang e160 4P + MASS-TOP8; stack not bank-read: np4ens trained on bank molecules; parts: GL-ft honest 0.0000, MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "NOSWAP + GL-ft drop-in + KEEP1 ranks 2-25 fusion (np4ens + jnliang e160 4P) + MASS-TOP8, rank 1 locked in both late cells: 0527 + bug-fix bundle + NLC, sanpier swap OFF, src0; fast commit (H3 stack)"
```

Run `python3 scripts/kaggle_submit.py --check` first (5 per UTC day). If both stacks go in, they replace the two
MT8-only arms (section 6) as the candidates for tonight's last slots.

### 9.6 Residual risk

- **The fast commit does not run the pipeline.** The rerun is the first time GL-ft, KEEP1 and MT8 run together on
  real lists. Each part has run on Kaggle on its own: the GL-ft twin (submitted), KEEP1 (H1's two arms, submitted),
  and MT8 (section 1 locally on the bank lists).
- **np4ens weights licence:** CC BY-NC 4.0 (code Apache-2.0), as in H1's KEEP1 arms. Flag it with the finals choice.
- **Source size:** 1,027,254 / 1,027,793 bytes, against Kaggle's 1,048,576 limit (about 21 KB left).

### 9.7 Files and commands

| item | value |
|---|---|
| builder | `scripts/make_stack.py` (imports `make_fast`, `make_mt8`, `make_src0`, `make_rrf`, `kaggle_common`; not H1's script) |
| tests | `tests/test_make_stack.py` |
| parents (snapshots) | `dist/kaggle/stack/parents/` (H1 KEEP1 v1, code `8db1b8af...` / `66ddadea...`) |
| notebooks | `dist/kaggle/stack/casmi26-h3-stack-f2-src0.ipynb` (`e90c699ccfc133c1`), `dist/kaggle/stack/casmi26-h3-stack-noswap-src0.ipynb` (`9cf053ace688121c`) |
| GPU kernels | `casmi26-h3-stack-f2-src0` v1 (config `swap_fix_1234_nlc_glft0_keep1np4_mt8_src0`), `casmi26-h3-stack-noswap-src0` v1 (config `fix_1234_nlc_noswap_glft0_keep1np4_mt8_src0`) |
| CPU copies | `h3-stack-cpu-f2` v1, `h3-stack-cpu-noswap` v1 |
| push ledger | `dist/kaggle/stack/pushes.jsonl`; logs `logs/h3/gpu_push_stack_*.log` |

```
python3 scripts/make_stack.py notebook --arm all
python3 scripts/make_stack.py smoke --arm all
python3 scripts/make_src0.py check dist/kaggle/stack/casmi26-h3-stack-f2-src0.ipynb
python3 scripts/make_src0.py check dist/kaggle/stack/casmi26-h3-stack-noswap-src0.ipynb
python3 -m pytest -q tests/test_make_stack.py
python3 scripts/make_stack.py cpu-push --arm all ; python3 scripts/make_stack.py cpu-fetch --arm ARM --version-tag v1
python3 scripts/make_stack.py push --arm ARM --wait --fetch      # quota >= 0.3 h, gpu_slots, lease; requeue after 8 min QUEUED
python3 scripts/validate_submission.py dist/kaggle/output/<slug>_v<N>
```

## 10. GM arms: GL-ft + MASS-TOP8 without KEEP1 (12-14)

Main's request (02:50 UTC 12-14), after the 12-13 board reads:
- the GL-ft twin (#21) read 0.531 against F2's 0.530, so +0.001;
- KEEP1-F2 (#22) read 0.528 (-0.002) and KEEP1-NOSWAP (#23) read 0.524 against 0.526 (-0.002).

KEEP1 with np4ens is out. GL-ft stays, and MT8 rides along (honest flat, bank v1 +0.0011). Four arms, built in the
order 1-4. Builder `scripts/make_gm.py` (ours), tests `tests/test_make_gm.py` (10 tests). H1's, H4's and G11's
scripts and files are not edited; `make_noswap` is imported for its switch text only.

### 10.1 Build

| # | arm | slug | = | code sha256 (16) | cells / bytes |
|---|---|---|---|---|---|
| 1 | GM-F2 | `casmi26-h3-gm-f2-src0` | GL-ft twin `casmi26-0527-swap-fix-nlc-glft-src0` v1 (#21) + MT8 | `ef14c209f93294e4` | 49 / 996,862 |
| 2 | GM-NOSWAP | `casmi26-h3-gm-noswap-src0` | NOSWAP `casmi26-0527-fix-nlc-noswap-src0` v1 + GL-ft cells + MT8 | `b7c00deddd0b3971` | 49 / 997,383 |
| 3 | GM-REF | `casmi26-h3-gm-ref-src0` | REF `casmi26-0527-swap-fix-src0-fast` v1 (no NLC) + GL-ft cells + MT8 | `a7bd2aba8bb2ab19` | 48 / 967,611 |
| 4 | GM-REF-NOSWAP | `casmi26-h3-gm-ref-noswap-src0` | REF + G11's one-line swap switch + GL-ft cells + MT8 (no NLC, no swap) | `d0db59c8b9d6109d` | 48 / 967,825 |

- **Inputs:** every input notebook is pinned by code sha256 and copied once into `dist/kaggle/gm/parents/`. The
  inputs are the twin `bf2eaa64...`, NOSWAP `13f607fb...`, REF `1eb1deff...`, STACK-F2 `e90c699c...`, STACK-NOSWAP
  `9cf053ac...` and H4's STACK-REF `296de806...`.
- **Inserted cells:** the same text as the twin, from `make_fast.glft_cells('ft0')`:
  - `w1-glft` right before the e160 cell and `w1-glft-audit` right after it;
  - `w19-glft-check` (fast commit only) right before the W19 gate;
  - `h3-mass-top8` right before the proof cell, after the W10 dedup.
- **Order:** ... `w1-glft` -> e160 -> `w1-glft-audit` -> ... STRAT -> (NLC) -> `c2-swap` (on / off) -> `w10-dedup`
  -> `h3-mass-top8` -> proof. The fast prefix is `55ad3d85` -> `w19-glft-check` -> `w19-fast-gate`, as in the twin.
- **Data sources:** the twin's: the fork's 23 datasets, the competition, the fork's kernel source
  `popwenman/casmi26-scorer-train-v80`, the Docker image, and `hukumjailer/casmi26-timstof-glacier-fold0-np`. No
  np4ens. Private, internet off, GPU T4.
- **What `diff_report` proves:**
  - all arms: every base cell is byte-identical as a cell dict and in order (for arm 4 the swap cell differs only by
    G11's switch text); the inserted cells equal their builders; the metadata only adds `h3_gm`; the COMMIT_MODE
    reads equal the base's; the fast prefix is the base's plus the GL-ft preflight; the size is under 1 MiB - 8 KiB;
  - GM-F2: minus MT8 (and `h3_gm`) = the GL-ft twin **byte for byte** (sorted JSON); = STACK-F2 minus H1's KEEP1
    cells; minus the GL-ft cells = F2-MT8;
  - GM-NOSWAP: minus MT8 = the twin with G11's switch; = STACK-NOSWAP minus the KEEP1 cells; minus GL-ft = NOSWAP-MT8;
  - GM-REF: = H4's STACK-REF minus the KEEP1 cells; = GM-F2 minus the NLC cell;
  - GM-REF-NOSWAP: = GM-REF with G11's switch, and `c2-swap` is the only cell that differs.

### 10.2 Checks

- `python3 scripts/make_gm.py smoke --arm all`: OK on all four.
  - src0 scan: 212 layers (F2, NOSWAP) or 211 (REF arms), 0 uses; static checks 0;
  - the gate stubs pass in both modes.
- `make_src0.py check`: **CHECK OK** on all four.
- `pytest -q tests/test_make_gm.py`: 10 passed.

Kaggle (private, internet off):

| kernel | type | status | `[w19] GL-ft preflight ok` | `validate_submission.py` |
|---|---|---|---|---|
| `h3-gm-cpu-f2` v1 | CPU check | COMPLETE (pushed 02:50:22, 58 s log) | sha256 `72b891f88ffba5bb`, 264 tensors, 185 differ | OK rows 400, 25 x 400, unparsable 0 |
| `h3-gm-cpu-noswap` v1 | CPU check | COMPLETE (pushed 02:50:30, 47 s log) | same | OK rows 400, 25 x 400, unparsable 0 |
| `h3-gm-cpu-ref` v1 | CPU check | COMPLETE (pushed 02:50:37, 48 s log) | same | OK rows 400, 25 x 400, unparsable 0 |
| `h3-gm-cpu-ref-noswap` v1 | CPU check | COMPLETE (pushed 02:50:44, 49 s log) | same | OK rows 400, 25 x 400, unparsable 0 |
| `casmi26-h3-gm-f2-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 02:49:55, COMPLETE by 02:51:13, 41 s log; pulled code `ef14c209f93294e4`) | sha256 `72b891f88ffba5bb`, 264 tensors, 185 differ | **OK rows 400, 25 x 400, unparsable 0** |
| `casmi26-h3-gm-noswap-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 02:50:08, COMPLETE by 02:55:16, 64 s log; pulled code `b7c00deddd0b3971`) | same | **OK rows 400, 25 x 400, unparsable 0** |
| `casmi26-h3-gm-ref-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 02:51:07, COMPLETE by 02:56:14, 51 s log; pulled code `a7bd2aba8bb2ab19`) | same | **OK rows 400, 25 x 400, unparsable 0** |
| `casmi26-h3-gm-ref-noswap-src0` | GPU T4 fast commit | **v1 COMPLETE** (pushed 02:56:20, COMPLETE by 03:01:32, 47 s log; pulled code `d0db59c8b9d6109d`) | same | **OK rows 400, 25 x 400, unparsable 0** |

Every log has the Stage 0 line (pipeline pins `cb9e98a1`, placeholder sha256 `dcbae0eb`, 400 rows x 25) and no
Traceback. Every pulled kernel is private, internet off, and its code matches the local notebook. The CPU and GPU
logs show the GL-ft package `ahmedberatozer/casmi26-glacier` and the checkpoint from
`hukumjailer/casmi26-timstof-glacier-fold0-np`. GPU quota 29.88 -> 29.83 h. Main was messaged as each GPU arm
validated (about 02:52, 02:56, 02:57 and 03:02 UTC).

### 10.3 Rerun time and fail-closed

- **Estimate:** base 5.1 to 6.3 h (G4) + GL-ft about 0 (the same GLACIER jobs with another checkpoint) + MT8 under
  1 s = **about 5.1 to 6.3 h** of compute, against the 9 h limit. Without KEEP1 these arms are about 1 to 3 min
  shorter than the STACK arms.
- **Fail-closed:**
  - GL-ft: in the rerun, a missing checkpoint or package, or a run that scores nothing, gives stock GLACIER (the
    commit run raises instead). The GLACIER budget is re-derived from `NB_T0`.
  - W10 dedup: skipped after 8.90 h; stops at 8.95 h.
  - MT8: skipped after 8.90 h; 120 s budget; any guard failure keeps the file byte for byte.
- **Worst cases:**
  - if GL-ft does not apply, each arm equals its base + MT8;
  - if MT8 is skipped, each arm equals its base + GL-ft. For arm 1 that is the twin #21 exactly.

### 10.4 Submit commands (main only; H3 never submits)

Submit only versions that are COMPLETE and validated (10.2). All four are v1 (no re-push was needed). Run
`python3 scripts/kaggle_submit.py --check` first (5 per UTC day).

1. GM-F2:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-gm-f2-src0 --version 1 --config swap_fix_1234_nlc_glft0_mt8_src0 --local-score "n/a (fast commit; rerun = GL-ft twin swap-fix-nlc-glft-src0 v1 (#21) + MASS-TOP8; MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "final 2 + GL-ft drop-in + MASS-TOP8 (= GL-ft twin #21 + MT8, rank 1 locked): 0527 swap + bug-fix bundle + NLC, src0; fast commit (H3 gm-f2)"
```

2. GM-NOSWAP:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-gm-noswap-src0 --version 1 --config fix_1234_nlc_noswap_glft0_mt8_src0 --local-score "n/a (fast commit; rerun = NOSWAP fix-nlc-noswap-src0 v1 + GL-ft drop-in glacier_timstof.pt 72b891f8 + MASS-TOP8; GL-ft board +0.001 on F2 (#21); MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "NOSWAP + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 bug-fix bundle + NLC, sanpier swap OFF, src0; fast commit (H3 gm-noswap)"
```

3. GM-REF:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-gm-ref-src0 --version 1 --config swap_fix_1234_glft0_mt8_src0 --local-score "n/a (fast commit; rerun = REF swap-fix-src0-fast v1 + GL-ft drop-in glacier_timstof.pt 72b891f8 + MASS-TOP8 = H4 STACK-REF minus KEEP1; GL-ft board +0.001 on F2 (#21); MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "REF + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 swap + bug-fix bundle, no NLC, src0; fast commit (H3 gm-ref)"
```

4. GM-REF-NOSWAP:

```
python3 scripts/kaggle_submit.py --kernel casmi26-h3-gm-ref-noswap-src0 --version 1 --config fix_1234_noswap_glft0_mt8_src0 --local-score "n/a (fast commit; rerun = REF swap-fix-src0-fast v1 with the swap OFF (G11 switch) + GL-ft drop-in glacier_timstof.pt 72b891f8 + MASS-TOP8; GL-ft board +0.001 on F2 (#21); MT8 honest cv178 +0.0000, bank v1 +0.0011)" --message "REF with the sanpier swap OFF + GL-ft drop-in + MASS-TOP8 (rank 1 locked): 0527 bug-fix bundle, no NLC, no swap, src0; fast commit (H3 gm-ref-noswap)"
```
