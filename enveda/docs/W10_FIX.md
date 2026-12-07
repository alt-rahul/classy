# W10: bug-fix bundle on the swap notebook (casmi26-0527-swap-fix)

Owner: W10 agent. Code: `scripts/make_fix.py`; tests: `tests/test_make_fix.py`. The audit is in
docs/FABLE_AUDIT_1207.md, sections 0.1, 0.3, 0.5 and 0.6.

## 1. Fix-1 verification (own code, before the build)

`python scripts/make_fix.py verify-sign` re-implements the cell-16 arithmetic on `data/raw/train.parquet`:

- target = mean of (median `[M+H]+` - H) and (median `[M-H]-` + H), times `TIMSTOF_SCALE`;
- 25 ppm spread cap;
- 3.0 ppm gate on the truth's RDKit ExactMolWt;
- molecule = inchikey within ingest_lib.

| library | dual-mode molecules | truth outside 3.0 ppm: shipped `1-(-1.5e-6)` | fixed `1+(-1.5e-6)` | no scale | median signed (exact-target)/target: unscaled / shipped / fixed |
|---|---|---|---|---|---|
| enveda-np-examples | 98 of 250 | 32.7% (32) | 4.1% (4) | 4.1% | -1.03 / -2.53 / +0.47 ppm |
| enveda-180 | 56,047 of 182,941 | 47.1% | 0.1% | 0.5% | -1.46 / -2.96 / +0.04 ppm |

- The per-spectrum medians match the audit exactly: np-examples -1.70 ppm (`[M+H]+` -2.01, `[M-H]-` -0.56), enveda-180
  -1.94 ppm.
- The audit's enveda-180 molecule count (6,125) differs from mine (56,047), but the percentages agree: 47.5% vs 47.1%
  shipped, 0.2 to 0.4% vs 0.1% fixed.
- Verdict: CONFIRMED, so fix 1 is applied.
- My local re-implementation of cell 16 reproduces the fork's smoke dual-sync output on 400/400 lists. With the
  fixed sign, one smoke list (m_05b52e) changes at that stage.

## 2. Patches (each a toggle; content-located; each asserts its anchor occurs exactly once)

| # | function | cell | change |
|---|---|---|---|
| 1 | `fix1_sign` | 16 (plain) | `TIMSTOF_SCALE = 1.0 + (-1.5) * 1e-6` |
| 2 | `fix2_adducts` | 17 (packed base85+lzma, sha256 pin) | ExtLib `ADDUCT_DELTA` gains `'[M-2H2O+H]+': -35.013854`, `'[M-H2O-H]-': -19.017841` |
| 3 | `fix3_dedup` | new cell `w10-dedup` after the swap cell, before the proof cell | per list: keep the first SMILES of each metric key; refill a shortened list to its old length from `W10_BACKFILL` snapshots |
| 4 | `fix4_pre_uniq` | new cell `w10-pre-uniq` before UNIQ, and UNIQ (packed) | `submission_pre_uniq.csv` is written unconditionally before UNIQ; UNIQ's conditional write is removed |
| 5 | `fix5_vt_window` | 33 (packed) | OFF. Hypothesis: `VT_CFG` gains `ERR_LO -2.3, ERR_HI 5.3` (default -3.0 / 4.6) |
| 6 | `fix6_mass_free` | 1 (plain) | OFF. Hypothesis: `MASS_FREE` 3.0 -> 4.0 |

Details:

- **Adduct deltas (fix 2).** The values follow the table's own convention: proton 1.007276 and H2O 18.010565, the same
  constants that give its `'[M-H2O+H]+': -17.003289`. They agree with IUPAC-exact masses to within 1.1e-6 Da (tested).
  ExtLib computes neutral = precursor_mz - delta.
- **Packed cells (fixes 2, 4, 5).** Each is decoded, edited, re-encoded (xz, base85) and its sha256 pin is updated. A
  comment line records the old and new sha256.
