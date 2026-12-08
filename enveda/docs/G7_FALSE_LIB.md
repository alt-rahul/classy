# G7: a swap on FALSE library hits (gold-hunt wave, 2026-12-08)

Agent G7. Lead from docs/G1_GAP.md (sections 1, 3, 5): lists whose library match is >= 0.825 to a structure that is
NOT the truth (bank-np 23 of 222, bank v1 53 of 400) hold the truth at rank 2 in 39% (bank-np) of cases, and every
swap arm stops there (library guard 0.825). On the test, TRUE library hits outnumber false ones about 2 to 1, so a
rule must separate the two. Scope: measurement first; an arm only if the rule passes. No GPU push, no submission.

**Sections 1 and 2 were committed before any number on the true-hit control or on the held-out split existed.**
Results go in section 3 onward only.

## 1. The true-hit control (design)

### 1.1 What exists, and why it cannot be used directly

- Both bank kernels mask the truth inside the kernel (setup cell drops the 265 bank keys from the train copy;
  ExtLib sources A / B and the frozen external-reference cache drop them too: `scripts/make_bank_np.py`). The
  masking is not a replay-side flag: an unmasked list needs a new GPU run of the whole fork (bank-np was 2.8 GPU h),
  which is outside this wave's budget, and a CPU run of the fork is far over the 12 h kernel limit.
- `scripts/eval_bank_np.py` and `scripts/w20_dropin_parity.py` replay cells downstream of e160 on the kernel's lists;
  they cannot add a library hit that the kernel never made.
- The 12 visible smoke lists of every commit run ARE true library hits (each visible spectrum is an enveda-180 train
  row, library_max 1.0; truths found by exact spectrum match, scratchpad `g7/vis_truth.py`). But in the commit run
  commit-only stages before e160 remove the truths and most training structures (training members per list: 7-16
  at `submission_pre_p5tail`, 0-8 at `submission_pre_e160`), so by the time the swap runs 8 of 12 truths are gone
  and the rest sit at ranks 4-11 (truth ranks after STRAT: 0,0,0,0,0,4,4,7,0,0,0,11; all 12 were rank 1 or 2 at
  `submission_pre_p5tail`). They are not a control for a post-swap cell. (Side fact: the swap-b dry run, guard
  open, fired on 3 of these 12 lists; one of the 3 promoted the truth from rank 7.)
- The fork's library search (`V.run(...)` in frozen cell 39, `info['lib_max']`) lives in the third-party `v1engine`
  package, which is not on disk; a faithful reimplementation is not possible offline.

### 1.2 The control used: simulated true-hit lists from the same bank intermediates

For every bank molecule whose truth is in its final list (bank-np 221 of 222, bank v1 317 of 400), the true-hit list
is the kernel's final list with the truth moved to rank 1 and every other candidate kept in order (rank 2 = the
kernel's leader when the truth was not first, else its rank 2). The library hit IS the truth, so the truth counts as
a training member (it is in the library). Everything else comes from the same dumps as the false-hit lists:
`bank_lists_final.csv`, `bank_e160_state.json` (ICE, GL, V10, V9, CP, V11 per SMILES), `bank_dump.json`.

Why this is the right object for a post-swap cell:
- A true library hit on the test puts the truth at rank 1; the swap's question is only "does the rule demote the
  leader", which depends on how the scorers rate the truth against the rank-2 candidate. The scorers do not read the
  library, so their scores of the truth and of the other candidates are the same as in the masked run.
- z-scores are taken over the same 25 SMILES, so they are unchanged by the reorder.
- Leak direction: on the test, a true-hit truth is a training structure, so jnliang's scorers (trained on train) have
  seen it, as they have seen the np-examples. bank-np simulated true hits are therefore representative of test true
  hits; bank v1 simulated true hits (out-of-train truths) are pessimistic (scorers favour the truth less, so the rule
  fires more). The decision uses the WORSE of the two.

What it cannot see (stated before any result):
- library-derived features (cosine band, matched peaks, precursor delta, library adduct / CE / instrument, which
  structure matched): they have no value in the masked run for the truth. **The rule family therefore uses no
  library feature except the 0.825 gate itself.**
