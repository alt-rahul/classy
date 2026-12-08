# G2: literature and web scan for an independent NP signal (2026-12-08)

Agent G2, gold-hunt wave. Scope: MS/MS structure-identification methods, 2023 to 2026, that could add an
INDEPENDENT strong signal for natural products (NPs) on top of the 0.531 stack (library match, PubChem tier,
ICEBERG, GLACIER, six scorers in e160, rank-1 swap). Read first: PORTFOLIO, RESEARCH, FABLE_GOLD_1207,
FABLE_SCORER_1207, KAGGLE_INTEL (runtime notes). Nothing was pushed, submitted or trained. One CPU measurement
was made on existing bank-np output (section 3).

Marking: **[V]** read on the web in this session, **[D]** taken from our own docs (not re-read at the source),
**[M]** measured by me today, **[I]** inference, **[U]** could not be verified.

Units: private board about 276 molecules. One new rank-1 answer = +0.0036; one truth inserted at rank 2 = +0.0018.
A private gain of +0.007 is 2 net new rank-1 answers, or 4 truths placed at rank 2.

## 0. Verdict in ten lines

1. **The scan found no method that is at once strong on NPs, independent of our forward pair, eligible under the
   host rule and trainable before 12-11.** Every candidate fails at least one of the four.
2. The NP evidence explains the DreaMS-GINE board loss: inverse (spectrum to fingerprint / embedding) models are weak
   on NP isomer lists once analogs are split away. MIST on NPLIB1, PubChem same-formula candidates: top-1 0.618 on a
   random split and **0.124 on a scaffold split**; DreaMS nearest neighbour 0.088 [V, Coley audit repo]. All such
   models (MIST, JESTR, MVP, FLARE, DreaMS heads) are the same family as the vote that lost 0.02.
3. The only leak-free large inverse gain (MIST 9.6 to 40.3 with GLACIER-simulated spectra [D]) is a distillation of
   GLACIER, so it is not independent of our GLACIER vote, and it costs 20+ GPU h.
4. Forward models: nothing public beats ICEBERG / GLACIER. MARASON (28% vs 19% top-1 [V]) still has no released
   checkpoint and its training needs two 24 GB GPUs [V].
5. Learned fusion (MS-AGG, 11-30 [V]): +11 points over the best single scorer, but the gain comes from reference
   neighbourhood features (our analog propagation) and a listwise ranker (our killed LTR arm). JESTR adds nothing
   once FLARE and ICEBERG are in.
6. **Class prior measured and closed [M]:** on bank-np, when the truth is in the list but not at rank 1, rank 1 and
   the truth share the NPClassifier pathway in 91%, the superclass in 83% and the fine class in 59% of cases. An
   oracle pathway or superclass prior could fix at most 9 to 18% of in-list errors.
7. CSI:FingerID / SIRIUS / CANOPUS / MSNovelist: not runnable offline (login and web services [D]). No open
   re-implementation exists [V, search]. Formula tools (MIST-CF, msbuddy) do not address our error (isomers).
8. The only pool with real headroom is class 3 (about 38% of the test, 0 units held). The one eligible generator is
   FRIGID-base (official checkpoints host-approved [D], decoder pretraining code public [V]), but its published
   pipeline needs the MIST "aug" checkpoints whose eligibility is unanswered [V + D], so it must be driven by our own
   fingerprint model.
9. Top 3 (section 4): FRIGID-base class-3 insert P(private >= +0.007) about 0.07; NP-tier simulated-spectra inverse
   scorer about 0.05; fine-class swap veto about 0.03. **P(at least one reaches +0.007) about 0.12.**
10. Recommendation: do not spend the remaining GPU on a new model family from this list. If one bet is placed, it
    is the FRIGID stage-A / stage-B kill test (2 GPU h), because it is the only lever that draws on a pool the
    rank-2 levers do not touch.

## 1. Candidate table

Runtime context [D, KAGGLE_INTEL 9]: the fork's full run is 4.1 to 4.2 h measured (6 h quoted by one author) on T4 x2
with a 9 h limit; the safe budget for new work is about 120 min. "Rerun cost" below is for 400 molecules x 25
candidates unless stated.

