# G4: free rerun compute and binding caps (2026-12-08)

Task (main, gold-hunt wave): the hidden scoring rerun does not use our GPU quota and has a 9 h limit. Find the time
budgets, caps and windows of the final notebooks that bind on the private set, measure each lift on bank-np (honest
subset too), build src0 fast-commit arms for any lift that gains, and say what it risks against the 9 h limit.

Sources: final 2 (`dist/kaggle/fast/casmi26-0527-swap-fix-nlc-src0.ipynb`) and final 1 decoded layer by layer
(`make_src0.layers`, 208 / 207 layers); the two bank kernels, which ran the full rerun path of the 0527 lineage on
T4 (`dist/kaggle/output/casmi26-0527-bank-np_v1/`, 222 NP molecules, 526 spectra; `casmi26-0527-bank-v1_v1/`, 400
drug-like molecules, 1,294 spectra): per-cell timer, stage audits, the frozen pipeline's candidate audit, run log, list
files per stage. Everything is reproduced by `scripts/g4_caps.py` (local CPU; the swap arms are our static
reimplementation `eval_arbiter_bank.sanpier_arm`; nothing third-party runs).

## 0. Verdict

- **No time budget binds.** In both bank runs every stage finished well inside its budget and every guard; the
  frozen and e160 ICEBERG / GLACIER runs scored every covered molecule. Lifting a time budget changes nothing.
- **The free time is about 2.7 to 3.9 h, not 5 h.** Our lineage ran 4.95 h on bank v1 (400 molecules). The projected
  hidden rerun is 5.1 h (bank v1 rates) to 6.3 h (bank-np rates per molecule, spectrum-heavy stages scaled to about
  1,500 spectra). KAGGLE_INTEL's 4.1 h is the 0.510 lineage, without the analog dump, VT, and e160 we added.
- **One count cap binds: swap-b's arm-b cap** (6-of-6 rank-1 swap, 10 fires per 400 lists, scaled to the bank). Arm b
  has 9 eligible lists on bank-np (cap 6) and 38 on bank v1 (cap 10). Arm a (cap 15) does not bind: 3 and 12
  eligible.
- **Lift 10 -> 15, measured:**
  - Final 1: bank-np +0.0060 [0, +0.0135], rank 1 +2 / -0. Honest 95: +0.0088, +1 / -0. Bank v1: +0.0030, +2 / -0
    (crash test only).
  - Past 15 the bank-np gain falls: the 9th fire turns a rank-1 truth into rank 2.
- **Expected private gain: about +0.000 to +0.003.** The board read arm b at cap 10 as 0.000 (#14 swap-b 0.531 vs #12
  swap 0.531, while bank-np says +0.0077 for those fires on top of arm a). The 5 extra fires are the
  lowest-margin ones. Not a gold path; at most a tie-breaker off 0.531.
- **Built:** two src0 fast-commit arms in `scripts/make_fast.py`.
  - `casmi26-0527-swap-fix-b15-src0` is final 1 with one changed line.
  - `casmi26-0527-swap-fix-nlc-b15-src0` is final 2 with the swap-b cell (arm b cap 15) in place of its arm-a swap
    cell. On bank-np it is +0.0137 [+0.0041, +0.0255] vs final 2 (+5 / -0; honest 95 +0.0219, +3 / -0). Most of that
    (+0.0077) is arm b at cap 10, which the board read as 0.
  - Both: `make_src0 check` printed CHECK OK, rerun_report passed, tests pass, and the Kaggle CPU copies are COMPLETE
    (section 5).
  - No GPU push; that is main's call.
- **9 h risk of the arms: none added.** The swap cell runs in 2-3 s. Neither arm changes a guard.

## 1. Rerun wall time

Per-cell timer of the two bank kernels (seconds from NB_T0), grouped. The projection takes 400 molecules and about
1,500 spectra (docs/COMPETITION.md). Low: bank v1 rates, with the analog and e160 stages scaled by spectra. High:
bank-np seconds per molecule x 400, with the same spectra scaling. Both add 300 s of start-up.

