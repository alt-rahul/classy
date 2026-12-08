# Levers for the freed compute (research agent W16, 2026-12-08 04:00 UTC)

Scope: research and planning. No push, no submission, no kernel run. Three Kaggle reads were made (quota, the status
and the run log of `hukumjailer/casmi26-iceberg-posneg-fold0`). No third-party code ran on this machine.
Numbers marked [new] were computed tonight from files already on disk:
- pool = W2's regenerated OOF pool (1,045 queries; posNP = positive-mode documented NP, n 495);
- bank = bank v1 (400 out-of-train timsTOF molecules, drug-like) with W2's DreaMS scores.
Scripts: `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/w16/p1.py` and
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/w16/p2.py` (pool), and
`scripts/eval_dreams_bank.py` (bank, section "Folds"). CI = paired bootstrap 90%.

## 0. Answer first

- **No lever made feasible by the new compute has a good chance of +0.010 on its own.** Best single P(>= +0.010)
  is about 0.12; all recommended levers together about 0.20. The compute buys more shots, not a bigger shot.
- **Why (measured tonight).** The RRF gain follows the strength of the outside vote with a slope of about 0.2:
  an informative lift of the DreaMS vote by +0.026 in-list MRR gives +0.004 on the pool, a lift of +0.07 gives
  +0.013 (`p2.py`). The board dilutes this by about half (lists without the truth, library lists).
  So +0.010 on the board needs the DreaMS vote to gain about +0.08 to +0.10 standalone on NP lists.
  - A two-fold ensemble adds only +0.009 to +0.020 standalone over one fold on the bank, and +0.002 to +0.004
    through the RRF, not significant [new]. Going from 2 to 4 models is worth about half of that.
  - So seeds, full-train and extra data for the DreaMS family (items a, b) cannot reach +0.010. They are worth
    +0.001 to +0.003.
- **Only a second, decorrelated vote that is strong on positive NP can reach it.** In-list MRR on posNP [new]:
  GLACIER-ft 0.531, stock GLACIER 0.501, DreaMS-GINE 0.451, MAGMa 0.32, forward-MS2 0.31.
  GLACIER-ft is the only such vote we hold; it was killed on the drug-like bank by a narrow margin.
- **Two things were closed tonight:**
  1. CPU physics votes (item c): MAGMa, MS2Analyzer and subformula votes LOSE on posNP as RRF voters, also on a
     base that holds no physics feature (-0.002 to -0.009 at W 0.25 to 0.5). KILL before building.
  2. Third outside family ICEBERG-PosNeg (FABLE_NEXT lever 4): gate 0 read from the author's log. Held-out
     positive NP MRR 0.763 at the best epoch against 0.762 at epoch 0. The bar was +0.02. KILL.
- **Recommended, in order:**
  1. **P4R**: GLACIER-ft as the second outside vote, revived ONLY if the NP-JUDGE run (W15, running now) passes a
     rule fixed below. Zero build. It takes main's single pre-reset GPU commit.
  2. **PANEL-FT**: a short fine-tune of DreaMS-GINE on the 250 np-examples (the only Enveda NP timsTOF molecules;
     the published models never saw them), validated by a cross-fit on CPU. New idea; CPU only.
  3. **DG-ENS**: full-train plus one seed of the GINE stage, on TPU only if W17's port works within its budget.
     Small gain; its main value is owned weights for the finals.
  4. **AGG** (item d): another way to pool the spectra of one molecule in the DreaMS vote. A free rider on the
     PANEL-FT scoring kernel.
- **Constraint that shapes the plan:** only about 1.1 GPU h remain before the reset once W15 is done. That is ONE
  board commit before 12-12. Everything else must commit in a wave at 12-12 00:01 UTC (2 slots, about 50 min
  each), be submitted on 12-12, and read by 12-13 morning. Offline verdicts must therefore exist by 12-11 20:00.
- All four levers are off if the outside-vote family dies at 09:00 (#15 or #16 at 0.008 or more below the parent,
  FABLE_NEXT rule 5). In that case the compute has no use that reaches the board; hold silver.

## 1. Ranked table

Gains are board MRR beyond the current stack (swap + fix + DreaMS + swap-b last + LIB-TAIL).

| # | lever (item) | expected (range) | P(>= +0.010) | compute and wall time | first decisive offline test | depends on the 09:00 reads |
|---|---|---|---|---|---|---|
| 1 | P4R: GLACIER-ft second vote, via NP-JUDGE (f) | +0.004 (-0.004 to +0.014) | 0.12 | 2 CPU kernels, about 1 h; then 1 GPU commit 0.85 h | bank-np rule, section 3.1 | #15 > #12 - 0.008 |
| 2 | PANEL-FT: np-examples fine-tune of DreaMS-GINE (f) | +0.002 (-0.003 to +0.008) | 0.06 | 3 CPU kernels of 4 to 6 h, then 2 more; commit in the 12-12 wave | cross-fit rule, section 3.2 | #15 and #16 above their kill lines |
| 3 | DG-ENS: full-train + seed on TPU (b) | +0.001 (0 to +0.004) | 0.02 | TPU 2 x 3 to 5 h if the port works; else GPU 2 x 2.6 h on 12-12 | standalone and `OWN_RULE` on bank v1, section 3.3 | same |
| 4 | AGG: multi-spectrum pooling of the vote (d) | +0.001 (-0.001 to +0.003) | 0.01 | CPU, 20 min, rides lever 2's kernel | section 3.4 | same |
| - | External labelled spectra for DreaMS-GINE (a) | +0.001 (-0.002 to +0.003) | 0.02 | GPU 5.5 h after the reset | not recommended, section 2a | - |
| - | Bigger NP-like honest bank on CPU (e) | 0 (instrument) | - | not feasible | section 2e | - |
| - | CPU physics votes: MAGMa, CFM-ID, trees (c) | -0.003 | 0 | - | done on the pool: KILL, section 2c | - |
| - | ICEBERG-PosNeg third family | 0 | 0 | - | done (author's log): KILL, section 2f | - |

## 2. Item by item

### 2a. External labelled spectra for DreaMS-GINE: not recommended

- `train.parquet` already holds the public libraries: gnps 45.7k structures, pluskal_ms2 (MSnLib) 46.8k,
  riken 15.9k, mona 11.7k, massbank 9.2k, msdial 9.1k, spectraverse 9.6k (docs/DATA_AUDIT.md). MassSpecGym is
  built from GNPS, MoNA and MassBank, so it adds almost no new molecule.
- What is left outside train:
  - GNPS multiplex-synthesis library (about 147k structures, `taeyangg4/casmi26-extlib-gnps-full`, CC BY-NC-SA):
    synthetic drug-like chemistry on Orbitrap. Train already has 183k drug-like timsTOF structures. No NP content.
  - Newer GNPS / MassBank releases (`nakhun/casmi26-extlib2`, licence "Other"): mostly overlap.
  - The Enveda-180 Zenodo extras: these ARE bank v1. Training on them destroys the only honest fork-list bank.
- Rules if anyone does it anyway: the data must be public and free, NIST-free (GNPS-NIST14-MATCHES is the one
  allowed NIST-named set), named in the final disclosure with licence and URL, and the trainer must be attached.
  Any structure of bank v1 or of the np-examples must stay out, or the bank and NP-JUDGE verdicts are void.
- Gain: the slope argument of section 0. More drug-like data does not lift the NP vote. +0.001; P 0.02.

### 2b. DreaMS-family ensemble: small (lever 3)

- Bank v1, standalone, the mean of two folds against one fold: +0.020 [+0.005, +0.035] and +0.009 [-0.007, +0.025].
  Through the RRF (W 0.5): +0.004 [-0.006, +0.014] and +0.002 [-0.006, +0.009] [new].
- The folds agree on the top 1 in only 47% of the lists (Spearman 0.86). So model variance is real and averaging
  helps, but the RRF passes on a fifth of it.
- Worth doing only where it is free: TPU hours that expire on 12-12, and the fact that a full-train model of our
  own removes the dependency on the author's kernels (W12 7.0).

### 2c. CPU physics scorers: KILL (pool test tonight)

- The pool carries hukumjailer's MAGMa, MS2Analyzer and subformula features, computed on CPU. As RRF votes on top of
  DreaMS W 0.5 with the margin lock [new, `p1.py`]:

  | extra vote | base B3, all | base B3, posNP | base without physics features, posNP |
  |---|---|---|---|
  | MAGMa coverage, W 0.5 | -0.014 [-0.020, -0.008] | -0.012 [-0.021, -0.003] | -0.008 [-0.017, +0.002] |
  | MAGMa coverage, W 0.25 | -0.006 [-0.010, -0.002] | -0.003 | -0.002 |
  | learned physics ranker (14 features, OOF), W 0.5 | -0.009 | -0.014 [-0.025, -0.004] | -0.009 [-0.019, +0.001] |
  | learned physics ranker, W 0.25 | -0.003 | -0.001 | -0.002 |
  | MS2Analyzer net score, W 0.25 | +0.001 | +0.005 [0.000, +0.011] | -0.001 |
  | primary 4 + learned physics, W 0.25 | lower than primary 4 by 0.008 | lower by 0.011 | lower by 0.007 |

- Reason: these votes have in-list MRR 0.32 to 0.33 on posNP. A vote that weak costs more leaders than it fixes;
  forward-MS2 (0.31) showed the same. The fork already holds a learned fragmentation model (ICEBERG) and CrossPhys.
- Rerun cost, for the record: MAGMa-style scoring fits (seconds per list). CFM-ID 4 does not: 10,000 candidates
  at 5 to 60 s each is 14 to 170 core hours against 14 core hours of headroom. Precomputed ISDB spectra exist for
  LOTUS only and CFM-ID is the weakest ranker family (FABLE_GOLD section 1). SIRIUS / CSI:FingerID needs a web
  login and its predictor is NIST-trained: forbidden.
- Small positive only in negative mode (base without physics: +0.015 on negative queries). Negative-only lists are
  about 10% of the test and W6's bank read of negative-mode scorers on Enveda NP was at chance. Not pursued.

### 2d. Test-time multi-spectrum aggregation: free rider (lever 4)

- Today the DreaMS vote is the mean over a molecule's spectra of the cosine (`scripts/hj_cell.py`, line 461).
  The test has about 3.25 spectra per molecule over adducts and collision energies.
- By the slope of section 0 an aggregation change must lift the standalone vote by +0.02 to move the RRF by +0.004.
  Expected +0.001. It costs one per-spectrum dump in a CPU kernel that lever 2 runs anyway.
- The public "E1 multispectrum adjudication" arm (swx7ppj) reads at about 10:00. If it reads at or under 0.527, the
  idea of voting across acquisition conditions has no board support either.

### 2e. Bigger NP-like honest bank on CPU: not feasible, not decisive

- The fork needs the GPU (bank v1: 4.95 GPU h for 400 molecules; one cell of 3.2 h).
- There are no more NP timsTOF molecules outside train: bank v2's ready shard has 4 NP-like molecules of 385.
- What CPU can enlarge is the OOF pool (it ran on CPU). That does not help: the pool's posNP intervals are already
  tight (primary 4 minus DreaMS: +0.030 [+0.017, +0.042]). The open question is transfer to the fork's lists on
  Enveda NP chemistry, and only the np-examples answer it. That is NP-JUDGE, which is running.
- The cross-fit of lever 2 reuses the same 250 molecules as an honest NP test set for any model we train.

### 2f. Third outside family (ICEBERG-PosNeg): KILL at gate 0

Author's log of `hukumjailer/casmi26-iceberg-posneg-fold0` (COMPLETE; read as text):

| held-out group | epoch 0 (stock) MRR / rank 1 | best epoch (5, exported) | SWA |
|---|---|---|---|
| positive NP (n 250) | 0.762 / 0.648 | 0.763 / 0.656 | 0.746 / 0.620 |
| negative NP (n 350) | 0.590 / 0.386 | 0.658 / 0.469 | 0.677 / 0.506 |
| Na / K (n 200) | 0.620 / 0.470 | 0.637 / 0.490 | 0.576 / 0.400 |

Gate 0 of FABLE_NEXT lever 4 asked for +0.02 on positive NP. It is +0.001. The fine-tune equals the stock ICEBERG
the fork already runs. No third family exists in public. Training one of our own is a 2-day build: out of time.

## 3. Implementation briefs

General rules for the executing agents:
- Third-party trainer code runs only inside our private Kaggle kernels, never locally. Cells of the author are
  carried byte for byte and pinned by sha256, as `scripts/make_dg_train.py` does.
- CPU kernels: slug must not start with `casmi` (so `scripts/gpu_slots.py` does not count them) and never `elf-`.
  At most 5 CPU sessions at once across all agents; W15 needs one or two. Wait 180 s after an HTTP 429.
- No GPU push. The one pre-reset commit belongs to main.
- Thresholds below are fixed now. Do not change them after seeing numbers. One retry per lever, then stop.
- np-examples = the 250 "panel" structures (`casmi26-natural-product-panel-benchmark/panel.parquet`).

### 3.1 Lever 1: P4R (GLACIER-ft second vote, through NP-JUDGE)

Why this is not a re-proposal of a killed item without cause. Primary 4 died on 12-08 01:35 on the bank's control
rule with a CI lower bound of -0.0011 (point +0.0051; npq +0.0099 [+0.0016, +0.0207]) on a drug-like bank. The pool
says +0.030 on posNP. FABLE_NEXT lever 5 named the bank-np run as the instrument for exactly this pair, planned for
12-12, which was too late for a board read. The freed GPU moved that run to today. That is the change. If NP-JUDGE
does not pass the rule below, the kill stands and nothing else is tried for GLACIER-ft.

Steps (owner: the NP-JUDGE agent, as an extension; else one executing agent; about 2 h of work).
1. Wait for W15's bank-np output directory (the fork's lists on the 250 np-examples, with `bank_lists_final.csv`
   and the e160 state dump). Do not push anything for it.
2. DreaMS scores of those lists: W15 already runs this (`python scripts/make_hjrrf.py push --arm bank ...` pointed
   at the bank-np lists). Reuse its `hj_bank_scores.parquet`.
3. GLACIER-ft and stock GLACIER scores of the same lists on CPU: `scripts/make_glft.py bank-cpu-push` (three CPU
   kernels `w1-glbank-cpu-p0..p2`), with the list file pinned to the bank-np `bank_lists_final.csv`. If the builder
   pins bank v1 only, add a `--lists` option; do not edit the scoring cell. Fetch with `bank-cpu-wait`.
   Outputs as for bank v1: `glbank_gl_ft0.parquet`, `glbank_gl_ft.parquet`, `glbank_gl_stock.parquet`, in a new
   directory `data/processed/glft/banknp/`.
4. Honest subset. GLACIER-ft fold k is honest only for np-examples in identity fold k (docs/W1_GLACIER_FT.md 10a).
   Build one score column: fold-0 file for molecules of identity fold 0, fold-1 file for fold 1, nothing else.
   Molecules of other folds are OUT of the deciding comparison (expected n about 90 to 110). DreaMS-GINE excluded
   all 250, so it is honest everywhere.
5. Verdict: `python scripts/eval_bank_hj.py <bank-np dir> <hj scores> --ext gf0=... --ext gf1=... --ext glst=...
   --md <scratch>/p4r_banknp.md`, restricted to the honest subset, plus `scripts/eval_stack_hj.py` for the stack.

Pre-registered rule (honest subset; arms at K 10, mlock q 0.5; D = DreaMS W 0.5):
- PASS needs all of:
  - (D + GLACIER-ft 0.5) minus (D + stock GLACIER 0.5): delta >= +0.010 and CI lower > 0;
  - (D + GLACIER-ft 0.5) minus D alone: delta >= +0.010 and CI lower >= -0.002;
  - rank-1 truths lost <= one third of rank-1 truths gained, against D alone.
- All 250 molecules (GLACIER-ft partly trained on them): information only, never a pass.
- Anything else: the kill of 12-08 stands. No dose retry.
- Stated bias: the fork's own scorers may have seen the np-examples, so the fork's rank 1 is inflated there. That
  makes the test conservative for any outside vote.

If PASS (decision by main, 12-09):
- Arm: the built primary-4 notebook on the fix base WITHOUT the swap-b-last pass (W2 5.1: on primary-4 lists that
  pass loses one npq rank-1 truth), with LIB-TAIL. Slug as built by `scripts/make_hjrrf.py`
  (`casmi26-0527-swapb-fix-dreams-glft` family; rebuild with swap-b before the RRF or off).
- It takes the single pre-reset commit (about 50 GPU min; the rerun adds 10 to 12 min). Submit on 12-10.
- Board rule: A/B against the fix-dreams-swapb-last read. Keep unless it reads 0.008 or more below it. A read
  of +0.004 or more makes it final 1.
- For the finals, re-run the GLACIER timsTOF trainer in our account after the reset (3.6 to 5.3 GPU h per fold)
  only if the arm is in a final; the host accepts public weights with public training code either way.

### 3.2 Lever 2: PANEL-FT (np-examples fine-tune of DreaMS-GINE, cross-fitted on CPU)

Idea. The test is Enveda NP chemistry on timsTOF. The only such labelled molecules are the 250 np-examples.
The author's prepare step drops them from every fit (prepare script lines 164-165, `panel_keys`), and enveda-180
is drug-like. The fork's own scorers ship `final_*` weights that include them. A short fine-tune that adds the
panel adapts the vote to the test domain. Because the panel is also our only NP test set, the recipe is validated
by a cross-fit: train on one half, score the other half.

Expected: standalone NP gain +0.01 to +0.04, hence +0.002 on the board (slope 0.2, dilution 0.5). P(>= +0.010) 0.06.
It is ranked second because it is the only untested idea that targets the domain gap itself.

Build (one executing agent, about 5 h of work; all kernels CPU, private, internet off, the fork's image).
- New builder `scripts/make_panel_ft.py`, modelled on `scripts/make_dg_train.py` (reuse `source_nb`,
  `written_files`, `_replace_once`, the sha pins and the fetch code by import; do not edit W12's file).
- Source notebook: `hukumjailer/casmi26-dreams-gine-fold1` v4 (stage B, local text copy in
  `data/external/kaggle_notebooks/`). Warm start: the published GINE fold-1 export (kernel output mounted as a
  kernel source), loaded into the FULL model (spectrum tower, GINE tower, heads). The export is FP16 for linear
  and conv weights: cast to float32 on load. The author's trainer only loads the dual-encoder into `model.base`;
  this load is the one real code change and needs a strict key check in-kernel.
- Patches, each asserted to apply exactly once in-kernel:
  1. prepare: replace the panel exclusion by "exclude only the keys listed in `HOLDOUT_KEYS`" (a file we attach).
  2. train config: `epochs` 2, `steps_per_epoch` 150, `grad_accum` 2, `freeze_spec_epochs` 0, `swa_start_epoch` 99
     (export the last state), learning rates x 0.2 (`lr_gine` 1.2e-4, `lr_head` 2e-5, `lr_backbone` 4e-6).
  3. batch sampling: keep the author's 40% NP share; inside it, draw 25% of the NP rows from the panel molecules
     that are in the fit (about 13 spectra of 128 per batch).
  4. validation: the author's fold-1 NP validation set stays, as a forgetting monitor (compare with 0.6296).
  5. device: none needed. The trainer's autocast and GradScaler are already off on CPU.
- Speed is unknown on 4 cores. First kernel = a 20-step smoke that prints seconds per step. Budget: one job must
  end within 6 h. If 300 optimiser steps do not fit, halve `steps_per_epoch`, then freeze the DreaMS backbone
  (`lr_backbone` 0). Do not go below 100 optimiser steps; if that does not fit either, stop and report.
- Jobs for the test (three CPU kernels in parallel):

  | job | `HOLDOUT_KEYS` | purpose |
  |---|---|---|
  | `w16-pft-a` | half A of the panel | model that never saw half A |
  | `w16-pft-b` | half B | model that never saw half B |
  | `w16-pft-sham` | all 250 (the author's setting) | same recipe, no panel: the control |

  Halves: split the 250 structures by Murcko scaffold group, seeded, so that no scaffold is on both sides.
- Scoring (CPU, about 15 min, `scripts/make_dg_train.py bank-push` pattern with the three output directories):
  the bank-np lists (W15) and the bank v1 lists. Dump per-spectrum cosines too (lever 4 needs them).
  If W15's lists do not exist by then, build fallback lists: for each panel molecule the candidates of the NP
  knowledge table within 15 ppm of the neutral mass (the pool's rule); standalone numbers only.
- Judge: `scripts/eval_dreams_bank.py <bank-np dir> <published scores> --extra <ours>`, with one cross-fitted
  column "pft" = model A's score on half A, model B's score on half B.

Pre-registered rule.
- PASS needs all of:
  - cross-fitted standalone in-list MRR@25 on the 250, pft minus sham: >= +0.030 and CI lower > 0;
  - robust arm (W 0.5, K 10, mlock q 0.5) on the bank-np lists, pft in place of dg0 + dg1, against the same arm
    with the sham: delta >= +0.004 (point);
  - harm filter on bank v1 (W12's `OWN_RULE`, model A against the published fold 1): delta >= -0.002, CI lower
    >= -0.010, npq >= -0.005;
  - forgetting monitor: fold-1 NP validation >= 0.6296 - 0.015 for both A and B.
- One retry is allowed only if the monitor fails and the standalone delta is >= +0.030: halve the learning rates.
- Else KILL. Standalone delta under +0.010 is a kill without retry.

If PASS.
- Final models: the same recipe with `HOLDOUT_KEYS` empty, once from each published fold (two CPU kernels,
  `w16-pft-full0`, `w16-pft-full1`). They cannot be validated directly; the cross-fit validated the recipe.
  Sanity gate: bank v1 `OWN_RULE` again, and Spearman of their list orders with models A / B on bank-np >= 0.9.
- Arm: fix-dreams-swapb-last with the two model directories swapped in. W12 7.4 describes the injection
  (`HJ_MODEL_DIRS` and the config pin between the cell body and the call; no change to `scripts/hj_cell.py`).
  Both outputs go into a private dataset so a deleted kernel cannot break a rerun.
- Commit: in the 12-12 00:01 wave (or the pre-reset commit if lever 1 is dead by 12-09 20:00). Submit 12-12.
- Board rule: A/B against the same stack with the published folds. Keep unless 0.008 or more below. It enters a
  final only with a read at or above its parent; a weight change without a non-negative read stays out
  (FABLE_NEXT 4b).
- Disclosure: training code attached; data = competition train file only; warm start from public weights.
- If lever 1 also passed, do NOT combine them in the first read. Combine only in a 12-13 stack arm.

### 3.3 Lever 3: DG-ENS (full-train + one seed)

- Owner: W17 already holds this. This brief only adds the budget and the rules.
- TPU port budget: 2 h of work. PyTorch on XLA recompiles on every new tensor shape; the GINE batches and the
  hard-negative sets have variable sizes, so they need padding to fixed shapes, and the trainer's AMP path is
  CUDA-only. Go only if a 50-step smoke runs at 1.5 s or less per optimiser step (the T4 does about 1.3 s).
  Otherwise stop the port. Do not spend the 18.7 h on a slow run.
- Check `nproc` and RAM of the TPU VM in the smoke. If it has many cores, note it in PROGRESS: lever 2's CPU jobs
  could run there several times faster, inside the 9 h session limit.
- Jobs if green: `gine-full-hj` (full train, warm start from the author's v3 fold 1) and the same with
  `seed` + 1. Both before 12-12 00:00; the TPU hours expire then.
- If red: `gine-full-hj` on the GPU on 12-12 after the commit wave (2.6 h), for owned weights only. No seed run.
- Judge: `python scripts/make_dg_train.py bank-push --jobs gine-full-hj ...`, then `scripts/eval_dreams_bank.py
  ... --extra ...` (W12 7.3).
- Pre-registered rule for an ENSEMBLE arm (four models: dg0, dg1, dgH, dgH-seed; mean z):
  - standalone on bank v1, four models minus two: >= +0.015 and CI lower > 0;
  - robust arm, four minus two: >= +0.003 (point), npq >= -0.003;
  - else the board arm keeps dg0 + dg1 and the new weights are documentation.
- Rerun cost of four models: about 2 to 6 min on the T4, 22 min on the CPU fallback; inside the cell's 1,800 s
  budget. No slot of its own: it rides on the 12-12 stack arm only if it passes.

### 3.4 Lever 4: AGG (pooling of a molecule's spectra in the DreaMS vote)

- Data: the per-spectrum cosine dump of lever 2's scoring kernel for the published dg0 / dg1 on bank v1 and
  bank-np lists (add one array to the scoring cell's output; no model change).
- Variants, computed locally from the dump (our code, data only):
  1. mean (today);
  2. mean of within-spectrum z-scores;
  3. rank fusion over spectra (`sum 1/(10 + rank)`);
  4. mean over (polarity, adduct) groups of the group mean, so that one adduct with many energies counts once;
  5. drop spectra with fewer than 5 peaks when another spectrum exists.
- Rule: a variant replaces the mean only if, against the mean, standalone >= +0.020 with CI lower > 0 on BOTH
  banks and the robust arm >= +0.003 on bank-np with 0 net rank-1 losses. Five variants on two small banks:
  expect one false positive in ten; hence "both banks".
- If it passes: a constant in `scripts/hj_cell.py` (W2's file; ask W2 or main), rides on the 12-12 stack arm.

## 4. Calendar and budgets

| when (UTC) | what |
|---|---|
| 12-08 09:00-10:00 | reads of #12 to #16. If #15 or #16 is 0.008 or more below its parent: stop levers 1 to 4. |
| 12-08 | W15 lands bank-np. Lever 1 steps 2 to 5 (CPU). Lever 2 builder, smoke, three test kernels. W17 TPU smoke. |
| 12-09 | Lever 1 verdict by noon; if PASS, main spends the pre-reset commit on it. Lever 2 verdict by evening. |
| 12-10 | P4R submitted (if alive). Lever 2 final models (CPU). Lever 3 runs on TPU (if green). |
| 12-11 20:00 | all offline verdicts done; arms for the wave built and smoke-tested. |
| 12-12 00:01 | commit wave (GPU: up to 5 commits, about 4.3 h of 30 h). Five submissions. Then `gine-full-hj` on GPU if red. |
| 12-13 | reads of the wave; repeats of the two final candidates; freeze 20:00. |

- GPU before the reset: W15 3.1 h + one commit 0.85 h of 4.22 h. Nothing else fits.
- GPU after the reset (30 h): wave 4.3 h; own weights 2.6 to 5.5 h; GLACIER-ft retrain 7 to 10 h only if P4R is in
  a final; reserve 10 h.
- TPU (18.7 h, expires 12-12): lever 3 only. If the port is red, the hours are lost; that is acceptable.
- CPU sessions: lever 1 uses 3 for about 1 h; lever 2 uses 3 for up to 6 h, then 2. Stagger them around W15.

## 5. Not verified

- PANEL-FT speed on 4 CPU cores, and whether the FP16 export reloads into the trainer's full model without drift.
- Whether the np-examples appear in the identity-folds table with a fold id (lever 1 step 4 needs it; W1 10a used
  such a subset, n 88 for [M+H]+).
- The TPU VM's core count, and whether the trainer runs on XLA at all (W17).
- The slope 0.2 comes from an oracle lift on the pool (truth moved to the top of the vote for a random share of
  queries). A real model improvement is less clean; the slope is an upper estimate.
- The physics kill was measured on hukumjailer's features and pool lists, not on the fork's lists. The fork holds
  more fragment-level scorers than the pool bases, so the result should be worse there, not better.
