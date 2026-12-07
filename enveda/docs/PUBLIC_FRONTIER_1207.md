# Public frontier 2026-12-07: every public notebook at 0.522 or more since 2026-11-27

Snapshot taken 2026-12-07 02:40 to 03:40 UTC. Read-only. Nothing was submitted, pushed or run.

## 0. Answer first

- **Nothing public beats our 0.527 base.** The highest page score is 0.527, held by two notebooks:
  `kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12` (our base) and `dennis6886/casmi26-candidate-rank-stability`.
  They run the same code (section 3). No notebook has a page score of 0.528 or more. Every title claim of 0.528 or
  more (`apex-530`, `kz530`, `kz532`, `kz536`) scores 0.458 to 0.508 or is unscored (flag a).
- **No new signal in public 0.522+ code is worth merging on board evidence.** Every gain since 0.520 is a knob or
  a guard (KEEP1, AS355/H1N1, STRAT, NB12, fusion weights) or the jnliang scorers already in the base. The new signals
  that appeared since 11-27 all score at or below their base: weak-group ICE/GL-verified analog/VT challengers
  (romantamrazov, 0.524 = base), CE-merged train-spectrum library for the weak group (rishabhbafnaiiitd, 0.524 = base),
  a de novo MS2-to-SMILES model (aideesis, 0.520 on a 0.522 base), DreaMS alignment fusion (guiwuer, 0.505 and 0.458
  on a 0.522 base). Two others use non-public data (FR bag, ctfxiao lockhead) and cannot be forked.
- **Two useful board facts from cheap public arms on the 0.524 STRAT base**: switching the VT tier off
  (`kmax` 1 -> 0, xinghe0124 v143) scores 0.512 (-0.012), and applying the STRAT rollback to the non-weak group
  instead of the weak group (dfenglei o524-nonweak) scores 0.515 (-0.009). Both say the late layers earn their keep
  only outside the weak group, as STRAT assumes.

## 1. Method

- Lists: `POST /api/i/kernels.KernelsService/ListKernels` (competitionId 143318) sorted by SCORE_DESCENDING
  (500 rows), DATE_RUN (800 rows, back to 11-24) and VOTE_COUNT (300 rows): 1,062 notebooks, 666 run since 11-27.
  This route returns `bestPublicScore` (the page score shown on the Code tab), so "verified" below means the page
  score. It is the best score of any version of the notebook, not necessarily of the current version (the
  per-version route `ListKernelVersions` returns run status but no score).
- Pulled with `GET /api/v1/kernels/pull` into `data/external/kaggle_notebooks/<owner>__<slug>.ipynb` plus
  `.meta.json` (the meta now carries a `list` block: scriptVersionId, page score, commit runtime, data source names):
  set A = 80 notebooks with page score >= 0.522, set B = 40 with a title claim of 52x/53x, set R = 12 parent
  references. Set C = 120 unscored notebooks run since 12-02, scanned for markdown claims; the 45 whose markdown
  quotes 0.522 or more are saved next to the others (all of these numbers are inherited parent banners, section 5).
- Diff: packed cells (base85/base64 + lzma/zlib) were decoded statically (no code executed), every notebook was
  flattened to code lines, clustered by exact hash, and diffed against its declared parent or the nearest earlier
  notebook by line-set Jaccard. Board cross-checks come from alexchilton's 79-arm notebook (refs in parentheses).
- The 0.527 base on disk was re-pulled; its code hash is unchanged (`b1f4fd08ffe2e0d1` over code cells, version 36).

## 2. Lineage of the frontier

