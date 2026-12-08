# Plan after the DreaMS kill: 12-08 to 12-14 (research agent, 2026-12-08 09:40 UTC)

Scope: research and planning. No push, no submission, no kernel run. One Kaggle read (two `ListKernels` passes,
no status call). New numbers marked [new] come from files on disk: the bank v1 and bank-np outputs, the two DreaMS
score files, `logs/w15_np_eval*.md`. Scripts:
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/fable1208/an.py` (banks) and
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/fable1208/rd.py` (Code tab).
Units: one public molecule rank 2 to 1 = 0.0040; one private molecule rank 2 to 1 = 0.0018.

## 0. Answer first

- **Why DreaMS lost: the model is weak on NP lists, and bank v1 could not see it.** On the fork's own lists
  DreaMS-GINE ranks the truth first on 44% of bank v1 lists but on 10% of bank-np lists (in-list MRR 0.62 vs
  0.29) [new]. Bank v1 is 392 of 400 Enveda-180 extras: siblings of the largest train library. It measures
  "drug-like, same library", not the test. bank-np confirms the sign and size (-0.032 vs board -0.022).
- **Bank v1 is finished as a gain gate.** Every lever it rated that moves rank 1 with a learned score is unproven:
  WTR, arbiter, w4a/w4b, the learned reranker, GLACIER-ft drop-in gains on drug lists. None of them goes in a final
  on bank v1 evidence.
- **No lever is worth +0.010 on the private 276.** Best single P(>= +0.005) is about 0.10. All safe riders together:
  expected +0.002, P(sum >= +0.005) about 0.12. E1 read 0.456 on its page today (-0.071), swap cap 30 read 0.531
  (0.000). Gold is out of reach (P under 0.03); do not chase it with variance of the wrong kind.
- **The real objective is different: beat the 0.531 pack by any margin on private.** 338 teams (and growing) hold
  the identical sanpier output, so they will tie on private too, and ties are ordered by submission time: we sit
  behind all of them. A final that equals the pack ranks at the back of the block (borderline bronze or out, see 0b). A final that is above the
  pack by even +0.0005 ranks ahead of the whole block. So the finals should carry small, independent,
  positive-leaning differences from the pack, and the two finals should carry DIFFERENT ones (section 4).
- **Proposed finals (changes the silver hold, same spirit):**
  - Final 1 = src0 swap + fix + swap-b (the rank-1 bet);
  - Final 2 = src0 swap + fix + NLC (+ GLACIER-ft drop-in if it reads >= parent): the ranks-2-25 bet.
  - P(at least one final strictly above the pack on private) about 0.65 with disjoint riders, against about 0.55 for
    the nested silver hold (swap + fix + swap-b and swap + fix).
- **STRAT-off and "P5 tail"-off are artefacts, not levers** (section 2.3). The "P5 tail" loss is in fact the ExtLib
  cell acting on masked truths.
- **TPU: none. CPU: three small local jobs** (section 5).

## 0b. Update after Frontier E (docs/PUBLIC_FRONTIER_1208E.md, board CSV 09:26 UTC)

- **The pack is now 680 teams (ranks 145-824) and holds BOTH medal lines** (silver 355, bronze 711). We are rank
  699, 12 places inside bronze, and teams that pass 0.531 keep pushing us down. Gold is 0.545.
- This sharpens section 4 and changes its risk side:
  - above the pack by any margin: ahead of 680 teams, about rank 150 to 300 on private: silver;
  - equal to the pack: a coin flip on bronze at best, and drifting out (the order inside a private tie is not
    known; the CSV cannot rebuild it);
  - below the pack by any margin: behind 680 teams: **no medal**. Section 4 said "still bronze"; that is no
    longer true.
