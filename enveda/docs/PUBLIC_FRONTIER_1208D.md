# Public frontier refresh 2026-12-08 D: everything since 12-07 14:15 UTC

Snapshot taken 2026-12-08 00:35 to 00:50 UTC. Read-only. Nothing was submitted, pushed, forked or run on Kaggle.
No third-party code was executed (packed cells were decoded statically, as in docs/PUBLIC_FRONTIER_1207C.md).
Covers the Code tab, the board and the forum since the 1207C snapshot (14:15) and its section 7 re-read (17:20).

## 0. Answer first

- **No public notebook is above 0.531.** Page scores: 0.531 x13 (sanpier plus 12 copies or re-versions, all the same
  code), 0.527 x8 new, nothing between and nothing higher. The swap is reproduced beyond doubt: **338 teams sit on
  exactly 0.531** (20 at 17:07).
- **No new mechanism with a score exists on top of the 0.531 code.** Every scored change since 14:00 is zero or
  negative (section 2):
  - broad rank-1 unlock (a1b2) = **0.527 = 0.000** on two accounts;
  - de novo insert on all lists at rank 3 = 0.524 (-0.002);
  - **unlocked DreaMS-alignment RRF on the 0.531 code (exp491) = 0.473, that is -0.058**;
  - the DreaMS-only lineage = 0.451; two "eligible / swap" arms on the old 0.522 code = 0.497 and 0.493.
- **Four unscored public arms are free previews of our own pending reads** (section 3). All were run 12-07 14:00 to
  23:20 and none has a page score yet:
  1. swap arms a + b, each cap 15, original 4-of-4 rule (banany338 v26) - preview of our #14 (swap-b);
  2. swap cap 8 / 20 / 30 (listenj, banany338, xinghe0124) - the dose curve of arm a;
  3. fine-tuned timsTOF GLACIER checkpoint as a drop-in inside e160 (zhenruiweng s531ft) - the drop-in form we killed
     (GL-ALL), on the 0.531 code;
  4. "E1 multispectrum adjudication" (swx7ppj, title says 541, no score): the only new mechanism. A rank 1-2 swap
     when the rank-2 structure beats the leader in at least 2/3 of the (polarity, adduct, 10 eV energy bin) spectrum
     groups under the public v1 spectrum scorer. No library guard, no cap, no same-formula rule; runs on the 0.527
     code without the sanpier cell.
- **Medal lines (board CSV 00:36 UTC, 7,086 teams, 6,935 above 0):** gold rank 24 = **0.542** (+0.001), silver rank
  354 = **0.531** (was 0.527), bronze rank 708 = **0.527** (was 0.526).
  - 0.531 is ranks 91-428. Ties are ordered by submission time, so **a 0.531 that we submit now lands behind all of
    them, at about rank 430 or lower: under the public silver line.** Public silver now needs 0.532 (ranks 79-90).
  - We are rank 625 at 0.527, inside the bronze tie (503-834; the line is at 708).
  - 428 teams are at 0.531 or more (95 at 17:07), 90 at 0.532 or more, 64 at 0.535 or more (53), 26 at 0.541 or more.
  - The 0.531 wave is not finished: its submission times stop abruptly at 17:09 because the scoring queue is
    saturated (forum 765815, 765862). Expect the 0.531 tie to keep growing through 12-08.
  - Top: rank 1 0.575 -> **0.578**; Aneesh & Yash & Vamshi 0.552 -> **0.563** (rank 3); Rafi Hai 0.553 -> 0.556;
    XSKT 0.533 -> 0.543. Gold needs +0.011 over the swap level.
- **Forum: no new ingredient list from a team above 0.535.** The only post since 14:00 by such a team is the Japan
  OpenData Lab disclosure (rank 54, 0.535): own `forward_gnn`, own MAGMa-DAG scorers, a public "derrf" pack, the
  jnliang-family scorers; **no DreaMS**. It matches our lever "own forward model trained on the timsTOF train
  spectra" and adds nothing we do not know (docs/FABLE_GOLD_1207.md). About 20 new disclosure posts are from fork
  teams at 0.531 or lower.
- **Recommendation: no new item gets a 12-09 slot.** Keep the plan (fix-dreams-swapb-last by rule 3; primary 4 when
  its bank verdict exists). Two things to act on:
  1. **The DreaMS kill line matters more now.** The public unlocked DreaMS RRF lost 0.058 on our exact base. Our arm
     differs in three ways (own DreaMS-GINE, margin lock, no new structures), but if #15 reads 0.008 or more under
     #12 the family goes, as pre-registered. Do not soften that rule after the fact.
  2. **Re-read the Code tab once, at about 10:00 UTC, together with our five reads.** The four previews above then
     price our 12-09 and 12-10 options for free (table in section 6).
