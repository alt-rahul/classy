# W6: negative-mode-only molecules (GLACIER-PosNeg)

Agent W6, 2026-12-07. Lever: the molecules whose spectra are all negative mode (27 of the 400 placeholder test
molecules; 9 to 15 of the 124 public, FABLE_LEVERS_1207C section 3). Code: `scripts/negl_cell.py` (the cell),
`scripts/make_negl.py` (notebook, push, fetch, check, bank job), `scripts/negl_bank_inputs.py` (bank items),
`tests/test_negl_cell.py`. Third-party code was read as text only on this machine; it runs only inside our private
Kaggle kernels.

## 0. Answer first

- The premise is half right. Negative-only lists are not priors-only: their candidates, base order and ranks 2-25
  use negative spectra (section 1). What they lack is any forward simulator: ICEBERG and GLACIER (0.50 of the
  ranks 2-25 fusion weight on positive lists) never see a negative spectrum, and rank 1 has no forward model
  behind it except sanpier's 4-of-4 swap.
- Scorer: hukumjailer's public GLACIER-PosNeg fine-tune (section 2). It is the stock GLACIER the fork already runs,
  fine-tuned on `train.parquet` over all 10 test adducts with zero NIST rows. Author's held-out fold 0, negative NP
  groups: MRR 0.597 (stock) -> 0.728, top-1 0.386 -> 0.580. Same checkpoint format, so the fork's own `gl_runner.py`
  loads it with `--ckpt`.
- Cell: arm `casmi26-0527-swap-negl` = swap arm v1 (code sha256 596f4f3d6b4ee64b) + one cell after the swap cell
  (section 3). Built and tested (`dist/kaggle/negl/casmi26-0527-swap-negl.ipynb`), NOT pushed: the GPU budget
  (AGENT_RULES, 15:35 UTC) holds every other arm until the bank v1 verdict (about 21:00 UTC); a push attempt that was
  waiting for a slot was stopped before it saved anything. Expected public effect: 6 to 10 lists reordered in ranks 2-25, 0 to 2 rank-1 changes,
  +0.000 to +0.004. Unmeasured until the bank numbers (section 4) land.
- Overlap: W1's GL-ALL (`scripts/make_glft.py` arm `glall`) runs the same checkpoint on every adduct inside cell 36
  (ranks 2-25 only, rank 1 locked) and adds a 5-of-5 veto to the swap. The two are complementary: this cell adds a
  guarded rank-1 move on negative-only lists, and when it runs after GL-ALL it skips the ranks 2-25 step on the lists
  GL-ALL already fused (`_GLALL['new']`), so nothing is fused twice.

## 1. Step 1: how the 0.527 fork handles negative spectra (static reading)

Decoded statically from `kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12.ipynb` (packed cell 36 =
`_E160_CELL35_Z`, zlib + base64, as `scripts/make_rrf.py` does).

| stage | negative-only lists | positive lists |
|---|---|---|
| frozen 0.465 pipeline: Engine 1 library match | separate negative index (pos / neg indices) | positive index |
| FPNet, spectrum model (Engine 2 rankers), PubChem channel | mode-aware, run | run |
| ExtLib overlay | `NEG_COMPAT` adducts | positive adducts |
| MetFrag-lite | run | run |
| cell 36 FC evidence prior order (rank 1 moves only inside the top 4) | run | run |
| cell 36 AN2 rank-2 insert | run | run |
| cell 36 ICEBERG / GLACIER (H1N1 proxy policy: positive `[M+H]+` / `[M+Na]+` only) | **nothing** | scored |
| cell 36 step 6, same-formula `rerank_multi` on ranks 2-25 (rank 1 locked) | V10 / V9 / CP / V11 at 0.48 / 0.22 / 0.16 / 0.14 | ICE + GL take 0.50 of the weight |
| STRAT (cell 38): weak group gets the pre-overlay snapshot | never weak (weak = positive-only, no library hit >= 0.825, no ExtLib change): keeps the cell 36 output | weak lists reverted |
| NLC, VA, T1 (our later arms) | skipped ("negative-only molecules get no ...") | run |
| sanpier swap (cell `c2-swap`, arm a) | ICE-blind, so eligible: rank 1 swaps when all 4 jnliang scorers prefer a same-formula challenger; cap 15; `library_max < 0.825` | ICE-covered: arm b only (not used) |

Counts: placeholder `test.parquet` 400 molecules, 27 negative-only, 97 dual. The fork's commit output is a
12-molecule smoke run (TEST_FORENSICS_1207): one negative-only list (`m_06e13d`) and five dual lists have 25
candidates there; everything else is a 1-item placeholder.

## 2. Step 2: negative-capable scorers

