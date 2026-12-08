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

Pending (sections 4 to 6).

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
