# Levers beyond swap + DreaMS (research agent, 2026-12-07 late)

Scope: ideas and offline analysis only. No Kaggle API call, no push, no GPU, no third-party code run.
All numbers marked [new] were computed tonight from files already in the repo or the scratchpad:
bank v1 lists and scores, W2's bank DreaMS scores, W1's stock-GL bank scores, W2's regenerated OOF pool.
Scripts: `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/fable_next/`
(`a1.py` to `a6.py` on the bank, `p1.py` and `p2.py` on the pool). CI = paired bootstrap 90%.
"posNP" = positive-mode documented NP queries of the pool (n 495), the most test-like stratum we own.

## 0. Answer first

- Only ONE lever has a realistic chance of +0.010 on its own: GLACIER-ft as a second outside RRF vote
  (primary 4). On the pool it adds +0.030 [+0.017, +0.043] on posNP ON TOP of DreaMS-only, three times
  the stock-GL control, and it does not depend on the margin lock. P(board >= +0.010 beyond swap + DreaMS)
  about 0.25.
- DreaMS-only is weaker on positive NP than its headline: on posNP it is +0.013 with the z-margin lock,
  +0.006 [-0.008, +0.018] without it [new], and it is not separable from a stock-GL vote there
  (+0.004 [-0.009, +0.016], W2's control log). Its pool gain sits in negative mode and undocumented queries;
  its bank gain sits in weak lists (+0.051) and is +0.026 on non-weak lists only with the lock (free: +0.001) [new].
  Expect the low end of the +0.005 to +0.015 range from DreaMS alone on the board.
- Second lever, cheap: run the unanimous swap-b pass AFTER the RRF cell, not before it. On the bank the built
  order (swap-b, then DreaMS) adds +0.0012 over swap-dreams; the reversed order adds +0.0064 to +0.0097,
  +4 to +6 / -0 [new]. It is the family that transferred (unanimous rank-1 swaps).
- The rest are small free riders or instruments. Levers 1 + 2 + 3 together: expected +0.006 to +0.010 beyond
  swap + DreaMS; P(sum >= +0.010) about 0.35.
- A single public reading cannot judge a list-wide RRF arm: the 124-molecule read of such an arm has an sd of
  about 0.009 to 0.012 around its true effect (section 4d). Pre-registered board kill lines below are set
  with that in mind.

| # | lever | expected board gain beyond swap + DreaMS (range) | P(>= +0.010) | first test | build h | GPU for one board test |
|---|---|---|---|---|---|---|
| 1 | GLACIER-ft second outside vote (primary 4) | +0.006 (-0.004 to +0.015) | 0.25 | bank verdict vs DreaMS-only and vs D + stock GL as soon as W1's glbank files land | 0 (arm built) | about 50 min commit; rerun +10-12 min, no quota |
| 2 | SWAP-LAST: swap-b pass after the RRF cell | +0.003 (-0.002 to +0.008) | 0.07 | done on the bank tonight (pass); board 12-09 vs swap-dreams | 1-2 | about 50 min commit |
| 3 | LIB-TAIL: outside-vote reorder of ranks 2-25 on library lists, rank 1 locked | +0.001 (0 to +0.003) | 0.02 | done on the bank tonight (pass vs control); rides on a final, no slot | 1 | 0 extra (rides) |
| 4 | Third outside family (ICEBERG-PosNeg as an RRF voter, not a drop-in) | +0.002 (-0.003 to +0.006) | 0.05 | static read of the author's log; then W8's NP same-formula CPU job | 4-6 | about 50 min commit; rerun +20 min |
| 5 | NP-JUDGE: bank-np fork run (instrument for the finals, not a gain) | 0 direct; protects the finals choice | - | after the 12-12 reset | 0 (built) | about 3.1 GPU h, once |

Not proposed (checked tonight, negative or closed):
- Outside-unanimity override of the lock (DreaMS top 1 = GLACIER-ft top 1, not the leader, forces the swap):
  pool B3 posNP -0.009 [-0.016, -0.002] on top of primary 4 [new]. KILL before building.
- Higher DreaMS weight: bank vs control W 0.75 +0.005 (n.s.), W 1 +0.002; non-weak lists turn negative at
  W >= 0.75 free [new]. Keep W 0.5.
- Per-group W (weak lists W 1): bank weak lists peak at W 0.5 (+0.051) [new]. No.
- Reference-count priors as a voter: public REFX arm read -0.006 (KAGGLE_INTEL); the fork has the priors.
- CCS / ion mobility: the test has no such column (checked `data/raw/test.parquet`).
- Domain-gated trust in v10 / v9 (apply W4-b only to drug-like lists): the bank evidence is domain-matched,
  but the test is NP; the share of drug-like test lists is unknown and W4-a already read -0.004. Not testable
  offline. No.
- v10 = v9 list-wide consensus swap after the stack: bank +0.035 but +36 / -17, pure scorer trust. No.

## 1. Lever 1: GLACIER-ft as the second outside vote (primary 4)

Mechanism. Add W1's GLACIER-ft (hukumjailer timsTOF fine-tune, fold 0 + fold 1, mean z) as a second RRF
family next to DreaMS: `1/(10+pos) + 0.5/(10+r_dreams) + 0.5/(10+r_glft)`, margin lock q 0.5, lists without a
GLACIER-ft score (negative-only) stay DreaMS-only. Arm built by W2: `casmi26-0527-swap-dreams-glft`.

Why it should transfer.
- It is an outside, fold-honest model (the calibration says outside votes are the family that is not
  flattered by the bank), and it is the ingredient 4 of 6 disclosing teams above 0.535 name (a forward model
  fine-tuned on the timsTOF train spectra, voting with rank 1 open).
- In the fork, GLACIER never votes on rank 1 and never across formulas (e160 step 6: ranks 2-25, same-formula
  groups, weight 0.25). So a list-wide GLACIER vote is NOT redundant with the fork the way it is with pool
  base B3 (which has stock GL as a ranker feature). The fork sits between B1 and B3 for this lever.
- Pool, paired, same lock [new, `p1.py`]:

  | comparison | B3 all | B3 posNP (n 495) | B1 posNP |
  |---|---|---|---|
  | primary 4 minus DreaMS-only | +0.0154 [+0.009, +0.022] | **+0.0299 [+0.017, +0.043]** +29 / -12 | +0.0328 [+0.022, +0.045] |
  | control: (DreaMS + stock GL) minus DreaMS-only | +0.0030 [-0.003, +0.009] | +0.0088 [-0.002, +0.020] | +0.0250 [+0.013, +0.037] |
  | primary 4 minus (DreaMS + stock GL) | +0.0123 [+0.007, +0.018] | +0.0211 [+0.011, +0.033] | +0.0077 [-0.000, +0.016] |
  | negative NP (n 216), undocumented (n 334) | 0 (no GLACIER-ft score), +0.004 | | |

- Lock robustness [new, `p2.py`]: primary 4 on B3 posNP is +0.039 free, +0.043 z-lock, +0.041 with a
  "GLACIER-ft top 1 = leader" lock. DreaMS-only moves from +0.006 (free) to +0.013 (z-lock). The fork's margin
  is the component-scorer kind (W12 2.2: that kind made the lock useless on the pool), so on NP lists the
  DreaMS-only arm may run close to its free value. Primary 4 does not carry that risk.
- Caveats: W1's NP same-formula gate is positive but not significant (pooled +0.021, se 0.039, n 88); the
  pool's GLACIER-ft scored DreaMS's own top 25; the bank will flatter GLACIER-ft (drug +0.07 to +0.09).

Offline tests without a Kaggle session.
- Pool: done tonight (table above). PASS.
- Bank: `scripts/eval_bank_hj.py ... --ext gf0=... --ext gf1=... --ext glst=data/processed/glft/glbank_gl_stock.parquet`
  once W1's `glbank_gl_ft0.parquet` / `glbank_gl_ft.parquet` exist (they need W1's CPU kernel, already in
  flight; nothing new to push).

