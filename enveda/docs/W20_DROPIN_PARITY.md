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

## 3. Results, task 1: the drop-in (computed after the rule commit 6a91d23)

Command: `python scripts/w20_dropin_parity.py --only dropin` (4 s on CPU). n 222 run molecules, honest 95 (fold 0
47, fold 1 48). Every arm runs through the exact chain of 1.2; the kernel's own stock column (REF-K) reproduces the
kernel's files on 222 / 222 lists at every stage (e160, fork, NLC, final; swap fired the same 3 molecules).

### 3.1 Decision

| comparison (final lists: fork + NLC + swap arm a) | n | delta MRR@25 | 90% CI | rank 1 gained / lost | lists changed | truths moved |
|---|---|---|---|---|---|---|
| **primary: FT minus REF-C, honest** | 95 | **+0.0000** | [+0.0000, +0.0000] | **+0 / -0** | 46 | 0 |
| secondary: FT minus REF-K, honest | 95 | +0.0000 | [+0.0000, +0.0000] | +0 / -0 | 46 | 0 |

**Rule applied as written: delta 0.0000 >= 0 and rank-1 lost 0 <= gained 0, so the drop-in is NOT VETOED: it may
ride on final 2.** Primary and secondary agree.

What the RIDE means, honestly: bank-np sees **no effect at all**, not a gain. The drop-in reorders ranks 2-25 of 46
honest lists but moves none of the honest truths. It is a harm filter that found no harm; it is not evidence for
the +0.001 that s531ft read on the public board.

### 3.2 Why nothing moves, and whether the test could have seen harm

- Exposure: of the 95 honest truths, 76 are at rank 1 of the step 6 input (locked by e160), 19 sit at rank 2-25 in a
  same-formula group, and only **11** of those are in lists the drop-in can touch (non-weak, so STRAT keeps the e160
  output, and GLACIER-scored): `m_11cd41, m_47f22c, m_5ad7b7, m_7c5932, m_835027, m_a27e88, m_a3d31f, m_b3fe61,
  m_c36b32, m_cad76c, m_ebbd9b`.
- In those 11 lists the fine-tuned checkpoint does change the truth's GLACIER rank inside its group (for example
  `m_a3d31f` 15th -> 4th of 24, `m_cad76c` 6th -> 2nd of 17, `m_11cd41` 1st -> 5th of 24), but the truth's fused
  position does not change in any of them: GLACIER is one of six z-scored terms (weight 0.25, with ICE 0.25, V10
  0.22, V9 / CP 0.10, V11 0.08 and the 1/(i+2) position prior; 0.34 in the five-term branch where ICE is missing),
  and stock and fine-tuned scores correlate 0.93 on bank-np (0.932 fold 0, 0.928 fold 1).
- Resolution check (added after the result, information only): the largest possible GLACIER change, the stock
  scores with their sign flipped, through the same chain moves 3 honest truths (+1 / -2): honest delta -0.0034
  [-0.0095, +0.0003], 0 rank-1 changes; all 222: -0.0002 [-0.0030, +0.0021]. So the instrument does see GLACIER
  changes when they are large; the fine-tuned checkpoint is far below that.
- The rank-1 half of the rule is structural: e160 locks rank 1, STRAT restores the weak lists, NLC locks rank 1, and
  swap arm a acts only on lists with neither ICE nor GLACIER (its fired set is the same 3 molecules in every arm).
  The drop-in cannot change a rank 1 in the final-2 stack (fork + fix + NLC + swap arm a). It would in a stack with
  swap-b, whose 6-of-6 gate reads `_gl_out` (not in scope; final 1).

### 3.3 Information rows (never a verdict)

