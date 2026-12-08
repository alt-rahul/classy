# G9: the stock GLACIER + ICEBERG open vote (provenance, board calibration, pre-registered read)

Agent G9, gold-hunt wave, 2026-12-08. Local CPU only so far: no submission, no GPU push, no third-party code executed
locally (datasets, READMEs, configs and checkpoint pickles were read statically), no `pc_src_mask` / `src_mask`,
no NIST data. Script: `scripts/g9_glice_vote.py` (own file). Subset files: `splits/g9_glice_subsets.csv`,
`splits/g9_msg_ik14.csv.gz` (own files).

**Sections 1 to 3 were committed before any new read**: no replay of the vote, and no replay of the calibration
levers, on any subset defined here. The only numbers computed before the commit are the provenance counts (section 1)
and a parity run that reproduces two published numbers exactly (3.6). Results go in sections 4 and 5; nothing in
sections 1 to 3 changes after they are seen.

## 0. Answer first

**KILL: the pre-registered D1 read FAILED (12-08 19:47 UTC).** D1 is bank-np with MassSpecGym-absent truths, n 10: the
only GL/ICE-honest NP molecules we have.
- Final 2 + V vs final 2 reads +0.0500 [+0.0000, +0.1500], rank 1 +1 / -0. The CI lower bound of 0 holds and no
  leader breaks, but rank-1 net +1 < +2.
- A2 (on top of b15) reads the same: +1 / -0.
- By section 3.4 a D1 FAIL is final for the wave. No arm is built, and there is nothing to submit.

- **Provenance.** Both stock weights are the ms-pred authors' MassSpecGym-trained checkpoints. 212 of 222 bank-np
  truths (95%) are MassSpecGym structures, 197 of them in the train fold.
- **The vote's bank-np +0.013 sits on those trained structures** (by fold, post hoc, after the read):

  | slice | n | delta [90% CI] | rank 1 |
  |---|---|---|---|
  | MassSpecGym train | 197 | +0.0161 | +9 / -3 |
  | off-train (val, test, absent) | 25 | -0.0133 [-0.0667, +0.0400] | +1 / -1 |

  The vote alone puts the truth first 52% of the time on the train fold (n 163) but 21% off-train (4 of 19); Fisher
  p 0.014. The fork's own lists get those truths first at the same rate (0.82 vs 0.79).
- **Calibration.** No subset can be shown to predict the board.
  - Six of the seven board reads are within one public rank-1 change (about 0.008) of zero.
  - The one read that can be resolved (DreaMS, -0.022) has its sign matched by bank-np and its leak-inflated
    slices, and missed by bank v1.
  - The honest NP subsets see 0 or 1 rank-1 changes per lever.
- **The same caution applies to G4's b15**, because arm b needs stock ICE and GL to score above the leader.
  - All 5 of its bank-np rank-1 gains are MassSpecGym-train structures.
  - It fires on none of the 25 off-train ones.
  - Its closest board cousin (swap-b cap 10) read 0.000 where bank-np said +0.0088.
- **D2 (G8's honest bank) cannot change the verdict.** The one-command replay is in 6.2. A dry run on bank-np's own
  lists reproduces the cv178 row (F2 parity 178 / 178).
- **Built anyway on main's request (12-08 20:35 UTC; the KILL stands): section 7.** Two src0 fast-commit arms,
  final 2 + V with the swap (A1 exactly as pre-registered) and with the swap off (G11's switch), so main can use them
  if G10's board probes show that the test's correct leaders are MassSpecGym-train structures. Both GPU fast
  commits are v1, COMPLETE and validated; the submit commands are in 7.6. Honest cv178 vs final 2: vote-swap
  +0.0142 [-0.0026, +0.0308] +7/-2 (MSG-train +0.0183 +6/-1, off-train -0.0152 +1/-1); vote-noswap +0.0256
  [+0.0069, +0.0442] +11/-2.

## 1. Provenance (12-08 19:45 UTC)

### 1.1 What the fork runs

- The e160 cell (fork cell 38, decoded with `make_src0.layers` from final 2) finds the packages by file name:
  `gl_runner.py` under a path containing "glacier" and `fuse.py` under a path containing "iceberg", shortest path
  first. The fork mounts `ahmedberatozer/casmi26-glacier` and `ahmedberatozer/casmi26-iceberg`
  (`dist/kaggle/rrf/fork.meta.json`, 25 sources; `w14/scripts/meta.py`). The frozen 0.465 pipeline (FROZEN_B64) cites
  the same two datasets (frozen cell 9: "forward model ICEBERG / GLACIER and its inference wrapper"; credits cell 58:
  "models by the ms-pred authors, packaged for Kaggle by Ahmed Berat Özer").
- The vote reads the e160 cell's own scores (`_C2_E160_STATE` `_ice_out` / `_gl_out`; the banks dump them as
  `w4_icegl.json`). No extra compute.
- Public kernel that brought the pair into this lineage: `samanyu1808/casmi26-iceberg-where-glacier-is-blind-lb-0-438`
  (v1, public, GPU; mounts both ahmedberatozer datasets; "z(score) + 1.0 z(ICEBERG) + 1.0 z(GLACIER)" on same-formula
  groups). Pulled with `w14/scripts/pull.py` into the scratchpad, read only.

### 1.2 The two Kaggle datasets (read statically: description, README.md, LICENSE-NOTICE.txt, MANIFEST.json)

| dataset | version | checkpoint | what the files say it is |
|---|---|---|---|
| `ahmedberatozer/casmi26-iceberg` | v1, 2026-09-26 | `ckpt/gen.pt`, `ckpt/inten.pt` | "ICEBERG 2.1 (ms-pred, MassSpecGym `msg_all` checkpoint)"; "ICEBERG msg_all (MassSpecGym-trained) weights published with ms-pred (README 'open-source MassSpecGym-trained weights'), re-saved as {hyper_parameters, state_dict} only ... tensors bit-identical"; ms-pred commit `708148c2a8eb` |
| `ahmedberatozer/casmi26-glacier` | v1, 2026-09-28 | `ckpt/glacier.pt` | "GLACIER (ms-pred glacier.JointModel, MassSpecGym checkpoint)"; "GLACIER weights published by the ms-pred authors as 'open-source MassSpecGym-trained weights' (GLACIER_checkpoint.zip -> best.ckpt, sha256 5a47cecca707d3ab...)"; same commit |

The checkpoints' `hyper_parameters` (read with `pickletools`, no unpickling) hold model settings only: no dataset or
split field.

### 1.3 Upstream (ms-pred at commit 708148c2a8eb, raw files read statically)

- README: "you can use the open-source MassSpecGym-trained weights for ICEBERG or GLACIER"; NIST-trained weights
  only on request with a NIST licence; "We are retiring the support of the NPLIB1 dataset (also referred as CANOPUS
  sometimes) in the main branch".
