# W15: NP-JUDGE, the fork on the np-examples (bank-np)

Agent W15, 2026-12-08. This is the instrument from docs/FABLE_NEXT_1207.md lever 5, with W16's lever P4R
(docs/FABLE_COMPUTE_1208.md 3.1) added by main.
- Builder: `scripts/make_bank_np.py`.
- Kernel: `casmi26-0527-bank-np` (private, GPU T4, internet off).
- Dataset: `casmi-bank-np-v1` (private).

**Sections 1 to 4 were committed before the kernel was pushed and before any bank-np number existed.** The thresholds
below do not change after the results are seen. Results go in section 5 only.

## 0. Status

- 12-08 03:55 UTC: rules committed. The GPU push is on HOLD (main) until W18's src0 patch, which covers FROZEN_B64
  and the e160 FC catalogue, is committed and applied. The notebook is built without src0.
- 12-08 04:14 UTC: W18's make_src0 was committed (fd4fabb). bank-np was rebuilt with it.
  - `make_src0.py check`: CHECK OK, 0 loads or uses of the column.
  - The extended masks and the subset filter are present after the patch.
  - Pushed `casmi26-0527-bank-np` v1 (notebook sha256 c0b4f179...).

## 1. The instrument

### 1.1 What runs

- It is the bank v1 kernel (scripts/make_rrf_bank.py) with `use_bank("np")`. The fork (kozykappa 0.527) runs on a
  labelled bank in place of the test:
  - the setup cell redirects test / sample / train to a bank copy;
  - `KAGGLE_IS_COMPETITION_RERUN=1`;
  - the e160 export, the swap, NLC and the dump cells are the same as bank v1.
- The dataset was checked on Kaggle: private, READY, version 1, and every file hash equals `data/processed/bank_np`.
- The dumps are the same as bank v1:
  - `bank_dump.json`;
  - `bank_e160_state.json` (`_C2_E160_STATE`);
  - `bank_lists_fork.csv` (pre-swap), `bank_lists_nlc.csv` and `bank_lists_final.csv` (post-swap);
  - every `submission_pre_*` / `submission_before_*` stage snapshot;
  - `bank_stage_times.json`;
  - the w4 / w12 files.

  These are what `eval_bank_hj.py`, `eval_stack_hj.py` and the bank CPU paths of `make_hjrrf.py` and `make_glft.py`
  read.

### 1.2 Molecules: the run subset (n 222)

- The np-examples bank has 250 molecules and 589 spectra. **The run keeps the 222 molecules with monoisotopic mass
  <= 600 Da (526 spectra).**
  - Polarity: positive only 107, both 96, negative only 19.
  - Ext flags: `ext_gnps_full` 67, `ext_knowledge_ext_ref` 29.
  - 140 of the 222 lie in the visible test's mass range (246-439 Da).
- Why: runtime.
  - Bank v1 took 17,815 s for 400 molecules (mean mass 326 Da).
  - All 250 would take 3.2-3.4 GPU h, which is at or over the 3.3 h cap.
  - The 222 are expected to take 2.8-3.0 h. Their mass distribution matches bank v1's (mean 337 Da).
  - The cut drops only masses above the visible test's range.
  - The GPU lease is 210 min.
- The subset is applied in the setup cell: `test.parquet` and the sample file are filtered by molecule_id, and a
  schema-equality assert follows.

### 1.3 Masking: what the fork cannot see

The exclusion set has 266 InChIKey14:
- the 250 np-example keys plus the 15 same-metric-key structures (`bank_exclude_ik14.txt`, 265 keys);
- `WRIZWKOAYKZGHB`, a metric-key twin of a bank structure that only MassBank holds.

| source | how it is masked | local count of matching entries |
|---|---|---|
| `train.parquet` (library, analogue and every cell that reads train) | rows dropped from the bank copy (bank v1 mechanism) | all spectra of the 265 keys |
| ExtLib source A (GNPS-full, ext_meta + ext_mz / ext_in) | patch in the packed ExtLib cell: rows whose inchikey14 is in the set are dropped before the mass filter | 136 rows, 76 keys |
| ExtLib source B (MassBank harmonised) | same patch; `inchikey` added to the column read; filter after the CASMI-subset filter | 8,564 rows, 215 keys + 1 twin |
| frozen pipeline external-reference cache (frozen cell 36) | rows whose scorer_key[:14] is in the set are skipped; the row and key pins are checked as `kept + skipped` | (printed in the log) |

- Not masked, by design:
  - candidate structure sources (PubChem, LOTUS, pools), because the truths must stay retrievable;
  - scorer weights, which cannot be retrained (see the bias below).
- The `ext_knowledge_ext_ref` truths (29 in the run) are masked in the kernel, so the evaluation keeps them
  (`keep_ext_ref=True`). On bank v1 they were dropped.

