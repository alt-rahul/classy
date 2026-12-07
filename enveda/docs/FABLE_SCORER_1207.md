# Candidate scorer for the 0.527 lists, 2026-12-07

Author: research lead (Fable). Written 03:25 to 04:10 UTC. Deadline 2026-12-14 23:59 UTC.
Marking: **[F]** fact with source, **[M]** measured today (probe in `scripts/class3_probes/scorer_*.py`),
**[I]** inference. Nothing here was pushed, published or submitted.

## 0. Answer in ten lines

1. **Do not build a new model first.** Cell 36 of the 0.527 notebook already scores ALL 25 candidates of every
   list with four timsTOF-trained scorers (jnliang v10 x 2 seeds, v9, v7 CrossPhys, v11 x 2 seeds) and then
   throws the scores away outside same-formula groups, with rank 1 locked [F, code read]. The scorer we are
   trying to build exists; what is missing is its list-wide use and a way to measure it.
2. **Primary:** dump those four score dicts, add one cell that does k = 10 rank fusion over the whole list with a
   library guard, outside the weak group first, and judge it by board arms (fast commits, minutes of GPU) plus
   one leak-free external bank run (4 to 5 GPU h). Expected +0.004 public (range -0.004 to +0.012).
3. **Fallback:** fine-tune the ICEBERG 2.1 intensity model on timsTOF train (the SpectraAI / Japan OpenData Lab
   route) and swap it into the fork's ICEBERG slot. 8 to 10 GPU h, high engineering risk.
4. **X3 (NEIMS-style) verdict:** finish the one 40-minute run that is nearly ready, gate it on in-list MRR, and
   do not iterate. It is the weakest forward-model class and would be a seventh, correlated member.
5. **Honest ceiling:** reranking alone can move only the answers that sit at ranks 2 to 5 (about 7 to 10 public
   molecules, +0.03 to +0.04 in total). +0.010 needs a net 2.5 of them. The same scorers are worth more as the
   ranker of VA / X2 inserts in weak lists (+0.008 per hit). I put P(rerank alone >= +0.010) at about 0.2.
6. **Two corrections to our inputs:** (a) `dist/kaggle/output/casmi26-kozykappa-0527-fork/submission.csv` holds 12
   real lists; the other 388 rows are the filler "CCO" (fast commit) [M]. We do not have the 0.527 test lists.
   (b) The rank-3 team's bank has `library_max` under 0.3 for 98% of questions [M], so their "ungated" was
   validated almost without library hits.

## 1. Why our scorers are weak, and what a strong scorer is here

### 1.1 What the X1 test really showed

Coordinator's numbers (fast panel, 713 C1 + 1,000 C2-NP lists, `data/processed/listfuse/offline.json`):

| base | rank 1 fixed | ungated k = 10 | changed-leader precision |
|---|---|---|---|
| R8 v1 (0.839) | -0.008 | -0.147 | 0.09 |
| R8 without fragment features (0.816) | -0.001 | -0.100 | 0.19 |
| b1 (library + DB prior, no scorer), C2-NP only | +0.048 | +0.119 | 0.80 |
| b1, C1 only | -0.002 | -0.125 | 0.09 |

Reading [I]:
- Against b1 on class-2 lists the same two scorers win big. So they carry signal; R8 had already consumed it
  (encoder MRR 0.45 and MetFrag-lite 0.31 in list, both features of or correlated with R8). Fusing a ranker with
  its own inputs can only add noise.
- On C1 every ungated arm loses about 0.13: a library hit beats any structure scorer. An ungated arm must keep a
  library guard. The fork has one (`_LIB_GUARD = 0.825`).
- The bar is the coordinator's simulation: break-even needs in-list MRR 0.55 to 0.65 (top-1 0.45 to 0.55) per
  scorer, and independence from the base.

### 1.2 The five factors

