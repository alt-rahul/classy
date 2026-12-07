# Public frontier refresh 2026-12-07 B: notebooks created, rerun or newly scored since 03:00 UTC

Snapshot taken 2026-12-07 08:00 to 08:55 UTC. Read-only. Nothing was submitted, pushed, forked or run on Kaggle.
No third-party code was executed (packed cells were decoded statically, as in docs/PUBLIC_FRONTIER_1207.md).

## 0. Answer first

- **FLAG: no public notebook has a page score of 0.528 or more.** The best page score is still 0.527, now on five
  notebooks. Four are the code we already fork (kozykappa v36, dennis6886 v12, banany338 v66ag v23, davutkursun v11).
- **FLAG: one new 0.527 is a different code and a real signal for our weak-group work.**
  `ctfxiao/cas-dec06-c2-0524-formal-v2` (v1, the only version, COMPLETE, page 0.527) is the verbatim omer **0.524** code
  (no jnliang scorers, analog neighbours 8) plus **one appended CPU cell**. The same author's verbatim control
  `cas-dec06-c1-0524-clean` scores 0.524 on the same account. So the cell is worth **+0.003 on the 0.524 code**.
  The cell: for molecules with `library_max < 0.50`, rank 1 locked, it reorders ranks 2-25 **inside same-formula
  groups** by `z(1/rank) + 0.5 * z(NLC)`, where NLC is a structure-conditioned neutral-loss consistency score
  (share of MS2 intensity at precursor minus hexose/pentose/caffeoyl/sulfate/phosphate/C-glycoside/water/methanol/
  CO2/NH3, each loss counted only if the candidate has the matching substructure), on positive views only
  ("HCOV": native [M+H]+ first, else [M+NH4]+, [M-H2O+H]+ re-tagged, [M+Na]+ at weight 0.5). It also fills lists
  shorter than 25 from a 553k NP catalogue by mass proximity; that catalogue sits in a private dataset
  (`ctfxiao/cas-dec05-v8-assets-v1`, HTTP 403) but the code path is optional (`catalog_missing` -> skipped).
  The whole adapter (10 files, about 2,000 lines, pure RDKit + pandas) is embedded in the notebook, so the rerank
  part is forkable. The earlier scan filed this notebook under "private data, cannot be forked"; that is wrong for
  the rerank.
- **Recommendation: one slot, not more.** Append the C2 cell (catalogue absent) to our 0.527 fork. Expected
  **+0.002 (range 0 to +0.003)**, confidence about 50 % for +0.002 or more, about 70 % for +0.001 or more, low
  downside (rank 1 locked, only `library_max < 0.50`, same-formula swaps only). This is under the +0.010 pivot line,
  so it qualifies only as "nearly free": no dataset, no GPU, no training, a self-contained cell. It does not replace
  the pending VA / W4 / T1 arms; if it pays it should sit under them (run it before the VA insert, see section 4).
  Nothing else public is worth a slot in the next 48 h (section 5).
- **Medal lines (board download 08:10 UTC, 7,034 teams, 6,885 with a score above 0):** gold rank 24 = **0.541**
  (ranks 23-25 tie at 0.541; it was about 0.540), silver rank 351 = **0.526**, bronze rank 702 = **0.524**.
  0.527 is ranks 121-283 (163 teams), 0.528 is ranks 103-120, 0.529 is 88-102, 0.530 is 73-87. Top: 0.575 twice.
  From 0.527, +0.003 moves us from the 121-283 tie to about rank 80; gold needs +0.014.

## 1. Method (same as the 02:40 scan)

- Lists: `POST /api/i/kernels.KernelsService/ListKernels` (competitionId 143318), SCORE_DESCENDING 300 rows,
  DATE_RUN 400 rows (back to 11-27), DATE_CREATED 200 rows: 475 notebooks. Page score = `bestPublicScore` = best of
  any version. The list was repeated at 08:50: no change.
- Versions: `POST /api/i/kernels.KernelsService/ListKernelVersions {"kernelId": id}` gives each version's run id and
  status. The list's `scriptVersionId` equals the run id of the **latest COMPLETE version**, not of the best-scored
  one, and not of the newest version when that one is still queued or was cancelled. Per-version scores do not
  exist in the API; where a version is named below, it comes from the author's own table plus the page score.
