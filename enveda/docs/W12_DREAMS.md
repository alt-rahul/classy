# W12: DreaMS-GINE list-wide RRF - optimism check, bank-day judge, runtime audit, arms

Agent W12, 2026-12-07. The lever is W2's (docs/W2_HJ_RRF.md): hukumjailer's fold-honest DreaMS-GINE (fold 0 +
fold 1) fused with the base order by reciprocal ranks. W2 owns `scripts/hj_cell.py`, `make_hjrrf.py` and
`eval_bank_hj.py`. W12 only imports them. Files of W12: `scripts/eval_dreams_pool.py` (nested CV),
`scripts/eval_dreams_bank.py` (bank-day judge), `scripts/make_dreams_arm.py` (arms + CPU timing kernel),
`tests/test_dreams_w12.py`. No third-party code ran on this machine.

## 0. Answer first

- **Optimism is small.** Nested CV (20 x 5 query-grouped folds; setting chosen on 4/5, scored on the held-out 1/5)
  against the in-sample best:
  - weight only: B1 +0.046 vs +0.046, B3 +0.017 vs +0.021;
  - weight x margin lock: B1 +0.048 vs +0.049, B3 +0.028 vs +0.028.
  - Per-stratum on/off switches (NP, undocumented, negative) never help: they are chosen in under 12% of the folds,
    and they cost up to 0.002 of nested MRR. Drop them.
- **The chosen setting: DreaMS-only, K 10, W 0.5, margin lock q 0.5 in the cell's runtime quantile mode**
  (HJ_MODE 'mlock', HJ_MLOCK_Q 0.5). On B3, the proxy closest to the fork:
  - all queries +0.022 [+0.015, +0.029];
  - documented NP +0.016 [+0.007, +0.025];
  - positive-mode NP +0.013 [+0.002, +0.025] (the most test-like stratum);
  - undocumented +0.035, negative mode +0.037;
  - B1: +0.035, NP +0.025.
  - W 0.5 free (primary 2) has the same overall gain but positive-mode NP only +0.006 [-0.007, +0.019].
  - W 1 free loses on NP on B3 (positive-mode NP -0.016).
  - Expected effect: bank v1 about +0.01 to +0.02 against the fork's lists, if the fork's e160 margin behaves like
    the base's own confidence (section 2.2). Board about +0.005 to +0.010: the fork is stronger than B3, and the
    gain shrinks with the base (W 0.5: +0.037 on B1, +0.021 on B3).
- **Margin-lock transfer: use the runtime quantile, not an absolute threshold.**
  - A threshold set at the median of the undocumented (drug-like) queries locks only 21% of the NP lists, not 50%.
    The NP lists are less confident.
  - At W 1 that brings the NP loss back: +0.005 with the transferred threshold vs +0.019 with the run's own
    quantile. At W 0.5 the transfer degrades only to the free result.
  - So: W 0.5, plus HJ_MLOCK_Q (W2 landed it at 17:10). The lock is read from `_C2_E160_STATE` as the mean z gap
    (rank 1 - rank 2) of the fork's six e160 scorers.
  - Caveat: on the pool, a margin built from the base's component scorers (the closest analogue of the e160 margin)
    makes the lock useless (+0.016 vs free +0.021). Bank v1 decides; the diagnostic is in section 3.
- **Runtime: safe; it cannot cost the submission.**
  - The cell refuses to start after 8.6 h. Its deadline is min(start + 1,800 s, 8.77 h). Every error restores
    submission.csv byte for byte. It sits after the swap cell in all three arms.
  - Cost: about 1-3 min on the T4. About 11 min on the CPU fallback (dg0 and dg1 only).
  - The open question is efficacy, not safety. If the fork reaches the swap cell after 8.6 h, the cell is a no-op
    on the board. Bank v1's per-cell timer answers this.
  - Adopted by W2: DreaMS-only runs import and score only dg0 / dg1, so the unused forward-MS2 models
    can no longer trip the shared deadline. The arms were rebuilt on that cell.
