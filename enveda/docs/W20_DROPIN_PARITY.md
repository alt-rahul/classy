# W20: GLACIER-ft drop-in sign replay on bank-np, and kernel-vs-replay parity

Agent W20, 2026-12-08. Local CPU only: no Kaggle push, no submission, no third-party code executed locally, no
`pc_src_mask` / `src_mask` read, no NIST data. Serves docs/FABLE_PLAN_1208.md section 5 jobs 1 and 2 (and 3 if
time). Script: `scripts/w20_dropin_parity.py` (own file).

**Section 1 (the rule) was written and committed before any GLACIER-ft list or MRR number was computed.** Results go
in sections 3 onward; the rule does not change after they are seen.

## 1. Pre-registered rule (task 1)

### 1.1 The question

Does replacing stock GLACIER by hukumjailer's timsTOF fine-tuned GLACIER **inside the e160 fusion** (the drop-in
form of zhenruiweng s531ft and of W1's `glft` arm: same inputs, same weights, only the checkpoint changes; not a
separate RRF vote) move bank-np MRR@25 up or down on the molecules the checkpoint never saw?

Checkpoints (from the coordinator, 12-08): `glacier_timstof.pt` (fold 0, sha256 `72b891f8...`) and
`glacier_timstof_fold1.pt` (fold 1, sha256 `6bc19582...`), the `gl_ft0` / `gl_ft` columns of
`data/processed/glft/banknp/bank_gl_scores.parquet` (w15-glbanknp-cpu-p0/p1). NOT the PosNeg checkpoint of
`casmi26-0527-swap-glall` (killed, stays killed). Positive lists only; every list without stock GLACIER scores in
the kernel stays as it is.

### 1.2 What is replayed (facts established before the rule, stock scores only)

Pipeline after the e160 cell in the bank-np kernel (`bank_stage_times.json`, cells 34-44): pre-overlay snapshot ->
e160 (FC, AN2, step 5 scorers, step 6 fusion) -> STRAT -> RRF (off) -> fork lists -> NLC -> swap arm a (cap 15 per
400) -> final lists. GLACIER enters e160 only at step 6 (ranks 2-25, same-formula groups, rank 1 locked) and the
swap cell's `_gl_out` (arm a acts only on ICE- and GLACIER-blind lists).

Parity of our replay of that chain with the kernel's own stock scores (checked before the rule):

| stage | our code | kernel file it must equal | equal lists |
|---|---|---|---|
| e160 step 6 | `make_iceft.e160_input` + `e160_replay` (own implementation of the documented algorithm) | `submission_pre_strat.csv` | 222 / 222 |
| STRAT | weak group (kernel dump, 98) gets `submission_pre_e160.csv` back, others keep the e160 output | `bank_lists_fork.csv` | 222 / 222 (98 weak, 124 non-weak) |
| NLC | `eval_bank_all.step_nlc` (`scripts/nlc_cell.py`, our port) | `bank_lists_nlc.csv` | 222 / 222 (37 changed by the kernel) |
| swap arm a | `eval_stack_hj.swap_lists(swap_a15)` (`eval_arbiter_bank.sanpier_arm`, our static reimplementation) | `bank_lists_final.csv` | 222 / 222 (same 3 fired) |

So the e160 -> final chain is replayed exactly. Consequence known before the rule: STRAT gives the 98 weak lists their
pre-e160 lists back, so the drop-in can only act on the 124 non-weak lists.

Score parity (stock checkpoint, CPU pass of w15-glbanknp vs the kernel's GPU e160 scores, the 4,960 keys the kernel
scored, all present in the CPU file): correlation 0.995, median absolute difference 0.0014, per-list Spearman median
0.994, 9 of 201 lists under 0.9. Two input differences explain part of it: the CPU pass uses the pool policy, which
adds `[M+Na]+` spectra to the 12 GLACIER-scored lists that have no `[M+H]+` spectrum (H1N1 proxies only in the
kernel); the rest is runner / device noise. This is the replay error that the primary comparison cancels.

