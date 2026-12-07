# Public frontier refresh 2026-12-07 C: notebooks created, rerun or newly scored since 08:00 UTC

Snapshot taken 2026-12-07 14:00 to 14:15 UTC. Read-only. Nothing was submitted, pushed, forked or run on Kaggle.
No third-party code was executed (packed cells were decoded statically, as in docs/PUBLIC_FRONTIER_1207B.md).

## 0. Answer first

- **FLAG: one public notebook now has a page score of 0.531.**
  `sanpier/casmi26-lb-0-531-neural-rank-1-swap` (v1 run 12-07 00:11, made public with v2 at 09:13; v2 only adds
  markdown). It is **our base plus one appended cell**: the kozykappa 0.527 code (e160 + analog NB 12; all 25 data
  sources identical, no new dataset, no new model) plus
  1. one line in the packed e160 fusion cell that exports its member scores to a global (`_C2_E160_STATE`: V10, V9,
     V7 CrossPhys, V11, ICEBERG, GLACIER per molecule and SMILES), and
  2. a 340-line CPU cell after STRAT, the "neural rank-1 swap" (section 3.1): on **ICE-blind lists** (neither ICEBERG
     nor GLACIER scored any candidate: negative mode, unsupported adduct, over budget) with `library_max < 0.825`, a
     **same-formula** candidate of the final top 25 that **all four** jnliang scorers score above the leader takes
     rank 1 and the old leader goes to rank 2. Only the **15 lists of 400** with the largest agreed margin change.
  Author's claim: 0.527 -> 0.531 (+0.004) on his account (team "Saner Turhaner", board rank 77, 0.531). That is half a
  public rank-1 molecule net (one list moving rank 2 -> rank 1 = +0.004), out of about 4 to 5 changed public lists.
- **Not yet reproduced by anyone else.** Ten copies were run between 09:20 and 13:24 (section 2), among them the
  maintainers of three 0.527 notebooks (dennis6886, banany338, ozertuu). None has a score yet; no team has reached
  0.531 since 08:10 (board 14:07). Our own reruns take about 7 h, so their readouts are due about 16:00 to 20:00 UTC.
- **Estimated gain on our 0.527 fork: +0.004 (range +0.000 to +0.004), about 70 % for 0.531.** The base code is ours
  line for line, so the transfer is as direct as it can be; the uncertainty is account-to-account rerun noise (the same
  code reads 0.526 or 0.527 by account) and that the whole gain is one public molecule. Private value is unproven:
  +1 net of about 5 public swaps says nothing firm about the other 10.