- Private rank decides medals, not the public tie order. The public silver line is only a warning that the swap is
  now the entry level for one team in 17, not an edge.

## 1. Method

Same calls as 1207C section 1, helpers from `scripts/kaggle_common.py` (no credential printed or stored).
- `ListKernels` by SCORE_DESCENDING (300), DATE_RUN (400), DATE_CREATED (200): 466 notebooks, diffed against the
  17:07 lists. Kernels of the other project were dropped before anything was written.
- 34 notebooks pulled into `<scratchpad>/w14/nb/`, flattened after static decoding (nested blobs too) and diffed
  against sanpier v2 (code hash `18896987...`) or against exp491.
- Board: full CSV download, compared team by team with the 17:07 CSV.
- Forum: topic list (60 by last comment), 24 topics read; authors mapped to board ranks through the CSV.
- No `GetKernelSessionStatus` call, no `ListKernelVersions` call. No 429 seen.

Note on the board: a team's date is the submission time of its best score, and a score appears 7 h or more after the
submission. A score that "changed since 17:07" can therefore carry a date from the morning of 12-07.

## 2. Table: created, rerun or newly scored since 12-07 14:15 UTC

| ref | run UTC | page score | base | exact delta | bears on |
|---|---|---|---|---|---|
| copies of sanpier, code hash identical: zhenruiweng s531, easonyanyan v75-san531, listenj fork531, haomingyang0629 0531-verbatim, amanatar 0531-public-match, omsingh59 lb-0-531, ferchichiwassim lb-0-531, jnliang e167-verbatim-sanpier, mizeroluckygall six-model swap; inside older notebooks: ozertuu (v237, retitled 0.531), banany338 0-522-explained v24 | 12-07 09:20 to 22:32 | **0.531** x11 | sanpier | none (comments, final print) | the swap reproduces on 11 more accounts |
| evgendvorkin/spectra-to-structures-deep-eda (v54) | 22:02 | 0.531 (was 0.526) | sanpier, inside an EDA notebook | swap cell and its parameters unchanged; the analog LightGBM model is read from a dataset (`evgendvorkin/ranker`, hash checked) and no longer embedded | a swap copy |
| coder057/casmi26-exp488-a1b2-pure (= youdian1s a1b2 code) | 09:58 | **0.527** | kozykappa 0.527 | rank 1 open on ICE-covered lists, ICE/GL 0.35, negative adducts into the simulators | **broad rank-1 unlock = 0.000** |
| adityaraj0612 exp485 (a1b2 + AS355 + FCLC), shalukumari456 exp486 (a1b2 + de novo rank 3 tail), exp482, hanzalatafzeel23 exp478 (no KEEP1 + FCLC) | 12-07 01:52 to 08:46 | 0.527 x4 | kozykappa / e160 | knob and insert arms | 0.000, second confirmation |
| coder057/casmi26-exp484-oz526-dn-all-r3 | 08:45 | **0.524** | e160 NB 8 (0.526) | de novo insert at rank 3 on all lists | **-0.002** |
| kchuang nb16-dose-527, wangmingye0829 v124-yd527, davutkursun guarded-overlay, alexchilton 79-arms | - | 0.527 x4 | kozykappa | NB 16; verbatim | saturated |
| mraz1006 v26-jnliang-e160-6scorer-fork, listenj fork526 | - | 0.526 x2 | e160 | none | - |
| **adityaraj0612/casmi26-exp491-v531-dreams-stack** | 14:44 | **0.473** | sanpier 0.531 | final cell: all 25 re-sorted by `1/(8 + rank) + 0.6/(5 + DreaMS cosine rank)`, DreaMS precursor-window structures (10 ppm, top 25) may enter, no rank-1 lock, no library guard | **unlocked DreaMS RRF = -0.058** |
| haomingyang0629/casmi26-0536-dreams-20261207 | 12:17 | **0.451** | guiwuer DreaMS lineage | - | title is a label |
| olehrcl p522-elig-mega, p522-swapm | 15:29, 15:42 | 0.497, 0.493 | old 0.522 code | "eligibility" and swap variants | negative |
| zz3t3rn41 peaks-to-structures-v12 | 22:47 | 0.509 | older lineage | - | - |
| **banany338/casmi26-0-522-explained v26** | 19:02 | unscored (page 0.531 is v24) | sanpier | `C2_REAL_ARMS = ('a', 'b')`: arm b (ICE-covered lists, 4-of-4 agreement, fused margin above 0) also real, cap 15 each | **preview of our #14** |
| **listenj s2cap8; listenj s2cap30 = xinghe0124 v162 cap30; banany338 0-531-explained v1 (cap 20)** | 16:25 to 22:12 | unscored | sanpier | `C2_CAP` for arm a: 8, 30, 20 | **dose curve of arm a** |
| **zhenruiweng/casmi26-s531ft** | 22:05 | unscored | sanpier | e160 cell: `--ckpt glacier_timstof.pt` passed to both GLACIER calls (first hit under `/kaggle/input`; falls back to stock GLACIER if not found); one extra source that the API does not name | **GLACIER-ft as a drop-in (ranks 2-25, same formula)** |
| **swx7ppj/casmi26-e1-multispectrum-adjudication-541** | 22:55 | unscored | kozykappa 0.527 (sanpier cell and export line removed) | section 3.1 | **new rank-1 mechanism** |
| shalukumari456 exp492 = bytescode0115 exp500 (a1b2 + DreaMS cell), hanzalatafzeel23 exp493 (FCLC + AS355 + DreaMS), rahulkrttty six-model-plus-dreams | 17:27 to 23:22 | unscored | sanpier + exp491 cell, `DREAMS_W = 0.6` | knobs around a cell that read 0.473 | expect far below 0.531 |
| coder057 exp498 (W 0.8, top 40), hanzalatafzeel23 exp497 (W 0.7, top 35, + de novo), shalukumari456 exp496 (W 0.75, KC 4), adityaraj0612 exp495 = bytescode0115 exp499 (+ FCLC + de novo) | 20:46 to 23:19 | unscored | exp491 + a "MetFrag-lite" 2-bond fragment rescore of ranks 2-25 on non-weak lists (`sid0sid/casmi26-v15-assets`, alpha 0.2 to 0.3) | higher DreaMS weight, more inserts | expect far below 0.531 |
| adityaraj0612 exp489, shalukumari456 exp490, hanzalatafzeel23 exp487, coder057 exp480 | 19:57 to 21:14 | unscored | kozykappa / e160 | a1b2 + de novo + fragment rescore mixes | closed family |
| wangmingye0829 v125-ey531, xinghe0124 v164, gaozheng123 fork531-base, masumhuq 531-fork, abhirupdas10, xhqm666, guiwuer kz550-s531, rahulkrttty six-model-fusion-neural-rank1 | 15:33 to 22:37 | unscored | sanpier, code identical | none | more copies |
| kchuang/casmi26-e367-nb16-on-531 | 12:22 | still unscored after 12 h | sanpier | NB 16 | likely not submitted |
| hukumjailer glacier-posneg-fold1, iceberg-posneg-fold0; guiwuer kz549-fptraincpu | - | training notebooks | - | no inference notebook uses them | none |
| youdian1s a1b2-adduct-unlock (rerun 19:31) | 19:31 | unscored on its own page | - | same code as exp488 (0.527) | - |

