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