- the frozen pipeline's other evidence for the truth (main / engine2 / PubChem ranks) changes when the library
  matches; not used.
- the order of ranks 2-25 in a real true-hit list. If library-similar training structures rise to rank 2 there more
  often than in the simulation, the membership condition below fires LESS on real true hits than on simulated ones
  (conservative).
- real true-hit lists with the truth at rank 2 (G1: a few percent; a swap there helps). Ignored (conservative).

## 2. Pre-registration (written before any true-hit or held-out number)

### 2.1 Data and split

- F (false hits): bank lists with library_max >= 0.825 (`bank_dump.json` library_max `max_e160`, the value the swap
  cell reads), bank-np run222 (23) and bank v1 (53). Truth ranks from `casmi.metric.mkeys`.
- T (true-hit control): section 1.2, bank-np (221) and bank v1 (317).
- Split: `int(md5(molecule_id).hexdigest(), 16) % 2`: 0 = discovery, 1 = held-out, the same for F and T.
- Before writing this section I saw one table: the scorer features (n scorers above the leader, fused margin) of the
  76 F lists, all molecules, no split. I did not see T, membership, or any rule outcome.

### 2.2 Rule family (14 rules; the action is always: rank 2 to rank 1, old leader to rank 2)

Every rule needs `lib >= 0.825` and **c_same**: rank 2 has the leader's molecular formula and another metric key.
Optional conditions:
- **c_mem**: the leader's InChIKey14 is a training structure and rank 2's is not (train.parquet `inchikey14`).
  Rationale: the frozen library holds training structures only, so on a false hit the library structure is a
  member and a truth that the library missed is usually not; a member leader with a non-member rank 2 is the
  false-hit shape. In a false-hit list whose leader is already the (non-member) truth, c_mem blocks the swap.
- **c_agree(A)**: every scorer that scores both (ICE, GL, V10, V9, CP, V11; at least 4 present) puts rank 2 above
  the leader (A = all), or all but one (A = m1).
- **c_fused(T)**: e160-weighted z margin (z over the list; weights of the swap cell: 6 scorers .25 .25 .22 .10 .10
  .08; one of ICE / GL .34 .26 .14 .14 .12; neither .48 .22 .16 .14) >= T, T in {0, 0.5, 1.0}.

Family: {c_same}, {c_same, c_mem}, and {c_same, c_mem on/off, c_agree all / m1, c_fused 0 / 0.5 / 1.0} (12) = 14.

### 2.3 Scores, selection and the pass bar

- dRR per list: F: +0.5 if the truth was at rank 2, -0.5 if at rank 1, else 0 (only ranks 1 and 2 move). T: -0.5
  per fire.
- Expected private effect at the test mix: `E = s_F * mean_F(dRR) + s_T * mean_T(dRR)` with s_F = 0.085 and
  s_T = 0.165 (true:false about 1.9:1). Source: G1 section 3 (true library hits 16-17% of molecules from the
  library-only probe 0.151 at MRR 0.90-0.95; false hits 8-10% = the bank false-hit rate 10-13% times the 83% of
  molecules whose truth is not in the library). mean_F pools both banks; mean_T is the WORSE bank.
- 90% CI: bootstrap over lists (F and T resampled separately, 5,000 draws, seed 0).
- Selection on the discovery half only: the rule with the largest E among those with F fire rate >= 25% and T fire
  rate < 3% (worse bank); if none qualifies, the rule with the largest E, marked "bar not met on discovery".
- PASS (held-out half, the selected rule, unchanged): F fire >= 25% (pooled), T fire < 3% (each bank), E > 0 with
  CI lower >= 0. Then the same numbers on all molecules, on bank-np honest-95 (identity folds 0 and 1) and per bank
  (information). Anything else: no arm, KILL at 12-10 06:00 unless a new, separately pre-registered family passes.
- Not tuned after the held-out read. No threshold moves.

## 3. Implementation (written after the runs)