- Diff: flattened code lines after static decoding of packed cells, against the on-disk 0.527 base
  (`kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12.ipynb`, re-pulled, code hash unchanged, v36) or against
  the nearest on-disk notebook by line-set Jaccard.
- Pulled into `data/external/kaggle_notebooks/` (25 notebooks, new or refreshed, each with `.meta.json`).
- Board: `GET /api/v1/competitions/<slug>/leaderboard/download` (full CSV).

## 2. Table: everything created, rerun or newly scored since 2026-12-07 03:00 UTC

"Bears on" refers to our pending arms: R23 = rank-2/3 inserts, RRF = RRF of the fork's scorers, R1 = rank-1 lock or
unlock, NL = neutral-loss features, AD = adduct widening.

| ref | current ver (run UTC) | title claim | page score (which version) | base | exact delta | bears on |
|---|---|---|---|---|---|---|
| ctfxiao/cas-dec06-c2-0524-formal-v2 | v1 (12-06 23:52), scored after the last scan | 0.524 (slug) | **0.527** (v1, only version) | omer 0.524 verbatim (= ctfxiao c1-clean, 0.524 on the same account) | +161 lines, one appended cell after STRAT: weak (`library_max < 0.50`) same-formula rerank of ranks 2-25 by `z(1/rank) + 0.5 z(NLC v1.1)` on HCOV positive views, rank 1 hard-locked, protected rows asserted byte-identical; optional empty-tail fill from a private 553k catalogue | **NL (+0.003)**, R1 (lock kept), weak-group reorder of ranks 2-25 |
| ctfxiao/cas-dec06-c1-0524-clean | v1 (12-06 20:58) | - | 0.524 (was unscored) | omer | verbatim omer (31 packed cells, same code hash family) | control for the row above |
| ctfxiao/cas-dec06-c2-0524-formal (first upload) | v1 (12-06 23:06) | - | unscored | c1 | same cell, 6 lines differ from formal-v2 | - |
| ctfxiao/cas-dec06-c3-0524-v8-lockhead-v2 | v1 (12-06 22:06) | - | unscored | c1 | private models (SpecGraph-GINE, FwdGraph-MS2, StaticCat lockhead), unchanged since the last scan | - |
| davutkursun/casmi26-v66ag-guarded-overlay-cell | v15 (12-07 07:51, running); listed v13 | 0.527 (md, for v11) | **0.527** (was 0.524 at 02:44; author: v11 = 0.527) | e160 | v11: NB 8 -> 12 (= our base). v13: NB 16 ("version 13 tried 16", no score quoted, author went back to 12). v15: NB 12 + `MAX_QUERY_SPECTRA` 6 -> 10 in `analog_core.py` (pending) | none (analog knobs) |
| banany338/casmi26-v66ag-explained-public-inputs-only | v25 (12-07 06:20, queued); listed v23 | 0.527 | **0.527** (was 0.524; v23 = dennis6886 code unchanged) | dennis6886 0.527 | v24/v25: STRAT weak group gets its pre-overlay list **reranked by the same 6-scorer fusion** (rank 1 locked, ranks 2-25), written as `submission_pre_overlay_6p.csv`; analog NB set through `ac.TOP_NEIGHBOURS = 12`. "pending" in its own table | **RRF/fusion of the fork's scorers in the weak group**, R1 (lock kept) |
| banany338/casmi26-0-522-explained-ice-gl-rank-1-lock | v23 (12-06 23:43), unchanged | 0.522 | 0.526 (v21 = e160) | kozykappa 0.527 | v22 NB 16; v23 positive weights ICE/GL 0.20, V10 0.26, V9/V7 0.12, V11 0.10. Both still "pending" 9 h after the run; the page has not moved above 0.526, so neither is known to beat 0.526 | none |
| kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12 | v36, unchanged | 0.527 | 0.527 | e160 | our base; code hash unchanged | - |
| dennis6886/casmi26-candidate-rank-stability | v12, unchanged | - | 0.527 | e160 | = base | - |
| dennis6886/casmi26-spectral-neighbour-reranking | v3 (12-07 07:10), new | none | unscored | dennis6886 0.527 (v12) | `TOP_NEIGHBOURS` 12 -> **13** in the packed `analog_core.py` (sha `391ce69f...`), proof cell renamed; nothing else | none |
| kchuang/casmi26-nb16-dose-527 | v1 (12-07 08:08), new | 527 (label of the parent) | unscored | kozykappa 0.527 v36 | `ac.TOP_NEIGHBOURS = 16` (one line); md: parent N12 scored 0.527 on team Marlubie (ref 59464788). Not yet in the competition listing; found through the global recent-kernels feed | none |
| youdian1s/casmi26-a1-b2-adduct-widen-and-rank1-unlock | v1 (12-07 07:06), new | none | unscored | kozykappa 0.527 v36 | (A1) forward-model input no longer positive-only: `[M-H]-`, `[M+Cl]-` take the direct precursor path, `build_ice_input(..., covered_only=False)`; (B2) positive fusion weights ICE/GL 0.25 -> **0.35** each (sum 1.20) and **rank-1 lock removed**: `rerank_multi` runs over all 25 with base `1/(i+1)`, the `_reord[0] == _top25[0]` assert deleted. STRAT still restores the weak group | **R1 unlock, AD** (result not in yet) |
| swx7ppj/casmi26-neutral-loss-rrf-535 | v1 (12-07 05:17), new | **535** (label, not a score) | unscored | jtheyogi/enveda-casmi26-sota-0515-vt-margin125 (Jaccard 0.99; unscored; ozertuu 0.509 "Sovereign Apex" lineage, no V66AG analog channel, no ICE/GL, no STRAT) | +39 lines and a new module `neutral_loss.py`: mirror each spectrum around its precursor (`2*precursor - mz`), 0.01 Da bins, 20 ppm precursor match, cosine against `train.parquet` spectra of each candidate; the candidate's rank by best positive match enters the stage-4 consensus as a **third RRF vote** (`NEUTRAL_LOSS_WEIGHT = 0.5`, `w/(k + loss_rank)`) and the Variant M tail score | NL, RRF (on a 0.51 base; cannot reach 0.527 by construction) |
| ozertuu/0-524-casmi26-dual-neural-physical-isomer | v232 (rerun 01:51) | 0.524+ | 0.526 | e160 | byte-identical to the file pulled at 02:44 (= dennis6886 code) | - |
| alexchilton/casmi26-0-526-what-moved-the-board-79-arms | v19 (rerun 02:06) | 0.526 | 0.524 | e160 | **byte-identical** to the file we read (code and markdown): no new arm results since the 230-submission log | - |
| sachchidanandadaki/casmi26 | v37 (12-07 04:36) | none | 0.524 (older version) | dennis6886 | v36 was e160 verbatim, v37 is now code-identical to dennis6886 0.527 (NB 12 in `analog_core.py` + proof cell) | - |
| adityaraj0612/casmi26-exp473-oz526-base | v1 | - | **0.526** (was unscored) | e160 with NB 8 | confirms e160 = 0.526 on a fourth account | - |
| aideesis/casmi26-522-dn-insert | v3 (12-06 17:56), file unchanged | 522 | **0.522** (was 0.520) | v215-family 0.522 | de novo MS2-to-SMILES insert at rank 3 + tail. Best version now equals its base: 0.000, not -0.002 (an earlier version scored 0.520) | **R23: a rank-3 generative insert is neutral at best** |
| nurikw3/casmi26-p526-frbag / -frbag-nb12 | v1 / v1 | 526 (label) | **0.517 / 0.518** (were unscored) | e160 / e160 + NB 12 | FR 3-25 replaced by a private bag of FR models: **-0.009** on both bases (and NB 12 again +0.001) | negative: do not touch FR 3-25 |
| coder057 exp465 (varc hcov w50 sdr); exp461 (varc rrf fclc sdr); adityaraj0612 exp462, exp454; hanzalatafzeel23 exp458, exp459 | v1 each | - | 0.523; 0.522; 0.522, 0.522; 0.522, 0.522 (were unscored) | omer / exp455 family | knob arms listed in the last scan: all at or below the 0.524 omer code | **RRF: exp461 (RRF of the final list with the KEEP1 fusion order) = 0.522, no gain** |
| wangmingye0829/v123-jl158 | v1 (12-07 03:26), new | - | unscored | omer | verbatim omer 0.524 (same code hash as varianceofx/casmi26-frontier-control-524, page 0.524) | - |
| rahulkrttty/casmi26-enveda-final-retrieval-fusion | v1 (12-06 23:31), new | - | unscored | v214-family (0.522 code) | older chain: formula-consensus overlay + ICE/GL KEEP1 0.5/0.5 H1N1, no STRAT, no jnliang scorers, analog loop caps removed (subprocess timeout 900 -> 3600 s) | wall-clock risk, not a candidate |
| listenj/casmi26-rdb4, -rdb6, -orderexp | v1, v1, v2 (12-06 22:38 to 12-07 06:13), new | - | unscored (siblings finalmass 0.510, v5fix 0.482, asic-rerank-v4 0.483) | "From Peaks to Structures" 0.511 lineage + a private scorer bundle | CPU-only; a final "mass-blend" reorder of all 25 and an RDB / nitrogen-rule formula filter with mass-ordered refill | not relevant at 0.527 |
| hukumjailer/casmi26-glacier-posneg-fold0 | v1 (12-07 02:39), new | - | no submission | - | GLACIER pos+neg fold-0 training notebook | - |
| matterhorn3838/evenda-casmi-2026-nextgen; czc230330 public-baseline-0465; chr1snv massspectosmiles-v4; muhakabartay cpu-only | - | - | 0.514; 0.465; 0.005; 0.289 | older lineages | not read in detail | - |
| unscored, unchanged since the last scan: adityaraj0612 exp474, exp481; shalukumari456 exp475, exp476, exp482; hanzalatafzeel23 exp477, exp483; coder057 exp479; xinghe0124 v145, v148, v151; jiyuhao1213 v229-v232; easonyanyan v74; guiwuer kz536 | - | - | still unscored | e160 / omer | includes the dn-insert-in-weak-lists arms at rank 3 and rank 2 on e160 (exp481-483), the closest public analogue of our VA insert | R23 (pending) |