| comparison | n | delta | 90% CI | rank 1 | lists changed | truths moved |
|---|---|---|---|---|---|---|
| replay error: REF-C minus REF-K, all | 222 | +0.0000 | [0, 0] | +0 / -0 | 55 | 0 |
| replay error: REF-C minus REF-K, honest | 95 | +0.0000 | [0, 0] | +0 / -0 | 24 | 0 |
| FT minus REF-C, honest fold 0 (`gl_ft0`) | 47 | +0.0000 | [0, 0] | +0 / -0 | 23 | 0 |
| FT minus REF-C, honest fold 1 (`gl_ft`) | 48 | +0.0000 | [0, 0] | +0 / -0 | 23 | 0 |
| FT minus REF-C, honest, e160 stage (before STRAT) | 95 | +0.0000 | [0, 0] | +0 / -0 | 82 | 0 |
| sensitivity: honest, the 5 GLACIER-scored lists without `[M+H]+` kept on REF-C | 95 | +0.0000 | [0, 0] | +0 / -0 | 43 | 0 |
| all 222, `gl_ft0` everywhere, minus REF-C | 222 | -0.0001 | [-0.0002, -0.0000] | +0 / -0 | 101 | 3 (all down) |
| all 222, `gl_ft` everywhere, minus REF-C | 222 | +0.0000 | [0, 0] | +0 / -0 | 101 | 0 |
| all 222, `gl_ft0` everywhere, minus REF-K | 222 | -0.0001 | [-0.0002, -0.0000] | +0 / -0 | 102 | 3 (all down) |
| all 222, `gl_ft` everywhere, minus REF-K | 222 | +0.0000 | [0, 0] | +0 / -0 | 99 | 0 |
| all 222, `gl_ft0` everywhere, e160 stage | 222 | -0.0005 | [-0.0012, -0.0000] | +0 / -0 | 190 | 4 (all down) |

- The all-222 rows include molecules the checkpoints trained on (the np-examples are in `train.parquet`); the fold-0
  file's 3 small losses are on such molecules. Information only.
- s531ft on the board uses `glacier_timstof.pt` (the fold-0 file); W1's `glft` arm uses the fold-1 file. On the test
  both are honest. bank-np gives no reason to prefer either (honest per fold: 0.0000 and 0.0000).
