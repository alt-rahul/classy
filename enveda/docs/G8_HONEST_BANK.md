# G8: the honest NP bank (2026-12-08)

Task (main, gold-hunt wave): bank-np (`dist/kaggle/output/casmi26-0527-bank-np_v1`, 222 np-examples, final MRR
0.854) is leak-inflated: the e160 cell loads jnliang's Stage-2 `final_*` checkpoints, refit on 100% of
train.parquet, which holds the np-examples. Build and run an honest NP bank from jnliang's published Stage-1 CV split
(TimNP-CV-500) and replay every arm that hinges on bank-np on it: G4's arm-b cap 15, final 1, final 2, and the board
calibration pairs. G9 runs the GL + ICE open vote on it.

Script: `scripts/g8_honest_bank.py` (own file). No submission, no GPU push, no third-party code executed locally
(jnliang's code and configs read as data; the scorers run only inside our own private Kaggle kernels), no
`pc_src_mask` / `src_mask`, no NIST data.

## 0. Answer first

**The honest bank landed at 12-08 20:16 UTC**, on CPU batch sessions only (no GPU):
`dist/kaggle/output/casmi26-0527-bank-npcv_v1` with truths `data/processed/bank_np/cv178` (178 np-examples, the
bank-np run molecules in TimNP-CV-500). Everything below reads those 178; G9's MassSpecGym split (main's addition)
gives 156 MassSpecGym-train and 22 off-train truths.

- **The leak is large.** The final checkpoints memorise the np-examples. Scored alone inside the fork's own lists
  (top 25 + analog), the truth's top-1 rate goes from leaky to honest:
  - V9 0.635 -> 0.174;
  - V10 0.461 -> 0.163;
  - CrossPhys 0.208 -> 0.067;
  - V11 0.124 -> 0.107.

  The fork's rank 1 hardly moves (e160 locks it; fork MRR 0.8460 -> 0.8450). **Every lever that lets the four
  scorers vote on rank 1 reads lower on the honest bank. Swap-b, b15, W4-a and the swap-b-last of #16 change
  sign.**
- **b15 (G4) is negative on the honest bank. Do not ship either b15 arm.**
  - final 2 + b15 vs final 2: leaky +0.0170 [+0.0053, +0.0308], +5 / -0 -> **honest -0.0112 [-0.0225, +0.0000],
    +1 / -5**.
  - final 1 b15 vs final 1: leaky +0.0075, +2 / -0 -> **honest -0.0056 [-0.0140, +0.0000], +0 / -2**.
  - Mechanism: with honest scorers, the 6-of-6 arm fires on lists whose truth is already rank 1 (5 of the 7 extra
    fires on cv178 turn a correct rank 1 into rank 2). With leaky scorers it fired on lists with the truth at rank
    2-6 (5 gains).
  - Neither the gains nor the losses touch an off-train truth: b15 fires on none of the 22.
  - **The MassSpecGym question does not rescue b15.** On the MassSpecGym-train truths alone, where stock ICE and GL
    still remember the structures, b15 reads -0.0128 [-0.0256, +0.0000], +1 / -5. Its bank-np gain came from the
    jnliang scorers' train.parquet leak. That leak cannot reach the test, whose molecules are not in train.parquet,
    whatever fraction of them is in MassSpecGym.
  - G9's independent replay (`scripts/g9_glice_vote.py g8`) reads the same: -0.0112 [-0.0225, +0.0000], +1 / -5.
- **Swap-b at cap 10 (#14 vs #12) is negative too:** -0.0042 [-0.0140, +0.0056], +1 / -3 (leaky +0.0110,
  +3 / -0; board 0.000). **Final 2 now leads final 1:** +0.0056 [-0.0028, +0.0169], +3 / -1 (leaky -0.0096,
  +0 / -3).
- **The swap itself (arm a, in both finals) costs on honest NP lists:** #12 vs #7 -0.0114 [-0.0202, -0.0030],
  +0 / -4. The fork without the swap beats final 2 by +0.0100 [+0.0014, +0.0199], +4 / -0. The board read #12 as
  +0.004, which is half a public rank-1 change. Two of the four losses are the MassSpecGym-absent molecules m_3e673f
  and m_ee12fc (off-train delta -0.0470). This is a flag for main, not a verdict.
- **GL + ICE open vote (G9's replay, information):** A1 on cv178 +0.0142 [-0.0026, +0.0308], +7 / -2; on cv178 GL/ICE
  honest (n 8) +0.0729 [+0.0000, +0.1875], +1 / -0. Both fail G9's bar, so G9's KILL stands.
- **Board calibration (cv178, leaky -> honest, board in brackets):**
  - Closer to the board: #14 vs #12 goes +0.0110 -> -0.0042 (0.000).
  - Right sign but overshot: W4-a vs #7 goes +0.0013 -> -0.0142 (-0.004).
  - Further from the board: #12 vs #7 goes -0.0058 -> -0.0114 (+0.004), and #16 vs #15 goes +0.0015 -> -0.0105
    (+0.004).
  - DreaMS keeps its sign: -0.0273 -> -0.0303 (-0.022).
  - G9 (section 4) found six of the seven board reads within one public rank-1 change (about 0.008) of zero, so no
    bank can be shown to predict the board on these pairs. Section 5.4 has the table.
- **Parity:**
  - The rescore kernels run bank-np's own e160 source.
  - Mode `final` on CPU reproduces bank-np's GPU dicts: Pearson 1.0000 / 1.0000 / 0.99999 / 1.0000 (V10 / V9 / CP /
    V11), per-list Spearman median 0.999-1.000.
  - Replaying bank-np's own dicts gives the kernel's lists byte for byte at every stage (222 / 222).
  - The CPU-final dicts replayed through the chain: no truth moves on cv178, and b15 reproduces +0.0170, +5 / -0.
    So the flip is the checkpoints, not CPU numerics (section 5.1).

