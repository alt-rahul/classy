# H2 intel - what lifts teams from 0.532 to 0.535+ (2026-12-13)

Snapshot 2026-12-13 18:17 to 18:45 UTC. Read-only: board CSV of 18:16 UTC (7,336 teams) against the CSV of 12-08
18:47 UTC (7,150 teams), forum topic list (285 topics, every topic posted or commented since 12-08 read in full),
one `ListKernels` pass (score and date sorts, 418 notebooks after dropping the other project's), 9 notebook pulls,
version lists of the four 0.532 notebooks, dataset search (6 terms, all datasets updated since 12-08) and 12 small
dataset files (READMEs, one CSV, one ported cell). No third-party code was executed. Nothing was posted, pushed,
forked or submitted. Forum links are `https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/<id>`.

## 0. Answer first

1. **There is no public recipe for 0.533 or more.** No forum post, notebook title, notebook version or dataset card
   since 12-08 claims a score above 0.532 with a method. The four 0.532 notebooks (cosmorin, mizeroluckygall,
   banany338, raunakdey07) are the same 41 code cells; the only differences are comments, figures and a final check
   cell. Nobody has published a cell on top of them.
2. **The 108 teams at 0.535 are not a shared recipe. They are the one-molecule quantum, found by board search.**
   The public set is about 124 molecules, so one truth moving from rank 2 to rank 1 is +0.004: 0.535 = 0.531 + one
   leader flip. Evidence that it is search, not a recipe:
   - of the 953 teams that were at 0.531 or 0.532 on 12-08, the share now at 0.533 or more rises smoothly with the
     number of new submissions: 0 new: 0%; 1-5: 2.8%; 6-10: 14.8%; 11-15: 19.1%; 16-20: 32.3%; 21-25: 44.7%;
     over 25: 56%. Movers used a median of 19 new submissions, stayers 8;
   - no team at 0.533 to 0.539 has 3 or fewer submissions in total (at 0.532: 2.3%, at 0.531: 8.7%). A copyable
     notebook always produces such teams; this band has none. Median total submissions in the band: 75;
   - the band is filled evenly (86 / 63 / 108 / 32 / 37 / 26 / 34 teams at 0.533 ... 0.539), with the peak exactly
     at base + 0.004;
   - four accounts of one notebook farm (adityaraj0612, hanzalatafzeel23, coder057, shalukumari456: ranks 344 to
     347, all 0.535, about 20 new submissions each, all notebooks private since 12-07) show the pattern: sweep with
     about 80 submissions, copy the winner to every account.
   A flip chosen this way has an expected private value of about zero. We should not spend slots hunting for it.
3. **Compliance warning for the 0.532 base (for H1).** The +0.001 of the 0.532 notebooks comes from
   `cosmorin/casmi26-neon-3neural-scorers`: 11 checkpoints plus inference and fusion scripts. The dataset holds **no
   training code and does not name its training data** (card: "Every scorer in this dataset was self-trained by
   cosmorin, with zero leakage from the competition test labels"; changelog 12-06 release, 12-10 documentation
   only). Under the host rule (weights need their training code and permitted data) these weights are not usable
   in our finals as they stand. A forum comment agrees: "My agent found several sets of model weights and datasets
   from unknown sources in these notebooks" (767339).
4. **What is actionable** (ranked in section 4): (A) the MASS-TOP8 cell, for which a line-by-line port to the 0.532
   notebook is now public; (B) a compliant ranks 2-25 KEEP1 fusion that swaps cosmorin's scorers for two new
   scorer datasets that do ship training code (c0nn1e np4ens, zjzdgrzh PhysBreak); (C) our own fine-tuned GLACIER
   as a drop-in. Each is worth about one molecule one place below rank 1 (+0.001). None of them is a known route
   to 0.535.
5. **Medal lines now:** gold rank 24 = 0.554. Silver rank 367 = **0.535** (the 0.535 tie is ranks 269 to 376).
   Bronze rank 734 = **0.532**, inside the 0.532 tie (ranks 526 to 1,690), so only 209 of the 1,165 teams at 0.532
   are in bronze. We are rank 1,835 at 0.531 (tie: ranks 1,691 to 2,220).

## 1. Forum since 12-08: every post on 0.532+ or on a method

No post from any team above 0.532 describes a method. The method posts are all from cosmorin (0.532) plus one
negative-results post.

| Topic | Author (team score) | Quote |
|---|---|---|
| 766558 (12-10) | cosmorin (0.532) | "The public stack alone scores 0.531; attach these scorers and the same notebook reaches 0.532 [...] A single cell at the end applies a 12-architecture orthogonal neural-physical fusion to ranks 2-25 only, after STRAT [...] Hybrid Z-RRF (0.75 z + 0.25 RRF_k4) [...] Strict KEEP1 (rank 1 never moves), a direct-library shield (lib >= 0.80 lists untouched), and fail-closed behaviour" |
| 766560 (12-10) | cosmorin | "Code cell 39 (NEW - neon17_12arch_fdb): [...] 55% 8 self-trained zero-leakage scorers [...] 45% cached e160 forward-fragmentation scorers (V10-FwdFrag 0.48, V9-FwdFrag 0.22, V7-CrossPhys 0.16, V11-IsomerCross 0.14)" |
| 766558 comment (12-11) | cosmorin | "the 0.532 still stands, but the board kept moving and we are 382nd of 7,257 [...] the silver line (362nd) is 20 places away" |
| 767339 (12-12) | Sumeet Kumar (0.532) | "I let the rank-1 swap work on positive-mode molecules too, with five different settings. All five gave 0.531 [...] I added the ICEBERG and GLACIER scores to the ranks 2-25 fusion. That gave 0.531, so slightly worse [...] I tried a very strict rank-1 swap that only happens when most of the scorers agree. Still 0.532." Replies give no method ("man, don't overfit your models"). |
| 758541 comment (12-10) | cosmorin | "a published reranking trick measured +0.0011 with CI [0.0000, +0.0028] -> treated as noise, not adopted. An exclusion rule for published examples measured exactly +0.0000 on ranks 2-25 -> no effect, dropped." (300-molecule holdout, base 0.7353) |
| 743254, 748068 comments (12-10) | cosmorin | "two GLPN variants, a DreaMS-based swap, a canonicalisation fix - and every single one scored exactly 0.531" |
| 751689 comment (12-10) | cosmorin | "Fusion and reranking are nearly exhausted [...] Where we still see untested headroom [...]: candidate evidence for weak-library queries - source/genus consensus signals and multi-spectrum adjudication of disagreements." (We have a public read on multispectrum adjudication: 0.456, docs/PUBLIC_FRONTIER_1208E.md.) |
| 767364 (12-12) | sghwr | "for pure spectra-based modeling, we saw multiple clean offline improvements on held-out validation splits [...] yet on the public LB they came barely moved or even trip down" |
| 758541 comment (12-13) | Yassine Alouini (GM) | "You have also to build a robust submission to avoid the incoming huge shakeup (due the many forks and tweaks on top of public high scoring notebooks)." |
| 767602 (12-13) | M. H. Abdullah (0.514) | "Any gap under ~0.005 between two of your submissions is noise [...] Pick two different method families" |
| 746302 comment (12-10) | Leslie | "#1 just jumped to 0.591 (+0.013 over #2) with ~5 days left" (no method) |

Disclosure posts since 12-08 (766886, 766212, 766307, 765986, 765915, 765910): public lineage inputs only; the one
own model is zhenruiweng's fine-tuned GLACIER (0.532, known). Nothing on new datasets, priors, guards or caps.

## 2. Public notebooks created or updated since 12-08

16 notebooks ran since 12-08 00:36. None claims 0.533 or more. Page-score histogram at the top: 0.532 x4, then
0.531.

| Notebook | Run | Page | Cell-level change |
|---|---|---|---|
| cosmorin/how-to-reach-silver-casmi26-0-532-reproduction v1 | 12-10 03:30 | 0.532 | sanpier 0.531 code, cells unchanged, plus cell 41 (82 kB): bridge `_C2_E160_STATE -> _E160_JN4_CACHE` and `run_neon17_e160_12arch_fdb_fusion(alpha_jn=0.45, w_log=0.31, lib_shield_tau=0.80)`, KEEP1 |
| mizeroluckygall/casmi26-twelve-model-rank-2-25-fusion v6 | 12-10 14:35 | 0.532 | same 41 code cells; the last proof cell replaced by a 1.1 kB "final checks" cell. 22 extra markdown cells |
| banany338/casmi26-0-532-explained-small-experiments v8 | 12-10 19:16 | 0.532 | byte-identical code cells to cosmorin. Earlier versions are one-line arms on the 0.531 code (below) |
| raunakdey07/casmi-26-multi-stage-retrieval v9 | 12-13 06:04 | 0.532 | same code with comments stripped and cells re-packed; config constants identical (`w_top=0.25, w_mid=0.75`, `C2_CAP` 15, `C2_LIB_GUARD` 0.825). No new logic |
| banany338/casmi26-0-522-explained-ice-gl-rank-1-lock v26-v31 | to 12-10 01:27 | 0.531 | swap arms on the 0.531 code: v26 arm b (covered lists) = 0.531; v27 arm c made real = 0.531; v30 library guard 0.95 = 0.531; v31 equal-weight challenger choice (`_C2_LAMS_A` 0.25 x4, `C2_A_BY_FUSED`) = pending in the table, page still 0.531 |
| abhirupdas10/lb-0-531-score-notebook v12 | 12-10 06:23 | 0.531 | config cell only (weight sweep, below) |
| cosmorin/casmi26-claimed-vs-reproduced-scores-verified | 12-10 | no score | ledger, no pipeline code (section 3) |
| mohammedhasanabdulla/casmi26-log-what-moved-the-lb-and-what-did-not | 12-09 | no score | log of a 0.514 team; nothing for the 0.53 stack |
| evgendvorkin EDA, sachchidanandadaki/casmi26, guiwuer kz535 / kz550apex | 12-08, 12-09 | 0.531, 0.531, 0.453, 0.496 | unchanged copies or title-only claims |

Public reads on the 0.531 / 0.532 code collected since 12-08 (all one submission each):

| Change | Read | Source |
|---|---|---|
| swap cap 15 -> 20 | 0.531 | banany338 0-532 v1 |
| swap library guard 0.825 -> 0.70 | 0.531 | banany338 0-532 v2 |
| swap library guard 0.825 -> 0.95 | 0.531 | banany338 0-522 v30 |
| swap needs 3 of 4 scorers | 0.531 | banany338 0-532 v3 |
| 3 of 4 scorers and cap 40 | **0.527** | banany338 0-532 v6 |
| swap arm b (ICE-covered lists) | 0.531 | banany338 0-522 v26 |
| swap arm c real (undo VT x analog leader change) | 0.531 | banany338 0-522 v27 |
| swap on positive-mode molecules, 5 settings | 0.531 x5 | 767339 |
| strict swap (most scorers agree) on the 0.532 code | 0.532 | 767339 |
| ICEBERG + GLACIER added to the ranks 2-25 fusion | 0.531 (-0.001) | 767339 |
| GLPN swap layers, arm-b-only, DreaMS-GINE arm, cap and agreement variants (8 submissions) | 0.531 x8 | cosmorin ledger, Table B |
| neural weight at rank 1 (`w_top`) 0.05 / 0.10 / 0.15 / 0.25 | 0.531 x4 | `abhirupdas10/casmi26-rrf-fusion-weight-sweep` |
| `w_top` 0.40 / 0.60 | **0.517 / 0.486** | same |
| exp495 Super-DreaMS, byte-identical rerun | **0.430** (claimed 0.532) | cosmorin ledger |
| wider own scorer (no NP weighting) in place of v80 on the 0.511 notebook | **0.493** vs 0.509 | c0nn1e dataset card |

Reading: everything that touches rank 1 through the swap gate is flat until it swaps too much, then it loses.
Raising the neural weight at rank 1 loses fast. The only public +0.001 is the KEEP1 reorder of ranks 2 to 25.

## 3. Board dynamics, 12-08 18:47 -> 12-13 18:16

| Score | Teams now | Were at 0.531 on 12-08 | Were at 0.532 | Were below 0.531 | Already there | New teams | Median new subs |
|---|---|---|---|---|---|---|---|
| 0.533 | 86 | 30 | 11 | 38 | 6 | 1 | 19 |
| 0.534 | 63 | 23 | 7 | 26 | 6 | 1 | 17 |
| 0.535 | 108 | 41 | 1 | 44 | 14 | 5 | 15 |
| 0.536 | 32 | 13 | 2 | 12 | 4 | 0 | 15 |
| 0.537 | 37 | 9 | 2 | 20 | 3 | 0 | 18 |

- Cohort of 953 teams at 0.531 or 0.532 on 12-08: now 0.531 x205, **0.532 x558**, 0.533 x41, 0.534 x30, 0.535 x42,
  0.536 x15, 0.537 x11, 0.538 x9, 0.539 x12, 0.540 to 0.546 x30. So 59% took the public 0.532 step and 20% went
  past it.
- Dose-response in new submissions is in section 0. A team that spent all 25 slots of the five days had a 45%
  chance to pass 0.532 and a 29% chance to reach 0.535 or more.
- Teams that passed 0.532 with few new submissions (6 or fewer) exist but are rare: 33 teams, for example KENAI
  0.531 -> 0.535 (5), USTC-team 0.527 -> 0.535 (5), Niz-kerry 0.523 -> 0.535 (3), f1lters 0.522 -> 0.534 (3),
  Frost Cerberus 0.531 -> 0.536 (4), Qiancheng Ma 0.529 -> 0.544 (6), Doxa 0.525 -> 0.541 (5). None of them has a
  forum post, a public notebook or a dataset. 2.8% of the low-effort group passing is what chance over several
  one-line arms gives.
- Members of 0.533 to 0.539 teams who have public notebooks (13 people, among them jnliang 0.533, omerfarukmerey
  0.534, nurikw3 0.539): none published anything after 12-07.
- Dataset owners who moved and what they published (section 4 uses these):
  - c0nn1e: 0.509 (2 subs) -> **0.539** (18 subs). Dataset `c0nn1e/casmi26-spectrum-scorer-np4ens` (12-10, 1,346
    downloads). The card says "this ensemble has no leaderboard result", so the route to 0.539 is not disclosed.
  - heliosli (Say my name): 0.531 -> **0.541**, 25 subs. `heliosli/casmi26-regio-xl-ckpt`: one checkpoint, no
    card, no code. Not usable.
  - Iglovikov: 0.541 -> 0.549 in 15 subs (full-bit FPNet stores, docs/G3_TOPTEAMS.md item B).
  - wuliaokaola (Ignis in Specu, rank 6): 0.556 -> 0.569. The `casmi26-midx2-*` datasets (12-11 to 12-13) are
    retrained copies of the public assets with the authors' public code (FPNet A/B, fe_D, ranker_v4b, rank_train).
    This is compliance work by a top team, not a new mechanism: "top 1 differs from the original bundle for 3 of
    166 molecules".
  - zjzdgrzh: 0.531 -> 0.532. `zjzdgrzh/casmi26-physbreak-isomer-v1` (906 downloads), with training scripts.
  - raykkretzschmar: 0.534 -> 0.534. `casmi26-gen-v12-rrkm` (946 downloads): forward DAG and RRKM checkpoints,
    model code but no card.
  - jacquesbuis: 0.531 -> 0.532. `casmi26-t1-lineage`: full lineage of a fine-tuned GLACIER, and a port of the
    MASS-TOP8 cell to the 0.532 notebook. Their four submissions (T1 on 0.531, T1 on 0.532, T1 + MASS-TOP8 on
    0.532, MASS-TOP8 alone on 0.532) left the team at 0.532: none of them read above 0.532 on public.
- Download counts as a usage proxy: cosmorin scorers 4,995 (1,165 teams at 0.532), np4ens 1,346, gen-v12-rrkm 946,
  physbreak 906, midx2-v4g 895. No public notebook mounts any of the last four. So several hundred private
  notebooks are trying these scorers; that is where part of the 0.533 to 0.539 band may come from, with no way to
  confirm it.

## 4. Actionable items, ranked

Scale: +0.001 public = one truth moving from rank 3 to rank 2. P is P(private gain > 0) against the same notebook
without the item.

### A. MASS-TOP8 cell after the last reorder (P 0.60, about +0.001)

- Change: one CPU cell before the final proof cell. Stable partition of positions 2 to 8 that puts candidates
  within 7 ppm of the band centre (-1.5 ppm, from the molecule's median neutral mass) first. Rank 1 locked
  (`_MT8_LEAD = False`), tail 9 to 25 untouched, idempotent, fails closed.
- Ready text: `jacquesbuis/casmi26-t1-lineage`, files `M8__mt8_cell_n532.py` (239 lines, MIT) and
  `M8__PORT_DIFF.txt` (55 changed lines, each explained; budget 120 s, late-session skip at 8.85 h). Source cell:
  `hewulayu/casmi26-mass-top8-ours` cell 42.
- Evidence: author offline +0.0015 (400-molecule cross-library holdout) and +0.0018 (750 molecules); independent
  holdout by cosmorin "+0.0011, 95% CI [0.0000, +0.0028] - weak positive"; hewulayu's team is at 0.539 (cause not
  shown). Against: jacquesbuis submitted it on the 0.532 code and stayed at 0.532, so the public read is flat.
- Compliance: clean. Arithmetic on our own lists, no weights, no data, no source mask.
- Cost: under 1 h. It applies to the 0.531 code as well as to a 0.532 fork.
- Note: G3 item D asked for one offline read on our bank first; that still holds if the bank is at hand.

### B. Compliant ranks 2-25 KEEP1 fusion: cosmorin's scorers replaced by scorers that ship training code (P 0.55)

- Why: the public +0.001 is the mechanism (reorder below a locked rank 1, library shield 0.80), and its 45% half
  is jnliang's four cached scorers, which have training code (jnliang/casmi26-scorers-training-code). Only the 55%
  half (cosmorin's 8 checkpoints) is the compliance problem (section 0, point 3).
- Change: keep the bridge and the Z-RRF rule (`0.75 z + 0.25 RRF_k4`, `w_log` 0.31, `lib_shield_tau` 0.80, KEEP1);
  feed it the four cached jnliang columns plus
  - `c0nn1e/casmi26-spectrum-scorer-np4ens`: two spectrum-to-structure scorers behind the sanpier kit interface
    (`Scorer(BUNDLE).score_candidates(spectra, smiles)`), natural products drawn 4x in training. Card numbers on
    an identity-disjoint fold: natural products 0.568 against 0.386 for the v80 recipe, np-examples 0.644 against
    0.330. Training code and configs are in `training/`; data is train.parquet only, NP flag from the public NP
    knowledge table. Code Apache-2.0, weights CC BY-NC 4.0. Card warning: its `features.py` has 26 adducts, so do
    not import another kit's `model` / `features` / `inference` modules in the same process;
  - optionally `zjzdgrzh/casmi26-physbreak-isomer-v1` (CC0; `train_physbreak.py`, `physbreak_features.py`;
    train.parquet plus LOTUS / COCONUT / NPAtlas structures, "zero NIST, zero MassSpecGym").
- Evidence: mechanism +0.001 on public with other scorers (cosmorin, reproduced by banany338 and at least 558
  cohort teams). np4ens itself has no board read in this role. The owner's team went 0.509 -> 0.539 in 16
  submissions. Against: adding ICEBERG and GLACIER to the same fusion read 0.531 (767339), so the fusion is
  sensitive to what is added.
- Compliance: src-free (no table involved), no NIST, weights with training code. This is the compliant form of
  the 0.532 step.
- Cost: 3 to 4 h (scoring loop for the top 25, column plumbing, one GPU commit). One submission slot.
- Do not use np4ens as a replacement for v80 in the neural consensus (that moves rank 1): the only board read of
  that swap is the owner's sibling model at 0.493 against 0.509, and the `w_top` sweep shows rank 1 punishes
  neural weight.

### C. Our own fine-tuned GLACIER as a drop-in (P 0.50, about +0.001)

- Change: GLACIER checkpoint path in the e160 cell (our W1 GL-ft; docs/W1_GLACIER_FT.md).
- Evidence: zhenruiweng 0.531 -> 0.532 with a timsTOF fine-tune (765986); jacquesbuis T1 on the 0.531 code and
  on the 0.532 code both ended at 0.532 at best, so it does not add on top of the fusion step on public. Our own
  bank read was flat on NP.
- Compliance: clean when it is our own training (ms-pred MIT, MassSpecGym start weights, train.parquet).
- Cost: zero build if the W1 package is mounted. Lowest priority of the three.

### D. Not actionable (kept for the record)

| Item | Why not |
|---|---|
| Board search for the 0.535 flip | Section 0, point 2. Expected private value about zero; costs the remaining slots |
| Any swap-gate variant (cap, guard, agreement, arm b, arm c, positive mode) | 0.531 in every public read; cap 40 = 0.527 |
| `w_top` above 0.25, DreaMS channels | 0.517 / 0.486; 0.430 on rerun |
| heliosli regio-xl, raykkretzschmar gen-v12-rrkm, cosmorin neon scorers | Weights without training code or without a card |
| Published-example exclusion (abhishekgodara, 765296) | cosmorin holdout: +0.0000 on ranks 2-25; +0.0033 only when it moves rank 1 |
| Full-bit FPNet scan (Iglovikov 0.549) | Real, but a multi-day build (G3 item B); no time before the deadline |

## 5. What this means for the finals

- 0.535 on public is one molecule. The teams there bought it with submissions. Our private rank depends on the
  base (0.531 or 0.532 class) and on compliance, not on that molecule.
- If H1's 0.532 fork is used, it needs either cosmorin's training code to appear before the deadline or item B in
  its place. Item A can ride on either final at no risk to rank 1.
- Bronze on public needs a place in the top 209 of the 0.532 tie, which no one controls. Silver on public needs
  0.535, which nothing public delivers.