## 3. Details

### 3.1 ctfxiao C2 "Wave-S1" cell (the only new scored signal)

- Lineage and evidence: c1-clean = omer verbatim = 0.524; c2-formal-v2 = c1 + cell 45 = 0.527. One account, one
  pair, 0.001 rounding. The same code reads 0.526 or 0.527 by account elsewhere (section 2), so read the gain as
  +0.003 +/- 0.001.
- Gate: `finite_lm < 0.50` (`library_max` from the same run's `frozen_candidate_evidence.parquet`), list length
  >= 2. Everything else is asserted byte-identical. `rank1_changed != 0` raises.
- Views: charge 1, positive only. Native `[M+H]+` views have priority (then nothing else is used); otherwise
  `[M+NH4]+` and `[M-H2O+H]+` re-tagged as `[M+H]+` without moving peaks, and `[M+Na]+` at weight 0.5.
  Negative-only molecules get no score and are not reordered.
- Score: `nlc_score` = sum of intensities of peaks assigned to `precursor_mz - loss` within
  `max(0.004 Da, 8 ppm)`, divided by total intensity; one peak per loss; losses offered only on a structural cue
  (O-glycoside SMARTS -> 162.0528 and 132.0423; ester -> 162.0317; sulfate -> 79.9568; phosphate -> 97.9769 and
  79.9663; aryl C-glycoside -> 120.0423 and 90.0317; any OH -> 18.0106; O-methyl -> 32.0262; carboxyl -> 43.9898;
  NH3 only for `[M+NH4]+`). Candidate score = weight-averaged over views.
- Rerank: per formula group with >= 2 members, `fused = z(1/(slot+1)) + 0.5 * z(nlc)` (sample z inside the group),
  members re-sorted **into the group's own slots**; slot 0 stays. So candidates never cross formula groups and a
  structure can only trade places with an isomer. With all members sharing the same cues the NLC z is 0 and the
  order is unchanged, so the cell acts only where isomers differ in glycoside / ester / carboxyl / methoxy cues.
- Empty-tail fill: only for weak lists shorter than 25, from `np_catalog_meta.parquet` in the private dataset, by
  absolute mass error then source count. The embedded `r3_official_exclusions.json` is keyed by the author's own
  dev ids (`q_...`), not test ids (`m_...`), so it is inert on the test set. Tail slots are worth at most 1/25 each;
  the +0.003 is unlikely to come from there, but the split is not measurable from outside.
- Why it should transfer to our 0.527 base: in both omer and e160 the STRAT weak group (`library_max < 0.825`,
  positive, ExtLib rank 1 kept) ends with its **pre-overlay** list, so for almost every `library_max < 0.50` positive
  molecule the cell sees the same list in both codes (up to NB 12 analog differences). The e160 gain (6-scorer fusion)
  lives outside that group. The two are close to disjoint, so the gains should add.
- Inputs needed, all present in our fork at the end of the run: `submission.csv`,
  `frozen_candidate_evidence.parquet`, `test.parquet`, RDKit 2026.03.3 (the adapter insists on that version and
  installs the `metric/rdkit-2026-3-3-wheel` wheel privately if the ambient one differs).
- Cost: CPU, at most 25 candidates x a few views on the weak molecules; seconds to a few minutes.

### 3.2 Facts that bear on our pending arms

- **Rank-2/3 inserts (VA):** aideesis dn-insert is now 0.522 on a 0.522 base (0.000; an earlier version -0.002).
  banany338's table (older bases): analog insert at ranks 3/5/7 as the last step 0.520 = base; AN2 with a wider gate
  0.517 (-0.004); AN2 "challenger" 0.522 on the v214 logic (0) and 0.522 on omer (-0.002). No public rank-2/3 insert of generated
  structures has scored above its base. The e160 dn arms at weak rank 3 and rank 2 (exp481-483) are still unscored.
  Our methane control (#9) remains the only clean measurement of displacement cost.
- **RRF / fusion of the fork's scorers (W4):** exp461 (RRF of the final list with a KEEP1 fusion order) is now
  scored: 0.522, no gain on its 0.522 parent (exp463 RRF K 40 was already 0.522). Nothing public tests a list-wide
  RRF on the non-weak, non-library lists of e160. banany338 v24 tests the 6-scorer fusion **inside** the weak group
  (pending); if it scores above 0.527 it says the scorers carry signal on weak lists and the weak group should be in
  W4's scope; if it scores below, STRAT's exclusion holds for the new scorers too.
- **Rank-1 lock or unlock:** youdian1s removes the lock on the non-weak group with heavier ICE/GL weights (pending).
  Known priors: lock +0.001 on the 0.521 code, -0.001 on STRAT (alexchilton C71); ctfxiao's +0.003 keeps a hard lock.
- **Neutral-loss features:** two flavours appeared today. (i) ctfxiao: structure-conditioned named losses as a
  same-formula tie-breaker in the weak tail, +0.003 measured. (ii) swx7ppj: mirror-spectrum cosine against train
  spectra as an RRF vote, unscored, on a 0.51 base, and it only scores candidates that have a train spectrum (which
  the library channels already cover). Only (i) is evidence.
- **Adduct widening:** youdian1s A1 (negative and chloride adducts into the forward simulators) is unscored. e160
  already reranks negative mode with the four jnliang scorers.
- **Analog neighbours:** NB 16 has been run by davutkursun (v13) and banany338 (v22) with no reported gain and
  davutkursun reverted to 12; NB 13 (dennis6886) and NB 16 (kchuang) are in flight. Treat NB as saturated at 12.
- **FR 3-25:** replacing it with a private FR bag costs 0.009 (nurikw3). Leave ranks 3-25 FR alone.

## 4. If the C2 cell is taken: integration notes

1. Take cell 45 of `ctfxiao__cas-dec06-c2-0524-formal-v2.ipynb` verbatim (constants `_C2_BUNDLE_B64`,
   `_C2_FILE_SHA256`, `_c2_formal_cell`), append it after STRAT in our 0.527 fork. No dataset to attach: without
   `np_catalog_meta.parquet` the adapter records `catalog_missing` and only reranks.
2. It must run **before** our VA insert and T1 anchor: it permutes same-formula slots among ranks 2-25, so an
   insert placed first could be moved by it (only if a same-formula isomer sits below), and its `protected rows
   byte-identical` check compares against the list it was given, which is fine in either order.
3. First submit it alone on the unchanged 0.527 fork (one clean A/B against #7), not stacked with VA.
4. The cell re-raises in the visible commit and falls back to the untouched `submission.csv` in the scoring rerun.
   It pip-installs the RDKit wheel into its own directory if the ambient version is not 2026.03.3; our fork already
   pins that wheel, so this path should not trigger.
5. Provenance: third-party code from a public notebook (Kaggle default licence Apache 2.0); credit ctfxiao. Read the
   2,000 lines once more before it goes into a kernel of ours (only `subprocess` use is the pip install above; file
   writes stay under `/kaggle/working`).
6. Cheaper check before spending the slot: the score function is 60 lines and deterministic. Re-implementing it and
   measuring same-formula pair accuracy on our np-examples weak lists (truth vs isomers at ranks 2-25) takes an hour
   and tells us whether +0.003 is plausible on our lists.

## 5. Recommendation, ranked by expected gain on the 0.527 base

| # | change | expected gain | confidence | cost | verdict |
|---|---|---|---|---|---|
| 1 | Append the ctfxiao C2 NLC weak-tail cell (no catalogue) to the 0.527 fork | +0.002 (0 to +0.003) | 50 % for >= +0.002, 70 % for >= +0.001, under 10 % for a loss | CPU cell, no data, 1 slot | **Take one slot** in the next 48 h: under the +0.010 pivot line, but nearly free and the only public change with a measured gain over its own control |
| 2 | Wait for banany338 v24 (6-scorer fusion inside the weak group) and youdian1s (rank-1 unlock + adduct widening) | unknown, public priors say 0 to +0.001 | low | 0 slots (others pay) | Do not copy; re-read their pages in 12 to 24 h, the result steers W4's scope |
| 3 | NB 13 / NB 16 / `MAX_QUERY_SPECTRA` 10 | 0 to +0.001 | low (NB 16 already shows no gain) | 1 slot each | No |
| 4 | swx7ppj mirror-spectrum RRF vote | not transferable (0.51 base, train-covered candidates only) | - | - | No |

Under the pivot rule nothing public reaches +0.010. The public frontier is flat at 0.527 with 163 teams on it; the
silver line (0.526) is one rounding step below us and the bronze line (0.524) is the omer code, so a regression of
0.002 costs a medal tier while +0.003 gains about 120 places. That asymmetry argues for rank-1-locked, weak-only
changes such as row 1 and against copying the unlock arm.

## 6. Files

New or refreshed under `data/external/kaggle_notebooks/` (`<owner>__<slug>.ipynb` + `.meta.json`):
swx7ppj neutral-loss-rrf-535, youdian1s a1-b2, dennis6886 spectral-neighbour-reranking, kchuang nb16-dose-527,
listenj rdb4 / rdb6 / orderexp, wangmingye0829 v123-jl158, rahulkrttty final-retrieval-fusion,
rushikeshpundkar notebook9ef1cf0c62 (unscored, 105 KB, not read), varianceofx frontier-control-524, matterhorn3838 nextgen,
hukumjailer glacier-posneg-fold0; refreshed: alexchilton 79-arms, sachchidanandadaki casmi26, ozertuu 0-524,
davutkursun guarded-overlay-cell (v15), banany338 (both), ctfxiao c2-formal-v2 and c1-clean, aideesis dn-insert,
nurikw3 frbag-nb12, kozykappa 0.527, dennis6886 candidate-rank-stability.