| factor | ours (encoder, MetFrag-lite, X3 as designed) | strong here | evidence |
|---|---|---|---|
| target | spec to embedding; rule-based fragments; fingerprint to 1 Da bins | fragment-level forward model: enumerate the candidate's own cleavage fragments, predict intensities per fragment and ion channel, match at 15 ppm / 3 mDa | jnliang v9 / v10 kits [F]; ICEBERG; rank-3 members are both cosine-scale forward scores in 0 to 1 [M] |
| negatives | random or pool decoys; none for X3 | measured same-formula isomers inside train (v11: 242,829 molecules in 24,525 formulas) or no negatives at all (generative, "zero train-vs-pool decoy bias") | v11 kit header [F] |
| data | all libraries, enveda-180 share 0.30, np-examples held out as our eval panel | timsTOF first, then a FINAL refit that includes the 250 np-examples (the only on-domain NP timsTOF molecules); jnliang ships `best_validation_*` and `final_*` | cell 36 loads both [F] |
| multi-spectrum | mean over spectra | joint encoding of up to 4 spectra spread over polarity and CE (85% of Enveda NPs have 2 or more CEs, 48% both polarities) | v11 kit header [F] |
| fusion | fused with a base that already contains the scorer | base position + 2 scorers the base has never seen, k = 10, equal votes | rank-3 README [F] |

Domain shift: enveda-180 is Enamine drug-like chemistry (amides, N-heterocycles); the test is NP (glycosides,
terpenoids, polyphenols; many [M+Na]+, [M+NH4]+, formate). A fingerprint to spectrum network memorises
substructure to peak maps of the 183k drug-like structures and has almost no NP timsTOF examples to learn from.
A fragment-level model transfers better because its output space is built from the candidate itself.

### 1.3 In-list strength of the fork's own scorers (public evidence, not measured by us)

- v10: the v11 kit header says "96.0% (168/175) of V10_CV Top-1 errors on TimNP-CV-500 are same-formula
  isomers" [F]. That is 175 errors in 500 held-out timsTOF NP questions: **top-1 about 0.65**, and its errors are
  almost only isomers. Pool definition not stated; self-reported.
- v9 alone gave +0.004 on the board as a same-formula re-orderer (e131 0.501 vs e129 0.497) [F].
- Six-scorer fusion in same-formula groups, ranks 2 to 25: +0.002 (0.524 to 0.526) [F].
- Rank-1 lock on that fusion: +0.001 on the 0.521 code, -0.001 on the STRAT code (alexchilton C71) [F]. So with
  rank 1 free the fusion was at break-even, i.e. changed-leader precision near 0.5 under that fusion's weights.
- sanpier kit scorer (v80 recipe): kit validation MRR@25 0.66 [F, ryotakaki dataset].
- For scale, rank-3 team's fwdlite puts the base leader first in 55% of their C1 questions and D1b in 41% [M].

Estimate [I]: v10 and v11 have in-list top-1 of 0.5 to 0.65 on timsTOF NP lists, at or just above the
break-even bar; v9 and CrossPhys below it. That is "about as strong as the rank-3 team's members", not weaker.

### 1.4 Why "ungated, rank 1 included" works for the rank-3 team and not for public arms

Measured on their public OOF lists (198,676 rows, 7,951 questions, no truth column;
`scorer_r3_lists.py`) [M]:

| | C1 | C2 | C3 |
|---|---|---|---|
| base leader kept | 0.76 | 0.59 | 0.33 |
| new leader came from base rank 2 / 3 | 0.50 / 0.17 | 0.35 / 0.28 | 0.18 / 0.41 |
| fwdlite / D1b prefer base rank 2 over rank 1 | 0.20 / 0.21 | 0.33 / 0.28 | 0.40 / 0.38 |
| both prefer base rank 2 | 0.09 | 0.18 | 0.25 |

Within-list Spearman: base vs fwdlite 0.40, base vs D1b 0.43, fwdlite vs D1b 0.59. New leaders are first for
both scorers in 28% of changes and first for at least one in most.

Reasons [I]:
1. **Three equal votes.** With k = 10 a one-place difference at the top is worth 0.0076 in every member, so the
   base is one voter of three. This only works when each member is near the base's own in-list strength and the
   members are not copies of each other (0.59) or of the base (0.4).
2. **Their base contains something to promote.** 41% of new C3 leaders come from base rank 3, exactly where their
   generated insert (k3_fz3) sits. Half of the fusion's work is promoting a generated candidate when both forward
   models agree. The public lists have nothing at rank 3 of weak lists to promote.
