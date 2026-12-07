# Path from 0.527 to 0.541+: levers, evidence, day plan (2026-12-07)

Author: research lead (Fable). Gathered 2026-12-07 14:30 to 15:30 UTC. Deadline 2026-12-14 23:59 UTC.
Read-only on Kaggle (API reads of the forum, board, dataset pages, notebook sources and run logs as text).
Nothing was submitted, pushed, posted or voted. No third-party code was executed. No NIST data is proposed.
Marking: **[F]** fact with source, **[M]** read by me today from a log or file, **[I]** inference.

Units: the public board has 124 molecules. One molecule at rank 1 = 0.0081. Rank 2 to rank 1 = +0.0040.
Rank 3 to rank 2 = +0.0013. Gold needs +0.014 = 3.5 net rank-2-to-1 moves, or 1.75 new rank-1 answers.

## 0. Top 5 levers, ranked by expected public gain per build-hour

Base for all of them: our 0.527 fork + the sanpier swap cell (in flight, expected 0.531). Gains below are on top
of that base and do NOT simply add: levers 1, 2 and 4 draw on the same pool of about 10 public answers that sit
at rank 2 (section 3).

| # | lever | expected public gain (range) | build h | gain per h |
|---|---|---|---|---|
| 1 | SWAP-B: the rank-1 swap extended to ICE-covered lists under 6 of 6 agreement | +0.004 (-0.004 to +0.012) | 2 | 0.0020 |
| 2 | GL-ALL: all-adduct fine-tuned GLACIER on the lists that have no forward model today | +0.003 (-0.002 to +0.008) | 3 | 0.0010 |
| 3 | ICE-FT: timsTOF fine-tuned ICEBERG intensity model as a drop-in (completes the fine-tuned pair with W1) | +0.002 (-0.002 to +0.006) | 2 | 0.0010 |
| 4 | RRF-OPEN: list-wide k = 10 rank fusion, rank 1 open, with the fine-tuned forward pair as one voter (W2 upgraded) | +0.004 (-0.008 to +0.015) | 4 | 0.0010 |
| 5 | ISDB-RESCUE: in-silico LOTUS spectra as a second candidate source for the tail of non-library lists | +0.002 (0 to +0.008) | 8 | 0.0003 |

Blunt total: in-flight (swap +0.004, NLC +0.002) plus these five, allowing for overlap, gives a central public
score of 0.537 to 0.539 by 12-12. P(public >= 0.541 by 12-13) about 0.25; P(top 10, 0.552) under 0.05.
The line also moves (+0.0015 per day). Nothing public or disclosed supports a larger number.

### Lever 1. SWAP-B (rank-1 swap on ICE-covered lists)

- What: the sanpier cell fires only on ICE-blind lists (arm a, 4 of 4 jnliang scorers, cap 15) and already
  computes arm b (ICE-covered lists) for its audit file. Turn arm b on with a stricter gate: a same-formula
  challenger from ranks 2-25 takes rank 1 only if ALL SIX scorers (ICEBERG, GLACIER, V10, V9, V7, V11) score it
  above the leader, `library_max < 0.825`, leader not a placeholder; margin = min over the six z differences;
  cap `C2B_CAP = 10` lists of 400, separate from arm a's 15.
- Why: the rank-2 pool is the largest reachable one (about 10 public answers, ceiling +0.040) and the only public
  gain on it so far is arm a (+0.004 from about 5 public fires). About 60 to 70% of non-library lists are
  ICE-covered [I] and no public arm touches their leader under unanimity. Broad unlocks lost (-0.053 in October,
  0.448 and 0.359 for rank-1 weights 0.5 and 1.0 [M, adityaraj0612 notebook text]); the capped unanimous form is
  the only one that has ever gained.
- Assets: none new. `sanpier/casmi26-lb-0-531-neural-rank-1-swap` cell 41 (text copy in the scratchpad:
  `frontier_1207c/sanpier_cell41.txt`), state export `_C2_E160_STATE`.
