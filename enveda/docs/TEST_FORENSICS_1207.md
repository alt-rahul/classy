# Test forensics, 2026-12-07

Author: forensics agent (Fable). Scripts: `scripts/class3_probes/tf_*.py`, outputs in
`scripts/class3_probes/_out/tf_*`. All numbers below are measured today unless marked otherwise.

## 0. Verdict

1. Direct forensics of the hidden test is impossible locally. `data/raw/test.parquet` is a
   placeholder built from enveda-180 training rows, and the local 0.527 fork output is a
   12-molecule smoke run. The original task (class and family table of the weak group,
   contradiction rate of the 0.527 rank 1, family generators) was therefore not done.
2. Re-scoped task (coordinator): a hard-fact constraint filter for generated windows and a
   demotion guard for list heads. Both are KILLED by measurement:
   - VA windows (C3h, joint score): top-1 0.2800 -> 0.2794 cross-fitted (0.2800 in-sample);
     kill threshold was +0.02.
   - Even a perfect oracle for any single binary fact gains at most +0.013 top-1.
   - List-head guard: a wrong rank 1 contradicts a fact while the truth is clean in 0 to 1 of
     347 cases.
3. The module `scripts/class3_probes/tf_facts.py` is importable and safe (truth retention 1.000
   with the four active rules), but it removes 0.1% of rows. Do not spend build time wiring it in.

## 1. The local "test" is not the hidden test

| check | result |
|---|---|
| local test spectra that are exact enveda-180 train rows (same precursor m/z and base peak count) | 1,213 of 1,213 (1,222 matching train rows, all `ingest_lib = enveda-180`) |
| neutral mass of the 400 local molecules | 246 to 439 Da, median 328 (hidden test per the data page: 157 to 1,159, median 348) |
| rank-1 formula of our R1 list (`submissions/20261127_r1_ranker.csv`) | N in 100%, S 27%, F 24%, Cl 11%, Br 5% |
| `docs/COMPETITION.md` line 32 | "the public test.parquet is made of training examples and is replaced by the hidden test set on re-run" |
| `dist/kaggle/output/casmi26-kozykappa-0527-fork/submission.csv` | 12 real lists, 388 rows are the filler `CCO` (smoke run, `run_manifest.json`: 12 molecules) |
| `dist/kaggle/output/casmi26-a2-fork-merge_v5/submission.csv` | fork lists padded with alcohol fillers (`CO`, `CCO`, ...); also a local smoke artefact |

Consequences:

- No class table, family table or labdane check of the hidden weak group can be produced
  offline. The rerun's outputs never come back, so forensics only pays if it changes the
  ranking inside the notebook.
- Any statistic computed on the local `test.parquet` (weak-group size, test-test edge rate,
  adduct mix) describes Enamine-like synthetics, not class 3. Check that no T1 or VA number in
  other docs came from it.

## 2. Hard-fact filter on generated windows (VA rows)

Setup: 3,250 held-out natural products (3,000 NP-OTHER + 250 NP-TIMS), VA windows and
cross-fitted joint score from `data/processed/va_score/oof_scores.parquet`, window [-4,8] ppm.
Facts are neutral losses from the precursor and diagnostic ions (`tf_facts.spectral_facts`);
requirements are SMARTS features or element counts of the candidate.

### 2.1 Precision of the facts on the truths (C3h molecules, relative intensity >= 0.2)

| fact -> requirement | n fired | truth satisfies |
|---|---|---|
| H2O loss -> O >= 1 | 248 | 1.000 |
| 2 H2O -> O >= 2 | 81 | 1.000 |
| hexose loss 162.0528 -> formula contains C6O5 | 69 | 0.986 |
| deoxyhexose 146.0579 -> C6O4 | 31 | 1.000 |
| pentose 132.0423 -> C5O4 | 38 | 0.974 |
| hexose loss -> sugar ring (any linkage) | 69 | 0.870 |
| deoxyhexose loss -> sugar ring | 31 | 0.677 |
| pentose loss -> sugar ring | 38 | 0.500 |
| CH3OH loss -> methoxy | 59 | 0.932 |
| CH3 radical -> O-methyl or N-methyl | 87 | 0.862 |
| CO2 loss -> carboxyl or ester | 92 | 0.913 |
| NH3 loss -> N >= 1 | 59 | 0.797 |
| acetic acid loss -> O-acetyl | 85 | 0.435 |
| ketene loss -> acetyl | 28 | 0.429 |
| m/z 105.033 -> benzoyl or benzene | 48 | 0.979 |
| m/z 91.054 -> benzene ring | 295 | 0.610 |
| caffeoyl / coumaroyl / feruloyl / galloyl loss -> that acyl | 9 to 15 each | 0.11 to 0.42 |

Only element-count facts reach the 0.97 retention bar. Substructure facts do not: a "sugar
loss" at 4 mDa / 10 ppm is a chance coincidence or a non-sugar C6H10O5 loss in 13% of cases,
and acyl losses are wrong more often than right. Examples of truths that show a strong
"hexose loss" without any sugar: NO01348 (germacranolide ester), NO01930, NO02815
(sesquiterpene lactones), NT00228 (triterpenoid).

The N-rule carries no information here: every row of a 12 ppm window has the same nominal
mass, hence the same N parity.

### 2.2 Oracle bound: what a perfect fact caller could gain

Rows whose feature differs from the truth's are removed (truth always kept).

