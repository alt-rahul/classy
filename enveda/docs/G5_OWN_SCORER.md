# G5: can we train our OWN NP-competent candidate scorer by 12-11 18:00 UTC?

Agent G5, gold-hunt wave, 2026-12-08. Local CPU only so far: no Kaggle push, no submission, no third-party code
executed locally, no `pc_src_mask` / `src_mask` read, no NIST data beyond what `train.parquet` holds (it holds none,
W2 section 2). Script: `scripts/g5_own_scorer.py` (own file).

**Section 1 (the gates) was written and committed before any number of our own scorers on bank-np was computed.**
Reference numbers of other scorers (DreaMS, the fork's six, GLACIER-ft) were computed first, because they define the
bar. Results go in section 3 onward; the gates do not change after they are seen.

## 1. Pre-registered gates

### 1.1 The instrument (feasibility read, step 1)

- Lists: the fork's lists on bank-np (`dist/kaggle/output/casmi26-0527-bank-np_v1`, base `submission_pre_rrf.csv`
  via `eval_bank_all.load_bank`, 222 run molecules, `keep_ext_ref=True`), top 25, metric key = `casmi.metric.mkey`.
- Set: the non-library lists (library_max < 0.825) whose top 25 holds the truth: **n 198**. This is exactly the set
  of the DreaMS read in docs/FABLE_PLAN_1208.md section 1 (DreaMS top 1 0.101, in-list MRR 0.289), reproduced
  below with the same code.
- Metric: the truth's rank among the 25 candidates when they are sorted by the scorer alone (ties broken by list
  position, duplicates of a metric key collapsed): in-list top 1, in-list MRR, top 3; plus "fork wrong, truth
  listed: scorer puts the truth first" and "fork right: scorer puts the truth at 3 or lower".
- Honesty: a scorer counts only on molecules it never trained on. Every scorer of ours read here was trained on a
  bundle that excludes all 6,454 holdout_v1 InChIKey14 (all spectra of those structures, every library), and the
  holdout contains all 265 bank-np exclusion keys (checked: 265 / 265, and 222 / 222 run truths). So all 222
  molecules are honest for our scorers. Strata: the honest-95 subset (W15 section 3) for comparison with
  GLACIER-ft.

### 1.2 Reference levels (computed before this section was written; `logs/g5/ref_inlist.txt`)

| scorer | honest on bank-np? | n | in-list top 1 | in-list MRR | top 3 | fork wrong: truth first | fork right: truth at >= 3 |
|---|---|---|---|---|---|---|---|
| random order | - | 198 | 0.040 | 0.149 | 0.111 | 0.027 | 0.925 |
| DreaMS-GINE (dg0 + dg1) | yes (panel keys excluded) | 198 | **0.101** | **0.289** | 0.333 | 0.054 | 0.745 |
| v11 (jnliang) | unknown, likely not | 198 | 0.141 | 0.332 | 0.404 | 0.135 | 0.727 |
| CrossPhys (jnliang) | unknown, likely not | 198 | 0.242 | 0.439 | 0.510 | 0.189 | 0.590 |
| stock ICEBERG (MassSpecGym) | unknown (MSG holds public NP spectra) | 173 | 0.451 | 0.595 | 0.665 | 0.258 | 0.380 |
| stock GLACIER (MassSpecGym) | unknown | 180 | 0.444 | 0.604 | 0.706 | 0.375 | 0.365 |
| v10 (jnliang) | unknown, likely not | 198 | 0.525 | 0.681 | 0.798 | 0.459 | 0.280 |
| v9 (jnliang) | unknown, likely not | 198 | 0.646 | 0.761 | 0.833 | 0.541 | 0.193 |
| GLACIER-ft, honest fold only (honest 95) | yes | 75 | 0.293 | 0.509 | 0.680 | 0.333 | 0.429 |
| stock GLACIER on the same honest 95 | unknown | 75 | 0.373 | 0.536 | 0.600 | 0.333 | 0.460 |
| DreaMS on the honest 95 | yes | 80 | 0.088 | 0.266 | 0.312 | 0.000 | 0.776 |
| the fork's own order | leak-inflated | 198 | 0.813 | - | - | - | - |

Reading before any own number: the one honest timsTOF-trained scorer that is not DreaMS (GLACIER-ft on its own fold)
sits at top 1 0.29 / MRR 0.51; the same checkpoint on molecules it trained on reads about 0.10 higher. Scorers whose
honesty is unknown read 0.44 to 0.65.

### 1.3 Gate A: feasibility (decides whether to iterate; task step 2)

An own scorer **passes A** if, on the n 198 set: in-list **top 1 >= 0.25 and in-list MRR >= 0.45** (2.5 x DreaMS's
top 1; about the honest GLACIER-ft level). Otherwise it is "no NP signal above DreaMS" for the pivot rule.
- If no own scorer, existing or trained before 12-10 12:00 UTC, passes A: KILL (pivot rule of the brief).
- Passing A is necessary, not sufficient: it says the scorer separates NP isomers; it does not say it adds to the
  fork, whose own order is leak-inflated on this bank (0.813 top 1).