Pre-registered rule (fixed now, before the GLACIER-ft bank numbers exist).
- Bank is a harm filter for this lever. PASS if all of:
  - primary 4 (mlock q 0.5) minus DreaMS-only (same lock): delta >= -0.002 and CI lower >= -0.008;
  - npq: delta >= -0.005 and CI lower >= -0.012;
  - primary 4 minus the redundant-vote control (DreaMS + stock GL, same W, K, lock): point estimate >= 0.
- KILL if primary 4 minus DreaMS-only has its CI upper bound below 0, or npq delta <= -0.010.
- Board (12-09 slot, A/B against the 12-08 swap-dreams read): the public sd of this difference is about 0.009
  (section 4d). Keep unless the read is <= -0.008 below swap-dreams. A read in [-0.008, 0) does NOT kill:
  the pool evidence (n 495, CI above +0.017) outweighs one 124-molecule sample. A read >= +0.004 makes it the
  base of every later arm.

Cost. Build 0 h. One commit run about 50 GPU min (the cell adds under 2 min); hidden rerun +10 to 12 min.
Dose arm only if the first read is >= +0.004: GLACIER-ft W 1.0 with DreaMS W 0.5 (pool posNP +0.030, same
as 0.5 / 0.5, more rank-1 turnover: no reason to prefer it otherwise).

