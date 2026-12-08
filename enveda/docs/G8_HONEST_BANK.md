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

PENDING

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

PENDING

## 5. Results

PENDING

## 6. Commands

```
python scripts/g8_honest_bank.py lists                    # TimNP-CV-500 vs bank-np; writes data/processed/bank_np/cv178
python scripts/g8_honest_bank.py push --mode cv --part 0 --nparts 2      # (and part 1; mode final = parity control)
python scripts/g8_honest_bank.py wait --mode cv --part 0 --fetch          # polls every 300 s, then fetches the dump
python scripts/g8_honest_bank.py validate --mode cv --part 0
python scripts/g8_honest_bank.py assemble --nparts 2      # -> dist/kaggle/output/casmi26-0527-bank-npcv_v1
python scripts/g8_honest_bank.py replay --boot 5000 --json logs/g8/arms.json
python scripts/g8_honest_bank.py notebook                 # full GPU variant, make_src0 check CHECK OK
```

Using the honest bank from another script (the eval scripts stay unchanged; their module constants are pointed at it):

```
import sys; sys.path.insert(0, "scripts")
import g8_honest_bank as g8
g8.point_scripts_at(g8.HONEST_DIR, g8.CV_DIR)   # eval_bank_np, eval_bank_all, g4_caps, w20_dropin_parity, g5_own_scorer
import w20_dropin_parity as w20
C = w20.Chain()                                 # the honest bank's tail, all 222 lists; score on C.B.mids (178)
```