### 1.4 Gate B: the judge (decides whether an arm is built; task step 3)

Arms are replayed through the exact e160 -> STRAT -> NLC -> swap chain of docs/W20_DROPIN_PARITY.md 1.2 (or, for a
post-STRAT cell, on `bank_lists_fork.csv` and then NLC + swap), on all 222 molecules (all honest for our scorer).
- **PASS**: delta MRR@25 > 0 against the same chain without our scorer, paired bootstrap 90% CI lower bound > 0
  (5,000 resamples, seed 0, `eval_bank_all.boot_ci`), and rank-1 truths lost <= gained.
- Anything else: no arm. No re-tuning on bank-np after the first read of an arm family; at most three arm shapes
  are read, all named here before the read:
  1. **rider-e160**: our scorer as a seventh z-scored term in e160 step 6 (ranks 2-25, same-formula groups, rank 1
     locked), weight 0.15 (the other weights unchanged);
  2. **tail-rrf**: post-STRAT, ranks 2-25 only (rank 1 locked), k = 10 RRF of list position and our scorer's rank,
     weight 0.5, non-library lists only;
  3. **open-mlock**: post-STRAT, k = 10 RRF with rank 1 open, weight 0.5, kept rank 1 on the half of the lists
     with the largest e160 margin (the hj_cell mlock q 0.5), non-library lists only.
- Information only: per stratum (weak / non-weak, positive-only / both / negative-only, honest 95).
- **Scorer judged (fixed 12-08 19:05 UTC, after gate A, before any gate-B number):** `enc_e1fc_bern` (the shipped
  R4 encoder `models/encoder/v1`, already a Kaggle dataset with its training code in `src/casmi/encoder.py`; Bernoulli
  log-likelihood of the candidate's Morgan bits under the predicted fingerprint, instrument token tta). It is the
  best gate-A top 1 of the shipped model; chosen on the bank among 4 variants of one model, so a mild selection.
  `enc_e2id_fpcos` and `enc_e1fc_fpcos` are judged as information only.

### 1.5 Round 2 (written 12-08 19:15 UTC, after the round-1 gate-B read of `enc_e1fc_bern`, before any round-2 read)

Round 1 read NEUTRAL on all three arms (section 3). An information-only power read (section 3.3) puts the gate-B bar
on bank-np near in-list top 1 0.5 / MRR 0.65, and an in-list read (gate A instrument, information) shows that our
encoder adds to the stock forward pair: z(GLACIER) + z(ICEBERG) 0.510 / 0.655, plus z(enc_e1fc_bern) 0.576 / 0.689.
One more scorer is judged, with a control that isolates the encoder's part:
- **combo** = within-list z(enc_e1fc_bern) + z(stock GLACIER) + z(stock ICEBERG) (the kernel's own e160 scores of
  GLACIER and ICEBERG, `bank_e160_state.json`; a scorer with fewer than 2 scored candidates in a list is left out of
  that list; unscored candidates z 0).
- **control** = z(stock GLACIER) + z(stock ICEBERG), same rules.
- Arms: **tail-rrf** and **open-mlock** only, exactly as in 1.4 (the e160 rider would count GLACIER and ICEBERG twice).
- **PASS (per arm) needs both**: (1) gate B of 1.4 against the fork chain (delta > 0, CI lower > 0, rank-1 lost <=
  gained), and (2) combo arm minus control arm on the same lists: delta > 0, CI lower > 0, rank-1 lost <= gained.
  (2) is the deciding part: GLACIER / ICEBERG honesty on the np-examples is unknown (MassSpecGym holds public NP
  spectra), so (1) alone could pass on their leak; (2) cancels it.
- Nothing else is read in round 2. If both arms fail, the verdict is final for this wave.

## 2. Plan

1. Feasibility read of the own scorers we already hold, all trained without the holdout (cheapest test of the
   idea, zero training): the R4 contrastive encoder (e1 focal_con, shipped v1), its two E2 variants (fc_instdrop,
   fc_instdrop_np) with the score variants con / fpcos / bern / z(con)+z(fpcos); the X3 forward model
   (`models/fwd/v1`); and MetFrag-lite (`casmi.fragments`, training-free).
2. Only if one passes A by a wide margin (or comes close with a clear lever), a fold-honest fine-tune that adds the
   np-examples (identity folds) and is scored on its held-out fold.
3. Only if gate B passes: the arm, as an e160 rider or a post-STRAT cell on a src0 fast-commit arm
   (`scripts/make_fast.py` patterns), GPU only after the 12-12 reset, under a lease.

## 3. Results

(pending)
