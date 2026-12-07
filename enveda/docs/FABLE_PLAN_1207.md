# Fable plan 2026-12-07: last 8 days on top of the 0.527 fork

Author: research/strategy lead (Fable). Written 2026-12-07. Deadline 2026-12-14 23:59 UTC.
Sources read: COMPETITION, PROGRESS (3, 4, 8, 11), KAGGLE_INTEL, R13_VA, the four notebooks in
`scratchpad/pub/` (markdown cells, the analog / VT-agreement / STRAT / e160 code cells), the
forum (60 newest topics pulled today through the project's read-only API route), the Code tab
sorted by score, and a short web pass on 2024-2026 de novo papers.

## 0. Three things to act on today

1. **Forum "External Data & Pretrained Models Disclosure" posts, "deadline Dec 7 23:59 UTC".**
   About 40 teams posted one since 12-05. The leader (Shehab Alshehabi, topic 765292) says no
   rule requires it and pjmathematician calls it agent-driven noise; I found no host statement
   that sets this deadline. I am NOT sure. The user should check the Rules tab today and decide;
   a five-line post (the 0.527 notebook's public inputs + COCONUT, LOTUS, NPAtlas, PubChem,
   PubChemLite + "rule-based one-step derivatives of those structures") costs nothing.
2. **The medal line is the fork mass.** 12-06: 0.526 was rank 167, the 350th score (silver, top
   5%) was 0.524, 156 teams tied at 0.526. Today 2 notebooks show 0.527 and 8 show 0.526. On
   the private board every clone of the same notebook gets the same score, so our private rank
   is decided by the SIGN of our private delta against that mass. +0.002 private jumps several
   hundred places; -0.002 drops as many. This sets the risk policy in section 4.
3. **The public board cannot confirm our gains.** One molecule from rank 2 to 1 is +0.004,
   a rank-2 hit +0.004, a rank-3 hit +0.0027; reruns vary by about 0.002. The board is a veto
   (a drop of 0.004 or more), not a selector. Offline evidence and mechanism decide.

## 1. Diagnosis

### 1.1 Where the 0.527 is

Rough decomposition (class shares from community probes; my fit, +-0.05 on each share):

| group | share | fork MRR in group | contribution | head-room |
|---|---|---|---|---|
| class 1 (library) | 0.16-0.20 | about 0.93 | 0.16 | under +0.005 |
| class 2 (PubChem / COCONUT) | 0.35-0.40 | about 0.80-0.85 | 0.31 | +0.03 in theory, isomer work at +0.001-0.002 per layer |
| class 3 (novel) | 0.40-0.50 | about 0.05-0.10 | 0.03-0.05 | +0.04 per 10 points of top-1 |

By stratum: the weak group (positive only, library_max < 0.825, no ExtLib change) held 0.127
of 0.500, and reversing its lists cost 0.121. So in the weak group about 15 public molecules
are right at rank 1 and almost none sit lower; the rest (about 50 public molecules if the weak
share is 0.55) are absent from the list. Those absent ones are mostly class 3.

### 1.2 What alexchilton's 230 submissions say

- 79 one-knob arms: 5 gained more than +0.002, 42 lost, the best was +0.006 (ExtLib TAU), the
  worst -0.047. Every gain above +0.002 since 0.495 was a NEW SIGNAL (APRIOR rank 1, NPX, VT
  tier, analog channel V66AG, ICE+GL fusion) or a guard on WHERE a signal acts (STRAT +0.003).
- Third scorers, margins, weights, family priors, reference priors: 0 to -0.006.
- Guards on guards do not add (KEEP1 on STRAT 0.523; AN2 + AS355 0.521 = either alone).
- Weak lists are not free real estate: filling ranks 2-9 with documented NPs or generated
  analogs cost 0.003-0.004 (omerfarukmerey). The public VT tier scored 0.000 in the weak group.
- All late rerankers are OFF in the weak group (STRAT). So nothing in the 0.527 chain works on
  class 3 in the weak group. The whole chain since 0.510 (+0.017) is class 1/2 isomer ordering
  plus class-3 inserts outside the weak group.

### 1.3 What separates 0.575 from 0.527

+0.048 is 6 public molecules at rank 1 or 12 at rank 2. The class-1 and class-2 groups do not
have that left at the rates public arms achieve. pjmathematician gained +0.047 in the week the
VT tier went public, so the leaders' edge is a recall lever that works where the public VT does
not: a generator of novel structures ranked well enough to reach ranks 1-2 in the weak group
(about 10-12% top-1 on class 3 would explain the whole gap), probably with a learned rank-1
decision. That is exactly what our VA family-completion signal is: n_seeds >= 2 cuts the
window from about 2,800 rows (public VT) to a median of 113 while keeping 74% of the reach.

### 1.4 Honest prior on VA transfer

Define tau = (reach on true class 3) / (reach on C3h). C3h says top-1 0.206 by n_seeds alone.
- For: the host describes the test as "hypothesised natural products" and "natural-product
  analogs", which is what one-edit completion of dense families enumerates.
- Against: the public VT tier (reach 0.435 on our C3h) put its top 25 into weak lists and got
  0.000. If those went into the tail, that only bounds tau below about 0.3; if they went high
  it bounds tau below 0.1. C3h truths are known NPs, biased to dense families.
- My central tau is 0.2 (range 0 to 0.5). With class 3 at 0.40 of molecules and 90% of it weak:
  about 45 public molecules, VA top-1 hits h = 45 x 0.206 x tau = 1.9 (0 to 4.6).

Private (about 275 molecules) has the same expectation per molecule with 1.5x less noise.
If class 3 is denser in the private split (forum speculation, unverified), VA is worth more
there. Nothing in the public chain can benefit from that; VA can.

## 2. Outside research (what is usable offline, T4, 9 h, public data)

| method | status / number | usable in 7 days? |
|---|---|---|
| MSNovelist | needs SIRIUS / CSI:FingerID fingerprints; 0% on MassSpecGym | no |
| DiffMS, MADGEN, MS-BART | MSG top-1 2.3 / 1.3 / 1.3%; DiffMS 131 s per spectrum | no |
| Test-time tuning (arXiv 2510.23746 v2) | MSG 3.2%, NPLIB1 12.9% top-1 | no (pretraining on simulated spectra) |
| CoRe-Gen (arXiv 2605.12980), MBGen (2602.01643) | NPLIB1 top-1 19.5% claimed | no (no vetted checkpoint, eligibility unclear) |
| FRIGID official | allowed by host; MSG 8-9% top-1; needs MIST fingerprints | only as a last-resort tail filler; not planned |
| ICEBERG 2.1 / GLACIER + jnliang V7/V9/V10/V11 | already in the fork for same-formula isomers | yes: score the VA shortlist (E4) |
| ModiFinder (JASMS 2024) | localises one modification by shifted vs unshifted peaks between a known compound's spectrum and its analog | yes, light version: seed-spectrum evidence (E3, E5) |
| Molecular-networking propagation | classic NP practice; public N-1c network rerank was +0.004 | yes: test-test edges (E5) |
| Fragmentation-tree formula (SIRIUS, MIST-CF) | window has about 4 formulas; the true formula owns most candidates | no gain expected |
| Forum, validation (764763, 764804) | rankers learn the class label when the answer source is constant within a validation set | applies to E4: validate on a mixed C2-NP + C3h set |

Conclusion: no published de novo model beats a family-completion tier for NP analogs within
our time. The plan is to rank and place VA candidates better, not to add a generator.

## 3. Experiments (ranked)

Base for all: the newest public notebook that reproduces on our account (today kozykappa
0.527), all cells unchanged, our cells appended. Every cell: time guard (skip if the session is
past 8.3 h), try/except that keeps submission.csv, validity asserts, 20-minute budget.

Notation: gains are public; private expectation is the same per molecule unless stated.

### E1. VA family-completion insert in the weak group + a displacement control (running)

- Mechanism: top n_seeds >= 2 row of the mass window goes into weak lists. Three arms on the
  same molecules: (a) rank 2, no threshold; (b) rank 3, no threshold; (c) CONTROL: a
  deliberately wrong structure (a VA row of another mass) at rank 2.
- Why the control: (a) - (c) = 0.5 x h / 125 exactly, so we read h (the true number of VA
  top-1 hits) to +-1 molecule, and (c) - base = the displacement cost, i.e. how many answers
  sit at weak ranks 2+. Every later decision (rank 2 vs 3, thresholds, rank-1 replacement,
  whether to stop) depends on h. One submission, large information.
- Expected: (a) +0.004 (-0.003 to +0.015); (b) +0.004 (-0.001 to +0.011); (c) -0.001 to -0.004.
- Risk: low; rank 1 never changes. Worst case is the displacement cost.
- Sketch: the appended cell of `make_va_insert.py` (dataset casmi-db-va-compact, 2.2M rows);
  seconds of runtime. Use the fork's own asymmetric window (-3.0 to +4.6 ppm) as a second
  variant offline: fewer rows, probably higher top-1.
- Offline kill: none needed (already measured 0.206). Stop the VA line only if h = 0 in the
  control comparison AND E2's offline check fails.

### E2. Joint VA score: family prior x our contrastive encoder (x public FPNet z)

- Mechanism: n_seeds alone ignores the spectrum. Score every window row (n_seeds >= 2; then a
  fallback to n_seeds = 1 rows when no such row exists) by
  `a log(n_seeds) + b rule_np_rate + c z(enc_bern) + d z(FPNet logit fit)`, z inside the window
  as vt_core does (pool-scale normalisation cost -0.117 in public; never do that).
  Our E1 encoder is the right likelihood: it is holdout-free on C3h, so the weights can be fit
  without the leak that the public FPNet / scorers have on train molecules.
- Expected: top-1 on C3h from 0.206 to about 0.26-0.30; public +0.002 over E1 (0 to +0.006);
  it also yields a calibrated p used by E4.
- Risk: runtime of the encoder's fp_mol (about 25 min CPU for the full path; only about 150
  rows per molecule here, so under 5 min). The encoder's timstof token must use tta.