3. **Their bank has no library hits** (98% of questions under 0.3; 116 above 0.95). C1 there means "truth has
   spectra elsewhere", not "library match at rank 1". On the test the library group is protected in the public
   line and probably also in their submission path upstream of this composite.
4. **They could select.** A 7,951-question labelled bank resolves +0.005; the public board resolves +-0.004 per
   molecule. Public authors tested rank-1 unlocks one at a time on 125 molecules and kept the lock because nothing
   could be proven.
5. **The public odds are bad for an unselective unlock.** In the weak group the answer is at rank 1 or absent
   (ranks 2 to 25 hold about 0.001), so every leader change there is a pure loss. Outside it the answer is at rank
   1 about 4 to 6 times more often than at rank 2. Public unlocks applied the same rule to both groups.

## 2. Recommended build

### 2.1 Primary: list-wide fusion of the fork's own scorers ("W4")

No training. Three pieces.

**(a) Score dump (patch of cell 36).** Cell 36 is stored packed; replace it by its decoded source
(scratchpad `dec/cell36_dec0.py`, 860 lines) plus one block directly after the line that builds `_v11_out`:

```python
try:
    _ig_json.dump({'v10': _v10_out, 'v9': _v9_out, 'cp': _cp_out, 'v11': _v11_out},
                  open(str(_root / 'w4_scores.json'), 'w'))
except Exception as _e: print('[w4] dump failed', repr(_e), flush=True)
```

and a second dump of `_ice_out`, `_gl_out` after step 5 (`w4_icegl.json`). Keys are molecule id, then candidate
SMILES. Nothing else in the cell changes, so its output stays byte-identical (check: sha of `submission.csv`
after cell 36 equals the unpatched fork's in a smoke commit). The dicts cover the top 25 of the list as it stood
before the overlay, which is also the snapshot STRAT restores for weak lists, so weak lists are covered too.
Extra GPU time: none (the scores are already computed; 4 scorers took under 2 minutes for 12 molecules together
with ICEBERG and GLACIER [M, fork log]).

**(b) Fusion cell, after STRAT (cell 38), before the proof cell 39.** Reads `submission.csv`,
`w4_scores.json`, `w4_icegl.json`, `frozen_candidate_evidence.parquet` (library_max) and `_weak_group()`.
Writes `submission.csv` (atomic replace), `submission_pre_w4.csv`, `w4_audit.json`. Per list:

- z-score each scorer within the list (missing = 0); `r_fwd` = rank of mean z(v10, v9, plus ICEBERG and GLACIER
  where they scored the candidate); `r_x` = rank of mean z(v11, CrossPhys). Two families, because v9 / v10 /
  ICEBERG / GLACIER are forward generators and v11 / CrossPhys are peak-to-atom discriminators (the kit calls
  them "orthogonal inverse physics").
- `s = 1/(10+pos) + 1/(10+r_fwd) + 1/(10+r_x)`; ties by base position.
- Skip the list when `library_max >= 0.825`, when fewer than 2 candidates have scores, or past the `NB_T0` time
  guard. try / except keeps `submission.csv`; assert same multiset of SMILES, 1 to 25 entries, row order.

Arms (constants of that one cell, so each is a fast commit after one validated smoke run):

| arm | where | rank 1 | expected public | purpose |
|---|---|---|---|---|
| W4-a | non-weak, library-guarded | free only if `r_fwd` = 1 and `r_x` = 1 for the same candidate at base rank 2 to 3; else ranks 2 to 25 fused | +0.003 (-0.003 to +0.010) | conservative candidate |
| W4-b | non-weak, library-guarded | fully ungated (the rank-3 formula) | +0.003 (-0.010 to +0.014) | reads the scorers' true strength |
| W4-c | W4-a plus weak lists, weak lists ranks 2 to 25 only | weak rank 1 locked | W4-a +0.000 to +0.002 | tail only; do not unlock weak leaders |
| W4-v | weak lists that received a VA / X2 insert: the insert moves from rank 2 or 3 to rank 1 when it is first for both families | free for the insert only | +0.004 per promoted true insert | joins the VA line; run after E1 reads h |

**(c) Leak-free external bank (the cheap truth-barred set).** A truth-barred replay of the whole 0.527 chain on
train molecules is out of reach: every late stage (FPNet, analog LightGBM, APRIOR, ExtLib, six scorers with
`final_` weights) saw the train molecules, and the rank-3 team needed 20 chunks of the pipeline plus fold-honest
retrains of every member. Instead use molecules that are NOT in train, where nothing needs barring:

1. Enveda-180 Zenodo release, structures absent from train.parquet (host-allowed, forum 745148 / 765066: about
   3,719 structures, 14.5k spectra, same instrument). Keep those whose metric key is in the fork's PubChem /
   COCONUT pools (class-2-like); the rest are class-3-like and serve the VA line.
2. MetaSci timsTOF Pro 2 standards (MassIVE MSV000101494), structures absent from train. Not verified by us;
   known through istinetz's public 100-molecule set (`istinetz/v7c-100mol-val`, CC0: `test.parquet` in the
   competition schema + `truth.parquet`, 100 molecules, 218 spectra [M]). That file is a ready smoke input for
   the mechanics; its np-examples part is in train, so only its non-train rows count as honest.