- Consequences:
  1. There is no safe final. An identical-to-pack final is not safe either, and it is src-on. The plan stays:
     two finals with disjoint, positive-leaning riders. Revised odds: P(silver) 0.40 to 0.50, P(bronze only) about
     0.10, **P(no medal) 0.35 to 0.45**, P(gold) under 0.02.
  2. **src0 now carries medal risk.** It makes our output differ from the pack with an expected effect of 0.000 to
     -0.002. If it costs one rank place on private and no rider pays, both finals fall behind the block. The rule
     stands (AGENT_RULES); the user should know the price. The plain `swap-fix-src0` read on 12-12 and a count of
     lists that src0 changes (from the commit outputs, no src read needed) tell us how far it moves us.
  3. Riders are no longer "nice to have": each final needs at least one rider with P(> 0) above P(< 0).
- GLACIER drop-in: s531ft (0.532) uses a checkpoint without training code, so its weights are not usable. Our
  committed `casmi26-0527-swap-glall v1` is NOT the same bet: it is the PosNeg checkpoint and it also scores the
  negative and Na / K lists, where W6 measured it near chance on NP (MRR 0.235, random 0.11), and it was flat on NP
  [M+H]+ (0.439 vs 0.440). As a tail rider its sign leans negative. **Do not submit swap-glall v1 and do not put it
  in a final.** The drop-in worth testing is hukumjailer's timsTOF fine-tune (fold 0 / fold 1, public training
  code) on positive lists only, after the honest-95 replay (section 5, job 1).
- Dose and gate reads: cap 20 and cap 30 = 0.531 (flat), E1 = 0.456, DreaMS monotone worse with weight. Pending
  public reads to take for free: swap library guard 0.825 -> 0.70, arms a + b with the 4-of-4 gate, cap 8. A guard
  0.70 read of 0.535 would be the first rank-1 lever since the swap: then build it as a src0 arm for wave 2.
- Eleven teams went from 0.531 to 0.532-0.535 overnight with no public recipe: one more correct leader each
  (about 133 public molecules, +0.004 per leader). That is the size of what we are trying to do with swap-b.
- Slot plan (section 3) is unchanged. Units in this doc that say 124 / 276 should read about 133 / 267.

## 1. Why DreaMS RRF read -0.022 when bank v1 said +0.017