- Sketch: finish the R13 pivot check now: fetch windows shards 0 and 1 (half of every set),
  `build_va.py pools` + `evalpools`; fit a 4-weight logistic by fold. Notebook: cell after E1's
  lookup, datasets casmi-encoder-models + casmi-code.
- Offline kill: joint top-1 on C3h (cross-fitted, shards 0 and 1) under 0.236 (less than +0.03
  over n_seeds alone) - then keep n_seeds ordering and skip the encoder.

### E3. VA as a third vote where the fork already acts on class 3 (non-weak)

- Mechanism: outside the weak group the fork has two class-3 channels: the VT tier (one margin
  insert) and the analog channel (LightGBM over edits of mass-shifted spectral neighbours),
  joined by the AGREE cell (`s += 0.5 (1 + clip(pred) / 3)`) and by AN2 (analog top-1 at rank
  2). Add the VA tier as an independent third opinion: (i) in AGREE, bonus
  `W2 x log2(n_seeds)` for VT or analog candidates whose ik14 is in VA-compact; (ii) AN2 picks
  the best analog candidate that is in VA-compact when one exists within pred - 1.0 of the top;
  (iii) VA-compact rows enter the VT window as extra rows with route prior from n_seeds.
  Three independent derivations (structure-family, spectral neighbour, fingerprint fit)
  agreeing is the kind of evidence that generalises.
