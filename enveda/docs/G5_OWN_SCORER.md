# G5: can we train our OWN NP-competent candidate scorer by 12-11 18:00 UTC?

Agent G5, gold-hunt wave, 2026-12-08. Local CPU only so far: no Kaggle push, no submission, no third-party code
executed locally, no `pc_src_mask` / `src_mask` read, no NIST data beyond what `train.parquet` holds (it holds none,
W2 section 2). Script: `scripts/g5_own_scorer.py` (own file).

**Section 1 (the gates) was written and committed before any number of our own scorers on bank-np was computed.**
Reference numbers of other scorers (DreaMS, the fork's six, GLACIER-ft) were computed first, because they define the
bar. Results go in section 3 onward; the gates do not change after they are seen.

## 0. Answer first (12-08 19:20 UTC)

- **We already own an NP-competent scorer, and it is about 3 times DreaMS on NP lists.** The R4 encoder's
  fingerprint head (`models/encoder/v1`, our code, trained without any bank-np structure) ranks the truth first on
  **0.33** of the 198 bank-np fork lists that hold it (in-list MRR **0.49**), against DreaMS-GINE 0.10 / 0.29 and
  random 0.04 / 0.15. Controls are at random level (the molecule's own spectrum replaced by the mean of the others,
  or by the nearest-mass molecule: 0.02-0.06), so this is spectral evidence, not a structure prior. **Gate A: PASS.**
- **It does not add to the fork. Gate B: FAIL on every pre-registered arm** (6 reads, all 222 molecules honest for
  it): e160 rider -0.0001, tail RRF (rank 1 locked) +0.0001, open RRF with margin lock -0.005 (+6 / -8); round 2,
  encoder + stock GLACIER + ICEBERG as one outside vote against the GLACIER + ICEBERG vote alone: tail +0.0004
  [-0.004, +0.005], open **-0.009 [-0.020, +0.002], rank 1 +2 / -6**. Adding our encoder to the forward pair raises
  in-list top 1 from 0.51 to 0.58 but makes the open vote worse on the lists.
- **The bar is out of reach by 12-11.** Power read (information): the gate-B bar on bank-np sits near in-list
  top 1 0.5 / MRR 0.65 for a stand-alone vote (oracle-boosted encoder at 0.54 / 0.67 passes; stock GLACIER and
  ICEBERG at 0.44-0.45 do not). That is +0.17 to +0.2 of top 1 above our best own scorer. A fold-honest fine-tune on
  the np-examples is bounded well below that: the whole effect of having TRAINED on the molecules is about +0.10 of
  top 1 for GLACIER-ft (0.29 honest fold vs 0.39-0.40 seen); our three encoder variants sit within 0.03 of each
  other; the X3 forward model is 0.22, MetFrag-lite 0.11.
- **Verdict: KILL for this wave** (no arm built, nothing pushed, no GPU or TPU used). The pivot rule's condition
  (no NP signal above DreaMS) did not trigger, gate B did: the brief's "beat the fork on honest bank-np" cannot be met
  by any own scorer we can have by 12-11, and even a stronger combined vote loses to its own control.
- Two by-products for main, information only (not verdicts, not re-tuned): (1) on bank-np the encoder is the
  strongest honest NP in-list scorer we own (honest-95: 0.39 / 0.54, above honest GLACIER-ft 0.29 / 0.51); (2) the
  stock GLACIER + ICEBERG pair as an outside open vote with the q 0.5 margin lock read +0.013 [-0.001, +0.029]
  (+10 / -4; weak lists +0.029 [+0.006, +0.055]) against the fork chain. Their honesty on the np-examples is unknown
  and this is the W4 family (#11 read -0.004 on the board), so it is a lead at most, not a lever.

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
- **Scorer judged (committed 12-08 19:01 UTC, after gate A, before any gate-B number):** `enc_e1fc_bern` (the shipped
  R4 encoder `models/encoder/v1`, already a Kaggle dataset with its training code in `src/casmi/encoder.py`; Bernoulli
  log-likelihood of the candidate's Morgan bits under the predicted fingerprint, instrument token tta). It is the
  best gate-A top 1 of the shipped model; chosen on the bank among 4 variants of one model, so a mild selection.
  `enc_e2id_fpcos` and `enc_e1fc_fpcos` are judged as information only.

### 1.5 Round 2 (committed 12-08 19:05 UTC, after the round-1 gate-B read of `enc_e1fc_bern`, before any round-2 read)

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

## 3. Results (12-08 19:20 UTC)

All numbers come from `scripts/g5_own_scorer.py` (commands `score-encoder`, `score-fwd`, `score-frag`, `inlist`,
`judge`, `power`, `round2`). The logs are in `logs/g5/` (`inlist.json`, `judge_e1fc_bern.json`, `power.json`,
`round2.json`); the score tables are in `data/processed/g5/`. Honesty check (`honesty_check()`): the encoder bundle,
the X3 forward model and MetFrag-lite excluded every holdout_v1 ik14 and mkey (6,454). The holdout covers all 265
bank-np exclusion keys and all 222 run truths, so **all 222 molecules are honest for our scorers**. Only the
fork's own scorers are leak-inflated.

### 3.1 Gate A (in-list, n 198 non-library lists with the truth in the top 25)

| scorer | top 1 | MRR | note |
|---|---|---|---|
| random | 0.040 | 0.149 | expectation |
| DreaMS-GINE (the brief's reference) | 0.101 | 0.289 | |
| MetFrag-lite `frag_score` | 0.106 | 0.257 | training-free |
| X3 fwd, measured instrument, 10 mDa | 0.222 | 0.382 | best of the 6 fwd variants (others 0.14-0.19 / 0.32-0.38) |
| encoder e1 focal_con, `con` (tower cosine) | about 0.20 | about 0.41 | the con variants of all three encoders |
| encoder e2np, `bern` | 0.308 | 0.479 | |
| encoder e2id, `bern` | 0.308 | 0.489 | |
| encoder e1fc, `fpcos` | 0.293 | 0.489 | |
| encoder e2id, `fpcos` | 0.318 | 0.504 | |
| **encoder e1fc, `bern` (the judged scorer)** | **0.328** | **0.491** | top 3 0.551 |
| encoder controls (`_prior`, `_swap`) | 0.015-0.061 | about 0.15 | random level: the signal is spectral |
| *fork, own order (leak-inflated)* | *0.813* | | *the reference the arms must beat* |
| *fork v9 / v10* | *0.646 / 0.525* | *0.761 / 0.681* | *leak-inflated* |
| *stock GLACIER / stock ICEBERG* | *0.444 / 0.451* | *0.604 / 0.595* | *honesty on np-examples unknown* |
| *GLACIER-ft, honest fold (honest 95, n 75)* | *0.293* | *0.509* | |

On the honest-95 subset, enc_e1fc_bern reads 0.388 / 0.543 against DreaMS 0.087 / 0.266.
**Gate A (top 1 >= 0.25 AND MRR >= 0.45): PASS**, at about 3 times DreaMS on both.

Complementarity of enc_e1fc_bern with the fork:
- within-list Spearman with the fork scorers and with list position is 0.31-0.47;
- on the 37 lists where the fork's order is wrong, the encoder scores the truth above the fork's leader in 51% and
  puts it first in 16%;
- on fork-right lists, the encoder puts the right leader first in 37% and puts the truth at rank 3 or lower in 47%.

So the encoder disagrees with the fork about half the time, and when it disagrees it is right about as often as it
is wrong. That is the profile of a vote that moves lists without adding MRR, which is what gate B found.

### 3.2 Gate B, round 1 (enc_e1fc_bern, pre-registered 19:01 UTC, all 222, 5000 bootstrap draws)

| arm | delta MRR | 90% CI | rank 1 +/- | verdict | honest95 (n 95) |
|---|---|---|---|---|---|
| rider-e160 (lambda 0.15) | -0.0001 | [-0.0006, +0.0004] | 0 / 0 | NEUTRAL | +0.0001 |
| tail-rrf (rank 1 locked, W 0.5) | +0.0001 | [-0.0047, +0.0048] | 0 / 0 | NEUTRAL | +0.0074 [-0.0003, +0.0165] |
| open-mlock (W 0.5, q 0.5) | -0.0052 | [-0.0203, +0.0102] | +6 / -8 | NEUTRAL | +0.0126 [-0.0053, +0.0333] |

For comparison, DreaMS in the open-mlock form read -0.032 (+8 / -19). Our encoder loses less than DreaMS but does not
gain.

Information only (not pre-registered as judged):
- e2id_fpcos: open-mlock -0.0155 [-0.032, +0.0003], +6 / -12 (NEUTRAL); tail-rrf -0.002.
- e1fc_fpcos: open-mlock **HARM**, -0.0192 [-0.035, -0.004], +4 / -12.

The better in-list MRR of e2id_fpcos does not carry over.

### 3.3 Power read (information only): how strong must an outside vote be?

Oracle injection: z(enc_e1fc_bern) + alpha x 1[truth], with the same arms and judge. The fork's own scorers were also
run as single votes for scale.

| vote | in-list top 1 / MRR | rider-e160 | tail-rrf | open-mlock |
|---|---|---|---|---|
| encoder (alpha 0) | 0.328 / 0.491 | NEUTRAL | NEUTRAL | -0.0052, +6 / -8, NEUTRAL |
| alpha 0.5 | 0.535 / 0.671 | NEUTRAL | **PASS** +0.0053 | **PASS** +0.0165, +7 / -2 |
| alpha 1.0 | 0.692 / 0.786 | PASS +0.0006 | PASS +0.0074 | PASS +0.0261, +8 / -0 |
| alpha 5.0 (perfect) | 1.0 / 1.0 | PASS +0.0021 | PASS +0.0115 | PASS +0.0430, +14 / -0 |
| fork v9 (leak-inflated) | 0.646 / 0.761 | NEUTRAL | PASS +0.0076 | PASS +0.0369, +15 / -3 |
| fork v10 (leak-inflated) | 0.525 / 0.681 | NEUTRAL | PASS +0.0092 | PASS +0.0280, +17 / -8 |
| stock GLACIER | 0.444 / 0.604 | HARM -0.0003 | NEUTRAL | +0.0026, +7 / -6, NEUTRAL |
| stock ICEBERG | 0.451 / 0.595 | HARM -0.0003 | NEUTRAL | +0.0076, +9 / -6, NEUTRAL |

Reading:
- The bar for a single outside vote on bank-np is about **top 1 0.5 / MRR 0.65**.
- The e160 rider cannot carry anything useful: even a perfect vote gives +0.002, because STRAT and NLC overwrite most
  of what step 6 does.
- The ceilings for a perfect vote are +0.0115 (tail) and +0.043 (open). Both would be well within the board noise of
  one submission, even at the ceiling.

### 3.4 Round 2 (pre-registered 19:05 UTC): encoder + stock GLACIER + ICEBERG, judged against GLACIER + ICEBERG

combo = z(enc_e1fc_bern) + z(GL) + z(ICE); control = z(GL) + z(ICE). In-list: combo 0.576 / 0.689 (top 3 0.753);
control 0.510 / 0.655 (top 3 0.768). The encoder lifts top 1 by +0.066 but not top 3.

| arm | combo vs fork | control vs fork | combo vs control | verdict |
|---|---|---|---|---|
| tail-rrf | +0.0003 [-0.0046, +0.0054], 0 / 0 | -0.0001 [-0.0046, +0.0048] | +0.0004 [-0.0039, +0.0046] | **FAIL** |
| open-mlock | +0.0049 [-0.0067, +0.0162], +5 / -3 | +0.0135 [-0.0013, +0.0285], +10 / -4 | **-0.0086 [-0.0203, +0.0025], +2 / -6** | **FAIL** |

Strata for open-mlock: combo on weak lists +0.020 [+0.002, +0.041] (+4 / -1); control on weak lists +0.029
[+0.006, +0.055] (+6 / -1); combo on honest95 -0.005 (+0 / -2).

Adding our encoder to the GLACIER + ICEBERG vote makes it worse: it costs 4 more rank-1 truths net. Under the
pre-registered rule ("if both arms fail, the verdict is final for this wave"), this closes G5.

### 3.5 Why iterating (fine-tuning) cannot reach the bar by 12-11

- The needed lift is from 0.33 to about 0.5 of in-list top 1, i.e. +0.17, on molecules the scorer never saw.
- The largest train-vs-honest gap we have measured on these molecules is GLACIER-ft: 0.29 on its honest fold
  against 0.39-0.40 where it saw the molecules. That is about +0.10, and it comes from memorization, which a
  fold-honest judge does not count. A fold-honest fine-tune gets a fraction of that.
- Our three encoder variants (e1 focal_con, e2 instdrop, e2 instdrop_np, the last one already trained with more NP
  data) sit within 0.03 of top 1 of each other. The extra NP data in e2np did not move the number.
- Even at the bar (alpha 0.5), the expected gains are +0.005 (tail) and +0.017 (open) MRR on bank-np. That is less
  than the 0.014 gap to gold, before the usual bank-to-board shrink.

## 4. Verdict

**KILL as an arm for this wave.**
- Gate A: PASS. We hold an own NP-competent in-list scorer, about 3 times DreaMS, and its controls are at random
  level.
- Gate B: FAIL on all three round-1 arms (NEUTRAL) and on both round-2 arms (combo vs control).
- No fine-tune was started, because the measured ceiling is below the bar (3.5).
- No arm was built, no kernel was pushed, no GPU or TPU was used, and no lease was taken.

The pivot rule (no NP signal above DreaMS by 12-10 12:00 UTC) did not fire. The stop is gate B's.

## 5. Observations for main (information only, not verdicts)

1. **The encoder is our strongest honest NP in-list scorer.** If a later design needs an honest NP similarity term
   (for example a sanity check of a forward-model lead, or an analysis of which fork lists are fragile), use
   `enc_e1fc_bern` or `enc_e2id_fpcos` from `data/processed/g5/`, not DreaMS.
2. **The GLACIER + ICEBERG pair as an open vote** with the q 0.5 margin lock read +0.0135 [-0.0013, +0.0285]
   (+10 / -4) against the fork chain, and +0.029 [+0.006, +0.055] on weak lists. This was the control of round 2,
   not a pre-registered candidate, and it was read after round 1. Their honesty on the np-examples is not
   established, and outside-vote fusions of this family (W4) have read negative on the board. It is a lead at most,
   and it would need its own pre-registration and an honest bank before it is worth a slot.
3. **The e160 rider position is dead for any outside vote**: +0.002 for a perfect oracle (3.3).

## 6. Not verified

- **Bank v1 crash test.** An encoder vs DreaMS in-list comparison on bank v1 (drug-like) was started as a crash test
  only. It did not finish within its 900 s budget (`bankv1_enc.py` in the scratchpad). It was not needed for the
  verdict, so it was not rerun.
- **The honesty of stock GLACIER and ICEBERG on the np-examples.** Assumed unknown; it only affects observation 2.
- **No fold-honest fine-tune was run.** The argument in 3.5 is from measured gaps, not from a trained model.
- **Board transfer.** None of these numbers were tested on the board; per the brief there were no submissions.
