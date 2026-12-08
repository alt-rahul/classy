# Strategy portfolio (explore / double down / kill)

Rule (user, 2026-12-07):
- An idea that keeps failing after reasonable tuning is KILLED: pivot.
- An idea that shows a measured gain (board, or the labelled bank) gets 2 or more extra agents at once.
- New strategies keep being explored in parallel.

Gate for "shows potential":
- on the board: a gain of +0.002 or more on a single arm;
- or on the bank: a gain of +0.005 MRR or more with a 90% CI above 0.

Status: EXPLORE (1 agent), DOUBLE (2 or more agents), PARKED (waiting on a gate), KILLED.

| lever | evidence so far | status | agents | next gate |
|---|---|---|---|---|
| Sanpier rank-1 swap (ICE-blind lists, 4-scorer unanimity, cap 15) | public 0.527 -> 0.531 on our exact base (one account); DragonDu 0.540 uses it too; BOARD 12-08: #12 swap 0.531, #13 swap-fix 0.531, #14 swap-b 0.531 (all +0.004 vs fork; arms b and fix read 0.000 on 124 public) | KEEP (finals core: silver hold) | src0 twins (W18 / fast-commit agent) | src0 twins on the board, then finals 12-14 |
| NLC neutral-loss rerank (ctfxiao C2) | public +0.003 on the 0.524 code; still unread on the board; nlc-swap v1 committed + validated | FINALS RIDER (Fable 12-08: final 2 = src0 swap + fix + NLC) | W19 (src0 twin) | nlc-swap read 12-09 (veto if <= -0.004 vs #12) |
| Leader recipe: own fold-honest scorers, list-wide RRF, rank 1 open | Need luck 0.561. W2 OOF pool (B3 proxy): literal recipe -0.024 (fwd-MS2 is weak); DreaMS-only W 0.5 +0.021 [+0.012, +0.029]; DreaMS margin-lock 50% +0.028 [+0.018, +0.038]; NP +0.012. W12 nested CV: optimism <= 0.004; setting W 0.5 + runtime-quantile lock q 0.5: B3 +0.022, pos-NP +0.013 [+0.002, +0.025]; arms built (dist/kaggle/dreams); BOARD 12-08: #15 swap-dreams 0.509 (-0.022 vs #12), #16 dreams-swapb-last 0.513 (-0.018); bank v1 had +0.017 and +0.012 with CIs above 0 | KILLED (pre-registered rule: every RRF arm <= -0.008 vs its swap parent) | - | only revived by a diagnosed cause that bank-np confirms |
| Fine-tuned forward pair as a cell-36 drop-in (GL-ALL: GLACIER-PosNeg; ICE-FT) | W1 NP same-formula test: GL-ALL = stock GL on NP [M+H]+ (fold-0 honest 0.439 vs 0.440, n 46; NP all 0.496 vs 0.498); drug +0.024 (se 0.021); W6: PosNeg near chance on NP negative; 12-08 frontier E: zhenruiweng s531ft (GLACIER-ft drop-in on 0.531 code) = 0.532 (+0.001, one account); W20 12-08: timsTOF GLACIER-ft drop-in (positive lists, e160 step 6) honest-95 delta 0.0000, rank 1 never moves (exact replay) -> pre-registered RIDE | RIDER on final 2 only (not with swap-b: its 6-of-6 gate reads GLACIER) | W19 (4th twin, low priority) | wave 2 board read (veto at -0.004) |
| ISDB-LOTUS second candidate source | W9: under 1.1% of truths rescued (bar 3%); ISDB README shows a board loss | KILLED (rerank-feature use parked; ext files ready) | - | - |
| Fork bug-fix bundle (dual-mode mass-sync sign, ExtLib adducts, dedup, weak-def robustness) | audit: wrong-sign gate drops the truth outside 3 ppm in 32.7% of dual-mode np-examples (4.1% fixed); +0.002 to +0.005, private-safe; BOARD 12-08: #13 swap-fix 0.531 = #12 swap (rule: keep if >= #12 - 0.002) | KEEP (in both finals) | - | - |
| Gold recipe research | DONE: docs/FABLE_GOLD_1207.md (P(>= 0.541 by 12-13) about 0.25) | done | - | - |
| Offline judge: labelled bank (400 out-of-train timsTOF) + unified harness | bank v1 COMPLETE 20:56 (docs/BANK_RESULTS_1207.md). Calibration: W4-a bank +0.016 vs board -0.004; six-scorer fusion bank +0.020 vs board +0.002; v10 / v9 are about +0.1 top-1 stronger on the drug-like bank than on NP; 12-08: bank v1 is a CRASH TEST only (DreaMS +0.017 vs board -0.022); bank-np matched the board on DreaMS (-0.032) and is a harm filter for outside models (base leak-inflated, MRR 0.854) | HARM FILTER only (not a gain gate) | W5 (re-scoring arms without v10 / v9) | - |
| Learned reranker (LTR on the bank) | CV +0.09, but sort-by-v10 alone +0.076: it is the W4-a family | KILLED as a board arm | - | - |
| Spectral library expansion (class-1 rank-1 hits) | W7: public libraries nearly exhausted by the fork (426k structures); about 450 new NP-DB structures, 0-2 expected rank-1 hits | KILLED as an arm (free rider: add_libswap cell, if bank_np false positives are clean) | W7 (wrapping up) | - |
| Negative-mode scorer (negative-only lists, 9-15 public) | W6 bank: GLACIER-PosNeg same-formula NP MRR 0.235 / top-1 0.07 (random 0.11); decoy clearly beats truth in 27% of NP at the rank-1 gate, truth clearly wins 0%; drug MRR 0.628 | KILLED as a rank-1 arm (NEGL_R1 off); ranks 2-25 reorder parked as a free rider, pending the fork's bank v1 lists | - | eval_negl_bank.py on bank v1 output |
| DreaMS rescue source (truth outside the fork's top 25) | W13: NP proxy rescue 0.29-0.77% (bar 3%), gated insert dMRR +0.0006; even the bar is worth about +0.006 | KILLED (pivot rule) | - | - |
| SWAP-LAST (swap-b pass after the DreaMS cell, arm a re-run) | bank vs swap-dreams: dreams-swapb-last (+ LIB-TAIL) +0.0119 [+0.005, +0.020], +6 / -0, npq +0.032; built order +0.0013; casmi26-0527-dreams-swapb-last PUSHED for 12-08 slot 5. Low-dose W 0.25 final 2 KILLED (-0.0038, +4 / -5); BOARD 12-08: only ran on top of DreaMS RRF (#16 0.513) | KILLED (with the DreaMS family) | - | - |
| LIB-TAIL (outside-vote reorder of ranks 2-25 on library lists, rank 1 locked) | bank +0.0022 (library lists +0.017); stock-GL control +0.0008; outside-vote reorder (DreaMS) - off with the family | KILLED (with the DreaMS family) | - | - |
| GLACIER-ft as a second outside RRF vote (primary 4: DreaMS 0.5 + GLACIER-ft 0.5, mlock q 0.5) | W2 bank verdict 01:30 12-08 (deciding control rule, pre-registered): (DreaMS+GLft) - (DreaMS+stock GL) +0.0051 [-0.0011, +0.0116], npq +0.0099 [+0.0016, +0.0207] -> FAIL (CI lower < 0); vs DreaMS-only +0.0073 [-0.0011, +0.0157]; SWAP-LAST loses 1 npq rank-1 truth on its lists. Also under the +0.010 bar | KILLED (pivot; no glft arm on the board; arms built, not pushed) | W1 + W2 | - |
| Bigger honest bank (v2: up to 1,200 more out-of-train timsTOF molecules) for a learned reranker | prep only; run only if bank v1 shows reranker or scorer signal | PARKED (built, not run: one 385-molecule shard, 71% [M+NH4]+ spectra, 4 NP-like, about 4.8 GPU h) | - | after the 12-12 reset, only if the v1 learned reranker shows signal |
| Leader arbiter (5-of-6 scorer swap beyond arm a) | Fable +0.004 expected; W4-a (same scorer family) lost 0.004 on the board | PARKED | RRF agent | bank precision >= 0.80 |
| Weak-tail reorder (WTR) | none | PARKED | - | NLC >= 0.529 and bank coverage |
| VA-NW (non-weak VA insert) | 14 rank-3 inserts, about +0.002 | KILLED as an arm (free rider in the full stack only) | - | - |
| W4-a list-wide RRF with the fork's own scorers | #11 = 0.523 (-0.004) | KILLED | - | - |
| Weak-group VA insert (any rank, any order) | board h = 0 (#8, #9, #10) | KILLED | - | - |
| VA-PC, X3 own forward model, T1 merge, cross-lineage hedge | offline kills | KILLED | - | - |
| E1 multispectrum adjudication (swx7ppj) | public page 0.456 on its 0.527 base (-0.071), frontier E | KILLED | - | - |
| Swap dose (cap 8 / 20 / 30) | public cap 20 = 0.531, cap 30 = 0.531 (cap 15 = 0.531): the cap does not bind | CLOSED | - | - |
| STRAT-off / P5-tail-off (bank-np stage table) | Fable 12-08: artefacts (STRAT 1/5 right on honest bank v1, board +0.002; the "P5 tail" losses are ExtLib false hits on masked truths) | KILLED (no slot) | - | - |
| Arm-b cap 15 (G4; b15 arms on both finals) | bank-np final 2 + b15 +0.0137 [+0.0041, +0.0255] (+5/-0), final 1 b15 +0.0060; board arm b cap 10 = 0.000 | ACTIVE: nlc-b15 in 12-09 slot 3, b15 in slot 5 if reruns clean | G8 + G9 (honest re-read) | honest bank CI > 0 |
| GL+ICE open vote with margin lock (G5 control) | bank-np +0.0135 [-0.0013, +0.0285] (+10/-4; weak +0.029), not pre-registered | DOUBLE: G9 provenance + calibration + pre-registered arm; G8 honest bank | G8, G9 | GL/ICE-honest subset and honest bank CI lower >= 0 |
| Honest NP bank (TimNP-CV-500, Stage-1 checkpoints; G3 A) | infrastructure | EXPLORE (G8) | G8 | lands by 12-11 18:00 |
| Own NP scorer (R4 encoder, G5) | in-list top 1 0.33 vs DreaMS 0.10 (gate A pass); every arm neutral or negative (gate B fail) | KILLED as an arm | - | - |
| Candidate coverage holes (G6) | retrieval complete; in-window losses are ranking losses; no hole >= 2% | KILLED | - | - |
| False-library-hit swap (G7) | held-out E private -0.0021 [-0.0048, +0.0005]; the 0.825 guard is right | KILLED | - | - |
| Outside methods 2023-2026 (G2) | none eligible, NP-strong and trainable by 12-11; FRIGID class-3 insert E +0.002 | PARKED (FRIGID) / CLOSED | - | - |
| Full-bit FPNet over all PubChem (G3 B) | reachable deep-PubChem loss 0.4-1.1% of test (G6) | CLOSED (not a gold lever) | - | - |
| NOSWAP final (final 2 with the sanpier swap off; G11, G12) | honest cv178 +0.0114 [+0.0030, +0.0202] (+4/-0) vs final 2; bank v1 -0.0025; board: swap read +0.004 (one molecule) | FINALS CANDIDATE (G12: F2 + NOSWAP) | - | public >= 0.519 |
| GL+ICE open vote arms (A1 vote-swap, vote-noswap; G9) | honest cv178 +0.0142 / +0.0256 vs final 2, gains on MassSpecGym-train truths only | PARKED on probe P1 (s >= 0.65 per G12) | - | P1 share s |
| MassSpecGym-exposure probes P1 / P2 (G10) | bank-np share 0.893, bank v1 0.000 | P1 in 12-09 batch; P2 only if ambiguous | - | - |
| b15 (arm-b cap 15) | honest cv178 -0.0112 (+1/-5); bank-np gain was the jnliang leak | KILLED | - | - |
| Full-bit FPNet / wider PubChem shortlist (G6 step 0) | prefilter loses 11 of 69 in-PubChem misses (16%); whole window +0.005 bank v1, about +0.0005 test | KILLED | - | - |