| stage group | bank-np s (222 mol) | bank v1 s (400 mol) | hidden low s | hidden high s |
|---|---|---|---|---|
| frozen 0.465 pipeline + neural merges (cell 9) | 7,909 | 11,485 | 11,485 | 14,251 |
| middle (N-1c, P5, FR, APRIOR, UNIQ, NPX, NPF, E180X; cells 10-26) | 1,956 | 2,024 | 2,024 | 2,024 |
| analog dump (cell 34) | 333 | 443 | 513 | 948 |
| VT overlay (cell 35) | 1,615 | 2,514 | 2,514 | 2,911 |
| e160 (ICEBERG + GLACIER + scorers + AN2 + fusion; cell 38) | 753 | 1,343 | 1,557 | 2,147 |
| tail (STRAT, NLC, swap, dedup, proof) | 6 | 7 | 7 | 10 |
| **total** | **12,571 (3.49 h)** | **17,815 (4.95 h)** | **18,399 (5.11 h)** | **22,591 (6.28 h)** |

Evidence that real reruns finish: #7 (the 0527 fork) and #12-14 (swap, swap-fix, swap-b) all scored, the first
within about 9 h of submission including the queue.

Free time under 9 h: about 2.7 to 3.9 h. It is not all usable, because the guards are placed along the run:

- **The tightest guard is the analog dump, which starts only before 6.5 h.** Its projected start is 3.8 to 4.7 h, so
  anything inserted before it has about 1.8 to 2.7 h before analog is skipped.
- **New compute at the end** (after the swap cell) must carry its own guard. The swap starts before 8.80 h and aborts
  at 8.90 h; the W10 dedup starts before 8.90 h. A safe new budget is about 1.5 to 2 h.
- **No layer uses a second GPU.** None names `cuda:1` or sets `CUDA_VISIBLE_DEVICES`. If the scoring machine is T4 x2,
  the second T4 is idle for the whole run. That is free GPU time with no wall-time cost, but only for a stage that
  gains, and nothing found here does.

## 2. Time budgets and session guards (final 2; final 1 is the same minus NLC)

Guard = the stage starts only while the session is below this hour (from NB_T0). Start = the session hour at which
the stage started in the bank run.

| stage | place | budget s | guard h | bank-np used s (start h) | bank v1 used s (start h) | binds? |
|---|---|---|---|---|---|---|
| frozen ICEBERG | cell 6 (FROZEN_B64), frozen cells 26 / 41 | 5,400 | - | 853 (0.0) | 2,075 (0.0) | no: 193 / 193 and 378 / 378 covered molecules scored |
| frozen GLACIER | same | 4,000 | - | 354 | 829 | no: all covered scored |
| frozen N-1 / Engine 2 / PubChem subprocesses | same | 1,200 / 4 h / 4 h | - | inside cell 9 | inside cell 9 | no |
| outsiders (tail rescue) | cell 1 / 7 | - | 7.5 | ran | ran | no |
| N1C D-L1 | cell 16 | 1,800 | 8.2 | 258 (2.27) | 288 (3.28) | no |
| P5 tail (Engine 1 rerun) | cell 19 | 5,400 | 8.0 | 1,085 (2.65) | 1,137 (3.66) | no |
| FR 3-25 | cell 20 | 2,400 | 8.2 | 66 | 65 | no |
| APRIOR | cell 21 | 1,500 | 8.65 | 108 | 114 | no |
| UNIQ | cell 23 | 1,800 | 8.75 | 39 | 45 | no |
| NPX | cell 24 | 1,200 | 8.72 | 87 | 97 | no |
| NPF | cell 25 | 1,200 | 8.7 | 74 | 82 | no |
| E180X | cell 26 | 900 | 8.8 | 4 | 7 | no |
| parallax / provenance | middle cells (packed) | provenance min(960, left - 180) | 8.55 / 8.65 | inside the middle group | inside the middle group | no |
| analog dump | cell 34 | loop 2,700; stop new molecules at 7.25 h | 6.5 | 333 (2.74) | 443 (3.75) | no (208 and 326 molecules dumped; the rest had no analog) |
| VT overlay | cell 35 | min(6,000, 8.75 h - elapsed - 900) | 8.5 | 1,608 (2.83) | 2,493 (3.88) | no: 222 / 222 and 400 / 400 done, 0 failed |
| e160 simulators | cell 38 | min(1,500, max(120, (left - 360) x 0.45)), left = 8.75 h - elapsed - 300 | - | ICE 260, GL 127 (3.28) | ICE 575, GL 236 (4.57) | no: all covered scored; full 1,500 s is granted until about 7.6 h |
| NLC | cell 41 (final 2) | 900 | 8.5 (hard stop 8.85) | 2 (3.49) | 4 (4.95) | no |
| swap | cell 42 | - | 8.80 (abort 8.90) | 3 | 2 | no |
| W10 dedup | cell 43 | - | 8.90 | <1 | <1 | no |