- Code: `scripts/g7_false_lib.py` (`table` writes `data/processed/g7/g7_lists.parquet`: 76 F rows, 538 T rows;
  `run` does selection, held-out read and the information splits, `logs/g7_false_lib.md` / `.json`). Tests:
  `tests/test_g7_false_lib.py` (constants equal this doc, rule logic, dRR signs, worse-bank E). Scratchpad helpers
  (not in the repo), in `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/g7/`:
  `vis_truth.py`, `vis_rank.py` (smoke truths), `guardoff.py` (4.4), `lock1.py` (4.4b), `bankdmrr.py` (4.3).
- **Bug found and fixed before any conclusion.** The first run kept each T row's masked-run library value, so the
  0.825 gate silently dropped about 490 of the 538 true-hit rows: T fire rates read 0-1.4% and the selected rule
  (same + agree_m1 + fused >= 0) looked nearly safe. Section 1.2 defines a T list as a true library hit, which passes
  the gate by definition; the fix sets `lib = 1.0` on T rows (`lib_masked` keeps the old value). The whole
  pre-registered procedure was rerun unchanged. The selection changed; the held-out verdict was FAIL in both runs.
  Only the fixed run is reported below.
- Split sizes: F discovery 35 (np 13, v1 22), held-out 41 (np 10, v1 31); T discovery 282, held-out 256. By chance
  the held-out F half holds only 2 of the 13 rank-2 truths (discovery 11), so it can show at most +1.0 RR of gain.
  A leave-one-out design would have had more power; I did not run one after the fact (section 5).

## 4. Results

### 4.1 Selection on the discovery half

No rule met the bar on discovery (F fire >= 25% and T fire < 3% in each bank). The only rule with F >= 25% besides
the unconditioned one, same + agree_m1 + fused >= 0, fired on 5 of 121 bank-np true hits (4.1%). Fallback by the
pre-registered rule: largest E.

| rule (discovery) | F fires | F promoted / broken / neutral | T fires (np, v1) | E private (90% CI) |
|---|---|---|---|---|
| same (guard simply off) | 34/35 | +11 / -8 / 15 | 119/121, 133/161 | -0.0775 |
| same + agree_m1 + fused >= 0 | 11/35 (31%) | +7 / -1 / 3 | 5/121, 3/161 | +0.0039 [-0.0018, +0.0096] |
| same + agree_m1 + fused >= 0.5 | 7/35 (20%) | +4 / -0 / 3 | 1/121, 1/161 | +0.0042 [+0.0002, +0.0080] |
| **same + mem + agree_m1 + fused >= 0 (selected)** | 5/35 (14%) | +5 / -0 / 0 | 2/121, 3/161 | **+0.0045** [+0.0001, +0.0087] |

### 4.2 Held-out read (the pre-registered verdict): FAIL

| selected rule, held-out | F fires | F promoted / broken / neutral | T fires (np, v1) | E private (90% CI) |
|---|---|---|---|---|
| same + mem + agree_m1 + fused >= 0 | 3/41 (7%) | +1 / -0 / 2 | 1/100, 6/156 (3.8%) | **-0.0021 [-0.0048, +0.0005]** |

Fails all three conditions: F fire 7% (< 25%), T fire 3.8% on bank v1 (>= 3%), E < 0.

### 4.3 The three sets the task names (information; in-sample for the selection)

Bank dMRR is over all molecules of the bank (F lists change, nothing else); the true-hit control is the dMRR per
true-hit list; E is the expected private effect at the 1.9:1 mix. 90% bootstrap CIs.