Size of the miss: 0.039. The public sd of this difference is about 0.009, so noise alone needs a 4 sd event.
Two arms (#15, #16), the public free-form DreaMS arm (0.473, -0.058) and bank-np all agree in sign.

Decomposition of the bank reads [new, `an.py`; non-library lists, the fork's top 25]:

| | bank v1 (drug-like) | bank-np (NP) |
|---|---|---|
| lists, truth in list | 347, 292 | 199, 198 |
| fork top 1, given truth in list | 0.668 | 0.813 |
| DreaMS top 1, given truth in list | **0.445** | **0.101** |
| DreaMS in-list MRR | **0.618** | **0.289** |
| fork right: DreaMS puts the truth at 3 or lower | 27% | **75%** |
| fork wrong, truth in list: DreaMS ranks the truth first | 29% | 5% |
| RRF outcome, rank 1 gained / lost | +22 / -1 | +8 / -19 |

Random order of 25 gives top 1 0.04 and MRR 0.15. On NP lists the DreaMS vote is close to noise among the fork's
candidates (formula-matched isomers), so every unlocked list is a coin that can only lose where the leader is right.

Causes, ranked:

| # | cause | share of the miss (my estimate) | can bank-np test it? | result |
|---|---|---|---|---|
| 1 | Domain shift of the outside model: DreaMS-GINE separates Enveda-180-like drugs, not NP isomers | 60-70% | yes | CONFIRMED: in-list MRR 0.62 -> 0.29; C2 -0.032 [-0.053, -0.011]; C6 vs stock-GL control -0.044 |
| 2 | The lock does not isolate wrong leaders on NP: unlocked half is still 72% right on bank-np (36% on bank v1), so the open half is mostly right leaders to break | 15-20% | yes | CONFIRMED: locked 0.90, unlocked 0.717; C4 union lock recovers +0.019 but not all |
| 3 | Smaller upside pool on the test: about 40% of test lists hold no truth, and in the weak group the truth is at rank 1 or missing, so there are few rank 2-4 truths to promote while every right leader can be broken | 10-15% | no (bank-np has the truth in 221 of 222 lists) | consistent with the board being less negative per broken leader than bank-np |
| 4 | Negative-mode lists: DreaMS -0.066 on the 19 negative-only bank-np lists (+0 / -2) | under 5% | yes (n 19, weak) | direction confirmed |
| 5 | Sampling of the 124 public molecules, rank-1 churn on near ties | about +-0.009 either way, not the cause | no | #16 - #15 = +0.004 is one molecule, inside noise |
| 6 | Kernel differs from the bank replay (quantile on 400 lists, GPU vs CPU scores) | under 5% | no (bank-np is also a replay) | not refuted; free check in section 5 |

What bank-np does NOT say: its base is far easier than the test (final MRR 0.854, frozen-stage top 1 84%, against
0.53 on the board), because upstream components know the np-examples. Its absolute numbers and any verdict that
depends on the fork's own scorers being honest are biased. It worked here because the lever was an outside model that
never saw the 250 keys.

Implication for every other bank v1 rating:

| lever class | bank v1 said | status now |
|---|---|---|
| Outside or re-weighted votes that open rank 1 (DreaMS, GLACIER-ft vote, w4a / w4b, LTR, arbiter) | +0.004 to +0.09 | no evidence; three board misses of +0.02 to +0.04 in the same direction. OFF. P4R failed on the honest 95 as well (+0.0045 [-0.020, +0.028]) |
| Scorer-driven tail reorders (WTR +0.011, LTR lock +0.034, LIB-TAIL) | positive | unproven; the same scorers are about 0.1 top-1 weaker on NP; board analogue (six-scorer mean-z) read +0.002 against +0.020. Not for finals |
| Unanimous capped swaps (arm a, arm b) | +0.0025, +0.012 | board 0.531, 0.531: arm a is one public molecule, arm b zero. Treat each fire as a coin with p about 0.7 when the truth is involved; bank-np arm a +0 / -2, both on negative-only lists (biased against, n 3 fires) |
| Rank-1-locked physics reorder (NLC) | -0.0006 | bank-np +0.0011 [new], public +0.003 on the 0.524 code. Small, sign leaning positive |
| Fix bundle | not measurable | board 0.000; private-safe by construction |

Rule from now on: bank v1 is a crash test only (does the cell run, does it break library lists). bank-np is a harm
filter for outside models only.

## 2. Is any lever worth +0.010 on the private 276 by 12-13?

No. Table (gain = private MRR on top of swap + fix; P = my estimate; "sign" = P(private effect > 0) / P(< 0)):

| lever | new evidence today | expected private gain (range) | P(>= +0.005) | sign | cost | honest test |
|---|---|---|---|---|---|---|
| Swap dose: arm a cap 20 / 30 | xinghe0124 cap 30 = **0.531** (0.000): the cap does not bind | 0.000 | 0.00 | - | - | closed |
| Swap arm b (6-of-6, cap 10) | ours 0.531 (0.000 public); banany338 a + b page 0.531 | +0.001 (-0.004 to +0.006) | 0.10 | 0.45 / 0.30 | built | already read; about 7 private fires, cannot be read finer |
| Relaxed unanimity (5-of-6 arbiter) | same family as W4-a (-0.004) | -0.001 | 0.03 | 0.3 / 0.5 | - | no |
| E1 multispectrum adjudication | swx7ppj page **0.456** on the 0.527 code (**-0.071**) | negative | 0.00 | - | - | closed; third broad unlock to fail |
| NLC (ranks 2-25, weak lists, rank 1 locked) | bank-np +0.0011, 37 of 222 lists changed, 0 rank 1 [new] | +0.001 (-0.002 to +0.004) | 0.05 | 0.55 / 0.30 | 0 (nlc-swap v1 committed) | 12-09 slot; keep if >= 0.531 |
| GLACIER-ft drop-in inside e160 (ranks 2-25, same formula) | zhenruiweng s531ft = **0.532** (+0.001, one account, the only public notebook above 0.531) | +0.001 (-0.002 to +0.004) | 0.05 | 0.50 / 0.30 | 2-3 agent h (cell exists in W1's work), 1 commit after the reset | honest-95 drop-in replay on bank-np (CPU, scores are on disk), then one slot 12-12 |
| GLACIER-ft as an outside vote without DreaMS | P4R FAIL on the honest 95; family killed on the board | 0.000 (-0.010 to +0.008) | 0.08 | 0.4 / 0.45 | 1 commit | none that we trust; no |
| NP-bank-screened learned reranker | bank-np base is leak-inflated (0.854); a reranker learns "trust the scorers" | -0.002 | 0.03 | - | 6+ agent h | none; no |
| STRAT off, ExtLib ("P5 tail") gate | section 2.3 | -0.002, 0.000 | 0.03 | - | - | no slot |
| Leaders' recipes (own forward models trained on timsTOF train) | no new disclosure above 0.535 | - | 0.00 by 12-13 | - | days | not buildable |

Sum of the three riders that pass (arm b, NLC, drop-in): expected +0.002 to +0.003, P(sum >= +0.005) about 0.12,
P(sum > 0) about 0.6. That last number is the one that matters (section 4).

### 2.3 STRAT-off and "P5 tail"-off (coordinator's question) [new, `an.py`]

Stage attribution first: each snapshot is written at the START of its cell. The 16 rank-1 losses between
`submission_pre_apex_extlib` and `submission_pre_p5tail` are made by the **ExtLib cell**, not by P5 tail
(`apex_extlib_audit.json`: 19 hits, 18 promoted; 18 leader changes on library and non-weak lists, 0 on weak lists).

| stage | bank-np (leak-inflated) | bank v1 (out-of-train drugs) | public board history |
|---|---|---|---|
| e160 fusion, weak group | 11 leader changes: +10 / -0 | 7 leader changes: +1 / -4 | - |
| STRAT (weak group gets the pre-overlay list back) | reverts those: 0 / -10 (-0.027) | +4 / -1 (+0.0028) | +0.002 (0.522 -> 0.524); STRAT on the non-weak group -0.009 |
| ExtLib overlay | +0 / -16, every hit false | 0 hits | TAU 0.85 -> 0.80 was +0.006: true hits dominate on the test |

- STRAT: on bank-np the e160 scorers pick the truth 10 times out of 10 in the weak group. That is the signature of
  scorers that know the np-examples (stated bias 1.5), not of skill: on honest molecules the same cell is 1 of 5.
  On the test the weak group is "rank 1 or missing", so undoing e160 there cannot lose much and the board says it
  gains. **STRAT-off: expected -0.002 public, P(private >= +0.005) about 0.03. Artefact.**
- ExtLib: bank-np masks every truth's library rows, so each of the 19 hits is a near-isomer by construction and
  16 of them displace a right leader (rate: 8.6% of masked NP molecules get a false hit). On the test the same cell
  also fires on true hits, which the bank cannot contain, and the public dose curve (lower TAU gained) says the net
  is positive. A gate would need a score that separates true from false hits; we have 19 false examples and no true
  ones offline. **Not a lever by 12-13. Artefact of masking.**
- Honest test, if main wants one anyway: neither needs a new slot of ours. STRAT-off exists as a public notebook
  (wangxintong111 e160-nostrat, unscored so far); read its page score at the next Code-tab pass. For ExtLib, a CPU
  replay of the cell on the np-examples WITHOUT the mask gives the true-hit score distribution to set against the 19
  false hits; only if the two separate cleanly (AUC >= 0.9) is a gated arm worth a 12-12 commit. I put P(separates)
  at 0.2 and the gain, if it does, at +0.002.

## 3. Slots and compute

Rule kept: no trivial submission. A slot needs an expected score above 0.531 or a new component class.

Committed and unsubmitted: nlc v1 (fork base, expected 0.527-0.530: NO), nlc-swap v1 (YES), va-nw-nlc v1 (no swap,
VA-NW killed: NO), fix-dreams-swapb-last v1 (killed: NO). Note: **no committed version holds swap + fix + swap-b
together**; Final 1 needs a new commit in any case.

| day | without fast commits | with W19 fast commits (0.70 GPU h left: only if one commit costs <= 8 min) |
|---|---|---|
| 12-09 | slot 1: **nlc-swap v1** (NLC class on the swap base; keep NLC if >= 0.531, stack it if >= 0.532). 4 slots unused | plus, in this order: `swap-fix-swapb-src0` (Final 1), `swap-fix-nlc-src0` (Final 2). Stop when 0.15 GPU h remain |
| 12-10 | nothing to submit (no committed arm beats the rule) | reads of the src0 pair arrive; third arm `swap-fix-nlc-glftdrop-src0` if the honest-95 replay is not negative |
| 12-11 | nothing | spare; a repeat of the leading final (rerun determinism) |
| 12-12 00:05 | wave 1 (2 GPU sessions, about 0.75 h each): `swap-fix-swapb-src0` and `swap-fix-nlc-src0`; submit both by 01:15; reads by about 12:00 | wave 1 = whatever is still unread |
| 12-12 01:15 | wave 2: `swap-fix-nlc-glftdrop-src0`; and `swap-fix-src0` (the plain parent, as the reference read for the riders and for the src0 cost). Submit on 12-12 (4 of 5 slots used) | same |
| 12-13 | resubmit each chosen final once (same version, no GPU) for rerun determinism; one spare commit for a breakage fix only | same |
| 12-14 | no new arm. Select the 2 finals by 20:00 with the logic of section 4 | same |

- src-free finals get their first board read on 12-12 about 12:00 UTC (12-09 or 12-10 if fast commits work).
  src0 is not optional under our rules; its read is a breakage check only: investigate if a src0 arm reads under
  0.523 (two molecules below the pack), otherwise accept.
- GPU after the reset: 4 to 6 commits = 3 to 5 h of the 30. The rest has no use that reaches the board. Do not fill
  it with DreaMS or bank v2 runs.
- Queue risk: scores took 7 to 13 h on 12-07. Everything that must be read is committed by 12-12 02:00.

## 4. Finals choice for 12-14

How much weight for public reads:
- Riders this small have a true effect of sd about 0.003; a public difference between two arms has sd 0.006 to
  0.009. Posterior weight of the public read is about 10 to 15%. Public and private are also negatively correlated
  given the total (-0.35). So: **public reads are a veto, not a ranking.**
- Veto lines: a rider is dropped if its arm reads 0.008 or more under its parent (rank-1 movers), or 0.004 or more
  under (rank-1-locked riders, which cannot lose a whole molecule on a correct leader). Otherwise structure decides.
- Offline evidence counts only as a harm filter (bank-np for outside models; nothing for the rest).

What decides the medal [inference; assumption: private ties are ordered by submission time, as the public ones are]:
- The pack (338 identical outputs at 0.531, more by 12-14) lands as one block on private, around the silver line
  (rank 354 of 7,086). Equal to the pack = behind the block = bronze. Strictly above the pack = ahead of the block.
  Slightly below = behind the block. With the 12-08 09:26 board (block = ranks 145-824, both lines inside) that
  means no medal; see 0b.
- So there is no safe option, and the prize for being a little over is a medal class. Variance is needed, and it
  must be variance with a positive lean and no rank-1 unlock.
- Two finals: maximise P(max of the two > pack). Independent bets beat nested ones. With P(rank-1 bet > 0) about
  0.45 and P(tail bet > 0) about 0.5: disjoint riders give 1 - 0.55 x 0.50 = about 0.72 before the shared src0 / fix
  term, about 0.65 after it; the nested silver hold gives about 0.55.

Recommendation:
1. **Final 1 = src0 swap + fix + swap-b.** Rank-1 bet: about 7 private fires under 6-of-6 unanimity.
2. **Final 2 = src0 swap + fix + NLC, plus the GLACIER-ft drop-in if its arm is not vetoed.** Tail bet: many lists
   move a little, rank 1 untouched.
3. Not a high-variance outside-vote arm: DreaMS-type arms have negative expectation (board, bank-np, public -0.058),
   and gold needs +0.011 that no arm offers.
4. Considered and not chosen: a no-swap final as insurance against the swap being negative on private. It pays in
   about 15% of worlds and gives up the pack-beating chance of that final in the other 85%. Revisit only if the
   src0 swap arms read under the plain fork (0.527).
5. If a rider is vetoed: Final 2 falls back to src0 swap + fix + the surviving tail rider; if none survives, to the
   pre-registered silver hold.
6. Honest odds (revised in 0b): P(silver) 0.40 to 0.50, P(bronze only) about 0.10, P(no medal) 0.35 to 0.45,
   P(gold) under 0.02.

Open point for main: confirm the tie order on the private board from the competition rules page. If private ties
share a rank instead, the pack-beating logic weakens and the silver hold is as good as this proposal; nothing
above becomes worse.

## 5. TPU and CPU

- TPU 18.7 h: **none.** Its only use was DreaMS-GINE training; the family is off and the model is weak on NP.
- Kaggle CPU sessions: none needed. Local CPU, in order of value:
  1. Rider sign replay on bank-np honest 95 (1 h): GLACIER-ft as an e160 DROP-IN (ranks 2-25, same formula, weight
     0.25) vs stock GLACIER, from `data/processed/glft/banknp/`. Harm filter only: build the drop-in arm unless
     delta < -0.005 or any rank-1 change appears.
  2. Kernel vs replay parity (30 min): replay the DreaMS cell offline on the 12 smoke lists of swap-dreams v1 and
     compare with the kernel's 3 rank-1 changes. Closes cause 6; also tells us the replay harness can be trusted
     for the riders.
  3. ExtLib true vs false hit separation on unmasked np-examples (2 h), only if an agent is idle (section 2.3).

## 6. Do now (main)

1. Submit **nlc-swap v1** in a 12-09 slot. Nothing else on 12-09 unless W19 delivers fast commits.
2. Build (no push): `swap-fix-swapb-src0` and `swap-fix-nlc-src0` with `make_src0.py check` = CHECK OK; queue both
   for 12-12 00:05 (or today, if W19's commit costs <= 8 GPU min).
3. One agent: GLACIER-ft drop-in cell on the swap-fix base (zhenruiweng s531ft is the reference; our W1 files hold
   the checkpoints) plus the honest-95 CPU replay; arm `swap-fix-nlc-glftdrop-src0` ready by 12-11 20:00.
4. Mark in PORTFOLIO: E1 KILLED (0.456), swap cap dose CLOSED (cap 30 = 0.531), STRAT-off and ExtLib gate not
   levers, bank v1 = crash test only, TPU unused.
5. Stop all DreaMS, GLACIER-vote, bank v2, PANEL-FT and gine-full work.
6. Check the private tie-break rule; then confirm or reject the disjoint-rider finals (section 4) by 12-11.
7. Next Code-tab pass (12-09 morning): page scores of banany338 a + b v26, listenj cap 8 / 30,
   wangxintong111 e160-nostrat; any new notebook above 0.532.

## 7. Not verified

- The tie order on the private board (section 4 rests on it).
- DreaMS in-list top 1 of 0.10 on bank-np comes from the CPU scoring kernel (audit clean: 222 lists, no model
  error); I did not re-derive the scores. The board and the public 0.473 arm point the same way.
- The sign probabilities in sections 2 and 4 are judgments from 1 to 3 molecule-level observations each.
- s531ft's +0.001 is one account and one molecule-rank; which checkpoint path it resolved on the hidden run is
  unknown (it falls back to stock GLACIER when the file is missing, which would read 0.531, so 0.532 suggests it
  loaded).
- Whether W19's fast commit works, and its real GPU cost.