- **Dedup cell (fix 3).** The metric key is: stereo removed, RDKit canonical tautomer, InChIKey first block. An
  unparsable SMILES is keyed by its string.
  - Backfill order: `W10_BACKFILL` = pre_overlay, pre_strat, before_vt, pre_e180x, pre_npx, pre_uniq, each in rank
    order. The audit's first choice is the pre-overlay snapshot. Keys already listed and unparsable SMILES are skipped.
  - Lists without a duplicate stay byte-identical.
  - Session guards: it is skipped after 8.90 h and stops at 8.95 h.
  - It writes `submission_pre_w10dedup.csv` (only if something changed) and `w10_dedup_audit.json`.
  - The proof cell runs after it, so the proof sha256 is that of the final file.
- **Pre-UNIQ snapshot (fix 4).** The snapshot is a byte copy of UNIQ's input, which is what UNIQ wrote when it changed
  a list. The files that read it all come later: cell 25 (report), cell 33 (VT stratum, `cmp1`) and cell 37
  (`_weak_group`). The swap cell reads `_weak_group` for its audit field only.
- **Base notebook.** `make_swap.add_swap(fork, arm='a', cap=None, at=STRAT+1)`, asserted equal (cell sources and ids)
  to `make_swap.build('swap')`, the notebook pushed as casmi26-0527-swap.

## 3. Arms

| arm | slug | fixes | changed or inserted cells (vs swap) |
|---|---|---|---|
| a | casmi26-0527-swap-fix | 1, 2, 3, 4 | 16, 17, 21 (new), 22, 41 (new) |
| b | casmi26-0527-swap-fix1 | 1 | 16 (built, NOT pushed: cancelled by the coordinator, GPU budget 12-07) |

- Both are private, GPU T4, internet off, and use the fork's Docker image and data sources.
- Push order: (a) after casmi26-0527-bank-v1 starts, then (b) after (a) starts. (b) was then cancelled.
- GPU-lease protocol: `gpu_slots` free-slot check, `logs/gpu_lease/<slug>`, polls every 180 s or more.
- Logs: `logs/w10_fix_push.log`, `logs/w10_fix1_push.log`.
- The commit run is the 12-molecule smoke run on the visible test, where the e160 stage and the swap are dry runs.
  - Expected list differences vs the plain swap commit come from three sources: the dual-sync fix (m_05b52e, plus
    later-stage knock-on), the weak-group definition (fix 4: the file now exists), and run-to-run noise of the fork.
  - Fix 2 is inert on the visible test, which has no water-loss adducts.
  - Fix 3 is expected to be a no-op.

## 4. Mass-gate audit (`python scripts/make_fix.py gate-audit`)

Truths outside each gate, np-examples (250 molecules) / enveda-180 (182,941). The per-molecule offset
(exact-measured)/measured has median -1.45 / -1.71 ppm and sd 1.54 / 1.17.

| gate | where | fork | corrected |
|---|---|---|---|
| A retrieval +-10 ppm on the median neutral (Engine 1 pool, library channel, PubChem, UNIQ fp, VT pool) | frozen, 21, 33 | 0.0 / 0.0% | centred: 0.0 / 0.0% |
| A2 LOTUS fill +-15 ppm | 13 | 0.0 / 0.0% | 0.0 / 0.0% |
| C dual-sync 3 ppm | 16 | 32.7 / 47.1% | fix 1: 4.1 / 0.1% |
| D ExtLib 15 ppm, per spectrum (molecules with any) | 17 | 0.84% (2.8%) | fix 2: 0.08% (0.4%) |
| E V8 prior, soft penalty beyond \|ppm+1.5\| > 3 | 13 | 5.6 / 0.65% penalised (mean penalty 0.033) | FREE 4.0: 1.6% |
| F mass rank-1 rule and N-1c guard, \|ppm+1.5\| > 5 | 13, 14 | 0.8 / 0.14% | - |
| H VT window (target-m)/m in [-3.0, 4.6] | 33 | 3.2 / 0.51% (all above 4.6) | [-2.3, 5.3]: 2.0 / 0.65%; [-3.0, 5.3]: 1.6% |
| I FC mass score exp(-0.5 (ppm/5)^2), uncentred | 36 | mean at the truth 0.924 | centred 0.958 (soft) |
| K analog direct match max(0.006 Da, 10 ppm) | 31, 32 | 0.08 / 0.0% | - |