## 1. Source review: jnliang's split and checkpoints (static)

Downloaded as data into `data/external/jnliang_training_code/` (gitignored): `README.md`,
`checkpoint_configs.json`, `timnp_cv500_inchikey14.csv`, `val1000_inchikey14.csv`,
`cv_excluded_train_inchikey14.csv` (jnliang/casmi26-scorers-training-code, CC0). The training scripts were listed and
read in the scratchpad, never run.

- Stage 1 (`best_validation_*.pt`, `v7_*_xinst_best/`): Murcko-scaffold-disjoint CV. TimNP-CV-500 (206
  enveda-np-examples + 294 enveda-180 NPs) and val1000 are held out, and every train molecule sharing a Murcko
  scaffold with them is quarantined (7,718 train InChIKey14 excluded: 492 timnp_cv500, 8 timnp_cv500 + val1000, 992
  val1000, 6,226 quarantined same scaffold).
- Stage 2 (`final_*.pt`, `v7_*_xinst_final/`): retrained from scratch on 100% of train.parquet (275,810 molecules),
  so on every np-example.
- README: "Downstream public inference notebooks (such as `e160` and its derivatives) use `final_*` checkpoints (or
  `CV + final` 2-seed blends for V10/V11) ... when running leak-free local evaluation on `TimNP-CV-500` ... swap to
  the corresponding Stage-1 CV checkpoints bundled in each checkpoint dataset." That is what G8 does.
- Caveat (selection, not training): the Stage-1 files are the best epoch on a validation score that includes
  TimNP-CV-500 (best epochs 12 to 21). That is a mild optimism on the same molecules, much smaller than training
  on them.

### 1.1 What the e160 cell loads (decoded from the pushed bank-np notebook, cell 38, zlib + base64 layer)

| scorer | bank-np / finals load | sha256 | G8 honest load (Stage 1) | sha256 | CV TimNP MRR25 (np-examples 206) |
|---|---|---|---|---|---|
| V10 FwdFrag | 2-seed average: `final_v10_fwdfrag.pt` + `best_validation_v10_fwdfrag.pt` | 64275fe9 / 40ca5556 | `best_validation_v10_fwdfrag.pt` only (the CV branch of the blend) | 40ca5556 | 0.827 (0.627) |
| V9 FwdFrag | `final_v9_fwdfrag.pt` | 34824f22 | `best_validation_v9_fwdfrag.pt` | 91940b29 | 0.814 (0.603) |
| V7 CrossPhys head | `final_crossphys.pt` on the `v7_g_xinst_final` backbone | c9743ffe / ade22124 | `best_validation_crossphys.pt` on `v7_g_xinst_best` (the pair it was trained on: config `backbone: best_validation_model.pt`) | 4dbb878c / cbdf2c17 | 0.758 (0.529) |
| V11 IsomerCross | 0.6 `best_validation_v11_isomercross.pt` + 0.4 `final_v11_isomercross.pt` | 27684f92 / ff2ef465 | `best_validation_v11_isomercross.pt` only (the CV branch) | 27684f92 | 0.750 (0.504) |

