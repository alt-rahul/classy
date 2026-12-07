# Lever search round 3, 2026-12-07 (after 09:00 UTC)

Scope: levers outside what PROGRESS 11, FABLE_PLAN / SCORING / SCORER / CLASS3 / INTEL / READOUT,
PUBLIC_FRONTIER (A, B) and TEST_FORENSICS already cover. Read-only work: code reading of the two
0.527 notebooks (packed cells decoded statically, nothing executed) and local measurements on
`data/processed/va_score/` and `data/processed/validation/`. Nothing was submitted, pushed or run
on Kaggle. Marking: **[F]** fact with source, **[M]** measured today, **[I]** inference.

Units: one rank-2 hit = 0.00403 public (124 molecules) and 0.00181 private (276).

## 0. Answer first

1. **No new single lever reaches +0.010 with better than even odds.** The honest picture is
   unchanged in one respect: about 54 of 124 public answers are in no list, they are almost all
   class 3, and everything else (isomer order, rank-2 policy, hedges) has a ceiling of about
   +0.004 at the hit rates public arms achieve.
2. **The cross-lineage hedge is dead.** The two 0.527 codes are one lineage. e160 IS the omer
   0.524 code with one cell replaced; ctfxiao's 0.527 is omer + the NLC cell, which is already
   our pending NLC arm. Section 1.
3. **The largest gap found: our VA insert covers only the weak group, and the weak group is at
   most 60% of the test and probably about 40 to 50% [M].** The class-3 molecules with a
   negative-mode spectrum sit outside it. That is exactly the group where the public one-edit
   tier (VT) is proven on the board (+0.012 for its margin insert) and where our tier does
   nothing. Extending the VA cell (and the built T1 option) to "no library hit, any polarity"
   is a small change to an existing cell. Section 2.
4. Gold (+0.014) is reachable only if the VA family transfers (tau >= 0.3) AND covers both
   groups AND is promoted to rank 1 where it is confident. Rows 1 + 2 + 3 + the existing weak
   insert are that stack. If the weak probes read h = 0, row 1 should still get one board arm,
   because the board evidence for one-edit completion is in the non-weak group, not the weak one.

### Ranked table

Gains are against the 0.527 fork with the pending weak-group VA arm already in place.
"Private" is per molecule the same as public unless stated; the public board cannot resolve
anything below +0.004.