## 3. Count caps and windows

| cap | value | can a bank test it? | binds? |
|---|---|---|---|
| list length | 25 | it is the metric | - |
| frozen TOPN, PubChem PC_N1 5,000 / PPM 10 / K 25 / POP_UNION 200, SLOTS_AGG / SLOTS_GENTLE | as listed | yes, through recall | bank-np: no (truth in the final 25 for 221 / 222, and the one miss is in no pool). Bank v1: 317 / 400 in the final 25; 6 more truths sit in the frozen pool below 25 and nowhere else (1.5 %). Upper bound if all 6 reached rank 25: +0.0006. The other 77 misses are in no pool or layer, which is coverage (G6), not a cap |
| e160 scorer window: top 25 (+ AN2), 32 spectrum rows, V11 4 spectra | as listed | partly | truths in the scorers' top 25 = truths in the final 25 on both banks (0.9955, 0.7925), so the window loses nothing that the final list has |
| AN2: top 50 % of eligible; analog MAX_QUERY_SPECTRA 6, TOP_NEIGHBOURS 12, DUMP_K 200 | as listed | no (no analog_cands.json dump) | not measurable |
| scorer ensembles (V10 final + CV, V11 CV 0.6 + final 0.4) | fixed | no | fixed by the checkpoints we have |
| VT: K 50, PS_TOPK 60, NEURAL_K 40; fills ranks 3-8, kmax 1 | as listed | no separate replay | the VT stage audit shows no window or time stop |
| NLC weak-tail rerank | rank 1 locked | replayed | not a count cap |
| swap arm a (4-of-4 unanimous, cap 15 per 400) | 15 | yes | **no**: 3 eligible on bank-np (cap 8), 12 on bank v1 (cap 15) |
| **swap-b arm b (6-of-6, cap 10 per 400)** | 10 | yes | **yes**: 9 eligible on bank-np (cap 6), 38 on bank v1 (cap 10) |

Coverage: the e160 negative-mode-only lists cannot be simulated (the e160 ICEBERG / GLACIER cover positive adducts).
W20's REF-C vs REF-K replay, a CPU policy adding [M+Na]+, gave 0.0000.

## 4. Arm-b dose (the one binding cap)