- Expected: +0.002 (0 to +0.005). It touches the 45% of molecules E1 does not.
- Risk: low to medium; AGREE can change rank 1 through the VT merge rule (margin 1.5 stays).
- Sketch: edit two constants and about 30 lines in fork cells 34 (AGREE) and the AN2 cell;
  set lookup of 2.2M keys; no runtime cost.
- Offline kill: on C3h + C3e, the share of truths that are in VA-compact AND reachable by a
  train spectral neighbour edit. If the VA-compact hit rate among analog-channel top-5
  candidates that are wrong is over half the rate among right ones, the vote has no
  discrimination: drop it.

### E4. Rank-1 replacement in the weak group under strong agreement

- Mechanism: replacing is right when p_VA > p_fork. Weak-group fork rank 1 is right for about
  22% of molecules on average, but those are the class-2 molecules, where VA is always wrong,
  so a threshold on p_VA alone is anti-correlated with the truth. Require all of:
  1. family dominance: s1 >= 3 and s1 >= 2 x s2 (top row against the runner-up);
  2. spectrum agreement: the VA row is first among {fork top 5, VA top 5} by the mean of two
     independent z-scores (our encoder, public FPNet fit), and, time permitting, by the
     forward scorers (V9/V10 for speed; ICEBERG on at most 3 candidates per molecule);
  3. an unsupported fork leader: in `frozen_candidate_evidence.parquet` the leader is rank 1
     of at most one engine (main, engine 2, PubChem channel) and has a low documentation prior.
  Else the E1/E2 placement applies. Expect it to fire on 5-10% of weak molecules.