| # | lever | public gain (range) | private gain (range) | confidence | build h | Kaggle GPU / runtime | offline test before a slot | kill criterion |
|---|---|---|---|---|---|---|---|---|
| 1 | **VA-NW**: VA joint insert for molecules outside the weak group with `library_max < 0.825` (any polarity); rank 3 when 0.10 <= p < 0.5, rank 2 when p >= 0.5, never rank 1; plus `T1_NONWEAK_POS = 3` | +0.004 (0 to +0.012) | +0.004 (0 to +0.012) | medium-low: P(>= +0.002) 0.45, P(>= +0.008) 0.15 | 3 (eligibility set, placement rule, tests) | no extra GPU for negative-only (no ICEBERG / GLACIER there); + about 6 CPU min of fingerprints and + 5 to 8 GPU min of rescoring for dual-polarity molecules | done [M]: np-examples C3h top-1 by polarity (0.69 pos / 0.63 dual / 0.61 neg); class-2 fire rate (24% at p >= 0.10, 3% at p >= 0.5). Still to do (1 h): rerun the `fit_va_score.py` gain stage with a non-weak fork scenario (q = 0.6, r2 = 0.15, r3 = 0.03) | board arm under its same-day base by 0.004 or more; or the gain stage shows a negative pessimistic case at the chosen thresholds |
| 2 | **E4-both**: rank-1 promotion of the VA top row in both groups when p >= 0.7 and the fork's leader is weak (existing E4, widened to row 1's group; in the non-weak group also require that the fork's own VT / AN2 insert is the same key or that no library hit >= 0.5 exists) | +0.004 (-0.004 to +0.012) on top of rows 1 and the weak insert | same | low until tau is read (needs h >= 2 on #8 vs #9, or a positive row-1 arm) | 2 | none | E4 report exists for the weak group (precision 0.957 at p >= 0.7 on known NPs, fires 8.6%); repeat on the C3h 60 / C2 40 mix with the non-weak scenario | precision under 0.6 after scaling by the measured tau; any board drop of 0.004 |
| 3 | **VA-PC**: add the one-edit products that ARE PubChem compounds (dropped from our tier at build time) to the VA windows of both groups, with their family counts; cheapest source is the `vt_pc` rows with `npar >= 2` of the public VT dataset the fork already mounts | +0.004 (0 to +0.012) | same | low-medium: the reach is measured (section 2.5), the number of PubChem-only test molecules the fork misses is not | 5 with the VT rows; about 1 day with our own rebuild (4 CPU kernels of 5 h, no GPU) | CPU only: window lookup in a mounted array, + 20 to 40 rows per window for the encoder (+ 3 to 5 min) | offline, 3 h: PubChem-only NP-like train structures (3,523 available) as queries with C3h masking; top-1 over all of them with and without the PubChem rows, and the change of C3h top-1 for true VA rows (the new rows are strong decoys) | top-1 on PubChem-only molecules under 0.10, or C3h top-1 falls by more than 0.01 |
| 4 | **VA slots 2-3**: the VA rows ranked 2 and 3 go to fork ranks 3-4 of weak lists (after the rank-2 insert) | +0.0004 (0 to +0.001) | same | high that it is small and not negative | 0.5 | none | done [M]: adds 8% to the value of the rank-2 insert on C3h (0.140 -> 0.151 units per class-3 molecule) | drop it if the control arm (#9) shows weak ranks 3-4 hold more than 0.002 |
| 5 | **Fork scorers (v10 / v11) on the VA top 10**, all polarities, as a third and fourth vote next to stock ICEBERG / GLACIER | +0.001 (0 to +0.002) | same | low; cannot be validated leak-free (the `final_*` checkpoints saw our NP truths) | 4 | 5 to 10 GPU min | only on the 400-molecule bank (drug-like, upper bound) | not worth a slot alone; build only if row 1 scores |
| 6 | **Group-size probe** (information, not score): one arm pair that reads how many class-3 molecules sit outside the weak group | 0 | 0 | - | 1 | none | - | - |

Dead, in one line each (evidence in the sections named):
- Cross-lineage rank-2 hedge: same lineage; the only rank-1 difference is the same-formula
  isomer swap that KEEP1 turns into a rank-2 placement; board value 0 +- 0.001. Section 1.
- Cheaper proxy for the omer signal: not needed; it is the fused-best isomer, already at the
  first same-formula slot below rank 1 in our lists. Section 1.
- Tautomer-key hedge at rank 1 for database answers: 0 of 250 np-examples and 0.03% of 3,000
  train NPs are affected [M]. Section 4.
- Negative-only isomer rerank: the fork already runs the four trained scorers there; the only
  thing missing in that group is a class-3 source (row 1). Section 3.
- Non-weak rank-1 errors: every public unlock or gate of the leader scored 0 +- 0.001 on
  three bases; the pending W4 arm is the last variant worth a slot. Section 5.
- Better rank-2 policy in the weak group: ranks 2-25 hold about 0.001 there; the policy IS
  "what new structure goes in", i.e. the VA / T1 lines. Section 5.
- Literature generators and fingerprint decoders: nothing with a usable checkpoint and a
  measured NP gain; the forward-model fine-tune route is proven by two teams but our two
  attempts (X3, fine-tuned GLACIER on windows) failed their gates. Section 6.

## 1. Cross-lineage rank-2 hedge: dead (code reading)

The premise was "two different codes both score 0.527". They are not two lineages [F]:

| notebook | what it is, cell by cell |
|---|---|
| ctfxiao `cas-dec06-c2-0524-formal-v2` (0.527) | cells 2-44 are the omer 0.524 code byte for byte (same packed V66AG cells, same analog cell, snapshot, overlay + AN2 + ICE/GL fusion, `_weak_group`, STRAT); cell 45 is the NLC weak-tail rerank (+0.003 against the same-account control) |
| kozykappa 0.527 (our fork) | the same cells 1-35 and 37-39; the omer cells "overlay / AN2 / ICE+GL fusion" are replaced by one packed cell 36 (jnliang e160: the same vanilla formula consensus, the same AN2 rank-2 insert, then a six-scorer same-formula fusion); `TOP_NEIGHBOURS = 12` in the analog cell |

So "the other lineage's rank 1" differs from ours in exactly one place: the same-formula fusion.
- omer (cell 40): `rerank_multi(_top25, ...)` with ICEBERG 0.5 / GLACIER 0.5 over the whole top
  25, rank 1 included; it prints `R1_isomer_swaps`.
- e160 (decoded cell 36, step 6): `_rest = _top25[1:]`, fusion on the rest only, with the
  assert `_reord[0] == _top25[0]` (FUSE_KEEP1). The fused-best isomer of the leader's formula
  therefore lands on the first slot of that formula below rank 1, which is rank 2 unless the
  AN2 insert or another formula holds it.
- Both run only outside the weak group (STRAT restores the pre-overlay list for weak molecules
  in both codes), so weak-group rank 1 is identical by construction.

Consequences:
- Disagreement rate of rank 1: 0 in the weak group; in the non-weak group it equals the omer
  `R1_isomer_swaps` count, which we cannot read (no full run), but its VALUE is measured on the
  board: KEEP1 on / off is +0.001 on the 0.521 code, -0.001 on the STRAT code (alexchilton
  C71), and 0.524 = 0.524 (xinghe0124 v136). Changed-leader precision is about 0.5, so the swap
  candidate is worth the same at rank 1 and at rank 2 on average.
- The hedge the task describes (other code's rank 1 at our rank 2) is what KEEP1 already does.
  There is nothing to compute, hence no runtime question and no proxy needed.
- What is NOT shared between the two 0.527 codes is the NLC cell, and that is our pending NLC
  arm. If it reads +0.003 on our fork too, the two public 0.527 mechanisms stack to about 0.530.
- One residue, worth under +0.001: when AN2 holds rank 2, the fused-best isomer sits at rank 3.
  AN2 itself measured +0.001 in public, so reordering the two is inside the noise. Not a lever.

## 2. VA-NW: the VA insert outside the weak group (new, the main finding)

### 2.1 The weak group is a minority of the lost answers' home, not all of it

Board arithmetic [F + I]. The weak group held 0.127 of the score (ishankarnick stratum probes,
quoted in the fork's own `_weak_group` comment and KAGGLE_INTEL 11.3). The fork scores 0.527, so
the non-weak group holds about 0.40, i.e. about 50 molecule-units of 124. A group cannot hold
more units than it has molecules, so:

- non-weak >= 50 molecules (40%) even at MRR 1.0 there; at a realistic MRR of 0.8 to 0.9 it is
  55 to 62 molecules (45 to 50%);
- weak <= 60%, and realistically 50 to 55% or less.

Polarity [M]. A molecule is weak only if ALL its spectra are positive. In the placeholder
`test.parquet` (enveda-180 training molecules) 69% are positive only; that file says nothing
about the hidden test. The only Enveda NP sample we have, the 250 np-examples (599 spectra in
`queries_np_tims.parquet`):

| polarity of the molecule's spectra | np-examples |
|---|---|
| positive only | 50.0% |
| positive and negative | 37.6% |
| negative only | 12.4% |

Adducts: [M+H]+ 305, [M-H]- 143, [M+NH4]+ 45, formate 41, [M+Na]+ 37, others 28. The v11 kit
header quoted in FABLE_SCORER says the same of Enveda NPs in train ("48% both polarities").
If the hidden test follows this, half of all molecules have a negative spectrum and are
non-weak whatever their class. With class 3 at 39 to 52% of the test and polarity independent of
class, 20 to 26% of the test (25 to 32 public molecules) is class 3 AND outside the weak group.
The board arithmetic above allows 0 to 30 such molecules; I take 20 public (range 8 to 30).

What happens to those molecules in the fork today [F, code]:
- they get the public VT tier (gate `notrestpos`: library_max >= 0.825, ExtLib change, or any
  negative spectrum): at most one margin insert at rank 1-2 (`kmax 1`, margins 1.5 / 1.0 on the
  FPNet z scale), then the next 8 VT rows at ranks 3-10;
- they get the overlay, the AN2 analog insert at rank 2 and the same-formula fusion (four
  scorers when no positive spectrum exists);
- they do NOT get our VA insert, the T1 anchor (`T1_NONWEAK_POS` is None) or the NLC cell.

### 2.2 The board says one-edit completion works there, and not (yet) in the weak group

Public numbers [F]:
- VT tier-only lists (top 25 VT rows as the whole answer): **0.000 in the weak group, 0.024
  outside it** (R13_VA section 2, from the VT author's probes). 0.024 is 3 public
  molecule-units from one-edit derivatives alone.
- VT margin insert on the current code: `kmax 1 -> 0` on the omer 0.524 code scored 0.512
  (xinghe0124 v143), so the single margin insert is worth about +0.012, i.e. 1.5 units, in the
  non-weak group. The fork therefore realises about half of what the VT rows hold there.
- Every VT placement tried in the weak group scored 0.000.

Reading [I]: this is the strongest public evidence about where family completion pays, and it
points away from the group our VA arms target. Two explanations, both plausible:
(a) chemistry: molecules that ionise in negative mode are acids, phenolics and glycosides, the
dense one-edit families; positive-only unknowns lean to alkaloid / amide / "NP-analog" chemistry
(FABLE_INTEL inference 4: 15 to 25% of class 3 may be synthetic analogs), which biotransformation
rules do not reach; (b) evidence: two polarities give the fingerprint scorers more to rank with.
Under (a) the weak-group tau is low and the non-weak tau is high. Under (b) our joint score
(family counts + encoder) should do better than VT's in both groups.

Caveat [F]: the public VT keeps one-edit products that are PubChem compounds (flag `vt_pc`);
our VA tier drops them (R13_VA: "products in PubChem ... not in the tier"). Part of the 0.024
may be PubChem-only class-2 molecules, which VA-compact cannot hit. Section 2.5.

### 2.3 Our tier is as good on negative and dual-polarity molecules [M]

E2 joint score, out of fold, window -4..+8 ppm, C3h masking (truth and Tanimoto >= 0.75
neighbours removed), the 250 np-examples by polarity (`oof_scores.parquet`):

| polarity | n | reach | top-1 | top-5 |
|---|---|---|---|---|
| positive only | 125 | 0.808 | 0.688 | 0.784 |
| positive and negative | 94 | 0.787 | 0.628 | 0.691 |
| negative only | 31 | 0.677 | 0.613 | 0.677 |

(np-examples are purchased standards in dense families, so the level is far above the C3h
average of 0.280; the point is that there is no polarity penalty: 0.69 vs 0.62, n = 125 vs
125, negative-containing pooled; the difference is 1.1 sd.) The encoder handles negative spectra; `_va_neutral` already
maps all ten test adducts including formate; ICEBERG / GLACIER rescoring is positive only and
is simply skipped for negative-only molecules.

False-fire rate on class-2 molecules [M] (`calib_rows.parquet`, world c2 = the truth is a
database structure and cannot be a VA row; -4..+8 ppm):

| threshold on p | fires on class 2 | fires on class 3 (C3h NP-OTHER) | precision on class 3 |
|---|---|---|---|
| 0.10 | 24% | 38% | 0.56 |
| 0.25 | 11% | 26% | 0.70 |
| 0.50 | 3% | 16% | 0.89 |
| 0.70 | 1% | 11% | 0.96 |

In the weak group a false fire costs nothing (rank 2 is empty). Outside it rank 2 holds about a
tenth of the group's score, so the placement must be more careful:

### 2.4 Placement rule and expected value

Eligible: not weak, `library_max < 0.825`, list not empty. Per molecule with VA top row v, p:
- v already at rank 1 or 2 (the fork's own VT or AN2 insert made the same key): leave it;
- p >= 0.5: place v at rank 2 (move it up if the VT fill put it at ranks 3-10);
- 0.10 <= p < 0.5: place v at rank 3 (again by moving if present);
- otherwise nothing. Rank 1 never changes (row 2 of the table is the separate rank-1 arm).

Cost on a class-2 molecule (per false fire): rank 2 displaced costs 1/6 x P(truth at rank 2)
= 0.025 at P = 0.15; rank 3 displaced costs 1/12 x P(truth at rank 3) = 0.003 at P = 0.03.
With 35 public class-2 molecules eligible: 35 x (0.03 x 0.025 + 0.21 x 0.003) = 0.05 units
= -0.0004.

Gain on a class-3 molecule: hits at p >= 0.5 are 0.16 x 0.89 = 0.14 of molecules (x 1/2), hits
at 0.10 to 0.5 are 0.07 (x 1/3): 0.094 units x tau. About 30% of those are already somewhere in
ranks 3-10 through the VT fill (they then gain 1/2 - 1/5 instead of 1/2), so about 0.07 x tau.

| scenario | class 3 outside weak (public) | tau there | units | public | private |
|---|---|---|---|---|---|
| low | 8 | 0.15 | 0.08 | +0.0007 | +0.0007 |
| central | 20 | 0.4 | 0.56 | +0.004 | +0.004 |
| high | 30 | 0.7 (np-examples-like families) | 1.5 | +0.012 | +0.012 |

tau = 0.4 is not a free guess: the VT rows alone hold 3 units in this group, and VT's reach on
our C3h molecules is 0.435 against 0.586 for VA.

Runtime: the joint child encodes about 60% more molecules (+ about 6 CPU min at the measured
9 min for 400 molecules on E5 windows); ICEBERG / GLACIER rescoring only for the molecules that
have a positive spectrum (+ 5 to 8 GPU min inside the existing 20 min budget and the 7.75 h
guard). No new dataset.

Build: `elig` in `_va_run` (`scripts/make_va_insert.py`, line 1170) becomes weak OR (not weak
and library_max < 0.825); `_va_place` gets the two-threshold rule for the non-weak branch; the
T1 cell gets `--nonweak-pos 3`. Tests: the existing 14 guard tests plus "library-protected lists
are byte-identical" and "rank 1 unchanged everywhere".

Board design (two slots, like #8 / #9): arm = best current code + VA-NW; control = the same code
with methane at exactly the positions VA-NW writes. arm - control = hits x (1/2 or 1/3) / 124;
base - control = what the non-weak ranks 2-3 held on those molecules. The control also answers
row 6 of the table (how many class-3 molecules sit outside the weak group, through the hit
count at the measured precision).

### 2.5 VA-PC: one-edit products that are PubChem compounds (row 3)

Fact [F, R13_VA sections 1, 2, 5]: our tier keeps only "novel" products (ik14 in none of
PubChem, NP tier, train). 3.9M of the 103.5M products were PubChem structures and were dropped,
because in our own pipeline they were already candidates of the PubChem tier. In the fork-based
arms the VA cell reads VA-compact only, so those rows exist nowhere in our insert. The public VT
keeps them (`vt_pc`), but VT does not run in the weak group.

Why it matters [I]: a class-2 molecule that is in PubChem but not in COCONUT / LOTUS, with few
depositors, is exactly what the fork's PubChem channel ranks badly (25 fixed slots ordered by
documentation; FABLE_INTEL: popularity transfers at one seventh of its panel value). For such a
molecule the family count is a new, independent ranking signal ("this PubChem compound is one
edit away from several known NPs"). And our C3h validation (known NPs with neighbours masked)
models this case better than it models true class 3, so tau is near 1 here.

Measured today [M] (`scratchpad/pcfam.py`; proxy = number of seed structures (NP tier + non-
enveda-180 train) among a structure's own one-edit products under the 107 rules; no neighbour
masking, so compare the two columns, not the levels):

| NP-like train structures (np_score > 0.5, 200-700 Da, not enveda-180), 300 sampled each | PubChem-only | in the NP tier |
|---|---|---|
| at least 1 seed one edit away | 0.770 | 0.833 |
| at least 2 | 0.537 | 0.657 |
| at least 3 | 0.333 | 0.497 |

Share of PubChem-only among NP-like train structures (np_score > 0.5, not enveda-180,
n = 30,455): 26% (54% are in the NP tier, 20% in neither). So PubChem-only NP-like compounds
are common and are family-completable at about 80 to 90% of the NP-tier rate.

Expected value [I]: class 2 is about 50 public molecules; if a quarter are PubChem-only (12)
and the fork has half of them at rank 1, 6 are absent. Reach with masking about 0.4, top-1
given reach about 0.65 (the C3h ratio 0.28 / 0.43): 1.6 hits at rank 2 = 0.8 units = +0.006. The table carries +0.004 because the PubChem-only share
of the test and the fork's miss rate on it are both unverified.
If Enveda's class 2 is all COCONUT / LOTUS, the gain is 0 and the only effect is more decoys
in class-3 windows, which the offline test measures before any slot is used.

Cheapest build: in the VA cell, read the mounted `vt_mass / vt_off / vt_smiles / vt_npar /
vt_pc` arrays, take window rows with `vt_pc == 1` and `npar >= 2`, drop keys already in the
window or in the fork's list top 2, add them with `n_seeds = npar` (rate and tb at their fill
values, one extra indicator feature in a refit if the offline test asks for it). The rule on
third-party tables without a published generator (forum 762314 Q6) already applies to the fork
itself, so this adds no new eligibility exposure; our own rebuild with the filter inverted is
the clean variant for a final.

## 3. Negative-only and dual-polarity molecules

- Size [M]: 12% negative only and 38% dual on the np-examples; 7% and 24% on the placeholder
  file. Public: 9 to 15 negative-only and 30 to 47 dual molecules.
- Weak-group logic is positive only by definition (`po.get(m)` must be true for all spectra),
  in the fork's STRAT, in our VA insert, in T1 and in NLC ("negative-only molecules get no
  score", PUBLIC_FRONTIER_1207B).
- What the fork does for them [F, code]: full pipeline, VT tier, overlay, AN2, and the
  same-formula fusion with the four trained scorers (weights 0.48 / 0.22 / 0.16 / 0.14) when
  ICEBERG / GLACIER have no positive spectrum. e160 added exactly this ("first rerank for
  negative mode") and it is part of the +0.002 of that step.
- Left on the table: no class-3 source of ours (section 2), and no NLC. NLC on dual-polarity
  molecules is possible (their positive views exist) but those lists are non-weak, where rank
  2 has value and the cell's own gate (`library_max < 0.50`, rank 1 locked) would need a
  separate board arm for an expected +0.001. Not worth a slot.
- Isomer ranking for negative-only molecules cannot be measured offline with the fork's
  scorers (their final checkpoints saw our NP truths). No lever beyond section 2.

## 4. Tautomer-key hedge for database answers: dead [M]

Question: does the truth's drawing give a metric key that differs from the key of the database
drawing of the same compound (then a correct rank 1 scores 0, and a second drawing at rank 2
would recover half)? Test (`scratchpad/taut.py`): "same compound" = equal `HetAtomTautomer`
hash of the stereo-stripped molecule; compare the metric key (`casmi.metric.mkey`) of the truth
drawing with the keys of all NP-tier rows of the same hash.

| truths | n | NP tier holds another-key drawing | only another-key drawing (a real miss) |
|---|---|---|---|
| np-examples (the host's own drawings) | 250 | 0 | 0 |
| train NPs in the NP tier (random) | 3,000 | 8 (0.27%) | 1 (0.03%) |

At 0.03 to 0.3% of molecules the hedge is worth under +0.0005 and costs a rank-2 slot on every
molecule it fires on. FABLE_INTEL X5 (the same hedge for GENERATED candidates, where the edit is
applied to a database drawing) is a different case and stays as written there.

## 5. Rank-1 errors outside the weak group, and the rank-2 policy

- Size [F + I]: outside the weak group the public probes put about a tenth of the score at
  rank 2 (5 units, about 10 molecules) and almost nothing below. So the ceiling of perfect
  isomer ordering is +0.040 public, and the measured yield of every public attempt is 0 to
  +0.002: KEEP1 on / off (0 +- 0.001), margin-gated unlock (xinghe0124 v137, 0.524 = base),
  ICE-only gate (0.522), FCLC promotion (0.522 to 0.524), SDR, RRF of the final list (0.522).
  Changed-leader precision of the six-scorer fusion is about 0.5, which is why none of them
  moves the board.
- Library hits that are wrong: cannot be sized without a full fork run on labelled NP data;
  the only such run in reach is the 400-molecule bank (drug-like, upper bound), queued. If its
  `library_max >= 0.825` lists show rank-1 precision under 0.9, look at the errors then; I
  expect position isomers with near-identical spectra, where the best policy (both isomers at
  ranks 1-2) is what the library ranking already does.
- Our own W4 arm (#11, list-wide RRF with the fork's scorers, leader change only on family
  agreement) is the remaining variant; its readout decides this direction. No new arm from me.
- Weak group: ranks 2-25 hold about 0.001 in total, so "rank-2 policy" there means "which new
  structure goes to rank 2". Measured value of using more than one slot [M] (E2 joint, C3h,
  -4..+8 ppm, `oof_scores.parquet`): the truth is the VA row ranked 1 / 2 / 3 / 4 / 5 for
  0.280 / 0.023 / 0.014 / 0.010 / 0.008 of molecules. One insert at rank 2 is worth 0.140 units
  per class-3 molecule; rows 2-3 at ranks 3-4 add 0.011 (+8%), rows 2-5 at ranks 3-6 add 0.015
  (+10%). Row 4 of the table: free, small.
- The same table says where the VA line's headroom is: top-1 0.280 against top-10 0.352 and
  reach 0.39 to 0.43. Ranking inside the window is nearly exhausted; reach (E5, row 3) and
  coverage of molecules (row 1) and placement (row 2) are what is left.

## 6. Literature and other contests

Nothing new that is usable by 12-10; one line each:
- De novo generators (MSNovelist, DiffMS, MADGEN, MS-BART, test-time tuning, FRIGID,
  fingerprint-to-SMILES decoders): top-1 1 to 13% on their own benchmarks, no vetted NP
  checkpoint, already judged in FABLE_PLAN section 2 and FABLE_INTEL section 5. Dead.
- CSI:FingerID / COSMIC-type confidence for the leader: this is E4's leader-confidence gate;
  the fork's FPNet z and `library_max` are the available inputs. Covered by row 2.
- CANOPUS / NPClassifier class consistency as a window filter: the hard-fact filter test
  (TEST_FORENSICS: 92% of window rows share the truth's formula, 96% its sugar status) says
  window rows already agree on class. Dead by the same measurement.
- CASMI 2016 / 2022 winners (MetFrag + metadata, CSI:FingerID, MS-FINDER): database retrieval
  with reference counts; the fork has all of it (documentation prior, MetFrag-like scorers).
- Forward-model fine-tune on the timsTOF train set (SpectraAI +0.020 in 12 submissions, Japan
  OpenData Lab, "Need luck."): the only route with board proof above +0.010 other than
  generation. Our two attempts failed their gates (X3 from scratch; fine-tuned GLACIER = stock
  on VA windows). A third attempt (ICEBERG intensity model, 8 to 10 GPU h, new code) cannot be
  built, validated leak-free and board-tested by 12-10 with the GPU quota left. I do not
  recommend starting it unless the W4 arm (#11) reads +0.004 or more, which would show that
  list-wide use of forward scorers pays on our base.
- Molecular-network propagation between test molecules: T1 (built). Its measured signal is
  larger outside the weak group; row 1 switches that option on.

## 7. What I would do, in order

1. Today: build VA-NW (row 1) on the current va-joint2 code with the methane control as a
   second kernel; run the 1 h gain-stage check with the non-weak scenario. Submit the pair on
   12-08 whatever #8 / #9 read, because the public evidence for one-edit completion is in this
   group.
2. Today, in parallel (CPU only): the VA-PC offline test (row 3) with the public VT rows or a
   rebuild of our products with the PubChem filter inverted. Go / kill on the two numbers in the
   table. If it passes it joins the VA cell for both groups on 12-09.
3. When tau is read (weak: #8 vs #9; non-weak: the row-1 pair): row 2 on the group(s) with
   h >= 2, as the Final B mechanism. Row 4 goes into every VA arm without its own slot.
4. Row 5 only if row 1 scores and a GPU hour is free on 12-09.

Stacking view (public, central): pending weak VA arm +0.004, NLC +0.002, row 1 +0.004, row 3
+0.004, row 4 +0.0004 = +0.014 if everything lands at its central value, which it will not;
P(sum >= +0.010) is about 0.25, P(sum >= +0.004) about 0.6. Row 2 is what turns a positive tau
into the gold margin.

## 8. Not verified

- The hidden test's polarity mix (np-examples 50 / 38 / 12 is the only Enveda NP sample).
- That the VT probe numbers (0.000 weak, 0.024 outside, kmax 0 = 0.512) are free of
  cross-account rerun noise (+- 0.002 each).
- The share of PubChem-only molecules in the test's class 2, and how the fork ranks them.
- `R1_isomer_swaps` of the omer code on the hidden test (no full run exists); only its board
  value is known.
- The proxy in 2.5 is unmasked and counts seeds through the molecule's own products (rules are
  near-symmetric but not exactly); the offline test of row 3 replaces it.

## 9. Files

Scratch scripts (session scratchpad, not in the repo): `taut.py` (section 4), `pcfam.py`
(section 2.5), decoded cells of the two 0.527 notebooks (section 1). Inputs read:
`data/processed/va_score/{oof_scores,calib_rows,molecules}.parquet`,
`data/processed/validation/queries_np_tims.parquet`, `data/processed/train/structures.parquet`,
`data/processed/db/np/np.parquet`.

## 10. Readout 12:57 (re-pricing after #7, #8, #9)

Board: S7 = 0.527 (fork), S8 = 0.524 (weak VA at rank 2, n_seeds order, no threshold),
S9 = 0.524 (methane at the same positions). c = S7 - S9 = 0.003, d = S8 - S9 = 0.000.

### 10.1 What the three numbers say

- **h = 0.** One weak VA hit at rank 2 is +0.004; d < 0.001 means no hit. With about 8
  expected at tau = 1 (about 40 class-3 weak molecules x 0.206), tau_weak < 0.27 at 90%.
  This is what the public VT probes predicted (0.000 in the weak group, 0.024 outside it;
  section 2.2). It supports reading (a) of section 2.2 (the weak group's unknowns are not
  one-edit family members) and weakens reading (b) (that our score is simply better than VT's).
- **c = 0.003 is 0.37 units**: 2.2 answers at weak rank 2 if all of the cost is there (rounding
  allows 1.5 to 3). The "weak tail is empty" prior (0.001 in total) was wrong by a factor of
  three or more. Together with NLC's +0.003 on the same weak lists (a same-formula reorder of
  ranks 2-25, which can only gain from answers at ranks 3+), the weak tail holds about 4 to 6
  public answers, not 0 to 1. Ceiling if all of them reached rank 1: about +0.02.
- Consequence for my section 2.4 prior: I used P(truth at rank 2) = 0.15 for eligible non-weak
  class-2 molecules. The public "a tenth of the score at rank 2" is about 10 answers; if they
  sit in the 35 to 45 non-library non-weak molecules, r2 is 0.22 to 0.29. The weak-group miss
  says such priors run low. Use r2 = 0.25 (0.15 to 0.35) and r3 = 0.06.

### 10.2 Answers to the six questions

**(1) VA-NW, rank 2 at p >= 0.5: keep it for the probe pair; decide the final placement from the
pair.** Per public board, with 20 class-3 and 35 class-2 eligible molecules:
- p >= 0.5 fires on about 1 class-2 molecule (3%) and 3.2 class-3 molecules (16%, precision 0.89
  on known NPs). Rank 2 instead of rank 3 costs 1 x 0.25 x (1/6 - 1/12 x 0.06/0.25) = about 0.04
  units more and gains 3.2 x 0.89 x tau x (1/2 - 1/3) = 0.47 x tau units more. Break-even
  tau_nw = 0.09.
- With r2 at 0.35 the break-even is 0.12. So rank 2 is right unless tau_nw is under 0.1, and
  the whole downside at tau = 0 is 0.05 to 0.07 units (-0.0005), plus about the same for the
  rank-3 inserts at 0.10 <= p < 0.5 (7 class-2 fires x 0.06 / 12).
- The probe also reads better at rank 2: a hit is 0.004 instead of 0.0027, and
  base - control measures the non-weak r2 directly.
- For a FINAL: rank 2 only if the pair shows h_nw >= 2; h_nw = 1: rank 3 for all p >= 0.25;
  h_nw = 0: VA-NW off.
- New price: tau_nw central 0.3 (was 0.4; the weak zero pulls the shared part of the prior
  down, the VT evidence holds it up). +0.003 public (0 to +0.010), P(>= +0.002) 0.35.

**(2) E4-both in the non-weak group before the pair reads: no.** On paper it breaks even at
tau_nw = 0.12 (p >= 0.7 fires on 1% of class-2 molecules), but that paper is the same
known-NP calibration that predicted 8 weak hits and got 0. Build it today, submit it on 12-09
only if h_nw >= 2. A day's wait costs nothing; a rank-1 arm on an unread tau can cost 0.004.

**(3) Weak rank 3 vs none: none now.** h = 0 at rank 2 means rank 3 gains 0 and still displaces
ranks 3+ (which NLC shows are not empty). S10 decides: S10 = 0.527 - 0.003 x f + 0.004 x h with
f = 0.35 to 0.45 of weak lists changed, so no hit reads 0.525 to 0.526 and one hit reads
0.529 to 0.530.
- S10 >= 0.529: the joint score finds what n_seeds does not; submit weak rank 3 v4 with
  p >= 0.25 (rank 3, because rank 2 is worth 0.37 units).
- S10 <= 0.528: weak VA is off for good, in every form (insert, E4, slots 2-3; row 4 of the
  table is withdrawn).

**(4) NLC with 2.2 answers at weak rank 2: upside, and the best-evidenced arm we have.** The
+0.003 was measured against a same-account control on the omer code, whose weak lists are our
weak lists (both codes restore the same pre-overlay snapshot there; only the analog neighbour
count differs). So the 2.2 rank-2 answers were already in that control, and the +0.003 is net
of any demotion of them. The risk is one demoted rank-2 answer (-0.0013), the gain was 0.37
units. Expected on our fork: +0.002 to +0.003. It touches only weak lists and VA-NW only
non-weak lists, so they add without interaction.

**(5) Slots and finals.**

12-08 (in this order):
1. `casmi26-0527-nlc` v1 (fork + NLC). Also the Final A candidate.
2. VA-NW ARM (v4-noweak).
3. VA-NW CONTROL (methane).
4. fork + NLC + VA-NW arm (the Final B base; it must exist as a scored submission).
5. By S10 / S11: S11 >= 0.529 -> W4-a + NLC; else S10 >= 0.529 -> weak rank 3 v4 (p >= 0.25)
   + NLC; else a verbatim repeat of #7 (rerun noise; every decision here rests on 0.003 steps).

12-09 (after the pair reads; skip any line whose gate fails):
1. NLC + weak-tail fusion (10.3) if slot 1 of 12-08 read >= 0.529.
2. Final B stack + E4-NW (rank 1 at p >= 0.7) if h_nw >= 2.
3. VA-PC in the non-weak group (rank 3) on the stack, if its offline test passed.
4. Final B stack with the placement chosen by the readout (rank 2 / rank 3 / off).
5. Repeat of the best stack (noise), or spare.
12-10: last new-mechanism day; only what read positive is combined. 12-11 / 12-12 repeats as in
the readout plan.

Finals:
- **Final A (safe): fork + NLC** if its board score is >= 0.527, else the plain fork (#7).
  Rank 1 untouched everywhere, non-weak lists untouched. Add the weak-tail fusion only if its
  own arm read >= the NLC arm.
- **Final B: Final A + VA-NW** at the placement the pair selects, + E4-NW only with h_nw >= 2,
  + VA-PC only with an offline pass and a non-negative board arm, + W4-a only if S11 >= 0.529.
  If the pair reads h_nw = 0 and nothing else is positive, Final B = Final A + W4-a or a second
  copy on the e160 base.

**(6) What is left for gold, bluntly.** The gap is +0.014 today and the line moves about
+0.0015 a day, so about +0.02 by 12-14.
- NLC: +0.002 to +0.003, likely (P 0.6).
- VA-NW: +0.003 central, P(>= +0.008) about 0.1.
- VA-PC: +0.003 central, unverified population, P(>= +0.004) about 0.2.
- Weak-tail reorder beyond NLC (10.3): +0.001 to +0.003, new, untested.
- W4-a: unread.
- Sum of central values about +0.010. P(public >= 0.541 by 12-10) about 0.10;
  P(gold at the end, against a moving line and on the private split) about 0.03 to 0.05.
- The class-3 lever in the weak group, which carried most of the earlier gold case, is gone.
  The realistic target is to hold silver with margin (0.529 to 0.532 keeps us above the public
  frontier mass) and carry one positive-skew mechanism (VA-NW with E4) in Final B.

### 10.3 New from the readout: the weak tail is worth reordering

The weak tail holds 4 to 6 public answers (10.1), and the only thing that reorders it today is
NLC. The fork's six trained scorers are switched off there by STRAT, but the public evidence for
that switch is about the UNLOCKED two-model fusion plus overlay plus AN2 together (-0.003); the
rank-1-locked, same-formula, six-scorer order has never been tried on weak lists.
- Arm: for weak molecules keep the snapshot list and rank 1; reorder ranks 2-25 inside
  same-formula groups by the cell-36 fused scores (the W4 score dump already exposes them);
  fuse with the NLC order by reciprocal rank when both exist.
- Expected +0.001 to +0.003 on top of NLC (they share the same answers, so less than additive);
  risk as for NLC. Build 2 to 3 h from the W4 cell; no extra GPU (scores exist). Negative-mode
  is not involved (weak is positive only).
- Gate: only if the NLC arm reads >= 0.529. Kill: arm under the NLC arm by 0.002.
- A rank-1 decision between the leader and rank 2 in weak lists is NOT proposed: 16 leaders are
  right against 2 to 3 runners-up, and no scorer we hold separates them offline.

## 11. Readout 13:59: the best NEW lever with weak VA dead

S10 = 0.527, so weak VA is off in every form. Blunt answer: **no new lever has +0.010 as its
central value.** The queued VA-NW pair followed by E4-NW is still the largest expected value we
hold (the VT rows alone carry about 3 public units outside the weak group and the fork realises
about half). Of what is not yet built, only one lever has a real chance of +0.010, and I put
that chance at 0.12.

Where the reachable score is now (public units, 1 unit = 0.008):

| pool | answers | ceiling | who works on it |
|---|---|---|---|
| non-weak, truth at rank 2 | about 10 | +0.040 | fusion with rank 1 locked; W4-a pending |
| weak tail, truth at ranks 2-25 | 4 to 6 (new, from c = 0.003 and NLC) | +0.020 | NLC; weak-tail reorder (10.3) |
| non-weak class 3 reachable by one edit | about 3 units in VT rows, 1.5 realised | +0.012 | VA-NW, E4-NW (queued) |
| library-protected lists | about 20 lists at MRR 0.93 | +0.011 | nothing; see below |
| weak class 3 | about 30 to 45 | closed | nothing works (VT 0.000, VA h = 0) |

Checked and dropped for this question:
- Formula / adduct errors at rank 1: the adduct is given per spectrum and the host dropped
  spectra whose precursor disagreed with structure + adduct (COMPETITION.md), so the neutral
  mass is right; np-examples M error is under 10 ppm for 99.5% (DATA_AUDIT 11). Dead.
- Library-protected lists: 1.4 units lost in total, spread over wrong-isomer library hits that
  no scorer we hold can call; no offline set with fork lists exists. Dead for 12-10.
- Negative-only molecules: 9 to 15 public; the fork runs four scorers there; a negative-mode
  forward model (the route one team names) cannot be built and validated by 12-10. Dead.

### Top 3 new levers

| # | lever | expected public gain | P(>= +0.010) | cheap offline kill | build |
|---|---|---|---|---|---|
| 1 | **NP bank + leader arbiter.** Run the fork in BANK_MODE on the 250 np-examples with their spectra removed from the library inputs (class-2 simulation on real Enveda timsTOF NPs), dump the cell-36 scores, and fit ONE gate: swap ranks 1 and 2 when at least 5 of the 6 scorers (4 of 4 in negative mode) prefer rank 2 and the leader has no library support. The same run sizes the weak tail and the non-weak rank 2, and validates the weak-tail reorder (10.3). | +0.004 (-0.002 to +0.012) | 0.12 | on the bank run: swap precision under 0.65 at any gate that fires on 5% or more of lists -> no arbiter; and if S11 (W4-a) <= 0.526, drop it before the run | 4 h build (filtered `train.parquet` copy + bank parquet; BANK_MODE redirects exist) + one 5 h GPU session; board arm on 12-09 or 12-10 |
| 2 | **VA-PC** (section 2.5, row 3): one-edit products that are PubChem compounds, ranked by family count + encoder, in both groups. The weak zero does not touch it: #8 and #10 had no PubChem rows, and known compounds are what our C3h validation models. | +0.003 (0 to +0.010) | 0.08 | PubChem-only NP-like train structures as queries (3,523), C3h masking: top-1 under 0.10 -> stop; C3h top-1 of true VA rows down by more than 0.01 -> stop. CPU only, 3 h | 5 h with the mounted `vt_pc` rows, or 1 day with our own rebuild |
| 3 | **Decoration / piece swap, non-weak only** (T2 and X2 of the earlier notes, restricted to the group where family completion is proven): redecorate the top library analogs and VA seeds at ester / glycoside / amide bonds, score with the joint VA score, rank 3. Decorated truths are 28 to 30% of NPs and one-edit reach among them is only 0.22 against 0.55 for the vocabulary. | +0.002 (0 to +0.006) | 0.03 | C3h, anchored: reach added over VA top 5 under 0.03 of molecules, or median window over 40 rows -> stop (measured so far: +0.053 / +0.074 reach by the core test) | 8 to 10 h; only if the VA-NW pair reads h_nw >= 1 |

Caveat on lever 1: the fork's scorers and fingerprint models were trained with the np-examples
in the data (the `final_*` checkpoints), so the bank overstates them. Use the
`best_validation_*` checkpoints where they exist, treat the measured swap precision as an upper
bound, and require the 0.65 line to hold with a margin (0.75 measured) before a board arm. This
is how the rank-11 team describes its own tuning (a 100-molecule set of np-examples with train
spectra masked, regime "c2 hard rank 2"), so it is a known-working recipe, not a new idea.

Order of work: lever 2's offline test today (CPU); lever 1's bank build today so the GPU session
runs overnight, unless S11 kills it; lever 3 only after the pair. Gold odds are unchanged at
about 0.10 public by 12-10 with all of this included.
