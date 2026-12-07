# Scoring-side strategy, 2026-12-07 (7.9 days left)

Scope: list composition, variant ensembling, the two finals, transduction, board probes. Chemistry
levers (VA insert E1-E6) are in `FABLE_PLAN_1207.md` and are not repeated; this note changes how
they should be placed, probed and selected.

Sources: the 0.527 notebook (all packed cells decoded, `vt_core.py` extracted), alexchilton's 230
submission log, `METRIC_NOTEBOOK.md`, `data/raw/test.parquet`, our 0.510-fork outputs.
Not available: a full-pipeline output of the 0.527 fork (its commit is a "fast commit": 12 real
lists, the rest padded with dummy alkanols), so list statistics below are from code reading plus
the real head of our 0.510-fork lists. Everything marked "model" is my assumption, not a measurement.

## 0. Unit table (use it for every decision)

| event on one molecule | public (125) | private (275) |
|---|---|---|
| rank 2 -> 1, or absent -> rank 2 | 0.0040 | 0.0018 |
| absent -> rank 1 | 0.0080 | 0.0036 |
| absent -> rank 3 | 0.0027 | 0.0012 |
| absent -> rank 10 / 25 | 0.0008 / 0.0003 | 0.0004 / 0.00015 |
| one tail slot freed above an answer at rank r | 1/(r(r-1)) / 125 | same / 275 |

Where the 0.527 sits (public, from ishankarnick's stratum probes, the reversal probe and the
`vt_core` comment "pipeline ranks >= 3 carry ~0.004 on the LB"):

| group | molecules (of 125) | rank 1 | rank 2 | ranks 3-25 | absent |
|---|---|---|---|---|---|
| weak (positive only, no library hit, about 55%) | about 69 | about 16 (0.127) | about 0 | about 0.001 in total | about 52 |
| non-weak | about 56 | about 44 (0.352) | about 10 (0.040) | about 0.004 | about 2 |

So about 60 answers are at rank 1, 10 at rank 2, the whole tail (ranks 3-25, 2,875 slots) holds
about 0.005, and about 54 answers (43%) are in no list. Two consequences drive this note:
1. The tail is almost empty of answers, so it is nearly free real estate in VALUE terms, but
   also nothing we do by reordering or de-duplicating existing tail content can pay.
2. Score moves only by (a) rank 2 -> 1 in the non-weak group (10 molecules, +0.040 ceiling) and
   (b) new correct structures for the 54 absent answers.

## 1. List composition

### 1.1 Wasted slots (duplicates under the metric key)

Code audit of the 0.527 chain:
- The base "K14 dedup and fill" stage (cells 13 and 18) uses the exact metric key
  (RemoveStereochemistry, then TautomerEnumerator.Canonicalize, then InChIKey[:14]) and backfills
  to 25 from scored outsiders and a 15 ppm LOTUS pool.
- `vt_core.merge` never inserts a candidate whose metric key is already in the list.
- Weaker keys exist in later cells: plain InChIKey14 without tautomer canonicalisation (NPX cell
  22, EX cell 24, UNIQ cell 21, the e160 fusion fallback), and tautomer-canonical without stereo
  removal (cell 17, analog cell 32). NPX, EX, UNIQ and the fusion only permute, so they cannot
  create duplicates. The analog AN2 insert and the formula-consensus overlay can, in the rare
  case where the inserted structure is a tautomer (or a stereo-dependent tautomer form) of a
  list member.
- Measured: in our 0.510-fork output, 400 lists x about 10 real candidates: 0 duplicates and 0
  unparsable SMILES under the exact metric key.

Estimate: under 0.05 wasted slots per list (under 20 of 10,000 slots), nearly all at ranks 2-4 of
the lists AN2 touches. Value of removing them: an answer below a duplicate at rank d moves up one
place; with 0.005 of total mass in ranks 3-25 the gain is at most 0.005 x 0.05 x (1/3) = under
0.0001. Verdict: not a lever. Still add the audit cell (R6) because it is free, cannot lower the
score, and guards against our own insert cells creating duplicates or short lists.

