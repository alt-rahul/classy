# Readout plan for #7-#10, decision rules, schedule and finals (2026-12-07)

Author: strategy lead (Fable). Written 06:10 to 06:50 UTC. Nothing was submitted, pushed or run.
Inputs: PROGRESS 11, SUBMISSIONS, FABLE_SCORING_1207 (units, finals model), FABLE_PLAN_1207 (1, 4),
FABLE_SCORER_1207 (W4), HARVEST_1207 (medal lines). Numbers marked "model" are assumptions.

## 0. Units and notation

Public N = 124 (31% of 400), private N = 276. The board shows 3 decimals, so one score is known to
+-0.0005 and a difference of two scores to +-0.001.

| event on one molecule | public (124) | private (276) |
|---|---|---|
| absent -> rank 2, or rank 2 -> 1 | 0.00403 | 0.00181 |
| absent -> rank 1 | 0.00806 | 0.00362 |
| absent -> rank 3 | 0.00269 | 0.00121 |
| answer pushed rank 2 -> 3 | -0.00134 | -0.00060 |
| answer pushed rank 3 -> 4 / 5 -> 6 | -0.00067 / -0.00027 | -0.00030 / -0.00012 |

Read four differences, never the raw scores:

| symbol | formula | measures | conversion |
|---|---|---|---|
| d | S8 - S9 | VA hits at rank 2 (n_seeds order) | h = d x 248, to +-0.25 |
| c | S7 - S9 | displacement cost at rank 2 | n2w = c x 744 = weak answers sitting at rank 2 (upper bound) |
| j | S10 - S8 | joint score and threshold against n_seeds | (h_J - h) x 0.00403 + (c - c_J) |
| n | S8 - S7 | net of the insert | d - c |

tau = h / 9.3 (model: 45 public class-3 weak molecules x 0.206 top-1 on C3h). The 45 is +-30%.
Split: private has 2.23x the molecules, so a private rank-2 hit is 0.0018 and E[h_private] = 2.23 x mu.
The same tau gives the same expected private delta as public; public h only updates mu.

## 1. Readout tables

### 1.1 Step 0: is S7 the base?