- Integration: `scripts/make_swap.py`: set `C2_ARM = 'ab'`, add the six-scorer gate and the separate cap for arm b.
  Runs last, after STRAT, NLC and any fusion. Fail closed as arm a.
- Kill test (cheap): commit-run audit file: arm b must fire on 5 to 12 of 400 lists; if 0 or over 20, re-tune the
  cap before a slot. Bank run (np-examples masked): swap precision under 0.65 among fires where leader or
  challenger is the truth -> no slot. Board: one A/B against the same-day swap base; drop at -0.002 or worse.
- Upgrade on 12-10: recompute the two forward votes with the fine-tuned checkpoints (levers 2, 3, W1).

### Lever 2. GL-ALL (forward model for the ICE-blind lists)

- What: the fork runs GLACIER only on real [M+H]+ spectra plus [M+NH4]+ / [M-H2O+H]+ proxies (policy H1N1) and
  runs nothing on negative-mode or Na / K-only molecules; those lists are fused from four scorers
  (`neg_lams = [0.48, 0.22, 0.16, 0.14]`, cell 36 line 815). A public checkpoint posted today covers all 10 test
  adducts natively.
- Asset [M]: notebook output of `hukumjailer/casmi26-glacier-posneg-fold0` (run 12-07 02:39, 5.3 h on a T4):
  `glacier_posneg_fold0/glacier_posneg_fold0.pt`, 60.5 MB, saved as `{state_dict, hyper_parameters}` with the
  stock hyper-parameters, i.e. the format of `ahmedberatozer/casmi26-glacier` `ckpt/glacier.pt`. Trainer
  `train_glacier_posneg.py` is in the notebook; inputs are `train.parquet` (asserts 0 NIST rows),
  `ahmedberatozer/casmi26-glacier`, `dmitriigluzdov/casmi26-identity-disjoint-validation-folds`. 986,493 train
  spectra of 212,730 molecules, identity fold 0 held out, 16 epochs. Fold 1 (`...-posneg-fold1`) and an ICEBERG
  twin (`hukumjailer/casmi26-iceberg-posneg-fold0`) were still running at 14:30 UTC.