### 1.2 Is slot filling at ranks 10-25 worth anything?

Let q be the probability that a 16-slot hedge block contains the answer, spread evenly over ranks
10-25 (mean 1/r = 0.062). Gain = share x q x 0.062; cost = what the replaced slots held.

| hedge | where | q (model) | gain | cost | net public |
|---|---|---|---|---|---|
| VA rows 2-17 by n_seeds (tau 0.2) | weak (0.55) | 0.012 | +0.0004 | 0.0004 | about 0 |
| same, tau 0.5 | weak | 0.03 | +0.0010 | 0.0004 | +0.0006 |
| formula-diverse DB hedge (2nd and 3rd formula) | weak | 0.01 (only class-2 formula misses; class 3 is in no DB) | +0.0003 | 0.0004 | 0 |
| any hedge | non-weak | about 0.02 (2 absent of 56) | +0.0001 | up to 0.002 | negative |

Board evidence agrees: FORMULA hedge at rank 2 tied (C34), tier fill [3,12] tied, fill [2,10]
lost 0.005-0.013, tail union lost 0.003, tail rescue lost 0.001-0.006.
Verdict: ranks 10-25 are worth at most +0.001 and only with generated (non-DB) structures in the
weak group. The value is at ranks 2-5: one candidate with hit probability q at rank 2 is worth
q/2, at rank 10 q/10. A ladder of VA rows 2-5 at ranks 3-6 adds about 13% to the rank-2 insert
(top-5 reach 0.259 against top-1 0.206). Do the ladder (Fable E6), skip formula hedges.

Rank-1 economics for any insert: with fork rank 1 right with probability p and a new candidate
with q, rank-2 insertion gains q/2; replacement gains (q - p)/2 more. In the weak group the
average p is 16/69 = 0.23, so replacement pays only where q > p. A gate that finds weak molecules
with low p (no DB candidate fits, dense VA family) is worth more than a better q estimate.

## 2. Ensembling public variants

### 2.1 What the arm table says about noise

- Reruns of one notebook agree to 3 decimals in alexchilton's log (8 of 8 "this notebook" reruns
  match the page), except the wall-clock dependent dennis6886 notebook (0.515 against 0.497).
- 79 one-knob arms: 28 exact ties, 9 up, 42 down; knob gains of +0.001 to +0.002 did not add when
  stacked (KEEP1 on STRAT 0.523 against 0.524; AN2 + AS355 = either; Pair23 + lock = lock).
- A public +0.001 is 0.125 reciprocal-rank units: one molecule moving rank 3 -> 2, or less. Its
  sampling SD on 125 molecules is as large as the effect. Shrinkage estimate with prior knob
  effect N(0, 0.0015^2) and public noise SD 0.002: posterior mean of a +0.001 step is +0.0004,
  of a +0.002 step +0.0007, and P(true effect > 0) is 0.6 to 0.65.
- Steps that carry a mechanism generalise: STRAT (late rerankers can only hurt where the answer
  is at rank 1 or absent; this is a property of the weak group, not of the 125 molecules) and the
  four extra forward scorers (new signal, negative mode coverage). KEEP1, AS355 against H1N1, AN2
  share 0.5 against 1.0, TOP_NEIGHBOURS 8 against 12, fuse weights 0.75: coin flips on private.

### 2.2 Consensus list

Feasible in one notebook: all variants differ only in cells 34-38, which recombine cached scores
(the six-model fusion scores are computed once); each variant list costs seconds. Recipe: rank 1
by majority over variants (ties go to the STRAT + 6-scorer list), ranks 2-25 by mean reciprocal
rank, exact metric-key dedup.

