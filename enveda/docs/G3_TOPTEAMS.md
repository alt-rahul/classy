# G3 - whole-history mining of the teams at 0.540 or more

Date: 2026-12-08, board CSV of 18:47 UTC, code tab pass of 18:50 UTC, forum pass of 19:00 UTC (273 topics, 880 messages), dataset search pass of 19:20 UTC.
Scope: every public trace (forum, notebooks in all listed versions, datasets, mounted dataset names) of the 68 members of the 42 teams at 0.540 or more, plus the 112 members of the 0.535 to 0.539 teams as a second ring.
All third-party code was read statically. Nothing was executed, posted or published.

## 0. Bottom line

1. The leaders are silent. The 68 members of the teams at 0.540 or more wrote 19 forum messages in the whole history, none with a method beyond what FABLE_GOLD_1207 and FABLE_INTEL_1207 already hold. Between them they own 2 competition notebooks and 6 datasets that are public. There is no hidden recipe to copy.
2. What the board itself says: gains of +0.008 to +0.019 over the public line were reached by several independent teams in a handful of submissions (section 2). That is the signature of components validated offline (own models), not of board tuning. The only disclosed mechanism in that range is an own forward MS/MS model fine-tuned on train.parquet (SpectraAI 0.547 in 19 submissions).
3. Three usable finds, ranked in section 1: (A) jnliang published the training code and the CV exclusion lists of the four base scorers today, which gives us an honest NP bank and closes a compliance gap; (B) Iglovikov's public stores show full-bit FPNet scoring of the whole PubChem tier, a recall mechanism we have not tried; (C) a small cell family (MASS-TOP8, yangxiao1999 np-fusion-head) that is cheap to measure offline.
4. Position warning: 0.531 is a tie of 908 teams, ranks 190 to 1097. Bronze ends at rank 715. We are at rank about 736, so inside the tie but below the bronze line. Any +0.001 on public moves us above rank 190.

## 1. Items ranked by actionability

### A. jnliang training code and CV split: honest NP bank plus compliance closure

- Evidence: dataset `jnliang/casmi26-scorers-training-code` (published 2026-12-08 13:14 UTC, CC0). Holds the original training scripts and kits for V7 XInst, V7 CrossPhys, V9, V10, V11, and `checkpoint_configs.json` (12 checkpoints with sha256). Training data is train.parquet only.
- Two-stage protocol stated in its README: Stage 1 trains CV checkpoints (`best_validation_*.pt`, `v7_*_xinst_best/`) with 7,718 molecules excluded (`cv_excluded_train_inchikey14.csv`). Stage 2 refits `final_*` on 100% of train. The e160 stack and all its descendants (ours included) load `final_*`, or CV plus final blends for V10 and V11.
- The exclusion set includes `timnp_cv500_inchikey14.csv` = "TimNP-CV-500": 500 real Enveda timsTOF natural products (206 from enveda-np-examples, 294 from enveda-180), 457 Murcko scaffolds, 3,019 spectra. I checked the file: 500 rows, 206 np-examples.
- The Stage-1 checkpoints already ship inside `jnliang/casmi26-scorer-v7-xinst`, `-v7-crossphys`, `-v9-fwdfrag`, `-v10-fwdfrag`, `-v11-isomercross` (file lists checked). Our docs knew the `best_validation_*` files existed (FABLE_GOLD_1207, FABLE_SCORER_1207); what is new is the published exclusion list, which tells us exactly which molecules those checkpoints never saw.
- What it gives us:
  - An honest NP bank. Run the fork on the 206 np-examples molecules of TimNP-CV-500 with the Stage-1 checkpoints swapped in. The four neural scorers are then leak-free on real timsTOF NP spectra, which removes the "bank-np is leak-inflated, use as harm filter only" limit for the swap gate and the rank-1 arms. FPNet, the library and the NP tables still leak and must be masked as in bank-np.
  - Compliance: the four base scorers now have host-rule training code. This was an open point in our disclosure.
- Compliance: clean (CC0, train.parquet only, code present).
- Build cost: about 0.5 day. One bank-kernel variant (checkpoint paths, molecule filter, masks) and one GPU run of base length. No new model.
- Why first: our binding constraint is not ideas but the lack of an NP panel we can trust for gates. Every surviving arm (swap, NLC, GL-ft, cap) and every item below can be judged on it.

### B. Full-bit FPNet scoring of the whole PubChem and VT tiers (no ECFP4 pre-shortlist)