## 3. Details

### 3.1 E1 multispectrum adjudication (swx7ppj, static read of cells 38-39)

- **Base:** kozykappa 0.527 with NB 12; the sanpier cell and its export line are not there. 25 data sources, none new.
- **Scores used:** the per-spectrum scores of the public v1 spectrum scorer, cached by `neural_scores.py` for the
  final lists (`e1_frozen_spectra.parquet`) and the outside candidates. One model, not the four jnliang scorers.
- **Rule:** for each list take A = rank 1 and B = rank 2. Group the query spectra by (polarity, normalised adduct,
  set of 10 eV collision-energy bins). A group votes B when the median of `score_B - score_A` over its spectra is
  above 0. Swap A and B when at least `E1_MIN_GROUPS = 2` groups have a paired score and B wins at least
  `E1_GROUP_WIN_FRAC = 2/3` of them.
- **No other gate:** no library guard, no weak / non-weak split, no ICE-blind condition, no same-formula test, no cap,
  no margin. Every list with two or more acquisition conditions is eligible, library-matched lists too.
- **Author's claim:** only the title ("541"). No version table, no control. The same author's "neutral-loss-rrf-535"
  read 0.453.
- **Reading:** it is the broad rank-1 unlock again, with a different vote (consistency of one scorer across
  acquisition conditions in place of agreement of four scorers). Broad unlocks have read 0.000 twice (a1b2). The one
  new idea, voting by condition group, is cheap to copy as an extra condition of our swap gate, but we cannot test it
  offline: the bank has the four jnliang scores per molecule, not per spectrum.