- **Arms built (not pushed)**, structure-validated and smoke-tested offline:
  - `dist/kaggle/dreams/casmi26-0527-swap-dreams.ipynb`;
  - `dist/kaggle/dreams/casmi26-0527-nlc-swap-dreams.ipynb`;
  - `dist/kaggle/dreams/casmi26-0527-swap-fix-dreams.ipynb`.
  - Every run also writes submission_hj_free.csv (W 0.5, no lock), so the bank can still choose free without
    another GPU run.
- Bank-day commands: section 5.

## 1. Nested CV on the OOF pool (task 1)

Data: W2's regenerated pool (1,045 queries, 32,497 rows; `oof_pool.parquet`, `q_meta.json`). The bases are rebuilt
exactly as W2's `eval_pool.py` does, and they reproduce his numbers:
- B1 0.5942, B3 0.6420;
- DreaMS W 0.5 free on B3: +0.0211;
- DreaMS W 1 free on B3: +0.0155.

List = base top 25. DreaMS channel = pool position (the pool order is the DreaMS-GINE score). Fusion = the cell's.
Command:

    python scripts/eval_dreams_pool.py <pool dir> --repeats 20 --boot 2000 --out <scratch>/nested.json

Grid (as briefed):
- W in {0.25, 0.5, 0.75, 1};
- lock share in {0, 25, 50, 75%};
- per-stratum switches on three disjoint groups: negative mode, positive documented NP, positive undocumented.
- The NP / undocumented split is a property of the truth, so it cannot be observed at test time. The "dep" family
  replaces it with "base top 1 in LOTUS / NPAtlas".

The lock threshold is the quantile of the margins of the queries the setting is chosen on. It is applied as an
absolute threshold to the held-out fold. Margins:
- z = base score gap rank 1 - rank 2, in within-list z units;
- sc = mean over the base's component scorers of z(rank 1) - z(rank 2), the analogue of the cell's e160 margin;
- raw = W2's raw gap.

### 1.1 Nested estimate vs in-sample best (MRR@25 delta, 90% CI by bootstrap over queries)

| family (settings) | B1 nested | B1 in-sample best | B3 nested | B3 in-sample best | B3 nested NP | B3 nested pos-NP |
|---|---|---|---|---|---|---|
| W (4) | +0.0455 [+0.032, +0.059] | +0.0461 (W 1) | +0.0170 [+0.008, +0.026] | +0.0211 (W 0.5) | +0.005 | -0.003 |
| W x lock, z margin (16) | +0.0475 [+0.035, +0.060] | +0.0489 (W 1, L 25) | +0.0275 [+0.018, +0.037] | +0.0280 (W 0.75, L 50) | +0.020 | +0.012 |
| W x lock, sc margin (16) | +0.0455 | +0.0461 | +0.0165 | +0.0211 | +0.004 | -0.004 |
| W x lock, raw margin (16) | +0.0436 | +0.0472 | +0.0298 | +0.0302 | +0.024 | +0.016 |
| W x lock x strata, truth strata (128) | +0.0475 | +0.0489 | +0.0255 | +0.0280 | +0.016 | +0.009 |
| W x lock x strata, deployable (128) | +0.0475 | +0.0489 | +0.0258 | +0.0280 | +0.017 | +0.009 |

Readings:
- Optimism (in-sample minus nested) is at most 0.004, so the pool numbers are not a selection artefact.
- Weight-only selection is the least stable on B3: it flips between W 0.5 and W 0.75. W 0.75 loses on NP, hence
  the nested NP of +0.005.
- The lock (z margin) adds about +0.010 on B3, nested, mostly on NP.
- The held-out locked share hits its target to within 0.001 on average (sd 0.035), when train and test come from
  the same distribution.

### 1.2 Fixed candidate settings, full pool (paired bootstrap 90%)