- ICEBERG `msg_all` (`run_scripts/iceberg/msg_all/run_all.sh`, `configs/iceberg/msg_all/*.yaml`): trained on
  MassSpecGym with `split-name: split.tsv` (ms-pred writes MassSpecGym's own `fold` column into `split.tsv`:
  `data_scripts/create_msg_simulation_dataset.py`), with imputed collision energies; "the resulting full-dataset
  model is then evaluated on the full MassSpecGym retrieval benchmark". So: train fold trained on, val fold used for
  model selection, test fold held out by the recipe. The released weights cannot be checked against the recipe.
- GLACIER: "We provide a checkpoint of GLACIER trained on the MassSpecGym dataset". The repo's GLACIER configs are
  NIST20 only; the MassSpecGym split of the released checkpoint is not stated.
- Papers: ICEBERG (Goldman, Li, Coley, Anal. Chem. 2024; ICEBERG 2.0 / 2.1: Wang et al., bioRxiv
  2025.05.28.656653); GLACIER (Wang, Wang, Coley, arXiv 2606.29161, 2026); MassSpecGym (Bushuiev et al., NeurIPS 2024
  Datasets and Benchmarks; v1.5 "MassSpecGym in the Wild", 2025).
- MassSpecGym 1.0 and 1.5 (`roman-bushuiev/MassSpecGym`, `data/MassSpecGym.tsv` sha256 0c9cc504...,
  `data/MassSpecGym1.5.tsv` sha256 50cfdd1d..., MIT), streamed and reduced to InChIKey14 + fold: 231,104 spectra,
  28,929 structures (train 22,746, val 3,185, test 2,998). Both versions hold the same structures with the same
  folds. Each structure's metric key (`casmi.metric.mkey` of its SMILES) is in `splits/g9_msg_ik14.csv.gz`.

### 1.4 Which bank truths they may have seen

A truth counts as seen when its InChIKey14, its plain InChIKey14 or its metric key matches a MassSpecGym structure
(most exposed fold reported).

| bank | n | MassSpecGym train | val | test | absent (GL/ICE-honest) |
|---|---|---|---|---|---|
| bank-np run 222 | 222 | 197 | 9 | 6 | **10** |
| honest-95 (W15 section 3) | 95 | 84 | 5 | 2 | 4 |
| G8's cv178 (TimNP-CV-500 run molecules) | 178 | 156 | 9 | 5 | **8** |
| bank v1 | 400 | 0 | 0 | 0 | **400** |

- NPLIB1 / CANOPUS: not the training set of these weights (MassSpecGym is). NPLIB1 is a GNPS-derived set, so any
  exposure through it is through MassSpecGym's library part, which the table already counts.
- GNPS: the weights did not train on GNPS directly. Our extlib staging holds 261 of the 265 bank-np exclusion keys in
  GNPS, 265 in MoNA, 250 in MassSpecGym, 240 in MSnLib, 217 in MassBank (`holdout_ext.parquet`, pre-dedup): the
  np-examples are structures with public reference spectra. The MassSpecGym match is the precise test.
- train.parquet: no route. The weights are the ms-pred authors' public MassSpecGym weights (dataset v1 of
  2026-09-26 / 28); MassSpecGym has no timsTOF spectra.
- **So 212 of 222 bank-np truths (95%) are structures the stock forward models were trained on (197) or selected on
  (9), or that sit in a fold whose exclusion cannot be verified (6).** Every bank-np read of a GL/ICE vote is
  leak-inflated on those. The 10 absent ones are the GL/ICE-honest subset; 8 of them are in G8's cv178. Bank v1
  (drug-like Enveda-180) is wholly GL/ICE-honest.
- Subsets: `splits/g9_glice_subsets.csv` (sha256 a58b45af...; columns bank, molecule_id, ik14, mkey, msg_fold,
  msg_match, honest95, glice_honest, glice_relaxed). The 10: m_2fa86c, m_347036, m_3e673f, m_7b9d8b, m_c5b2af,
  m_cad76c, m_cce4a4, m_d1675b, m_ee12fc, m_f2ae26. Relaxed (absent + MassSpecGym test fold) adds m_4dcae0, m_50f894,
  m_85de5b, m_a4690a, m_c31fbc, m_c84fd6 (n 16).

### 1.5 What this means for the hidden test (reasoning, no new number)

- The test's novelty classes (docs/COMPETITION.md): 1 = in public spectral libraries, 2 = known structure with no
  public spectra, 3 = novel. MassSpecGym is built from public spectral libraries, so a class-2 or class-3 truth
  cannot be in it; a class-1 truth may be.
- The vote acts only on non-library lists (library_max < 0.825). On the test those are mostly class 2 and 3 (G1:
  class 1 is about 16% of the test and nearly all of it is caught by the library).
- bank-np's non-library lists are class-1 structures whose library spectra the kernel masked: the fork cannot see
  them, but the stock forward models remember 95% of them. **bank-np therefore reads this lever where the test mostly
  does not offer the leak.** The GL/ICE-honest subset is the test-like slice for this lever, and it has 10 molecules.

## 2. Calibration plan (pre-registered; results in section 4)

Every lever the board has read in this family, replayed on the bank's own fork lists (caps per 400 lists scaled to
the bank, quantile locks computed over the whole bank as the kernel would), then evaluated paired on each subset.