### 1.4 src-free base (pc_src_mask)

- bank-np runs on the src0 base: W18's `scripts/make_src0.py` applied to the notebook. It removes:
  - the `pc_src_mask` bonus in FROZEN_B64 (frozen cells 26 and 34);
  - the `src_mask` breadth term of the e160 FC catalogue.
- Push gate: `make_src0.py check` over all decoded layers shows zero loads or uses of `pc_src_mask` / `src_mask`.
- **Bank v1 was src-on.** Any bank-np vs bank v1 comparison mixes the src change with the bank change, so it is
  information only. Within-bank-np paired comparisons are clean: every arm is built from the same src-free lists.

### 1.5 Stated bias (written before any result)

- jnliang's scorers, and other upstream components of the fork, may have trained on the np-examples. Then the fork's
  rank 1 is inflated on this bank.
- Every lever judged here moves the fork's rank 1 using outside or re-weighted evidence. That makes the test
  conservative for the lever: **a PASS is strong evidence; a FAIL is not a kill.**
- DreaMS-GINE excluded the 250 panel keys, so it is honest on every molecule.
- GLACIER-ft fold k is honest only on identity fold k (section 3).

## 2. Evaluation

- Metric: MRR@25 on the metric key (InChIKey14 after `casmi.metric.mkey`), per molecule.
- Paired comparison: arm minus reference on the same molecules, delta with a paired bootstrap 90% CI (5,000
  resamples, as in `eval_bank_all.judge`). Rank-1 truths gained and lost are counted against the reference.
- Deciding set: the 222 run molecules. Splits, information only:
  - the visible-test mass range 246-439 Da (n 140);
  - negative-only lists (19);
  - truths held by GNPS-full (67);
  - truths held by the knowledge ext-ref (29);
  - the eval scripts' `npq` / v109 strata.
- Code: `scripts/eval_bank_np.py`.
  - `subsets` writes the run (222) and honest (95) bank directories.
  - `run` calls `eval_stack_hj.run` and `eval_bank_hj.run` (`--bank np`, `keep_ext_ref=True`) and applies the labels
    of 2.2 and the rule of 3 as copied constants. `tests/test_eval_bank_np.py` checks them against this doc.
  - Replay check on bank v1, before any bank-np data (ext-ref dropped as W2 did): the driver reproduces W2's
    numbers. C3 +0.0119, +6 / -0. C4 +0.0013, +1 / -0. C5 +0.0419, +24 / -1. C6 +0.0149. P4R on all 400:
    +0.0051 vs the control, +0.0073 vs D.
- Offline arms are the eval scripts' static replays on the bank-np lists:
  - swap = `swap_a15` (the board arm 'swap', sanpier arm a, cap 15 scaled per 400 lists);
  - DreaMS = W 0.5, K 10, margin lock q 0.5 (mlock);
  - SWAP-LAST = the post pass ab6;
  - LIB-TAIL = HJ_LIB_TAIL;
  - union lock = HJ_MLOCK_V109.

### 2.1 Run validity (all must hold, otherwise no verdicts, only a report)

- V1: the kernel is COMPLETE, and `bank_lists_fork.csv` and `bank_lists_final.csv` hold all 222 molecules.
- V2: the log shows the three external masks firing:
  - ExtLib A skipped 136 rows / 76 keys, or the difference is explained before any score is read;
  - ExtLib B skipped > 0 rows;
  - the external-reference cache skipped > 0 rows with its pin check passed.
- V3: the src0 check passed before the push, and the log shows the src bonus off.
- V4: the e160 stage ran for real: `bank_e160_state.json` covers the 222 lists and is not a dry run.
- V5: the DreaMS scores (`hj_bank_scores.parquet`, CPU kernel) cover at least 95% of the 222 lists.

### 2.2 Verdict labels (the same for every comparison in section 2.3)

- **PASS**: delta > 0, the 90% CI lower bound > 0, and rank-1 truths lost <= gained.
- **HARM**: the 90% CI upper bound < 0, or rank-1 truths lost >= 3 and lost > 2 x gained.
- **NEUTRAL**: anything else.
- Given the bias (1.5), HARM is a flag for main, never an automatic removal (section 4). PASS needs no board
  confirmation to count as NP support.

### 2.3 Comparisons