| oracle knowledge | C3h top-1 (base 0.2800) | C3e top-1 (base 0.4111) | rows kept |
|---|---|---|---|
| sugar present yes/no | +0.0028 | +0.0037 | 0.96 |
| acetyl present | +0.0015 | +0.0034 | 0.93 |
| methoxy present | +0.0077 | +0.0114 | 0.74 |
| carboxyl present | +0.0052 | +0.0071 | 0.73 |
| ester present | +0.0089 | +0.0117 | 0.72 |
| free OH present | +0.0126 | +0.0160 | 0.72 |
| benzene ring present | +0.0049 | +0.0065 | 0.86 |
| N present / S present | +0.0012 / +0.0015 | +0.0018 / +0.0009 | 0.95 / 0.98 |
| exact formula | +0.0031 | +0.0031 | 0.92 |
| RDBE (exact) | +0.0028 | +0.0028 | 0.93 |
| number of OH (exact) | +0.0268 | +0.0354 | 0.35 |
| number of rings (exact) | +0.0280 | +0.0338 | 0.43 |
| all 12 binary facts together | +0.0425 | +0.0542 | 0.27 |

Why so little: a VA window (n_seeds >= 2) is made of one-edit products of one family, so its
rows already agree with the truth on formula (92%), sugar (96%) and N (95%). The joint score
picks the truth in 63% of the windows that contain it; the remaining errors are positional
isomers. The only informative quantities are exact counts (OH, rings), which no neutral loss
gives with 0.97 precision.

### 2.3 The real filter

| rule choice | top-1 | MRR | truth retention | rows removed |
|---|---|---|---|---|
| none (base) | 0.2800 | 0.3056 | - | - |
| rules with precision >= 0.985 picked on the other fold parity | 0.2794 | 0.3048 | 0.9979 (3 of 1,444 lost) | 0.35% |
| in-sample (H2O, 2 H2O, hexose -> C6O5, deoxyhexose -> C6O4) | 0.2800 | 0.3056 | 1.0000 | 0.12% |

NP-TIMS alone: 0.656 -> 0.652 (cross-fit), 0.656 -> 0.656 (in-sample). C3e: the same picture
(0.4111 -> 0.4105 / 0.4111). Verdict: KILL (needed +0.02).

Not measured: T1 anchor windows and BRICS products. T1 windows hold 3 to 4 products of one
anchor at one mass, so they are even more homogeneous; I expect the same null. A BRICS window
(mixed formulas and scaffolds) is the one place where the element-count rules could remove
rows; the four active rules are safe to apply there (retention 1.000) but are untested.

## 3. Demotion guard on list heads (R8 ranker lists, top 25, held-out truths)

Contradicting candidates are moved below the clean ones (stable).

| cell | rule set | truth contradicts | right rank 1 contradicts | wrong rank 1 contradicts | wrong rank 1 contradicts, truth in list and clean | top-1 |
|---|---|---|---|---|---|---|
| C1 (n 713) | strict | 0 / 683 | 0 / 594 | 0 / 119 | 0 / 89 | 0.8331 -> 0.8331 |
| C1 | medium | 13 / 683 | 12 / 594 | 1 / 119 | 0 / 89 | 0.8331 -> 0.8219 |
| C2-NP (n 1,000) | strict | 0 / 945 | 0 / 755 | 0 / 245 | 0 / 190 | 0.7550 -> 0.7550 |
| C2-NP | medium | 13 / 945 | 10 / 755 | 5 / 245 | 0 / 190 | 0.7550 -> 0.7490 |
| C2-NP | loose | 41 / 945 | 34 / 755 | 12 / 245 | 0 / 190 | 0.7550 -> 0.7400 |
| C2-PC (n 500) | medium | 1 / 450 | 0 / 382 | 2 / 118 | 0 / 68 | 0.7640 -> 0.7640 |
| C2-PC | loose | 7 / 450 | 5 / 382 | 3 / 118 | 0 / 68 | 0.7640 -> 0.7640 |

A wrong rank 1 contradicts a fact as often as a right one (2% vs 1.3% to 2%), i.e. the
contradictions are caller noise, not candidate errors. Fixable formula or adduct errors at the
head of the list: 0 of 347 wrong heads with the truth in the list under the strict and medium sets, 1 of 347 under the loose set. Verdict: KILL.
Caveat: these are our R8 lists, not the fork's; the fork's candidates pass the same mass
window, so I expect the same result.

## 4. Family generators

Not attempted. Without the hidden spectra there is no family to target, and
`docs/FABLE_CLASS3_IDEAS.md` already killed the unanchored versions (glycoside assembly,
scaffold recombination) with window measurements. Section 2.2 adds one fact for T1 / T2:
inside a family window the remaining errors are counts and positions, so effort belongs in
the differential ranker (T3), not in filters.

## 5. Files

| file | purpose |
|---|---|
| `scripts/class3_probes/tf_facts.py` | module: `spectral_facts`, `structure_features`, `contradictions`, `filter_window`; `RULES_ACTIVE` = the 4 safe rules |
| `tf_prep.py`, `tf_feats.py` | SMILES and features of the window rows, facts of the mock queries |
| `tf_eval.py [c3h or c3e] [window]` | rule precision, oracle bounds, filter effect (`_out/tf_eval_*.txt`, `tf_rule_precision.csv`) |
| `tf_guard.py` | list-head guard (`_out/tf_guard.txt`) |
| `tf_base.py`, `tf_libmatch.py` | first-pass probes of the local placeholder test (`tf_libmatch.py` was stopped, not needed) |