| method | licence, training code | trainable on our data in 30 GPU h + 17 TPU h before 12-11 | rerun cost | retrieval top-1 (general) | NP evidence | independent of our stack? | integration point | verdict |
|---|---|---|---|---|---|---|---|---|
| MIST (Goldman 2023; `samgoldman97/mist` main_v2, maintained `coleygroup/MIST`) | MIT per our earlier check [D]; README states no licence [V]. Fingerprint + contrastive trainers public (`train_mist.py`, `train_contrastive.py`) [V]. Own subformula labeller, SIRIUS not needed [V] | Plain MIST: yes, a few GPU h. Published data is [M+H]+ only; other adducts "straightforward" but no workflow [V] | minutes | MSG formula-known 9.6 no-aug, 40.3 with 4M simulated spectra [D] | NPLIB1 scaffold, PubChem same formula: 0.124 / 0.261 / 0.348 top-1 / 5 / 10; random split 0.618 [V] | Family = inverse fingerprint model (FPNet, our encoder, DreaMS-GINE). The aug variant is GLACIER distilled: correlated with the GLACIER vote | reranker vote | NO as a vote. Aug recipe is top-3 item 2 |
| MIST 4M-aug checkpoint (`mist_msg_aug.ckpt`, Zenodo 23303289) | weights public; the simulator variant behind its synthetic spectra has no training code; host question 762228 unanswered [D] | not needed | minutes | 40.3 / 58.9 / 73.0 [D] | none published; Orbitrap / QTOF, CHNOPSClF | as above | vote | NOT ELIGIBLE (rule: weights need original training code) |
| MIST-CF | MIT [D], code public | yes | CPU / minutes | formula top-1 50.5%, top-5 73.2% on MSG [D] | none | independent but aimed at the wrong error: true formula is the majority formula in 86% of NP windows [D] | formula feature for class-3 generation only | NO (precondition for a generator, not a signal) |
| CSI:FingerID / SIRIUS 6 / CANOPUS / COSMIC | fingerprint prediction and structure search are login-bound web services [D]; no open re-implementation found [V] | no | not offline | CASMI 2016 / 2017 winner; CASMI 2022 best entry 57 of 222 (26%) [V] | CASMI 2017 NP category winner [D] | would be independent | - | NOT USABLE offline |
| FraGNNet (Young, TMLR 2025) | public repo, licence [U]; [M+H]+ only [D] | training from scratch: no (fragment DAG preprocessing + days) | as ICEBERG | MSG sim-track retrieval 46.6 with similarity-ranked decoys (own paper) [D] | none | redundant: same family as ICEBERG / GLACIER | - | NO (superseded) |
| MARASON (ms-pred) | MIT, training code public; **no checkpoint released**; training needs two 24 GB GPUs, hidden 256 for small GPUs [V] | no: full train on T4 / P100 is out of reach; needs MAGMA DAGs for references | about ICEBERG x 1.5 [I] | top-1 28% vs 19% best non-retrieval (dataset not named in the abstract) [V] | none | partly independent (uses reference spectra of similar molecules), but built on ICEBERG | would replace the ICEBERG slot | NO (cannot be trained in time) |
| ICEBERG 2.1 / GLACIER fine-tuned on timsTOF | MIT, in stack | done by others and by us | in stack | 36.2 / 39.5 [D] | ICEBERG NPLIB1 29% vs 20% next best (own paper) [V]; our W1 / W20: fine-tune = stock on NP [M+H]+ | this IS our stack | - | DONE (W1, W8, W20: no NP gain) |
| JESTR (`HassounLab/JESTR1`) | code public, licence [U] | yes (6 h on an A100 [D], about 15 to 20 T4 h) | minutes | MSG formula-known 11.8 [D]; 11.85 in MS-AGG [V] | NPLIB1 45.8% rank@1 (own paper, own candidate setup) [D]; Spectraverse PubChem pools 5.69 [V] | inverse contrastive family | vote | NO. MS-AGG ablation: adds 0.0 once FLARE + ICEBERG are present [V] |
| MVP (Hassoun lab) | code public (repo and HF space), licence [U] | yes | minutes | formula-known 14.0 [D] | none | inverse contrastive family; its consensus-query idea is free for us (task is per molecule) | vote | NO |
| FLARE (Hassoun lab, bioRxiv 2026.01.27) | HF space only; no repo, training scripts or licence found [V, search; bioRxiv returned 403] | unknown | minutes | formula-known 22.7; Spectraverse 18.7 [V] | none | rank correlation with JESTR 0.34 [D]; adds +2.4 points over ICEBERG + neighbourhood features in MS-AGG [V] | vote | NO (no training code or licence; inverse family) |
| MS-AGG (Wang, Chen, Hassoun, arXiv 2611.40614, 11-30) | paper CC BY; code "assembled for release" at `HassounLab/MS-AGG`, not confirmed live [V] | not needed (LambdaMART on features) | CPU | MSG formula pools 46.98 vs ICEBERG 35.94; Spectraverse PubChem 41.73 vs FLARE 18.74 [V] | none | its 16 derived features are predicted-fingerprint Tanimoto and reference-neighbourhood products = our FPNet + analog propagation + N-1c network; the ranker = our LTR arm | fusion | NO NEW SIGNAL. Confirms: scores alone 40.7, neighbourhood features alone 24.9, both 47.0 |
| Two-stage DreaMS + reranker audit (arXiv 2611.28096) | no code | - | - | 31.05 recall@1; **a training-mean spectrum still gets 13.75**; learned peak-fragment similarity does not beat constant coverage [V] | none | - | - | WARNING, not a method: reranker gains on MSG are largely prior and mass feasibility |
| MassFormer | BSD-2-Clause [V]; code public | yes but pointless | minutes | CASMI 2016 R@1 about 15% [D] | none | redundant, weaker forward model | - | NO |
| 3DMolMS (`JosieHong/3DMolMS`, molnetpack) | **CC BY-NC-SA 4.0** on PyPI [V]; released weights trained with NIST20 [V] | retrain on our data possible, weak family | minutes | below ICEBERG in ms-pred baselines [D] | none | redundant | - | NO (NIST-trained weights; binned forward) |
| DreaMS (MIT) | in base assets | - | minutes | no retrieval gain as a backbone [D] | NN 0.088 on NPLIB1 scaffold [V] | tested on the board | - | KILLED on the board (-0.022) |
| MS-GPT (arXiv 2607.23607, `VIKI623/MS-GPT`) | Apache-2.0 [V]; **no training entry point in the repo** (cache build + evaluation only) [V]; checkpoints on an SJTU share; uses frozen official MIST encoders [V] | no | 100 samples per spectrum, speed not reported [V] | de novo MSG 10.2 / 13.2 top-1 / top-10 [V] | NPLIB1 17.1 / 27.6 [V] | independent (generator) | class-3 candidate source | NOT ELIGIBLE (no training code; MIST aug dependency) |
| FRIGID (`coleygroup/FRIGID`) | code Apache-2.0; decoder pretraining script included (`scripts/train.py`, `fp2mol_pretraining.yaml`); checkpoint licence not stated; Zenodo 23543494 [V]; official checkpoints host-approved [D] | decoder: no need. Its published input is `mist_canopus_aug` / `mist_msg_aug` fingerprints [V] = the unanswered checkpoints; must be driven by OUR 4096-bit Morgan r2 posterior | base 6.6 s per spectrum on an RTX 6000 Ada [V]; about 15 to 25 s on a T4 [I]; weak group only (about 160 molecules) = 40 to 70 min on the second T4 | de novo MSG 8.2 / 9.8 base; 9.1 / 12.2 with 10 refinement rounds (41 s) [V] | NPLIB1 13.3 / 20.2 base; 14.2 / 25.3 refined [V] | independent: the only candidate that reaches class 3 | candidate source, weak group, rank 2 or 3, never rank 1 | TOP-3 item 1 (long shot) |
| DiffMS, MADGEN, MS-BART, MSNovelist | public; MSNovelist needs SIRIUS | - | DiffMS 131 s per spectrum [V] | MSG top-1 2.3 / 1.3 / 1.3 / 0 [D] | NPLIB1 8.3 / 2.1 / 7.5 / 5.4 [V, FRIGID table] | - | - | NO (superseded by FRIGID; public inserts read 0.000 / -0.002 [D]) |
| LLM agent + de novo tools (arXiv 2611.03308) | - | - | needs an LLM, no internet in the rerun | out-of-distribution top-1 2% to 38% on 100 MSG analytes [V] | none | - | - | NOT USABLE offline |
| NPClassifier (`mwang87/NP-Classifier`) | MIT code, CC0 models and ontology; weights by download script; a `training` folder exists, contents not confirmed [V] | not needed: COCONUT CSV already carries `np_classifier_pathway / superclass / class` (CC0) [M, local file] | lookup | - | - | independent but too coarse (section 3) | class prior | CLOSED by measurement |
| Spec2Class (Weizmann; HF `VickiPol/*`, MIT on one card) | binary models public; training code not found [V] | own spectrum-to-class model: under 1 GPU h | CPU | 43 plant classes [V] | plant metabolites | as above | class prior | CLOSED with the prior |
| CASMI 2022 entries | - | - | - | best: Duhrkop 57 / 222 priority (26%), 64 / 219 bonus; Nikolic 21 / 55 [V] | - | SIRIUS-line again | - | nothing transferable beyond what RESEARCH 6 has |
| CSU-MS2, FIORA-OS, UltraMS | FIORA / UltraMS: no retrieval numbers [D]; CSU-MS2 not checked again | - | - | - | none found | - | - | no evidence |