- Evidence [M, author's log, held-out same-formula isomer groups]:

  | group | n | stock GLACIER MRR / rank-1 | fine-tuned MRR / rank-1 |
  |---|---|---|---|
  | negative-mode NPs | 350 | 0.597 / 0.386 | 0.728 / 0.580 |
  | [M+Na]+ / [M+K]+ | 200 | 0.572 / 0.400 | 0.656 / 0.510 |
  | positive NPs | 250 | 0.755 / 0.608 | 0.776 / 0.652 |

  The gain is where the fork has no forward model at all. No board score exists for it.
- Integration: cell 36. (1) `gl_fuse.run_gl(..., extra_args=['--ckpt', path])` as in W1. (2) Replace
  `_fw_gl_items_h1n1` by a pass-through of every spectrum whose adduct is in the checkpoint's `ADDUCT_MAP`
  (positive Enveda spectra need the trainer's -0.000548 Da shift; copy that line). (3) For lists that had no GL
  scores before, fuse five scorers: GL 0.30, V10 0.34, V9 0.15, V7 0.11, V11 0.10 (rank 1 locked, ranks 2-25,
  same-formula groups, as today). (4) Swap arm a then requires 5 of 5 on those lists. Keep the stock path on any
  load error or hyper-parameter mismatch.
- GPU: GLACIER is the cheap simulator (paper: 1.3 ms per spectrum on an A5000; the fork's whole GL step is inside a
  budget of at most 1,500 s). Blind lists are about 30 to 40% of 400; about 4,000 more candidates, under 10 min on
  the T4. Guard with `NB_T0` like the existing step.
- Kill test: offline on our bank (negative-mode and Na / K questions only): five-scorer order vs four-scorer order
  on ranks 2-25, need MRR +0.01; and count lists whose GL coverage appears. Board A/B against the swap base; a
  reading under base by 0.002 kills it.
- Public molecules it can move: negative-only 9 to 15, plus Na / K-only and over-budget lists; about 2 to 3 of
  them hold the truth below rank 1.

### Lever 3. ICE-FT (fine-tuned ICEBERG intensity model)

- What: ICEBERG carries 0.25 of the positive fusion weight with the stock MassSpecGym intensity model. Two public
  timsTOF fine-tunes of that model exist; neither is in any 0.52x notebook.
- Assets:
  - `odyssey189/casmi26-c-timsice-t1v5-dens20-v1` (MIT, 13.8 MB, `timsice_t1v5_dens20_inten.pt`): stated drop-in
    for `ahmedberatozer/casmi26-iceberg` `ckpt/inten.pt` with the unchanged `gen.pt`; trained on `train.parquet`
    only, official contrastive objective; producer code in `odyssey189/casmi26-c-release-1205-code`. Their own
    notebook used it for negative-mode scoring (board 0.468 on an older base, no A/B published).
  - `hjyact/casmi26-timstof-iceberg` (MIT, 10-28): `tims_ft3` and `tims_ft2` Lightning checkpoints + `ice_ft.py`.
    Author's held-out rulers (400 queries each): stock ICEBERG -0.018 / -0.004 MRR@25 when fused onto a list,
    fine-tuned +0.030 / +0.018, both checkpoints +0.036 / +0.017. Public probe by the adityaraj0612 group
    (10-31, ranks 2-10 only, on a 0.477 base): result not published.
  - `hukumjailer/casmi26-iceberg-posneg-fold0` when it completes (same author and trainer style as lever 2).
- Integration: cell 36, the `run_ice` call: point the intensity checkpoint at the fine-tuned file (same staging
  trick the cell already uses for `_stg`), generator unchanged. Check the state-dict keys against `inten.pt`
  statically before any run; fall back to stock on mismatch.
- Kill test: bank, positive same-formula groups, ICEBERG channel alone: rank-1 must rise by 0.02 or more over
  stock; else skip. Board: submit only stacked with W1's GLACIER drop-in as "FT-PAIR" (one slot, A/B vs base).
- GPU: no change (same model size, same candidates).

### Lever 4. RRF-OPEN (W2, with the fine-tuned pair as the forward voter)

- What: `1/(10+base_pos) + 1/(10+r_fwd) + 1/(10+r_x)` over all 25 candidates, rank 1 open, ungated (the rank-3
  team's rule [F, their README]). `r_fwd` = rank by mean z of fine-tuned GLACIER (lever 2 / W1) and fine-tuned
  ICEBERG (lever 3); `r_x` = rank by the hukumjailer fold-honest DreaMS-GINE scorer or, failing that, V10 + V11.
- Why: this is the only pattern disclosed above 0.54 (section 2): SpectraAI went from the public 0.524 to 0.547 in
  15 submissions with one fine-tuned forward model; "Need luck." (0.561) fuses the base with two own scorers.
  It is also where public notebooks lose when the voters are not fold-honest, hence the wide range.
- Assets: lever 2 and 3 checkpoints; `hukumjailer/casmi26-dreams-gine-fold0/1` (238 MB, trainer in the notebook);
  `scripts/make_rrf.py`, `scripts/rrf_cell.py` (ours, built).
- Integration: after cell 36 and before the swap cell. Needs scores for candidates outside same-formula groups:
  call the loaded scorers on the full top 25 (about 10,000 pairs; GLACIER under 10 min, ICEBERG about 20 min).
- Kill test: bank with the `best_validation_*` checkpoints: class-2 proxy MRR gain under +0.01, or precision of
  changed leaders under 0.5 -> run arm (a) only (ranks 2-25). Board: arm scored against the same-day base; if it
  reads -0.004 or worse, RRF-OPEN is closed and only its ranks 2-25 form stays.
- Two doses if the first reads flat: k = 20 (safer), and "open only when library_max < 0.5".

### Lever 5. ISDB-RESCUE (second candidate source, non-library lists)

- What: DragonDu (rank 27, 0.540) discloses exactly our base (kozykappa 0.527 + sanpier 0.531) plus "ISDB-LOTUS
  in-silico spectra v5.0.0 ... used as an extra candidate source" plus small own rerankers [F, topic 765672].
  For molecules without a library hit: entropy similarity of the query against the in-silico spectra of all NP
  structures in the precursor mass window; the best 10 that are not in the list are scored by fine-tuned GLACIER
  and may replace ranks 16-25, and enter ranks 3-5 when both scores beat the list's rank-3 candidate.
- Assets: `hemantkumarbk/isdb-np-insilico-msms-library` (1.1 GB, CC BY 4.0, 298k CFM-ID spectra of 149k NPs,
  mass-indexed, tautomer-keyed; starter notebook `hemantkumarbk/isdb-np-casmi-starter`); source Zenodo 14887271
  (CC BY 4.0). CFM-ID stock weights are host-cleared (topics 743774, 741912; METLIN-trained, not NIST). Rebuild
  the index ourselves from Zenodo for a final (CPU, 2 h).
- Kill test: masked NP panel: share of class-2 truths absent from the fork's top 25 but inside the ISDB top 10.
  Under 3% of molecules -> stop (the fork's pool already holds LOTUS; this only pays if its shortlist drops them).
- GPU: CPU lookup + about 4,000 GLACIER candidates.

## 1. Question 1: public pretrained MS/MS-to-candidate scorers

Retrieval numbers are the audited MassSpecGym formula-known track (HR@1 / @5 / @20, from docs/RESEARCH.md 2.2,
"MassSpecGym in the Wild", arXiv 2606.19624) unless marked. "Kaggle" = already a public Kaggle dataset.
T4 cost is for one scoring pass in a notebook with internet off.

| model | HR@1 / 5 / 20 | weights, training code, licence | Kaggle | T4 cost 400 x 25 / 400 x 200 | verdict |
|---|---|---|---|---|---|
| GLACIER (ms-pred, MIT) | 39.5 / 63.5 / 80.5 | MassSpecGym weights public, train code public | `ahmedberatozer/casmi26-glacier` (in base) | under 10 min / 40 to 80 min | in base; best simulator per GPU second |
| ICEBERG 2.1 (ms-pred, MIT) | 36.2 / 60.7 / 78.8 | same | `ahmedberatozer/casmi26-iceberg` (in base) | about 20 min / not affordable next to a 7 h fork run | in base |
| GLACIER fine-tuned on train.parquet, positive | isomer rank-1 0.574 -> 0.606 [author log] | trainer in notebook | `hukumjailer/casmi26-timstof-glacier-fold0` output | as GLACIER | W1 in flight |
| GLACIER fine-tuned, all 10 adducts | section 0 lever 2 | trainer in notebook | `hukumjailer/casmi26-glacier-posneg-fold0` output (new today) | as GLACIER | lever 2 |
| GLACIER fine-tuned, [M-H]- only | val loss only | builder + patch + data | `nguyenchicuong/casmi26-glacier-neg-fit-clean` output, `-neg-train` | as GLACIER | fallback for lever 2 |
| ICEBERG intensity fine-tunes | section 0 lever 3 | code in datasets | `odyssey189/casmi26-c-timsice-t1v5-dens20-v1`, `hjyact/casmi26-timstof-iceberg` | as ICEBERG | lever 3 |
| MIST 4M-aug (`mist_msg_aug.ckpt`, MIT, Zenodo 23303289) | 40.3 / 58.9 / 73.0 | weights public; the GLACIER variant that made its synthetic spectra has no training code; eligibility asked 11-27 (topic 762228), no host answer | `ahmedberatozer/casmi26-mist-msg-v1` holds the no-aug file only | CPU or minutes | best inverse model, complementary to simulators, but unanswered eligibility and Orbitrap / CHNOPSClF only. Not for a final |
| MIST no-aug | 9.6 / 22.1 / 41.1 | cleared (topic 757307) | yes | minutes | too weak |
| FLARE (Hassoun lab) | 22.7 / 50.0 / 75.2 | HF space `HassounLab/FLARE`, licence not stated | `theomainetucker/casmi26-flare-model` (CC0, a participant's own model, no train code seen) | minutes | skip: licence and provenance |
| MVP | 14.0 / 36.9 / 68.1 | Hassoun lab code | no | minutes | skip |
| JESTR | 11.8 / 33.5 / 61.5 | github.com/HassounLab/JESTR | `danieludekwe/jestr-massspecgym-weights` | minutes | skip |
| DreaMS (MIT) | no retrieval gain as backbone (audit) | HF / Zenodo 10997887 | several, one in base assets | minutes | similarity only |
| SpecBridge (DreaMS to ChemBERTa) | 6.7 corrected | arXiv 2601.17204 was withdrawn by the authors on 2026-03-03 for a preprocessing / evaluation problem [F, arXiv page] | - | - | dead |
| GLMR | 7.6 corrected | public | - | - | dead |
| MARASON | top-1 18.7 -> 27.8 over ICEBERG [paper abstract] | ms-pred code, no checkpoint released [F, repo README] | no | - | not usable |
| FraGNNet, ESP, MassFormer | below ICEBERG / GLACIER | public | no | - | superseded |
| CFM-ID 4 / ISDB-LOTUS | weak as a ranker | precomputed spectra, CC BY | `hemantkumarbk/isdb-np-insilico-msms-library` | CPU | lever 5 (candidate source, not ranker) |
| FIORA-OS, UltraMS, MS2DeepScore 2 | no retrieval numbers | open | participant packs | minutes | no evidence of board gain |
| MS-BART, MADGEN, DiffMS, FRIGID | de novo, top-1 2 to 3% | public | some | - | not a scorer; public inserts lost |
| CSU-MS2 | not checked this round | - | - | - | - |
| ICEBERG PubChem atlas (91.4M predicted spectra) | NIST'23-trained outputs | host-permitted (topic 745134) | no | CPU | NOT proposed: it is derived from NIST-trained weights and breaks our own rule |

Answer: no public pretrained model beats the simulators already in the fork. The gap to the disclosed 0.54+
teams is not a different architecture; it is the same simulators fine-tuned on the timsTOF train spectra and
allowed to vote on more of the list. Public fine-tunes with training code now exist for both simulators and for
all adducts, so the 1.5-day cost of training our own (X3 failed) is avoided. For a final, rerun the public
trainer in our own account (GLACIER 3.6 to 5.3 h on a T4) and attach our output; the host accepts third-party
weights unchanged when the training script and permitted data are provided (topic 746430, 11-23), but says the
user stays responsible for them.

## 2. Question 2: what teams at 0.535 and above disclosed

Board 2026-12-07 14:32 UTC (7,049 teams): 0.575, 0.575, 0.561, 0.559, 0.556, 0.554, 0.553, 0.553, 0.552, 0.552,
0.550, 0.550, 0.548, 0.547 (SpectraAI, now 15 submissions), ...; gold rank 24 = 0.541. All 253 forum topics were
mapped to board rank by author [M]. Only six teams in the top 45 have said anything about method.

| team (rank, score) | models | data | source |
|---|---|---|---|
| Need luck. (3, 0.561) | base pipeline + two own fold-honest scorers ("fwdlite v2", "D1b") in ungated k = 10 RRF with rank 1 open; a rank-3 BRICS insert behind an FPNet z gate | 7,951-question truth-barred bank | member's dataset README (FABLE_INTEL_1207 3.1) |
| istinetz (11, 0.550) | tunes the rank-1 decision on hard class-2 cases; fast path for library hits | 100-molecule real timsTOF check set (`istinetz/v7c-100mol-val`) | dataset |
| SpectraAI (14, 0.547, 15 subs) | public 0.524 notebook inputs + ONE own forward MS/MS model, MassSpecGym pretrain, fine-tune on train.parquet | MassSpecGym, MassBank, GNPS, public catalogues | topic 765430 |
| DragonDu (27, 0.540) | kozykappa 0.527 + sanpier 0.531 + stock ICEBERG / GLACIER + small own rerankers trained on train.parquet | ISDB-LOTUS in-silico spectra v5 (Zenodo 14887271) as an extra candidate source | topic 765672 (12-07) |
| CHU1PC (40, 0.536) | GLACIER fine-tuned on train (`casmi26-glacier-c7`, private), MIST CANOPUS-pretrain, FIORA-OS, own "Subformula-Single XL" models trained on train + GLACIER synthetic spectra over NP structures, own VT (`vt-own-v2`), NP conjugate fragments; UltraMS, FRIGID, DiffMS "under evaluation" | COCONUT, LOTUS, NPAtlas, ChEBI, LIPID MAPS, PubChem, GNPS, MassBank, Enveda-180 Zenodo v2 extras | topic 765678 (12-07) |
| Japan OpenData Lab (44, 0.535) | a fine-tune initialised from ICEBERG / GLACIER | Enveda-180 Zenodo extras, NPAtlas, HMDB | topic 765066 |
| RangerSnow (33, 0.537) | asks to train an own model on MARINA-DB predicted spectra (Zenodo 23467495) | - | comment in 745134, 12-03, unanswered |
| ranks 1, 2, 4 to 10 | nothing | nothing | - |

Lower but informative: abhishekgodara (95, 0.530) names three last-stage steps: in-test structure propagation,
source-genus consensus over LOTUS, published-example exclusion. qgasdg (80, 0.531) is the 0.524 notebook only.

Common ingredients of 0.535+ that the 0.527 public stack lacks [I]:
1. A forward model fine-tuned on the timsTOF train spectra (4 of the 6 disclosures: SpectraAI, CHU1PC, Japan
   OpenData Lab, Need luck.'s "fwdlite"). The public stack runs the stock MassSpecGym checkpoints.
2. That model votes beyond ranks 2-25 of same-formula groups: rank 1 open (Need luck. measured: final rank 1 =
   base rank 1 for 75 / 59 / 33% of C1 / C2 / C3 questions) and no "weak group off" switch.
3. A truth-barred validation bank or a real timsTOF check set to choose gates (Need luck., istinetz).
4. A second candidate source for NPs (DragonDu: ISDB-LOTUS; CHU1PC: own VT and synthetic-spectra models).
No team disclosed a de novo generator that works. Nobody at 0.54+ credits weak-group inserts.

## 3. Question 3: where the 0.527 loses points

0.527 x 124 = 65.3 units. With the community mix (C1 16%, C2 44%, C3 38%: about 20 / 55 / 47 public molecules,
2 unassigned) and our board forensics (c = 0.003 at weak rank 2, NLC +0.003, VT +0.012, h = 0 for weak VA):

| pool | public molecules | units held now | headroom | what can move it |
|---|---|---|---|---|
| C1, library hit (rank-1 lock, overlay) | about 20 | about 19 | +0.008 | nothing we hold (wrong-isomer library hits) |
| C2, truth at rank 1 | about 38 to 40 | 38 to 40 | - | must not be broken: every rank-1 arm risks -0.004 per wrong move |
| C2, truth at rank 2 (non-weak) | about 10 | 5 | +0.040 | swap arm a (took 1), lever 1, lever 4, fine-tuned votes |
| C2 / weak tail, truth at ranks 2-25 | 4 to 6 | 1.5 to 2 | +0.020 | NLC, lever 2 (negative and Na / K lists), WTR |
| C2, truth in the pool but outside the top 25 | 0 to 4 (not measured) | 0 | 0 to +0.030 | lever 5; forward scoring of a wider shortlist |
| C3 reachable by one edit, non-weak | about 3 | 1.5 | +0.012 | VA-NW (rank 3 only, about +0.002) |
| C3, weak group | 40 to 45 | 0 | closed | VT 0.000, VA h = 0, de novo inserts 0.000 / -0.002 |

Reading:
- The fork holds about 86% of what a database method can score (65 of about 76 units). The leaders' +6 units
  (0.575) fit inside the remaining +10 units of class 2 without any class-3 breakthrough [I].
- Design costs of the fork, in units: KEEP1 (rank-1 lock) leaves about 5 on the table at rank 2; the neg-mode and
  Na / K lists have no simulator (about 1 to 2); STRAT switches all scorers off in the weak group (about 1 to 2);
  the top-25 cut before scoring (0 to 2).
- What each lever can move on the public board: lever 1: 5 to 8 fires, 2 to 4 with the truth involved; lever 2:
  2 to 3 molecules; lever 3: 2 to 4 rank changes inside ranks 2-5; lever 4: 10 to 20 changed leaders (both
  directions); lever 5: 0 to 3 molecules.
- docs/TEST_FORENSICS_1207.md still binds: the local test is a placeholder, so none of this can be checked
  offline; fact filters and list-head guards are dead; the bank overstates the fork's scorers (they saw the
  np-examples), so board A/B is the only real test.

## 4. Question 4: probing plan (5 slots per UTC day, about 9 h to a score)

Rules:
1. Every arm is ONE change on the same-day base, so each reading is an A/B against a submission of the same day
   and account. Accept at +0.002 or more over its base; reject at -0.002 or less; in between, keep it only if it
   acts on lists no accepted arm touches.
2. Three slots go at 00:02 UTC (built and validated the day before). Two slots are held until the 00:02 arms
   read (about 09:30 to 11:00) and carry the stack of what read positive. One sequential stack step per day.
3. Arms on disjoint lists add; arms on the rank-2 pool do not. Disjointness: NLC (weak lists, ranks 2-25) |
   swap arm a (ICE-blind leaders) | lever 1 (ICE-covered leaders) | lever 2 (ICE-blind ranks 2-25, then arm a
   with 5 of 5) | lever 3 (ICE-covered ranks 2-25) | lever 5 (tail of non-library lists). Lever 4 overlaps all.
4. Last new mechanism: 12-11. Last submission that can still be read and selected: 12-14 about 13:00 UTC.
5. GPU: scoring reruns do not use our quota; commit runs and trainer reruns do. Trainer reruns (2 x 5 h) go on
   12-09 and 12-10, one at a time.

| day | 00:02 slots | held slots (after readout) | builds that day |
|---|---|---|---|
| 12-08 | (1) fork + swap; (2) fork + NLC + swap; (3) full stack as queued | (4) base + lever 1 with the stock six scorers (cap 10); (5) base + W1 GLACIER drop-in if validated, else W2 arm (a) | lever 2 cell (W1 agent: swap the checkpoint to posneg, widen items); lever 3 static key check; bank run overnight |
| 12-09 | (1) B1 + lever 2; (2) B1 + FT-PAIR (W1 + lever 3); (3) B1 + lever 4 RRF-OPEN k = 10 | (4) stack of 12-08 winners (new base B2); (5) lever 1 dose: cap 20, or 5 of 6 with both simulators required | rerun the GLACIER posneg trainer in our account (5.3 h); lever 5 offline kill test |
| 12-10 | (1) B2 + lever 2 + FT-PAIR; (2) the same + lever 1 recomputed with fine-tuned votes; (3) lever 4 second dose (k = 20 or library_max < 0.5) or lever 5 arm if its kill test passed | (4) stack of all positives (B3); (5) B3 minus its riskiest rank-1 component | rerun the ICEBERG fine-tune or take hukumjailer's twin; lever 5 build if alive |
| 12-11 | (1) B3 with OUR retrained weights (reproducibility A/B); (2) lever 5 on B3; (3) VA-NW rank 3 as a free rider on B3 | (4) B4 = best stack; (5) repeat of B4 (rerun noise) | freeze code; disclosure list of every dataset and trainer |
| 12-12 | (1) Final A candidate: B4 with rank 1 changed only by unanimous swaps; (2) Final B candidate: B4 + RRF-OPEN if it ever read >= +0.004, else B4 + lever 1 high cap; (3) spare | (4), (5) fixes only | - |
| 12-13 | repeats of Final A and Final B on the frozen datasets | spare | nothing new |
| 12-14 | at most 2 before 13:00 UTC, repeats only | - | select finals by 22:00 UTC |

B1 = the best of the three 12-08 00:02 slots. Slots used: 5 + 5 + 5 + 5 + 3 to 5 + 2 to 3 + 0 to 2 = 25 to 30
of about 34; the rest is reserve for failed reruns.

Finals: A = the stack whose rank-1 changes are all capped unanimous swaps (public and private behave alike: each
fire is one molecule, +-0.0018 on the private 276). B = A + the widest positive rank-1 arm. Do not pick two finals
that share RRF-OPEN: its sign on the private 69% is the least certain thing here.

Gold checkpoints: by 12-09 evening we need 0.533 or more on the board (swap + one of levers 1 to 3); by 12-10
evening 0.537. If 12-10 reads under 0.533, gold is off and the plan collapses to "hold silver with margin":
Final A = fork + swap + NLC, Final B = A + the single best positive arm.

## 5. Not verified

- No checkpoint was downloaded or loaded. Formats, sizes and metrics are from dataset pages, notebook sources and
  the authors' run logs. Lever 2's negative-mode numbers are same-formula isomer panels from train libraries, not
  Enveda isolation chemistry, and the fine-tunes saw the np-examples unless they fell in the held-out fold.
- Whether `gl_runner.py` accepts negative adducts at item-building time in the fork's packed copy (the trainer
  calls the same runner's collate on all 10 adducts with a smoke test, so the model path works).
- That the odyssey189 intensity file matches the key layout of the fork's `inten.pt` (stated by its author).
- DragonDu's split of +0.009 between ISDB candidates and own rerankers; SpectraAI's use of rank 1.
- The class mix and therefore every molecule count in section 3 (community estimates; no host figure).
- The sanpier 0.531 is still one account: none of the ten copies had a score at 14:40 UTC.
- CSU-MS2 and any model with an unrelated title on Kaggle or HuggingFace were not checked.

## 6. Sources

Kaggle (read through the API): topics 765672, 765678, 765430, 765609, 765296, 765066, 765273, 745134, 746430,
757307, 761105, 762228; board CSV 14:32 UTC; dataset pages `hjyact/casmi26-timstof-iceberg`,
`odyssey189/casmi26-c-timsice-t1v5-dens20-v1`, `nguyenchicuong/casmi26-glacier-neg-train`,
`hemantkumarbk/isdb-np-insilico-msms-library`; notebook sources and logs `hukumjailer/casmi26-glacier-posneg-fold0`,
`nguyenchicuong/casmi26-glacier-neg-fit-clean`, `adityaraj0612/casmi26-ice-tims-aditya`.
Web: github.com/coleygroup/ms-pred (README: checkpoints, atlas), arxiv.org/abs/2601.17204 (SpecBridge, withdrawn),
arxiv.org/abs/2502.17874 (MARASON), arxiv.org/abs/2511.06259 (GLMR, search result only), iceberg-ms.mit.edu (search result only). Zenodo 14887271 is cited from
topic 765672 and was not fetched.
Ours: docs/FABLE_INTEL_1207.md, HARVEST_1207.md, PUBLIC_FRONTIER_1207C.md, FABLE_LEVERS_1207C.md,
TEST_FORENSICS_1207.md, RESEARCH.md, PROGRESS.md; fork cell 36 (static read).
Working files: `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/gold/`.