| lever | board read | bank replay (arm vs reference) |
|---|---|---|
| L1 swap | #12 0.531 - #7 0.527 = **+0.004** | fork -> swap arm a cap 15, vs fork |
| L2 swap-fix | #13 0.531 - #12 0.531 = **0.000** | only fix 3 (metric-key dedup) replays on a bank: dedup(swap) vs swap (fixes 1, 2 do not run on the fork base, W15 2.3) |
| L3 swap-b | #14 0.531 - #12 0.531 = **0.000** | arm a 15 + arm b 6-of-6 cap 10, vs arm a 15 |
| L4 W4-a | #11 0.523 - #7 0.527 = **-0.004** | `rrf_cell` mode w4a on the fork lists, vs fork |
| L5 banany338 4-of-4 | v26 0.531 - v24 0.531 = **0.000** (their base, not ours) | arm a 15 + arm b 4-of-4 cap 15 (`swap_ab`), vs arm a 15 |
| L6 DreaMS mlock (anchor) | #15 0.509 - #12 0.531 = **-0.022** | swap a15 then DreaMS W 0.5 q 0.5, vs swap a15 |
| L7 swap-last + lib-tail | #16 0.513 - #15 0.509 = **+0.004** | swap-dreams with LIB-TAIL, then swap-b last (ab6), vs swap-dreams |