## 2. What the 2026 literature says about our situation

- **Inverse models on NP isomers are near noise without close analogs.** The Coley audit [V] reruns unmodified MIST:
  NPLIB1 same-formula retrieval falls from 0.618 (random split) to 0.124 (scaffold split); MassSpecGym formula pools
  from 0.840 to 0.231. Class-2 test molecules ("no public spectra") are the scaffold-split case. Our FPNet, encoder
  and the DreaMS-GINE vote all sit in this family. Adding another member (JESTR, MVP, FLARE, MIST) repeats the
  board experiment that lost 0.02.
- **Reranker gains on benchmarks are mostly not structure discrimination** [V, 2611.28096]: a mean spectrum keeps
  13.75% recall@1; swapping the query for another molecule's spectrum costs only 9 points; learned peak-fragment
  similarity does not beat constant coverage. This matches our bank experience (bank +0.017, board -0.022).
- **Fusion** [V, MS-AGG]: the largest published late-fusion gain comes from adding reference-neighbourhood features
  to a forward-model score (ICEBERG + derived 44.6 vs ICEBERG 35.9), then a second, unlike scorer (+2.4). We
  already hold both ingredients (analog propagation, N-1c network, six scorers). There is no new feature family in
  the paper.
- **Forward models remain the only signal that separates NP isomers** (ICEBERG 29% on NPLIB1 vs 20% next best [V]),
  and ours are already fine-tuned and fused. No 2026 forward model with public weights beats them [V, searches for
  2611 preprints returned none].

