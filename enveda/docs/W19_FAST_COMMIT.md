# W19 fast commit: src0 board notebooks that commit in minutes

2026-12-08, W19. Builder `scripts/make_fast.py`, tests `tests/test_make_fast.py`. Notebooks in `dist/kaggle/fast/`.

Problem: 0.70 GPU h were left until the 12-12 00:00 UTC reset, and a smoke commit of the 0.527 lineage costs about
45 GPU min. `COMMIT_MODE = 'fast'` ended in ERROR (PROGRESS 12-07 03:00), so no version could be committed cheaply.
The hidden scoring rerun does not use quota.

## 1. How the mode switch works (static analysis)

All layers were decoded with `make_src0.layers` (cells, packed V66AG bodies, the frozen inner notebook FROZEN_B64,
MODULES, nested literals). Nothing third-party was executed.

- Cell 1 (config, plain): `COMMIT_MODE = 'smoke'`.
- Cell 2 (packed): `IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or TEST_SIGNATURE != '654e030e...'`
  (md5 of the sorted test spectrum ids), `RUN_PIPELINE = IS_RERUN or COMMIT_MODE != 'fast'`, `SHOW = not IS_RERUN`.
- Cell 7 (packed) `run_public_pipeline()`: with RUN_PIPELINE false it only prints a note and returns False.
- Cell 9 (packed "Upstream V66AG code cell 8"): `BUNDLE = materialise_sources()` (Stage 0: writes and sha256-checks
  MODULES and the frozen notebook against `FROZEN_SHA256`, finds the neural bundle, installs the official RDKit wheel),
  `_swap_to_ours`, `PIPELINE_DONE = run_public_pipeline()`, then
  `if not PIPELINE_DONE and not IS_RERUN and COMMIT_MODE == 'fast': copy sample; raise SystemExit(...)`.
  IPython catches SystemExit as a cell error, so the run ends in ERROR. Confirmed in a real kernel (section 3).
- COMMIT_MODE is named on 7 upstream code lines over all layers: the assignment, RUN_PIPELINE, and the guards
  `not ... IS_RERUN and ... COMMIT_MODE == 'fast'` in cells 9, 14, 15, 16 and 19. Every read is short-circuited by
  IS_RERUN, so in the scoring rerun its value has no effect.
- The frozen inner notebook (cell 6, FROZEN_B64) has its own `IS_RERUN` (frozen cell 30) and never reads
  COMMIT_MODE. It runs in a subprocess (`runner.py`) only through `run_public_pipeline`, so it does not matter here.

## 2. The patch (two edits)

1. Cell 1: `COMMIT_MODE = 'fast'` (the comment says it was 'smoke').
2. A new code cell `w19-fast-gate` right before cell 9. Its module body is one statement, `if not RUN_PIPELINE:`,
   with no else. In a fast commit (IS_RERUN false) it:
   - asserts `not IS_RERUN and COMMIT_MODE == 'fast'`;
   - runs `BUNDLE = materialise_sources()`, the pipeline-free part of cell 9's commit work, so the pins of the src0
     frozen notebook and modules, the bundle and the RDKit wheel are checked on Kaggle;
   - writes `submission.csv`: the sample's 400 ids in order, 25 distinct dummy guesses each (methane to pentacosane;
     the sample's own `CCO` x 25 would fail our duplicate-key check), re-reads and checks it;
   - appends an IPython **cleanup** input transformer that turns every later cell into a comment. Cleanup
     transformers run before magic and escape handling, so later cell magics and `!` lines are skipped as cleanly
     as plain code. Nothing after the gate executes (cell 9 included), and the run ends COMPLETE.
   - Without IPython it prints a note and does nothing; cell 9 then behaves as upstream.

Rerun and smoke commit: RUN_PIPELINE is true, the gate does nothing, no transformer is registered, every later cell
runs exactly as in the parent, magics work and errors raise as before. Cells 0 to 8 run in a fast commit as before:
they need no CUDA (cell 2 calls nvidia-smi inside try/except; cells 3 to 5 draw figures; 6 to 8 only define).

## 3. Local evidence

- `python scripts/make_fast.py smoke --arm all`: OK for the three arms (rerun report below, src0 scan 0 uses on
  207/208 layers, `make_src0.static_checks`, the gate run with stubs in fast and rerun mode).