| model | licence / weights | training data | NIST | offline on Kaggle | negative held-out evidence | decision |
|---|---|---|---|---|---|---|
| **GLACIER-PosNeg fold 0** (`hukumjailer/casmi26-glacier-posneg-fold0`, `glacier_posneg_fold0.pt`, 60 MB, sha256 c9bb5859...) | GLACIER code MIT (ms-pred), weights = stock MassSpecGym GLACIER fine-tuned 16 epochs | `train.parquet`, 986,493 spectra, 212,730 molecules, identity fold 0 held out (dmitriigluzdov folds) | trainer asserts 0 `nist` ingest_lib rows | yes: the fork's `gl_runner.py --ckpt`, same architecture, about 95 predictions/s on a T4 | neg NP (350 groups): MRR 0.597 -> 0.728, top-1 0.386 -> 0.580; SWA 0.721 | **chosen** |
| GLACIER-PosNeg fold 1 | same | fold 1 held out | same | same | kernel RUNNING on 12-07 15:00 UTC | added (sha256 pinned) once public |
| forward-MS2 all-adduct fold 0 / 1 | from scratch, own model code | `train.parquet` | 0 (compliance PASS) | yes (third-party code in the kernel) | neg NP MRR 0.574 / 0.566 | weaker; W2 uses it list-wide |
| DreaMS-GINE neg fold 0 (`casmi26-dreams-gine-neg-fold0`) | DreaMS SSL warm start + GINE | `train.parquet`, fold 0 held out | 0 | yes (third-party code in the kernel) | MRR@25 0.675 on 2,000 fold-0 retrieval queries (pool protocol, not comparable to the same-formula groups above) | W2 lane (list-wide RRF) |
| FIORA / FIORA-OS | MIT | default-model training data not documented well enough to exclude NIST | unknown | needs PyG wheels | none on timsTOF | rejected |
| CFM-ID 4 negative | LGPL C++ binaries | METLIN / NIST-era spectra | likely | slow (minutes per molecule on CPU) | none | rejected |
| MS2DeepScore, DreaMS similarity | spectrum-spectrum | public libraries | - | yes | only helps library matching, which Engine 1 already does with a negative index | rejected |
| neutral-mass + fragment-loss conversion of negative spectra for ICEBERG / stock GLACIER | - | - | - | - | negative fragmentation differs (charge-remote losses, CO2 / H2O from carboxylates); a real negative model beats the conversion | rejected |

## 3. The cell (`scripts/negl_cell.py`, arm `casmi26-0527-swap-negl`)

Position: right after `c2-swap`, before the proof cell (42 cells; only the cell is added to the swap arm).

1. Scope: molecules with only negative spectra, `library_max < 0.825` (rerun; the commit run opens the guard as the
   swap cell does), list length >= 2, leader not a placeholder SMILES.
2. Candidates scored: the members of the list's top 25 that share a formula with another member.
3. Scoring: the fork's `gl_runner.py`, imported by path from a 10-line wrapper that replaces `is_covered()` with the
   negative adducts of GLACIER's ion table (`[M-H]-`, `[M+CHO2]-` (formate, mapped from `[M+CH2O2-H]-`),
   `[M+Cl]-`, `[M-H2O-H]-`); no electron-mass shift on negative spectra (as the trainer). `--ckpt` = each mounted
   checkpoint that passes the check (pinned sha256, stock hyper_parameters and tensor shapes, weights differ from
   stock); the score is the mean over the checkpoints that scored the candidate. The runner site is cell 36's
   `ice_site` when its marker matches our staged wheels, else a fresh one in `/tmp`.
4. Ranks 2-25: inside each same-formula group with >= 2 scored members,
   `z(1/(i+2)) + NEGL_LAM * z(GL)` (z over the group, ddof 1, missing 0), members back into the group's own slots.
   `NEGL_LAM = 1.0`: two-member groups never flip, larger groups move only when GL disagrees strongly with the order.
5. Rank 1: a same-formula challenger with another metric key takes rank 1 (old leader to rank 2) only if
   GL(chal) - GL(lead) >= 0.05, the GL z gap over the list's scored candidates >= 1.0, and at least 3 of the 4
   jnliang scorers (raw scores from the swap's `_C2_E160_STATE` export) prefer it. Lists the swap already changed keep
   their rank 1. Cap 6 of 400 lists, largest GL gap first.
6. Fail-closed: mode off, session past 8.40 h, no checkpoint, an all-null run, any exception -> `submission.csv`
   untouched in the rerun. Every row's multiset is asserted. Commit run: a dry run to `negl_dryrun.csv`, plus a probe
   that scores the dual lists' negative spectra (plumbing check); code errors raise there.
7. Audit: `negl_audit.json` (targets, scoring meta per checkpoint, apply stats, fired rank-1 entries, the GL gap on
   every swap-fired negative-only list, probe stats).

## 4. Step 4: bank measurement

- Items (`scripts/negl_bank_inputs.py`, private dataset `casmi-w6-negl-bank` v1, sha256 2629fe01): every bank
  molecule with a negative spectrum, negative spectra only; candidates = truth + same-formula PubChem decoys (15 most
  popular + 25 most similar to the truth) + 10 NP-tier decoys on the NP bank. Drug bank: 87 molecules (21
  negative-only, 66 dual), 3,485 candidates, all out of `train.parquet` (honest for every checkpoint). NP bank: 135
  molecules (24 + 111), 5,110 candidates; only identity fold k is honest for the fold-k checkpoint (fold 0: 5 + 23).
- Kernel `w6-negl-bank-cpu` (CPU, private; no `casmi` prefix so `gpu_slots.py` does not count it) writes the raw
  scores; `python scripts/make_negl.py bank-fetch && python scripts/make_negl.py bank-scores` writes
  `data/processed/negl/negl_<bank>_<ckpt>.parquet` (molecule_id, mkey, score; W5's `--ext` format),
  `..._honest.parquet` for the NP bank, `bank_gl_posneg_scores.parquet` (all rows) and
  `bank_gl_posneg_report.json` (GL rank of the truth among the candidates).
- Once tonight's fork bank run exists: `python scripts/negl_bank_inputs.py --lists bank=<dir>/submission_pre_rrf.csv
  --lists banknp=...`, publish v2, re-run the bank job, then `scripts/eval_bank_all.py DIR --ext negl=...`.

Results: (section 5)

## 5. Results

(filled in as the kernels land)