- Expected: +0.004 over E2 (-0.008 to +0.015). Each correct replacement is +0.004 over a
  rank-2 hit; each wrong one on a correct fork leader is -0.004.
- Risk: the highest in this plan; every public learned rank-1 model lost.
- Sketch: same cell as E2 with `VA_MODE = 'replace'`; forward scorers through the functions
  the VT cell already loads (`VT_CFG['NEURAL']`), 10-20 min GPU.
- Offline kill: build a MIXED validation set (C3h molecules where VA must win and C2-NP
  molecules where the DB truth must stay; mix 70/30 as in the weak group; the fork leader
  simulated by our R8 top-1). Precision of fired replacements under 0.45, or fewer than 3% of
  molecules fired: do not submit. Also gated by E1: needs h >= 2.

### E5. Transductive family completion: test-test edges

- Mechanism: the hidden test is about 400 NP-like molecules, plausibly families from the same
  extracts (the public network rerank N-1c already gained +0.004 from test-test structure).
  For each pair (A confident, B weak) whose neutral masses differ by a rule's mass delta and
  whose spectra match under modified cosine >= 0.6, the products of A's rank-1 structure
  under that rule are candidates for B with direct spectral evidence. Implement as (i) a
  feature for VA rows ("a seed of this row is the rank-1 answer of a networked test molecule")
  and (ii) pseudo-library entries appended to the analog channel's `lib` (test spectra of
  confident molecules labelled with their rank 1), so the public LightGBM ranks the edits.
- Expected: +0.002 (0 to +0.008); wide because the edge rate is unknown.
- Risk: medium (touches the analog channel input; wrong labels of A propagate).
- Sketch: `casmi.generate` rules on at most 400 structures: under 2 min. Pair search 400 x 400.
- Offline kill: on the 250 enveda-np-examples (same instrument), count pairs with a rule mass
  delta and modified cosine >= 0.6, and how often the rule product of A equals B. Under 5% of
  molecules with a correct edge: drop.

### E6. VA ladder and fallback tier

- Mechanism: after E2, place VA rows 2 and 3 at ranks 5 and 8 (top-5 reach 0.259 vs top-1
  0.206), and use n_seeds = 1 rows (full 86M tier, reach 0.586 vs 0.434) ranked by the E2
  score when no n_seeds >= 2 row is in the window, at rank 4 or lower.
- Expected: +0.001 (-0.001 to +0.003). Risk: low. Runtime: full tier is 2.3 GB, window about
  4,000 rows; 5-8 min.