- Subsets: bank-np all 222, GL/ICE-honest (10), relaxed (16), MSG-present (212), honest-95, cv178 (on bank-np's
  leak-inflated fork lists), weak / non-weak; bank v1 all 400 (= GL/ICE-honest). When G8's bank lands, the same
  levers on its CV-checkpoint lists (L6, L7 need DreaMS scores of those lists, which exist for bank-np's lists only).
- "Predicts the board" is descriptive, with no threshold: per subset, sign hits on the 4 levers the board moved, flat
  hits (|bank delta| <= 0.004) on the 3 it read 0.000, and the mean absolute error. Honest about n: 7 board reads, one
  submission each, about 124 public molecules each (one rank-1 change there is worth about 0.008 public); the two
  arm-b reads share most of their fires.

## 3. Pre-registration

### 3.1 The arm V (frozen: G5's round-2 control, docs/G5_OWN_SCORER.md 1.5 and 3.4, unchanged)

- Vote per list (its top 25): sum over stock GLACIER and stock ICEBERG (the e160 cell's own scores) of each scorer's
  within-list z (population sd; a scorer with fewer than 2 finite scores is left out; sd <= 1e-12 divides by 1);
  candidates a scorer did not score get z 0 (`g9_glice_vote.glice_scores`, equal to `g5_own_scorer.zsum_lists`).
- Fusion: the hj_cell RRF, one family = the vote: s = 1/(10 + pos) + 0.5/(10 + r_vote), r_vote = rank of the z-sum
  over the list (ties by list order; family inactive when the z-sum is constant). K 10, W_base 1, W 0.5.
- Eligible lists: library_max < 0.825 and 2 to 25 entries. Library lists untouched; no lib tail; no union lock.
- Margin lock q 0.5: margin = mean over the fork's six e160 scorers of z(rank 1) - z(rank 2) on the cell's input
  lists; lists with margin >= the 0.5 quantile of the eligible lists' margins keep rank 1 (ranks 2..n by s); the
  others take the full fused order.

### 3.2 Stacking position

- **A1 = final 2 + V**: fork (with STRAT) -> NLC -> **V** -> swap arm a cap 15 -> dedup. Reference: final 2 (fork ->
  NLC -> swap a15). The vote sits between NLC and the swap cell; the swap sees the voted lists.
- **A2 = final 2 + b15 + V**: fork -> NLC -> **V** -> swap-b cell (arm a 15, arm b 6-of-6 cap 15) -> dedup. Reference:
  final 2 + b15 (G4's `swap-fix-nlc-b15-src0`). A2 is judged on its own increment over b15, so it is built only if
  it passes on its own (that is the redundancy test).
- Replay: the kernel's own fork lists and `bank_lists_nlc.csv`, `eval_stack_hj.swap_lists` (our static swap), the
  vote above. Final 2's replay equals the bank-np kernel's final lists 222 / 222 (3.6).

### 3.3 Deciding sets

- **D1**: bank-np run 222, GL/ICE-honest (MassSpecGym-absent): n 10, bank-np's kernel lists.
- **D2**: G8's honest bank when it lands: every molecule of G8's assembled bank (cv178 on its CV-checkpoint lists,
  per `scripts/g8_honest_bank.py`), n 178. Its GL/ICE-honest part (8) is reported, but it is inside D1's molecules.

### 3.4 The bar (the brief's, operationalised before any read)

Paired 90% bootstrap (5,000 resamples, seed 0, `eval_bank_all.boot_ci`), arm minus its reference, per set:
1. CI lower bound >= 0;
2. rank-1 net (truths gained at rank 1 minus truths lost at rank 1) >= +2;
3. broken right leaders (truths lost at rank 1) <= 1 per 100 molecules of the set (D1: 0; D2: at most 1).

- **Interim verdict (D1, due 12-11 06:00 UTC):** PASS if all three hold on D1; otherwise FAIL. A FAIL on D1 is final
  for the wave, whatever D2 says: D2's np-examples are 95% MassSpecGym structures, so D2 cannot show the vote's
  honest effect, only the fork side's.
- **Final verdict:** PASS only if D1 passes and D2 passes all three.
- On an interim PASS: build the src0 fast-commit arm(s) (A1; A2 only if A2 also passes), CPU-check them, no GPU push.
  On a FAIL: KILL, no arm.
- With n 10, D1 passes only if the vote promotes at least 2 of 10 truths to rank 1 and breaks none. That is the bar
  as written applied to the only GL/ICE-honest NP molecules we have; their number is the provenance finding.

### 3.5 Information reads (no verdict from any of them)

- A1 and A2 on: bank-np all 222 (leak-inflated), relaxed (16), MSG-present (212), honest-95, cv178 on bank-np lists,
  weak / non-weak; bank v1 all 400 (GL/ICE-honest but drug-like; it gave DreaMS the wrong sign: +0.017 to +0.042
  bank vs -0.022 board).
- A2 vs final 2, b15 vs final 2 on the same sets (G4's b15 on the honest subsets).
- G5's position (vote before NLC) on the same sets.
- Exposure: per set, eligible lists, lists where the vote is active, locked lists, rank-1 changes.
- The vote's in-list strength by MassSpecGym fold (G5's gate-A instrument: truth's rank when the list is sorted by
  the z-sum, non-library lists holding the truth): how much of its bank-np strength is memorisation.

### 3.6 Parity before this commit (published numbers only)

`python scripts/g9_glice_vote.py parity` (logs/g9/parity.json):
- the vote's scores equal G5's `zsum_lists` control on all 222 lists;
- G5's control, open-mlock at G5's position, all 222: +0.01346 [-0.00128, +0.02852], +10 / -4 (published +0.0135
  [-0.0013, +0.0285], +10 / -4);
- G4's final 2 + b15 vs final 2, all 222: +0.01366 [+0.00405, +0.02545], +5 / -0 (published +0.0137 [+0.0041,
  +0.0255], +5 / -0);
- final 2's replay equals the kernel's `bank_lists_final.csv` on 222 / 222.

### 3.7 Commands

```
python scripts/g9_glice_vote.py calib --json logs/g9/calib.json      # section 4
python scripts/g9_glice_vote.py read --json logs/g9/read.json        # section 5 (D1 + information)
python scripts/g9_glice_vote.py g8 --bank-dir dist/kaggle/output/casmi26-0527-bank-npcv_v1 \
    --truth data/processed/bank_np/cv178/bank_truth.parquet --test data/processed/bank_np/cv178/bank_test.parquet \
    --json logs/g9/g8.json                                           # D2, when G8's bank lands
```

## 4. Calibration (12-08 19:46 UTC; `calib`, logs/g9/calib.json)

Each cell is the paired delta (arm minus reference) with rank 1 as +gained / -lost. The 90% CI is shown for the
two full banks. "No fire" means the lever changed no list in that subset.

| lever | board | np all (222) | np cv178 (178) | np honest-95 (95) | np GL/ICE-honest (10) | np relaxed (16) | v1 all (400; GL/ICE-honest, drug-like) |
|---|---|---|---|---|---|---|---|
| L1 swap | +0.004 | -0.0046 [-0.0113, -0.0001] +0/-2 | -0.0058 +0/-2 | -0.0053 +0/-1 | -0.0500 +0/-1 | -0.0333 +0/-1 | +0.0025 [-0.0008, +0.0067] +2/-0 |
| L2 swap-fix (dedup) | 0.000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| L3 swap-b (b6 cap 10) | 0.000 | +0.0088 [+0.0016, +0.0187] +3/-0 | +0.0110 +3/-0 | +0.0158 +2/-0 | no fire | no fire | +0.0069 [+0.0020, +0.0129] +5/-0 |
| L4 W4-a | -0.004 | +0.0033 [-0.0056, +0.0120] +3/-1 | +0.0013 +1/-0 | +0.0003 +1/-1 | +0.0250 +0/-0 | +0.0240 +0/-0 | +0.0157 [+0.0087, +0.0235] +6/-1 |
| L5 banany338 4-of-4 | 0.000 | +0.0078 [-0.0002, +0.0178] +3/-0 | +0.0097 +3/-0 | +0.0158 +2/-0 | no fire | no fire | +0.0100 [+0.0036, +0.0173] +7/-0 |
| L6 DreaMS mlock | -0.022 | -0.0320 [-0.0533, -0.0112] +8/-19 | -0.0273 +7/-14 | -0.0360 +1/-7 | -0.0083 +0/-0 | +0.0052 +0/-0 | +0.0395 [+0.0286, +0.0508] +22/-1 |
| L7 swap-last + lib-tail | +0.004 | +0.0004 [-0.0055, +0.0083] +1/-0 | +0.0015 +1/-0 | +0.0068 +1/-0 | no fire | no fire | +0.0119 [+0.0050, +0.0200] +6/-0 |

| subset | n | sign hits (4 levers the board moved) | flat hits (3 levers it read 0.000) | MAE vs board |
|---|---|---|---|---|
| np all | 222 | 2 / 4 (L6, L7) | 1 / 3 (L2) | 0.0066 |
| np MSG-present | 212 | 2 / 4 | 1 / 3 | 0.0064 |
| np cv178 | 178 | 2 / 4 | 1 / 3 | 0.0062 |
| np honest-95 | 95 | 2 / 4 | 1 / 3 | 0.0089 |
| np GL/ICE-honest | 10 | 1 / 4 | 3 / 3 (no fires) | 0.0144 |
| np relaxed | 16 | 0 / 4 | 3 / 3 (no fires) | 0.0138 |
| np honest-95 and GL/ICE-honest | 4 | 0 / 4 | 3 / 3 (no fires) | 0.0227 |
| v1 all | 400 | 2 / 4 (L1, L7) | 1 / 3 | 0.0154 |
| v1 weak | 268 | 1 / 4 | 1 / 3 | 0.0138 |
| v1 non-weak | 132 | 2 / 4 | 1 / 3 | 0.0195 |

### 4.1 How to read it

- **The board's resolution.** Each read covers about 124 public molecules, so one rank-1 change is worth about 0.008.
  - Six of the seven board deltas are within 0.004 of zero, which is less than one public rank-1 change. Sign hits
    on L1, L4 and L7 are therefore evidence for nothing.
  - Only L6 (-0.022, about 3 rank-1 changes) can be resolved.
- **bank-np** (all molecules and its leak-inflated slices):
  - It gets L6 right in sign and size (-0.032 vs -0.022).
  - It stays within 0.009 of the board on the other six levers (MAE 0.0066). That is consistent with the board,
    but it tests one lever.
  - Its two largest misses are the arm-b swaps (L3 +0.0088, L5 +0.0078, vs 0.000), about one public rank-1 change
    each.
- **bank v1** has the wrong sign on both score-fusion levers the board read negative (L4 +0.016, L6 +0.040), and
  both CIs exclude zero. It over-predicts this family on the test (MAE 0.0154).
- **The GL/ICE-honest NP subsets** (4 to 16 molecules) see 0 or 1 rank-1 change per lever. Their 3 / 3 flat hits
  are levers that never fire there, so these subsets cannot be calibrated.
- **Answer: no subset can be shown to predict the board.**
  - bank-np is the only view consistent with all seven board reads within their noise. For a GL/ICE lever it is
    exactly the leak-inflated view (1.4).
  - No honest view of the GL/ICE vote has been calibrated against the board. The pre-registered D1 is the honest
    view, and it has n 10.

## 5. Reads (12-08 19:47 UTC; `read`, logs/g9/read.json)

Parity:
- Final 2's replay equals the kernel's finals on 222 / 222 (bank-np) and 400 / 400 (bank v1).
- G5's position reproduces +0.0135 [-0.0013, +0.0285], +10 / -4.

### 5.1 Deciding: D1 (bank-np, MassSpecGym-absent, n 10)

| arm | delta [90% CI] | rank 1 | CI lower >= 0 | net >= +2 | lost 0 | verdict |
|---|---|---|---|---|---|---|
| A1 final 2 + V vs final 2 | +0.0500 [+0.0000, +0.1500] | +1 / -0 | holds | **+1: fails** | holds | **FAIL** |
| A2 final 2 + b15 + V vs final 2 + b15 | +0.0500 [+0.0000, +0.1500] | +1 / -0 | holds | **+1: fails** | holds | **FAIL** |

Exposure on D1:
- 9 of the 10 lists are eligible.
- The vote is active on 6 of them, and the q 0.5 margin lock holds rank 1 on 2.
- The vote therefore had 4 open lists to work on. It moved rank 1 on one of them: m_d1675b, whose truth went from
  rank 2 to rank 1.

Per 3.4 the D1 FAIL is final: **KILL**.

### 5.2 Information reads (no verdict)

| set | n | A1: F2+V vs F2 | A2: F2b15+V vs F2b15 | b15: F2b15 vs F2 |
|---|---|---|---|---|
| np all (leak-inflated) | 222 | +0.0128 [-0.0024, +0.0282] +10/-4 | +0.0048 [-0.0103, +0.0197] +8/-5 | +0.0137 [+0.0040, +0.0255] +5/-0 |
| np relaxed (absent + MSG test) | 16 | +0.0312 [+0.0000, +0.0938] +1/-0 | +0.0000 [-0.0625, +0.0625] +1/-1 | no fire |
| np honest-95 | 95 | +0.0010 [-0.0227, +0.0247] +3/-3 | -0.0078 [-0.0291, +0.0131] +2/-3 | +0.0219 [+0.0000, +0.0439] +3/-0 |
| np cv178 (bank-np lists) | 178 | +0.0166 [-0.0004, +0.0336] +8/-2 | +0.0066 [-0.0097, +0.0231] +6/-3 | +0.0170 [+0.0053, +0.0308] +5/-0 |
| np weak | 98 | +0.0292 [+0.0060, +0.0553] +6/-1 | +0.0161 [-0.0079, +0.0416] +5/-2 | +0.0208 [+0.0036, +0.0424] +3/-0 |
| np non-weak | 124 | -0.0001 [-0.0196, +0.0198] +4/-3 | -0.0042 [-0.0226, +0.0135] +3/-3 | +0.0081 [+0.0000, +0.0202] +2/-0 |
| v1 all (GL/ICE-honest, drug-like) | 400 | +0.0285 [+0.0177, +0.0399] +20/-5 | +0.0266 [+0.0157, +0.0383] +19/-5 | +0.0107 [+0.0038, +0.0185] +7/-0 |
| v1 weak | 268 | +0.0359 [+0.0211, +0.0508] +18/-4 | +0.0342 [+0.0187, +0.0502] +17/-4 | +0.0103 [+0.0022, +0.0199] +5/-0 |
| v1 non-weak | 132 | +0.0135 [+0.0001, +0.0288] +2/-1 | +0.0111 [-0.0020, +0.0263] +2/-1 | +0.0113 [-0.0004, +0.0242] +2/-0 |

- **Neither arm meets the bar on any set**, the leak-inflated ones included. Every bank-np set fails on the CI or
  on the lost limit, and bank v1 fails on the lost limit (5 > 4).
- **Redundancy.** On bank-np the vote adds +0.0128 after final 2 but only +0.0048 after b15. F2b15+V vs F2 is
  +0.0185, against +0.0137 for b15 alone, so the two levers share most of their fires.
- **Position.** G5's position (vote before NLC) reads +0.0135 and A1 reads +0.0128: no difference.

### 5.3 Where the bank-np gain comes from (memorisation)

This uses the pre-registered instrument from 3.5. For the vote alone, it reports the truth's rank within the list,
on non-library lists that hold the truth, split by MassSpecGym fold:

| fold | n | vote top-1 | vote MRR | fork list's own top-1 |
|---|---|---|---|---|
| train | 163 | 0.521 | 0.670 | 0.822 |
| val | 9 | 0.111 | 0.271 | 0.778 |
| test | 4 | 0.500 | 0.548 | 1.000 |
| absent | 6 | 0.167 | 0.420 | 0.667 |
| bank v1 (all absent; drug-like) | 279 | 0.570 | 0.716 | 0.688 |

- **Off-train NP is weaker.** Pooling val, test and absent, the vote puts the truth first in 4 of 19 lists (0.21).
  On the train fold it does so in 85 of 163 (0.52). Fisher exact test, two-sided: p 0.014, odds ratio 4.1.
  - The fork's own top-1 on the same lists is about the same (15 of 19 = 0.79, vs 0.82). The off-train lists are
    not harder; the vote is weaker on them.
- **A1 by fold on bank-np** (post hoc, computed after the D1 read; it does not change the verdict):
  - Train (n 197): +0.0161 [+0.0003, +0.0323], +9 / -3.
  - Off-train (n 25): -0.0133 [-0.0667, +0.0400], +1 / -1. The gain is m_d1675b (absent fold) and the loss is
    m_bfc345 (val fold).
  - 9 of the 10 rank-1 gains are trained structures.
  - A2 off-train: -0.0333 [-0.1000, +0.0267], +1 / -2.
- **Drug-like structures are not the test's case.** On bank v1 the vote is as strong as on trained NP (0.57). But
  the test's non-library lists are mostly NP class 2 and 3, which by construction are not in MassSpecGym (1.5). The
  off-train NP row is the test-like one, and there the vote is weak (n 19).
- **b15** (post hoc, same split by fold):
  - Its 5 bank-np rank-1 gains (m_039acb, m_142be9, m_59c239, m_ebbd9b, m_efce01) are all MassSpecGym-train
    structures. It fires on none of the 25 off-train ones.
  - Arm b requires stock ICE and GL to score the challenger above the leader, so b15 carries the same exposure.
  - Its only honest read is bank v1 (+0.0107, +7 / -0). That is the view that over-predicted this family on the
    board (section 4).
  - Its board cousin L3 read 0.000 where bank-np said +0.0088.
  - This is not a G9 verdict on b15, which was not pre-registered here. It is a caution for main's finals.

### 5.4 D2 (G8's honest bank)

- **Not landed** at 12-08 19:50 UTC. There is no `casmi26-0527-bank-npcv_v1` output and no
  docs/G8_HONEST_BANK.md.
- Under 3.4, D2 cannot change the verdict.
- **Dry run of the replay** on bank-np's own lists with G8's cv178 truths (log in scratch only):
  - F2 parity 178 / 178.
  - A1 +0.0166 [-0.0004, +0.0336], +8 / -2. This is the cv178 row above.
  - It fails the bar: the CI lower bound is below 0, and 2 lost is more than the 1.78 limit.

## 6. Verdict and hand-off

### 6.1 KILL

- No src0 arm was built. No CPU check, no kernel push, no GPU push. G9 has nothing to submit. (Superseded at 20:35
  UTC by main's request: section 7 builds two arms; the verdict stays KILL.)
- The evidence:
  - the pre-registered D1 FAIL;
  - neither arm passes the bar on any set;
  - the bank-np gain sits on structures the forward models trained on (5.3).
- For main's finals:
  - The GL+ICE vote's bank-np +0.0135 should not be counted as an expected public gain.
  - The same caution weighs on b15's +0.0137 (5.3): every rank-1 gain it has on bank-np is a MassSpecGym-train
    structure.

### 6.2 One-command replay for main (D2, information only)

```
nice -n 10 python scripts/g9_glice_vote.py g8 --bank-dir dist/kaggle/output/casmi26-0527-bank-npcv_v1 \
    --truth data/processed/bank_np/run222/bank_truth.parquet --test data/processed/bank_np/run222/bank_test.parquet \
    --json logs/g9/g8.json
```

- G8's assembled bank keeps all 222 lists (docs/G8_HONEST_BANK.md section 2). This form computes the swap caps and
  the q 0.5 lock over all 222 lists, as the kernel does. Read D2 on its `cv178` row (n 178) and its `cv178_glice`
  row (n 8).
- The 3.7 form (cv178 truth and test) loads 178 lists only.
- On bank-np's own lists the two forms give identical cv178 rows. Dry runs: F2 parity 222 / 222 and 178 / 178;
  A1 cv178 +0.0166 [-0.0004, +0.0336], +8 / -2, in both.
- It runs in under a minute on CPU.
- It prints the 3.4 bar for A1 and A2 on all 178 molecules and on the GL/ICE-honest 8.
- It also prints exposure, the vote's in-list strength by MassSpecGym fold, and the b15 read on G8's CV-checkpoint
  lists.
- If the bank directory has no `bank_lists_nlc.csv`, NLC is recomputed with `eval_bank_all.step_nlc`.

## 7. Built arms (main's request, 12-08 20:35 UTC; the KILL stands)

Main asked for the two arms after G8's honest bank read A1 at +0.0142 [-0.0026, +0.0308], +7 / -2 on cv178.
G10's board probes measure the MassSpecGym-train share of the test's correct leaders. If that share is high, the
GL/ICE memorisation transfers to the test, and A1 may deserve a final. The pre-registered verdict (section 6) does
not change.

Builder: `scripts/make_g9_vote.py` (own file). It imports `scripts/make_fast.py` and `scripts/make_noswap.py`
read-only. Cell driver: `scripts/g9_vote_cell.py`. Tests: `tests/test_g9_vote_arms.py`. Replay:
`scripts/g9_glice_vote.py arms`. Notebooks are in `dist/kaggle/fast/`.

### 7.1 The two notebooks

| arm | board kernel (GPU T4) | CPU check copy | chain after STRAT | cells / gate / vote | code sha256 (16) |
|---|---|---|---|---|---|
| vote-swap: A1 as pre-registered | `casmi26-0527-fix-nlc-vote-swap-src0` | `g9-fast-cpu-vote-swap` v1 COMPLETE | NLC -> vote -> swap a15 -> W10 dedup -> proof | 46 / 9 / 42 | `6ce7dcfa3eed19fd` |
| vote-noswap | `casmi26-0527-fix-nlc-vote-noswap-src0` | `g9-fast-cpu-vote-noswap` v2 COMPLETE | NLC -> vote -> swap (off) -> W10 dedup -> proof | 46 / 9 / 42 | `9b1a5c2c3fd477c6` |

- **vote-swap** is final 2's fast notebook (`make_fast.build('swap-fix-nlc-src0')`, code `1dbedfc69b11d8db`) plus
  one new cell, `g9-glice-vote`, placed right after NLC. All 45 other cells are byte-identical.
- **vote-noswap** is the same notebook with G11's one-line switch in the swap cell (`make_noswap.switch_text`: the
  run guard becomes `if False and __name__ != 'c2_test':`, so the cell only defines). 44 cells are byte-identical to
  final 2. Without the vote cell, the notebook equals G11's no-swap twin cell for cell. My first build deleted the
  swap cell instead (CPU copy v1); it was rebuilt on G11's switch once docs/G11_NOSWAP.md landed, so the two
  no-swap notebooks differ only by the vote.
- The two arms differ only in that one swap-cell line.
- Neither arm uses GL-ft or swap-b. Nothing new is mounted: same 23 datasets, the scorer-v80 kernel source and the
  fork's Docker image, as in final 2.

### 7.2 The vote cell

- **Text.** Settings (the frozen 3.1 spec) + `scripts/hj_cell.py`'s fusion helpers + `scripts/g9_vote_cell.py`'s
  driver + the call.
  - The helpers are `_hj_zscores`, `_hj_family_ranks`, `_hj_fuse`, `_hj_orders`, `_hj_list`, `_hj_fork_margin`,
    `_hj_quantile`, `_hj_fork_scores`, `_hj_library_max`, `_hj_check` and 4 small ones. They are extracted from
    hj_cell.py by name, verbatim: the code of the DreaMS cell that ran in the scored #15 / #16 arms.
  - The driver is about 150 lines.
- **Inputs.** It reads the e160 cell's own export `_C2_E160_STATE` (the six member-score dicts the swap cell also
  reads), `submission.csv`, `frozen_candidate_evidence.parquet` and `LIB_MAX`. No model, no RDKit, no mount.