| page | notebook | change on its parent |
|---|---|---|
| 0.520 | kozykappa `casmi26-lb-0-520-v66ag-overlay-ice-gl` | V66AG analog channel + formula-consensus overlay + guarded ICE/GL isomer fusion (alex 59278264) |
| 0.521 | kozykappa `casmi26-lb-0-521-isomer-fusion-as355` / koushikrudra `lb-0-521-casmi-overlay-gli` | GLACIER input policy H1N1 -> AS355 / AN2 analog rank-2 insert (both 0.521; together 0.521, alex C62) |
| 0.522 | jiyuhao1213 `casmi26-v214` | `FUSE_KEEP1 = True` (fusion reorders ranks 2-25 only), GL policy back to H1N1 (alex 59344256) |
| 0.523 | panyizhouhahaha `casmi26-0-521-fuse75-as355` | AS355, fusion weights 0.75/0.75, simulator budget 1500 -> 3000 s, FCLC leader correction (alex 59396233) |
| 0.524 | omerfarukmerey `casmi26-lb-0-524-rerank-only-where-it-helps` | AN2 + AS355 merge (0.521) + STRAT: weak molecules get the pre-overlay list back (alex 59391221) |
| 0.525 | yunlong `casmi26-v111-v524-nb12` | analog `TOP_NEIGHBOURS` 8 -> 12 on the 0.524 code |
| 0.526 | jnliang `casmi-e160-0524-strat-keep1-6p-h1n1` | 6-model isomer fusion (ICE, GL + jnliang V10, V9, V7, V11; first rerank for negative mode), KEEP1, H1N1 (alex 59434010) |
| 0.527 | kozykappa `casmi26-lb-0-527-6-scorer-fusion-analog-n12` | e160 + `ac.TOP_NEIGHBOURS = 12` |

## 3. Catalogue: page score >= 0.522, run since 2026-11-27

Flags: (a) claims >= 0.528; (b) new signal (model, dataset, channel); (c) touches the weak/restpos group or
class-3 generation; (d) runtime or wall-clock behaviour beyond the base's own stage guards. All notebooks inherit the
base's guards (stage `*_SESSION_S` 8.0 to 8.8 h, analog loop cap 2,700 s / 7.25 h, VT budget 6,000 s, fusion
`_fw_budget`), so (d) is set only for added or changed time behaviour. "New datasets" is relative to the parent's
`datasetDataSources`. Commit runtimes are 2,500 to 3,100 s for all of them (fast commit mode).

### 3.1 0.527 to 0.525

| ref | ver | claimed | page (verified) | parent | one-line delta | new datasets | flags |
|---|---|---|---|---|---|---|---|
| kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12 | 36 | 0.527 | 0.527 | e160 | `ac.TOP_NEIGHBOURS = 12` set after `import analog_core` (module global, used at call time in `neighbours()`; in-process, so the override is effective) | none | - |
| dennis6886/casmi26-candidate-rank-stability | 12 | 0.526 (md) | 0.527 | e160 | `TOP_NEIGHBOURS = 12` written into the packed `analog_core.py` (sha `1bdd246a...`) + a proof cell asserting the fusion audit; functionally identical to our base | none | - |
| ozertuu/0-524-casmi26-dual-neural-physical-isomer | 232 | 0.524+ (title), 0.526 (md) | 0.526 | e160 | code-identical to dennis6886 above | none | - |
| banany338/casmi26-v66ag-explained-public-inputs-only | 23 | 0.527 (md) | 0.524 (older version) | e160 | code-identical to dennis6886 above | none | - |
| banany338/casmi26-0-522-explained-ice-gl-rank-1-lock | 23 | 0.522 (title); v21 0.526 | 0.526 (v21 = e160 verbatim) | kozykappa 0.527 | v23: positive-mode fusion weights ICE 0.20, GL 0.20, V10 0.26, V9 0.12, V7 0.12, V11 0.10 (from 0.25/0.25/0.22/0.10/0.10/0.08); v22 (not current): NB 16. Both "pending" in its own table | none | - |
| jnliang/casmi-e160-0524-strat-keep1-6p-h1n1 | 2 | 0.526 | 0.526 | omer 0.524 | KEEP1 on the fusion, GL H1N1, fusion of 6 scorers: pos ICE 0.25, GL 0.25, V10 0.22, V9 0.10, V7 0.10, V11 0.08; neg V10 0.48, V9 0.22, V7 0.16, V11 0.14 (new: negative-mode isomer rerank) | jnliang/casmi26-scorer-v7-crossphys, -v7-xinst, -v9-fwdfrag, -v10-fwdfrag, -v11-isomercross | b (already in our base) |
| verbatim e160: wangxintong111/casmi26-e160-fork-v1, hzz1759780295/casmi26-oz526-capture-1206, sachchidanandadaki/casmi26 (v36), alexchilton/casmi26-0-526-what-moved-the-board-79-arms (v19) | | 0.526 | 0.526, 0.526, 0.524, 0.524 (alex scored this code 0.526, ref 59434010) | e160 | code-identical | none | - |
| evgendvorkin/spectra-to-structures-deep-eda-molecular-clues | 53 | 0.526 (md) | 0.526 | e160 | e160 with the packed cells written out inline, EDA cells added; analog LightGBM `analog_ranker3.txt` read from a dataset (same sha `83ee5eab...`) instead of the packed output cell; NB stays 8 | evgendvorkin/ranker | - |
| mizeroluckygall/casmi26-6-scorer-rank-1-locked-fusion | 5 | - | 0.526 | e160 | cosmetic: proof JSON cell replaced by a print | none | - |
| jnliang/casmi-e159-0524-strat-keep1-6p-as355 | 1 | - | 0.526 | e160 sibling | GL policy AS355 instead of H1N1 in the 6P fusion | same as e160 | - |
| yunlong/casmi26-v111-v524-nb12 | 2 | 0.525 | 0.525 | omer 0.524 | `TOP_NEIGHBOURS` 8 -> 12 in `analog_core.py`; md: +0.001 on three bases, `MIN_SCORE` 0.5 -> 0.35 and AN2 share 1.0 gave 0 | none | - |