- The four scorers are loaded only in the e160 cell. No other layer of the bank-np notebook (213 decoded layers)
  names a jnliang file (grep over all decoded layers: only cell 38's zlib + base64 layer).
- The honest e160 source makes five exact one-time text edits (`CV_SUBST`), then a pin block checks the sha256 of
  every checkpoint it loads against `checkpoint_configs.json`, and in mode `cv` it asserts that no `final` file is
  among them. The kernel log prints the list (`[g8] scorer checkpoints`).

## 2. Design: rescore e160 step 3, inherit the rest, replay the tail

The jnliang checkpoints enter the pipeline only at e160 step 3 (the four scorer dicts). So an honest bank needs:

1. Everything upstream of e160, unchanged: bank-np's own `submission_pre_e160.csv`, `frozen_candidate_evidence`,
   `bank_dump.json` (LIB_MAX), and the exact candidate lists its scorers saw (`top25_by_mid` of
   `bank_e160_state.json`: the pre-e160 top 25 plus the AN2 analog). These do not read the checkpoints, and they
   carry bank-np's masks unchanged (section 3).
2. e160 step 3 rescored with the Stage-1 checkpoints. CPU kernels `g8-npcv-{mode}-p{part}` (private, internet off,
   the fork's pinned docker image) run bank-np's own e160 source through step 3 only, on the 222 lists, sharded by
   list. Mode `cv` is the honest substitution; mode `final` is the unchanged source on CPU (parity control against
   bank-np's GPU dicts).
3. e160 steps 4-6 and the tail replayed offline with the chain W20 verified to equal the kernel on 222 / 222 lists at
   every stage (`make_iceft.e160_replay` -> STRAT -> NLC -> swap arm a15): FC (w_spec 0, scorer-free), AN2,
   ICEBERG + GLACIER (stock dicts inherited), the six-scorer fusion, then STRAT, NLC, and the swap arms on the new
   dicts.

`assemble` writes the honest bank directory `dist/kaggle/output/casmi26-0527-bank-npcv_v1`: bank-np's files, with
the four scorer dicts replaced (`bank_e160_state.json`, `w4_scores.json`), every list file from e160 on replayed
(`submission_pre_strat.csv`, `submission_pre_rrf.csv`, `bank_lists_fork.csv`, `submission_pre_nlc.csv`,
`bank_lists_nlc.csv`, `submission_pre_c2probe.csv`, `bank_lists_final.csv`, `submission.csv`), `bank_swap_all.json`
recomputed, and `g8_manifest.json`. A self-check first replays bank-np's own dicts and must equal the kernel's lists
on 222 / 222 at every stage.

Molecules: 178 = the 222 run molecules of bank-np that are in TimNP-CV-500 (`data/processed/bank_np/cv178`, 440
spectra). All 178 are in `cv_excluded`; the other 44 run molecules are in Stage-1 train (not scored, but kept as
lists: the swap caps, eligibility order and the DreaMS quantile lock are computed over all 222 lists, as in the
kernel). The 28 heavy np-examples (above 600 Da) of TimNP-CV-500 were never run by bank-np (they need the full bank
kernel, section 5).

## 3. Honesty table

| component | where | bank-np | honest bank (cv178) |
|---|---|---|---|
| V10, V9, V7 CrossPhys (+ V7-G backbone), V11 | e160 step 3 | `final_*`: trained on all np-examples | Stage-1 CV: TimNP-CV-500 and its scaffolds never trained on (epoch selection saw them) |
| train-built libraries (spectrum cache, analog library, D-L1 anchors, UNIQ, VT parents, E180X sets, member keys) | frozen pipeline + fork | masked: the 265 InChIKey14 of `bank_exclude_ik14.txt` (bank structures and their metric-key twins, 57,273 rows) leave train.parquet in the kernel | same (inherited) |
| NPX / NPF tables | fork cells 22-23 | metadata of the full file; a bank answer stays in the table only if it is an NP table entry | same |
| external libraries (GNPS full, knowledge ext-ref) | frozen pipeline | not filtered (cv178: 43 GNPS-full hits, 24 ext-ref hits flagged in the truth) | same |
| FPNet (`fpnet_fold0`, `fpnet_full1`), v3 LightGBM ranker, neural scores (`final_model.pt`: scorer-train-v80 + public v1 anchor), FR 3-25 re-ranker (`fr_model.pt`), VT tier neural (scorer-v2, x1full) | upstream of e160 | provenance not established; `full1` / `final_model` names suggest all-train fits | same (not changed by G8) |
| ICEBERG, GLACIER (stock, ahmedberatozer) | e160 step 5, swap arms | MassSpecGym-trained (G9 section 1) | same (G9's subsets decide) |
| DreaMS-GINE (#15, #16 arms) | offline replay | excluded the 250 panel keys: honest | honest |
| GLACIER-ft (W15 P4R) | offline | honest on its own fold only (honest95) | not used here |

So the honest bank removes the leak of the four jnliang scorers and nothing else. Upstream learned components may
still know the np-examples; the rank 1 they hand to e160 is the same in both banks.

## 4. Compute route and runtime

- **Route: (b) CPU batch sessions, sharded by list.** The four checkpoints enter only at e160 step 3, so the honest
  bank needs step 3 rescored and nothing else run. That costs 10-15 min per 111 lists on a 4-CPU batch session. GPU
  (0.63 h left until the 12-12 reset) and the TPU VM (a different image from the fork's pinned docker image) were
  not needed. No GPU lease, no GPU push.
- **Smoke** (4 lists, both modes, kernels `g8-npcv-{cv,final}-p0-smoke`):
  - v1 ERROR: `ModuleNotFoundError: rdkit`. The fork's main process gets RDKit 2026.3.3 from
    `metric/rdkit-2026-3-3-wheel` (frozen cell 2; bank-np's nlc_report.json records 2026.03.3). The setup cell now
    makes the same offline install and asserts the version.
  - v2 COMPLETE in 179 s (cv) and 229 s (final). The dump validated: 16 / 16 candidate keys, no missing list, the
    right checkpoints, and parity in mode final (section 5.1).
- **Full run** (pushed 19:58-20:09 UTC; `g8-npcv-cv-p0`, `-cv-p1`, `-final-p0`, `-final-p1`, v1 each, private,
  internet off, the fork's docker image, 4 CPUs, torch 2.11.0 on 2 threads):

  | kernel | lists | kernel s | e160 steps 1-3 s |
  |---|---|---|---|
  | g8-npcv-cv-p0 | 111 | 672 | 607 |
  | g8-npcv-cv-p1 | 111 | 773 | 723 |
  | g8-npcv-final-p0 | 111 | 908 | 856 |
  | g8-npcv-final-p1 | 111 | 1175 | 1102 |

  The cv shards landed at 20:11 and 20:16 UTC and the parity shards at 20:16 and 20:31 UTC. `assemble` plus
  `replay` ran locally in about 4 min. Total Kaggle CPU time was about 1 h.
- **Not run: the full GPU variant** (`dist/kaggle/g8/casmi26-0527-bank-npcv.ipynb`, `make_src0 check`: CHECK OK).
  - It is bank-np's whole notebook with the CV substitution, on the 206 TimNP-CV-500 np-examples (the 178 plus the 28
    above 600 Da that bank-np never ran).
  - It needs about 3 T4 hours, so only after the 12-12 reset. It adds 28 heavy molecules and changes nothing for the
    178.
  - The 294 enveda-180 NPs of TimNP-CV-500 would need their own bank dataset (structures, spectra, masks) and a 5 h
    GPU run. Not built.

## 5. Results (12-08 20:16 UTC; `replay`, logs/g8/replay.json)

### 5.1 The rescored dicts

| part | lists | candidate keys equal to bank-np | V10 Pearson / per-list Spearman (median) | V9 | CrossPhys | V11 |
|---|---|---|---|---|---|---|
| cv p0 | 111 | 444 / 444 | 0.986 / 0.969 | 0.957 / 0.919 | 0.831 / 0.760 | 0.985 / 0.972 |
| cv p1 | 111 | 444 / 444 | 0.986 / 0.962 | 0.956 / 0.909 | 0.867 / 0.809 | 0.987 / 0.970 |
| final p0 (parity) | 111 | 444 / 444 | 1.0000 / 1.000 | 1.0000 / 1.000 | 0.99999 / 0.999 | 1.0000 / 0.999 |
| final p1 (parity) | 111 | 444 / 444 | 1.0000 / 1.000 | 1.0000 / 1.000 | 0.99999 / 0.999 | 1.0000 / 0.999 |

- Mode final on CPU equals bank-np's GPU dicts up to fp16 noise. Mode cv moves CrossPhys the most (it changes
  backbone and head), then V9.
- `assemble`: the self-check replays bank-np's own dicts to the kernel's lists on 222 / 222 at e160, fork, NLC and
  final. The honest dicts change 219 e160 lists, 123 fork lists and 121 final lists. Rank 1 is unchanged up to NLC
  (e160 locks it) and changes in 6 final lists, all through the swap: arm a fires on 5 lists instead of 3.
- Parity of the CPU-final dicts through the same chain (`parity`):
  - Lists identical to the kernel's: 207 / 222 at e160, 212 / 222 at fork, NLC and final.
  - Final rank 1 identical on 222 / 222, and the same three arm-a fires.
  - On cv178 no truth moves (delta 0.0000 at every stage). The differences are fp16-vs-fp32 ties within ranks
    2-25 among non-truth candidates.
  - b15 on the CPU-final chain reproduces the leaky +0.0170 [+0.0053, +0.0308], +5 / -0 exactly.
  - **So the honest sign flip comes from the checkpoints, not from CPU numerics.**

### 5.2 How much the final checkpoints know (in-list, truth among the scored candidates of the fork's lists)

| scorer | split | n | leaky top 1 | honest top 1 | leaky MRR | honest MRR |
|---|---|---|---|---|---|---|
| v10 | all | 178 | 0.461 | 0.163 | 0.626 | 0.385 |
|  | msg_train | 156 | 0.468 | 0.167 | 0.632 | 0.389 |
|  | off_train | 22 | 0.409 | 0.136 | 0.582 | 0.352 |
| v9 | all | 178 | 0.635 | 0.174 | 0.748 | 0.370 |
|  | msg_train | 156 | 0.628 | 0.173 | 0.744 | 0.369 |
|  | off_train | 22 | 0.682 | 0.182 | 0.777 | 0.374 |
| cp | all | 178 | 0.208 | 0.067 | 0.404 | 0.246 |
|  | msg_train | 156 | 0.212 | 0.064 | 0.407 | 0.246 |
|  | off_train | 22 | 0.182 | 0.091 | 0.379 | 0.241 |
| v11 | all | 178 | 0.124 | 0.107 | 0.307 | 0.291 |
|  | msg_train | 156 | 0.109 | 0.090 | 0.290 | 0.275 |
|  | off_train | 22 | 0.227 | 0.227 | 0.422 | 0.399 |
| ice | all | 155 | 0.439 | 0.439 | 0.577 | 0.577 |
|  | msg_train | 143 | 0.462 | 0.462 | 0.595 | 0.595 |
|  | off_train | 12 | 0.167 | 0.167 | 0.369 | 0.369 |
| gl | all | 162 | 0.426 | 0.426 | 0.581 | 0.581 |
|  | msg_train | 145 | 0.462 | 0.462 | 0.616 | 0.616 |
|  | off_train | 17 | 0.118 | 0.118 | 0.287 | 0.287 |


- V9 and V10 lose about two thirds of their top-1 rate. CrossPhys loses about two thirds. V11 barely moves (it is
  weak on these lists either way).
- The drop is the same on MassSpecGym-train and off-train truths: this leak is train.parquet, not MassSpecGym.
- ICE and GL are the same dicts in both banks. Their off-train weakness (top 1 0.17 / 0.12 vs 0.46 on train) is G9's
  MassSpecGym memorisation.

### 5.3 Per-stage (kernel stages; cv178)

| stage (cell) | leaky MRR (top 1) | honest MRR (top 1) |
|---|---|---|
| submission_pre_e160.csv (38) | 0.8222 (131) | 0.8222 (131) |
| submission_pre_strat.csv (40) | 0.8768 (142) | 0.8744 (142) |
| submission_pre_rrf.csv (41) | 0.8460 (133) | 0.8450 (133) |
| bank_lists_fork.csv (43) | 0.8460 (133) | 0.8450 (133) |
| bank_lists_nlc.csv (45) | 0.8474 (133) | 0.8464 (133) |
| bank_lists_final.csv (46) | 0.8416 (131) | 0.8350 (129) |

e160 still adds in the honest bank (+0.0522 MRR, rank 1 locked). The only rank-1 difference along the kernel's
chain is the swap (arm a): leaky -2 rank 1, honest -4.

### 5.4 Arms (cv178; delta [90% CI, 5,000 paired bootstraps], rank 1 gained / lost)

Columns: bank-np as run (leaky, 222); bank-np on the cv178 molecules (leaky); the honest bank on the same molecules
and the same upstream lists, where only the checkpoints differ. Rows: all, MassSpecGym-train truths, off-train truths
(G9's `splits/g9_glice_subsets.csv`). The board column is the public read of the pair (docs/SUBMISSIONS.md). The fix
bundle (#13 vs #12) is not replayable on a bank: it sits upstream in the kernel, so #12 here is the swap-fix chain.

| arm vs reference | split | board | bank-np 222 (leaky) | bank-np cv178 (leaky) | honest cv178 |
|---|---|---|---|---|---|
| #12 swap vs #7 fork | all | +0.004 | -0.0047 [-0.0113, -0.0002] +0/-2 | -0.0058 [-0.0118, -0.0002] +0/-2 | -0.0114 [-0.0202, -0.0030] +0/-4 |
|  | msg_train | - | -0.0025 [-0.0076, +0.0000] +0/-1 | -0.0032 [-0.0096, +0.0000] +0/-1 | -0.0064 [-0.0160, +0.0000] +0/-2 |
|  | off_train | - | -0.0213 [-0.0613, +0.0000] +0/-1 | -0.0242 [-0.0697, +0.0000] +0/-1 | -0.0470 [-0.0939, -0.0015] +0/-2 |
| #14 swap-b = final 1 vs #12 swap | all | +0.000 | +0.0088 [+0.0016, +0.0187] +3/-0 | +0.0110 [+0.0000, +0.0225] +3/-0 | -0.0042 [-0.0140, +0.0056] +1/-3 |
|  | msg_train | - | +0.0099 [+0.0000, +0.0201] +3/-0 | +0.0125 [+0.0022, +0.0256] +3/-0 | -0.0048 [-0.0160, +0.0064] +1/-3 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| #11 W4-a vs #7 fork | all | -0.004 | +0.0033 [-0.0056, +0.0119] +3/-1 | +0.0013 [-0.0059, +0.0094] +1/-0 | -0.0142 [-0.0244, -0.0052] +0/-1 |
|  | msg_train | - | +0.0026 [-0.0067, +0.0121] +3/-1 | +0.0001 [-0.0076, +0.0082] +1/-0 | -0.0145 [-0.0249, -0.0058] +0/-1 |
|  | off_train | - | +0.0087 [-0.0133, +0.0307] +0/-0 | +0.0098 [-0.0152, +0.0348] +0/-0 | -0.0121 [-0.0492, +0.0235] +0/-0 |
| #15 swap-dreams vs #12 swap | all | -0.022 | -0.0320 [-0.0533, -0.0112] +8/-19 | -0.0273 [-0.0513, -0.0051] +7/-14 | -0.0303 [-0.0521, -0.0098] +5/-13 |
|  | msg_train | - | -0.0382 [-0.0623, -0.0155] +7/-19 | -0.0338 [-0.0602, -0.0087] +6/-14 | -0.0342 [-0.0595, -0.0110] +5/-13 |
|  | off_train | - | +0.0167 [-0.0133, +0.0567] +1/-0 | +0.0189 [-0.0152, +0.0644] +1/-0 | -0.0023 [-0.0197, +0.0152] +0/-0 |
| #16 dreams-swapb-last vs #15 swap-dreams | all | +0.004 | +0.0004 [-0.0055, +0.0083] +1/-0 | +0.0015 [-0.0055, +0.0111] +1/-0 | -0.0105 [-0.0198, -0.0029] +0/-3 |
|  | msg_train | - | +0.0004 [-0.0061, +0.0084] +1/-0 | +0.0017 [-0.0065, +0.0122] +1/-0 | -0.0120 [-0.0222, -0.0033] +0/-3 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 vs #12 swap | all | - | +0.0011 [+0.0000, +0.0034] +0/-0 | +0.0014 [+0.0000, +0.0042] +0/-0 | +0.0014 [+0.0000, +0.0042] +0/-0 |
|  | msg_train | - | +0.0013 [+0.0000, +0.0038] +0/-0 | +0.0016 [+0.0000, +0.0048] +0/-0 | +0.0016 [+0.0000, +0.0048] +0/-0 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 vs #7 fork | all | - | -0.0035 [-0.0093, +0.0011] +0/-2 | -0.0044 [-0.0114, +0.0014] +0/-2 | -0.0100 [-0.0199, -0.0014] +0/-4 |
|  | msg_train | - | -0.0013 [-0.0063, +0.0025] +0/-1 | -0.0016 [-0.0080, +0.0032] +0/-1 | -0.0048 [-0.0128, +0.0016] +0/-2 |
|  | off_train | - | -0.0213 [-0.0613, +0.0000] +0/-1 | -0.0242 [-0.0697, +0.0000] +0/-1 | -0.0470 [-0.0939, -0.0015] +0/-2 |
| final 1 b15 vs #14 swap-b = final 1 | all | - | +0.0060 [+0.0000, +0.0135] +2/-0 | +0.0075 [+0.0000, +0.0178] +2/-0 | -0.0056 [-0.0140, +0.0000] +0/-2 |
|  | msg_train | - | +0.0068 [+0.0000, +0.0161] +2/-0 | +0.0085 [+0.0000, +0.0192] +2/-0 | -0.0064 [-0.0160, +0.0000] +0/-2 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 b15 vs final 2 | all | - | +0.0137 [+0.0041, +0.0255] +5/-0 | +0.0170 [+0.0053, +0.0308] +5/-0 | -0.0112 [-0.0225, +0.0000] +1/-5 |
|  | msg_train | - | +0.0154 [+0.0048, +0.0279] +5/-0 | +0.0194 [+0.0058, +0.0355] +5/-0 | -0.0128 [-0.0256, +0.0000] +1/-5 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 b15 vs #14 swap-b = final 1 | all | - | +0.0060 [+0.0000, +0.0135] +2/-0 | +0.0075 [+0.0000, +0.0178] +2/-0 | -0.0056 [-0.0140, +0.0000] +0/-2 |
|  | msg_train | - | +0.0068 [+0.0000, +0.0161] +2/-0 | +0.0085 [+0.0000, +0.0192] +2/-0 | -0.0064 [-0.0160, +0.0000] +0/-2 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 1 b15 vs final 2 | all | - | +0.0137 [+0.0041, +0.0255] +5/-0 | +0.0170 [+0.0053, +0.0308] +5/-0 | -0.0112 [-0.0225, +0.0000] +1/-5 |
|  | msg_train | - | +0.0154 [+0.0048, +0.0279] +5/-0 | +0.0194 [+0.0058, +0.0355] +5/-0 | -0.0128 [-0.0256, +0.0000] +1/-5 |
|  | off_train | - | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 | +0.0000 [+0.0000, +0.0000] +0/-0 |

n per split: bank-np 222 (leaky): all 222, msg_train 197, off_train 25; bank-np cv178 (leaky): all 178, msg_train 156, off_train 22; honest cv178: all 178, msg_train 156, off_train 22

| stack | bank-np 222 (leaky) MRR (top 1) | bank-np cv178 (leaky) MRR (top 1) | honest cv178 MRR (top 1) |
|---|---|---|---|
| #7 fork | 0.8578 (171) | 0.8460 (133) | 0.8450 (133) |
| #12 swap | 0.8531 (169) | 0.8402 (131) | 0.8336 (129) |
| #14 swap-b = final 1 | 0.8619 (172) | 0.8512 (134) | 0.8294 (127) |
| final 1 b15 | 0.8679 (174) | 0.8587 (136) | 0.8238 (125) |
| NLC | 0.8589 (171) | 0.8474 (133) | 0.8464 (133) |
| final 2 | 0.8542 (169) | 0.8416 (131) | 0.8350 (129) |
| final 2 b15 | 0.8679 (174) | 0.8587 (136) | 0.8238 (125) |
| #11 W4-a | 0.8610 (173) | 0.8473 (134) | 0.8309 (132) |
| #15 swap-dreams | 0.8211 (158) | 0.8129 (124) | 0.8033 (121) |
| #16 dreams-swapb-last | 0.8215 (159) | 0.8144 (125) | 0.7928 (118) |

Extra pairs (cv178, 5,000 bootstraps):

| pair | split | leaky | honest |
|---|---|---|---|
| final 2 vs final 1 | all | -0.0096 [-0.0194, +0.0000] +0/-3 | +0.0056 [-0.0028, +0.0169] +3/-1 |
| | msg_train | -0.0109 [-0.0224, -0.0022] +0/-3 | +0.0064 [-0.0032, +0.0160] +3/-1 |
| | off_train | +0.0000 +0/-0 | +0.0000 +0/-0 |
| #7 fork vs final 2 | all | +0.0044 [-0.0014, +0.0114] +2/-0 | +0.0100 [+0.0014, +0.0199] +4/-0 |
| | msg_train | +0.0016 [-0.0032, +0.0080] +1/-0 | +0.0048 [-0.0016, +0.0128] +2/-0 |
| | off_train | +0.0242 [+0.0000, +0.0697] +1/-0 | +0.0470 [+0.0015, +0.0939] +2/-0 |
| #7 fork vs final 1 | all | -0.0051 [-0.0181, +0.0066] +2/-3 | +0.0156 [+0.0018, +0.0309] +7/-1 |
| | msg_train | -0.0093 [-0.0237, +0.0032] +1/-3 | +0.0112 [-0.0032, +0.0256] +5/-1 |
| | off_train | +0.0242 [+0.0000, +0.0697] +1/-0 | +0.0470 [+0.0015, +0.0939] +2/-0 |

### 5.5 G4's arm-b cap dose, rerun on all 222 lists (cv178 read)

`g4_caps.caps` restricts the lists to the truth subset before the arms run. On a subset, that lets lower-margin lists
take the cap. `doses` runs every arm on all 222 lists, as the kernel does. Final 1's reference is a15 + b6 cap 10;
final 2's is a15.

| chain | arm-b cap per 400 (scaled) | split | bank-np cv178 (leaky): fired / eligible, delta [90% CI], rank 1 | honest cv178: fired / eligible, delta [90% CI], rank 1 |
|---|---|---|---|---|
| final 1 | 10 (6) | all | 6 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 6 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 1 | 10 (6) | msg_train | 6 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 6 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 1 | 10 (6) | off_train | 6 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 6 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 1 | 15 (8) | all | 8 / 9, +0.0075 [+0.0000, +0.0178] +2/-0 | 8 / 13, -0.0056 [-0.0140, +0.0000] +0/-2 |
| final 1 | 15 (8) | msg_train | 8 / 9, +0.0085 [+0.0000, +0.0192] +2/-0 | 8 / 13, -0.0064 [-0.0160, +0.0000] +0/-2 |
| final 1 | 15 (8) | off_train | 8 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 8 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 1 | none (none) | all | 9 / 9, +0.0047 [-0.0056, +0.0150] +2/-1 | 13 / 13, -0.0101 [-0.0190, -0.0031] +0/-3 |
| final 1 | none (none) | msg_train | 9 / 9, +0.0085 [+0.0000, +0.0192] +2/-0 | 13 / 13, -0.0083 [-0.0171, -0.0014] +0/-2 |
| final 1 | none (none) | off_train | 9 / 9, -0.0227 [-0.0682, +0.0000] +0/-1 | 13 / 13, -0.0227 [-0.0682, +0.0000] +0/-1 |
| final 2 | 10 (6) | all | 6 / 9, +0.0096 [+0.0000, +0.0194] +3/-0 | 6 / 13, -0.0056 [-0.0169, +0.0028] +1/-3 |
| final 2 | 10 (6) | msg_train | 6 / 9, +0.0109 [+0.0022, +0.0224] +3/-0 | 6 / 13, -0.0064 [-0.0160, +0.0032] +1/-3 |
| final 2 | 10 (6) | off_train | 6 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 6 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 | 15 (8) | all | 8 / 9, +0.0170 [+0.0053, +0.0308] +5/-0 | 8 / 13, -0.0112 [-0.0225, +0.0000] +1/-5 |
| final 2 | 15 (8) | msg_train | 8 / 9, +0.0194 [+0.0058, +0.0355] +5/-0 | 8 / 13, -0.0128 [-0.0256, +0.0000] +1/-5 |
| final 2 | 15 (8) | off_train | 8 / 9, +0.0000 [+0.0000, +0.0000] +0/-0 | 8 / 13, +0.0000 [+0.0000, +0.0000] +0/-0 |
| final 2 | none (none) | all | 9 / 9, +0.0142 [+0.0014, +0.0287] +5/-1 | 13 / 13, -0.0157 [-0.0290, -0.0043] +1/-6 |
| final 2 | none (none) | msg_train | 9 / 9, +0.0194 [+0.0058, +0.0355] +5/-0 | 13 / 13, -0.0147 [-0.0281, -0.0027] +1/-5 |
| final 2 | none (none) | off_train | 9 / 9, -0.0227 [-0.0682, +0.0000] +0/-1 | 13 / 13, -0.0227 [-0.0682, +0.0000] +0/-1 |

Which lists the swap arms fire on (cv178; the truth's reciprocal rank before -> after):
- **Leaky, arm a:** m_347036 1 -> 0.5, m_45b49d 1 -> 0.5, m_50f894 0.2 -> 0.167.
- **Leaky, b15 extra fires:** m_039acb, m_142be9, m_59c239, m_ebbd9b and m_efce01 go to 1. m_55d1d3 goes 0.25 ->
  0.2. m_e26c3b is unchanged.
- **Honest, arm a:**
  - m_3e673f, m_45b49d, m_e41836 and m_ee12fc go 1 -> 0.5. m_3e673f and m_ee12fc are MassSpecGym-absent.
  - m_50f894 goes 0.2 -> 0.167.
- **Honest, b15 extra fires:**
  - m_097215, m_3d2699, m_4a98b8, m_6ed754 and m_e1636b go 1 -> 0.5.
  - m_ebbd9b goes 0.5 -> 1. m_e26c3b is unchanged.

### 5.6 GL + ICE open vote (G9's one-command replay, `scripts/g9_glice_vote.py g8`; logs/g8/g9_vote_honest.txt)

F2 parity is 222 / 222: G9's final 2 replay equals the honest bank's `bank_lists_final.csv`.

| read | cv178 (n 178) | cv178 GL/ICE-honest (n 8) |
|---|---|---|
| A1 final 2 + V vs final 2 | +0.0142 [-0.0026, +0.0308] +7/-2 (bar fail) | +0.0729 [+0.0000, +0.1875] +1/-0 (bar fail) |
| A2 final 2 b15 + V vs final 2 b15 | +0.0133 [-0.0017, +0.0288] +6/-1 (bar fail) | +0.0729 [+0.0000, +0.1875] +1/-0 (bar fail) |
| b15: final 2 b15 vs final 2 | -0.0112 [-0.0225, +0.0000] +1/-5 | no fire |
| G5 position (V before NLC) | +0.0155 [-0.0001, +0.0315] +7/-2 | +0.0729 +1/-0 |

Leaky cv178 had A1 at +0.0166 [-0.0004, +0.0336], +8 / -2 (G9 5.4). The vote barely changes in the honest bank
because it reads only ICE and GL, which the honest bank does not change. G9's KILL stands.

### 5.7 What it means for the finals (main's call)

- **b15 is out on the only NP evidence without the jnliang leak.** It loses 5 rank-1 truths (final 2) and 2 (final 1)
  where the leaky bank gained 5 and 2. G9 already showed the leaky gains sit on MassSpecGym-train structures. The
  12-09 slot change to swap-fix-nlc-b15-src0 should be reconsidered.
- **Final 2 over final 1** on the honest bank: +0.0056 [-0.0028, +0.0169], +3 / -1. The leaky bank had the reverse
  order; arm b at cap 10 is what flips.
- **The swap (arm a) is the largest honest loss in the finals:** -0.0114 vs the fork (+0 / -4, 2 of them
  MassSpecGym-absent). The board read #12 at +0.004. Main must weigh the two; no arm has been built for it.
- **Caveats:**
  - Honest only at the jnliang layer. Upstream learned components (section 3) and stock ICE / GL still know most of
    these structures.
  - 178 easy NP molecules (final MRR 0.84 vs board 0.53).
  - The Stage-1 checkpoints are weaker than the deployed final ones on unseen molecules (they trained on 97% of the
    data), and their epoch was chosen on a score that included TimNP-CV-500.

## 6. Commands

```
python scripts/g8_honest_bank.py lists                    # TimNP-CV-500 vs bank-np; writes data/processed/bank_np/cv178
python scripts/g8_honest_bank.py push --mode cv --part 0 --nparts 2      # (and part 1; mode final = parity control)
python scripts/g8_honest_bank.py wait --mode cv --part 0 --fetch          # polls every 300 s, then fetches the dump
python scripts/g8_honest_bank.py validate --mode cv --part 0
python scripts/g8_honest_bank.py assemble --nparts 2      # -> dist/kaggle/output/casmi26-0527-bank-npcv_v1
python scripts/g8_honest_bank.py parity --nparts 2        # CPU-final dicts through the chain vs the kernel (manifest)
python scripts/g8_honest_bank.py replay --boot 5000 --json logs/g8/replay.json   # arms x splits, b-cap doses, stages
python scripts/g9_glice_vote.py g8 --bank-dir dist/kaggle/output/casmi26-0527-bank-npcv_v1 \
    --truth data/processed/bank_np/run222/bank_truth.parquet --test data/processed/bank_np/run222/bank_test.parquet \
    --json logs/g8/g9_vote_honest.json   # G9's open-vote replay (5.6)
python scripts/g8_honest_bank.py notebook                 # full GPU variant, make_src0 check CHECK OK
```

Using the honest bank from another script (the eval scripts stay unchanged; their module constants are pointed at it):

```
import sys; sys.path.insert(0, "scripts")
import g8_honest_bank as g8
g8.point_scripts_at(g8.HONEST_DIR, g8.CV_DIR)   # eval_bank_np, eval_bank_all, g4_caps, w20_dropin_parity, g5_own_scorer
# note: g4_caps.caps runs the swap arms on the truth subset's lists only; g8.doses runs them on all 222 (5.5)
import w20_dropin_parity as w20
C = w20.Chain()                                 # the honest bank's tail, all 222 lists; score on C.B.mids (178)
```