## 2. Lever 2: SWAP-LAST (unanimous pass after the RRF)

Mechanism. The 12-09 stack arms run swap-b BEFORE the DreaMS cell. DreaMS then re-leads most of the lists
swap-b fixed anyway (13 of 22), so the cap of 10 is spent on lists the RRF would have repaired. Reverse the
order: swap arm a, then the RRF cell (DreaMS, or primary 4), then arm b at 6-of-6 with cap 10 as the LAST
list-changing cell. The gate then works on the post-RRF leader: it spends its cap on lists the RRF left
wrong, and it can veto an RRF leader that all six fork scorers reject.

Bank [new, `a4.py`, `a5.py`], against swap_a15 + DreaMS (W 0.5, mlock q 0.5):

| order | fires | delta | rank 1 | npq |
|---|---|---|---|---|
| built order: a + b6 (cap 10), then DreaMS | 22 | +0.0012 [-0.0046, +0.0071] | +3 / -2 | +0.003 |
| SWAP-LAST: a, DreaMS, then b6 (cap 10) | 10 | +0.0064 [+0.0010, +0.0134] | +4 / -0 | +0.016 [0, +0.034] |
| a, DreaMS, then a + b6 again (cap 15 / 10) | 12 | +0.0097 [+0.0031, +0.0175] | +6 / -0 | +0.030 [+0.008, +0.054] |
| a, DreaMS, then b6 cap 25 | 25 | +0.0067 [-0.0010, +0.0152] | +8 / -3 | +0.013 |

All 10 fires are in the "v10 and v9 both disagree with the leader" stratum; 1 fire reverts a DreaMS change,
2 re-swap a DreaMS leader, 7 are lists DreaMS did not touch. Cap 10 is the right dose: losses start at cap 15.

Why it should transfer. Same gate as arm a / arm b (unanimity of all six scorers, ICEBERG and GLACIER
included, which are the strong ones on NP). Calibration: unanimous swaps read the same on bank and board.
The 12-08 swap-b slot is the direct prior: if arm b at 6-of-6 does not lose on the board, this is its better
placement.

Control. The built order is the control (same gate, same cap, same fires budget): +0.0012. The lever is the
difference of the two orders, not the gate itself.

Pre-registered rule.
- Offline (done): PASS = post-RRF order minus built order >= +0.003 on the bank with 0 rank-1 losses and
  fires <= cap. Result +0.005 to +0.008, 0 losses: PASS.
- Re-run the same script on the primary-4 lists when W1's files land: KILL if the post pass then loses any
  rank-1 truth in npq or its delta drops below 0.