Expected private effect against picking the public best: +0.0003 (-0.001 to +0.002). The variants
agree on rank 1 for all but a few molecules, their disagreements are coin flips, and a majority
of coin flips is a coin flip. What consensus does is reduce variance (SD of the private delta
against the newest clone mass from about 0.0015 to about 0.0009).

That is NOT what we want (see section 3): the medal line runs through the middle of the clone
pile, and a consensus list lands in the middle of the pile by construction. Verdict: do not spend
a final on consensus. Use the variants the other way round: as two different bases for the two
finals (R2).

## 3. The two finals

### 3.1 Structure of the private board

- 7,007 teams: gold = 24th, silver = 350th, bronze = 700th.
- 12-06: 123 teams above 0.526, 156 at 0.526, 350th = 0.524. By 12-14 the clone masses of the
  last three or four public frontiers (0.524 to about 0.53) will hold 400 to 700 teams.
- Above the pile on private: about 45 teams with a real edge, plus about 0.65 of the roughly 80
  teams at 0.527-0.535 (small real edges and tuned noise), plus tinkerers who got lucky: the top
  of the pile starts near rank 110-150 and the pile runs to rank 600-800.
- The silver line (350) therefore falls INSIDE the pile. The order of the masses inside the pile
  is set by the private sign of the last knob steps (section 2.1: coin flips), and the order
  inside one mass by float noise and, for exact ties, by submission time (earlier wins).
- A list that beats its base mass by one private rank-2 hit (+0.0018) clears that whole mass.
  Near the pile, +0.001 private is worth about 50 places (model: 400 independent teams within
  +-0.004).

So the objective is P(private delta against the best mass > about +0.001), not expected MRR.

### 3.2 The asymmetric bet

A candidate inserted BELOW rank 1 in weak lists has a floor: its loss is the displaced tail,
at most sum over answers at rank r >= 2 of 1/(r(r+1)), about 0.0001-0.0005 public, about
0.0002 private. Its gain is 0.5 x h / N. P(delta > 0) = P(h_private >= 1).