| setting | B1 all | B3 all | B3 NP (711) | B3 pos-NP (495) | B3 undoc (334) | B3 neg (316) | B3 rank 1 +/- |
|---|---|---|---|---|---|---|---|
| W 0.25 free | +0.018 | +0.010 [+0.006, +0.014] | +0.007 [+0.001, +0.012] | +0.006 [-0.001, +0.012] | +0.019 | +0.019 | +17 / -7 |
| W 0.5 free (primary 2) | +0.037 | +0.021 [+0.013, +0.029] | +0.012 [+0.001, +0.022] | +0.006 [-0.007, +0.019] | +0.041 | +0.046 | +53 / -28 |
| **W 0.5, lock 50% (z)** | +0.035 | **+0.022 [+0.015, +0.029]** | **+0.016 [+0.007, +0.025]** | **+0.013 [+0.002, +0.025]** | +0.035 | +0.037 | +40 / -14 |
| W 0.5, lock 50% (sc margin) | +0.028 | +0.016 [+0.009, +0.023] | +0.009 [-0.000, +0.019] | +0.002 [-0.009, +0.014] | +0.029 | +0.038 | +33 / -19 |
| W 0.75, lock 50% (z) | +0.043 | +0.028 [+0.018, +0.038] | +0.020 [+0.008, +0.033] | +0.013 [-0.002, +0.029] | +0.045 | +0.059 | |
| W 1, lock 50% (z), primary 3 | +0.045 | +0.026 [+0.015, +0.036] | +0.015 [+0.001, +0.030] | +0.010 [-0.007, +0.027] | +0.048 | +0.057 | +69 / -37 |
| W 1 free | +0.046 | +0.016 [+0.003, +0.028] | -0.004 [-0.021, +0.012] | -0.016 | +0.058 | +0.066 | +89 / -73 |

Choice: **W 0.5 with lock q 0.5.**
- It is the only setting whose lower bound is above 0 on every stratum of both bases, including positive-mode NP
  on B3.
- W 0.75 wins more overall but has a lower NP floor.
- The weight is W2's pre-registered 0.5. The lock share is the natural median. Both are fixed, not tuned, so the
  only selection is between 16 cells, and the nested gap of that family is 0.0005.
- K stays 10 (W2: K 5-20 moves results by at most 0.004).

## 2. Margin-lock transfer

### 2.1 Absolute thresholds do not transfer from a drug-like bank to an NP-heavy test

Pool analogue of "threshold from bank v1, applied to the test": the threshold is set at a quantile of the
undocumented queries' margins and applied to the documented-NP queries.

| margin, W, nominal lock | NP lists actually locked | NP delta, transferred threshold | NP delta, own quantile | NP delta, free |
|---|---|---|---|---|
| z, W 0.5, 50% | 21% | +0.0115 | +0.0177 | +0.0115 |
| z, W 1, 50% | 21% | +0.0055 [-0.011, +0.022] | +0.0186 | -0.0044 |
| raw, W 1, 50% | 21% | +0.0057 | +0.0235 | -0.0044 |
| sc, W 1, 50% | 26% | -0.0006 | +0.0050 | -0.0044 |

(B3 base. On B1 the same pattern is milder.)
- NP lists carry smaller base margins, so a bank-derived HJ_MLOCK_THR locks far fewer test lists than intended.
- The runtime quantile (HJ_MLOCK_Q) is self-normalising: it locks the intended share in every run.
- At W 0.5, even the worst case (no list locked) equals the free result. That is a second reason for W 0.5.

### 2.2 Which margin the cell reads

`_hj_fork_margin` = the mean over the six e160 scorers of `_C2_E160_STATE` (v10, v9, cp, v11, ice, gl) of
z(rank 1) - z(rank 2) within the final list. It is 0 where no scorer scores both candidates.

