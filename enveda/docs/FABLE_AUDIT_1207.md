# Static audit of the 0.527 fork (kozykappa "e160 + analog N12"), 2026-12-07

Author: senior reviewer (Fable). Source audited:
`data/external/kaggle_notebooks/kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12.ipynb`.
All packed cells were decoded statically with my own scripts (base85+lzma, base64+zlib, nested
blobs). No third-party code was executed. Decoded files:
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/audit_w4/`
(`dec/`, `dec2/`, `dec3/`), my scripts in `.../scratchpad/audit_scripts/`.

Limits of this audit, read first:

- Our local outputs (`dist/kaggle/output/casmi26-kozykappa-0527-fork`, `casmi26-0527-nlc_v1`) are
  12-molecule smoke runs on the enveda-180 placeholder test. Counts from them describe the code
  path, not the hidden test. There is no full 400-molecule timing locally, so every statement of
  the form "budget X binds" is an inference from code, not a measurement.
- Statistics "on np-examples" use the 250 molecules of enveda-np-examples (the closest local
  proxy of the test). Gains are my estimates unless marked "board".
- Not line-audited: frozen cells 47 to 53 (final pass of the 0.465 pipeline), UNIQ resolve
  internals, P5 tail internals, `casmi/chem.py` (`score_key` is not available locally).

## 0. Ranked upside fixes

| # | fix | type | expected public gain | risk |
|---|---|---|---|---|
| 1 | Dual-mode mass sync sign error (cell 16) | pure bug fix | +0.003 (0 to +0.006) | low, but reorders ranks 2 to 25 in about 12% of lists |
| 2 | ICE-blind neural rank-1 swap (sanpier), keep weak molecules in the ICE run | known board item | +0.004 (board claim) | medium, tuned on public |
| 3 | ExtLib adduct table lacks two adducts (cell 17) | pure bug fix | 0 to +0.002 | very low |
| 4 | ICE/GL item order: non-weak molecules first (cell 36) | efficiency fix | 0, or up to +0.002 if the budget binds | very low |
| 5 | Metric-key dedup + backfill as the last cell | pure bug fix for OUR inserts | about 0 on the fork, protects our arms | very low |
| 6 | Weak-group definition independent of `submission_pre_uniq.csv` existence (cells 33, 37) | robustness fix | 0 +- 0.002, removes a private-set hazard | low |
| 7 | Untested hypotheses: FC library guard, GL proxy for `[M-2H2O+H]+`, cross-adduct ExtLib, NPX library shield | hypothesis | 0 +- 0.002 each | medium |
| 8 | D-L1 session guard reads an undefined name (cell 15) | risk only | 0 | none |

### 0.1 Dual-mode mass sync applies the calibration with the wrong sign (cell 16)

- Location: cell 16 (plain, not packed), function `_dual_mode_mass_sync`, constant
  `TIMSTOF_SCALE = 1.0 - (-1.5) * 1e-6`, gate 3.0 ppm.
- What it does: for molecules with both `[M+H]+` and `[M-H]-`, it averages the two neutral
  masses, multiplies by `TIMSTOF_SCALE`, and demotes candidates at ranks 2 to 25 whose exact
  mass is more than 3.0 ppm away. Rank 1 is not touched.
- The bug: the scale multiplies the measured mass by (1 + 1.5e-6). The measured error
  (exact - measured) / measured is negative: np-examples median -1.70 ppm (`[M+H]+` -2.01,
  `[M-H]-` -0.56), enveda-180 -1.94 ppm. The correction therefore moves the target away from
  the truth by another 1.5 ppm instead of towards it.
- Measured effect on the truth: with the shipped constant the true structure is outside the
  3.0 ppm gate in 32.7% of qualifying np-examples molecules (98 of 250 qualify, 39%) and in
  47.5% of 6,125 enveda-180 dual-mode molecules. With the sign corrected
  (`1.0 + (-1.5) * 1e-6`): 4.1% and 0.2 to 0.4%.
- Consequence: in about 0.39 x 0.33 = 12 to 13% of lists the true-formula block at ranks 2 to 25
  is pushed behind other-formula candidates. Only molecules whose truth sits at ranks 2 to 25
  lose, and later stages (FC overlay, fusion) partly repair the order, hence the modest estimate.
  All affected molecules have a negative spectrum, so they are non-weak: the e160 result, not
  the snapshot, is what ships for them.
- Implementation: edit one line in cell 16: `TIMSTOF_SCALE = 1.0 + (-1.5) * 1e-6`. A safer
  variant with nearly the same retention: `TIMSTOF_SCALE = 1.0` and gate 4.0 ppm.
- Risk: pure bug fix and safe for private in principle (the error sign is the same on both
  proxies), but it changes ranks 2 to 25 on about 12% of lists and all downstream thresholds
  were tuned with the bug in place. One board check is justified.

### 0.2 ICE-blind neural rank-1 swap (already planned; one constraint from this audit)

- Evidence in code: cell 36 scores every top-25 candidate with V10 (2 checkpoints), V9, V7
  CrossPhys and V11 on all spectra, all adducts and both modes, but step 6 uses those four
  scores only inside same-formula groups at ranks 2 to 25 (`_rest = _top25[1:]`,
  `rerank_multi(..., min_covered=2)`). Rank 1 never sees them. Molecules without a positive
  `[M+H]+` / `[M+Na]+` spectrum get no ICEBERG evidence at all; negative-only molecules are
  7.2% of np-examples, ICE-uncovered 13.6%, GLACIER-uncovered 8.4%.
- The sanpier swap (ICE-blind, lib < 0.825, 4 of 4 scorers agree, cap 15) uses exactly that
  unused signal. Board claim +0.004.
- Constraint: the swap cell reads ICE-blindness from the ICE run of cell 36. If fix 0.4 is
  implemented as "skip weak molecules" instead of "reorder", the swap cell sees every weak
  molecule as ICE-blind and fires far too often. Reorder, do not skip.
- Risk: the cap 15 and the 4 of 4 rule were tuned on the public 124. On private 276 the cap
  should scale (about 33) or be replaced by a score margin.

### 0.3 ExtLib neutral-mass table lacks `[M-2H2O+H]+` and `[M-H2O-H]-` (cell 17)

- Location: cell 17 (packed), dict `ADDUCT_DELTA`, use
  `delta = ADDUCT_DELTA.get(adduct, 1.007276 * mode)`.
- The bug: a spectrum with one of the two missing adducts gets the proton default, so its
  neutral mass is off by 36.02 Da (`[M-2H2O+H]+`) or 18.01 Da (`[M-H2O-H]-`). `best_match` keeps
  the highest cosine over all spectra together with that spectrum's neutral mass. If the
  best-matching spectrum has such an adduct, the 15 ppm mass gate rejects the true library hit,
  and a wrong compound 36 or 18 Da lighter can pass and be promoted to rank 1 (TAU 0.80).
- Exposure: 2.8% of np-examples molecules have at least one such spectrum (0.7% and 0.6% of
  spectra). The promotion needs that spectrum to carry the best cosine, so the realised effect
  is smaller.
- Implementation: add `'[M-2H2O+H]+': -35.013854, '[M-H2O-H]-': -19.017841` to the dict. The
  cell is packed, so either repack it, or append a cell before it that patches the decoded
  source string (replace the dict literal) before `exec`.
- Same gap in cell 13 `_ADD`: there the rows become NaN and are dropped, harmless.
- Minor, same cell: `_to_k14` canonicalises the tautomer without removing stereo first, so its
  key can differ from the metric key for stereo-dependent tautomers. Not counted as a loss
  anywhere; fix it when the cell is repacked.
- Risk: very low. Pure bug fix, safe for private.

### 0.4 ICE/GLACIER budget is spent in submission order, including weak molecules (cell 36)

- Location: cell 36, simulator item list built from `fuse.build_ice_input` and the GLACIER
  equivalent; budget `min(1500, max(120, (left - 360) * 0.45))` seconds per simulator, with
  `left = 8.75 h - elapsed - 300 s`.
- Problem: STRAT (cell 38) replaces the e160 result by the pre-overlay snapshot for every weak
  molecule, so simulator time spent on weak molecules only serves the swap cell of 0.2. If the
  budget is cut (the floor is 120 s when the session is late), the molecules that lose their
  simulator scores are picked by file order, not by need. A molecule without simulator scores
  falls back to the weaker 4-scorer weights or is skipped (`_mid not in _ice_cands_by_mid`).
- Implementation: sort the item list so that non-weak molecules come first (weak set from
  `_weak_group`, cell 37, which must then be defined before cell 36), then weak ICE-covered ones.
- Board fact: simulator budget 3000 s arms gave about +0.001 or 0, so on the public set the
  budget probably does not bind. The reorder is free insurance for the private rerun.
- Risk: very low, pure efficiency fix.

### 0.5 Metric-key dedup and backfill as the final cell

- Count on the fork itself: `submission.csv` of the fork run and of the NLC run: 12 real lists,
  300 slots, 0 duplicates under the metric key (stereo strip, tautomer canonical, InChIKey14),
  0 exact duplicates, 0 invalid SMILES, 0 charged or multi-fragment entries, all lists length
  25. All intermediate snapshots: 0 as well. No candidate is more than 10 ppm from the
  precursor mass; 1 to 6 formulas per list.
- Count on our own arms: `casmi26-0527-va-joint_v1` 1 duplicate (m_0318b5, ranks 2 and 13, a
  tautomer pair), `casmi26-0527-va-nw-ctl_v1` 1 duplicate (m_c933b7, ranks 2 and 3). Our
  appended insert cells do not dedup under the metric key; the fork's own K14 dedup (cell 13)
  runs long before them.
- Implementation: last cell of the notebook: per list keep the first occurrence per
  `casmi.metric.mkey_mol`, then refill to 25 from the pre-overlay snapshot, then from the
  overflow lists (`FUSION_OVERFLOW`), never with fillers already present.
- Gain: about 0 on the fork; on our arms one wasted slot per affected list. A duplicate above
  the truth costs nothing under MRR by key, a duplicate that pushed the truth out of the top 25
  costs the whole reciprocal rank. Risk: very low.

### 0.6 Weak-group definition depends on whether a file exists (cells 33 and 37)

- Weak group = `library_max < 0.825` AND ExtLib left rank 1 alone AND all spectra positive.
  "ExtLib left rank 1 alone" is tested by comparing rank 1 of a pre-ExtLib snapshot with rank 1
  of `submission_pre_uniq.csv` if it exists, else of the current list.
- Cell 21 (UNIQ) writes `submission_pre_uniq.csv` only if UNIQ changed at least one list. It is
  absent in our smoke output. When absent, every later rank-1 move (NPX, E180X) also makes a
  molecule "non-weak", which sends it through VT and e160 instead of the snapshot.
- On the public set the file very probably exists (UNIQ fires on a few lists in 124), so the
  board-validated behaviour is "file present". On private the same holds, but the definition
  flips globally on one stage's side effect, and UNIQ is skipped entirely if its 8.75 h guard
  trips. Make it deterministic: write the snapshot unconditionally at the start of cell 21.
- Implementation: one appended line before cell 21 (`shutil.copy('submission.csv',
  'submission_pre_uniq.csv')`) and remove the conditional write, or patch `_weak_group` to read
  the ExtLib audit file directly.
- Gain: 0 if the file exists today; it removes a silent regime change. Risk: low.

### 0.7 Untested hypotheses (do not ship without a board check)

- FC library guard. Cell 36 computes `_lib_protected_mids` with `_LIB_GUARD = 0.825`, prints
  `n_lib_protected`, and never uses it. `_fc_evidence_order(..., lock_r1=False)` can replace a
  library-confirmed rank 1 by a candidate from positions 2 to 4 (smoke audit: 12 protected,
  10 lists changed, 1 rank 1 moved). The omer original had no guard either, so the board score
  includes this behaviour. A guard at 0.90 is a hypothesis: 0 +- 0.002.
- GLACIER proxy coverage. GLACIER uses real `[M+H]+`, else `[M+NH4]+` and `[M-H2O+H]+` as
  proxies; `[M+Na]+` is dropped and `[M-2H2O+H]+`, `[M+K]+` and all negative modes have no
  proxy. Positive molecules without `[M+H]+` / `[M+Na]+` are 6.4% of np-examples. Adding
  `[M-2H2O+H]+` as a proxy touches under 1% of molecules: at most +0.001.
- Cross-adduct ExtLib (`CROSS_ADDUCT = False`, `EXTLIB2 = False`): library matches are
  same-precursor only. Enabling cross-adduct matching is the largest unused library signal, and
  also the most likely to produce false rank-1 promotions. Board unknown.
- NPX (cell 22) has no library shield: in the smoke run it moved a `library_max = 1.0` leader
  from rank 1 to rank 5. A shield at 0.90, as in N-1c and ExtLib, is consistent with the rest
  of the pipeline. Expected 0 to +0.001 on NP data.
- Do not re-test (board, from the docs): analog N16 = N12; rank-2/3 inserts in the weak group
  0 or negative; broad rank-1 unlocks 0 +- 0.001; VT kmax 0 = -0.012; STRAT on non-weak
  = -0.009.

### 0.8 D-L1 session guard is inert (cell 15)

The guard reads `SESSION_START`, which is never defined (the session clock is `NB_T0`), inside
a try/except, so only the 1800 s stage budget applies. No score effect; only relevant if D-L1
is ever given a larger budget.

## 1. Pipeline map

Session guards are measured from `NB_T0` (cell 2). "Rerun only" means the stage is skipped
unless `IS_RERUN`. Failure behaviour of every appended stage is "keep the current
`submission.csv`" (try/except around the stage), unless noted.

| cell | stage | scores what | touches | gates | budget / guard |
|---|---|---|---|---|---|
| 6, 9 | frozen 0.465 pipeline: Engine 2, PubChem channel, Engine 1, ICEBERG, GLACIER, merges | candidate pools, fingerprint and simulator scores | all molecules | pool window 10 ppm (30 only if empty), target = median neutral mass; `LIB_TAU 0.9` (PubChem merge leaves the list untouched above it); promotion `S > 6.0 and pop >= 5` or `rel > 150`; `ICE_LAM = GL_LAM = 1.0`, `TOPN 60`; fusion `ALPHA 0.6`, RRF k 3 | Engine 2 and PubChem subprocess timeouts 4 h each; ICE 5400 s; GL 4000 s (`[M+H]+` only); N1 1200 s |
| 9 | dual neural ensemble + consensus | two neural scorers 0.5 / 0.5; consensus `w_top 0.25, w_mid 0.75`, RRF k 3 | all | - | inside cell 9 |
| 10 | parallax physical | fragment rescoring | all | - | 1500 s, guard 8.55 h |
| 13 | mass prior, `pxm_merge`, K14 dedup, outsider and LOTUS fill, mass rank-1 rule | mass and merge | all | `_ADD` adduct table (unknown adducts dropped) | - |
| 14 | N-1c | neighbour evidence | lists with >= 6 peaks | `LAM 0.35`, `TAU 0.60`, library shield 0.90; can move rank 1 below 0.90 | - |
| 15 | D-L1 | - | only `[M+H]+` / `[M-H]-`; rank 1 locked | - | 1800 s; session guard inert (0.8) |
| 16 | dual-mode mass sync | exact mass vs averaged neutral mass | molecules with both `[M+H]+` and `[M-H]-`, ranks 2 to 25 | 3.0 ppm, `TIMSTOF_SCALE` (bug 0.1) | none |
| 17 | ExtLib | library cosine | all | `TAU 0.80` promotes to rank 1, tier 2 `0.72` hedges rank 2, K 4, library shield 0.90, 15 ppm mass gate, same precursor only | - |
| 18 | P5 tail | tail ordering | ranks 3 to 25 (ranks 1 and 2 locked) | - | 5400 s, guard 8.0 h |
| 19 | FR 3-25 | fragment rerank | ranks 3 to 25 | `W 3.0`, keep 2 | 2400 s, guard 8.2 h |
| 20 | APRIOR | prior | keep 1 | - | 1500 s, guard 8.65 h |
| 21 | UNIQ | uniqueness resolve | few lists | writes `submission_pre_uniq.csv` only on change (0.6) | 1800 s, guard 8.75 h |
| 22 | NPX | NP-likeness exchange | rank 1 allowed | `LEAD_MAX 0.02`, `ALT_MIN 0.60`, depth 5; no library shield | 1200 s, guard 8.72 h |
| 23 | NPF | same family | ranks 2 to 25 | - | - |
| 24 | E180X | demotes enveda-180-like synthetics | all | - | 900 s, guard 8.80 h |
| 31, 32 | analog channel, mode `dump` | neighbour spectra | writes evidence only | `TOP_NEIGHBOURS 12`, `MIN_SCORE 0.5`, same-adduct neighbours, max 6 query spectra, enveda-180 library skipped | loop cap 2700 s, 7.25 h, max 6.5 h |
| 33 | VT overlay | generated-window score | non-weak only (`notrestpos`) | `c 1.0, c1 1.5, pmin 1, kmax 1`, fill ranks 3 to 8, window -3.0 to +4.6 ppm | 6000 s, guard 8.75 h - 900 s |
| 34 | VT x analog agree | agreement bonus | non-weak | `AGREE_W 0.5`, min pred -1.0, direct < 0.80 | - |
| 35 | snapshot | writes `submission_pre_overlay.csv` | all | - | - |
| 36 | e160: scorers, FC overlay, AN2, ICE/GL, 6-scorer fusion | V10 x2, V9, V7 CrossPhys, V11 x2 (max 4 spectra) on up to 32 spectra; FC `-log1p(i) + 1.35 * (0.75 mass + 0.50 consensus + 1.10 docs)`; AN2 rank-2 insert (direct < 0.80, pred >= -0.5, top 50%); fusion weights pos `[0.25, 0.25, 0.22, 0.10, 0.10, 0.08]`, one simulator `[0.34, 0.26, 0.14, 0.14, 0.12]`, negative or blind `[0.48, 0.22, 0.16, 0.14]` | all molecules computed; fusion same-formula groups at ranks 2 to 25 (KEEP1); FC can change rank 1 | ICE only positive `[M+H]+` / `[M+Na]+`; GL `[M+H]+` or NH4 / -H2O proxies; `min_covered 2` | simulators `min(1500, max(120, (left - 360) * 0.45))` s each; skip if left < 240 s; rerun only; error keeps the list |
| 37, 38 | `_weak_group`, STRAT | - | weak molecules get the pre-overlay snapshot back | `library_max < 0.825`, ExtLib left rank 1, all spectra positive | - |
| 39 | proof | audit files | - | - | - |

Timeout stacking: the guards of cells 20 to 24, 33 and 36 all sit between 8.65 h and 8.80 h. If
the frozen pipeline runs long, the late stages are skipped in this order: P5 tail (8.0 h),
FR (8.2 h), physical (8.55 h), APRIOR (8.65 h), NPX (8.72 h), UNIQ and VT (8.75 h), E180X
(8.80 h); e160 survives longest but with the 120 s simulator floor. Smoke log for scale:
Engine 2 667 s for 12 molecules, analog dump 308 of 400 molecules in 431 s, e160 110 s for 12.

## 2. Question 1: signals computed but unused, or used on a subset

| signal | computed for | used for |
|---|---|---|
| V10, V9, V7, V11 scores of all top-25 candidates | every molecule | same-formula reorder at ranks 2 to 25 of non-weak molecules only; never rank 1; never across formulas |
| ICE / GL scores of weak molecules | every covered molecule | discarded by STRAT (only the swap cell of 0.2 would use them) |
| `_lib_protected_mids` (lib >= 0.825) | cell 36 | printed only (0.7) |
| analog channel (12 neighbours) | 308 of 400 in smoke | dump only: AN2 rank-2 insert and agree bonus, both non-weak only |
| VT windows | non-weak only (130 of 400 in smoke) | ranks 3 to 8 fill, kmax 1 |
| ICEBERG | positive `[M+H]+` / `[M+Na]+` (86.4% of np-examples molecules) | fusion |
| GLACIER | `[M+H]+`, NH4 and -H2O proxies (91.6%) | fusion |
| negative-mode spectra | scorers only | no simulator, no D-L1 except `[M-H]-`; negative-only molecules 7.2% |
| collision energy | ICE, GL, V9, V10 (5 eV buckets) | not used by ExtLib, analog, FC |
| ExtLib cross-adduct and EXTLIB2 | switched off | - |
| adduct identity in the neural scorers | vocabulary uses `[M+FA-H]-` and `[M+H-H2O]+` | formate (8.9% of spectra) and water-loss adducts with the test spelling map to index 0; consistent with training, not fixable by a cell |

np-examples adduct shares for reference: `[M+H]+` 48.1%, `[M-H]-` 23.3%, formate 8.9%, NH4 8.3%,
Na 6.8%, -H2O 2.0%, K 1.4%, -2H2O 0.7%, Cl 0.6%. Molecules: positive-only 40.8% (upper bound of
the weak group), negative-only 7.2%, both 52%.

## 3. Question 2: thresholds

| threshold | where | verdict |
|---|---|---|
| dual-sync 3.0 ppm with wrong-sign scale | cell 16 | bug, see 0.1; with the right sign 3.0 ppm keeps 96% of truths |
| VT window -3.0 to +4.6 ppm | cell 33 | truth outside in 3.2% of np-examples molecules (molecule-level error median -1.45 ppm, sd 1.54); acceptable, tuned but physically centred |
| V8 mass prior | cell 13 | penalises the truth in 5.6% of np-examples molecules; FC mass score at the truth median 0.957; acceptable |
| library gates 0.90 (N-1c, ExtLib, frozen), 0.825 (weak group, dead FC guard), 0.80 / 0.72 (ExtLib) | several | three different notions of "library confirmed"; the 0.825 is public-tuned and defines STRAT, the most score-sensitive switch (STRAT on non-weak = -0.009, board). Fragile, but no evidence that moving it helps |
| rank-1 lock (KEEP1 in fusion, D-L1, P5, FR, APRIOR) | cells 15, 18 to 20, 36 | board says broad unlocks are 0 +- 0.001; the only justified unlock is the ICE-blind swap (0.2) |
| analog `TOP_NEIGHBOURS 12`, `MIN_SCORE 0.5`, same adduct only | cell 32 | N16 = N12 (board); same-adduct restriction is conservative but untested |
| AN2 top 50% of eligible, sanpier cap 15 | cell 36, swap cell | counts tuned on 124; on 276 the 50% rule scales, a fixed cap does not |
| weak group | cells 33, 37 | definition fragility, see 0.6 |
| Engine 1 pool 10 ppm | frozen | wide enough (error sd 1.5 ppm), not a loss |
| simulator budget formula | cell 36 | conservative by design; reorder (0.4) instead of raising it |

## 4. Questions 3 and 4: list defects

Checked with RDKit under our metric key (`casmi.metric.mkey_mol`): fork and NLC outputs have 0
duplicates of any kind in 300 real slots (details in 0.5), 0 short lists, 0 invalid, 0 salts or
charged species, 0 stereo-variant pairs, all masses within 10 ppm of the adduct-corrected
target. 388 rows of each file are the `CCO` filler of the smoke run. The only wrong-formula
mechanism found is 0.3 (ExtLib with a missing adduct); the only duplicates found are in our own
insert arms (2 lists).

Smoke truth trace (12 enveda-180 molecules, synthetic, not representative): MRR 0.958 up to
NPX, 0.878 after NPX, then E180X and VT demote the truths by design. The one informative
observation is the NPX move of a library-confirmed leader (0.7).

## 5. Recommended order of work

1. Ship 0.1 + 0.3 + 0.5 + 0.6 together as one "bug-fix" arm (all safe for private); one board
   check, expected +0.002 to +0.005.
2. Add 0.4 (reorder) when the swap cell of 0.2 is wired in, in the same arm as the swap.
3. Spend spare submissions on at most one hypothesis of 0.7; NPX library shield first (it is
   the cheapest and consistent with the rest of the pipeline).
