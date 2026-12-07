# Fable class-3 ideas, 2026-12-07 (7.9 days left)

Author: research lead (Fable). Scope: class-3 generation and ranking beyond `FABLE_PLAN_1207.md`
(E1-E7 are not repeated; where an idea touches one of them it says so).
All numbers marked "measured" were produced today on local data with the scripts in
`scripts/class3_probes/` (outputs go to `scripts/class3_probes/_out/`, create it first; run from
`enveda/`). Everything else is an estimate and is labelled as such.

## 0. Verdict in one page

Seven seed ideas plus five of my own were tested against data. Three survive as worth building:

| rank | idea | what was measured today | expected board gain (hidden 400) | build |
|---|---|---|---|---|
| 1 | T1. Test-anchored generation (TT-GEN): edit products of a networked test neighbour | np-examples mock: 19% of molecules sit on an edge (modified cosine >= 0.7 + edit-like mass delta), edge precision 0.83, the neighbour is a one-edit product in 52% of directed pairs, median 3-4 candidates in the mass window (VA window: 113) | +0.008 (0 to +0.020) | 1.5 days |
| 2 | T2. Decoration vocabulary (strip and redecorate), used only with an anchor | decorated truths (29.5% of C3h NP-OTHER): VA reach 0.22, decoration-family reach 0.55; a top-20 library analog shares the stripped core for 7.0% of C3h truths (NP-TIMS 23%), 5.3% (7.4%) beyond VA top-5; median 2 / 6 / 18 placements for 1 / 2 / 3 units | +0.003 (0 to +0.008), part of it inside T1 | 1 day |
| 3 | T3. Differential ranking of small anchored windows (shifted-peak site localisation + the fork's fragment scorers) | not measured; window size 3-4 measured, uniform top-1 0.16 | +0.003 (0 to +0.006), multiplies T1 and T2 | 1 day |

Killed by today's measurements (do not build):

- Global (unanchored) glycoside / ester assembly: the (core, decoration set) window is a median
  of 19,700 pairs; with family prior + core-ion evidence the true pair is top-1 for 2.7%
  (NP-TIMS 8.9%) and top-5 for 17.7% (33%) of the molecules it can reach, before the placement
  choice. Final top-1 would be about 1%.
- Pseudo-MS3 aglycone library search as a stand-alone channel: fires (cosine >= 0.7) on 11% of
  decorated truths and names the exact core in 27% of fires: 2.1% of decorated NP-OTHER truths
  (7.2% NP-TIMS), i.e. 0.6% to 2% of all molecules before placement.
- Formula-first: knowing the true formula shrinks the VA window from a median of 118 to 56 rows
  (2.1x); the majority formula of the window is already the true one for 67.5% of molecules.
- Style prior from the 250 np-examples as a ranking term (public NPF arms scored 0 to -0.003).
- Unanchored scaffold + substituent recombination: reach is fine (0.42-0.46 on a one-third
  index) but the window is 2 to 3 x 10^5 pairs.

The main new fact: Enveda's measured NP collection is family-clustered far beyond chance
(section 1.2), and family members measured on the same instrument are detectable with high
precision. A test-internal anchor replaces the weakest assumption of the VA line (that C3h
family density transfers to real novel molecules, the factor tau of `FABLE_PLAN_1207.md` 1.4)
with evidence that is in the test itself.

## 1. What class 3 probably is (evidence, with confidence)

### 1.1 Provenance

- A press-release summary found by web search (Business Wire, 2026-09-15; the page itself
  returned 403 to me, so this is second-hand): the test set was generated "on the isolation and
  profiling platforms" Enveda built for drug discovery, about 400 molecules, unpublished
  spectra. The competition page lists "confirmed natural products, hypothesised natural
  products, natural-product analogs, and synthetic molecules that might plausibly occur in
  nature".
- My reading (not verified): class 3 is a mix of (a) unpublished isolates from natural
  extracts and (b) in-house analogs of NP leads. Both kinds come in series: several congeners
  from one extract, or several analogs of one lead. I give 70% to "most class-3 molecules have
  a structural relative inside the test".
- Counter-hypothesis kept open: class 3 is NP-like catalogue compounds absent from PubChem
  (2.7% of enveda-180 structures, 4,952, are not in PubChem; measured). Their NP-likeness is
  low (mean score -1.2), so I give this under 20% for the NP-like test. T1 covers it anyway if
  the MMP vocabulary of T2 is included (section 4.3).

### 1.2 Family density of Enveda's collection (measured, `tt.py`, `tt2.py`)

Among the 250 enveda-np-examples structures ("closest to test"):

| quantity | np-examples | 250 random train NPs |
|---|---|---|
| nearest neighbour inside the set, Morgan-2 Tanimoto >= 0.5 | 44.4% | 13.2% |
| >= 0.6 | 34.8% | 5.2% |
| >= 0.7 | 19.2% | 4.0% |

72 of 250 (29%) are in a pair with Tanimoto >= 0.45 and an edit-like mass difference (CH2, O,
H2, H2O, CO, CH2O, C2H2O, hexose, deoxyhexose, pentose) or equal mass. The set is 3.4 to 6.7
times more clustered than a random NP sample of the same size. If the hidden test was drawn
the same way, a third or more of its molecules have a close relative in the test.

### 1.3 Composition (measured, `a1.py`, `a2.py`)

| set | glycoside | >= 2 sugars | acyclic ester | N-containing | median mass |
|---|---|---|---|---|---|
| np-examples (250) | 12.4% | 5.2% | 30.8% | 47.2% | 354 |
| C3h NP-OTHER truths (2,922) | 11.5% | 4.6% | 27.7% | - | - |
| NP tier, no PubChem CID (sample 3,000) | 8.0% | 4.1% | 29.1% | - | 422 |
| NP tier, with CID (sample 3,000) | 6.2% | 2.7% | 32.5% | - | 316 |

So about 12% of test-like molecules are glycosides and about 30% carry an acyclic ester; a
"decorated" molecule (ester or glycoside by the cutter in `deco.py`) is 28 to 30% of each set.
Glycosides are 38% of the np-examples above 450 Da (23 of 61) and none of the 46 below 250 Da.
In absolute terms: about 180 class-3 molecules in the hidden test, so about 22 glycosides and
about 53 decorated molecules (public third: 7 and 16).

### 1.4 Where the VA tier is blind (measured, `a2.py`, C3h, n_seeds >= 2 window, top 25)

| stratum (NP-OTHER) | n | VA reach | VA top-1 |
|---|---|---|---|
| no sugar | 2,587 | 0.332 | 0.196 |
| 1 sugar | 200 | 0.395 | 0.228 |
| 2 sugars | 83 | 0.084 | 0.012 |
| 3+ sugars | 52 | 0.077 | 0.019 |
| 0 esters | 2,112 | 0.371 | 0.228 |
| 1 ester | 550 | 0.245 | 0.114 |
| 2 esters | 179 | 0.123 | 0.045 |
| mass <= 250 | 457 | 0.663 | 0.466 |
| 250-350 | 985 | 0.382 | 0.222 |
| 350-450 | 642 | 0.223 | 0.103 |
| 450-600 | 509 | 0.175 | 0.092 |
| > 600 | 329 | 0.119 | 0.035 |

The aglycone of a C3h glycoside truth is a known NP-tier structure for 74% (NP-OTHER) and 94%
(NP-TIMS) of glycosides. The one-edit tier fails on multiply decorated and heavy molecules,
which is where novel isolates concentrate (no-CID NPs are 106 Da heavier at the median).

## 2. T1. Test-anchored generation (TT-GEN)

Relation to the old plan: E5 of `FABLE_PLAN_1207.md` proposed test-test edges as a feature and
as pseudo-library rows for the public analog LightGBM, valued +0.002 "because the edge rate is
unknown". Today's measurement gives the edge rate, the precision, the reach and the window, and
they are good enough to make this the first build, as its own generator and ranker instead of
a feature of another channel.

### 2.1 Mechanism

1. Network. For every pair of test molecules (A, B) with the same polarity, compute the best
   modified cosine over their spectrum pairs (same adduct; [M+NH4]+ against [M+H]+ after
   removing NH3 from the precursor shift; sqrt intensities, 0.01 Da, at least 4 matched peaks).
   Keep an edge when cosine >= 0.7 and the neutral-mass difference matches a delta of the edit
   vocabulary within 4 mDa: the 107 VA rules, the decoration units of T2, sums of two of them,
   and 0 (isomers).
2. Anchored candidates. For an edge (A, B) and each of A's top-K structures (K = 3, weights
   from the fork's rank), enumerate the edit products whose mass is B's mass within the
   window: `va.seed_products` (one edit), then T2 redecoration and the two-step paths of
   `generate._paths` when the delta is composite. Measured window: median 3 products of A at
   B's mass, 4 when the truth is among them.
3. Pair consistency (new). Do the same in the other direction and keep the structure pairs
   (cA, cB) that are edit-related with the observed delta, where cA comes from A's candidate
   list and cB from B's list plus the anchored products. A pair in which cA is already in A's
   top 5 and cB is already a DB candidate of B is class-2 evidence for both (promote both).
   A pair in which cB exists only as a product is a class-3 proposal for B. This works when
   neither end is confidently identified, which the rank-1-only version cannot do.
4. Ranking inside the window: product prior (in VA-compact with n_seeds >= 2, rule NP rate,
   number of anchors that propose it) + T3 differential score + edge cosine x anchor weight.
5. Placement (B's list):
   - any anchored product that is a PubChem / NP-tier structure goes first among the anchored
     ones (a related known compound is more likely than a novel one);
   - rank 1 when all hold: the anchor is confident (library_max >= 0.825 or a negative-mode
     spectrum, i.e. outside the weak group, and A's rank 1 is the structure that produced the
     candidate), edge cosine >= 0.8, the candidate is the top anchored product by a margin, and
     B is in the weak group or B's own rank 1 has no edit relation to A's rank 1;
   - otherwise rank 2 (rank 3 if E1's control probe shows a displacement cost).
6. Second round: accepted B structures become anchors for their own neighbours (one more hop
   only).

Why it should transfer where the public VT tier scored 0.000 in the weak group: the public
tier ranks 2,800 rows by a fingerprint fit; this ranks 3 to 4 rows chosen by same-instrument
spectral evidence that a specific identified molecule is one edit away.

### 2.2 What is measured (np-examples mock, 250 molecules, 599 query spectra)

| quantity | value |
|---|---|
| molecule pairs with a same-adduct spectrum pair | 6,196 |
| pairs with cosine >= 0.7 | 73, of which structurally related (Tanimoto >= 0.45) 49% |
| pairs with cosine >= 0.7 and an edit-like delta | 29, related 82.8%, median Tanimoto 0.67 |
| molecules on such an edge | 47 of 250 (18.8%) |
| same at cosine >= 0.6 / 0.8 | 45 pairs, precision 0.644, 64 molecules / 21 pairs, 0.905, 33 molecules |
| recall of related edit pairs at cosine >= 0.7 | 0.533 (0.644 at 0.6) |
| directed pairs (cosine >= 0.7) where B is a one-edit product of A | 0.517 (0.389 at 0.6) |
| products of A inside B's 10 ppm window | median 3 (4 among hits) |
| top-1 if the window were ranked at random | 0.158 |

Caveats: (i) the np-examples are purchased standards, all known; isolation series may be
denser or sparser; (ii) the mock had 2.4 query spectra per molecule, the test has about 3.75,
so more adduct overlap and more edges; (iii) the delta list of the mock had 15 entries, the
real vocabulary is larger, which raises recall and lowers precision; (iv) anchor identities
were the truth here (oracle).

### 2.3 Offline validation and kill thresholds

Mock sets (all on timsTOF spectra, built with `make_splits`-style masks):
- M1: the 250 np-examples with all 1,184 spectra.
- M2: series from enveda-180 as a stress test for substituent-swap families: 20 random
  "tests" of 400 molecules, each seeded with 150 molecules and filled with their nearest
  enveda-180 neighbours so that the within-set density matches 1.2 (44% with a neighbour at
  Tanimoto >= 0.5).
- For each molecule B in turn: treat B as class 3 (remove B and its Tanimoto >= 0.75
  neighbours from all tiers and from the library, C3h rule), keep the other molecules with
  the identity the pipeline gives them. Two anchor modes: oracle (truth) and pipeline (R8 /
  fork rank 1 on the masked data, `results_v2_*.parquet` or a fork run on the mock parquet).

Metrics, over ALL mock molecules (not only networked ones):
- H1 = share with the truth at rank 1 of the TT list; H3 = share with the truth in its top 3;
- P1 = precision of molecules where the rank-1 rule of 2.1 step 5 fires;
- D = share of molecules whose correct DB answer would be displaced from rank 1 when B is
  left unmasked (class-2 safety).

Kill / go:
- oracle anchors: H3 < 0.04 on M1: stop (today's numbers imply about 0.19 x 0.52 x 0.8 = 0.08);
- pipeline anchors: H1 < 0.015 on M1: do not submit; 0.015 to 0.03: rank-2 insert only;
- P1 < 0.45 or D > 0.01: no rank-1 replacement, rank 2 only;
- edge precision (Tanimoto >= 0.45) under 0.7 with the full delta vocabulary: raise the cosine
  threshold to 0.8 or cut the vocabulary to deltas with at least 5 matched shifted peaks.

### 2.4 Expected value (estimate)

Class-3 molecule B: edge to some A 0.19 (0.05 to 0.30); A's structure correct among its
top 3 about 0.45 (class mix 16 / 38 / 46 with rank-1 rates 0.93 / 0.8 / 0.07; pair consistency
should raise this toward 0.6); truth among the anchored products 0.52 one-edit, about 0.62
with T2; top-1 in a 3 to 4 row window with T3 about 0.4 (0.16 at random), top-3 about 0.8.

- class-3 top-1 = 0.19 x 0.45 x 0.62 x 0.4 = 2.1% (0 to 6%); top-3 = 4.2%.
- hidden test: 180 x 0.021 = 3.8 molecules at rank 1 if placed there (+0.0095), +0.005 at
  rank 2. Class-2 side effect (wrong fork leader replaced by an edge-consistent DB candidate):
  about 0.8 molecule, +0.002, partly taken already by the public N-1c rerank.
- central +0.008 on the full board, range 0 to +0.020. Public third: about 1.2 molecules,
  +0.010 +- 0.010, i.e. not readable on the public board; decide on the mock.
- The gain is independent of tau. If the test has no families the cell changes nothing.

### 2.5 Runtime (9 h notebook)

Network: 400 molecules, about 1,500 spectra, under 80,000 molecule pairs: 1 to 2 minutes CPU.
Edit enumeration: at most 400 x 3 anchor structures x 0.5 s = 10 minutes on one core, 3
minutes on 4. Ranking: seconds (T3 fragmenter: about 1 minute). Total under 15 minutes, CPU
only, appended after the fork's last cell with the usual time guard.

### 2.6 Implementation sketch

- `src/casmi/ttgen.py` (new): `network(test_df) -> edges` (port `modcos` from
  `scripts/class3_probes/tt.py`, vectorise with numpy), `delta_vocab()` (rule deltas from
  `va.va_rules()`, T2 units, pair sums), `anchored_products(smiles, target_mass)` (wraps
  `va.seed_products` + T2 + `generate._paths`), `pair_consistency(listA, listB, delta)`,
  `rank_window(...)`, `place(...)`.
- Inputs in the notebook: the fork's `submission.csv` before our cell (top 25 per molecule),
  `frozen_candidate_evidence.parquet` for anchor confidence, test.parquet, dataset casmi-code
  (rules), casmi-db-va-compact (n_seeds lookup), PubChem / NP key sets already attached for
  the in-DB test.
- `scripts/eval_ttgen.py` (new): builds M1 / M2, runs both anchor modes, writes
  `data/processed/validation/ttgen_mock.json` with H1, H3, P1, D by threshold.
- Steps: day 1 morning network + oracle mock (go / kill by noon); afternoon pair consistency
  and placement; day 2 notebook cell + pipeline-anchor mock; submit one rank-2 variant, then
  the rank-1 variant if P1 passes.

## 3. T2. Decoration vocabulary: strip and redecorate (anchored only)

Covers seeds 1 (glycoside / ester assembly), 2 (two-edit completion) and 3 (scaffold plus
substituent) in the only form that survived measurement.

### 3.1 Mechanism

- Decompose every NP-tier structure by cutting acyclic ester C(=O)-O bonds and O-glycosidic
  bonds (`scripts/class3_probes/deco.py`: `decompose(smiles) -> core, n_sites, units`). Result
  on COCONUT + LOTUS + NPAtlas (507k structures): 184,019 decorated structures, 75,855 distinct
  cores, 16,780 cores with two or more members; 3,555 unit multisets seen at least 5 times
  cover 78% of decorated structures. Top units: acetyl, methyl ester, hexose, deoxyhexose,
  benzoyl, angeloyl / tigloyl (one stereo-free key), isobutyryl, galloyl, isovaleryl, pentose,
  cinnamoyl, hexuronic acid. Stereo-free scoring collapses glucose / galactose / mannose and
  angelate / tiglate, so unit identity is mostly settled by mass.
- Redecorate an ANCHOR (a test neighbour's structure from T1, or a top-20 library analog from
  the fork's analog channel): strip its units, then attach the unit multiset D that explains
  the mass difference to the query on the core's free O sites (hydroxyl, carboxyl, sugar
  hydroxyls for chains). Unit moves allowed: add, remove, swap, move.
- Priors for placement: per-core-family site frequency (site id = canonical rank of the core
  atom with `breakTies=False`, counted over family members), global linkage frequencies for
  sugar chains (1->2 and 1->6 dominate in flavonoid diglycosides; 3-O / 28-O for triterpenoid
  saponins; literature in section 8), unit frequency.
- Spectrum evidence used only to confirm D: neutral losses from the precursor (hexose
  162.0528, deoxyhexose 146.0579, pentose 132.0423, hexuronic 176.0321, malonyl 86.0004,
  acetyl 42.0106 or acetic acid 60.0211, C5H8O2 100.0524, C4H8O2 88.0524, benzoic 122.0368,
  coumaroyl 146.0368, caffeoyl 162.0317, feruloyl 176.0473, galloyl 152.0110) and the core
  ion (core + H, minus n H2O, or core - H). Measured sensitivity of the core ion at 2% of
  base peak: 47.5%. Crude loss detection from the precursor alone: recall 0.38 on glycosides,
  precision 0.29 for one unit, 0.67 for two or more (`a4.py`): too noisy to drive
  generation, good enough to veto a D with no supporting loss when a negative or high-energy
  spectrum exists.

### 3.2 Measured (C3h mask, `deco_eval.py`, `deco_win2.py`, last probe in section 9)

| quantity | NP-OTHER | NP-TIMS |
|---|---|---|
| decorated truths | 29.5% | 28.3% |
| VA (n_seeds >= 2, top 25) reach among decorated | 0.220 | 0.522 |
| decoration-family reach among decorated (unmasked family member or bare core known, units in vocabulary) | 0.550 | 0.696 |
| reach added over VA, share of all molecules | +11.8 points | +8.6 points |
| placements given the right core and units, median for 1 / 2 / 3 units | 2 / 6 / 18 | 2 / 7 / 3 |
| unanchored: (core, unit set) pairs in the 10 ppm window, median (both sets pooled) | 19,677 (5,480 cores) | pooled |
| unanchored: true pair top-1 / top-5 with prior + core ion | 0.027 / 0.177 | 0.089 / 0.333 |
| a top-20 library analog shares the stripped core (C3h-masked hits) | 7.0% of molecules | 23.0% |
| of these, truth not in VA top-5 | 5.3% of molecules | 7.4% |
| family member has train spectra, among reached | 62% | 83% |

Reading: the vocabulary reaches 2.5 times more decorated truths than one-edit completion, but
only an anchor makes the window small. With a library anchor it adds 5 to 7 points of reach
beyond what VA already ranks in its top 5; with a test anchor it raises T1's reach.

### 3.3 Validation and kill thresholds

- Cell: C3h (NP-TIMS 250 + NP-OTHER 3,000), anchors = `valpack/analogs_*.parquet` top 20,
  masked. Candidates = redecorations of each anchor at the query mass.
- Metrics: reach R (truth among candidates), window size, MRR and top-1 over all molecules for
  the list "anchored DECO products ranked by anchor similarity x site prior".
- Kill: R - (VA top-5 reach) < 0.03 of all molecules, or median window > 40, or top-1 gain
  over the VA-only list < 0.008 of all molecules (about 1.5 class-3 molecules of 180 before
  transfer). Today: R gain 0.053 / 0.074 by the core test, window not yet enumerated.
- Leak check: the family site prior must be built without the truth and without its masked
  neighbours (recount per molecule, as `calib.json` does for n_seeds).

### 3.4 Expected value (estimate)

Library-anchored: 0.053 new reach x top-1 0.25 x transfer 0.4 = 0.5% of class 3, about 1
molecule, +0.002 to +0.003 on the board at rank 1 to 2. Inside T1: reach 0.52 -> about 0.62
(counted in 2.4). Together +0.003 (0 to +0.008).

### 3.5 Runtime and sketch

- Offline: `scripts/build_deco.py` (new, from `deco_run.py`): cores table (core key, mass,
  family size, per-site unit counts), unit table (SMILES with attachment, delta mass,
  frequency). About 6 minutes on one core, under 20 MB as parquet; dataset `casmi-deco`.
- Notebook: `casmi/deco.py::redecorate(anchor_smiles, target_mass, units, max_units=3)` with
  RDKit reaction SMARTS per unit class (O-acylation, O-glycosylation with the unit's own
  anomeric carbon, methyl ester); at most 20 anchors x under 50 products per molecule; under 5
  minutes for 400 molecules.
- Wiring: (i) T1 step 2; (ii) the fork's analog channel: append DECO products to the rows the
  LightGBM scores (its features are edit-agnostic: neighbour similarity, product fingerprint
  fit), or simpler and safer, a separate insert at rank 2 / 3 outside the weak group under the
  AN2 rule.

## 4. T3. Differential ranking of anchored windows

### 4.1 Mechanism

For an anchor A with spectrum S_A (a test spectrum in T1, a train spectrum for library
anchors) and a query B with S_B and delta d:
- annotate S_A peaks with substructures of A using the MetFrag-lite fragmenter we already
  have (1-2 bond cuts, H shifts -2..+3, 5 mDa);
- classify each matched peak of S_A as unshifted (also in S_B), shifted (present at m/z + d in
  S_B) or lost;
- for each candidate product (an edit site or unit placement on A), the score is the
  log-likelihood that fragments containing the site are shifted and fragments without it are
  not (ModiFinder's idea, JASMS 2024, reduced to a Bernoulli model with two rates fitted on
  the mock);
- add the fork's fast structure-level scorers (V9 / V10) and, for windows of at most 10,
  ICEBERG / GLACIER cosine between the simulated candidate spectrum and S_B. Caveat from
  forum measurements: ICEBERG gains vanish on structures outside MassSpecGym, so it gets a low
  weight and is never the only evidence.

### 4.2 Validation and kill

- Data: every directed pair of M1 / M2 (section 2.3) and every C3h molecule with a library
  anchor from T2 where the truth is among the anchored products.
- Metric: top-1 and MRR of the truth inside the anchored window against two baselines: random
  order (0.158 on M1) and prior only (n_seeds / site frequency).
- Kill: top-1 gain over the prior-only order under +0.10 absolute on M2 (thousands of pairs,
  tight interval), or no gain on M1: ship the prior-only order.

### 4.3 Expected value, runtime, sketch

- Estimate: window top-1 0.25 -> 0.40, which is the 0.4 assumed in 2.4 and 3.4; worth about
  +0.003 on the board across T1 and T2.
- Runtime: fragment annotation of at most 400 anchors, about 1 minute CPU; ICEBERG on at most
  2,000 candidates if the fork's GPU cell functions are reused, 10 to 20 minutes, optional.
- Files: `src/casmi/shiftloc.py` (new, about 150 lines on top of `casmi.fragments`),
  `scripts/eval_shiftloc.py`.
- Hedge for analog series: add an MMP substituent-swap vocabulary to the anchored generator
  (single acyclic cut, R group of at most 14 heavy atoms, top 5,000 R groups;
  `scripts/class3_probes/mmp_build.py`). Measured on a one-third index, truth removed only:
  reach 0.46 (NP-OTHER), 0.64 (NP-TIMS), 0.50 for the 4,952 enveda-180 structures absent from
  PubChem; unanchored window 65,000 to 100,000 pairs on the one-third index, so anchored use
  only (an anchor has about 9 cuts and 1 to 3 R groups per cut inside the mass window).

## 5. The seven seeds, each judged

### Seed 1. Spectrum-guided glycoside / ester assembly

- Mechanism as proposed: find the aglycone ion and the unit losses, fetch aglycones of that
  mass, enumerate attachments, rank by family priors.
- Share of molecules: glycosides 12.4% of np-examples (38% above 450 Da), acyclic esters
  30.8%, decorated 28 to 30% (section 1.3).
- Measured: reach is good (0.55 of decorated C3h truths, aglycone known for 74 to 94% of
  glycosides) and the placement space is small (median 2 / 6 / 18), but the aglycone cannot be
  identified from mass + core ion alone: 5,480 candidate cores per query, true (core, units)
  pair top-1 2.7%, top-5 17.7% (NP-TIMS 8.9% / 33.3%); core ion visible for 47.5%.
- Variant tested: pseudo-MS3 (search the library with the candidate aglycone ion as precursor
  and the peaks below it, `ms3.py`): 42.6% of decorated truths get any hit; best cosine >= 0.7
  for 11%; exact core in 27% of those (34% same family). Correct and fired: 2.1% of decorated
  NP-OTHER truths, 7.2% NP-TIMS.
- Verdict: KILL as a global generator (expected class-3 top-1 about 1%, under any useful
  threshold). KEEP the decomposition as the vocabulary of T2. The pseudo-MS3 hit is a cheap
  extra anchor source for T2 on timsTOF data (0.5 day, expected under +0.001; build only if
  T2 passes and time remains).
- Kill threshold that was applied: pair-level top-5 under 0.5 at a window above 1,000.

### Seed 2. Two-edit family completion with neutral-loss constraints

- Known: GEN (two edits from 20 analog seeds) reaches 0.232 of C3h with an MRR ceiling of
  0.174; the unanchored two-edit space is about 100 times the VA tier.
- Verdict: only inside T1 / T2, where the delta between anchor and query fixes the edit pair
  (composite deltas) and the window stays small. No separate build.
- Validation: in the T1 mock, count directed pairs whose truth needs exactly two edits
  (today: 48% of cosine >= 0.7 pairs are not one-edit products; inspect which become reachable
  with two edits or a unit swap). Kill the two-edit path if it adds under 0.08 reach or
  triples the window.

### Seed 3. Scaffold plus substituent recombination

- Measured as MMP single-cut recombination (section 4.3): reach fine, window 2 to 3 x 10^5
  for the full index. Element-graph variant (same heavy-atom graph as a known NP, bond orders
  free, `skel.py`): 24.5% of C3h NP-OTHER truths (59.8% NP-TIMS) have an unmasked known NP with
  the same graph; 9.5 points (10.7) are not in the VA n_seeds >= 2 top 25.
- Verdict: KILL unanchored. Two cheap uses survive: (i) MMP swaps as T1 / T2 vocabulary;
  (ii) "graph-conserving" as a prior feature for VA rows with n_seeds = 1 (section 6, X1).

### Seed 4. Formula-first

- Measured (`a3.py`, 1,200 C3h molecules, VA n_seeds >= 2 rows, 10 ppm): window median 118
  rows, 3 formulas (2 at 5 ppm); rows with the true formula: median 56; the true formula is
  present for 85.6% and is the most frequent formula for 67.5%.
- Verdict: KILL as a project. A perfect formula oracle halves the window; a real formula
  caller is right less often than the window majority at these masses, and the public forum
  measured formula-level evidence at AUC 0.500 for isomer choice. Expected gain under +0.001.
- The exact delta formula of an edge (T1) is free and is used there.

### Seed 5. The 250 np-examples as a style prior

- Is the test from the same pipeline? Consistent: median mass 354 vs 348 for the test, same
  instrument, same ten adducts. Not provable.
- Use that works: (i) the within-set family density (section 1.2) is the basis of T1;
  (ii) M1 is the only same-instrument NP mock we have; (iii) composition weights for the edit
  vocabulary.
- Use that does not work: a family or taxonomy prior on candidates (public NPF 0 to -0.003;
  LOTUS taxonomy prior 0.000 in the weak group).
- Warning for any mock built on them: all 250 are in other libraries and 99.2% in PubChem;
  VA top-1 on them is 0.55 against 0.19 on NP-OTHER. Always report NP-OTHER next to NP-TIMS.
- One open fact worth a probe: 89.2% of np-examples molecules have a negative-mode spectrum
  (enveda-180: 41.1%). If the hidden weak group (positive only) is as large as the old plan
  assumes, the test is measured or composed differently from the np-examples. A notebook-side
  count cannot be read out, so this stays unknown; do not build on it.

### Seed 6. Test-test transduction

- This is T1. Measured edge coverage 18.8%, precision 0.83, one-edit reach 0.52, window 3 to 4.

### Seed 7. Ranking with the fork's forward models

- ICEBERG / GLACIER on a 113-row VA window costs 20 to 40 GPU minutes for the weak group and,
  by the forum's own measurement, adds about nothing on structures outside MassSpecGym; the
  old plan's E4 already uses them on at most 3 candidates.
- Verdict: use only inside T3 on windows of at most 10 rows, low weight, behind the
  differential score. Validation and kill are those of T3.

## 6. Smaller additions (0.5 day each, build only after T1)

- X1. Graph-conserving prior for the full VA tier. A VA row whose heavy-atom graph
  (`validation.skeleton_key`) equals that of a known NP is a hydrogenation / oxidation-level
  variant of a known compound. It lets n_seeds = 1 rows compete (97.4% of the tier, dropped
  from VA-compact). Build: one column in the windows kernel. Validation: C3h top-1 of
  "n_seeds >= 2 OR graph match" against n_seeds >= 2 alone; kill under +0.015 top-1 on
  NP-OTHER or if the median window passes 300. Expected +0.001 to +0.002.
- X2. Adduct-pattern likelihood on VA rows. The fork's APRIOR models p(observed adduct set |
  structure). Apply it to the VA window: a molecule seen only as [M+H]+ / [M+NH4]+ with no
  negative spectrum is unlikely to be a free acid or a polyphenol. Validation: NP-TIMS + the
  timsTOF part of C3h, top-1 by `log n_seeds + w x loglik` against n_seeds; kill under +0.02
  top-1. Expected +0.001 to +0.002, no runtime.
- X3. More structure sources. Class 3 is defined by absence from PubChem and COCONUT, not by
  being unpublished. Open NP collections outside both (the SuperNatural 3.0 release, CMAUP,
  NPASS, TeroKit-type terpenoid tables, IMPPAT) may hold a few test structures as plain
  retrieval. Check licences first (non-commercial open data is allowed by the host). Build: a
  small "np2" tier with the same schema; validation is not possible offline; insert only at
  rank 3 to 5 in the weak group. Expected 0 to +0.003; a lottery ticket, last in line.

## 7. Schedule (7.9 days, two Opus agents)

| day | agent 1 | agent 2 |
|---|---|---|
| 12-07 / 08 | T1 network + oracle mock on M1 (go / kill by the first half day), pair consistency | T2 `build_deco.py`, `redecorate`, C3h library-anchor evaluation |
| 12-09 | T1 notebook cell, pipeline-anchor mock, first rank-2 submission | T3 shift localisation, M2 mock, evaluation on T1 / T2 windows |
| 12-10 | T1 + T2 + T3 integrated, rank-1 rule decided by P1 and D | X1 / X2 if their kills pass; M2 rerun with the MMP vocabulary |
| 12-11 / 12 | submissions: (a) T1 rank 2, (b) T1 rank 1 gated, (c) + T2 library anchors | veto checks, runtime rehearsal on a 400-molecule mock parquet |
| 12-13 / 14 | finals: one with the anchored channels at rank 2 only, one with the gated rank 1 | - |

Rules carried over from the old plan: the public board is a veto (a drop of 0.004 or more),
not a selector; every cell fails closed to the fork's list; one new signal per submission
until 12-11.

## 8. Literature used

- Glycoside MS/MS: sequential losses of 162 / 146 / 132 / 176 Da identify hexose,
  deoxyhexose, pentose and hexuronic acid; Y0 gives the aglycone; (1->2) and (1->6)
  interglycosidic linkages differ in Y / Z ion patterns; internal sugar loss in positive mode
  can fake a sequence; C-28 ester glycosides of triterpenoids cleave first.
  https://link.springer.com/content/pdf/10.1016/j.jasms.2007.09.012.pdf ,
  https://link.springer.com/article/10.1016/S1044-0305(99)00133-6 ,
  https://link.springer.com/content/pdf/10.1016/j.jasms.2006.02.013.pdf ,
  https://pubs.rsc.org/en/content/articlepdf/2025/ra/d5ra05096k ,
  https://www.waters.com/content/dam/waters/en/app-notes/2003/720000623/720000623-es.pdf
- Glycosidic residues in COCONUT and the Sugar Removal Utility (in silico deglycosylation):
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8063959/
- ModiFinder (site localisation from shifted peaks between a known compound and its analog):
  https://www.biorxiv.org/content/10.1101/2024.02.17.580849.full.pdf
- Network annotation propagation and its successor (neighbours in a molecular network
  re-rank in silico candidates): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5927460/ ,
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9991053/
- COSMIC (combinatorial in silico structure database of bile acid conjugates, 28,630
  structures, novel conjugates confirmed): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8926923/
- Novelty of newly reported NPs (most resemble known compounds; contested reading):
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5465889 ,
  https://skinnider.github.io/files/PNAS%202017%20-%20Statistical%20reanalysis%20of%20natural%20products%20reveals%20increasing%20chemical%20diversity.pdf
- De novo generation from MS/MS, state in 2025-2026 (a 2026 review puts the best top-10
  accuracy near 4%; none of these is usable offline in a week):
  https://arxiv.org/html/2602.19912v1 , https://arxiv.org/pdf/2607.04774 ,
  https://arxiv.org/html/2605.12980 , https://arxiv.org/abs/2510.23746v2 ,
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9262714/
- Test-set provenance (second-hand, page not readable from here):
  https://secure.businesswire.com/news/home/20260915334355/en/Enveda-Is-Launching-the-Next-AlphaFold-Contest.-This-Time-to-Solve-the-Structures-of-90-of-Biological-Molecules-That-No-One-Can-Identify.

## 9. Probe scripts (scripts/class3_probes/)

| script | what it measures |
|---|---|
| `a1.py` | composition of the np-examples (sugars, esters, N, mass) |
| `sug.py`, `a2.py` | sugar-ring detector / stripper; VA reach and top-1 by sugar count, ester count and mass; aglycone known |
| `a3.py` | formula restriction of the VA n_seeds >= 2 window |
| `a4.py` | sugar neutral-loss detection from the precursor: recall and precision |
| `deco.py`, `deco_run.py` | decoration decomposition; table over the NP tier (`_out/deco_np.parquet`) |
| `deco_eval.py` | decoration-family reach under the C3h mask, placements |
| `deco_win2.py` | unanchored (core, unit set) window and pair-level ranking with core-ion evidence |
| `ms3.py` | pseudo-MS3 core search against the compact library |
| `tt.py`, `tt2.py` | np-examples family density, test-test edges (precision, recall), one-edit reach and window from an anchor |
| `mmp_build.py`, `mmp_eval.py` | single-cut MMP index (one third of the seeds), reach and window |
| `skel.py` | element-graph family reach beyond VA |

The library-anchor core test of section 3.2 was run inline: for each C3h truth, C3h-masked
top-20 hits of `valpack/analogs_*.parquet`, hit core (stripped, or the hit itself when
undecorated) equal to the truth's stripped core.

Limits of today's measurements: the decoration cutter treats lactones as cores and splits
acyl glycosides imperfectly (reach is slightly underestimated); the MMP index is a one-third
sample (reach underestimated, window to be multiplied by 3); VA numbers use the local
n_seeds >= 2 compact tier with ranks from `va_insert/calib_rows.parquet`; the T1 mock uses
oracle anchor identities and 599 of the 1,184 np-examples spectra.