| rule | bank-np 222 | bank-np honest-95 | bank v1 400 | true-hit control np / v1 (fires) | E private, all molecules |
|---|---|---|---|---|---|
| selected: same + mem + agree_m1 + fused >= 0 | +0.0135 [+0.0045, +0.0225], +6 / -0 | +0.0211 [+0.0053, +0.0368], +4 / -0 | 0.0000, +0 / -0 | -0.0068 (3/221) / -0.0142 (9/317) | +0.0010 [-0.0014, +0.0035] |
| G1's a-priori rule: same + agree_all (+ fused >= 0) | +0.0045 [0, +0.0113], +2 / -0 | +0.0053 [0, +0.0158], +1 / -0 | +0.0025 [0, +0.0050], +2 / -0 | -0.0090 (4/221) / -0.0032 (2/317) | +0.0007 [-0.0013, +0.0030] |
| best E of the family: same + agree_m1 + fused >= 0.5 | +0.0068 [+0.0023, +0.0135], +3 / -0 | +0.0105 [0, +0.0263], +2 / -0 | +0.0025 [0, +0.0063], +2 / -0 | -0.0068 (3/221) / -0.0047 (3/317) | +0.0017 [-0.0006, +0.0037] |
| same + agree_m1 + fused >= 0 (the only F >= 25% rule) | +0.0113 [+0.0023, +0.0203], +6 / -1 | +0.0211 [+0.0053, +0.0368], +4 / -0 | +0.0025 [0, +0.0063], +2 / -0 | -0.0181 (8/221) / -0.0142 (9/317) | +0.0009 [-0.0024, +0.0037] |

The realistic pairing (honest false hits = bank v1 F, true hits whose structure the scorers have seen = bank-np T)
gives E +0.0001 [-0.0019, +0.0025] (G1's rule), +0.0005 [-0.0015, +0.0028] (best-E rule), -0.0011 (selected).

Mix used for E: s_F 0.085, s_T 0.165 (about 1.9:1). G1 section 3 gives true library hits 16-17% of molecules (the
library-only public probe 0.151 at in-list MRR 0.90-0.95) and false hits 8-10% (bank rate 10-13% of masked
molecules times the 83% whose truth is not in the library); TEST_FORENSICS_1207 has no direct count (the local test
is a placeholder). At this mix, E > 0 needs the net promotion rate among false-hit lists to exceed about twice
the fire rate among true-hit lists.

### 4.4 Information: lifting the guard on the existing swap arms (scratchpad `g7/guardoff.py`)

Arms a / b exactly as in the swap cell (any same-formula challenger of the top 25), `C2_LIB_GUARD = None`:

| | F lists | true-hit control | E private |
|---|---|---|---|
| bank-np | 3 fires, +1 / -2 (sum dRR +0.17) | 9 of 221 fire, all break the truth | -0.0022 |
| bank v1 | 22 fires, +2 / -3 (sum dRR +0.83) | 6 of 317 | -0.0004 |

The 0.825 guard on arms a and b is right: without it they lose.

### 4.4b Information: a rank-1-locked reorder of ranks 2-25 (scratchpad `g7/lock1.py`)

A change that keeps rank 1 cannot touch a true hit whose truth leads, so it has no true-hit cost (G6 found the
same pocket from the routing side: false matches >= 0.9 shield lists from PubChem). Ceiling on the 76 false-hit
lists (every listed truth at ranks 3-25 moved to rank 2): sum dRR 1.32 (np) + 3.01 (v1), E +0.0049. The plain e160
fused order of ranks 2-25 (swap-cell weights) gets np -1.42 (+1 / -8: it pushes 8 of the 9 rank-2 truths down),
v1 +1.19 (+8 / -2), pooled E -0.0003; moving only the best fused candidate to rank 2: E +0.0001. Not a lever
with today's scorers; the pocket is small even at its ceiling.

### 4.5 The measured map (shares of lists; no rule)

| bank | group | n | rank 2 same formula | all scorers prefer rank 2 | all but one | fused >= 0 | leader a train member | rank 2 a member |
|---|---|---|---|---|---|---|---|---|
| np | F, truth rank 1 | 10 | 1.00 | 0.00 | 0.10 | 0.50 | 0.00 | 0.90 |
| np | F, truth rank 2 | 9 | 1.00 | 0.22 | 0.67 | 0.89 | 1.00 | 0.00 |
| np | F, truth deeper | 4 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 1.00 |
| np | T (truth leads) | 221 | 0.98 | 0.018 | 0.041 | 0.15 | (1) | 0.37 |
| v1 | F, truth rank 1 | 11 | 0.91 | 0.00 | 0.00 | 0.09 | 0.00 | 0.09 |
| v1 | F, truth rank 2 | 4 | 1.00 | 0.50 | 0.50 | 0.75 | 0.00 | 0.00 |
| v1 | F, truth deeper / missing | 38 | 0.84 | 0.16 | 0.26 | 0.45 | 0.08 | 0.11 |
| v1 | T (truth leads) | 317 | 0.86 | 0.006 | 0.032 | 0.13 | (1) | 0.035 |

Readings:
- **The true-hit risk is real but small per list, and it is the same size as the gain.** All six scorers prefer
  the rank-2 isomer over a correct library leader in 0.6-1.8% of true-hit lists, all but one in 3.2-4.1%. The
  scorer-agreement rules promote 5-10% of false-hit lists (4-8 of 76) and break 0-1. At about 2:1 the net
  promotion rate must beat twice the true-hit fire rate (2 x 1-4% = 2-8%), so every rule nets +0.000 to +0.002
  with a CI across zero.
- **The honest false-hit side is tiny.** 13 of the 76 false-hit lists hold the truth at rank 2; 9 of them are on
  bank-np, where jnliang's scorers have seen the np-examples (W15 1.5), so their promotions are inflated. Bank v1
  (honest scorers, drug-like) has 4, and the best rules catch 2 of them with 0 broken leaders.
- **Membership (c_mem) is a bank artefact.** On bank-np it splits rank-1 from rank-2 false hits perfectly (the
  masked truth is a non-member by construction, the library isomer a member), but on bank v1 the false-hit leader
  is a member in 0 of 15 lists with the truth at rank 1 or 2, and in true-hit lists rank 2 is a non-member 63%
  (np) / 96% (v1) of the time. It does not separate true from false hits.
- Negative-only false hits: 3 on bank-np, all with the truth at rank 2 and 3 of 4 neural scorers for it (G1's
  pocket), 1 on bank v1. Too few for a rule.

## 5. Verdict: KILL (12-08, ahead of the 12-10 06:00 pivot)

- The pre-registered rule fails on the held-out half (E -0.0021 [-0.0048, +0.0005], F fire 7%, T fire 3.8%), and
  no rule of the family meets G1's bar on any set: the only one firing on >= 25% of false hits breaks 3.6% (np) /
  2.8% (v1) of true hits, and every rule's expected private effect has a 90% CI across zero (best +0.0017
  [-0.0006, +0.0037], in-sample).