Arm b fires in descending order of its fused margin. A cap of N per 400 lists is scaled to the bank
(`eval_bank_all._scaled`). Delta is against the chain's current final, with a 90 % paired bootstrap CI (5,000
resamples). +/- counts rank-1 gains and losses. Honest 95 is bank-np identity folds 0 and 1: molecules the scorers did
not train on. bank-np is easy (MRR 0.85 vs the board's 0.53) because the fork's scorers likely saw the NP examples.
Bank v1 is a crash test only (FABLE_PLAN_1208).

Final 1 chain (fork -> swap arm a 15 + arm b 6-of-6); reference = final 1 (arm-b cap 10):

| arm-b cap per 400 (bank-np scaled) | bank-np fired | bank-np all 222 | +/- | honest 95 | +/- | bank v1 (fired) | +/- |
|---|---|---|---|---|---|---|---|
| 10 (6) = final 1 | 6 | 0.8619 | | 0.8788 | | 0.6122 (10) | |
| 12 (7) | 7 | +0.0038 [0, +0.0113] | +1 / -0 | +0.0088 | +1 / -0 | +0.0016 (12) | +1 / -0 |
| **15 (8)** | **8** | **+0.0060 [0, +0.0135]** | **+2 / -0** | **+0.0088 [0, +0.0263]** | **+1 / -0** | **+0.0030 (15)** | **+2 / -0** |
| 20 (11) | 9 (all eligible) | +0.0038 [-0.0045, +0.0120] | +2 / -1 | +0.0088 | +1 / -0 | +0.0046 (20) | +3 / -0 |
| 25 (14) | 9 | +0.0038 | +2 / -1 | +0.0088 | +1 / -0 | +0.0091 (25) | +6 / -0 |
| none | 9 | +0.0038 | +2 / -1 | +0.0088 | +1 / -0 | +0.0080 (38) | +8 / -3 |

Final 2 chain (fork -> STRAT -> NLC -> swap); reference = final 2 (arm a only). The replay of final 2's tail equals
both bank kernels' final lists: 222 / 222 and 400 / 400.

| swap cell | bank-np all 222 | +/- | honest 95 | +/- | bank v1 | +/- |
|---|---|---|---|---|---|---|
| arm a only = final 2 | 0.8542 | | | | 0.6048 | |
| swap-b, arm b cap 10 | +0.0077 [+0.0016, +0.0162] | +3 / -0 | +0.0132 | +2 / -0 | +0.0071 | +5 / -0 |
| **swap-b, arm b cap 15** | **+0.0137 [+0.0041, +0.0255]** | **+5 / -0** | **+0.0219 [0, +0.0439]** | **+3 / -0** | **+0.0107** | **+7 / -0** |
| swap-b, arm b cap 20 or more | +0.0114 | +5 / -1 | +0.0219 | +3 / -0 | +0.0123 to +0.0168 | +8 / -0 to +13 / -3 |

The two arms reach the same bank-np MRR, 0.8679. NLC moves no truth on bank-np (it changes 37 tails there and 53 on
bank v1).

Bank-np arm-b fires (order = fused margin):

| order | fused | challenger rank | RR before -> after | honest | in cap 10 (6) | in cap 15 (8) |
|---|---|---|---|---|---|---|
| 1 | 4.272 | 4 | 0.25 -> 1.0 | yes | yes | yes |
| 2 | 2.210 | 25 | 0.25 -> 0.2 | | yes | yes |
| 3 | 2.089 | 6 | 0.1 -> 0.1 | | yes | yes |
| 4 | 1.469 | 15 | 0 -> 0 | | yes | yes |
| 5 | 1.141 | 2 | 0.5 -> 1.0 | | yes | yes |
| 6 | 0.982 | 4 | 0.25 -> 1.0 | yes | yes | yes |
| 7 | 0.575 | 6 | 0.167 -> 1.0 | yes | | **yes** |
| 8 | 0.245 | 2 | 0.5 -> 1.0 | | | **yes** |
| 9 | 0.057 | 6 | 1.0 -> 0.5 | | | |

On bank v1, fires 11-15 are: 0.2 -> 0.167, 0.333 -> 1.0, 0.5 -> 0.333, 0.25 -> 1.0, and 0 -> 0. That is two rank-1
gains and two small losses.

Why the private expectation is small:

- The board read the first 10 arm-b fires as 0.000 (#14 vs #12), while bank-np credits them with +0.0077. FABLE_PLAN
  treats each swap fire as a coin with p about 0.7 when the truth is involved.
- On the hidden 400, eligible arm-b lists are about 16 (bank-np rate) to 38 (bank v1 rate). So cap 15 adds up to 5
  fires, the lowest-margin ones, about 3.5 of them on the private 276.
- At p 0.7 with the truth involved in about half the fires, that is about +0.5 to +1 rank-1 molecule, which is +0.000
  to +0.003 private.
- Cap 15 is the largest cap with no rank-1 loss on bank-np. Higher caps keep gaining on bank v1 but lose the 9th
  bank-np fire.

## 5. Arms built (`scripts/make_fast.py`)

| arm | board kernel (GPU T4) | CPU check copy | base | change vs its final | cells / gate | code sha256 (16) | config |
|---|---|---|---|---|---|---|---|
| `swap-fix-b15-src0` | `casmi26-0527-swap-fix-b15-src0` | `g4-fast-cpu-b15` v1 | swap-b-fix | final 1's c2-swap cell, one line: `C2_CAPS = {'a': 15, 'b': 15, 'c': 25}` | 44 / 9 | `bd3e49084ed487e7` | `swap_fix_1234_swapb15_src0` |
| `swap-fix-nlc-b15-src0` | `casmi26-0527-swap-fix-nlc-b15-src0` | `g4-fast-cpu-nlcb15` v1 | swap-b-fix-nlc | final 2's c2-swap cell replaced by the b15 swap-b cell (byte-equal to the arm above); NLC stays right before it | 45 / 9 | `cd4b9689b61a3240` | `swap_fix_1234_nlc_swapb15_src0` |

How they are built:

- `B_CAP_OLD` / `B_CAP_NEW` with `b_cap_text` change exactly the cap line of swap-b v1's cell. It asserts one anchor
  and 10 < cap <= 25; everything else is byte-identical.
- Base `swap-b-fix-nlc` = make_hjrrf's swap-b-fix notebook with nlc-swap v1's NLC cell inserted before the swap cell,
  then src0.
- `rerun_report` proves every other cell equals a smoke-validated parent: swap-fix v1, swap-b v1, nlc-swap v1, W18
  src0. For the swap cell, the only code-line diff against swap-b v1 is the cap line. The order STRAT -> NLC -> swap
  -> dedup -> proof is asserted.

Checks, all passed:

- `python3 scripts/make_fast.py smoke --arm <arm>`: rerun_report, src0 scan (0 uses), and the gate in fast / rerun
  mode with stubs.
- `python3 scripts/make_src0.py check dist/kaggle/fast/<slug>.ipynb`: **CHECK OK** for both.
- `tests/test_g4_caps.py` (6 tests):
  - each arm differs from its final's dist notebook only in the c2-swap cell;
  - final 1's diff is exactly the cap line;
  - final 2's arm has the same swap cell, with NLC right before it;
  - `b_cap_text` refuses caps 10 / 9 / 26 / float / str, a missing anchor, a doubled anchor, an already-changed
    line, and a changed cap;
  - the builder matches dist;
  - the bank-np dose: 9 eligible, cap 15 = 8 fires, +2 / -0; final 2's tail replay 222 / 222; the 9th fire is a loss.
- `tests/test_make_fast.py` covers both new arms in the rerun-path, src0, same-fast-prefix and NLC-order tests.
- Kaggle CPU copies (no accelerator, non-casmi slugs), pushed 19:10 UTC: `g4-fast-cpu-b15` v1 and
  `g4-fast-cpu-nlcb15` v1 are both **COMPLETE**. The logs end at 40 s and 35 s with `[w19] fast commit: Stage 0 ok
  (pipeline source sha256 cb9e98a1d1bbee95, 8 modules ...)`, and each wrote the 400 x 25 placeholder (sha256 (16)
  `dcbae0ebd972ad2a`, the same as the W19 copies). `validate_submission.py` reported OK for both. The outputs are in
  `dist/kaggle/output/g4-fast-cpu-{b15,nlcb15}_v1/`.
- Full suite: `pytest -q` 721 passed, 1 skipped (ipykernel absent).

Residual risk:

- NLC -> swap-b has never run together in a kernel. Each cell ran after the fork's lists in its own smoke and bank
  kernels. Both read and write `submission.csv` with the same schema and keep it unchanged on any error. NLC does not
  touch the swap-b cell's other inputs (`submission_before_*.csv`, `submission_pre_overlay.csv`, the session's
  e160 state). The bank replay of exactly this order is the evidence.
- The arms add no compute and change no guard.

## 6. Commands for main (G4 never pushes to GPU and never submits)

GPU fast commit, only when main allows it. Each costs about 0.01 GPU h; the W19 commits took about 45-300 s:

```
python3 scripts/make_fast.py push --arm swap-fix-b15-src0 --wait --fetch
python3 scripts/make_fast.py push --arm swap-fix-nlc-b15-src0 --wait --fetch
python3 scripts/validate_submission.py dist/kaggle/output/casmi26-0527-swap-fix-b15-src0_v1
python3 scripts/validate_submission.py dist/kaggle/output/casmi26-0527-swap-fix-nlc-b15-src0_v1
```

Submit only after a version is COMPLETE and its placeholder validates:

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-b15-src0 --version 1 --config swap_fix_1234_swapb15_src0 --local-score "bank-np +0.0060 vs final 1 [0, +0.0135], rank 1 +2/-0 (honest 95 +0.0088); fast commit" --message "final 1 with swap-b arm-b cap 10 -> 15 (6-of-6 unchanged), src0 (no PubChem source-group column); fast commit (G4)"
```

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-nlc-b15-src0 --version 1 --config swap_fix_1234_nlc_swapb15_src0 --local-score "bank-np +0.0137 vs final 2 [+0.0041, +0.0255], rank 1 +5/-0 (honest 95 +0.0219); arm b at cap 10 read 0.000 on the board" --message "final 2 with the swap-b cell (arm a 15, arm b 6-of-6 cap 15) after NLC, src0 (no PubChem source-group column); fast commit (G4)"
```

Choosing between them (my read): `swap-fix-b15-src0` is the cleaner swap for final 1, because it is the same notebook
with one line changed. `swap-fix-nlc-b15-src0` turns final 2 into a swap-b stack, so it would also need the GL-ft
twin kept apart (W20: GL-ft stays out of swap-b stacks).

## 7. Reproduce

```
nice -n 10 python3 scripts/g4_caps.py --json g4_caps.json      # tables of sections 1-4 (a few minutes of CPU)
python3 scripts/make_fast.py notebook --arm swap-fix-b15-src0   # and --arm swap-fix-nlc-b15-src0
python3 -m pytest -q tests/test_g4_caps.py tests/test_make_fast.py
```