- **Overlap with our arms:** swap arm a, swap-b and the swap-last pass (all are rank 1-2 swaps). It would have to run
  before them and would compete for the same lists.

### 3.2 What the scored arms say about our stack

- **DreaMS (our #15, #16, fix-dreams-swapb-last):** the only public DreaMS-on-0.531 read is -0.058. That cell is the
  free form: weight 0.6 at k = 5 against the list at k = 8 (DreaMS outvotes the list from rank 1 down), new
  structures enter, nothing is locked. Ours is W 0.5 at k = 10, margin lock q 0.5, no new structures, a different
  model. The size of the public loss still says that a DreaMS-family cosine ranking is far from the truth on a large
  share of test lists; the lock is what stands between that and our list. Evidence against raising W or opening the
  lock, and a reason to hold the pre-registered kill line.
- **Swap arm b (our #14):** no public score yet. banany338 v26 uses the weaker public gate (4-of-4 plus fused margin)
  with cap 15; ours is 6-of-6 with cap 10. If the public one reads 0.531 or more and ours reads under it, the
  difference is the gate, not the idea.
- **GLACIER-ft (primary 4):** s531ft tests only the drop-in (ranks 2-25, same-formula groups, e160 weight). Our bank
  says that form is flat on NP. It does not test the outside-vote form. A read above 0.531 would be new information
  in favour of GLACIER-ft; a read of 0.531 changes nothing.
- **Inserts, NB, broad unlock, FCLC, AS355:** all closed again with more accounts.
- **Fork bug-fix bundle, NLC, LIB-TAIL:** nothing public touches them. `TIMSTOF_SCALE` is unchanged in every pulled
  notebook.

### 3.3 Forum since 12-07 14:00 (read only)

- **Japan OpenData Lab (rank 54, 0.535; comment in 750330, 16:55):** public scorers of the jnliang / youyouwou /
  bgunshui family, sanpier's spectrum model, FPNet, stock ICEBERG / GLACIER, a public "derrf" pack; self-trained:
  `forward_gnn`, V42 to V51 scorers (a 5-fold "MAGMa-DAG"), chemotaxonomy tables, a one-step SMARTS
  biotransformation candidate stage. Trained on `train.parquet` plus open data only. No DreaMS, no fine-tuned GLACIER.
  It supports "own forward model on the timsTOF train spectra"; it neither supports nor contradicts DreaMS.
- **No other team at 0.535 or more posted ingredients after 14:00.** Earlier ones (SpectraAI, DragonDu, CHU1PC, Need
  luck.) are covered in docs/FABLE_GOLD_1207.md. Nothing from the new rank 3 (0.563), XSKT (0.543) or the leader.
- **Queue (765815, 765862):** GPU commits sit in QUEUED for 1 to 12 h and submissions wait 6 to 13 h; teams at ranks
  11 and 13 report the same. This matches our own log. Plan pushes a day ahead and do not count on a same-day read.
- **Disclosure posts:** about 20 more, all citing the sanpier notebook and the jnliang datasets; many call 12-07
  23:59 UTC a deadline. No new host post since 12-07 03:00.

## 4. Board and medal lines (CSV 00:36 UTC)

| | 12-07 14:07 | 12-07 17:07 | 12-08 00:36 |
|---|---|---|---|
| teams (above 0) | 7,049 (6,899) | 7,056 | 7,086 (6,935) |
| gold, rank 24 | 0.541 | 0.541 | **0.542** (rank 25-26 = 0.541) |
| silver, rank 352 / 354 | 0.527 | 0.527 | **0.531** (inside the 91-428 tie) |
| bronze, rank 704 / 708 | 0.526 | 0.526 | **0.527** (inside the 503-834 tie) |
| teams at 0.531 or more | 82 | 95 | **428** |
| teams at 0.535 or more | - | 53 | 64 |
| our rank (0.527) | 372 | 381 | 625 |

Top 30: 0.578, 0.575, 0.563, 0.561, 0.559, 0.556, 0.556, 0.554, 0.553, 0.552, 0.552, 0.550, 0.550, 0.547, 0.546,
0.546, 0.546, 0.545, 0.545, 0.544, 0.543, 0.543, 0.543, 0.542, 0.541, 0.541, 0.540, 0.540, 0.539, 0.538.

Ties: 0.538 = ranks 30-34, 0.537 = 35-41, 0.536 = 42-53, 0.535 = 54-64, 0.534 = 65-72, 0.533 = 73-78,
0.532 = 79-90, 0.531 = 91-428 (338), 0.530 = 429-448, 0.529 = 449-470, 0.528 = 471-502, 0.527 = 503-834 (332),
0.526 = 835-1070.

- **The swap adds to private stacks.** 34 teams above 0.531 changed score since 17:07; most moved by +0.003 to
  +0.005 with a best submission between 10:30 and 16:30 on 12-07 (five went 0.528 -> 0.532 exactly). 0.536 is now a
  12-team cluster with nine new arrivals from 0.527 to 0.535: different starting points, so not one shared recipe.
- **Jumps not explained by the swap:** Aneesh & Yash & Vamshi +0.011 (0.552 -> 0.563), XSKT +0.010 (0.533 -> 0.543),
  kigasudayooo +0.009 (0.527 -> 0.536), Allen +0.008. No write-up from any of them.
- **What a read buys us in public rank today:** 0.531 = about rank 430 to 470 (behind the tie; lower as the wave
  completes), 0.532 = about rank 91, 0.535 = about rank 65, 0.542 = gold line.

## 5. Open public reads to collect at about 10:00 UTC (no extra API cost: one `ListKernels` pass)

| public arm | previews | read that changes our plan |
|---|---|---|
| banany338 0-522-explained v26 (arms a + b) | #14 swap-b | above 0.531: arm b is real, keep swap-b and swap-last; under 0.531: trust only the 6-of-6 gate |
| cap 8 / 20 / 30 | arm a dose | cap 30 above 0.531: raise the arm a cap in the final; cap 8 = 0.531: the gain sits in the top 8 lists |
| zhenruiweng s531ft | GLACIER-ft drop-in | 0.535 or more: revive the drop-in as a rider of primary 4 |
| swx7ppj E1 | new rank-1 vote | 0.531 or more on its 0.527 base: section 6, item 2 |
| exp492 to exp500 | DreaMS free form with knobs | nothing expected; they only confirm 0.473 |

## 6. Recommendation, ranked by expected gain on top of our stack (swap + DreaMS mlock + swap-b last + LIB-TAIL)

| # | item | expected board gain on our stack | overlaps | verdict |
|---|---|---|---|---|
| 1 | Nothing new: keep the 12-09 plan (fix-dreams-swapb-last under rule 3; primary 4 after its bank verdict) | as in docs/FABLE_NEXT_1207.md | - | **Yes** |
| 2 | E1 condition-group vote as an extra swap arm (lists that arm a and b did not fire on) | +0.000 (-0.004 to +0.004); P(gain) about 0.2 | swap a, swap-b, swap-last | **No slot on 12-09.** A 12-10 slot only if its page reads 0.531 or more, which would mean +0.004 without the sanpier cell; then build it as a capped arm with our library guard, never in its free form |
| 3 | Arm a cap 20 or 30 | +0.000 (-0.004 to +0.004) | swap arm a | No slot; take the public dose curve for free and set the cap of the finals from it |
| 4 | GLACIER-ft drop-in (s531ft) | +0.000 (-0.002 to +0.004) | primary 4, e160 GLACIER member | No slot; rider only if the public read is 0.535 or more |
| 5 | DreaMS free form, higher W, DreaMS structure inserts, fragment rescore, broad unlock, inserts | negative | - | No. Public -0.058, 0.000, -0.002 |

If #15 (swap-dreams) reads at or above #12 (swap), our stack is the only DreaMS arm in public or private view that
holds its base; if it reads 0.008 or more under, the public 0.473 says the family is wrong on this test set and the
12-09 slots go to swap-b-last without DreaMS plus the fix bundle.

## 7. Files

`<scratchpad>` = `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad`.
Downloads: `<scratchpad>/w14/{nb,flat,api,board,forum}`; the E1 cells as text: `<scratchpad>/w14/swx7ppj_e1_cell.txt`;
scripts: `<scratchpad>/w14/scripts/`.
Copied to `data/external/kaggle_notebooks/`: swx7ppj e1-multispectrum, zhenruiweng s531ft, banany338 (both),
listenj s2cap8 / s2cap30, coder057 exp498, shalukumari456 exp492.