3. The six Enveda labdane spectra (Zenodo 20772997).

Format as `test.parquet` (same columns), at most 400 molecules, 1 to 5 spectra each with the test's adduct mix;
run the patched fork once in full mode with `COMP` pointed at it (the notebook already builds a `smoke_comp`
directory, so the redirection exists). Cost: one full pipeline run, 4 to 5 GPU h of our weekly quota (the
scorer stages need the GPU, so a CPU kernel is not an option). Output: labelled lists with base position, library_max, weak
flag and all six scorer values per candidate.

Read-outs on the bank (script `scripts/eval_w4_bank.py`, to be written by the X3 agent):
- per scorer and per family: in-list MRR and top-1 on lists that contain the truth, split weak / non-weak and
  library-guarded or not;
- `a` = P(arm makes the truth leader | truth at base rank 2 to 5), `b` = P(arm removes a true leader), per arm;
- predicted public gain = `0.004 x (n2 x a - n1 x b)` with n1 = 35 to 44 true leaders and n2 = 7 to 10 answers at
  rank 2 in the public non-weak, non-library lists. Report it for (n1, n2) = (44, 10) and (35, 7).
- bias to state with every number: enveda-180-type truths are drug-like (the fork's E180X stage demotes them)
  and MetaSci standards are popular compounds. The bank measures in-list scorer strength and the gate; it does
  not predict the absolute board score.

**GPU budget (20 h):** one smoke commit of the patched fork 4.2 h; bank run 4 to 5 h; arms W4-a / b / c as fast
commits 0.3 h; X3 single run 0.7 h; reserve 2 h. Fallback only if 8 h remain.

**Kill thresholds:**
- Patch: any difference in `submission.csv` after cell 36 against the unpatched fork: fix before anything else.
- Bank: family in-list top-1 under 0.45 on non-weak, non-library lists: drop W4-b, keep W4-a only if `b` <= 0.03.
- Bank: W4-a needs `a >= 4.4 b + 0.10` (that is +1 net public molecule); otherwise ranks 2 to 25 only.
- Board: an arm at -0.004 or worse against our 0.527 submission is dead (one veto, no reruns). An arm at +0.004
  or better is confirmed only together with a positive bank read; the board alone cannot select (one molecule).
- Day 4 (12-11): if neither bank nor board shows a positive W4 arm, the scorers go to the VA shortlist only
  (W4-v) and the final keeps rank 1 locked.

### 2.2 Fallback: ICEBERG 2.1 intensity model fine-tuned on timsTOF train

- Why: it is the one disclosed recipe with a board number (SpectraAI 0.524 to 0.544; Japan OpenData Lab 0.535
  from ICEBERG / GLACIER initialisation). The fork's ICEBERG is the MassSpecGym checkpoint, never trained on
  timsTOF, sodium, ammonium or formate adducts; the fork feeds it [M+H]+ proxies ("H1N1" policy).
- Recipe: ms-pred (MIT, github.com/coleygroup/ms-pred, the full repository; the public T4 package
  `andreastoescher/casmi26-msp-iceberg-t4-v1` has only the 25 inference modules and Python 3.12 wheels, while the
  fork image runs Python 3.13 / torch 2.11, so use `ahmedberatozer/casmi26-iceberg`'s wheels for inference).
  Keep the fragment generator frozen; fine-tune `inten_contr` only. Data: all np-examples spectra (weight 3), NP
  tier structures of gnps / riken / massbank on any QTOF (weight 1.5), 30k enveda-180 structures stratified by
  mass (weight 1); [M+H]+, [M-H]-, [M+Na]+, [M+NH4]+ where the code supports them. MAGMA fragment DAGs for about
  45k structures on Kaggle CPU kernels (not GPU quota; about 2 s per structure, 5 kernels, 6 h). Two models:
  `cv` (identity fold 0 and the np-examples out) for the gate and `final` (everything in).
- GPU: 3 h per model at lr 1e-4, 3 epochs, batch 32, mixed precision: 6 to 8 h.
- Gate: on NP-TIMS same-formula lists, `cv` model in-list top-1 at least 0.05 above the stock checkpoint through
  the same inference path; otherwise stop.
- Integration: a dataset `casmi-iceberg-tims` with the two checkpoints and the training notebook; in cell 36
  `_ice_fuse.run_ice` gets the new checkpoint directory; W4's `r_fwd` uses it for all 25 candidates (ICEBERG on
  10,000 pairs: about 2 minutes at the 83 predictions per second in the fork log [M]).
- Risk: porting the ms-pred training loop and DAG preprocessing in 3 days. I give it 0.4 of finishing with a
  positive gate. Start it only when the primary is submitted and 8 GPU h are left.

## 3. Verdict on X3 and instructions for that agent

Code read: `src/casmi/fwdmodel.py`, `scripts/train_fwdmodel.py`, `build_fwd_data.py`, `eval_fwdmodel.py`. State at
03:24 UTC: tiny smoke run only (val cosine 0.20 after 60 steps on 240 spectra); `build_fwd_data.py` still
featurising; no real training yet.

Verdict: the code is clean and the evaluation script is the right shape, but the model class cannot be the
+0.010. A Morgan fingerprint to 1 Da bins network is the weakest published forward family (about half the
retrieval top-1 of ICEBERG in the ms-pred benchmarks), isomers of one formula differ in few fingerprint bits and
share most nominal-mass peaks, there is no negative signal in the loss, and the stack already holds six stronger
forward-type members. Expected value as a seventh RRF member: +0.000 to +0.002.

Text to forward:

> X3 changes, in this order.
> 1. Run the `base` arm once (40 minutes, one T4) as planned. Do not run `big`.
> 2. Change the gate in `eval_fwdmodel.py report`: the pass line is **in-list MRR >= 0.55 and top-1 >= 0.45 on
>    the C2-NP / NP-TIMS lists built on the b1 base and on R8 without fragment features**, and a positive ungated
>    k = 10 RRF delta on those bases with changed-leader precision >= 0.6. Drop the AUC 0.75 line (AUC against
>    list decoys does not predict rank-1 flips). Keep the R8 v1 base only as a reference: R8 already contains
>    fragment evidence.
> 3. If it fails, stop model work. Do not tune width, bins or weights.
> 4. If you get one more training run, make exactly these changes: (a) add a listwise term: for each training
>    spectrum sample up to 7 same-formula isomers from the training structures (group by formula; 90% of
>    structures have at least one) and add cross-entropy over cosine(predicted spectrum of each isomer, measured
>    spectrum) / 0.05, weight 0.5; (b) score with the defect kernel at 5 mDa and report 0, 5, 10 mDa; (c) sample
>    timsTOF spectra at 0.6 of every batch; (d) after the gate, refit a `final` model with the np-examples
>    included (they are the only NP timsTOF molecules and are excluded now as the evaluation panel).
> 5. Then switch to the primary build of FABLE_SCORER_1207 section 2.1: (i) the cell 36 dump patch with the
>    byte-identity check, (ii) the W4 fusion cell with arms a / b / c as constants, (iii) the external bank
>    builder (Enveda-180 Zenodo structures absent from train, test.parquet schema, at most 400 molecules) and
>    `scripts/eval_w4_bank.py`. Your `eval_fwdmodel.py` list functions (`list_ranks`, `fused_keys`, `boot_ci`)
>    carry over unchanged.
> 6. If the fwd model passed its gate, it enters W4 as a third family rank `r_n` (four-term RRF), never inside
>    `r_fwd`.

## 4. Public model datasets: usable as an extra RRF scorer?

Metadata and file lists read through the API on 12-07 (`scorer_ds_meta.py`).

| dataset | what it is | training code inside | in the 0.527 stack | verdict |
|---|---|---|---|---|
| develuse/casmi26-ultrams-head-20261206 | CLIP head (110 MB) on frozen UltraMS-Unsupervised embeddings + their "CAS9" molecule tower; spectrum to candidate similarity | no ("experiments/... in the CASMI26 repository", not public); backbone (200M parameters, 160.6M GNPS / MassIVE spectra) is a separate dataset | no | no. No code, a second undisclosed-data backbone, and their own measurement is on a 0.385 base |
| develuse/casmi26-ultrams-evidence-20261206 | pre-registration and metrics, "deliberately contains no code" | no | no | no (documents only). Their panel: +0.038 MRR on NP-DEV as a LightGBM feature |
| ryotakaki/casmi26-own-scorer-v1 | byte-identical retrain of sanpier/casmi-spectrum-model-v1 | yes (`train.py`, `prepare.py`, `model.py`, config) | yes, same weights (sha-identical) | no new signal. Useful fact: the kit reproduces bit-for-bit on a T4, validation MRR@25 0.484 |
| ryotakaki/casmi26-own-scorer-v80 | byte-identical rerun of popwenman v80 = bgunshui v2 | kit files, no train.py in this one | yes, same weights | no new signal. Validation MRR@25 0.660; 11 GPU h recipe |
| sid0sid/casmi26-v15-assets | Spec2FP v2 / v3, DreaMS-NP (464 MB), a pickled 213-feature OOF meta-ranker, analog engine | only the analog engine source; no training code for the models; ranker is a pickle | no | no. Spectrum to fingerprint is a different family from the forward members, but there is no code, the ranker needs their 213 features, and their own masked-NP class-3 number is 0.167 |
| jnliang/casmi26-scorer-v11-isomercross | v11 isomer discriminator, 2 checkpoints + model kits | model kits only; none of jnliang's 26 public notebooks is a training notebook | yes (cell 36, weights 0.08 to 0.14, two seeds) | already used; W4 uses it list-wide. Note the provenance gap (no training code) is shared by every team on the public stack |
| aideesis/casmi26-dn-model-v1 | de novo spectrum to SMILES transformer (410 MB) | no (inference helpers only) | no | not a scorer. Its insert scored 0.520 on a 0.522 base |
| andreastoescher/casmi26-msp-iceberg-t4-v1 | official ICEBERG 2.1 MassSpecGym checkpoints, ms-pred inference subset, Python 3.12 wheels | upstream ms-pred is public (MIT); this dataset has inference modules only | same model as the fork's ICEBERG slot | no new signal. Reference for the fallback only; wheels do not match the fork image |

None of the eight is a drop-in extra member. The only independent families among them (UltraMS head, Spec2FP /
DreaMS-NP) fail the host rule as posted (no training code) and are spectrum-to-structure encoders like our own
contrastive encoder, which already sits below the in-list bar.

## 5. Not verified

- The fork scorers' in-list strength (section 1.3) is from the authors' own statements and board deltas.
- MetaSci MSV000101494 content and size; the Enveda-180 Zenodo out-of-train count (forum numbers).
- Whether the fork's `COMP` redirection runs cleanly on a non-competition test file in full mode.
- The non-weak / weak split of the real test: the fork output we hold is a fast commit (12 real lists).
- What SpectraAI's forward model scores (lists, VT windows or both).
- Whether the rank-3 team applies a library guard upstream of the composite.