- Board gate 1 (free, already scheduled): the 12-08 swap-b read. KILL the lever if swap-b reads <= swap - 0.004.
- Board gate 2: 12-09 slot `swap-dreams-swapb-last` vs 12-08 swap-dreams. Each fire is one molecule
  (+-0.004 public), about 3 public fires: keep unless <= -0.004.

Cost. 1-2 h: a builder option in `make_hjrrf.base_notebook()` that places the arm-b cell after the HJ cell
(arm a stays first, so `_C2_E160_STATE` and the mlock quantile are unchanged), proof cell last, the existing
8.80 h / 8.90 h swap guards kept. One commit run, about 50 GPU min. Replaces `swapb-dreams` in the 12-09 plan;
do not spend a slot on both orders.

## 3. Levers 3 to 5

### Lever 3. LIB-TAIL (free rider)

- Mechanism: the RRF cell skips every list with library_max >= 0.825. Rank 1 is right to stay locked there,
  but ranks 2-25 can be reordered by the outside votes at no risk to a true library hit.
- Bank [new, `a1.py`]: 53 library lists, the truth sits at ranks 2-25 on 14 of them. DreaMS W 0.5, rank 1
  locked: library lists +0.017 [+0.006, +0.029], all molecules +0.0022 [+0.0007, +0.0040]; the stock-GL
  control gives +0.0008 [-0.0006, +0.0024]. Rank 1 free on these lists is NOT safe (+4 / -2 at W 0.5,
  +4 / -7 at W 2), and the commit smoke lists (12 true library hits) showed DreaMS free changing 9 of 12
  leaders. Rank 1 stays locked.
- Side fact: bank library lists with library_max in [0.825, 0.90) behave like normal lists (26 lists, truth
  in the list on 21, at rank 1 on 9); above 0.90 the truth is absent on 23 of 27. No action: we have no
  true-hit lists offline to price an unlock.
- Transfer: on the board only false library hits with the truth at ranks 2-25 gain; perhaps 1 to 3 public
  molecules moving about one rank. +0.001, never negative for a correct rank 1.
- Rule: PASS = bank delta >= control and CI lower >= 0 on library lists (met). KILL if the same replay with
  primary 4's two families is below the DreaMS-only version by more than 0.002.
- Cost: 1 h (a flag `HJ_LIB_TAIL` that sends library lists through the fusion with policy lock). No slot of
  its own: add it to the 12-10 stack arm; attribution loss is acceptable at this size.

### Lever 4. A third outside family (only if a usable one exists)

- Mechanism: ICE-FT was killed as an e160 DROP-IN (rank-1 lock, ranks 2-25, same-formula cap). That cap does
  not bind an RRF voter. A fine-tuned ICEBERG scoring the full top 25 as a third family would be a new vote.
- Candidates today: odyssey189 dens20 (eligible, but its author measures it slightly below stock on [M+H]+
  timsTOF: no); hjyact (no training code: ineligible); `hukumjailer/casmi26-iceberg-posneg-fold0`
  (fold-honest trainer in the notebook; output unknown since 14:50 UTC).