## 3. Class prior: measured kill test [M]

Question: can a compound-class prior (NPClassifier labels of candidates, class predicted from the spectrum) fix
rank-1 errors? Upper bound = share of in-list errors whose rank 1 and truth carry different labels.

Data: `dist/kaggle/output/casmi26-0527-bank-np_v1/bank_lists_fork.csv` and `bank_lists_final.csv` (222 np-examples),
truth from `data/processed/bank_np/bank_truth.parquet`, labels from the local COCONUT 2.0 CSV (738,793 rows;
pathway 92.9%, superclass 79.7%, class 75.3% filled) joined on plain InChIKey14 (stereo removed, no tautomer
canonicalisation). Scripts: scratchpad `g2/cls.py`, `g2/cls2.py` (not committed).

| lists | n | truth at rank 1 | errors with truth in list | both labelled | pathway differs | superclass differs | fine class differs |
|---|---|---|---|---|---|---|---|
| fork, all 222 | 222 | 169 | 50 | 43 / 40 / 39 | 4 (9%) | 7 (18%) | 16 (41%) |
| fork, honest-95 | 95 | 75 | 20 | 19 | 2 (11%) | 4 (21%) | 9 (47%) |
| final (swap + NLC), all 222 | 222 | 167 | 52 | 45 / 42 / 41 | 4 (9%) | 8 (19%) | 16 (39%) |
| final, honest-95 | 95 | 74 | 21 | 20 | 2 (10%) | 4 (20%) | 9 (45%) |