- **Fail closed.** These keep `submission.csv` byte for byte:
  - a missing export, or an e160 status other than `applied`;
  - no GL or ICE dict;
  - a session past 8.80 h;
  - a missing evidence file, a bad column, or any error.
  The scoring rerun never raises. It writes `g9_vote_audit.json` and `submission_pre_g9vote.csv`, and prints a
  `[g9v]` line.
- **Fast commit.** The cell sits after the W19 gate, so a fast commit never runs it. Its first full run is the
  scoring rerun. That is why the parity below executes the exact cell text on kernel inputs.
- **The vote and the swap act on different lists.** Swap arm a fires only on ICE-blind lists, those where neither
  ICE nor GL scored any candidate. On those lists the vote is inactive.
  - Lists the vote changed vs lists the swap changed: bank-np 183 vs 3, honest bank 183 vs 5, overlap 0.
  - After the vote, the swap fires on the same lists as without it.
  - So the effects add exactly: "vote-swap vs final 2" = "vote-noswap vs final 2 noswap" in every row of 7.5.

### 7.3 Checks

- **Parity: the exact cell text vs the offline replay.** `make_g9_vote.py parity` executes the cell with the fork's
  globals stubbed from a bank dump: the NLC lists as `submission.csv`, the kernel's
  `frozen_candidate_evidence.parquet`, its `LIB_MAX`, and the six dicts of `bank_e160_state.json`. The result is
  compared with `g9_glice_vote.vote` (the replay behind every number in sections 5 and 7.5).

  | bank | lists equal | library_max equal | lock threshold (cell = replay) | locked | rank-1 changes | cell time |
  |---|---|---|---|---|---|---|
  | bank-np | 222 / 222 | yes | 0.275969 | 100 / 199 | 15 | 0.05 s |
  | bank v1 | 400 / 400 | yes | 0.571316 | 174 / 347 | 36 | 0.08 s |
  | G8's honest bank | 222 / 222 | yes | 0.285459 | 100 / 199 | 13 | 0.07 s |