- No arm was built. No push, no kernel, no submission, no GPU.
- Why not wait for 12-10 06:00: no new data can arrive before then. A second family tested on the same 76
  false-hit lists would be selection on seen data, and the false-hit side (13 rank-2 truths, 4 of them honest) is
  what binds, not the rule shape. A post-hoc leave-one-out on the same family cannot pass either: the one rule with
  F >= 25% fails the true-hit bar on all molecules.

What would reopen it (none is cheap, none is planned):
1. A fresh false-hit sample with honest scorers on NP chemistry: a new masked NP bank (no unused NP timsTOF
   molecules exist offline: all 250 np-examples are used; the 28 over 600 Da are out of the test's range). Bank v2
   (385 drug-like, 71% [M+NH4]+, 4.8 GPU h) would add about 50 false hits with about 4 at rank 2: not enough.
2. The true-hit library-score distribution. Library features (cosine band, matched peaks, adduct / CE of the
   matched entry) are the one class the simulation cannot see; if true hits sit mostly at library_max >= 0.90 while
   the rank-2 false hits sit at 0.83-0.89 (bank-np 9 of 9, bank v1 3 of 4), a band condition would cut the
   true-hit cost. Measuring it needs the fork's library engine (`casmi.engine` / `v1engine` from the fork's code
   dataset, not on disk) run unmasked on the np-examples on Kaggle, with the np-examples' own enveda rows removed
   (they would self-match at 1.0). Even then the false-hit side stays at 4 honest events.

## 6. Not verified

- The simulated control's rank 2: in a real true-hit run the frozen ranker sees library evidence for the truth and
  may order ranks 2-25 differently; a real unmasked GPU run would show it.
- s_F / s_T come from G1's accounting (one third-party probe and bank rates), not from the test.
- Whether jnliang's scorers favour true-hit truths on the test as much as the np-examples on bank-np (the reason
  bank-np T is called realistic in 1.2).