On the pool, the lock works when the margin is the base's own confidence:
- the base's top-1 rate is 0.74 in the high-z half vs 0.32 in the low half;
- DreaMS's rank-1 changes are +13 / -14 in the high-z half and +40 / -14 in the low half.

It does not help with the component-scorer margin "sc": top-1 0.65 vs 0.41, and the changes it blocks are good
ones (+20 / -9).

The fork's final order is driven by the e160 fusion of exactly these six scorers, so its e160 margin should sit
nearer z than sc. Bank v1 measures it directly (`eval_dreams_bank.py`, section "lock"):
- the fork's top-1 rate by margin quintile;
- the W 0.5 free rank-1 gains / losses in the high and low margin halves.

Lock rule on bank day:
- keep mlock q 0.5 if the high half's changes are net-negative or flat, and hj_dreams_w05_mlock50 is not below
  hj_dreams_w05 on all and npq;
- else submit the same run's submission_hj_free.csv.

## 3. Bank-day judge (task 2)

`scripts/eval_dreams_bank.py BANK_DIR HJ_SCORES` uses W2's fusion (`eval_bank_hj.fuse_all` -> `hj_cell._hj_list`)
and `eval_bank_all.judge`.
- Inputs: the bank v1 output and W2's CPU bank-scoring output (`w2-hjbank-cpu`, which writes the dg0 and dg1
  columns, so W12 pushes nothing of its own).
- Splits: all / npq (NP_Score top quarter, W2's definition, carries the NP clause) / np (np_like, in_np or a
  natural class tag) / drug / neg (any negative spectrum) / pos / lib / nonlib.
- Base: the fork's final lists, and the deployed stack (bank_lists_final.csv: fork, NLC, swap) judged against
  itself.