- **Structure.** `make_g9_vote.py smoke` and `rerun_report` assert:
  - the cell order is final 2's plus the vote cell right after NLC (next: the swap cell);
  - every other cell equals final 2's, except the swap cell's G11 line in vote-noswap;
  - vote-noswap minus the vote cell equals G11's twin;
  - the COMMIT_MODE reads (8) equal final 2's;
  - the fast prefix (cells 0-9, gate included) equals final 2's;
  - the src0 scan finds 0 uses on 209 layers; `make_src0.static_checks` 0;
  - the W19 gate stub run behaves as in W19.
- **`make_src0.py check`:** CHECK OK for both notebooks.
- **`tests/test_g9_vote_arms.py`, 11 tests:**
  - the cell text: the hj helpers are verbatim, the settings equal the frozen spec and `g9_glice_vote.VOTE`, and
    the lint passes;
  - the frozen spec computed by hand on synthetic lists: an unlocked list's leader moves, a locked list keeps rank
    1 and re-sorts ranks 2..n, and library and ICE-blind lists stay untouched;
  - fail-closed in 5 cases: no export, e160 failed, no evidence file, session guard, bad columns. Each keeps the
    file byte for byte and raises in a commit run;
  - off and no-eligible runs;
  - bank-np parity 222 / 222;
  - both notebooks: structure, make_src0 check, and tampering caught (another cell, the vote cell, a new
    COMMIT_MODE reader, a deleted swap cell);
  - the builder matches `dist/`.