| # | arm | reference | bank v1 read (src-on, drug-like, for context) |
|---|---|---|---|
| C1 | swap (swap_a15) | fork lists | docs/W2_HJ_RRF.md (eval_stack_hj) |
| C2 | swap-dreams (swap_a15, then DreaMS W 0.5 mlock q 0.5) | swap | docs/W2_HJ_RRF.md (eval_stack_hj, stack minus swap) |
| C3 | SWAP-LAST ab6 + LIB-TAIL (dreams-swapb-last) | swap-dreams | +0.0119, +6 / -0 |
| C4 | W 0.5 union lock (HJ_MLOCK_V109) | swap-dreams (mlock) | +0.0013, +1 / -0 |
| C5 | DreaMS alone (no swap) | fork lists | +0.0419 [+0.0304, +0.0536], +24 / -1 |
| C6 | swap-dreams | stock-GL control on the swap base (W 0.5 stock GLACIER as the vote) | +0.015 [+0.005, +0.025] (docs/FABLE_NEXT_1207.md 4a) |

- C1-C4 carry the verdicts.
- C5 and C6 are information (C6 needs the stock-GL scores from P4R step 3).

**Fix bundle (W10 fixes 1-4): not measurable as an arm.**
- bank-np runs the fork base, as bank v1 did, so fixes 1 and 2 do not run in the kernel and cannot be replayed from
  the lists.
- Information only:
  - fix 3 (dedup): the number of bank-np final lists with a repeated metric key; any count > 0 means fix 3 is live
    on NP lists;
  - fixes 1 and 2: the per-stage table rows for the dual-sync cell (W10 gate audit: 32.7% of np-example truths are
    outside the shipped 3 ppm gate) and the ExtLib cell.

### 2.4 Per-stage loss table (information, always reported)

- For each stage snapshot in execution order:
  - truths in the top 25 and at rank 1, and MRR;
  - for each transition, truths that leave and enter the top 25 and rank 1.
- The snapshots run from `submission_pre_dualsync` to the fork's `submission.csv`, then the static swap, DreaMS,
  SWAP-LAST and LIB-TAIL.
- Also reported:
  - truths never in a candidate list;
  - the e160 lock behaviour on NP lists: DreaMS-eligible and locked counts, and the fork's top-1 rate in the locked
    vs the unlocked half (bank v1: 0.76 to 0.93 in the locked half).

## 3. P4R: GLACIER-ft as the second vote (W16 lever 1, rule copied from docs/FABLE_COMPUTE_1208.md 3.1)

Steps, after the bank-np fetch:
1. DreaMS scores of the bank-np lists: `make_hjrrf.py` bank CPU kernel (the same file as C2-C6).
2. GLACIER-ft fold 0 (gf0), fold 1 (gf1) and stock GLACIER scores of the same lists, on CPU:
   - `make_glft.py banknp-cpu-push --lists <bank-np bank_lists_final.csv>` (two CPU kernels
     `w15-glbanknp-cpu-p0/p1`; the cell is W1's bank cell, with the list sha256 pin, the bank slug and the list count
     substituted; the bank v1 notebooks build byte-identical);
   - passes gl_stock, gl_ft0 and gl_ft on the same inputs; `banknp-cpu-wait` fetches and writes
     `data/processed/glft/banknp/`.
3. Honest subset: run molecules of identity fold 0 or 1 (dmitriigluzdov identity folds): **n 95 (fold 0 47, fold 1
   48)**.
   - One GLACIER-ft column: the gf0 score for fold-0 molecules and the gf1 score for fold-1 molecules, nothing else.
   - Lists that GLACIER does not score (negative-only) stay in the set unchanged, as on bank v1. The
     positive-covered part is reported as information.

Rule (honest subset; arms at K 10, mlock q 0.5; D = DreaMS W 0.5). PASS needs all three of:
- (D + GLACIER-ft 0.5) minus (D + stock GLACIER 0.5): delta >= +0.010 and CI lower > 0;
- (D + GLACIER-ft 0.5) minus D alone: delta >= +0.010 and CI lower >= -0.002;
- rank-1 truths lost <= one third of rank-1 truths gained, against D alone.

What else counts:
- All 222 molecules, with GLACIER-ft partly trained on them: information only, never a pass.
- Anything else means the 12-08 kill of primary 4 stands. No dose retry.
- If PASS, the follow-up is W16's 3.1 "If PASS" block (decision by main).

## 4. What each outcome means for the finals (pre-registered)

The current plan: final 1 = the full DreaMS stack (fix-dreams-swapb-last family, src0 twin). Final 2 is open: the W
0.5 union-lock twin, or the DreaMS-free silver hold (swap + fix + swap-b).

- C2, DreaMS on top of the swap:
  - PASS or NEUTRAL: final 1 keeps DreaMS. If PASS, both finals may carry DreaMS.
  - HARM: flag. The NP judge then recommends that final 2 be the DreaMS-free hedge (silver hold), so that the two
    finals differ on the lever NP does not support. Final 1 changes only if the board read of the DreaMS arms is
    also non-positive (main).
- C3, SWAP-LAST + LIB-TAIL:
  - PASS or NEUTRAL: keep in final 1.
  - HARM: recommend final 1 without the swap-b-last pass (DreaMS + LIB-TAIL), as W2 5.1 did for primary 4.