- `python scripts/make_src0.py check dist/kaggle/fast/<slug>.ipynb`: CHECK OK for all three.
- The gate in a real IPython kernel (IPython 9.19, ipykernel 7.4, nbclient 0.11, in a scratch venv; test
  `test_gate_in_real_ipython_kernel`, skipped where ipykernel is absent):
  - fast commit with `%%capture` + raise, a `!` line + raise and `raise SystemExit` after the gate: COMPLETE,
    submission.csv written, no later cell produced output;
  - rerun with `%%capture cap` and `!echo` after the gate: COMPLETE, both magics work;
  - rerun with `raise SystemExit` after the gate: ERROR (upstream's cell 9 behaviour in a fast commit).
- `pytest -q`: see section 9.

### Rerun path = smoke-validated parents (`make_fast.rerun_report`, test `test_real_arm_rerun_path_equals_validated_parents`)

Every cell of each new notebook, compared by id, source and type:

| arm | cells | = swap-fix v1 | intended differences |
|---|---|---|---|
| swap-fix-b-src0 | 44 | 38 (33 of them also = swap-b v1; the other 5 are W10's 3 changed and 2 new fix cells) | gate; COMMIT_MODE line; src0 cells c802e720, 3d46a71b, 035e4aed (= W18 swap-fix-src0); `c2-swap` = swap-b v1's cell |
| swap-fix-nlc-src0 | 45 | 39 | gate; COMMIT_MODE line; 3 src0 cells; `nlc-rerank` = nlc-swap v1's cell |
| swap-fix-src0-fast | 44 | 39 | gate; COMMIT_MODE line; 3 src0 cells |

Also asserted: the cell order equals swap-fix v1 (gate and NLC aside); the gate sits right before the parent's cell 9
(`c3e82948`); NLC sits right before the swap cell (STRAT -> NLC -> swap -> W10 dedup -> proof, the NLC -> swap order
of nlc-swap v1 and bank-np v1); the COMMIT_MODE lines over all layers are exactly the 7 upstream ones plus the gate's
assert; the cells a fast commit runs (0 to 9) are byte-identical in the three notebooks. Tampering with any other
cell, or adding a COMMIT_MODE reader, fails the report.

## 4. Kaggle evidence

CPU check first (no GPU quota): `python scripts/make_fast.py cpu-push --arm all` saved each exact notebook under its
own non-casmi slug, no accelerator, the fork's pinned Docker image (`...424d953a4f327b71cacf`), same 23 datasets and
the scorer-v80 kernel source; pushed 09:42-09:43 UTC.

| CPU copy | notebook | status | last log line | submission.csv (`scripts/validate_submission.py`, separate command) |
|---|---|---|---|---|
| w19-fast-cpu-b v1 | swap-fix-b-src0 | COMPLETE | 43 s | OK rows 400, 25 guesses x 400, unparsable 0 |
| w19-fast-cpu-nlc v1 | swap-fix-nlc-src0 | COMPLETE | 43 s | OK rows 400, 25 guesses x 400, unparsable 0 |
| w19-fast-cpu-plain v1 | swap-fix-src0-fast | COMPLETE | 45 s | OK rows 400, 25 guesses x 400, unparsable 0 |

Each log shows Stage 0 as in the parent's smoke log (`8 modules and the pinned pipeline source ready (0.37 MB)`,
`BUNDLE FALLBACK candidates 1` as in swap-fix v1 and bank-np v1, `Official-metric RDKit: 2026.03.3`), then
`[w19] fast commit: Stage 0 ok (pipeline source sha256 cb9e98a1d1bbee95, 8 modules, bundle
casmi_spectrum_model_v1); submission.csv placeholder 400 rows x 25 guesses, sha256 dcbae0ebd972ad2a; every later
cell is skipped`, then nbconvert's own output conversion. So the src0 frozen pin `cb9e98a1` and the module pins
verified on Kaggle, no cell needed CUDA before the gate, nothing after the gate ran, and Kaggle ran no further code in
the kernel. Outputs: `dist/kaggle/output/w19-fast-cpu-{b,nlc,plain}_v1/` (submission.csv, log with times, output file
list: bootstrap.log, p2s_code/*, frag_rescore.py, submission.csv).

GPU fast commits: section 7.

## 5. GL-ft twin: casmi26-0527-swap-fix-nlc-glft-src0 (final 2 + the GLACIER-ft drop-in)

Scope add from main after W20's verdict (docs/W20_DROPIN_PARITY.md 3.4: RIDE, honest bank-np effect 0.0000, rank 1
never moves). Arm `swap-fix-nlc-glft-src0`, 48 cells = arm `swap-fix-nlc-src0` plus three cells:

- `w1-glft` right before the e160 cell `035e4aed` and `w1-glft-audit` right after it: W1's two cells
  (`scripts/make_glft.py`, `GLFT_CELL` / `GLFT_POST`, arm `glft`) at W1's places. The setup cell wraps
  `gl_fuse.run_gl` so that e160's GLACIER calls (step 6, the H1N1 `[M+H]+` inputs, positive lists only, rank 1
  locked) pass `--ckpt <file>` to the package's own `gl_runner.py`; fail-closed (missing file, other sha256, other
  hyper_parameters or tensor shapes, or no changed tensor: stock GLACIER; a commit run raises, the scoring rerun goes
  on with stock). The only in-kernel caller of `run_gl` is the e160 cell; the frozen pipeline's GLACIER runs in its
  own process with the stock checkpoint, as in W1's arm.
- **Checkpoint: the fold-0 file** `glacier_timstof.pt` (sha256 `72b891f8...`, 60,520,479 bytes; `make_glft.CKPTS['ft0']`),
  kernel output `hukumjailer/casmi26-timstof-glacier-fold0-np` v2 (added to kernelDataSources). One checkpoint for
  every test molecule, no fold mean. Reason: W20 3.3 ("On the test both are honest. bank-np gives no reason to prefer
  either", 0.0000 / 0.0000 per honest fold); the fold-k-on-fold-k rule there is for bank molecules, which sit in the
  training data. W20's all-222 rows (information only: molecules the checkpoints trained on) give the fold-0 file
  -0.0001 (3 small losses on seen molecules) and the fold-1 file 0.0000; test molecules are unseen by both, so this
  does not separate them. The fold-0 kernel's name, trainer config (`val_fold 0`) and output path agree, and W1's
  run_gl wrapper takes one `--ckpt`, so a fold mean would be new, unvalidated code. The fold-1 file is a one-word
  change (`ARMS[...]["glft"] = "ft"`) if main prefers it. The two W1 cells differ from W1's arm (fold-1 file) only on
  the three lines that name file, sha256 and kernel (asserted by `rerun_report`).
- **Provenance (eligibility under AGENT_RULES "no third-party weights without their original training code"):
  ELIGIBLE.** Static read of our cached copy of the kernel (`data/external/kaggle_notebooks/
  hukumjailer__casmi26-timstof-glacier-fold0-np.ipynb`, fetched 2026-12-07; meta: public, current version 2, last run
  2026-12-04 03:30,
  GPU T4, internet off; nothing executed locally):
  - the kernel is its own training code: cell 1 writes `train_timstof_glacier.py` (32,096 chars, sha256
    `1bbe6b92662b975e...`), cell 2 runs it and asserts rc 0;
  - the trainer loads the stock `ckpt/glacier.pt` of `ahmedberatozer/casmi26-glacier` (GLACIER, MIT, MassSpecGym
    pretraining; the same stock file every candidate already mounts), fine-tunes it on the competition's
    `train.parquet` positive spectra of identity folds other than 0 (`dmitriigluzdov/casmi26-identity-disjoint-
    validation-folds`), AdamW, 15 epochs, contrastive same-formula loss, and saves
    `/kaggle/working/timstof_glacier_fold0/glacier_timstof.pt` (`torch.save({"state_dict", "hyper_parameters"})`);
    that is exactly the path our CPU check mounted (below);
  - NIST: `assert int(nist_mask.sum()) == 0` on `ingest_lib` containing "nist" (line 192); the NP knowledge table is
    read for its `ik14` column only (no `pc_src_mask`);
  - inputs: the competition data, the two dmitriigluzdov datasets, `ahmedberatozer/casmi26-glacier` and `-iceberg`,
    the RDKit wheel; no kernel sources and no pre-trained timsTOF weights, so the file is produced by that training
    run.
  **Correction:** this doc first called it "s531ft's file". Frontier E 2.1 shows s531ft mounts a kernel source with
  an empty name (private or unlisted), so s531ft's checkpoint has no visible training code and only shares the file
  name `glacier_timstof.pt`; whether it is the same file is unknown (W20 3.3's "s531ft uses the fold-0 file" is the
  same file-name inference). Our file is hukumjailer's public fold-0 output above, not s531ft's.
- `w19-glft-check` right before the gate: a read-only preflight, body `if not RUN_PIPELINE:` only (inert in the
  rerun and in a smoke commit). In a fast commit it makes W1's setup checks on Kaggle without touching sys.path or
  gl_fuse: the file is mounted and matches the pinned sha256; the package that e160's rule picks (shortest
  `gl_runner.py` path containing "glacier") is `casmi26-glacier`, so the new kernel source cannot shadow it; that
  runner has `--ckpt` and `gl_fuse.run_gl` takes `extra_args`; same 41 hyper_parameters and 264 tensor shapes as
  `ckpt/glacier.pt`, and at least one tensor differs. Any failure raises, so the fast commit ends ERROR. Locally on
  W1's downloaded files: `264 tensors, 185 differ from ckpt/glacier.pt`, 1.3 s.

Not with swap-b (asserted in `build` and `rerun_report`): arm b's 6-of-6 gate reads the GLACIER scores.

Local checks: `make_fast.py smoke --arm swap-fix-nlc-glft-src0` OK (all cells: 39 = swap-fix v1, COMMIT_MODE line,
3 src0 cells, `nlc-rerank` = nlc-swap v1, 2 W1 cells, preflight, gate; 8 COMMIT_MODE reads; src0 scan 0 uses on 211
layers); `make_src0.py check`: CHECK OK. Tests: the preflight on synthetic checkpoints (ok; wrong sha256, same
weights, other shapes, runner without `--ckpt`, a shadowing glacier package each raise; inert when RUN_PIPELINE), the
NLC arm plus exactly these three cells, the fast prefix equal to the other arms' plus the preflight.

Kaggle CPU check (free, `make_fast.py cpu-push --arm swap-fix-nlc-glft-src0`, copy `w19-fast-cpu-glft` v1, pushed
10:02 UTC, mounts = the NLC arm's plus `hukumjailer/casmi26-timstof-glacier-fold0-np`): **COMPLETE**, last log line
56 s. Log: `34.6 s [w19] GL-ft preflight ok: /kaggle/input/notebooks/hukumjailer/casmi26-timstof-glacier-fold0-np/
timstof_glacier_fold0/glacier_timstof.pt sha256 72b891f88ffba5bb, pkg /kaggle/input/datasets/ahmedberatozer/
casmi26-glacier (of 2 glacier gl_runner.py), 264 tensors, 185 differ from ckpt/glacier.pt`, then the same Stage 0
line as the other arms (frozen pin `cb9e98a1`). The package is the one W1's bank job (casmi26-glft-bank, same rule,
same mount) used. `validate_submission.py`: OK rows 400, 25 guesses x 400, unparsable 0 (byte-identical to the NLC
twin's placeholder). Outputs: `dist/kaggle/output/w19-fast-cpu-glft_v1/`.

## 6. Residual risk

- **The fast commit does not run the pipeline.** It proves the notebook loads, Stage 0 (src0 frozen pin `cb9e98a1`,
  module pins, bundle, RDKit wheel) and, for the GL-ft twin, the checkpoint mount; it does not rank anything. The
  first full execution of each exact notebook is the hidden scoring rerun, whose log we cannot see; a failure there
  shows only as a submission error. What was smoke-validated on Kaggle (12 visible lists, GPU):
  - swap-fix v1 (the rerun base of all four; scored 0.531, #13) and swap-b v1 (0.531, #14);
  - nlc-swap v1 (NLC cell, 4 lists changed; not yet scored) and bank-np v1, which ran the src0 base (fd4fabb) with
    NLC and swap on 222 lists;
  - fix-dreams-swapb-last v1 ran the swap-b cell after W10's fix cells.
  Never run together on Kaggle: swap-b + fix (final 1), NLC + fix (final 2), and the GL-ft cells on the src0 + NLC
  base (W1's arm `glft` was built, not pushed; the `--ckpt` path itself ran in casmi26-glft-bank and the
  w15-glbanknp CPU copies with the same mount). The current src0 V17 `src_observed` drop (W18) was reviewed
  statically and never executed on Kaggle.
- **IS_RERUN.** The rerun path depends on `IS_RERUN` being true there (env var or the test-signature md5 differing
  from the visible one). If both failed, RUN_PIPELINE would be false and the gate would write the placeholder (score
  near 0) instead of running. Evidence that the scoring rerun sets it: submission #2 (the 0.495 fork, version 1
  committed with `COMMIT_MODE = 'fast'`, same switch) scored 0.495, i.e. its rerun ran the full pipeline
  (docs/KAGGLE_INTEL.md, 0.495 fork section); #4 (the 0.510 fork, fast-mode version 1) scored 0.510.
- **The placeholder.** A fast-commit version's own output is the dummy file; only the scoring rerun's output counts.
  Never use these versions' commit output as a submission file.
- **GL-ft mount.** The kernel source `hukumjailer/casmi26-timstof-glacier-fold0-np` is a third-party output: if it
  changed before the rerun, W1's setup cell finds another sha256 and falls back to stock GLACIER (fail-closed; the
  notebook still scores as final 2 without the drop-in).
- **No cancel.** Kaggle's CancelKernelSession needs a session id that no public call returns; a GPU run that hangs
  cannot be stopped from here (the 15-min guard only reports).

## 7. GPU fast commits

**State at 13:00 UTC 12-08: both finals QUEUED, never started; no GPU time used (quota 0.70 h left, unchanged).**

| kernel | version | pushed (UTC) | state at 13:00 | lease |
|---|---|---|---|---|
| `casmi26-0527-swap-fix-b-src0` (final 1) | 1 | 09:48; deleted (own, QUEUED 46 min with a free slot, AGENT_RULES stuck-queue rule, once) 10:34:13; re-pushed 10:34:56 | QUEUED since 10:34 | `logs/gpu_lease/casmi26-0527-swap-fix-b-src0` |
| `casmi26-0527-swap-fix-nlc-src0` (final 2) | 1 | 11:05 (in parallel, main's call) | QUEUED since 11:05 | `logs/gpu_lease/casmi26-0527-swap-fix-nlc-src0` |

- Before each push: quota 0.70 h (guard 0.25 h), `gpu_slots` free. No other GPU session of ours ran (gpu_slots
  0-1/2 busy before the nlc push, quota unchanged all morning), so the wait is Kaggle's T4 queue. The re-push did
  not help (still QUEUED 2 h 25 min later); per main, no further delete or re-push.
- Not pushed: the plain reference (`swap-fix-src0-fast`) and the GL-ft twin (needs all three earlier twins COMPLETE
  first); both stay built for the 12-12 wave.
- Logs: `logs/w19_gpu_swap-fix-b-src0.log`, `logs/w19_gpu_swap-fix-nlc-src0.log`. At hand-back the local waiters
  were stopped; the kernels stay queued and keep their leases.

Resume (polls every 300 s; on COMPLETE / ERROR it removes the lease and fetches submission.csv and the log with
times into `dist/kaggle/output/<slug>_v1/`; exit 2 if the run stays RUNNING more than 15 min, which no public call
can cancel):

```
python3 scripts/make_fast.py wait --arm swap-fix-b-src0 --fetch --version-tag v1
python3 scripts/make_fast.py wait --arm swap-fix-nlc-src0 --fetch --version-tag v1
python3 scripts/validate_submission.py dist/kaggle/output/casmi26-0527-swap-fix-b-src0_v1
python3 scripts/validate_submission.py dist/kaggle/output/casmi26-0527-swap-fix-nlc-src0_v1
python3 scripts/kaggle_quota.py
```

Expected on COMPLETE (from the CPU copies): about 45-60 s of log, the `[w19] fast commit: Stage 0 ok (pipeline
source sha256 cb9e98a1d1bbee95, 8 modules, ...)` line, a 400-row placeholder (sha256 `dcbae0eb...`), and a few GPU
minutes including Kaggle's start-up. If a commit costs more than 8 GPU min, stop the push plan (main's rule).
`fetch` alone (no wait): `python3 scripts/make_fast.py fetch --arm <arm> --version-tag v1`.

## 8. Kernels and notebooks (all private, internet off, the fork's Docker image `...424d953a4f327b71cacf`)

| arm | board kernel (GPU T4) | CPU check copy | notebook (`dist/kaggle/fast/`) | cells / gate | code sha256 (16) |
|---|---|---|---|---|---|
| final 1: swap + fix + swap-b, src0 | `casmi26-0527-swap-fix-b-src0` | `w19-fast-cpu-b` v1 COMPLETE | `casmi26-0527-swap-fix-b-src0.ipynb` | 44 / 9 | `1c19d8deb31cee44` |
| final 2: swap + fix + NLC, src0 | `casmi26-0527-swap-fix-nlc-src0` | `w19-fast-cpu-nlc` v1 COMPLETE | `casmi26-0527-swap-fix-nlc-src0.ipynb` | 45 / 9 | `1dbedfc69b11d8db` |
| reference: swap + fix, src0 | `casmi26-0527-swap-fix-src0-fast` | `w19-fast-cpu-plain` v1 COMPLETE | `casmi26-0527-swap-fix-src0-fast.ipynb` | 44 / 9 | `1eb1deff3445bd12` |
| final 2 + GL-ft (fold-0 file), src0 | `casmi26-0527-swap-fix-nlc-glft-src0` | `w19-fast-cpu-glft` v1 COMPLETE | `casmi26-0527-swap-fix-nlc-glft-src0.ipynb` | 48 / 10 | `bf2eaa64e7099604` |

The code sha256 (all code cells concatenated) is stable across rebuilds; the file sha256 changes with the git hash
in the metadata (docs/ARTEFACTS.md has the files as pushed). Rebuild: `python scripts/make_fast.py notebook --arm
<arm>`; check: `python scripts/make_fast.py smoke --arm <arm>` and `python scripts/make_src0.py check <notebook>`.

## 9. Submit commands (main only; W19 never submits)

Submit a version only after its commit run is COMPLETE and its fetched placeholder validates (section 7). The local
score is n/a: a fast commit ranks nothing; the rerun is the smoke-validated parents' code (section 3).

Final 1 (swap + fix + swap-b, src0):

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-b-src0 --version 1 --config swap_fix_1234_swapb_src0 --local-score "n/a (fast commit; rerun = swap-fix v1 0.531 + swap-b v1 cell 0.531 + W18 src0)" --message "final 1: 0527 swap + bug-fix bundle + swap-b (arm b 6-of-6, cap 10), src0 (no PubChem source-group column); fast commit (W19)"
```

Final 2 (swap + fix + NLC, src0):

```
python3 scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-nlc-src0 --version 1 --config swap_fix_1234_nlc_src0 --local-score "n/a (fast commit; rerun = swap-fix v1 0.531 + nlc-swap v1 NLC cell + W18 src0)" --message "final 2: 0527 swap + bug-fix bundle + NLC weak-tail rerank (rank 1 locked), src0 (no PubChem source-group column); fast commit (W19)"
```

Not committed (no command yet): the plain reference `casmi26-0527-swap-fix-src0-fast` (config
`swap_fix_1234_src0`) and the GL-ft twin `casmi26-0527-swap-fix-nlc-glft-src0` (config
`swap_fix_1234_nlc_glft0_src0`; eligible, built, CPU-checked, for the 12-12 wave). Their commands take the same form
once a version is COMPLETE.

## 10. Tests

`tests/test_make_fast.py` (16 tests): the gate's text and AST (one `if not RUN_PIPELINE:`, no else); the fast path
writes a valid placeholder and registers the skip transformer; rerun / smoke do nothing; an inconsistent mode
raises; no-IPython fallback; `add_fast_gate` on a synthetic packed cell; per arm, the rerun path equals the
smoke-validated parents cell for cell (tampering and a new COMMIT_MODE reader are caught); all arms src0-clean
(`make_src0.main(['check'])` = 0) with byte-identical fast prefixes (the GL-ft preflight aside); the builder matches
`dist/`; the GL-ft arm = the NLC arm plus exactly its three cells; GL-ft only with the fold-0 file and never with
swap-b; the preflight on synthetic checkpoints (ok, wrong sha256, same weights, other shapes, runner without
`--ckpt`, a shadowing glacier package; inert when RUN_PIPELINE); the gate in a real IPython kernel (nbclient +
ipykernel; skipped where absent, run in a scratch venv: 7 passed).

`pytest -q` (whole suite, 12-08 10:16 UTC): 713 passed, 1 skipped (the real-kernel test, no ipykernel in the system
Python).
