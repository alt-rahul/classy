# G11: casmi26-0527-fix-nlc-noswap-src0, final 2 without the sanpier swap (2026-12-08)

Task (main, after G8's honest NP bank): build a src-free NO-SWAP twin of final 2 so it can be board-scored and is
available as a final. The decision is main's; this doc only gives the build, the checks and the replay numbers.

Builder `scripts/make_noswap.py` (own file; imports `scripts/make_fast.py` read-only, which G10 edits), tests
`tests/test_make_noswap.py`. Notebook `dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb`. No
`pc_src_mask` / `src_mask`, nothing third-party executed locally, no submission.

## 0. Answer first

- **Scope: one code line.** Final 2 (`casmi26-0527-swap-fix-nlc-src0` v1, code sha256 `1dbedfc69b11d8db`) with
  the swap cell's run guard switched off. Every other cell is byte-identical (44 of 45); the notebook metadata only
  gains a `g11_noswap` record. New code sha256 (16) `13f607fb7488edb4`.
- **NLC does not depend on the swap.** NLC runs right before the swap cell. No other cell, over 192 decoded layers,
  names anything the swap cell binds (27 names, all `c2`-prefixed) or reads a file it writes.
- **Checks:** `make_src0.py check` CHECK OK; `make_noswap.py smoke` OK; 8 new tests (one asserts the swap switch is
  the only difference from final 2); full `pytest -q` 752 passed, 1 skipped.
- **Kaggle:** CPU copy `g11-noswap-cpu` v1 COMPLETE; **GPU fast commit `casmi26-0527-fix-nlc-noswap-src0` v1 COMPLETE**
  (pushed 20:47:33 UTC, COMPLETE at the 20:52 poll, 30 s of log, about 0.01 GPU h; no re-push needed). Both
  placeholders pass `validate_submission.py` (400 rows x 25 guesses) and are byte-identical to final 2's.
- **Replay, no-swap minus final 2** (90% CI, 5,000 paired bootstraps; rank 1 gained / lost):
  - honest cv178: **+0.0114 [+0.0030, +0.0202], +4 / -0** (MassSpecGym-train +0.0064, +2 / -0; off-train +0.0470
    [+0.0015, +0.0939], +2 / -0);
  - bank-np 222 (leaky): +0.0047 [+0.0002, +0.0113], +2 / -0;
  - bank v1 400 (information; no MassSpecGym-train truths; leak status not established): **-0.0025 [-0.0067,
    +0.0008], +0 / -2**. On the drug-like bank the swap gains two rank-1s and never breaks a correct leader.
- **Submit command (main only):** section 6.

## 1. The diff

`python3 scripts/make_noswap.py notebook` reads final 2 as pushed (`dist/kaggle/fast/casmi26-0527-swap-fix-nlc-
src0.ipynb`). If that file is missing, make_fast rebuilds it. Either way, its code sha256 must equal the pin
`1dbedfc69b11d8db3506be1771c04488f8c9ff37c798506ae2fd17020ff05ba1` (docs/ARTEFACTS.md, W19 table). The builder then
changes one line:

```
--- final2/c2-swap
+++ noswap/c2-swap
@@ -329,3 +329,3 @@

-if __name__ != 'c2_test':
+if False and __name__ != 'c2_test':   # ours (G11 no-swap, scripts/make_noswap.py): the swap is OFF, arm a never runs (was: if __name__ != 'c2_test':); this cell only defines, submission.csv stays as the NLC cell left it
     try:
```

That `if` is the cell's only top-level statement that runs anything (`_c2_run()`). The rest of the cell is imports,
constant assignments, function and class definitions. So in the scoring rerun (and in any commit) the cell only
defines. It does no rank-1 swap, writes no `c2a_real_audit.json` and no `submission_pre_c2probe.csv`, and leaves
`submission.csv` as the NLC cell wrote it. The W10 dedup and the V66AG proof cell then run as in final 2.

Why a switch, not a deleted cell: the diff is one line, the cell keeps its id and position, and the order check
(STRAT -> NLC -> swap (off) -> W10 dedup -> proof) stays the same as final 2's.

`make_noswap.diff_report` asserts all of this and raises otherwise:
- same nbformat; same cell ids, types and order (45 cells, gate at 9, NLC at 41, swap at 42);
- every cell except `c2-swap` equal as a whole dict (source, outputs, metadata);
- `c2-swap` equal except its source, and the source differs in exactly the two diff lines above;
- the new guard's AST is `False and ...`, and every other top-level statement of the cell is an import, an
  assignment or a definition;
- the notebook metadata equals final 2's plus `g11_noswap` (slug, parent, parent code sha256, git);
- the cells a fast commit runs (0 to 9, the W19 gate included) are byte-identical to final 2's;
- the COMMIT_MODE reads over all decoded layers equal final 2's.

## 2. Does NLC depend on swap outputs? No

- **Order.** NLC (`nlc-rerank`, cell 41) runs right before the swap cell (`c2-swap`, 42). At run time it cannot see
  anything the swap makes. It reads `submission.csv`, `frozen_candidate_evidence.parquet`, `test.parquet` and the
  fork's globals, and writes `submission_pre_nlc.csv` and `nlc_report.json`.
- **Names.** The swap cell binds 27 module-level names, all `c2`-prefixed (`C2_ARM`, `C2_CAP`, `_c2_run`, `_c2c`,
  ...). `nlc_independence` scans every decoded layer of every other cell (192 layers: packed bodies, the frozen inner
  notebook, NLC, W10 dedup, the proof cell). It looks at every identifier-like word, so string lookups such as
  `globals().get('_c2_run')` are caught too. Hits: 0.
- **Files.** The swap writes `c2a_real_audit.json`, `c2_real_dryrun.csv` (commit only), `submission_pre_c2probe.csv`
  and `submission.csv.c2_tmp`. No other layer names any of them. Hits: 0. The W10 dedup's backfill sources are the
  pre-overlay, pre-STRAT, before-VT, pre-E180X, pre-NPX and pre-UNIQ snapshots. All of these come before the swap.
- **The one shared global.** The e160 cell exports `_C2_E160_STATE` (the six member-score dicts) for the swap cell.
  It is written there and read only by the swap. With the swap off it stays in memory unused: no behaviour change.
- The tests prove the detector works: adding `print(C2_ARM)` to the dedup cell, `open('.../c2a_real_audit.json')`
  to the proof cell, or `globals().get('_c2_run')` to the NLC cell each fails the check.

## 3. Checks (local)

- `python3 scripts/make_src0.py check dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb`: **CHECK OK**
  (PRIMARY or GROUP mentions in executable code 0; the same 4 bare pool `src` constants as final 2).
- `python3 scripts/make_noswap.py smoke`: OK.
  - diff_report: changed cells `["c2-swap"]`, 2 changed lines.
  - NLC independence: 192 layers, 0 name hits, 0 file hits.
  - src0 scan: 0 uses on 208 layers; `make_src0.static_checks` 0.
  - The swap cell executed with `__name__ == '__main__'` and the fork's globals absent:
    - no-swap cell, rerun and commit: nothing raised, nothing printed, `_c2_run` defined but never called;
    - final 2's cell, commit: `KeyError: 'NB_T0'` from inside `_c2_run`, so the parent's cell does run the swap.
  - W19 gate run with stubs: fast mode writes the placeholder and registers the skip transformer; rerun mode does
    nothing.
- `tests/test_make_noswap.py`, 8 tests:
  - the switch on a toy cell (one line, inert, refuses a missing or doubled anchor);
  - the guard check rejects top-level calls;
  - the parent is final 2 as pushed (code sha256 pin);
  - **the only difference from final 2 is the swap switch**: every other cell byte-identical. Tampering with
    another cell (the W10 dedup switch), with another line of the swap cell (arm-a cap 15 -> 25), with the cell
    order or with the metadata fails `diff_report`;
  - the dist notebook equals the builder;
  - NLC independence, plus the detector catching three planted readers;
  - make_src0 check = 0, with the same fast prefix and COMMIT_MODE reads as final 2;
  - the real swap cell only defines (and final 2's cell runs).
- Full `pytest -q` (12-08 20:44-20:54 UTC, with the other agents' working files present): **752 passed, 1 skipped**
  (the real-IPython-kernel test, no ipykernel in the system Python).

## 4. Kaggle

Both kernels are private, internet off, on the fork's pinned Docker image, with final 2's 23 datasets, the
competition and the `popwenman/casmi26-scorer-train-v80` kernel source (make_fast's body for final 2, built by the
same `mr.fork_notebook()` metadata).

| kernel | type | pushed (UTC) | status | log | `validate_submission.py` |
|---|---|---|---|---|---|
| `g11-noswap-cpu` v1 | CPU, no accelerator, no lease | 20:41:55 | COMPLETE (first poll after 301 s) | 38 s | OK rows 400, 25 guesses x 400, unparsable 0 |
| `casmi26-0527-fix-nlc-noswap-src0` v1 | GPU T4, fast commit | 20:47:33 | **COMPLETE** (first poll after 301 s) | 30 s | **OK rows 400, 25 guesses x 400, unparsable 0** |

- Before the GPU push: GPU quota 0.61 h left (rule: at least 0.3 h), `gpu_slots.py --free` exit 0 (0 / 2 busy),
  lease `logs/gpu_lease/casmi26-0527-fix-nlc-noswap-src0` written. It was removed at COMPLETE. After the run: 0.60 h
  left. The kernel never sat QUEUED long enough for the 5-min delete + re-push rule to apply.
- Both logs show Stage 0 as in final 2's own fast commit: `8 modules and the pinned pipeline source ready (0.37 MB)`
  and `Official-metric RDKit: 2026.03.3`. Then: `[w19] fast commit: Stage 0 ok (pipeline source sha256
  cb9e98a1d1bbee95, 8 modules, bundle casmi_spectrum_model_v1); submission.csv placeholder 400 rows x 25 guesses,
  sha256 dcbae0ebd972ad2a; every later cell is skipped`, then nbconvert. No traceback. So the src0 frozen pin
  `cb9e98a1` and the module pins verified on Kaggle, and nothing after the gate ran (the swap cell included).
- The placeholder `submission.csv` (sha256 `dcbae0eb...`) is byte-identical to final 2's GPU v1 and CPU-copy
  placeholders. 15 output files, the same list as final 2's.
- Outputs: `dist/kaggle/output/g11-noswap-cpu_v1/` and `dist/kaggle/output/casmi26-0527-fix-nlc-noswap-src0_v1/`
  (submission.csv, log with times, output file list). Logs: `logs/g11/cpu_wait.log`, `logs/g11/gpu_push.log`.

## 5. Replay on the banks (no-swap vs final 2)

`python3 scripts/make_noswap.py replay --boot 5000` (log `logs/g11/replay.txt`, JSON `logs/g11/replay.json`;
about 1 min). For bank-np and the honest bank it uses G8's chain (`g8_honest_bank.stacks`, after
`point_scripts_at`):
- **no-swap** = the kernel's own `bank_lists_nlc.csv` (the lists right after NLC);
- **final 2** = NLC + swap arm a15 replayed (`eval_stack_hj.swap_lists`, `SWAPS["swap_a15"]`). It must equal the
  kernel's `bank_lists_final.csv`: parity **222 / 222** on bank-np and on the honest bank, **400 / 400** on bank v1.

The bank kernels ran the src0 base with NLC and swap. The W10 fix bundle sits upstream and is not replayable on a
bank, so these pairs read the swap's own effect on top of NLC, which is exactly the twin's difference. The swap only
exchanges ranks 1 and 2 between two different metric keys, so the W10 dedup after it drops the same duplicates
either way.

MassSpecGym split: G9's `splits/g9_glice_subsets.csv`, cross-checked against the key table
`splits/g9_msg_ik14.csv.gz` (metric key, then InChIKey14). Same train membership for all 622 bank molecules: np
197 / 222 train, v1 0 / 400, 0 mismatches.

| bank | pair | split | n | delta [90% CI] | rank 1 +/- | lists changed |
|---|---|---|---|---|---|---|
| honest cv178 | **no-swap vs final 2** | all | 178 | **+0.0114 [+0.0030, +0.0202]** | **+4/-0** | 5 |
| honest cv178 | no-swap vs final 2 | msg_train | 156 | +0.0064 [+0.0000, +0.0160] | +2/-0 | 2 |
| honest cv178 | no-swap vs final 2 | off_train | 22 | +0.0470 [+0.0015, +0.0939] | +2/-0 | 3 |
| honest cv178 | final 2 vs #7 fork | all | 178 | -0.0100 [-0.0199, -0.0014] | +0/-4 | 40 |
| honest cv178 | no-swap vs #7 fork | all | 178 | +0.0014 [+0.0000, +0.0042] | +0/-0 | 35 |
| bank-np cv178 (leaky) | no-swap vs final 2 | all | 178 | +0.0058 [+0.0002, +0.0118] | +2/-0 | 3 |
| bank-np cv178 (leaky) | no-swap vs final 2 | msg_train | 156 | +0.0032 [+0.0000, +0.0096] | +1/-0 | 1 |
| bank-np cv178 (leaky) | no-swap vs final 2 | off_train | 22 | +0.0242 [+0.0000, +0.0697] | +1/-0 | 2 |
| bank-np 222 (leaky) | **no-swap vs final 2** | all | 222 | **+0.0047 [+0.0002, +0.0113]** | **+2/-0** | 3 |
| bank-np 222 (leaky) | no-swap vs final 2 | msg_train | 197 | +0.0025 [+0.0000, +0.0076] | +1/-0 | 1 |
| bank-np 222 (leaky) | no-swap vs final 2 | off_train | 25 | +0.0213 [+0.0000, +0.0613] | +1/-0 | 2 |
| bank-np 222 (leaky) | final 2 vs #7 fork | all | 222 | -0.0035 [-0.0093, +0.0011] | +0/-2 | 40 |
| bank-np 222 (leaky) | no-swap vs #7 fork | all | 222 | +0.0011 [+0.0000, +0.0034] | +0/-0 | 37 |
| bank v1 400 (information) | **no-swap vs final 2** | all (= off_train) | 400 | **-0.0025 [-0.0067, +0.0008]** | **+0/-2** | 12 |
| bank v1 400 (information) | final 2 vs #7 fork | all | 400 | +0.0019 [-0.0014, +0.0062] | +2/-0 | 65 |
| bank v1 400 (information) | no-swap vs #7 fork | all | 400 | -0.0005 [-0.0015, +0.0002] | +0/-0 | 53 |

MRR (top 1):

| bank | #7 fork | no-swap | final 2 |
|---|---|---|---|
| honest cv178 | 0.8450 (133) | 0.8464 (133) | 0.8350 (129) |
| bank-np cv178 (leaky) | 0.8460 (133) | 0.8474 (133) | 0.8416 (131) |
| bank-np 222 (leaky) | 0.8578 (171) | 0.8589 (171) | 0.8542 (169) |
| bank v1 400 | 0.6028 (206) | 0.6023 (206) | 0.6048 (208) |

The honest and leaky final 2 and fork rows reproduce G8's table 5.4 exactly (final 2 vs #7 fork honest -0.0100,
+0 / -4; leaky 222 -0.0035, +0 / -2).

Where the swap fires (truth's reciprocal rank, no-swap -> final 2):
- **honest cv178 (5 fires, all 222 lists):**
  - m_3e673f (off-train) 1 -> 0.5;
  - m_45b49d (MassSpecGym-train) 1 -> 0.5;
  - m_e41836 (MassSpecGym-train) 1 -> 0.5;
  - m_ee12fc (off-train) 1 -> 0.5;
  - m_50f894 (off-train) 0.2 -> 0.167.
- **bank-np leaky (3 fires):** m_347036 (off-train) 1 -> 0.5, m_45b49d 1 -> 0.5, m_50f894 0.2 -> 0.167.
- **bank v1 (12 fires, all off-train):**
  - m_6481c0 0.25 -> 1 and m_67ad4d 0.5 -> 1 (the two gains);
  - m_46ff6c 0.5 -> 0.333, m_3af51e and m_fd3d54 0.25 -> 0.2 (truth pushed one rank down);
  - m_1f65cf unchanged at 0.167;
  - six with the truth not listed.

  No v1 fire touches a correct leader.

Reading (for main, not a verdict):
- On NP lists the swap fires mostly where the leader is already right (honest: 4 of 5 fires break a correct rank
  1). On the drug-like bank v1 it fires where the leader is wrong (0 of 12 break one, 2 gains).
- The hidden test is NP-heavy, but bank v1 is the only bank whose molecules are not NP examples. Its leak status for
  the jnliang final checkpoints is "neither confirmed nor excluded" (docs/BANK_RESULTS_1207.md).
- The board read the swap +0.004 (#12 vs #7), one public molecule.
- The no-swap twin is final 2's NLC chain without the swap. On every bank it sits within +0.0014 of the plain fork
  (NLC's own effect).

## 6. Submit command (main only; G11 never submits)

Submit only after the GPU fast commit is COMPLETE and its placeholder validates (section 4). The local score is the
honest-bank read of the swap's removal (the fast commit ranks nothing; the rerun is final 2's code without the swap).

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-fix-nlc-noswap-src0 --version 1 --config fix_1234_nlc_noswap_src0 --local-score "n/a (fast commit; rerun = final 2 swap-fix-nlc-src0 v1 with the swap cell off; honest NP bank vs final 2 +0.0114 [+0.0030, +0.0202] +4/-0, bank v1 -0.0025 +0/-2)" --message "final 2 without the sanpier swap: 0527 + bug-fix bundle + NLC weak-tail rerank (rank 1 locked), sanpier rank-1 swap OFF, src0 (no PubChem source-group column); fast commit (G11)"
```

## 7. Residual risk

- **The fast commit does not run the pipeline.** It proves the notebook loads and Stage 0 (src0 frozen pin, module
  pins, bundle, RDKit wheel), exactly as final 2's fast commit did. The hidden scoring rerun is the first full run of
  this exact notebook.
- **What the rerun runs** is final 2's rerun path with one cell reduced to definitions. Final 2's own full run has
  not been seen either (W19 section 6: NLC + fix never ran together on Kaggle with a visible log). Removing the swap
  removes code from the end of the chain and adds none. The W10 dedup reads only `submission.csv` and pre-swap
  snapshots, and in final 2 it already gets NLC's file unchanged whenever the swap does not fire (the swap's
  no-fire path leaves the file byte-identical).
- **IS_RERUN** and the placeholder behave as for every W19 fast commit (W19 section 6). Never use a fast commit's
  own output as a submission file.

## 8. Files and commands

| item | value |
|---|---|
| notebook | `dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb` (45 cells, gate at 9; 975 KB; file sha256 as pushed to the GPU kernel `79021cd80f86510f52777d2aeb2def2f11482a89e5c4c0484cdc79df8ce72d12`, metadata git `d721b4f`) |
| code sha256 | `13f607fb7488edb49598eae9aba2cb4e093d8ff052b83e790ace9052166c9c2f` (stable; the file sha256 changes with the git hash in the metadata) |
| parent code sha256 | `1dbedfc69b11d8db3506be1771c04488f8c9ff37c798506ae2fd17020ff05ba1` (final 2 v1) |
| switch line sha256 (16) | `1c2132acbb30204d` |
| GPU kernel | `casmi26-0527-fix-nlc-noswap-src0` (config `fix_1234_nlc_noswap_src0`) |
| CPU check copy | `g11-noswap-cpu` |
| pushes | `dist/kaggle/noswap/pushes.jsonl` |
| outputs | `dist/kaggle/output/g11-noswap-cpu_v1/`, `dist/kaggle/output/casmi26-0527-fix-nlc-noswap-src0_v1/` |

```
python3 scripts/make_noswap.py notebook
python3 scripts/make_noswap.py smoke
python3 scripts/make_src0.py check dist/kaggle/noswap/casmi26-0527-fix-nlc-noswap-src0.ipynb
python3 -m pytest -q tests/test_make_noswap.py
python3 scripts/make_noswap.py replay --boot 5000            # logs/g11/replay.{txt,json}
python3 scripts/make_noswap.py cpu-push ; python3 scripts/make_noswap.py cpu-wait --fetch --version-tag v1
python3 scripts/make_noswap.py push --wait --fetch           # quota >= 0.3 h, gpu_slots, lease; requeue after 5 min QUEUED
python3 scripts/validate_submission.py dist/kaggle/output/casmi26-0527-fix-nlc-noswap-src0_v1
```