- Offline kill: C3h MRR gain of the ladder over the single insert under +0.01 in-group.

### E7. Process: rebase, replicate, do not chase knobs

- Rebase daily on the best public notebook that adds a SIGNAL (new model or data), after one
  verbatim run on our account. Ignore public +0.001 knob notebooks after 12-10.
- Submit the plain base twice in total (noise of the wall-clock-dependent stages).
- Not planned: FRIGID / any new generator, more scorers in the fusion, weak-threshold tuning,
  our R8 ranker in the fork (board said -0.002), external libraries (0 on proxy).

Ranking by expected private gain per unit risk: E1 > E2 > E3 > E4 > E5 > E6. E4 has the
highest ceiling and is the "aggressive" final; E1 + E2 + E3 are the "conservative" final.

## 4. Submission schedule and finals

A scoring run takes 6.5 to 8 h, so there are about two feedback rounds per day. Last useful
submission: 12-14 about 10:00 UTC. 40 slots; the plan uses about 26 and keeps the rest.

| day (UTC) | submissions | gate |
|---|---|---|
| 12-07 | S1 plain 0.527 fork; S2 E1a (rank 2, no threshold); S3 E1c control; S4 E1b (rank 3) | start E2 offline check and E3 code |
| 12-08 | S5 E1 with the fork's asymmetric window; S6 E3 alone on the fork; S7 plain fork repeat | read h = (S2 - S3) x 250. h = 0 and E2 offline fails: VA line stops, go to "fallback finals" |
| 12-09 | S8 E2 (joint score, rank 2 or 3 by the control); S9 E2 + E3; S10 E5 if its offline check passed | E4 offline (mixed set) must be done today |
| 12-10 | S11 E4 on E2 + E3 (strict gate); S12 E4 looser gate; S13 E6 ladder | rebase decision on the public frontier |
| 12-11 | S14-S16 rebased conservative and aggressive stacks; one spare | veto anything 0.004 or more under its base |
| 12-12 | S17-S19 final candidates A and B, each submitted twice (rerun variance) | |
| 12-13 | S20-S22 fixes only; a late public notebook rebased if it adds a signal | freeze code 12-13 20:00 |
| 12-14 | S23-S24 before 10:00 UTC only if a candidate failed | select finals by 20:00 UTC |

Final two (Kaggle scores the better of the two on the private board):

- **Final A (conservative):** newest reproducing public base + E1/E2 insert below rank 1 +
  E3. Rank 1 is never changed by our code. Floor about base - 0.003; expectation +0.004 to
  +0.006 private.
- **Final B (aggressive):** Final A + E4 rank-1 replacement + E6 ladder. Expectation +0.008
  private, range -0.010 to +0.030. This is the ticket for a class-3-heavy private split.
- **Fallback rule (pre-registered):** if h = 0 from the control AND every VA arm is at or
  below base - 0.002, then Final A = the plain best public base (ties the mass, no downside)
  and Final B = the E1 rank-3 insert (cheapest lottery ticket on private class 3).
- Choose between variants by offline numbers and mechanism; use the public score only as a
  veto. Never pick a variant because it scored +0.001 to +0.003 higher on 125 molecules.
- Each final must be a submission whose own public score is within 0.002 of its expected
  value (proof that the wall-clock stages ran in that run).

## 5. What I am unsure about

1. tau (VA transfer to true class 3): 0 to 0.5. E1's control resolves it in one day.
2. The weak-group share on the hidden test (0.45 to 0.65) and the class-3 share; both scale
   every number above linearly.
3. Whether the Dec 7 disclosure post is required (section 0).
4. Eligibility of offline-enumerated tiers as "de novo" (host thread 761952 unanswered); the
   public VT tier has the same status, so the whole field shares the risk.
5. Whether a pending submission can be selected as a final; the schedule assumes it cannot.
6. E4's validation uses our R8 top-1 as a stand-in for the fork leader; the fork's real
   confidence on class 2 is not measurable offline.