- **Full `pytest -q`:** 763 passed, 1 skipped (the real-kernel W19 test; no ipykernel).
- **Kaggle CPU checks** (free; private, no accelerator, final 2's sources and image):
  - Both COMPLETE: `g9-fast-cpu-vote-swap` v1 (last log line 45 s) and `g9-fast-cpu-vote-noswap` v2 (53 s).
  - Both logs show `[w19] fast commit: Stage 0 ok (pipeline source sha256 cb9e98a1d1bbee95, 8 modules, bundle
    casmi_spectrum_model_v1); submission.csv placeholder 400 rows x 25 guesses, sha256 dcbae0ebd972ad2a`, the same
    line as W19's final 2 copies.
  - `validate_submission.py`: OK rows 400, 25 guesses x 400, unparsable 0.
  - Outputs: `dist/kaggle/output/g9-fast-cpu-vote-{swap_v1,noswap_v2}/`.

### 7.4 Rerun time added and GPU fast commits

- **Rerun time.** The vote cell took 0.05-0.08 s on 222-400 lists locally (7.3); pure Python plus numpy on dicts
  already in memory. Expect well under 1 s in the rerun. vote-noswap also skips the swap cell, which took 2.8 s
  (bank-np) and 2.2 s (bank v1) in the bank kernels. Against G4's 2.7-3.9 h of free rerun time this is nothing, and
  no guard moves.
- **GPU fast commits.** Both COMPLETE and valid. Pushed by `make_g9_vote.py push --requeue 2 --queued-exit-s 330`
  with a lease and gpu_slots showing 0 / 2 busy; quota 0.60 h before.
  - Each first push stayed QUEUED for 10 min with both slots free. The script deleted that kernel (our own, per the
    AGENT_RULES stuck-queue rule) and re-pushed it fresh. Each re-push ran at once.

  | kernel | version | pushed (UTC) | state | last log line | placeholder (`validate_submission.py`) |
  |---|---|---|---|---|---|
  | `casmi26-0527-fix-nlc-vote-swap-src0` | 1 | 21:04, deleted 21:14, re-pushed 21:14:56 | COMPLETE | 29 s | OK rows 400, 25 x 400, unparsable 0, sha256 `dcbae0eb...` |
  | `casmi26-0527-fix-nlc-vote-noswap-src0` | 1 | 21:20, deleted 21:30, re-pushed 21:30:58 | COMPLETE | 35 s | OK rows 400, 25 x 400, unparsable 0, sha256 `dcbae0eb...` |

  - Both logs show the `[w19] fast commit: Stage 0 ok (pipeline source sha256 cb9e98a1d1bbee95, 8 modules, ...)`
    line.
  - GPU quota after both: 0.58 h, so the two commits together cost about 0.02 h (about 0.6 GPU min each by the
    quota counter). Both leases are removed.
  - Outputs: `dist/kaggle/output/casmi26-0527-fix-nlc-vote-{swap,noswap}-src0_v1/`. Push log:
    `dist/kaggle/fast/g9_pushes.jsonl`.

### 7.5 Replays: the MassSpecGym-train / off-train split

`python scripts/g9_glice_vote.py arms --json logs/g9/arms.json`. The chains are the kernel's, on all 222 lists: the
fork -> NLC from the bank, then the vote, then swap a15 as replayed (final 2's replay equals the kernel's finals
222 / 222). Off-train = val + test + absent.
- On G8's honest bank, ICE and GL are stock and the four jnliang scorers are Stage-1 CV. Main's cv178 number is
  reproduced: +0.0142 [-0.0026, +0.0308], +7 / -2.
- G11's no-swap read is reproduced: +0.0114 [+0.0030, +0.0202], +4 / -0.

| pair | split (n) | honest cv178 | bank-np cv178 (leaky) | bank-np 222 (leaky) |
|---|---|---|---|---|
| vote-swap vs final 2 (= vote-noswap vs final 2 noswap) | all (178 / 178 / 222) | +0.0142 [-0.0026, +0.0308] +7/-2 | +0.0166 [-0.0004, +0.0336] +8/-2 | +0.0128 [-0.0024, +0.0282] +10/-4 |
| | MSG train (156 / 156 / 197) | +0.0183 [+0.0030, +0.0342] +6/-1 | +0.0211 [+0.0052, +0.0381] +7/-1 | +0.0161 [+0.0003, +0.0323] +9/-3 |
| | off-train (22 / 22 / 25) | -0.0152 [-0.0871, +0.0492] +1/-1 | -0.0152 [-0.0758, +0.0454] +1/-1 | -0.0133 [-0.0667, +0.0400] +1/-1 |
| vote-noswap vs final 2 | all | +0.0256 [+0.0069, +0.0442] +11/-2 | +0.0224 [+0.0044, +0.0408] +10/-2 | +0.0175 [+0.0017, +0.0339] +12/-4 |
| | MSG train | +0.0248 [+0.0078, +0.0425] +8/-1 | +0.0243 [+0.0076, +0.0419] +8/-1 | +0.0187 [+0.0024, +0.0351] +10/-3 |
| | off-train | +0.0318 [-0.0568, +0.1152] +3/-1 | +0.0091 [-0.0667, +0.0833] +2/-1 | +0.0080 [-0.0587, +0.0747] +2/-1 |
| final 2 noswap vs final 2 (G11's lever, information) | all | +0.0114 [+0.0030, +0.0202] +4/-0 | +0.0058 [+0.0002, +0.0118] +2/-0 | +0.0046 [+0.0001, +0.0113] +2/-0 |
| | MSG train | +0.0064 [+0.0000, +0.0160] +2/-0 | +0.0032 [+0.0000, +0.0096] +1/-0 | +0.0025 [+0.0000, +0.0076] +1/-0 |
| | off-train | +0.0470 [+0.0015, +0.0939] +2/-0 | +0.0242 [+0.0000, +0.0697] +1/-0 | +0.0213 [+0.0000, +0.0613] +1/-0 |

MRR on honest cv178:

| chain | MRR |
|---|---|
| final 2 | 0.8350 |
| vote-swap | 0.8492 |
| final 2 noswap | 0.8464 |
| vote-noswap | 0.8606 |

How to read it:
- **The vote's gain sits on MassSpecGym-train truths**, the same on the honest bank as on the leaky one: +0.018,
  +6 / -1. Off-train it is -0.015, +1 / -1, on n 22. This is the section 5.3 finding, unchanged by the honest
  scorers, because the vote uses only the stock GL / ICE.
- **vote-noswap = the vote + G11's no-swap**, exactly additive (7.2). Its off-train +0.032 comes from the no-swap
  part (+0.047, +2 / -0), not from the vote.
- **Which to use, if any:**
  - vote-swap is the pre-registered A1.
  - vote-noswap is the vote on G11's base.
  - If main takes G11's no-swap as the base, the vote's increment over it is the same +0.0142 (+7 / -2), with the
    same MassSpecGym dependence.
  - G10's measurement is the deciding input. If the test's non-library correct leaders are mostly
    MassSpecGym-train structures, the train row applies. If they are mostly class 2 / 3 (1.5), the off-train row
    applies.

### 7.6 Submit commands (main only; G9 never submits)

Submit a version only after its GPU fast commit is COMPLETE and its fetched placeholder validates (7.4). Both v1
are COMPLETE and validated (12-08 21:35 UTC), so both commands are ready. The commit output is the dummy file; only
the scoring rerun's output counts.

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-fix-nlc-vote-swap-src0 --version 1 --config swap_fix_1234_nlc_glicevote_src0 --local-score "n/a (fast commit; rerun = final 2 swap-fix-nlc-src0 v1 + the G9 vote cell after NLC; honest cv178 vs final 2 +0.0142 [-0.0026, +0.0308] +7/-2: MSG-train +0.0183 +6/-1, off-train -0.0152 +1/-1)" --message "final 2 + stock GLACIER + ICEBERG open vote after NLC (z-sum RRF W 0.5, q 0.5 margin lock; G9 A1 as pre-registered), src0 (no PubChem source-group column); fast commit (G9)"
python3 scripts/kaggle_submit.py --kernel casmi26-0527-fix-nlc-vote-noswap-src0 --version 1 --config swap_fix_1234_nlc_glicevote_noswap_src0 --local-score "n/a (fast commit; rerun = G11 no-swap twin of final 2 + the G9 vote cell after NLC; honest cv178 vs final 2 +0.0256 [+0.0069, +0.0442] +11/-2 = vote +0.0142 + no-swap +0.0114)" --message "final 2 with the sanpier swap off (G11 switch) + stock GLACIER + ICEBERG open vote after NLC (z-sum RRF W 0.5, q 0.5 margin lock), src0 (no PubChem source-group column); fast commit (G9)"
```

Rebuild and checks:

```
python3 scripts/make_g9_vote.py notebook && python3 scripts/make_g9_vote.py smoke && python3 scripts/make_g9_vote.py parity
python3 scripts/make_src0.py check dist/kaggle/fast/casmi26-0527-fix-nlc-vote-swap-src0.ipynb
python3 scripts/make_src0.py check dist/kaggle/fast/casmi26-0527-fix-nlc-vote-noswap-src0.ipynb
```