- Evidence: `iglovikov/casmi26-pubchem-fp` (135 GB). `pc_fp_sel.npy` is 135,414,750,559 bytes for 105,875,489 rows = 1,279 bytes = 10,232 bits per row, which is the public FPNet 10,226-bit fingerprint, packed. Also `delta_pc` (36,303 rows) and `growth_pc` (11,177 rows). `iglovikov/casmi26-vt-fp`: 47,702,392 rows, same fingerprint-bit hash, RDKit 2026.03.3. Licence "Unknown", no builder code.
- Inference (not a disclosure): he scores every PubChem-tier and VT row in the precursor mass window with all FPNet bits. The public PubChem channel first cuts to the ECFP4 top 5,000 and scores only those. Team Vladimir Iglovikov is at 0.541 after 15 submissions (0.541 was already reached at 7).
- Status with us: not tried. No PORTFOLIO row covers the prefilter. G1_GAP puts in-PubChem truths that we miss at about 18%.
- Step 0, zero cost: on bank v1, for each in-PubChem truth that is not in our top 25, record whether it was lost at the ECFP4 prefilter or after it. If fewer than a quarter are lost at the prefilter, kill the item.
- Step 1, if step 0 passes: build our own store (FPNet-selected bits for the PubChem tier, about 100 to 150 CPU hours, shardable over Kaggle CPU kernels), then a mass-window scan at inference.
- Compliance: his dataset has no builder and no licence, so it is not usable in a final as is. Our own rebuild from PubChem structures is clean.
- Risk: evidence is one solo at 0.541. Runtime of the scan on 400 test molecules has to fit the rerun budget (G4).

### C. Own forward model fine-tuned on train.parquet, used as more than a drop-in

- Evidence: forum topic 765430 (SpectraAI, 0.547 in 19 submissions: own forward MS/MS model, MassSpecGym pretrain plus train.parquet fine-tune, on top of the public 0.524 inputs). Topic 765986 (zhenruiweng: GLACIER fine-tuned on train.parquet, 0.532, notebook now private). Topics 765678 (CHU1PC), 765066 and 750330 (Japan OpenData Lab, 0.535). Data prep visible in `barnobarno/casmi26-magma-part-1`, `-2`, `-3` (MAGMa trees of train.parquet in the GLACIER and ICEBERG format, CC0).
- Status with us: GL-ft exists as a drop-in rider. X3 (own forward model) is KILLED. G5 killed the own encoder as an arm.
- What is left untried: fine-tuning ICEBERG as well as GLACIER, and giving the fine-tuned pair its own weight in the isomer fusion instead of a drop-in at the stock weight. Judge on the honest bank of item A.
- Compliance: clean when we train ourselves (ms-pred MIT, MassSpecGym, train.parquet).
- Build cost: 1 to 2 GPU days. Expected gain from the public evidence: +0.001 for the drop-in alone, up to +0.016 for whatever SpectraAI does on top, which is undisclosed.

### D. MASS-TOP8 cell (cheap rider)

- Evidence: `hewulayu/casmi26-mass-top8-ours`, `-lead`, `-smoke` (2026-11-23). The team (正在认真想下一步呢) moved 0.531 to 0.539 in one submission today, cause unknown.
- Mechanism: final cell, stable partition of ranks 2 to 8 that puts candidates within 7 ppm of the timsTOF band centre (-1.5 ppm) first. Rank 1 is locked. Reported offline +0.0015 on a 400-molecule cross-library holdout and +0.0018 on a second panel. A rank-1 variant reads +0.003 and +0.0067 offline but is switched off by the author.
- Status with us: not in the sanpier 0.531 code (grep count 0), not in PORTFOLIO.
- Compliance: clean (pure arithmetic on our own lists). Cost: one CPU cell, measurable on existing bank lists in an hour.
- Expectation: mostly formula-level ties are already resolved upstream, so likely neutral. Worth one offline read, no slot without it.

### E. yangxiao1999 np-fusion-head notebook (five mechanisms, unproven)