### 3.2 0.524

| ref | ver | claimed | page | parent | one-line delta | new datasets | flags |
|---|---|---|---|---|---|---|---|
| omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps | 2 | 0.524 | 0.524 | panyizhouhahaha 0-521-an2-as355 (0.521) | +82 lines: snapshot `submission_pre_overlay.csv` before the overlay; `_weak_group` (library_max < 0.825, ExtLib kept rank 1, positive only); weak molecules get the snapshot back (undoes overlay, AN2, ICE/GL) | none | c |
| verbatim omer: xinghe0124 v130, dovydigital p230, adityaraj0612 exp445, mobeenfatimah (copy), mgoto51004 e016, easonyanyan v72, mraz1006 v24, hzz1759780295 omer524-capture, jnliang e158b, dfenglei o524-fork, xhqm666 lb-0-524-rerank-fork, wenmeigui rerank-0524d | | 0.524 | 0.524 (all 12) | omer | code-identical | none | c |
| romantamrazov/casmi-2026-spectral-parallax | 31 | 0.524 | 0.524 | omer | + "SP524" weak-group stage: challengers from the analog channel (direct < 0.80) and the VT tier (z >= -0.3 vs the list's best) that share the formula of rank 1 or 2 with >= 2 same-formula references in the top 8 are re-simulated with ICEBERG + GLACIER; promoted to rank 2-5 only if both engines beat every reference by 0.045 (both channels) or 0.085; rank 1 locked; at most 240 molecules | none | b (recombination of existing channels), c, d (planning stops at 100 s, stage budget 1,050 s, ICE/GL 420 s each) |
| rishabhbafnaiiitd/casmi26-skip-weak-sims-guard-the-leader | 11 | 0.524 | 0.524 | omer | `ICEGL_SKIP_WEAK` (rerun skips ICE/GL simulation for weak molecules, whose fusion STRAT discards anyway) + MERGEDLIB: CE-merged train.parquet spectra (fragment + neutral-loss cosine) for weak molecules, thresholds fitted on held-out enveda-np-examples (precision 0.80 -> rank-1 promotion with leader margin 0.10, 0.35 -> rank-2 insert) + FCLC | none | b, c (rank-1 changes in the weak group), d (900 s budget, skipped after 8.1 h) |
| lucifer19/ionwraith-ii-leader-locked-isomer-fusion | 2 | 0.524 (md: v1 0.522) | 0.524 | own IonWraith II v1 (v214-like) | the author's repackaged 0.521/0.522 chain plus omer's STRAT; about 1,500 lines differ from v214 (packaging, figures); no new dataset; not fully audited | none | c |
| shalukumari456/casmi26-exp447-omer-w55-fclc-sdr (= coltondowning/casmi-v19-exp447w55) | 1 | - | 0.524 | omer | `NPX_LAM` 0.35 -> 0.38, fusion weights 0.55/0.55 (no KEEP1), `_fw_budget` 1500 -> 3000 s, + FCLC (ranks 2-3 to rank 1 on a two-engine forward margin, library_max < 0.75) + SDR (scorer-disagreement rerank of ranks 2-25, rank 1 locked, max shift 3) | none | d (doubles simulator budget) |
| hanzalatafzeel23/casmi26-exp449-omer-b3000-fclc-sdr | 1 | - | 0.524 | exp447 | fusion weights 0.5/0.5 | none | d |
| coder057/casmi26-exp453-omer-npx-b3000-sdr | 1 | - | 0.524 | exp449 | `FCLC_MIN_GAP` 0.02 -> 0.04 | none | d |
| xinghe0124/casmi26-v136-omer524-fuselock | 1 | - | 0.524 | omer | `FUSE_KEEP1 = True` (alex C71: same change 0.523 on his account) | none | - |
| xinghe0124/casmi26-v137-omer524-fusegate | 1 | - | 0.524 | omer | fusion may replace rank 1 only if both engines give the new leader gap >= 0.02 and >= 15 % relative | none | - |
| dfenglei/casmi26-o524-prean2 | 1 | - | 0.524 | omer | `STRAT_SNAPSHOT` pre_overlay -> pre_an2 (weak group keeps the overlay) | none | c |
| davutkursun/casmi26-v66ag-guarded-overlay-cell | 13 | 0.526 (md) | 0.524 | e160 | v13: patches `analog_core.py` NB 8 -> 16 (v11 ran NB 12) + an appended "v3 overlay" cell with `EXPERIMENT = 'none'` (options lock_unconfirmed, isotope M+1 check, probes; all off) | none | - |

### 3.3 0.523 and 0.522

| ref | ver | claimed | page | parent | one-line delta | new datasets | flags |
|---|---|---|---|---|---|---|---|
| panyizhouhahaha/casmi26-0-521-fuse75-as355 (= wenmeigui/casmi26-retrieval-fusion) | 1 | 0.521 (title) | 0.523 (alex 59396233: 0.523) | v214 | AS355, KEEP1 weights 0.75/0.75, budget 3000 s, + FCLC | none | d |
| panyizhouhahaha/casmi26-0-523-fclc-library-gate-open | 1 | 0.523 | 0.523 | fuse75 | `FCLC_LIB_MAX` 0.75 -> 1.01 | none | d |
| panyizhouhahaha/casmi26-0-523-npx-lam038 | 1 | 0.523 | 0.523 | fuse75 | `NPX_LAM` 0.38 | none | d |
| jiyuhao1213/casmi26-v226 | 1 | - | 0.523 | v215 | `NPX_LAM` 0.38 + ACR (top-3 generated analogs, direct < 0.80, 8 ppm, inserted at rank 4) + analog dump of structures | develuse/casmi26-rdkit-2025-3-6-cp313, seyitkaangunes/casmi26-glacier, studyexchange/enveda-casmi26-s46-iceberg-assets (third-party copies of RDKit/GLACIER/ICEBERG assets) | - |
| shalukumari456/casmi26-exp456-varc-hcov-w55-sdr | 1 | - | 0.523 | exp455 | GL policy HCOV (H adducts only, raw spectra only when no H) | none | d |
| shalukumari456/casmi26-exp467-an35-hcov-w55 | 1 | - | 0.523 | exp456 | AN2 share 0.35 | none | d |
| shalukumari456/casmi26-exp464-an75-tau80-sdr | 1 | - | 0.523 | exp457 | AN2 share 0.75, weak `lib_tau` 0.80 | none | c, d |
| xinghe0124/casmi26-v132-omer524-preicegl2 | 1 | - | 0.523 | omer | STRAT snapshot = pre_icegl2 (weak group undoes only the ICE/GL fusion) | none | c |
| jiyuhao1213/casmi26-v214 (+ verbatim: mizeroluckygall safe-isomer-fusion-leader-locked v4, dovydigital v214-repro-1204, guiwuer kz522-v214-adopt, mgoto51004 e015, cosmorin muse-guard-enveda-20261205-v214-0522, dfenglei c522v214-fork, easonyanyan v73-jy214) | 1 | - | 0.522 (alex 59344256) | kozykappa 0.521 AS355 | `FUSE_KEEP1 = True`, GL H1N1 | none | - |
| jiyuhao1213/casmi26-v215 (+ verbatim: easonyanyan v71-v215, dovydigital v215-repro-1204, names231/casmi26-v215) | 1 | - | 0.522 | v214 | AS355, KEEP1 weights 0.65/0.65 | none | - |
| jiyuhao1213 v217 / v218 / v219 (+ panyizhouhahaha v219-verbatim) / v221 / v223 | 1 | - | 0.522 each | v214 | budget 3000 s with `FUSE_TOP_N`, `FUSE_MINM` knobs; v218 AS355, v219 weights 0.75, v221 min_covered 3, v223 GL N1 | none | d |
| adityaraj0612/casmi26-exp429-v215-b3000 | 1 | - | 0.522 | v215 | budget 3000 s | none | d |
| jaxa623/casmi26-lb-0-522-when-should-r3-overtake-r2 | 3 | 0.522 | 0.522 | v215 | Pair23: swap ranks 2 and 3 when a pairwise logistic on LOTUS/PubMed/substance gaps says so (+0.001 on 0.521; alex C66: 0 after the lock) | none | - |
| ferchichiwassim/casmi26-v215 | 3 | - | 0.522 | v215 | + NLC neutral-loss consistency (sugar/acyl/sulfate losses derived from structure) with gated rank-1 swap | none | - |
| mixord/casmi26-public-lb-0-522 | 1 | 0.522 | 0.522 | v215-like | a different frozen 0.465 base blob (sha `cc5dbb37...` vs `d1e757c2...`) + NLC with rank 1 off | none | d (frozen base differs; not audited) |
| aideesis/casmi26-isomer-fusion-522-fork | 1 | - | 0.522 | v215 | `AGREE_TOWER = True` | none | - |
| shalukumari456/casmi26-exp446-omer-v215-fclc | 1 | - | 0.522 | omer | KEEP1 0.65/0.65, budget 3000 s, FCLC gap 0.04 | none | d |
| hanzalatafzeel23/casmi26-exp450-omer-lt85-w65-fclc | 1 | - | 0.522 | exp446 | NPX 0.38, weak `lib_tau` 0.85, FCLC gap 0.02 | none | c, d |
| hanzalatafzeel23/casmi26-exp451-omer-w70-noe1 | 1 | - | 0.522 | exp446 | NPX 0.38, weights 0.70, FCLC gap 0.02, lib 0.65, no Engine-1 requirement | none | d |
| mraz1006/casmi26-v25-kozy-beyond0524-variantc (= dfenglei/casmi26-k524late-fork) | 1 | - | 0.522 (kozykappa's own page 0.523, alex C72) | omer | `AN2_TOP_SHARE` 0.5 -> 1.0 | none | - |
| adityaraj0612/casmi26-exp455-varc-w55-fclc-sdr | 1 | - | 0.522 | exp447 | AN2 share 1.0 | none | d |
| shalukumari456/casmi26-exp457-varc-tau85-w55-sdr | 1 | - | 0.522 | exp455 | weak `lib_tau` 0.85 | none | c, d |
| coder057/casmi26-exp460-varc-w55-noe1-sdr | 1 | - | 0.522 | exp455 | FCLC gap 0.03, lib 0.65, no Engine-1 requirement | none | d |
| shalukumari456/casmi26-exp463-varc-rrf40-sdr | 2 | - | 0.522 | exp455 | RRF (K 40) of the final list with a KEEP1 0.65 fusion order | none | d |
| xinghe0124/casmi26-v140-omer524-iceonlygate | 1 | - | 0.522 | v137 | the gated fusion with ICEBERG only (GLACIER inert) | none | - |

80 notebooks in total, 48 distinct codes: 32 are code-identical copies (same decoded code lines, blank lines and trailing spaces ignored) of e160, omer, v214, v215, v219, exp447, fuse75, variant C or the dennis6886 code.

## 4. Title claims with page score below 0.522 (set B)

| ref | page | delta | new datasets | flags |
|---|---|---|---|---|
| mohitnehete2005/casmi26-apex-530-sota-v66ag-an2-c1-fclc-sdr-v16 | 0.508 | v215-lineage + AN2, overlay scale 1.0, AGREE_TOWER, FCLC, SDR | none | a (title 530) |
| mohitnehete2005 apex-526-...-facs-v15 / apex-525-...-v14 (= qianshichao/casmi26-pub0525) | 0.516 / 0.520 | fusion over top 35 with rank 1 kept / NLC off, H1N1 | none | a-like titles, refuted |
| shoryakumarmishra own-fusion-v1(-b-k30)-apex530-banany522-rrf | 0.508 | RRF of two public chains | none | a (title 530) |
| guiwuer kz530-dreamsfuse2 / kz532-dreamsunion / kz536-e448-dreams | 0.505 / 0.458 / unscored | DreaMS alignment model ranks or adds window candidates (RRF K 25, union top 25); kz536 = omer + HCOV + KEEP1 0.65 + 3000 s + DreaMS | n10705013/casmi26-align-weights-1011, -align-train-inputs-1014 | b (negative: -0.017 and -0.064), d; "kz5xx" are labels, not scores |
| guiwuer/casmi26-kz523-apoff | 0.518 | `APRIOR_KEEP1 = False` on v215 with H1N1 | none | - |
| aideesis/casmi26-522-dn-insert | 0.520 | de novo MS2-to-SMILES model (`infer_casmi.py`, `dnv1_best.pt`), 10 samples, 1 insert at rank 3 + tail where the analog channel has no neighbour, 10 ppm, skipped after 6 h | aideesis/casmi26-dn-model-v1 | b, c, d; -0.002 on its 0.522 base; training provenance not checked |
| oz526 forks, unscored: adityaraj0612 exp473 (base), exp474, exp481; shalukumari456 exp475, exp476, exp482; hanzalatafzeel23 exp477, exp483; coder057 exp479; ezberch v195, v196, v197 | - | e160 with NB 8, plus AS355 / FCLC / SDR / KEEP1 off / V11 boost; exp481-483 add the aideesis dn model in weak lists at rank 3 or 2 (20 samples, 2 inserts, 12 ppm, deadline 8.78 h) | aideesis/casmi26-dn-model-v1 (exp481-483) | b, c, d |
| nurikw3/casmi26-p526-frbag, -frbag-nb12 | unscored | FR 3-25 replaced by a bag of FR models (`fr_ours_big.pt`, ...) from dataset slug `casmi26-fr-bag` | a dataset that is not public (empty name in the metadata) | b; not reproducible |
| xinghe0124 v143-omer524-vtkmax0 | 0.512 | VT `kmax` 1 -> 0 | none | VT tier worth +0.012 on the 0.524 base |
| dfenglei/casmi26-o524-nonweak | 0.515 | `STRAT_GROUP = 'nonweak'` | none | c; -0.009 |
| xinghe0124 v131 hcov, v134 nohv, v145 fuselam065, v148 vtkmax2, v151 vtc1low | unscored | GL HCOV; weak group widened to molecules without [M+H]/[M+NH4]/[M-H2O+H]; weights 0.65; VT kmax 2; VT c1 1.5 -> 0.5 | none | c (v134) |
| olehrcl p522-* (4 notebooks) | 0.031 to 0.498 | modified frozen base + private kernel sources (empty names) | private kernels | not reproducible |
| mgoto51004/enveda-casmi26-e014-frontier-0-522-fork | 0.520 | + ozertuu analog channel dataset and kernel easonyanyan/casmi26-v50-multice-rank1-rescue | ozertuu/casmi26-analog-channel | b |
| cosmorin enveda-v214- / omer524-reproduction | unscored | verbatim v214 / omer | none | - |

## 5. Unscored notebooks since 12-02 (set C, 120)

All 0.52x numbers in their markdown are banners inherited from the parent (omer 0.524, e160 0.526, v215 0.522); none
reports a new score. By content:
- One-knob arms on omer/exp455/v226 (adityaraj0612, shalukumari456, hanzalatafzeel23, coder057 exp4xx; jiyuhao1213
  v222-v232; mileswang070808 STRAT tau 0.85 and ICE/GL-only undo; wenmeigui rerank-0525w2; ctfxiao c1 clean): AN2
  share 0.25-0.5, HCOV, RRF 25/40, FCLC rank 4, w 0.50-0.75.
- Verbatim auto-copies (jacobcascone, yyyyhhhhwww, easonyanyan v74-jnl160, wangxintong111 e160-nostrat = e160 with
  `STRAT_ON = False`).
- New code on private data (cannot be forked): ctfxiao cas-dec06-c2 (worker "wave S1" adapter) and c3 ("SpecGraph-GINE
  v1 + FwdGraph-MS2 v1 + 553k StaticCat lockhead" reorders ranks 2-25 where library_max < 0.5, rank 1 locked);
  listenj ASIC rerank series. Their bundles come from datasets with empty (non-public) names.
- Training or analysis notebooks with no submission: hukumjailer (DreaMS GINE folds incl. negative mode, timsTOF
  GLACIER fold 0, Forward MS2 all-adduct folds, phase-4 OOF meta ranker; code in attached scripts, 7 to 45 lines of
  notebook code), jtheyogi analog-ranker training, cherie01 rlite generation README, zhincez analogue channel
  explained, knightfork / markbarney / yuna5577 / pablodiegoo analyses, chr1snv MassSpecToSmiles.
- wenmeigui/casmi26-guard-v2: omer + a train-spectrum guard that promotes a candidate to rank 1 when a library
  spectrum of that structure explains the query clearly better than the current leader (unscored).

## 6. What to fork or merge

1. **Fork: keep kozykappa 0.527 v36 as the base.** It is the best page score, its code equals dennis6886's 0.527
   and ozertuu's 0.526 (so the same code reads 0.526 or 0.527 by account or version), and every input is public.
   There is no better public fork. Do not switch to dennis6886/ozertuu: same lists, extra assertion cell.
2. **No public signal to merge for score.** Every candidate is flat or negative on the board: knob changes (fusion
   weights, NB 16, AS355, HCOV, AN2 share, KEEP1 on STRAT, FCLC, SDR, RRF) sit at 0.522-0.524 on their bases, and the
   new channels (DreaMS fusion -0.017/-0.064, dn insert -0.002, merged train library 0, parallax 0) do not add.
   banany338 v22/v23 (NB 16, more weight on the jnliang scorers in positive mode) are the only untested knobs on the
   exact 0.527 code; their result should appear on banany338's page within a day. Not worth a slot of ours.
3. **Worth reading for our own weak-group work (design, not score):**
   - romantamrazov Spectral Parallax: rank-1-locked, ICEBERG + GLACIER margin test of weak-group challengers
     against same-formula references; the closest public template for verifying our VA shortlist (FABLE E4).
     It scored 0.524 = base, i.e. no harm with its 0.045/0.085 gates and ranks 2-5.
   - rishabhbafnaiiitd `ICEGL_SKIP_WEAK`: the e160 fusion simulates weak molecules whose result STRAT then discards.
     Skipping them in the rerun would free GPU minutes for our cells with no change to the lists; needs a port to
     the e160 6P cell (the public version patches the omer cell) and a byte-equality check on the visible run.
   - aideesis/casmi26-dn-model-v1: the only public de novo generator wired into the chain; on 0.522 it cost 0.002
     at rank 3 + tail. Useful only as a negative control for VA-at-rank-3 (our E1 arm b).
4. **Wall-clock risk (d) for any verbatim fork**: the 3000 s simulator-budget variants (fuse75, exp4xx, jiyuhao
   v217+) can spend up to about 50 more minutes of the 9 h scoring run (ICE and GL budgets 1,500 -> 3,000 s each); romantamrazov stops planning after 100 s, so its output
   depends on machine speed; dennis6886's older parent-spectrum notebook (page 0.515) scored 0.497 twice on alexchilton's
   account for this reason. Our base has none of these additions.