With h_pub ~ Poisson(mu), mu ~ Gamma(shape 0.8, mean 1.9) (Fable's 0 to 4.6 range) and private
exposure 2.2x:

| control-probe result (public hits h_pub) | P(h_private >= 1) | E[h_private] | E[private delta] |
|---|---|---|---|
| not yet known | 0.77 | 4.2 | +0.0076 |
| 0 | 0.53 | 1.2 | +0.0023 |
| 1 | 0.81 | 2.8 | +0.0051 |
| 2 | 0.93 | 4.3 | +0.0079 |
| 3 | 0.97 | 5.9 | +0.0107 |

Key point: even if the public probe reads h = 0, the insert still has a 53% chance of at least one
private hit, because private has 2.2x the molecules. Fable's pre-registered fallback ("h = 0:
Final A = plain clone") gives up most of that. A plain clone is the right final only if the
control arm shows a displacement cost of 0.002 or more.

### 3.3 Pair comparison (Monte Carlo, 6,000 draws, model)

Model: 45 strong teams; 80 teams at N(+0.002, 0.004) against mass X; masses X (newest, 200
teams), Y (previous frontier, 150, N(-0.001, 0.002)), Z (80, N(-0.003, 0.003)), W (100,
N(-0.005, 0.003)); 400 tinkerers N(-0.002, 0.004); within-mass cloud SD 0.0003; insert as in
3.2 with cost 0.0002; "other" = an independent small change N(+0.001, 0.003); E4 = rank-1
replacement (40% of hits promoted, 25% of about 6 fired molecules lose a correct rank 1).

| pair | P(silver) prior | h_pub = 0 | h_pub = 1 | h_pub = 2 | prior, masses 350/250 | prior, 800 tinkerers |
|---|---|---|---|---|---|---|
| clone X only | 0.38 | 0.39 | 0.39 | 0.39 | 0.25 | 0.08 |
| clone X + clone Y | 0.63 | 0.64 | 0.63 | 0.63 | 0.43 | 0.24 |
| clone X + (X + insert) | 0.87 | 0.74 | 0.90 | 0.96 | 0.83 | 0.79 |
| (X + insert) + (Y + insert) | 0.87 | 0.72 | 0.89 | 0.96 | 0.81 | 0.81 |
| (X + insert) + (X + insert + E4), nested | 0.82 | 0.63 | 0.85 | 0.94 | 0.78 | 0.78 |
| (X + insert) + (Y + insert + other) | 0.90 | 0.80 | 0.92 | 0.97 | 0.88 | 0.87 |

Bronze is 0.95-1.00 in every row except "clone only" with large masses (0.86).
Absolute numbers depend on the model; the ordering is robust across the scenarios:
1. Any final carrying the floor-protected insert is worth +0.4 to +0.5 in P(silver) over a clone.
2. A nested pair (Final B = Final A + E4) is the weakest deviating pair: both fail together.
3. The best pair puts the insert in both finals, on two DIFFERENT public bases, and adds a
   second, independent mechanism to one of them.
4. A pure clone as one final adds almost nothing once the other final has the insert (the
   insert's floor already is the clone minus 0.0002).

Gold (24th, public 0.540, +0.014 over the pile = 4 private rank-1 equivalents net): needs
h_private >= 8 at rank 2 or E4 with high precision; P about 0.03-0.05 under the prior. Do not
trade silver probability for it; E4 belongs in one final only if its mixed-set precision is
above 0.5 and only on top of the other base.

### 3.4 Recommended finals

- Final A: newest reproducing public base X + VA insert below rank 1 in weak lists (rank 2 if
  the control cost is under 0.001, else rank 3) + ladder rows at ranks 3-6 + audit cell. Rank 1
  never touched.
- Final B: a DIFFERENT base Y (the other large mass: today e160 0.526 or omerfarukmerey STRAT
  0.524 against kozykappa 0.527; on 12-13 the two newest signal-bearing notebooks) + the same
  insert + one independent mechanism (Fable E3 in the non-weak group, or E4 if validated).
- Tie-break hygiene: each final must be a scored submission of its own; submit base clones the
  day they appear (exact ties rank by submission time).
- Do not choose between A-like candidates by public score differences under 0.004.

## 4. Transduction across test molecules

Checked in `test.parquet` (visible, train-like; structure only, no tuning):
- Columns: ids, peaks, base_peak_intensity, adduct, ionization_mode, instrument_type (timsTOF
  for all 1,213 spectra), precursor_mz, collision energy (20 / 40 / 60 eV and a merged
  "20,40,60"). No retention time, no CCS, no acquisition date or order.
- `molecule_id` and `spectrum_id` are hex hashes and the file is sorted by molecule_id: the order
  carries no information.
- 400 molecules, 3.0 spectra each; 69% positive only, 7% negative only, 24% both; neutral
  masses 249-440 Da.
- Adduct pattern and missing adducts: already used (APRIOR, +0.004 with KEEP1 off; intensity
  term and censoring variants lost 0.002-0.007). Nothing left there.

Constraints between test molecules:
- Uniqueness of rank 1: already in the stack (UNIQ, cell 21), but it runs BEFORE the VT tier,
  the analog channel, AN2, the overlay and the fusion, all of which can create new rank-1
  collisions. A final collision audit is cheap: if two molecules share a rank-1 metric key,
  keep it for the one with the larger VT/analog/fusion margin and swap ranks 1 and 2 on the
  other only if that one is non-weak (in weak lists rank 2 holds nothing, so a swap there is
  pure loss when the collision was the right one). Expected: 0 to 3 collisions per 400,
  +0.000 to +0.001. Low priority; implement as part of R6 with a count in the log.
- Our own VA insert must respect it too: never insert the same VA structure for two test
  molecules; give it to the one with the higher n_seeds/score. This is a correctness rule, not
  a gain.
- Isomer pairs: 45 of 400 visible molecules (11%) have another test molecule within 2 ppm (31
  pairs). Two isobaric test molecules with different spectra are different structures; the only
  usable constraint is again rank-1 uniqueness. A joint assignment over shared candidate pools
  changes nothing unless both prefer the same candidate.
- One-edit pairs: counts of visible pairs at rule mass deltas (within 2 mDa): H2 72, CH2 54, CO
  51, H2O 44, O 39, C2H2O 35, C5H8 21. The visible set is train-like so the rate on the hidden
  NP set is unknown; this is Fable's E5 and is the only transductive idea with a real ceiling.
  Scoring note for E5: propagate only from non-weak molecules (rank-1 precision about 0.8) to
  weak ones, and place the product at rank 2-3, never rank 1: its hit probability is at most
  0.8 x edge precision and its errors are correlated with A's.
- "Class by exclusion": a weak molecule has no library match, so its answer is almost never a
  train-library structure; such candidates at weak rank 1 are probably wrong. But demoting them
  promotes rank 2, which holds nothing in the weak group. Gain about 0. Skip.

Verdict: no hidden structure in ids or metadata; transduction is worth at most +0.001 outside
E5.

## 5. Board probing (38 submissions left)

Rules of measurement: the board shows 3 decimals, so one difference of two scores has an error
of up to +-0.001 = +-0.25 hits at rank 2, +-0.4 at rank 3, +-0.125 at rank 1. Probe at rank 2.
The public/private extrapolation error (125 molecules) dominates everything else: a share
measured exactly on public is known to +-0.045 on private.

Ranked by information per submission:

1. Control-insert pair (Fable E1a + E1c, 2 submissions, running): h = (S_a - S_c) x 250 to
   +-0.25; displacement cost c = S_base - S_c. Feeds the table in 3.2 directly. Make the control
   structure unique per molecule and not in the list, same molecules, same rank.
2. Gate-precision pair for E4 (2 submissions, only if E4 is a candidate): on the fired set F
   only, (i) VA at rank 2: d1 x 125 = 0.5 h_F - c_F; (ii) VA at
   rank 1 with the fork leader at rank 2: d2 x 125 = h_F - 0.5 x_F, where x_F = correct fork
   leaders in F. Two numbers give h_F and x_F, i.e. the replacement precision h_F / (h_F + x_F)
   that no offline set can give.
3. Top-2 truncation of the base (1 submission): S_top2 = n1/125 + n2/250, so the tail mass is
   S_base - S_top2 to +-0.001. Together with a top-1 truncation (1 more; S = n1/125 exactly,
   an integer count) this fixes n1, n2 and the found share, hence the class-3 share:
   class 3 = absent share - class-2 misses + class-3 found, about 0.38-0.45 today. Worth 1
   submission (top-2) only if a tail lever (ladder beyond rank 6, hedges) is still on the table;
   otherwise skip.
4. Telemetry through the score (1 submission per statistic, optional, user decision): the
   notebook computes a statistic f in [0,1] on all 400 hidden molecules (weak share; share of
   weak molecules with an n_seeds >= 2 window row; E4 firing rate; number of late stages skipped
   by a time guard) and blanks the lists of a hash-selected fraction f of the molecules. Then
   S = S_base x (1 - f) +- 0.021, so f is read to +-0.04 in one submission. This is the only way
   to learn the weak share or VA coverage of the hidden set (the visible set is train-like).
   It is leaderboard probing of the same kind as the public stratum probes; check the rules
   before using it. Its decision value is lower than probe 1, which measures h directly.
5. Determinism (0 submissions): diff the 12 real lists of two commit runs of the same notebook;
   if they differ, clone masses are clouds, not exact ties, and submission time matters less.
6. Plain base repeat: 1 submission in total, not 2; the log shows 3-decimal reproducibility.

Not worth a submission: weak-threshold sweeps, fusion weights, any arm whose expected effect is
under 0.004 public (it cannot be told from 0).

Budget: probes 1, 2, 3 = 5 submissions; two bases cloned on arrival, about 6; candidates for
Finals A and B on two bases with one repeat each, about 10; reserve 17.

## 6. Recommendations ranked by expected private gain

| # | action | expected private effect | risk | cost |
|---|---|---|---|---|
| R1 | Put the floor-protected VA insert (below rank 1, weak lists) in BOTH finals, even if the public control reads h = 0 (unless displacement cost >= 0.002) | +0.002 to +0.008 MRR; P(silver) +0.4 against a clone | floor about -0.0002 | none beyond E1 |
| R2 | Build the two finals on two different public bases instead of a nested A / A+E4 pair | P(silver) +0.03 to +0.17 against the nested pair (model) | none | one extra notebook, 2-3 submissions |
| R3 | Decide rank 2 against rank 3 and the ladder from the control probe: rank 2 if c < 0.001; ladder VA rows 2-5 at ranks 3-6 | +13% on the insert gain (+0.0003 to +0.001) | low | part of E6 |
| R4 | One independent mechanism in Final B only (E3 in non-weak, or E4 if the gate-precision probe gives precision > 0.5) | +0.001 (E3) / -0.004 to +0.008 (E4) | medium, confined to one final | 2 probe submissions for E4 |
| R5 | Clone-submit each new signal-bearing public notebook the day it appears; select finals from scored runs only | tie-break order inside a mass; keeps the rebase option | none | about 1 submission per notebook |
| R6 | Final audit cell on every notebook: exact metric key, drop duplicates and unparsable SMILES, refill from the pre-insert tail, assert 25 unique keys, no VA structure given to two molecules, rank-1 collision count | 0 to +0.0003; protects our own insert cells | none (can only remove dead slots) | 30 lines, seconds |
| R7 | Do NOT spend a final on a Borda/majority consensus of public variants | +0.0003 mean, but lower variance, which lowers P(silver) | - | - |
| R8 | Do NOT fill ranks 10-25 with DB or formula-diverse hedges | 0 (+-0.0005) | displaces 0.0004 | - |

Audit cell sketch (R6), runs last, after STRAT and our insert:

```python
def mkey(s):                       # identical to the metric
    m = Chem.MolFromSmiles(s)
    if m is None: return None
    Chem.RemoveStereochemistry(m)
    return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]
for mid, lst in lists.items():
    seen, out = set(), []
    for s in lst + spare.get(mid, []):          # spare = entries pushed out by our insert
        k = mkey(s)
        if k is None or k in seen: continue
        seen.add(k); out.append(s)
        if len(out) == 25: break
    assert out and out[0] == lst[0]              # rank 1 is never changed here
    lists[mid] = out
# any exception: keep submission.csv unchanged
```

## 7. What I am unsure about

1. The pile model (mass sizes, 400 tinkerers, cloud width) is assumed; the ordering of pairs is
   stable under the variations I ran, the absolute P(silver) is not.
2. Whether clone masses tie exactly on private (deterministic lists) or form a cloud; probe 5
   answers it for free.
3. The Gamma prior on h comes from Fable's tau range; after the control probe use the table
   row, not the prior.
4. Duplicates were not measured on full 0.527 lists (no full local run exists); the bound is
   from code reading and from the head of the 0.510-fork lists.
5. The weak-group numbers (16 at rank 1, tail 0.001) are public probes by other teams at the
   0.509 to 0.524 stages, each with +-0.001 rounding; omerfarukmerey's -0.003 to -0.004 for
   filling weak ranks 2-9 is larger than the 0.001 the tail is said to hold, so either the tail
   holds up to 0.004 or reruns differ by 0.002. The control arm settles this.