- Evidence: `yangxiao1999/casmi26-p495-np-fusion-head-1119` (team at 0.545, rank 23; one version, run 2026-11-20; fork of the taeyangg4 0.495 notebook). Mounts one hidden private dataset and `ahmedberatozer/casmi26-pubchem-tier`. Not covered by our earlier docs.
- Own cells:
  - Cell 16: private longer-trained spectrum model, 0.5 z(public) + 0.5 z(own).
  - Cell 38: linear same-formula reranker on ranks 2 to 12 (26 features, margin 0.4, rank 1 protected; author expects +0.001).
  - Cell 39: MMP class-3 generator (rdMMPA single cuts and linker cuts, empirical substitution rules with mass change and support, parents = top 16 analogs with similarity at least 0.35). Insert at slot 2 when terminal and linker generators agree within top 3, else slot 20.
  - Cell 40: "analogue-conditioned posterior" over the full PubChem tier mass window plus a LOTUS inventory search, with a plant gate (kingdom Archaeplastida, organism and reference counts).
  - Cell 41: rank-1 challenge among the top 3 from FRNet scores (pooled and per adduct view) plus a LOTUS documentation prior (plant, n_organisms, n_references), 17 embedded coefficients, self-contained on public inputs.
- Caveat: no board score for this version, and the team was at 0.510 (the public line) one week later, so none of these cells is proven. Their later +0.035 is undisclosed.
- Their "what did not work" table: own retrained FPNet lost on 7 swaps (0.418 to 0.443 vs 0.456) despite +26.5% offline Tanimoto; isomer reranker lost 0.020; FIORA-OS negative blend lost offline; Enveda-180 Zenodo overlay 0.490 = 0.490; library "plus" 1,653 rows 0.487.
- Usable part: cell 41 (17 coefficients, public inputs) and the cell 39 agreement insert can be replayed on the honest bank of item A. Cells 16 and 40 need their private dataset.
- Compliance: cell 41 coefficients have no trainer in the notebook, so we would refit on our own bank rather than copy. Cost: 0.5 day for the replay. Overlap: our VA inserts and LTR are KILLED, so priors are low.

### F. Second-ring assets, low value

| Asset | Team score | Content | Verdict |
| --- | --- | --- | --- |
| `yefenfei/casmi26-sota-vt-margin125`, `-gold-analog-ranker` | 0.536 | per-element LightGBM formula posterior, rank-2 hedge | author's own panel delta 0.00000, skip |
| `yjsshisfsf/casmi26-rrc2`, `casmi26-fragnnet-deploy-v1` | 0.535 | 3-seed GNN fragment-coverage reranker, val top-1 0.41 to 0.44 | no trainer, not compliant, skip |
| `bgunshui/casmi26-scorer-v8-model` | 0.538 | scorer v8, train.parquet only, kit files, CC0 | another scorer of the jnliang family; our scorer RRF arms were neutral |
| `agentili/casmi26-fr-reranker-blend` | below 0.535 | FRNet reranker blend | known family |
| `markbarney/casmi26-why-the-visible-test-is-not-a-holdout` | n/a | structure mask vs row mask: library search 0.915 vs 0.127 | supports the masking rule of item A |
| `miaoyu/casmi26-r1r2-v4-stage-b-code-v1`, `bnleft/casmi26-v12-eval492-bundle`, `sid0sid/casmi26-v17-final-assets` | below 0.531 | code or bundles | nothing new |

## 2. Board dynamics (the only place the leaders speak)

Board of 18:47 UTC: 7,150 teams. Gold rank 24 = 0.545. Counts: 42 teams at 0.540 or more, 117 at 0.535 or more, 189 at 0.532 or more.

Top: 0.578 Shehab Alshehabi (378 subs), 0.575 pjmathematician (410), 0.574 Terry and democat (0.553 to 0.574 in 2 subs today), 0.563 Aneesh & Yash & Vamshi, 0.562 trust CV !!, 0.561 Need luck., 0.559 trust LB, 0.557 Rafi Hai, 0.556 Ignis in Specu, 0.554 snehal, 0.552 Camaro, 0.552 istinetz, 0.550 Ben van Dugteren.

Low-submission teams in or near gold range (team-linked across our five snapshots):

| Team | Path | Reading |
| --- | --- | --- |
| Harveen Singh Chadha | 0.486 (5 subs) to 0.545 (8), now 12 | offline-built, not tuned |
| SpectraAI | 0.547 at 15 subs | own forward model (disclosed) |
| Vladimir Iglovikov | 0.541 at 7 subs | full-bit PubChem scoring (inferred) |
| Virtute | 0.480 (95) to 0.546 (99) | one component switched on |
| Dergousov Maksim | 0.527 (3) to 0.531 (7) to 0.539 (10) | public line plus one own component |
| Goodluck UCAS | 0.535 at 2 subs, 0.539 at 6 | same |
| RangerSnow | 0.461 (7) to 0.537 (31), now 0.540 | asked about MARINA-DB (Zenodo 23467495), unanswered |