### 1.3 Arms (all through the exact chain of 1.2)

- **REF-K**: the kernel's own stock GLACIER (GPU, H1N1 inputs) = the kernel's final lists.
- **REF-C**: the stock GLACIER CPU pass (`gl_stock`) in step 6 (and in the swap's `_gl_out`).
- **FT**: the honest GLACIER-ft column in step 6 (and in `_gl_out`): `gl_ft0` on identity fold 0 molecules,
  `gl_ft` on identity fold 1 molecules (dmitriigluzdov identity folds, `data/processed/bank_np/honest95`).
- Drop-in coverage: in REF-C and FT a candidate gets a GLACIER score only where the kernel's stock GLACIER scored it
  (same inputs, same coverage; the two lists GLACIER-scored by the CPU pass but not by the kernel get none). Lists
  the kernel did not score with GLACIER (negative-only and the rest) are unchanged in every arm.

### 1.4 Decision (honest subset, n 95 = identity folds 0 and 1 of the 222 run molecules)

- **Primary comparison: FT minus REF-C** on the honest 95, at the final-list stage (fork + NLC + swap arm a):
  per-molecule reciprocal rank on the metric key (MRR@25), mean difference, paired bootstrap 90% CI (5,000
  resamples, seed 0, `eval_bank_all.boot_ci`), rank-1 truths gained / lost. Same runner, same device, same inputs on
  both sides, so the difference is the checkpoint only.
- **Rule (as briefed): the drop-in may ride on final 2 only if the primary honest delta >= 0 AND rank-1 truths lost
  <= rank-1 truths gained. Otherwise it is VETOED.**
- Secondary (information, cannot change the verdict): FT minus REF-K on the honest 95 (includes the CPU-vs-GPU and
  input-policy error). If primary and secondary disagree in sign, the verdict still follows the primary and the doc
  says the effect is inside the replay error.
- Information only, never a verdict:
  - all 222 molecules with `gl_ft0` everywhere and with `gl_ft` everywhere (both checkpoints partly trained on the
    folds they did not hold out);
  - per fold (fold 0 n 47 with `gl_ft0`, fold 1 n 48 with `gl_ft`);
  - the e160-stage delta (before STRAT), lists changed, lists with the truth moved;
  - sensitivity: the honest primary with the GLACIER-scored lists that have no `[M+H]+` spectrum kept on REF-C (their
    CPU inputs differ from the kernel's H1N1 inputs);
  - REF-C minus REF-K (the replay error itself).
- Not in scope: the fix bundle (not replayable on bank-np), swap-b (uses `_gl_out` but is not in final 2), the
  public board. Stated bias (docs/W15_NP_JUDGE.md 1.5): the fork's other scorers may know the np-examples; the
  GLACIER-ft folds are honest on their own fold only.

## 2. Parity check plan (task 2)

- Smoke lists (`dist/kaggle/output/casmi26-0527-swap-dreams_v1`, 12 real lists, commit run with the library guard
  lifted): our offline DreaMS replay (`eval_bank_hj.fuse_all` / `arm_lists`, W 0.5, K 10, DreaMS family dg0 + dg1)
  from the kernel's own input (`submission_pre_hj.csv`) and the kernel's own GPU scores (`hj_scores.json`) against
  the kernel's `submission_hj_free.csv`, `submission_hj_agree.csv`, `submission_hj_mlock.csv` and `submission.csv`:
  lists equal, rank 1 equal. The smoke run did not dump the six e160 scorers, so the q 0.5 margin lock is checked
  as consistency (each kernel mlock list must equal our free or our rank-1-kept list, with 6 locked and 3 rank-1
  changes as the kernel audit says), not recomputed. The swap there was a dry run (0 fired).
- bank-np: the swap and the rest of the kernel tail, section 1.2. The DreaMS cell never ran inside a bank-np kernel
  (its scores come from the CPU scoring kernel w2-hjbank-np-cpu and the fusion was replayed offline), so there is no
  kernel DreaMS list on bank-np to compare against; this is stated, not worked around.