- Rule column: delta >= +0.005, CI above 0, npq lower bound >= -0.005.
- Sections:
  - folds: dg0 / dg1 / mean of both, standalone and as the W 0.5 RRF partner, paired ensemble - single-fold
    differences, and fold agreement (Spearman, top-1);
  - arms: the robust setting, W 0.5 lock q 0.25, W 0.25, and W2's three primaries;
  - lock diagnostics;
  - runtime (bank_stage_times.json: elapsed at the swap cell, room before 8.6 h; W2's CPU scoring audit).
- W2's `eval_bank_hj.py` remains the formal verdict for the primaries. It contains the robust setting too, as
  `hj_dreams_w05_mlock50`.

## 4. Runtime and fail-closed audit (task 3)

Placement (validated by `make_dreams_arm.structure`):

| arm | cells | order at the end |
|---|---|---|
| swap-dreams | 42 | STRAT 38, swap 39, **DreaMS 40**, proof 41 |
| nlc-swap-dreams | 43 | proof 39, NLC 40, swap 41, **DreaMS 42** (last) |
| swap-fix-dreams | 44 | swap 40, dedup 41, **DreaMS 42**, proof 43 (after dedup, so it cannot eat the dedup's 8.90 h guard; a permutation cannot bring a duplicate back) |

Guards (the cell's own, `hj_cell.py`):
- start refused after HJ_SESSION_END_S = 8.6 h (NB_T0 is set in cell 2);
- deadline min(start + HJ_BUDGET_S 1,800 s, NB_T0 + 8.6 h + 600 s), checked per 256-molecule batch and per list;
- any exception, missing model or source hash, family coverage under 50%, missing e160 export (mlock) or deadline:
  submission.csv restored from the in-memory snapshot, byte-identical;
- the scoring rerun never raises; the commit (12 smoke lists, library guard lifted) raises, so a broken arm errors
  at commit time.
- The fork's earlier guards (P5_TAIL_SESSION_S 8.0 h, FR325_SESSION_S 8.2 h, APRIOR 8.65 h, UNIQ 8.75 h, NPX 8.72 h,
  E180X 8.80 h, swap start 8.80 h / abort 8.90 h) all act before the cell. The cell's 8.6 h start guard is the
  strictest of the tail.

Worst case:
- The cell ends by about 8.77 h, plus one unguarded step (featurisation of all list SMILES, about 40 s, or one
  batch). That leaves over 10 min for the proof cell, W10's dedup (its own abort at 8.95 h) and Kaggle's notebook
  render. A slow or failed DreaMS step leaves the fork's lists untouched and never costs the submission.

Cost on 400 molecules / about 1,300 spectra / 25 candidates (about 10,000 unique SMILES):
- From W2's CPU kernel w2-hjcell-cpu v2 (400 lists, 301 unique SMILES): dg 165-170 s per model, fw 17 s.
- 12 lists / 300 SMILES: dg 9 s, so about 14 ms per SMILES for molecule encoding, including the model load.
- Featurisation: 4 ms per SMILES.
- CPU fallback for 10,000 SMILES: featurise 40 s + 2 x (165 + 140) s DreaMS = about 11 min, within the 30 min
  budget. (Before W2's patch the unused forward models were scored too: about 13 min.)
- T4 with fp16: about 1-3 min, most of it RDKit featurisation.
- The CPU timing kernel `w12-dreams-cpu` (private, no GPU) measures the 10,000-SMILES case: section 4.1.

Findings for W2 (sent 17:20; his file, his call):
1. Adopted by W2. DreaMS-only families used to import and score fw0 / fw1 as well, because `_hj_import`
   needed forward_ms2_model.py. Now `_hj_score` scores only the models named in HJ_FAMILIES, and
   `_hj_needed_modules` imports forward_ms2_model only for an fw model.
2. Open, optional: a deadline check inside `_hj_featurize` (every 500 SMILES), the one unguarded loop.

Neither is needed for safety; both are efficiency.

Efficacy risk: if the hidden-test rerun reaches the swap cell after 8.6 h, the cell skips and the arm equals its
base. Read `runtime.swap_end_h` from the bank judge. If it is above about 8.3 h, ask main to raise
HJ_SESSION_END_S to 8.75 h (the cell's deadline would then cap at 8.92 h, still under the 9 h limit with the cell
taking 1-3 min on GPU).

### 4.1 CPU timing kernel

`python scripts/make_dreams_arm.py cpu-push` / `cpu-fetch` (`w12-dreams-cpu`):
- the arms' exact settings, budget raised to 2 h;
- 400 visible-test molecules x 25 distinct train SMILES;
- a synthetic two-scorer e160 export, so that the quantile lock runs.

Status: not confirmed. Kaggle answered HTTP 429 to the push (about 17:17) and to every status check up to 17:34, so it
is unknown whether the kernel was saved. It was not re-pushed. If it exists, `cpu-fetch` reads its timing (it
embeds the cell from before W2's patch, so it also times fw0 / fw1). The same ground is covered by W2's
w2-hjcell-cpu v3 run C (DreaMS-only, W 0.5, mlock q 0.5, 400 lists) and by W2's bank-scoring kernel (real bank
SMILES, per-model seconds in `hj_bank_audit.json`, read by the bank judge's `runtime` block).

The Kaggle commands of `make_dreams_arm.py` (push, fetch, check, cpu-push, cpu-fetch) now wait 180 s after an HTTP
429 before retrying.

## 5. Bank-day commands (bank v1 lands about 00:30-01:00 UTC 12-08)

    # 1. W2's CPU bank scoring (W2 owns the push; CPU, no lease), then fetch (adds mkey)
    python scripts/make_hjrrf.py push --arm bank --wait --fetch
    # 2. W2's formal verdict on the primaries (+ hj_dreams_w05_mlock50 = the W12 setting)
    python scripts/eval_bank_hj.py dist/kaggle/output/casmi26-0527-bank-v1_v1 \
        dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --md dist/kaggle/output/bank_hj_v1.md
    # 3. W12 judge: folds, robust setting, NP / drug / neg / lib splits, lock diagnostics, runtime
    python scripts/eval_dreams_bank.py dist/kaggle/output/casmi26-0527-bank-v1_v1 \
        dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet --md dist/kaggle/output/w12_dreams_bank_v1.md
    # 4. only if main approves after the verdict (GPU lease protocol inside)
    python scripts/make_dreams_arm.py push --arm swap --after-verdict --wait --fetch

Use `w2-hjbank-cpu_<tag>` with the tag the fetch prints.

Reading order:
1. W2's decision block for the primaries.
2. `w12_dreams_w05_mlock_q50` row "all" and "npq" against the rule.
3. `lock` (section 2.2 rule): mlock or the free file.
4. `folds`: if one fold alone beats the ensemble by more than its CI, report it. The arms keep the ensemble
   (the cell has no single-fold switch and W2 owns it).
5. `runtime.swap_end_h` (section 4).

## 6. Reproduce

    python scripts/eval_dreams_pool.py <scratch>/w2hj/dlpool/w2-hjpool-cpu/phase4_meta_bundle --repeats 20
    python scripts/make_dreams_arm.py validate --arm all     # build + structure + offline smoke of the 3 arms
    python -m pytest -q tests/test_dreams_w12.py

## 7. Our own DreaMS-GINE weights (finals eligibility; added 12-07 evening)

### 7.0 Answer first

- **The cheapest fully owned chain has two stages, about 5.5 T4 hours:**
  - stage A: DreaMS SSL checkpoint to the isomer-hardened dual encoder (the author's v3 recipe, 2.9 h);
  - stage B: the GINE graph tower on top (2.6 h).
  - The author's fold-0 chain has one more stage (SSL, then v1 multi-FP, then v2, then GINE; 7.3 h). The fold-1
    chain shows that the v3 recipe goes from SSL in one stage, so v1 and v2 are not needed.
- **Is a final stage warm-started from the author's public isomer-hardened checkpoint enough?**
  - Yes for eligibility, by the host ruling of 11-22: public checkpoints may be used if training code and permitted
    data exist, and results only need to reproduce within a reasonable delta. Every link of the author's chain is
    public, complete and NIST-free (docs/W2_HJ_RRF.md section 2).
  - The residual risk is the dependency itself. If the author deletes or changes the v3 kernel, its provenance
    rests on our re-running stage A anyway.
  - Running from SSL costs 2.9 h more and removes the dependency. DreaMS SSL is host-approved. **Recommendation for
    the finals: the full chain from SSL.**
- **Notebooks built, validated offline, not pushed.** The author's setup and source cells are carried byte for byte
  (pinned by sha256). Only the run arguments change. The full-train GINE job patches 5 trainer lines in-kernel.
  All are in `dist/kaggle/dg_train/`.
- **Judge:** the same `scripts/eval_dreams_bank.py` on the fork's bank v1 lists, with `--extra` for our models. Our
  model is paired against the published fold ensemble (dg0 + dg1) in the robust setting. Pre-registered rule
  `OWN_RULE`: use ours if it ties or beats.
- **GPU plan:**
  - Before the 12-12 reset, if main can spare 2.6 of the about 5 h left: `gine-full-hj`. This gives the early bank
    answer to "full train vs fold ensemble".
  - After the reset: `v3-full` then `gine-full`, 5.5 h of the 30 h. Optionally `gine-f1` as the equivalence check
    (2.6 h).

### 7.1 The chain (static reading; author's logs)

| stage | author kernel (version) | from | held out | wall s (author) | T4 h with prepare and start-up |
|---|---|---|---|---|---|
| v1 multi-FP dual encoder | casmi26-dreams-v1-multifp-dual-encoder | SSL | fold 0 | 6,317 | 2.0 (fold-0 chain only) |
| v2 isomer-hardened | casmi26-dreams-v2-isomer-hardened-dual-encoder (1) | v1 | fold 0 | 8,895 | 2.7 (fold-0 chain only) |
| **v3 isomer-hardened (stage A)** | casmi26-dreams-v3-fold1-isomer-hardened (1) | **SSL** | fold 1 | 9,447 | **2.9** (T4 x2, DataParallel) |
| **GINE (stage B)** | casmi26-dreams-gine-fold0 (2) / -fold1 (4) | v2 / v3 | fold 0 / 1 | 8,560 / 8,479 | **2.6** (one T4 of two) |

Notes:
- Prepare takes about 610 s per stage: the 4,263-bit fingerprints for 275,562 structures and 2,390,383 spectra.
- The step count is fixed (400 steps x batch 128 x accumulation 2 per epoch), so a full-train run costs the same as a
  fold run.
- These are session hours, assuming the quota charges a T4 x2 session like any GPU session. Check the quota bar
  after the first run.
- Published validation (2,000 fold-k NP queries, combined score):
  - v3 0.5845;
  - GINE fold 0 0.6427 and fold 1 0.6296, both from the SWA winner;
  - epoch 0 of GINE (the warm start alone) 0.624 on 600 queries.

### 7.2 Jobs (`scripts/make_dg_train.py`)

| job | slug | stage | source notebook | warm start | held out | bank key |
|---|---|---|---|---|---|---|
| v3-full | casmi26-w12-dg-v3-full | A | v3 fold-1 (run cells: val_fold -1, version w12_dreams_v3_full) | DreaMS SSL | nothing | - |
| v3-f1 | casmi26-w12-dg-v3-f1 | A | v3 fold-1, verbatim | DreaMS SSL | fold 1 | - |
| gine-full | casmi26-w12-dg-gine-full | B | GINE fold-1 + full patch | our v3-full | nothing | dgF |
| gine-full-hj | casmi26-w12-dg-gine-full-hj | B | GINE fold-1 + full patch | author's v3 fold 1 | nothing | dgH |
| gine-f0 | casmi26-w12-dg-gine-f0 | B | GINE fold-0, verbatim | author's v2 | fold 0 | dgR0 |
| gine-f1 | casmi26-w12-dg-gine-f1 | B | GINE fold-1, verbatim | author's v3 fold 1 | fold 1 | dgR1 |
| gine-f1-own | casmi26-w12-dg-gine-f1-own | B | GINE fold-1, verbatim | our v3-f1 | fold 1 | dgS1 |

- Machine and sources:
  - T4 x2, private, internet off;
  - the fork's docker image, which the author's kernels also ran on;
  - the author's data sources: competition, dmitriigluzdov identity folds / NP knowledge table / NP panel, the
    RDKit wheel, and for stage A the DreaMS SSL dataset (sha256 checked in-kernel).
- Slugs start with `casmi`, so `scripts/gpu_slots.py` counts them.
- `push` refuses without `--after-verdict`, waits for a GPU slot and writes the lease (185 / 170 min).
- A stage-B job on our own stage A refuses to push until that kernel is COMPLETE.
- "Nothing held out" is literal, except what the author's prepare step always drops: the 250 np-examples panel
  structures, and NIST-tagged rows (there are none).
- The full-train patch (`FULL_PATCH`; each anchor is asserted once in-kernel, and the result must compile) changes:
  1. the version string;
  2. val_identity_fold to -1;
  3. the output directory (unique, so that our models never collide with the published ones in the cell's
     directory search);
  4. the validation set. Without a held-out fold the trainer's val set is empty and its assert stops the run.
     A fixed in-sample monitor of 2,000 NP spectra replaces it; it prints a learning curve and decides nothing.
  5. the final weights: always the SWA average of epochs 12-16, which was the author's winner on both folds.
- Stage A full needs no trainer patch: `main({'val_identity_fold': -1})` gives an empty validation set, which the v3
  trainer handles, and SWA wins.
- Offline checks (`validate`; the author's code is parsed, never run):
  - notebook sha256 pins;
  - the three model modules the source cell writes equal `scripts/hj_cell.py` `_HJ_CODE_PINS`, so the cell accepts
    our output directories;
  - setup and source cells are identical to the author's;
  - the patch applies and parses;
  - our cells compile.
- The author's em-dashes are kept in the payload and stored as JSON escapes.
- Tests: `tests/test_dreams_w12.py` (9 pass).

### 7.3 Validation on bank v1 (task 3)

Bank v1 is outside train (out-of-train molecules), so a full-train model is judged as honestly there as the two
fold models. The judge is the one already pre-registered:
- the fork's final bank lists;
- the robust setting (K 10, W 0.5, mlock q 0.5);
- splits all / npq / NP / drug / negative / library.

`--extra` adds, per model of ours:
- the model alone and in RRF, paired against dg0 + dg1;
- the robust arm with our model alone, and with our model joined to dg0 + dg1;
- for a reproduction, the pairing against its published twin (dgR0 with dg0, dgR1 and dgS1 with dg1).

Rule (`OWN_RULE`, fixed now): ours replaces the fold ensemble when its robust arm, paired against the robust arm
with dg0 + dg1, has:
- delta >= -0.002 over all molecules;
- 90% CI lower bound >= -0.010;
- npq delta >= -0.005.

Equivalence of a reproduction: the paired standalone delta against its twin has a 90% CI containing 0, and the
reproduction's own fold validation is within about 0.01 of the author's (0.6427 / 0.6296).

Commands (tags: use the ones `fetch` prints):

    # each training run (GPU; only after the verdict and main's go)
    python scripts/make_dg_train.py push --job gine-full-hj --after-verdict --wait --fetch
    python scripts/make_dg_train.py push --job v3-full --after-verdict --wait --fetch
    python scripts/make_dg_train.py push --job gine-full --after-verdict --wait --fetch
    # CPU bank scoring of our models (no lease; about 5 min per model): pins = sha256 of the fetched config.json
    python scripts/make_dg_train.py bank-push --jobs gine-full,gine-full-hj --tags v1,v1 --wait --fetch
    # judge: W2's published-fold scores + ours, on the fork's bank lists
    python scripts/eval_dreams_bank.py dist/kaggle/output/casmi26-0527-bank-v1_v1 \
        dist/kaggle/output/w2-hjbank-cpu_v1/hj_bank_scores.parquet \
        --extra dist/kaggle/output/w12-dgown-bank-cpu_v1/hj_bank_scores.parquet \
        --md dist/kaggle/output/w12_dgown_bank_v1.md

A reproduction and `gine-f1-own` share a directory name and config, so they cannot be scored in the same kernel
(`bank_models` refuses).

### 7.4 GPU plan

| when | job | T4 h | purpose |
|---|---|---|---|
| after the verdict, before the 12-12 reset (about 5 h left), only if main does not need them for board arms | gine-full-hj | 2.6 | early answer: does a full-train GINE stage tie or beat dg0 + dg1 on bank v1 |
| 12-12 after the reset | v3-full, then gine-full | 2.9 + 2.6 | fully owned weights from DreaMS SSL |
| 12-12 / 12-13, optional | gine-f1 | 2.6 | equivalence with the published fold 1 (if we want it on record) |
| each | bank-push (CPU) | 0 | bank scores for the judge |

- Total after the reset: 5.5 h, or 8.1 h with the equivalence run, of 30 h.
- If `dgF` gets the verdict 'ours', the finals arm uses it in place of dg0 + dg1, with the same cell and setting.
  The arm builder mounts our gine-full kernel instead of the author's and declares `HJ_MODEL_DIRS['dgF']`, plus the
  dgF pin (sha256 of the fetched config.json), injected between the cell body and the call. This needs no change
  to W2's file; I will tell W2 when it is built.
- If 'fold ensemble': keep dg0 + dg1. Our run then still documents that the published chain reproduces.
- Two seeds of the full-train run (another 2.6 h each) are the next lever only if dgF ties narrowly.