One-step jumps today: Nyassy 0.500 to 0.541 (1 sub), hirune924 0.526 to 0.541 (3), jp_nerdery 0.526 to 0.543 (2), 2 kids tryna win 0.520 to 0.539 (2), winwinwin team 0.531 to 0.538 (3), 正在认真想下一步呢 0.531 to 0.539 (1). Between 09:26 and 18:47, 11 teams moved 0.531 to 0.532 and 5 moved 0.531 to 0.535.

Reading: the +0.008 to +0.012 step from the public line is reproducible by independent teams in one to three submissions. The fork-and-submit profiles at 0.532 to 0.536 look like a shared or since-hidden notebook, but none is public: `zhenruiweng/casmi26-s531ft` (0.532), `-s531` and the xhqm666 fork are no longer listed.

Top trajectories from `carsonrodrigues/kaggle-medal-line-tracker` (de-identified, reliable only at the top): istinetz 0.526 (11-30) to 0.550 (12-05) in about 14 submissions; Shehab 0.554 to 0.578 over 11-30 to 12-05; pjmathematician 0.562 to 0.575; DragonDu 0.529 to 0.545.

Code tab: frozen. No notebook above 0.531 and none created on 12-08. banany338 version tables: arms a+b 4-of-4 = 0.531 (no change), cap 20 = 0.531. listenj cap 8 and cap 30 = 0.531. Pending public reads: library guard 0.70 (`banany338` 0-531-explained v2) and arm c real (0-522-explained v27).

## 3. Forum result

- Messages by members of teams at 0.540 or more: 19. Shehab (robustness facts: largest test molecule 1159 Da, up to 16 spectra per molecule, a molecule with all 10 adducts), pjmathematician (disclosure posts are noise), istinetz (looped transformers "0 effect"), SpectraAI 765430, DragonDu 765672 (kozykappa + sanpier + stock ICEBERG and GLACIER + ISDB-LOTUS v5 as extra candidate source + small own rerankers on train.parquet), RangerSnow (MARINA-DB question), queue complaints.
- New since PUBLIC_FRONTIER_1208E: 765986 (zhenruiweng disclosure), 765989 (eligibility question on ICEBERG, GLACIER, analog_ranker3; unanswered).
- DragonDu's ISDB-LOTUS source is the one leader-confirmed ingredient that we tested and KILLED. His gain may come from his rerankers, not the source.

## 4. Test-set composition

Nothing new in public. No leader or host message on NP vs drug share, PubChem novelty, adduct or instrument mix beyond the host facts already in FABLE_INTEL_1207 (about 400 molecules, class breakdown withheld, class 3 defined as not reachable by retrieval from PubChem and COCONUT, max 1159 Da, up to 16 spectra, 10 adducts). The only numbers are the validation mixes that two top teams chose for classes 1/2/3: istinetz 18/44/38 and Need luck. 19/50/30 (`ttyn4519/casmi26-aprio3way-oof-lists-20261204`, `istinetz/v7c-100mol-val`). Both put about one third on class 3, where the public stack has near-zero recall. Shake-up topic 765419 has opinions only.

## 5. Confirmed by leaders and not tried by us

| Method | Who | Tried by us |
| --- | --- | --- |
| Own forward model with own fusion weight | SpectraAI 0.547 | drop-in only (item C) |
| Full-bit tier scoring | Iglovikov 0.541 (inferred) | no (item B) |
| Own rerankers on train.parquet on top of the public stack | DragonDu 0.545 | LTR KILLED, but judged on a leak-inflated bank; re-judge on item A |
| Class-3 validation at 30 to 38% of the panel | istinetz, Need luck. | no class-3 panel in our gates |
| Leak-free scorer checkpoints for local evaluation | jnliang (author of the scorers) | no (item A) |

## 6. Not verified

- Private datasets and private notebooks of every team; all inferences on Iglovikov and on the jumpers are from file shapes and board paths.
- The yangxiao1999 cells have no board score. MASS-TOP8 numbers are the author's.
- Tracker linking below the top 15 is unreliable and not used.
- No kernel versions other than the listed current ones could be pulled for deleted or privatised notebooks.

## 7. Files

Scratch (not committed): `<scratchpad>/g3/` with `board/`, `forum/` (273 topics, `flat.json`), `api/` and `api2/` (member kernel and dataset lists), `nb/`, `cells/yx_*.py`, `ds*/`.