Also: only 58% of top-5 candidates carry a label, and the top 5 hold 1.15 distinct pathways, 1.4 superclasses and
1.6 fine classes on average.

Reading [I]: pathway and superclass are almost constant inside our lists, so a prior at those levels is blind. The
fine class differs in about 40% of errors, but telling fine classes apart among same-formula isomers is the isomer
problem itself, which the six scorers already attack. Oracle ceiling on the public rank-2 pool (about 10 answers):
superclass 1.8 molecules = +0.007; a realistic predictor with 40% recall and some false flips gives +0.002 or less.
Caveat: bank-np is leak-inflated (MRR 0.85) and the np-examples are famous NPs; the share, not the count, is the
finding. CLOSED as a rank-1 lever.

## 4. Top 3 actionable, with honest odds

| # | method | expected private gain (range) | P(private >= +0.007) | GPU h | agent h | ready by 12-11? |
|---|---|---|---|---|---|---|
| 1 | FRIGID-base class-3 insert, driven by our own fingerprint posterior | +0.002 (-0.001 to +0.008) | 0.07 | 2 (kill test) + 1 (commit) | 12 to 14 | only if started on 12-08 / 12-09 |
| 2 | NP-tier simulated-spectra inverse scorer (MIST-aug recipe in our own code) | +0.001 (-0.004 to +0.008) | 0.05 | 20 to 25 | 12 to 16 | no margin |
| 3 | Fine-class consistency veto on swap fires | +0.001 (-0.001 to +0.003) | 0.03 | under 1 | 3 to 4 | yes |

P(at least one of the three reaches +0.007) is about 0.12 [I]. These are not independent of the levers in
FABLE_GOLD_1207: items 2 and 3 draw on the same rank-2 pool as the swap family.

### 4.1 FRIGID-base class-3 insert (the one lever on an untouched pool)