- **Recommendation: take it, first slot of 12-08 (today's five are used).** Rank 1 is touched, which our rules avoid,
  but this is a defensive move: 341 teams sit at 0.527 and the silver line is now inside that tie (section 4). When
  the copies score, 0.531 becomes the new fork level, as 0.527 did within a day. Order of slots:
  1. our 0.527 fork + sanpier cell, nothing else (clean A/B against #7; expected 0.531);
  2. NLC (ctfxiao C2) on top of it only if NLC alone has read >= 0.529; the two act on disjoint lists (NLC: positive
     weak lists with `library_max < 0.50`, ranks 2-25; swap: ICE-blind lists, ranks 1-2), so the gains should add.
  Re-read the Code tab at about 17:00 UTC: if three or more copies read 0.531 the estimate rises to about 90 %; if they
  read 0.527 the cell does not transfer and the slot goes back to the 1207B plan.
- **Nothing else new is worth a slot.** No second appended cell with a control appeared. The de novo inserts on e160
  are now scored: weak rank 3 = 0.526 (0.000), weak rank 2 = 0.524 (-0.002), which matches our #8 to #10 readouts.
- **Medal lines (board 14:07 UTC, 7,049 teams, 6,899 above 0):** gold rank 24 = **0.541**, silver rank 352 =
  **0.527**, bronze rank 704 = **0.526**. Both lower lines rose by one step since 08:10 (were 0.526 and 0.524).
  0.527 is ranks 148-488 (341 teams, ordered by submission time); **we are rank 372, 20 places under the silver line**.
  0.528 would be rank 120-147, 0.531 rank 75-82. Gold needs +0.014.

## 1. Method

Same calls as 1207B section 1. `ListKernels` by SCORE_DESCENDING (300), DATE_RUN (400), DATE_CREATED (200): 468
notebooks; top page re-read at 14:11, no change. 30 notebooks pulled into
`<scratchpad>/frontier_1207c/nb/` (the new ones copied to `data/external/kaggle_notebooks/`), flattened after static
decoding and diffed against the on-disk 0.527 base (kozykappa v36, code hash unchanged). `ListKernelVersions` for five
notebooks. Board: full CSV download. Forum: topic list (60 newest) and 12 topics read. "Newly scored" = page score
differs from the `list` block saved by the 08:00 scan.

## 2. Table: created, rerun or newly scored since 08:00 UTC

| ref | version (run UTC) | page score | base | exact delta | bears on |
|---|---|---|---|---|---|
| **sanpier/casmi26-lb-0-531-neural-rank-1-swap** | v1 00:11, v2 09:13 (markdown only) | **0.531** | kozykappa 0.527 | + state export line, + neural rank-1 swap cell (ICE-blind, 4/4 agreement, cap 15); NB 12 written into the embedded `analog_core.py` instead of `ac.TOP_NEIGHBOURS = 12` | **rank-1 unlock on ICE-blind lists, +0.004 claimed** |
| copies of sanpier, code hash identical: zhenruiweng/casmi26-s531, easonyanyan/casmi26-v75-san531, listenj/casmi26-fork531, haomingyang0629/casmi26-0531-verbatim-20261207, amanatar/casmi26-0531-public-match, ozertuu/0-524-...-isomer v236, banany338/casmi26-0-522-explained v24, dennis6886/casmi26-spectral-neighbour-reranking v4 | 09:20 to 13:24 | unscored (ozertuu and banany338 pages show 0.527 from older versions) | sanpier | none | reproduction, pending |
| mizeroluckygall/casmi26-six-model-fusion-neural-rank-1-swap | v2 09:36 | unscored | sanpier | comments and the final proof print only | reproduction, pending |
| kchuang/casmi26-e367-nb16-on-531 | v1 12:22 | unscored | sanpier | `ac.TOP_NEIGHBOURS = 16` | none (NB saturated) |
| banany338/casmi26-0-522-explained-ice-gl-rank-1-lock | page 0.526 -> **0.527** | 0.527 | kozykappa | from v22 (NB 16) or v23 (weights ICE/GL 0.20, V10 0.26): neither beats 0.527 | NB 16 = NB 12 |
| zakebb/casmi26-v11-n16-offline | v2 02:18 | **0.527** (new in the list) | kozykappa | NB 16 + audit counters | NB 16 = NB 12, second account |
| zakebb/casmi26-candidate-rank-stability, ghazarosbarseghyan91/casmi26-0526-an12-ours, sachchidanandadaki/casmi26 (0.524 -> 0.527), swx7ppj/casmi26-six-scorer-fusion-527 (unscored) | - | 0.527 x3 | dennis6886 / kozykappa verbatim | none | the 0.527 code reads 0.527 on three more accounts |
| banany338/casmi26-v66ag-explained-public-inputs-only | v26 08:32 | 0.527 (older version) | kozykappa | v24 to v26: STRAT weak group gets its pre-overlay list reranked by the 6-scorer fusion, rank 1 locked (`submission_pre_overlay_6p.csv`) | weak-group fusion: still no score after 8 h; not above 0.527 |
| adityaraj0612/casmi26-exp481-oz526-dn-weak-r3 | 12-07 01:52 | **0.526** (was unscored) | e160 NB 8 (0.526) | de novo insert at weak rank 3 | **0.000** |
| hanzalatafzeel23/casmi26-exp483-oz526-dn-weak-r2 | 12-07 01:52 | **0.524** | e160 NB 8 | de novo insert at weak rank 2 | **-0.002** |
| coder057 exp479 (AS355 + FCLC4), hanzalatafzeel23 exp477 (AS355 + V11 boost), shalukumari456 exp476 (FCLC 0.4) | 12-06/07 | 0.526 each | e160 NB 8 | knobs | 0.000 |
| xinghe0124 v148 (VT kmax 2), v145 (fuse lambda 0.65), v151 (VT c1 low) | 12-07 | 0.524, 0.519, 0.509 | omer 0.524 | knobs | 0, -0.005, -0.015 |
| jiyuhao1213 v229, v230; easonyanyan v74-jnl160; wangmingye0829 v123 | - | 0.524, 0.523; 0.526; 0.524 | omer / e160 | - | at or below base |
| swx7ppj neutral-loss-rrf-535; rahulkrttty final-retrieval-fusion; listenj rdb6 | - | 0.453; 0.458; 0.452 | older lineages | as described in 1207B | negative |
| youdian1s a1-b2 (rank-1 unlock on covered lists + ICE/GL 0.35 + negative adducts into the simulators) and its copy coder057 exp488 | 07:06 / 09:58 | unscored | kozykappa | unchanged | rank-1 unlock on ICE-covered lists: pending |
| adityaraj0612 exp485 (a1b2 + AS355 + FCLC), shalukumari456 exp486 (a1b2 + dn weak rank 3, non-weak tail), coder057 exp484 (dn rank 3 on all lists), hanzalatafzeel23 exp478 (no KEEP1 + FCLC), listenj fork526, kchuang nb16-dose-527, jiyuhao1213 v231 | 08:45 to 11:22 | unscored | e160 / kozykappa | knob and insert arms | pending |
| haomingyang0629/casmi26-0536-dreams-20261207 | 12:17 | unscored | guiwuer kz536 lineage (DreaMS alignment, no jnliang scorers; siblings scored 0.505 and 0.458) | - | title is a label |
| cracker1war/casmi26-evidence-gap-baseline | 12:48 | unscored | older 9-dataset pipeline | - | none |
| alexchilton 79-arms | retitled 0.527 | 0.526 | now dennis6886 0.527 verbatim | no new arm; log line: 0.527 on his account (ref 59460879) | - |
| ctfxiao c2-formal-v2 | unchanged | 0.527 | omer + NLC | no new version, no NLC-on-e160 notebook from this author | - |

## 3. Details

### 3.1 The sanpier cell (static read, cell 41)

- **Inputs:** `submission.csv` after STRAT, `frozen_candidate_evidence.parquet` (`library_max`), and the e160 cell's
  locals `_v10_out`, `_v9_out`, `_cp_out`, `_v11_out`, `_ice_out`, `_gl_out`, exported by one added line in that
  cell's `finally:` block. Nothing is recomputed; RDKit only for formula and the tautomer-canonical InChIKey-14.
- **Gate (arm a, the only one written):** list has neither ICE nor GL scores for any candidate; `library_max < 0.825`
  (guard off in the commit dry run); leader not a placeholder; at least one same-formula candidate in ranks 2-25; all
  four scorers have a finite score for the leader.
- **Challenger:** same formula, different metric key, raw score above the leader's in all four scorers. Its margin is
  `min_k (z_k(c) - z_k(leader))`, z over the list (ddof 0). Best challenger per list; lists sorted by that margin;
  the top `C2_CAP = 15` fire.
- **Write:** `[challenger, leader] + rest`; every other list byte-identical; multiset of each row asserted equal. Any
  error, missing state, no fire, or session past 8.80 h leaves `submission.csv` untouched in the rerun (it raises in
  the commit). Arms b (ICE-covered lists, fused margin) and c (leader changed by the VT x analog agreement merge) are
  computed for the audit file only; `C2_ARM = 'a'`.
- **Reading:** it is a rank-1 unlock exactly where KEEP1 has no simulator behind it. e160 already reranks those lists
  2-25 with the same four scorers (weights 0.48 / 0.22 / 0.16 / 0.14), so the challenger is usually already at rank 2
  and the cell only decides the 1-2 order under unanimity. Worst case per wrong swap is 1.0 -> 0.5.
- **Evidence quality:** one account, one pair (0.527 -> 0.531), no verbatim control notebook on that account in public
  (the author states NB 16 = 0.527 there). The comments call it a "real attempt" after a probe version, so the cap
  and arm were likely chosen with board feedback from earlier probes: some of the +0.004 may be selection.
- **Port to our fork:** our fork is the same code, and `scripts/make_rrf.py` already repacks the e160 cell to dump the
  same six score dicts for W4. Either add the export line the same way and append cell 41 verbatim, or fork sanpier
  v1/v2 directly (identical to our fork + cell). Runs last: after NLC, W4, any insert. Cost: seconds, CPU.
- **Interaction with our arms:** W4-a (#11) reorders non-weak lists; if it moves ranks on ICE-blind lists, run the
  swap after it and expect fewer fires. VA is off. T1 anchor must not sit on a list the swap fires on.

### 3.2 Facts that bear on our pending arms

- **Rank-2/3 inserts:** exp481 (dn weak rank 3) 0.526 = base; exp483 (dn weak rank 2) 0.524 = -0.002. Same sign and
  size as our #8 to #10. Closed in public too.
- **Rank-1 unlock:** the only public gain is the narrow one (ICE-blind, unanimous, capped). The broad unlock
  (youdian1s, exp488, exp478) is still unscored after 7 h.
- **Weak-group fusion by the six scorers (banany338 v24-v26):** unscored or not above 0.527 after 8 h. No support yet
  for putting the weak group in W4 / WTR scope.
- **Analog NB:** 16 = 12 = 0.527 on two more accounts. Saturated.
- **NLC on e160:** nobody has published it; our run is the first measurement.

### 3.3 Forum since 12-06 (read only)

- Host (Marie Killian, 12-07 02:48 and 03:00, topics 764288 and 762314): no individual approval of shared datasets or
  weights; the NIST prohibition extends to intermediate feature tables, candidate tables and checkpoints; original
  training or generation code and permissible data are required for every artifact, self-made or public; rebuilding
  third-party artifacts yourself is allowed; "reasonable delta" stands; any submission may be reviewed, prize or not.
- A participant (765292, 12-07 03:37) says the organisers set a data-disclosure deadline of 12-07 23:59 UTC and
  later changed it. No host post in the forum confirms this; several teams keep posting "pre-deadline" addenda.
- 765703 (13:20): running public notebooks on the 250 np-examples gives MRR 0.887 vs 0.514 on the board, because the
  examples sit in the external libraries and priors. Known to us (masking rule C3h); no new data.
- 765533, 765419: opinion posts (class 1 over-trust; shake-up expected). No leak, no data note, no new idea.

## 4. Board and medal lines (14:07 UTC)

| | 08:10 | 14:07 |
|---|---|---|
| teams (above 0) | 7,034 (6,885) | 7,049 (6,899) |
| gold, rank 24 | 0.541 | 0.541 (ranks 24-25) |
| silver, rank 351 / 352 | 0.526 | **0.527** (inside the 148-488 tie) |
| bronze, rank 702 / 704 | 0.524 | **0.526** (0.526 is ranks 489-788) |
| teams at 0.527 | 163 | 341 |

Top 30: 0.575, 0.575, 0.561, 0.559, 0.556, 0.554, 0.553, 0.553, 0.552, 0.552, 0.550, 0.550, 0.548, 0.547, 0.546,
0.546, 0.545, 0.545, 0.545, 0.543, 0.543, 0.542, 0.542, 0.541, 0.541, 0.540, 0.540, 0.539, 0.538, 0.538.
Ties: 0.531 = ranks 75-82 (8 teams, none new since 08:10), 0.530 = 83-99, 0.529 = 100-119, 0.528 = 120-147.
We (Rahul Rajkumar) are rank 372 at 0.527. The tie is ordered by the time of the best submission, so we cannot move
inside it. If the sanpier copies score 0.531, expect the silver line at 0.527 to hold for a day and then move toward
0.531 as the 0.527 tie migrates; a team staying at 0.527 would then fall toward the bronze line.

## 5. Recommendation, ranked by expected gain on the 0.527 base

| # | change | expected gain | confidence | cost | verdict |
|---|---|---|---|---|---|
| 1 | Append the sanpier neural rank-1 swap cell (plus the one export line) to the 0.527 fork | +0.004 (0 to +0.004) | 70 % for 0.531 now; re-rate at 17:00 UTC from the copies | CPU cell, no data, 1 slot | **Take the first slot of 12-08.** Under the +0.010 pivot line, but it is the new fork level and we are below silver without it |
| 2 | NLC cell under it (run before the swap) | +0.002 (0 to +0.003), additive | as in 1207B | 1 slot | Only if NLC alone reads >= 0.529 |
| 3 | Broad rank-1 unlock, weak-group fusion, NB 16, dn inserts | 0 or negative | - | - | No |

## 6. Files

`<scratchpad>` = `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad`.
Downloads: `<scratchpad>/frontier_1207c/{nb,flat,api,board,forum}`; the swap cell as text:
`<scratchpad>/frontier_1207c/sanpier_cell41.txt`; scripts: `<scratchpad>/fc_scripts/`.
Copied to `data/external/kaggle_notebooks/`: sanpier 0-531, mizeroluckygall six-model swap, kchuang (both), zakebb
(both), coder057 exp484 / exp488, shalukumari456 exp486, adityaraj0612 exp485, hanzalatafzeel23 exp478.

## 7. Re-read 2026-12-07 17:05 to 17:15 UTC (static, read-only)

### 7.1 Copies of the sanpier swap notebook

- **Code tab: no copy has a page score yet.** Byte-identical copies (code hash `18896987...`), all unscored:
  zhenruiweng s531, easonyanyan v75-san531, listenj fork531, haomingyang0629 0531-verbatim, amanatar
  0531-public-match, guiwuer kz550-s531, xhqm666 swap-fork, abhirupdas10 lb-0-531-score-notebook, omsingh59 lb-0-531,
  mizeroluckygall six-model swap (comments only), plus new versions inside ozertuu, banany338 0-522-explained and
  dennis6886 spectral-neighbour-reranking (their pages show 0.527 from older versions).
- **Board: the 0.531 is reproduced.** 0.531 went from 8 teams to 20. The 12 new ones all have a last submission
  between 09:16 and 09:38 UTC, right after publication at 09:13; one is mizeroluckygall (rank 91, 09:36), a known
  verbatim copier. Twelve accounts on exactly 0.531 means the score is deterministic to 0.001.
  No team with a later submission shows 0.531 yet (pipeline reruns take about 7 h; the board lists nothing from the
  fork lineage submitted after about 09:45). 14 teams in the same window stay at 0.527; what they submitted is unknown.
- **No copy changes the swap parameters.** `C2_LIB_GUARD = 0.825`, 4-of-4 agreement, `C2_CAP = 15`, `C2_ARM = 'a'`
  are identical in every notebook that carries the cell. Variants that keep the cell unchanged and add something:
  kchuang e367 (NB 16), adityaraj0612 exp491 (DreaMS RRF after the swap, below). All unscored.

### 7.2 Anything above 0.531, and the three topics asked

- **Nothing public is above 0.531.** Page scores: 0.531 x1, 0.527 x15 (new at 0.527: swx7ppj six-scorer copy,
  shalukumari456 exp475 = e160 + AS355 + no KEEP1 + FCLC, dennis6886 spectral-neighbour-reranking v3 = NB 13).
- **DreaMS:** `adityaraj0612/casmi26-exp491-v531-dreams-stack` (14:44, unscored) = sanpier + a final cell that
  re-sorts all 25 by `1/(8 + rank) + 0.6/(5 + DreaMS cosine rank)` and lets DreaMS precursor-window structures enter
  (weights from `n10705013/casmi26-align-weights-1011`). No rank-1 lock, no library guard visible in the cell. The
  same DreaMS alignment on the 0.522 code scored 0.505 and 0.458 (guiwuer). No DreaMS-GINE notebook or dataset.
- **Fine-tuned GLACIER / ICEBERG:** `hukumjailer/casmi26-iceberg-posneg-fold0` (13:00) is a training notebook for an
  all-polarity ICEBERG intensity model (fold 0, same split as his GLACIER-PosNeg). No inference notebook uses it; no
  board score. Nothing new for GLACIER.
- **TIMSTOF_SCALE:** every pulled notebook still has `TIMSTOF_SCALE = 1.0 - (-1.5) * 1e-6`. Nobody has touched the
  sign. Only side note: `mohammedhasanabdulla/casmi26-log-what-moved-the-lb...` reports "mass calibration" at -0.016
  on the old 0.509 code (different code, unspecified change).

### 7.3 Board (17:07 UTC, 7,056 teams)

Ranks 1-10: 0.575, 0.575, 0.561, 0.559, 0.556, 0.554, 0.553, 0.553, 0.552, 0.552 (rank 11 is now 0.552 too).
Gold rank 24 = **0.541** (ranks 24-25). Silver rank 352 = **0.527**. Bronze rank 705 = **0.526**.
0.531 = ranks 76-95; 0.528 = 133-164; 0.527 = ranks 165-579 (415 teams). We are rank 381, 29 places under silver.
About 100 teams are now above 0.527 that were not this morning's fork level; expect the 0.527 tie to drain into
0.531 over the next 12 h, and the silver line to follow once more than about 255 teams hold 0.531.

### 7.4 Re-rating of the 12-08 plan

- **Slot 1, casmi26-0527-swap: keep first. Expected 0.531, now about 85 %** (was 70 %). It is no longer a gain but
  the entry ticket: without it we drop toward bronze.
- **Slot 2, nlc-swap: keep.** No public counter-evidence; still the only other cell with a same-account control
  (+0.003 on omer). Lists are disjoint from the swap's.
- **Slots 3 and 4: public evidence argues for swap-fix before the full stack, or for dropping the VA part.** Every
  public structure insert scored at or under its base (dn weak rank 3 0.000, weak rank 2 -0.002, dn on all lists
  pending), and our own #8 to #10 agree. Nothing public tests the mass-sync sign, for or against. If slot 3 stays, it
  cannot be attributed (three changes at once); NLC + swap already isolates the NLC part.
- **Slot 5, DreaMS-only RRF: public evidence is against the free (W 0.5) form.** List-wide RRF lost 0.004 for us
  (#11 = 0.523), DreaMS fusion lost 0.017 to 0.064 in public, and the public swap gain exists only because it is
  narrow (15 lists, unanimity). If DreaMS goes to the board, send the margin-locked form with rank 1 locked outside
  the lock margin and library-matched lists skipped. exp491 is a free preview of an unlocked DreaMS RRF on the 0.531
  code: its page score is due about 22:00 UTC; read it before fixing slot 5. If it reads under 0.531, the fallback
  for slot 5 is a second seed of the best of slots 1-2 as a final candidate, not a new arm.