| S7 | reading | action |
|---|---|---|
| 0.526 to 0.528 | reproduced; rerun noise is at most 0.001 | base X = our fork; go to 1.2 |
| 0.524 or 0.525 | a wall-clock or hardware dependent stage ran differently | use S7 as the reference for d, c, j anyway (same pipeline in #8-#10); repeat #7 once (12-08 slot 1); clone e160 0.526 the same day as base Y |
| 0.523 or lower | fork broken on our account (time guard, missing input) | no arm on this base is a final candidate; diff the smoke log against kozykappa's public log; clone e160 0.526 and omerfarukmerey 0.524 on 12-08; re-append the insert cell to whichever reproduces |
| 0.529 or higher | lucky rerun: noise SD is 0.002 or more | every single difference below 0.006 is unreadable; repeat #8 and #9 once each before any decision |
| ERROR or timeout | 9 h limit or a cell failure | #8-#10 will fail the same way; fix and resubmit the plain fork first, nothing else |
| S9 > S7 + 0.001 (c <= -0.002) | impossible by mechanism (methane cannot hit) | rerun nondeterminism of 0.002 or more: same action as the "0.529" row |

### 1.2 c = S7 - S9: displacement cost at rank 2

| c | meaning | placement |
|---|---|---|
| -0.001 to +0.001 | 0 or 1 weak answers at rank 2; the tail is empty as the public probes said | rank 2; no threshold needed for cost reasons |
| 0.002 or 0.003 | about 2 weak answers at rank 2 (0.00134 each) | rank 2 only where d > 3c (that is h > n2w); else rank 3; submit the rank-3 arm |
| 0.004 or more | 3 or more answers at weak rank 2, against all public probes; or the control cell damaged lists | check the c2 audit file first; if clean: rank 3 everywhere, rank 2 only above p >= 0.3 |

Rank 2 beats rank 3 exactly when h > n2w: the insert gains 1/2 - 1/3 per hit and costs 1/2 - 1/3 per
displaced rank-2 answer. In board terms: rank 2 if d > 3c.

### 1.3 d = S8 - S9: VA hits and tau

| d | h (public) | tau (90% interval) | P(h_private >= 1) | E[h_private] | E[private delta] | noise-aware reading |
|---|---|---|---|---|---|---|
| -0.001 to +0.001 | 0 | 0 (under 0.25) | 0.53 | 1.2 | +0.0023 | tau under 0.25 is all that 124 molecules can say; the insert is still a better than even private ticket |
| +0.002 | 0 or a partial lift | 0 to 0.1 | 0.6 | 1.5 | +0.003 | either rounding or one truth lifted from rank 4 or lower; treat as h = 0 |
| +0.003 to +0.005 | 1 | 0.11 (0.01 to 0.51) | 0.81 | 2.8 | +0.0051 | one molecule; proves transfer is not zero, nothing more |
| +0.006 | 1 or 2 | 0.11 to 0.22 | 0.87 | 3.5 | +0.0065 | take h = 1 for gates, h = 2 for nothing |
| +0.007 to +0.009 | 2 | 0.22 (0.04 to 0.68) | 0.93 | 4.3 | +0.0079 | central prior confirmed; E4 gate opens |
| +0.011 to +0.013 | 3 | 0.32 (0.09 to 0.83) | 0.97 | 5.9 | +0.0107 | upper prior; aggressive Final B justified |
| +0.015 or more | 4 or more | 0.43 or more | 0.99 | 7.4 or more | +0.013 or more | gold path opens (needs h_private >= 8 or E4 promotions) |
| -0.002 or lower | impossible | - | - | - | - | nondeterminism; repeat #8 and #9 |

(Columns 4 to 6 are the posterior of FABLE_SCORING 3.2, Gamma prior, 2.2x exposure.)

### 1.4 j = S10 - S8: joint score (p >= 0.10) against n_seeds (no threshold)

Offline expectation: h_J = 1.36 x h x (share kept by the threshold). With h about 2 the expected j is
about +0.003, i.e. under one molecule. The board cannot select between the two orders; it can only veto.

| j | reading | decision |
|---|---|---|
| +0.007 or more | joint found 2 more hits | joint order, p >= 0.10 kept |
| +0.003 to +0.006 | one more hit; matches offline (0.206 -> 0.280) | joint order |
| -0.002 to +0.002 | no information | joint order, on offline evidence alone |
| -0.003 to -0.006 | one hit lost, by reordering or by the threshold | do not choose: joint top-1 at rank 2 and n_seeds top-1 at rank 3 when they differ (union ladder), threshold off |
| -0.007 or lower | the encoder misranks real class 3, or the threshold cut real hits | n_seeds top-1 at rank 2, joint top-1 at rank 3, threshold off; E4 dead (it relies on p_top) |

Consistency check: S10 >= S9 - 0.001 must hold (the joint arm changes a subset of #9's molecules).

### 1.5 Composite patterns and next arms

| pattern (S7 ok) | implication | next arms, in order |
|---|---|---|
| P1: c <= 0.001, h = 0, abs(j) <= 0.002 | tau under 0.25; rank 2 is free | 1. joint + ladder (rows 2-3 at ranks 3-4) + T1, no threshold; 2. rrf-nw2; 3. e160 clone. E4 not submitted. Finals keep the insert (floor -0.0002) |
| P2: c <= 0.001, h = 1 | tau about 0.1; insert pays | 1. joint + ladder + T1; 2. E4 strict (dominance rule, precision 1.00) on top of #10; 3. e160 clone; 4. W4-v built |
| P3: c <= 0.001, h = 2 | tau about 0.2 | 1. E4 (p_top >= 0.7) on top of #10; 2. joint + ladder + T1; 3. e160 clone + insert; 4. W4-v; E5 if its offline check passed |
| P4: h >= 3 (any c up to 0.003) | tau 0.3 or more; class 3 is reachable | P3 plus: E4 looser gate (p_top >= 0.5), n_seeds = 1 fallback tier (E6), T1 in non-weak (T1_NONWEAK_POS). Aggressive Final B |
| P5: c >= 0.002, h = 0 | rank 2 is not free and VA did not hit | 1. rank-3 arm (r3); 2. joint at rank 3; 3. rrf-nw2; no T1, no E4. If r3 < S7 - 0.001: VA goes to rank 4-6 only |
| P6: c >= 0.002, h >= 1 | hits and costs both real | 1. r3; 2. joint with p >= max(0.10, p*) at rank 2 and the rest at rank 3; then as P2 or P3 by h |
| P7: j <= -0.007 on any pattern | joint score does not transfer | union ladder arm (1.4); E4 dropped; W4-v becomes the only rank-1 promotion route |
| P8: n = S8 - S7 <= -0.004 | should not happen with c from the control (n = d - c) | if it does with d >= 0: c >= 0.004, see 1.2 row 3 |

p* (break-even threshold at rank 2) = 2 x c x 124 / (n_ins x tau), n_ins about 60 public inserts (model).
With c = 0.001 and tau = 0.2: p* = 0.02 (threshold pointless). With c = 0.003: p* = 0.06.

## 2. Decision rules

| arm | submit when | keep for a final when | dead when |
|---|---|---|---|
| Insert below rank 1 (weak) | already probed | always, unless c >= 0.002 at the chosen rank (then one rank lower) | never on h = 0 alone |
| Rank-3 arm (r3) | c >= 0.002, or as a filler for a slot that would expire | c >= 0.002 and d <= 3c | c <= 0.001 (rank 2 dominates) |
| Threshold | - | rank 2 needs p >= max(0.10, p*) only if c >= 0.002; below it the row goes to rank 3. c <= 0.001: no threshold | j <= -0.003: threshold off |
| E4 strict (dominance, 2.7%) | h >= 1 and j > -0.007 | S_E4 >= S10 (no net loss); Final B only | S_E4 <= S10 - 0.004 |
| E4 p_top >= 0.7, leader p1 < 0.5 (8.6%) | h >= 2 and j > -0.007 | S_E4 >= S10; Final B only; never both finals | S_E4 <= S10 - 0.004 (one veto, no rerun) |
| E4 looser | h >= 3 and E4 (0.7) >= S10 + 0.004 | only as the gold ticket in Final B | otherwise not built |
| T1 (rank 2 where VA has no row above threshold, else next free rank) | no stand-alone slot; rides in "joint + ladder + T1" | c <= 0.001 (any h); or c >= 0.002 and h >= 1, at rank 3 or lower | merged arm <= same arm without T1 - 0.004 |
| T1 non-weak | h >= 3 only | merged arm >= base | - |
| W4-a (rrf-nw) | now | S >= S7 - 0.001 and bank: a >= 4.4 b + 0.10; Final B only | S <= S7 - 0.004 |
| W4-b (rrf-nw2) | W4-a > S7 - 0.004 | S >= W4-a + 0.004 and bank family top-1 >= 0.45 | S <= S7 - 0.004, or W4-a dead |
| W4-v (insert promoted to rank 1 when both scorer families agree) | h >= 1 | same veto as E4; it competes with E4 for the Final B place, pick by bank precision | 12-11 with no positive read |
| GLACIER-ft window rescoring | leak-free fold gain >= +0.008 | board >= joint arm - 0.001; retrain the weights ourselves for a final | under +0.008 offline |
| E5 | 5% or more of molecules with a correct edge offline | rank 2-3 only | under 5% |

E4 arm design: same notebook as #10 plus replacement on the fired set F, so
S_E4 - S10 = (h_F - x_F) x 0.00403 (h_F hits promoted, x_F correct fork leaders demoted). One slot reads the
sign. Expected h_F on public is 3.7 x tau, i.e. under 1 at tau 0.2: the board can veto E4, not confirm it.

Stacking rule: knob gains did not add in 79 public arms. Every final candidate is submitted as the complete
stack; no final is assembled from parts that were only scored separately.

## 3. Submission schedule (36 slots)

Scoring takes 4 to 8 h. Daily rhythm: batch 1 at 00:05, 01:05, 02:05 UTC (results by about 09:00), batch 2
after the readout (results by about 20:00). One slot per day stays free until 20:00 UTC for re-runs, then
goes to a filler (r3, a base repeat, a clone). GPU, not slots, is the binding limit (48 min per smoke commit,
30 h per week): at most 3 new kernels per day.

| day (UTC) | slots | arms | gate at end of day |
|---|---|---|---|
| 12-07 | 1 | rrf-nw (see section 5) | readout of #7-#10 by section 1 |
| 12-08 | 5 | 1. joint + ladder + T1 at the rank set by c; 2. rrf-nw2 (or rrf-nw if not yet in); 3. e160 0.526 clone (base Y, timestamp); 4. E4 by the h gate, else r3 if c >= 0.002; 5. free (repeat of #7 if S7 was off) | pattern P1-P8 fixed; rank and threshold fixed |
| 12-09 | 5 | 1. E4 (0.7) or W4-v; 2. Y + insert; 3. GLACIER-ft or E5 if passed offline; 4. bank-selected W4 arm; 5. free | E4 and W4 verdicts; bank read |
| 12-10 | 5 | 1. X + insert + ladder + T1 (candidate A); 2. Y + insert + best independent mechanism (candidate B); 3. E4 looser only on P4; 4. newest public frontier clone if it adds a signal; 5. free | STOP PROBING: no new mechanism is submitted after 12-10 23:59 |
| 12-11 | 5 | 1-2. A and B after fixes; 3. rebased A if the frontier moved; 4-5. free | W4 kill date; veto any candidate at base - 0.004 or worse |
| 12-12 | 5 | 1-2. second run of A and B (rerun variance; each within 0.002 of its first run); 3. frontier clone; 4-5. free | A and B named |
| 12-13 | 5 | fixes only; a late public notebook: clone it the hour it appears, append the insert cell, 2 slots | code freeze 20:00 UTC |
| 12-14 | 5 | before 10:00 UTC, failed re-runs only | select the two finals by hand by 20:00 UTC; verify the selection at 22:00 |

Planned use: about 23; reserve about 13 (re-runs, a late frontier jump, nondeterminism repeats).

## 4. Finals selection

Position: public 0.527 is inside silver (rank 109-163; silver 0.526 at rank 351). Gold needs +0.025 public
by 12-14, i.e. 6 rank-2 hits or 3 rank-1 hits net on 124 molecules: P about 0.03 to 0.05 unless h >= 3.

Three facts set the logic:
1. The silver line runs through the clone pile, and clones tie exactly on private. Ties go to the earlier
   submission; our #7 dates from 12-07, after most holders of 0.526 / 0.527. A plain clone therefore puts us
   at the BOTTOM of its mass. A clone has nothing to protect.
2. One private rank-2 hit (+0.0018) clears a whole mass; a failed insert costs about -0.0002 and lands just
   under the same mass, where the clone would sit anyway.
3. The public score of a candidate is one draw on 124 molecules. It vetoes (base - 0.004 or worse); it does
   not rank candidates. Differences under 0.004 are ignored.

| situation on 12-13 | Final A | Final B |
|---|---|---|
| default (c <= 0.001, any h) | X + joint insert at rank 2 + ladder + T1; rank 1 never touched | Y (other base) + same insert + one independent mechanism (W4-a if alive, else GLACIER-ft, else E4 strict) |
| h >= 2 and E4 arm not vetoed | as default | Y + insert + E4 (0.7) |
| h >= 3 and E4 arm >= +0.004 (gold ticket) | as default (silver floor) | X or Y + insert + E4 looser + fallback tier |
| c >= 0.002, h >= 1 | X + thresholded rank 2, rest at rank 3 | Y + rank-3 insert + independent mechanism |
| c >= 0.002, h = 0, r3 >= S7 - 0.001 | X + rank-3 insert | Y + rank-3 insert + independent mechanism |
| c >= 0.002, h = 0, r3 worse | X + VA at ranks 4-6 | Y + W4-a (if alive) or Y + VA at ranks 4-6 |
| a public notebook jumps the frontier by 0.003 or more with a new signal | new base + insert | kozykappa 0.527 + insert + mechanism (the stack we validated) |
| S7 base never reproduced | best reproducing base + insert | second reproducing base + insert |

Rules:
- X and Y are two different public bases (today kozykappa 0.527 and e160 0.526), so the finals do not fail
  together on the private sign of the last public knob. Never a nested pair A / A + E4.
- Rank-1 changes (E4, W4-a rank-1 release, W4-b, W4-v) live in Final B only.
- Each final is a COMPLETE scored run, repeated once, both runs within 0.002. Pending runs cannot be chosen.
- Select by hand; Kaggle's default picks the two best public scores, which is the selector we reject.
- Do not trade silver probability for gold: Final A is always floor-protected.

## 5. The 07:04 UTC slot today

1. rrf-nw is COMPLETE and its patch check passes (submission.csv before the fusion cell is byte-identical to
   the fork's): submit rrf-nw at 07:04. It is the only untested independent mechanism (the "other" of Final B)
   and has a one-shot veto rule.
2. rrf-nw is still running: HOLD, do not spend the slot on r3. Submit rrf-nw when it completes, up to
   20:00 UTC. r3 is nearly predictable from #8 and #9 (S_r3 = S7 + h x 0.0027 - c3) and is needed only when
   c >= 0.002, which is known in a few hours.
3. rrf-nw failed, or 20:00 UTC is reached: submit r3 (a slot must not expire unused).

## 6. Not verified

- Tie-break by submission time is the standard Kaggle rule; not checked in this competition's rules page.
- n_ins (about 60 public inserts) and the 45 class-3 weak molecules are models; no local file describes
  the hidden test.
- Scoring latency (4 to 8 h) is from #1-#6 and the PLAN; #7 was still pending after 3 h.
- The weekly GPU quota reset day was not checked.