Notes:

- ExtLib on enveda-180: 28.8% of spectra are still out with fix 2. These are dimers (`[2M+...]`), which get the proton
  default. Neither the visible test nor np-examples has a dimer.
- Fragment-level tolerances are not truth gates and were not measured: ICE/GL `ppm_tol` 15, MAGMA `ppm_sigma` 7,
  physical 0.005 Da, analog 0.02 Da.
- The `casmi/chem.neutral_mass` table (dataset code) is not available locally. The Engine 1 table `pv.ADDUCTS` is
  complete.
- Only C and D are bugs, and both are in arm (a). H is toggle 5 and E is toggle 6, both OFF (coordinator, 12-07).

## 5. Results

### casmi26-0527-swap-fix v1: COMPLETE

- **Run.** Pushed at 16:06 UTC, after bank-v1 started. It stayed QUEUED with an empty status for 11 min while a slot
  was free, so I deleted and re-pushed my own kernel at 16:18. The run took 3,063 s and the lease file was removed
  afterwards. Output: `dist/kaggle/output/casmi26-0527-swap-fix_v1`.
- **Validation.** 400 rows; ids = sample_submission; 1 to 25 SMILES per list; 0 NaN; 0 lists with a duplicate metric
  key. CHECK OK.
- **Logs.** The run printed these lines:
  - `[dual-sync] consensus molecules=84, adjusted=1, demoted=2` (the plain swap printed adjusted=0);
  - `[w10-preuniq] submission_pre_uniq.csv written (unconditional)`;
  - UNIQ changed_lists 0;
  - VT stratum 130 of 400, as before;
  - STRAT weak 270, as before;
  - swap dry run fires 0;
  - `[w10-dedup] no duplicates: submission.csv unchanged` (4.6 s).
- **Diff vs the plain swap commit** (`casmi26-0527-swap_v1`, itself identical to the fork smoke output): 1 of 400 lists
  differs, m_05b52e.
  - It changes first at the dual-sync output (first differing rank 14). That is the change predicted locally.
  - Later stages carry it to rank 2 in the final list.
  - The truth rank is the same in both runs: 1 after dual-sync, 19 before VT, out of the top 25 at the end. E180X
    demotes this enveda-180-like smoke molecule by design.
  - No other list differs at any stage.
- **Fixes with no effect on this run.** Fix 2 is inert on the visible test. Fix 4 did not change the weak group here,
  as predicted from the fork's smoke files (270 either way).
- **Submit command (coordinator decides; never run by this agent):**
  `python scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix --version 1 --config swap_fix_1234
  --local-score "n/a (commit smoke: valid, 1/400 lists differ from swap v1)" --message "0527 swap + bug-fix bundle:
  dual-sync sign, ExtLib -2H2O/-H2O-H adducts, metric-key dedup, unconditional pre-UNIQ snapshot"`

### casmi26-0527-swap-fix1

Built (`dist/kaggle/fix/casmi26-0527-swap-fix1.ipynb`, fix 1 only), not pushed: cancelled by the coordinator (GPU
budget). Push later with `python scripts/make_fix.py push --arm fix1 --wait --fetch`.

## 6. Tests

`tests/test_make_fix.py` (12 tests) covers:

- the packed-cell codec;
- each patch hitting exactly one place, and applying twice raising;
- the toggles;
- the adduct-delta convention;
- the dedup cell (tautomer pair, stereo pair, exact and unparsable duplicates, backfill, byte identity, session guard);
- the pre-UNIQ cell;
- the train check of fix 1 (data).

Full suite: 636 passed.