- Gate 0 (static, main reads the author's log through the API, no code run): proceed only if the log shows
  held-out positive-NP MRR above its own epoch-0 (stock) line by >= 0.02.
- Gate 1 (CPU, W8's `np-*` same-formula job is reusable): ICEBERG-PosNeg vs stock ICEBERG on the honest NP
  [M+H]+ subset. PASS = MRR delta >= +0.03 and better / worse >= 1.5. The stock model is the control.
- Gate 2: bank RRF replay vs primary 4 with stock ICEBERG (from `bank_e160_state.json`) as the redundant
  third vote. PASS = diff >= 0 point, npq CI lower >= -0.010.
- Expected +0.002; P(>= +0.010) 0.05. Build 4-6 h (scorer cell on the fork's ice_runner with a staged
  checkpoint, as `patch_ice` already does). ICEBERG costs about 20 min of the rerun for 400 x 25.
  Do not start before lever 1 has a board read.

### Lever 5. NP-JUDGE: one bank-np fork run after the reset (instrument)

- What: `casmi26-0527-bank-np` (built) = the fork on the 250 np-examples with their train spectra masked.
  About 3.1 GPU h, then W2's CPU scoring for DreaMS and W1's for GLACIER-ft.
- Why: it is the only way to see the FORK's own lists on real NP timsTOF chemistry: the lock behaviour of
  the e160 margin on NP lists, the stage where NP truths are lost, and a paired NP read of DreaMS-only vs
  primary 4 vs swap-last with n 250 (twice the public board).
- Bias, stated in advance: jnliang's scorers may have trained on the np-examples, so the fork's rank 1 is
  inflated there. For an outside vote that makes the test conservative: a PASS is strong, a FAIL is not a
  kill. DreaMS-GINE excluded the 250 panel keys; for GLACIER-ft only the fold-honest subset counts.
- Use: finals selection only (section 4d). Run it on 12-12 right after the reset; skip it if the finals are
  already separated by >= 0.012 on the board.

## 4. Views

### (a) DreaMS settings risk

- W: keep 0.5. Bank vs the stock-GL control (swap base) [new, `a2.py`]: W 0.25 +0.006 (n.s.), W 0.5 +0.015
  [+0.005, +0.025], W 0.75 +0.005 (n.s.), W 1 +0.002. Non-weak lists (n 79) lose against the control at
  W >= 0.75. K 10 is the best K vs the control (K 5 +0.004, K 20 +0.012).
- q: keep 0.5. q 0.25 (lock 75%) keeps 0 losses but two thirds of the gain; q 0.75 brings losses back
  (+24 / -6).
- The real risk is not W or q but whether the fork's margin separates right from wrong leaders on NP lists.
  On the bank it does (locked half: top 1 0.76 to 0.93). On the pool a component-scorer margin did not, and
  DreaMS-only free on posNP is +0.006 [-0.008, +0.018]. Mitigation = lever 1 (primary 4 is lock-insensitive),
  not retuning.
- Also lock where v10 and v9 both agree with the fork: yes for the conservative final, as a UNION with the
  quantile lock. Bank: 124 lists are in both locks, 50 only in the margin lock (fork top 1 0.36), 37 only in
  the v10 / v9 lock (fork top 1 0.92). Union lock (211 of 347): +0.0407, +22 / -0, npq vs control +0.023
  [+0.005, +0.044]; margin lock alone: +0.0395, +22 / -1, npq vs control +0.018 [-0.003, +0.041]. The gain is
  inside noise, but the union removes the only rank-1 loss and can only block changes. Do not replace the
  quantile lock by the v10 / v9 lock alone: v10 / v9 are about 0.1 top-1 weaker on NP, and the quantile lock
  is the one that self-normalises.
- A no-loss variant exists for a hedge final: W 0.25 with the same lock, bank +0.026, +15 / -0.

### (b) gine-full-hj (2.6 GPU h) before the 12-12 reset

No. It is not a gain lever (the rule is "ours replaces the folds if it ties"), and the medal does not depend
on it: the final scores come from runs already made, and the host accepts public weights with public
training code. The remaining pre-reset GPU (about 5 h) buys five to six board commits; levers 1 and 2 need
two of them. After the reset, run the owned chain only if GPU is idle, as documentation; do not swap weights
into a final after 12-12, because a weight change needs its own board read and the read is too noisy to
validate it (section 4d). Cheap insurance instead: keep a private dataset copy of the two DreaMS-GINE and two
GLACIER-ft outputs so a deleted kernel cannot break a rerun.

### (c) Other outside fold-honest spectrum models

- Web search (two queries, public web only) returned no Kaggle pages, only GitHub READMEs of participants.
  One lead: a README (github.com/shiferaxa/casmi26) says a public pipeline by `prvsiyan` and `haideptry`
  ships a spectrum-to-fingerprint transformer and a boosted ranker as Kaggle datasets under Apache 2.0. No
  scores, no fold statement; likely the same lineage as the fork's scorers. Main can check it by API read.
- From our own harvest (docs/HARVEST_1207.md, W1, W8): the only second outside vote that is eligible,
  fold-honest and has NP evidence is GLACIER-ft (lever 1). Forward-MS2 loses (-0.06 to -0.09 alone).
  GLACIER-PosNeg is flat on NP and near chance on NP negative. ICEBERG fine-tunes: see lever 4.
  develuse UltraMS head and sid0sid assets have no training code. No new family appeared.

### (d) Picking the two finals for the private 276

Facts that drive it [new, `p2.py`, pool NP queries resampled as 124 public + 276 private of one run]:
- One hidden run feeds both boards; caps and the quantile lock are computed on all 400 lists, so an arm's
  behaviour is identical on both parts. Only sampling differs.
- A list-wide RRF arm changes about 30% of the lists that hold the truth. Its public read has sd 0.012 on a
  pool-like set, about 0.009 on the board (about 40% of the lists hold no truth); the private read has sd
  0.007. A true +0.013 arm reads <= 0 on the public board in about 10 to 20% of cases; P4's true +0.021 over
  DreaMS reads <= 0 in 3%.
- Public and private reads of the same arm are negatively correlated given the total (-0.35): an arm that
  looks lucky on the public 124 has, on average, less left on the private 276.

Rules.
1. Do not pick finals by public rank among arms within 0.008 of each other. Rank them by pooled evidence:
   pool posNP delta (weight 2), bank harm filter (pass / fail), board read (weight 1), bank-np if run.
2. An arm enters a final only if it passed its pre-registered offline rule and its board read is above its
   kill line. A unanimous-swap arm may be judged on the board alone (each fire is one molecule).
3. Final 1 (maximum expected value): swap (arm a) + fix bundle (if its read is >= swap - 0.002) + RRF with
   DreaMS and GLACIER-ft (if lever 1 passes; else DreaMS-only), W 0.5, quantile lock q 0.5 + swap-b last
   + LIB-TAIL.
4. Final 2 (same mechanisms, low dose; not a no-RRF fallback): the same stack with the union lock
   (quantile | v10 and v9 agree) and W 0.25 per family, swap-b last at cap 10. On the bank this dose keeps
   about 60% of the gain with 0 rank-1 losses. Reason: gold needs the outside votes to work on the private
   part; a final without them cannot reach it, and a final with a lower dose protects against the one
   failure that is plausible (a weak lock on NP lists), not against a failure that would sink both.
5. If every RRF arm reads <= -0.008 on the board (two arms, two days), the outside-vote family is off:
   Final 1 = swap + fix + swap-b (pre-order), Final 2 = swap + fix. This is the silver hold.
6. Repeat each final candidate once on 12-13 (rerun determinism), freeze datasets, select by 12-14 22:00 UTC.

## 5. Suggested slots

- 12-08 (fixed): swap, swap + fix, swap-b, swap-dreams, nlc + swap.
- 12-09: (1) swap-dreams-glft (lever 1, if the bank harm filter passes); (2) swap-dreams-swapb-last
  (lever 2, if swap-b read > swap - 0.004); (3) the best 12-08 base + fix. Held: stack of what read positive.
- 12-10: full stack with LIB-TAIL; low-dose twin (Final 2 candidate).
- 12-12: bank-np run after the reset; 12-13 repeats; 12-14 selection.

## 6. Not verified

- GLACIER-ft on the FORK's lists: no bank scores yet (W1's files). Every lever-1 number is from the pool,
  whose candidates are DreaMS's own top 40 and whose bases are proxies.
- SWAP-LAST and LIB-TAIL were replayed with DreaMS-only; with primary 4 the overlap may differ.
- The public-read sd uses pool NP queries as a stand-in for board lists; the 0.6 scaling for lists without
  the truth is an estimate.
- Whether jnliang's scorers trained on the np-examples (decides how conservative bank-np is).
- Web search could not reach Kaggle pages; (c) rests on our own harvest of 12-07.