- C4, union lock:
  - PASS, or NEUTRAL with rank-1 lost = 0: supports the union lock as the final-2 twin, or as a rider on final 1.
  - HARM: final 2 is not the union-lock twin.
- C1, swap: HARM is a flag only. The swap is in every candidate final, and the board read of #12 decides.
- P4R PASS: per W16 3.1 (the primary-4 arm takes the pre-reset commit; main decides). P4R FAIL: no change.
- None of these moves a threshold of another rule, and no arm is re-tuned on bank-np.

## 5. Results

### 5.1 DreaMS part (main, 12-08 09:28 UTC; logs/w15_np_eval_dreams.md, .json)

Run validity: n 222, never listed 1 (not in the frozen pool), no repeated metric keys. GLACIER part (P4R) pending
(w15-glbanknp-cpu-p0/p1 RUNNING); section 5.2 when it lands.

| comparison | reference | n | delta | 90% CI | rank 1 gained / lost | label |
|---|---|---|---|---|---|---|
| C1 swap | fork | 222 | -0.0046 | [-0.0113, -0.0001] | +0 / -2 | HARM |
| C2 swap-dreams | swap | 222 | -0.0320 | [-0.0533, -0.0112] | +8 / -19 | HARM |
| C3 SWAP-LAST ab6 + LIB-TAIL | swap-dreams | 222 | +0.0004 | [-0.0055, +0.0083] | +1 / -0 | NEUTRAL |
| C4 W 0.5 union lock | swap-dreams (mlock) | 222 | +0.0188 | [+0.0090, +0.0300] | +8 / -0 | PASS |

Section 4 applied (no threshold moved, nothing re-tuned):
- C2 HARM, and the board read of both DreaMS arms is non-positive (#15 0.509, #16 0.513 vs #12 0.531), so DreaMS
  leaves BOTH finals. This agrees with the board rule already applied at 09:20 (outside-vote family OFF).
- C3 NEUTRAL and C4 PASS are moot: both sit on top of the DreaMS RRF. The union lock only recovers part of the
  DreaMS loss (C2 + C4 is still about -0.013 vs swap).
- C1 HARM is a flag only: the board read decides, and #12 swap read 0.531 vs the fork's 0.527. The swap stays.

Calibration (the point of this judge):
- DreaMS RRF: bank v1 +0.017 [+0.007, +0.028]; bank-np -0.032 [-0.053, -0.011]; board -0.022. **The NP bank gets
  the sign and the size right where the drug-heavy bank v1 did not.**
- Swap: bank-np -0.0046 (2 rank-1 losses of 222); board +0.004. Small both ways; bank-np is not decisive for small
  changes, and its absolute level is far easier than the test (final MRR 0.854 vs board 0.53, see 1.5).
- Splits: the DreaMS harm is broad (GNPS-full held -0.042, ext-ref held -0.042, negative only -0.066, mass 246-439
  -0.018).

Per-stage table (information, inside the fork, on this easy NP bank): the largest rank-1 movers are the P5 tail
(cell 20: 16 rank-1 lost, MRR 0.894 -> 0.856), STRAT (cell 40: +14, 0.833 -> 0.885) and the cell before
submission_pre_rrf (cell 41: 10 lost, 0.885 -> 0.858). These are board-tuned public stages; they are leads for the
planner, not verdicts (stated bias 1.5: the bank is easier than the test and may favour the frozen rank 1).

### 5.2 P4R, GLACIER-ft as the second vote (main, 12-08 09:29 UTC; logs/w15_np_eval.md)

| subset | comparison | n | diff | 90% CI | rank 1 gained / lost | verdict |
|---|---|---|---|---|---|---|
| honest | (D + GLft) minus (D + stock GL) | 95 | +0.0045 | [-0.0197, +0.0283] | +3 / -3 | FAIL |
| honest | (D + GLft) minus D alone | 95 | -0.0014 | [-0.0288, +0.0246] | +2 / -4 | FAIL |
| all (information) | (D + GLft) minus (D + stock GL) | 222 | +0.0218 | [+0.0082, +0.0364] | +10 / -3 | information |
| all (information) | (D + GLft) minus D alone | 222 | +0.0263 | [+0.0078, +0.0458] | +14 / -6 | information |

P4R FAIL: the 12-08 kill of primary 4 stands, no dose retry (section 3). The all-molecule gain comes from molecules
GLACIER-ft partly trained on, which is why it never counts. Both P4R arms also sit on top of the DreaMS RRF, which C2
and the board have removed.

NP-JUDGE is complete. Its lasting product: an NP bank that matched the board on the one large outside-vote change
(DreaMS -0.032 vs board -0.022), where bank v1 had the wrong sign.