- Why it is first: class 3 is about 38% of the test and holds 0 units; every other lever competes for about 10
  public rank-2 answers. A hit at weak rank 2 is worth +0.0018 private and costs almost nothing when it misses (the
  weak group's ranks 2-25 hold about 0.001 [D]).
- Why the odds are low: public de novo inserts read 0.000 and -0.002 [D]; our weak-group VA inserts read h = 0 on
  three arms [D]; FRIGID's 13.3% NPLIB1 top-1 is with an in-domain MIST-aug fingerprint and analogs in training.
  With our timsTOF fingerprint model (below the retrieval bar) and true novelty I expect 1 to 3% top-1 on class 3
  [I]. +0.007 private needs 4 truths at rank 2 = about 4% of the roughly 105 private class-3 molecules.
- Eligibility: decoder pretraining code is public and the official checkpoints are host-approved; do NOT load
  `mist_*_aug.ckpt`. Input = our own 4096-bit Morgan radius-2 posterior + formula (top 1 or 2 formulas of the
  list). The fingerprint definition must match FRIGID's bit for bit (radius, size, chirality, RDKit version).
- Build: (A) oracle test on a Kaggle GPU kernel: true fingerprints + true formulas of 300 held-out NP structures;
  pass = truth in the top 10 for at least 25%. (B) our posterior on the np-examples under the class-3 mask; pass =
  truth among the 25 outputs for at least 8% of molecules. (C) insert cell: weak group only, the generator's top
  output at rank 2 only when it has the list formula, is not already in the list and beats the weak leader on both
  GLACIER and V10; else rank 3. Fail closed. Rerun on the second T4 with a time guard of 70 min.
- Kill: A or B fails = stop (2 GPU h spent). Board: one arm vs the same-day base, veto at -0.004.
- Not verified: T4 speed and memory for the 247M decoder; that the second T4 is idle during the fork's weak-group
  stages; whether stage A has ever been run by us (ROADMAP R15 was planned, I found no result).

### 4.2 NP-tier simulated-spectra inverse scorer

- Recipe [D, RESEARCH roadmap item 2]: simulate the NP tier with our GLACIER (stock or fine-tuned), train a
  subformula-token transformer on real + simulated pairs with a candidate-contrastive loss, score all 25.
- Evidence for: the only large leak-free inverse gain (9.6 to 40.3); CHU1PC (0.536) discloses "Subformula-Single XL"
  models trained on train + GLACIER synthetic spectra over NP structures [D].
- Evidence against: the student inherits GLACIER's errors, so it is the least independent of the "independent"
  options; outside inverse vote lost 0.02 on the board; 6 to 10 T4 h of simulation + 9 h of training + a fold-honest
  gate leaves no board read before finals.
- Recommendation: do not start. Listed because it is the best-supported recipe in the literature, not because it
  fits the calendar.

### 4.3 Fine-class consistency veto

- What: train a small spectrum-to-NPClassifier-class model on train spectra (labels by COCONUT join, own code, under
  1 GPU h). Use it only as a veto on swap fires: a challenger whose fine class contradicts a confident (p >= 0.9)
  prediction does not take rank 1. It cannot add fires, only remove wrong ones.
- Ceiling from section 3: a few lists in 400; worth at most one avoided wrong swap per board (+0.0036 private).
- Kill: on bank-np swap fires, the veto must remove at least 1 wrong fire and 0 right ones.

## 5. Not verified / open

- FLARE code, licence and NP numbers (bioRxiv returned HTTP 403; search found only the HF space).
- Licences of JESTR, MVP, FraGNNet repos; whether `HassounLab/MS-AGG` is live.
- MIST licence: README silent; our earlier note says MIT for `coleygroup/MIST`.
- NPClassifier `training` folder contents; Spec2Class training code and accuracy.
- MARASON's benchmark dataset for the 28% vs 19% figure (abstract only).
- ICEBERG 29% vs 20% on NPLIB1 is from a search snippet of the paper, not the table itself.
- CSU-MS2, FIORA-OS, UltraMS: no new information found; not re-checked in depth.
- All 2026 arXiv numbers are from abstracts or HTML pages read through a summarising fetch, not from PDFs.

## 6. Sources

Web, this session: arxiv.org/abs/2611.40614 and /html/2611.40614 (MS-AGG); arxiv.org/abs/2611.28096 (two-stage
audit); github.com/coleygroup/Audit_ML_MS_analysis `DETAILED_RESULTS.md` (MIST / NN / DreaMS on NPLIB1 and MSG,
random vs scaffold); github.com/coleygroup/ms-pred (README: MIT, checkpoints, MARASON without checkpoint, hardware);
raw.githubusercontent.com/samgoldman97/mist/main_v2/README.md; raw.githubusercontent.com/coleygroup/FRIGID/main/README.md;
github.com/VIKI623/MS-GPT; github.com/mwang87/NP-Classifier; arxiv.org/abs/2502.17874 (MARASON);
arxiv.org/abs/2611.03308 (LLM + tools); fiehnlab.ucdavis.edu/casmi/casmi-2022-results (via search);
pypi.org/project/molnetpack (3DMolMS licence, via search); nature.com/articles/s42256-024-00816-8 (MassFormer
licence, via search); Spectraverse (Anal. Chem. 2026, via search); Spec2Class HF model cards (via search).
Ours: PORTFOLIO, RESEARCH, FABLE_GOLD_1207, FABLE_SCORER_1207, KAGGLE_INTEL, W8_ICEFT, W15_NP_JUDGE, ROADMAP;
bank-np output and the local COCONUT CSV for section 3.