- Replay fidelity: the step 6 / STRAT / NLC / swap replay is exact. The only approximation is the GLACIER score
  source (CPU pass, pool inputs on 12 lists, against the kernel's GPU H1N1 pass): it changes 55 of 222 final lists
  in ranks 2-25 and no truth position (error 0.0000 in MRR). The primary comparison is CPU against CPU, so this error
  cancels in it.

### 3.4 Verdict for the plan

**RIDE (not vetoed)**, with expected bank-np effect 0.000. What it changes in docs/FABLE_PLAN_1208.md: the drop-in
passes its harm filter; its whole case for final 2 remains the one public read (s531ft 0.532, one molecule moved one
place) plus the drug-side gate (W1 10a: +0.07 to +0.09 MRR on drug same-formula sets, NP +0.021, se 0.039). Expected
private effect stays about +0.001 with a sign that bank-np cannot set. Build it with our own checkpoint (fold 0 or
fold 1 timsTOF file, public training code, 0 NIST rows asserted), positive lists only, H1N1 inputs unchanged, rank 1
locked, and keep it out of any stack that carries swap-b unless swap-b's fired lists are re-audited.

## 4. Results, task 2: kernel-vs-replay parity of the swap-dreams arm

Command: `python scripts/w20_dropin_parity.py --only parity`.

### 4.1 The 12 smoke lists (casmi26-0527-swap-dreams v1, commit run)

Replay = `eval_bank_hj.fuse_all` (the harness behind W15's C2 and every bank DreaMS number), W 0.5, K 10, DreaMS
family dg0 + dg1, on the kernel's own input `submission_pre_hj.csv` and the kernel's own GPU scores `hj_scores.json`;
the commit run lifts the library guard, so all 12 real lists are eligible (kernel audit: 12).

| kernel output | lists equal | rank 1 equal | rank-1 changes, replay / kernel audit |
|---|---|---|---|
| `submission_hj_free.csv` | 12 / 12 | 12 / 12 | 4 / 4 |
| `submission_hj_agree.csv` | 12 / 12 | 12 / 12 | 1 / 1 |
| `submission_hj_mlock.csv` (the arm) | 12 / 12 equal our free list or our rank-1-kept list | 12 / 12 | 3 / 3 |

- mlock: the kernel kept rank 1 on `m_005e53` (where the free list moves it from position 3) and moved it on
  `m_02d188`, `m_0318b5`, `m_06e13d`, exactly the kernel's leader-move log. On the other 8 lists the free and the
  kept lists are identical, so they are consistent with the audit's 6 locked lists whatever the lock. The lock
  decision itself (margin over the six e160 scorers, q 0.5 threshold 0.0454) is not recomputed: the smoke output did
  not dump the e160 scorers. It is the same code (`hj_cell._hj_fork_margin`) on the same export that the bank replay
  reads from `bank_e160_state.json`.
- `submission.csv` equals `submission_hj_mlock.csv`; the 388 placeholder lists are untouched.
- Swap (dry run, fired 0): the one ICE- and GLACIER-blind list (`m_06e13d`, negative-only) has 0 same-formula
  challengers to its leader, so arm a cannot fire there; same as the kernel.

### 4.2 bank-np

| stage | lists equal (replay vs kernel) | rank 1 equal |
|---|---|---|
| e160 step 6 | 222 / 222 | 222 / 222 |
| STRAT | 222 / 222 | 222 / 222 |
| NLC | 222 / 222 | 222 / 222 |
| swap arm a (on the kernel's NLC lists) | 222 / 222 (fired `m_347036`, `m_45b49d`, `m_50f894` both) | 222 / 222 |
| W15's offline swap (on the fork lists, no NLC, as the board arm) vs kernel final | 185 / 222 (the other 37 differ only by NLC) | 222 / 222, same 3 fired |

- The DreaMS cell never ran inside a bank-np kernel (scores from the CPU kernel w2-hjbank-np-cpu, fusion replayed
  offline), so no kernel DreaMS list exists on bank-np. Not checkable locally: GPU (board) vs CPU (bank) DreaMS
  scores; no list was scored both ways. The closest analogue is stock GLACIER, scored on GPU in the bank-np kernel and
  on CPU in w15-glbanknp: correlation 0.995, per-list Spearman median 0.994; at the list level that difference
  reorders ranks 2-25 of 55 of 222 lists and moves no truth.

### 4.3 Reading

Every part of the swap-dreams arm that a kernel produced is reproduced by our replay: the DreaMS fusion on the smoke
lists (free and agree exactly, mlock consistent with the logged lock), and the e160 / STRAT / NLC / swap tail on
bank-np (exact). **An implementation difference between kernel and replay is ruled out as the cause of the DreaMS
board drop** (FABLE_PLAN_1208 cause 6), except for two pieces that cannot be checked locally: the GPU-vs-CPU DreaMS
score difference (by the GLACIER analogue, a ranks 2-25 reorder effect, far too small for -0.032) and the smoke lock
threshold's scorer plumbing (same code and export as the bank). Cause 1 (DreaMS weak on NP lists) stands.

## 5. Task 3 (ExtLib true vs false hits): not done

Optional; skipped. The bank-np dump has only counts for the ExtLib cell (`apex_extlib_audit.json`: 19 hits, 18
promoted, 9 tier-2, 2 mass-rejected), no per-hit scores. Getting both distributions needs a faithful
reimplementation of the third-party ExtLib2 cell (static review only, never executed here) plus its two reference
libraries, first shown to reproduce the 19 masked hits, then run unmasked. That is more than the 2 h budget, and
FABLE_PLAN_1208 2.3 puts P(clean separation) at about 0.2 for +0.002 with no free slot. Left for an idle agent.
