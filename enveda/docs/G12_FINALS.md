# G12: which two finals (independent adjudication, 2026-12-08 21:00 UTC)

Agent G12. Analysis only: no submission, no push of a kernel, no Kaggle call. Read: SUBMISSIONS, G8, G9, G10, G4, G1,
W15, W18, BANK_RESULTS_1207, FABLE_PLAN_1208, PORTFOLIO, PROGRESS (tail), logs/g8, logs/g9. Recomputed here from the
bank directories on disk: the arm-a domain table (section 2.2). Two small models (sections 3.2, 3.3, 4.2) are
judgment models; their inputs are listed so they can be rerun. Scratch scripts (not in the repo):
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/g12/arm_a.py`, `sim.py`, `rank.py`.

Tags: [F] number from a file, [R] recomputed here, [J] my judgment.

## 0. Answer first

**Finals pair: F2 + NOSWAP.**
- Final A = F2 = `casmi26-0527-swap-fix-nlc-src0` (swap + fix + NLC).
- Final B = NOSWAP = `casmi26-0527-fix-nlc-noswap-src0` (fix + NLC, swap inert).
- F1 (swap + fix + swap-b) becomes the fallback, not a final. REF is the reference read only. VOTE gets a slot only
  if G10's probe reads a MassSpecGym-train share of 0.65 or more (expected: it will not).

Why, in four lines:
1. The medal is decided by being strictly above the block of identical outputs, not by 0.001 of MRR. A final that
   contains the swap is tied to the pack's fate; two such finals are one bet on the swap.
2. P(the swap is net negative on private) is about **0.38** (range 0.30 to 0.47) [J, section 3]. In that world a
   swap final cannot reach silver whatever its rider does; NOSWAP can.
3. Replacing F1 by NOSWAP pays when that probability is above about **0.25** (range 0.18 to 0.31) [J, section 3.3].
   It costs about 0.02 of P(silver) if I am wrong at 0.20 and gains about 0.07 at 0.38, 0.11 at 0.47.
4. F1's own rider (swap-b) is the weakest sign we hold: board 0.000, honest bank +1 / -3 [F].

| pair | P(silver or better) | P(any medal) | P(gold) |
|---|---|---|---|
| F2 + F1 (plan of 12-08 morning) | about 0.30 | about 0.47 | under 0.02 |
| **F2 + NOSWAP** | about **0.37** | about **0.53** | under 0.02 |

The levels rest on the rank model of section 3.3 [J]; the difference between the rows is the robust part.

Rulings:
1. **Bank bias.** G8's bank is biased AGAINST every lever that moves rank 1, and it also inflates magnitudes. Per
   non-library list its leader is right 0.80 of the time against about 0.37 on the test (2.2 times), and a truth sits
   below rank 1 in 0.20 against about 0.12 (1.6 times) [F + J, section 2.1]. So absolute deltas are about twice the
   test's and the loss side is over-weighted by about 1.3 times before any "memorised leader" effect. In the swap's
   own domain the bias is worse: 12 of 16 leaders right [R]. The honest -0.0114 for the swap translates to about
   **-0.001 on private (range -0.005 to +0.0035)**. Swap-b: the same bias against, partly offset by a bias for it
   (stock ICE / GL know 88% of the bank); net sign unknown, P(> 0) about 0.33. NLC: rank 1 locked, so no sign bias,
   magnitude about halved: about +0.0005. Open vote: biased FOR (ICE / GL memory) more than against; its honest
   +0.0142 is +0.0183 on trained structures and -0.0152 off them [F].
2. **P(swap net harmful on private) about 0.38; exactly neutral 0.22; positive 0.40.** NOSWAP instead of F1: about
   +0.07 P(silver), +0.07 P(medal).
3. **The vote** is worth a slot only at share s >= 0.65 (P1 public about 0.43 or lower, confirmed by P2), on both
   finals only at s >= 0.80 with its own arm reading at least +0.004 over F2. Break-even is s 0.45; between 0.45 and
   0.65 it is a coin that can sink the final it rides on. My prior: P(s >= 0.65) about 0.07.
4. **Submissions** (section 5): 12-09 in this order: F2, REF, NOSWAP, P1, F1. Nothing else unless the probe opens the
   vote. Select both finals BY HAND on 12-14: NOSWAP will read about 0.004 under F2 on public and Kaggle's default
   pick would drop it.

## 1. The evidence, judged

| source | what it is | what I take from it |
|---|---|---|
| Board, 16 reads (SUBMISSIONS.md) [F] | about 124 public molecules; one rank-1 change = 0.004 (rank 2 to 1) | Only one read in the swap / vote family is larger than one molecule (DreaMS -0.022). The swap's +0.004 is ONE net public molecule; fix 0.000; swap-b 0.000 |
| Bank v1 (BANK_RESULTS_1207) [F] | 400 out-of-train drug-like molecules; honest for every fork scorer and for ICE / GL | Arm a: 12 fires, +2 / -0. But its ICE-blind leaders are right only 14% of the time (3 of 21), so it can hardly show a loss. Wrong-signed on W4-a and DreaMS (G9 section 4) |
| bank-np (W15) [F] | 222 np-examples, leaky for the four jnliang scorers, for upstream stages and for ICE / GL | Harm filter for outside models only |
| Honest bank cv178 (G8) [F] | same lists, four jnliang scorers swapped for Stage-1 CV checkpoints | Honest at one layer only. Parity is sound (CPU-final reproduces the leaky numbers, G8 5.1). Its arm reads are real on these molecules; the question is transfer (section 2) |
| G9 provenance [F] | stock ICE / GL are MassSpecGym-trained; 197 of 222 bank truths are in its train fold | The vote's bank gain is on trained structures: in-list top 1 0.52 trained vs 0.21 off-train, p 0.014 |
| G10 probe (not read yet) | counts correct public non-library leaders that are MassSpecGym-train structures | Decides the vote, nothing else |

Points where I differ from the summaries I was given:
- "The board read the swap as +0.004" is weaker than it sounds: it is a net of +1 on about 6 to 12 public lists in
  the swap's domain, and the public and private molecules are different. It is one observation, already counted in
  section 3. It will be seen AGAIN as F2 minus NOSWAP on 12-09 (same molecule): that is not new evidence.
- "The honest bank reads the swap at -0.0114, CI below 0" is true on the bank and mostly not transferable: all four
  losses are right leaders in a domain where the bank has 12 right leaders and only 4 truths to promote [R].
- FABLE_PLAN_1208 rejected a no-swap final ("pays in about 15% of worlds"). That was before G8. With the honest
  rescoring the swap's false-fire rate on right leaders doubled (2 of 12 leaky, 4 of 12 honest [R]); the deployed
  checkpoints are in the honest condition on the test. I put the world at 0.38, not 0.15.

## 2. Ruling 1: the honest bank's bias for rank-1 levers

### 2.1 Exposure per non-library list (direction and size)

| per non-library list | bank-np / cv178 | hidden test | ratio |
|---|---|---|---|
| leader is the truth | 159 of 199 = 0.80 (G10 2.3: 142 + 17) [F] | about 0.31 N of about 0.84 N lists = 0.37 (G10 4.2, G1 section 3) [F + J] | 2.2 |
| truth listed below rank 1 | 39 of 199 = 0.20 (G10 2.3) [F] | about 0.10 N of 0.84 N = 0.12 (G10 4.1) [F + J] | 1.6 |
| truth not listed | 1 of 199 | about 0.5 | - |
| right leaders per promotable truth | 4.1 | about 3.1 | 1.3 |

- A rank-1 mover loses only on a right leader and gains only on a listed truth below rank 1. The bank therefore
  shows about twice the test's absolute effect, with the loss side over-weighted by about 1.3 times.
- Second channel, not measurable: on the bank many leaders are right because upstream stages memorised the
  np-examples (pre-e160 rank 1 is right on 131 of 178 [F, G8 5.3] while the honest scorers alone get 0.16 to 0.17
  in-list [F, G8 5.2]). Honest scorers disagree with a memorised leader more often than with a leader that earned
  rank 1 from the spectrum. I put this at 1.0 to 2.0 times more false fires on the bank [J].
- Third channel, opposite sign, for levers that read stock ICE / GL: those models know 88% of the bank's truths, so
  the bank flatters them.

### 2.2 The swap's own domain (recomputed, `arm_a.py`) [R]

Arm a acts on ICE-blind, non-library lists and promotes a same-formula candidate that all four jnliang scorers put
above the leader (`eval_arbiter_bank.sanpier_arm`).

| | bank-np, honest scorers | bank-np, leaky scorers | bank v1 (BANK_RESULTS_1207) |
|---|---|---|---|
| ICE-blind lists / in the domain (non-library) | 19 / 16 | 19 / 16 | 21 / - |
| truth at rank 1 / below rank 1 / missing | 12 / 4 / 0 | 12 / 4 / 0 | 3 / 10 / 8 |
| fires | 5 | 3 | 12 |
| fires on a right leader (losses) | 4 of 12 | 2 of 12 | 0 of 3 |
| fires that promote the truth (gains) | 0 of 4 | 0 of 4 | 2 of 10 |

- On the np bank the domain has almost nothing to win (4 lists) and a lot to lose (12). On bank v1 it is the
  reverse. The test's leader-right rate in this domain is unknown; G1 assumes negative-only MRR 0.35 to 0.55.
- So the honest -0.0114 (+0 / -4) is the product of two bank-specific numbers: 75% right leaders (test: 25 to 50%
  [J]) and a 33% false-fire rate on them (test: 15 to 30% [J]). Scaled, the loss side is 2 to 4 times smaller on the
  test, and the gain side is not zero as on the bank.
- Translation: about **-0.001 on private, range -0.005 to +0.0035** (section 3.2), against the honest -0.0114 and
  the board's +0.004.

### 2.3 What the bias means for each reading

| lever | honest cv178 [F] | board [F] | bias | my private read [J] |
|---|---|---|---|---|
| sanpier swap (arm a) | -0.0114 [-0.0202, -0.0030], +0 / -4 | +0.004 (net +1 molecule) | against, 2 to 4 times on the loss side | about -0.001; P(< 0) 0.38, P(= 0) 0.22, P(> 0) 0.40 |
| swap-b (arm b, cap 10) | -0.0042 [-0.0140, +0.0056], +1 / -3 | 0.000 | against (right leaders 2.2 times) and for (ICE / GL must agree and know the truths) | about 0.000; P(> 0) 0.33, P(< 0) 0.37 |
| b15 | -0.0112, +1 / -5 | not read | same as swap-b | negative lean; out |
| NLC | +0.0014 [+0.0000, +0.0042], +0 / -0; one molecule up, none down, 35 lists changed [R] | not read on our base; public +0.003 on the 0.524 code | no sign bias (rank 1 locked, reads no jnliang scorer: leaky = honest); magnitude about 2 times | about +0.0005; P(> 0) 0.48, P(< 0) 0.32, P(= 0) 0.20 |
| open vote (A1) | +0.0142 [-0.0026, +0.0308], +7 / -2; trained +0.0183 (+6 / -1, n 156), off-train -0.0152 (+1 / -1, n 22) (G10 section 5) | not read; public a1b2 (ICE / GL open on rank 1) 0.000 on two accounts (FRONTIER_1208D) | for: ICE / GL memory on 88% of the bank | depends on s only (section 4) |

## 3. Ruling 2: the swap on private, and what NOSWAP is worth

### 3.1 The structure of the rank problem

- The pack: about 900 teams with the same output [F, PROGRESS 18:12: tie = ranks 186-1086]. Silver ends at rank 357,
  bronze at 714. Ties are ordered by submission time and ours are late, so "equal to the pack" is the back of the
  block: no medal. Only "strictly above the block" pays (FABLE_PLAN_1208 0b; I agree).
- Under the 0.531 pack sits a second block: the plain 0.527 fork, 230 teams at 09:26 [F, FRONTIER_1208E], plus every
  pack team whose second selected submission is the fork. Kaggle picks the two best public scores by default, and
  130 of the swap wave came from 0.527 [F], so a large part of the pack already holds a no-swap final without
  knowing it. I assume 20 to 50% [J, not verified].
- If the swap is net negative on private, the order is: better teams, then the fork block (several hundred), then
  the swap block. A swap final with a winning rider lands between the two blocks, at rank about 600 to 1,000: bronze
  at best. A no-swap final with a winning rider lands above both.
- If the swap is neutral or positive, the swap block is the one to beat, and NOSWAP is a wasted slot.
- Max-of-two: with F2 + NOSWAP the same rider (NLC, plus the shared fix / src0 term) is tested against whichever
  block is on top. With F2 + F1 we hold two riders but only against the swap block.

### 3.2 P(swap net negative on private) [J, model in `sim.py`]

Model, per list of the swap's domain: P(loss) = rho x f_false, P(gain) = beta x f_true.
- Domain size: 5 to 10% of test lists (bank v1 21 of 400, bank-np 16 of 222 [R]); public 124, private 276.
- rho (leader right): uniform 0.15 to 0.60 (bank v1 0.14, bank-np 0.75).
- beta (truth listed below rank 1): uniform 0.10 to 0.35.
- f_false: Beta(3, 8), mean 0.27 (bank-np 4 of 12 at half weight for the memorised-leader channel, bank v1 0 of 3).
- f_true: Beta(3, 13), mean 0.19 (0 of 4 and 2 of 10).
- Conditioned on the board: public gains minus losses = +1.

| variant | P(net < 0) | P(net = 0) | P(net > 0) | E private delta |
|---|---|---|---|---|
| before the board read | 0.60 | 0.22 | 0.19 | -0.0023 |
| **central, given public net +1** | 0.47 | 0.25 | 0.28 | -0.0010 |
| bank-np taken literally (rho 0.5-0.8) | 0.78 | 0.11 | 0.11 | -0.0047 |
| bank v1 taken literally (rho 0.1-0.2) | 0.09 | 0.17 | 0.74 | +0.0035 |
| no bias discount on f_false | 0.52 | 0.23 | 0.25 | -0.0014 |
| heavy discount on f_false | 0.38 | 0.28 | 0.34 | -0.0003 |
| rho 0.10-0.40 | 0.37 | 0.29 | 0.34 | -0.0002 |

- The board read has a likelihood of 0.28 under "bank v1 literal", 0.12 under central and 0.04 under "bank-np
  literal". With prior weights 0.25 / 0.55 / 0.20 the mixture gives **P(net < 0) 0.30, P(= 0) 0.20, P(> 0) 0.50**.
- My number, between the mixture and the central model: **0.38 negative (0.30 to 0.47), 0.22 neutral, 0.40
  positive.** The public +1 moves the estimate less
  than intuition says, because it is one molecule from 6 to 12 lists.
- Knowing whether the public +1 was "+1 / -0" or "+2 / -1" would move P(net < 0) only from 0.46 to 0.54 in the
  central model, and a probe of rho would move it between 0.37 and 0.58. Neither crosses the 0.25 break-even, so
  **no swap probe is worth a slot.**

### 3.3 Expected rank effect of NOSWAP in place of F1 [J, `rank.py`]

Inputs:
- w = P(swap net negative on private);
- P(NLC + fix + src0 > 0 on private) = 0.48 (NLC 0.48 / 0.32 / 0.20 from 2.3; the fix read 0.000 and src0 is
  expected at 0.000 to -0.002, W18 section 5);
- P(swap-b saves F1 when NLC does not) = 0.28;
- outcome classes: strictly above the top block: P(silver) 0.75, P(medal) 0.97; between the blocks: 0.05 and 0.35;
  behind: 0.00 and 0.02.

| w | F2 + F1: silver / medal | F2 + NOSWAP: silver / medal | difference |
|---|---|---|---|
| 0.10 | 0.43 / 0.58 | 0.36 / 0.49 | -0.06 / -0.09 |
| 0.20 | 0.38 / 0.54 | 0.37 / 0.51 | -0.02 / -0.03 |
| 0.25 | 0.36 / 0.52 | 0.37 / 0.51 | +0.01 / 0.00 |
| 0.30 | 0.34 / 0.50 | 0.37 / 0.52 | +0.03 / +0.02 |
| **0.38** | **0.30 / 0.47** | **0.37 / 0.53** | **+0.07 / +0.07** |
| 0.47 | 0.26 / 0.43 | 0.37 / 0.55 | +0.11 / +0.11 |

- Break-even w: 0.24 central; 0.18 to 0.31 when the rider odds move (NLC 0.40 to 0.55, swap-b rescue 0.20 to 0.40).
- F2 + NOSWAP is nearly flat in w (0.36 to 0.37): it is the pair whose medal odds do not depend on the swap. That is
  the property we want with a 0.38 / 0.22 / 0.40 split.
- In the swap-negative world F2 + NOSWAP dominates F2 + F1 outcome by outcome (NOSWAP is never below a swap final
  that shares its riders).
- Not worth it: NOSWAP + F1 (drops NLC on the swap side for the weaker rider), F1 + REF, any pair with b15.

## 4. Ruling 3: the open vote and the probe

### 4.1 What the probe can and cannot say

- The vote reads only stock ICE / GL. Its bank value is +0.0183 per molecule on MassSpecGym-train truths and -0.0152
  off them (G10 section 5 [F]; the off-train rate is +1 / -1 on 22 molecules, so it is nearly unmeasured).
- G10's probe gives s, the MassSpecGym-train share of correct public non-library leaders. P1 alone: +-0.10; with P2:
  +-0.02, plus 0.05 to 0.08 of public-to-private sampling (G10 4.2, 4.3).
- Prior [J]: class 2 and 3 truths cannot be MassSpecGym structures (G9 1.5), and the non-library correct leaders are
  mostly class 2. Expect s 0.05 to 0.25. P(s >= 0.45) about 0.15, P(s >= 0.65) about 0.07.

### 4.2 Value by share [J, `rank.py`]

Private, 276 molecules. Per-molecule rates from the honest bank, cut to the test's exposure (0.45: listed non-library
truths per molecule, test vs bank) and pool (0.7 on gains, G10's 0.4 to 1.0). Off-train rates are judgment: gain
1.5%, loss 3.0% per bank molecule, between the measured +1 / -1 and DreaMS's 1 to 2.

| s | rank-1 gains / losses expected | P(vote > 0) | P(vote < 0) | P(net >= +4, gold-sized) | E private delta |
|---|---|---|---|---|---|
| 0.00 | 1.9 / 3.7 | 0.15 | 0.72 | 0.01 | -0.0034 |
| 0.20 | 2.2 / 3.1 | 0.26 | 0.58 | 0.02 | -0.0018 |
| 0.30 | 2.3 / 2.9 | 0.32 | 0.50 | 0.04 | -0.0010 |
| 0.45 | 2.5 / 2.4 | 0.43 | 0.39 | 0.06 | +0.0002 |
| 0.55 | 2.7 / 2.1 | 0.51 | 0.31 | 0.09 | +0.0010 |
| 0.65 | 2.8 / 1.8 | 0.59 | 0.24 | 0.12 | +0.0018 |
| 0.80 | 3.1 / 1.4 | 0.71 | 0.14 | 0.18 | +0.0030 |
| 0.89 (bank-np) | 3.2 / 1.1 | 0.78 | 0.10 | 0.23 | +0.0037 |

### 4.3 Decision rules

The vote rides on a final that already carries NLC (P(> 0) 0.48). Adding it pays only when P(vote > 0) is clearly
above that, because a losing vote sinks the final.

| measured s | P1 public (reference 0.531; G10 4.2, 4.4) | decision |
|---|---|---|
| under 0.45 | about 0.46 or higher | Vote dead. No arm, no slot. Pair F2 + NOSWAP |
| 0.45 to 0.65 | about 0.43 to 0.46 | No slot. P(vote > 0) 0.43 to 0.59 with P(< 0) 0.24 to 0.39: the gain in P(above the block) is under 0.05 for an unread arm. Pair F2 + NOSWAP |
| 0.65 to 0.80 | about 0.40 to 0.43 | One slot, on the swap side (the more likely world): A1 = swap + fix + NLC + V replaces F2 if A1's own public read is not under F2 - 0.004. Pair A1 + NOSWAP. P(above the top block) 0.48 -> about 0.55; P(gold) about 0.03 |
| 0.80 or more | about 0.40 or lower | Both sides, if A1 reads F2 + 0.004 or more (at this share it should gain 1 to 2 public molecules): pair A1 + (NOSWAP + V). Else as the row above. P(gold) about 0.05 to 0.10: the only path to gold we hold |

- P1 alone decides only outside 0.39 to 0.47. Inside that band submit P2 on 12-10 before any vote arm.
- A1 must be read on the board before it can be a final. It needs a GPU fast commit (0.0125 h each at the 15:20
  rate [F]; 0.65 h left).
- G9's pre-registered KILL stays valid as a bank verdict. A share of 0.65 or more is new evidence of the kind G9
  1.5 said was missing, so reopening on it is not a breach; reopening on anything less would be.

## 5. Ruling 4: pairs, fallbacks, submissions

### 5.1 Pairs

| situation | final A | final B |
|---|---|---|
| **base case** (probe s < 0.65, or no probe read in time) | F2 `swap-fix-nlc-src0` | NOSWAP `fix-nlc-noswap-src0` |
| probe s 0.65 to 0.80, A1 not vetoed | A1 (F2 + V) | NOSWAP |
| probe s >= 0.80 and A1 >= F2 + 0.004 | A1 | NOSWAP + V |
| NOSWAP fails (rerun ERROR, or public under 0.519) and cannot be fixed by 12-12 | F2 | F1 `swap-fix-b-src0` |
| NLC vetoed (F2 public <= REF - 0.004) | F1 | NOSWAP without NLC if built and read; else NOSWAP |
| src0 breaks (REF public <= 0.523) | diagnose first; the pair logic is unchanged | - |

Veto rules (public reads are vetoes, never rankings; FABLE_PLAN_1208 section 4):
- **NOSWAP is expected at 0.525 to 0.530, about 0.004 under F2.** That gap is the swap's one public molecule and is
  already in the 0.38. It is not a reason to drop NOSWAP. Only a read under 0.519 (two molecules under the fork) is.
- F2 minus NOSWAP on public should be +0.003 to +0.005. Anything else means src0 or the fix changed the swap's
  fires: check the lists.
- Do not move to F2 + F1 because F1 reads 0.535 on public: one public molecule on a rank-1 mover is worth about
  10 to 15% of posterior weight.

### 5.2 Submissions still needed, in order

Every final must be a scored submission. Reruns take 5.1 to 6.3 h (G4) and scores took 7 to 13 h on 12-07. Tie
order matters only between equal private scores; our candidates differ from the pack by construction, so the order
below is by how much each read unblocks, with the two finals first.

| day | slot | submission | why |
|---|---|---|---|
| 12-09 | 1 | F2 `casmi26-0527-swap-fix-nlc-src0` v1 | final A; earliest timestamp of the two |
| 12-09 | 2 | REF `casmi26-0527-swap-fix-src0-fast` v1 | src0 cost; reference for NLC's veto and for P1 |
| 12-09 | 3 | NOSWAP `casmi26-0527-fix-nlc-noswap-src0` | final B. If its fast commit is not COMPLETE and validated at 00:02, F1 takes slot 3 and NOSWAP takes slot 5 |
| 12-09 | 4 | P1 `casmi26-0527-swap-fix-src0-probe-msgtrain` | decides the vote; never a final |
| 12-09 | 5 | F1 `casmi26-0527-swap-fix-b-src0` v1 | fallback only; must be scored to stay selectable |
| 12-10 | 1 | P2 `...-probe-msgother` | only if P1 reads 0.39 to 0.47 |
| 12-10 | 2 | A1 (vote, with swap) | only if s >= 0.65 (P1 <= 0.39, or P1 + P2) |
| 12-11 | 1 | NOSWAP + V | only if s >= 0.80 and A1 >= F2 + 0.004 |
| 12-12 / 12-13 | - | one repeat of each chosen final (rerun determinism); nothing new after 12-13 12:00 | a score can take 13 h |
| 12-14 | - | select both finals by hand, re-read the selection on the page, before 20:00 UTC | the default pick is the two best public scores: it would take F2 and F1 or REF, not NOSWAP |

Base case total: 5 submissions on 12-09 and 2 determinism repeats. No b15 arm, no GL-ft twin, no swap probe.

## 6. Not verified, and what would change this

- **The tie rule on the private board** and how many pack teams hold the fork as their second selected submission.
  If private ties share a rank, "equal to the pack" is silver and F2 + F1 regains about half of the gap. If almost
  no pack team holds the fork, the fork block is 230 teams, "between the blocks" becomes bronze with a silver
  chance, and the gap narrows to about +0.03.
- The pack may split on private: caps 8 / 15 / 20 / 30 read the same on public but fire on different private lists.
  That makes the block smaller and softens every "strictly above" statement, in both rows equally.
- The test's leader-right rate in ICE-blind lists (rho) is the number the swap ruling hinges on; it is assumed
  (0.15 to 0.60). Below 0.15 the swap is safe (P(< 0) about 0.10) and F2 + F1 is better by about 0.06.
- The number above the pack is growing (144 -> 185 teams in 9 hours [F]). If more than about 350 teams are truly
  above the pack on private, strictly above the block is bronze, not silver, for every pair.
- P(NLC + fix + src0 > 0) = 0.48 is judgment on one bank molecule and one public page read. NLC is in both finals:
  if the 12-09 reads veto it, both finals lose their rider (5.1).
- NOSWAP did not exist when this was written (G11 is building it). Its honest-bank value is fixed by construction:
  fork + NLC 0.8464 against final 2 at 0.8350 on cv178 [F, G8 5.4].
- The sign probabilities in 2.3, 3.2 and 4.2 are models over 0 to 4 molecule-level observations each. The two
  conclusions that do not depend on their exact values: two swap finals are one bet, and the vote needs the probe.
