# Public frontier refresh 2026-12-08 E: everything since 12-08 00:36 UTC

Snapshot taken 2026-12-08 09:26 to 09:50 UTC. Read-only. Nothing was submitted, pushed, forked or run on Kaggle.
No third-party code was executed (packed cells decoded statically, as in docs/PUBLIC_FRONTIER_1208D.md).
Same calls and helpers as 1208D section 1 (`scripts/kaggle_common.py`; one `ListKernels` pass of three sorts, 11
pulls, board CSV, forum topic list of all 271 topics). No 429 seen. Kernels of the other project were dropped
before anything was written.

## 0. Answer first

- **The Code tab is frozen.** No notebook was created after 12-07 23:51 UTC and only four were rerun on 12-08. There
  is no new mechanism and no new public notebook that claims more than 0.531. All news is page scores arriving for
  the arms 1208D listed as unscored.
- **One public notebook is above 0.531: zhenruiweng/casmi26-s531ft = 0.532** (+0.001; author's team rank 144,
  0.532). It is the sanpier 0.531 code with a timsTOF fine-tuned GLACIER checkpoint dropped into the e160 cell
  (section 2.1). The checkpoint comes from a source the API does not name, so their weights are not usable by us;
  the mechanism is our own GL-ALL drop-in (killed as flat on NP in the bank).
- **Every other read is zero or strongly negative:**
  - swap cap 20 = **0.531**, cap 30 = **0.531** (cap 15 = 0.531): swaps 16 to 30 are net zero on public;
  - analog neighbours 16 on the 0.531 code = **0.531** (zero, third confirmation);
  - **E1 multispectrum adjudication = 0.456** on its 0.527 base (-0.071): dead;
  - DreaMS free form on the 0.531 code, by weight: W 0.6 = 0.473, W 0.6 + a1b2 = 0.459, W 0.7 + de novo = 0.436,
    W 0.8 + fragment rescore = 0.422. Monotone in the DreaMS weight. Our margin-locked DreaMS-GINE read (0.509,
    -0.022) sits on the same curve: the family is wrong on the public set at every dose seen so far.
- **Still unscored:** swap arms a + b with the public 4-of-4 gate (banany338 0-522-explained v26), cap 8 (listenj),
  and a new one-line arm: swap library guard 0.825 -> 0.70 (banany338 0-531-explained v2, run 09:13 today).
- **Medal lines (board CSV 09:26 UTC, 7,113 teams, 6,963 above 0):** gold rank 24 = **0.545** (+0.003), silver
  rank 355 = **0.531**, bronze rank 711 = **0.531** (was 0.527). The 0.531 tie is now ranks 145 to 824, **680
  teams** (338 at 00:36), so both the silver and the bronze line fall inside it.
  - **We are rank 699 at 0.531: inside public bronze by 12 places.** Public silver needs 0.532 (ranks 116 to 144).
  - 824 teams at 0.531 or more (428), 144 at 0.532 or more (90), **91 at 0.535 or more** (64), **32 at 0.541 or
    more** (26).
- **Forum: nothing new from any team at 0.535 or more since 12-08 00:00.** Two new disclosure posts, both from
  teams below 0.531. No post on DreaMS or outside-embedding votes, none on NP vs drug test composition.
- **Score grain, useful for reading all of the above:** the swap cell says about 400 test molecules, about one
  third public. One molecule moving from rank 2 to rank 1 is then about +0.004, rank 3 to rank 2 about +0.001. So
  0.531 -> 0.535 is one more correct leader, and s531ft's +0.001 is one molecule moving one place below rank 1.

## 1. Board (CSV 09:26 UTC against 00:36 UTC)

| | 12-08 00:36 | 12-08 09:26 |
|---|---|---|
| teams (above 0) | 7,086 (6,935) | 7,113 (6,963) |
| gold, rank 24 | 0.542 | **0.545** (ranks 22-24) |
| silver, rank 354 / 355 | 0.531 | **0.531** |
| bronze, rank 708 / 711 | 0.527 | **0.531** |
| 0.531 tie | ranks 91-428 (338) | **ranks 145-824 (680)** |
| teams at 0.532 or more | 90 | 144 |
| teams at 0.535 or more | 64 | 91 |
| teams at 0.541 or more | 26 | 32 |
| our rank | 625 (0.527) | **699 (0.531)** |

Top 30: 0.578, 0.575, 0.563, 0.562, 0.561, 0.559, 0.556, 0.556, 0.554, 0.553, 0.552, 0.552, 0.550, 0.548, 0.548,
0.547, 0.546, 0.546, 0.546, 0.546, 0.546, 0.545, 0.545, 0.545, 0.543, 0.543, 0.542, 0.541, 0.541, 0.541.

Ties: 0.541 = ranks 28-32, 0.540 = 33-37, 0.539 = 38-41, 0.538 = 42-46, 0.537 = 47-59, 0.536 = 60-70,
0.535 = 71-91 (21), 0.534 = 92-105, 0.533 = 106-115, 0.532 = 116-144 (29), 0.531 = 145-824, 0.530 = 825-845,
0.529 = 846-866, 0.528 = 867-890, 0.527 = 891-1120 (230).

- **Top 10 movement:** one change. "trust CV !!" 0.550 -> **0.562** (rank 12 -> 4). Ranks 1 to 3 and 5 to 10 keep
  their scores (0.578, 0.575, 0.563, 0.561, 0.559, 0.556, 0.556, 0.554, 0.553).
- **Ranks 11 to 40:** AndreyKvachov 0.543 -> 0.548, StupidXie 0.542 -> 0.548, Oleksandr Parfionov 0.543 -> 0.546,
  r2srini 0.544 -> 0.546, DragonDu 0.540 -> 0.545, MedHeadz 0.536 -> 0.543, grinders 0.535 -> 0.542, Nyassy
  0.500 -> 0.541, RR & MM 0.527 -> 0.541, Curse_of_Dimensionality 0.534 -> 0.541, Dergousov Maksim 0.531 -> 0.539.
  Gold is now +0.014 over the swap level.
- **The swap wave:** 353 more teams arrived at exactly 0.531 (130 from 0.527, 69 from 0.526, 37 from 0.524).
- **Teams that left 0.531 upward (11):** to 0.532 x2, 0.534 x2, 0.535 x4, 0.536, 0.537, 0.539. From 0.527: 0.532
  x7. So the common small steps are +0.001 (one place below rank 1) and +0.004 (one more correct leader). No public
  notebook explains the +0.004 step; none of these teams posted a recipe.
- **More reads are coming.** 154 of the 0.531 teams and 55 of the teams above it made their last submission in the
  hour after the 00:00 UTC reset, and the queue takes 7 h or more. Expect lines to move again by 14:00 UTC.
- The CSV date is the team's last submission, not its best one, so the order inside a tie cannot be rebuilt from
  it. We are 125 places above the bottom of the tie; teams that pass 0.531 push us toward the bronze line (12
  places of margin now).

## 2. Code tab: reads that arrived since 00:36

455 notebooks listed (466 at 00:36; 15 old 0.512-family notebooks were removed). Page score histogram: 0.532 x1,
0.531 x21, 0.527 x22, 0.526 x15.

| ref | run UTC | page score | base | exact delta | bears on |
|---|---|---|---|---|---|
| **zhenruiweng/casmi26-s531ft** (v1) | 12-07 22:05 | **0.532** | sanpier 0.531 | section 2.1 | GLACIER-ft drop-in = +0.001 |
| xinghe0124/casmi26-v162-san531-cap30 | 12-07 16:32 | **0.531** | sanpier | `C2_CAP` 15 -> 30 | arm a dose: flat |
| banany338/casmi26-0-531-explained-small-experiments v1 | 12-07 20:38 | **0.531** (stated in its version table) | sanpier | `C2_CAP` 15 -> 20 | arm a dose: flat |
| kchuang/casmi26-e367-nb16-on-531 | 12-07 12:22 | **0.531** | sanpier | `ac.TOP_NEIGHBOURS = 16` | NB 16 = 0.000 again |
| guiwuer kz550-s531, xhqm666, xinghe0124 v164, masumhuq, wangmingye0829 v125 | 12-07 | 0.531 x5 | sanpier, code hash identical | none | copies |
| coder057 exp480, hanzalatafzeel23 exp487 | 12-07 19:57 | 0.527 x2 | kozykappa / e160 | AS355, a1b2 + de novo rank 3 mixes | 0.000 |
| **swx7ppj/casmi26-e1-multispectrum-adjudication-541** | 12-07 22:55 | **0.456** | kozykappa 0.527 | rank 1-2 swap by condition-group vote of one scorer, no guard, no cap (1208D 3.1) | **-0.071** |
| shalukumari456 exp492 (a1b2 + DreaMS W 0.6) | 12-07 21:52 | **0.459** | sanpier + exp491 cell | - | DreaMS free form |
| hanzalatafzeel23 exp497 (W 0.7, top 35, de novo) | 12-07 20:46 | **0.436** | exp491 + fragment rescore | - | DreaMS free form |
| coder057 exp498 (W 0.8, top 40, fragment rescore) | 12-07 20:46 | **0.422** | exp491 + fragment rescore | - | DreaMS free form |
| guiwuer/casmi26-kz550apex-sov | 12-08 00:37 | 0.496 | guiwuer older lineage (no jnliang scorers) | - | none |
| guiwuer/casmi26-kz535-nlrrf | 12-08 00:37 | 0.453 | same lineage, neutral-loss RRF | - | same read as swx7ppj nl-rrf |
| **banany338/casmi26-0-531-explained-small-experiments v2** | 12-08 09:13 | pending | sanpier, cap 15 | `C2_LIB_GUARD` 0.825 -> **0.70**: the swap also skips lists with a library match of 0.70 to 0.825 | swap guard |
| banany338/casmi26-0-522-explained v26 | 12-07 21:34 | pending (page 0.531 is v24) | sanpier | `C2_REAL_ARMS = ('a', 'b')`, cap 15 each, 4-of-4 gate | our #14 (read 0.531 with the 6-of-6 gate) |
| listenj s2cap8, s2cap30 | 12-07 | unscored | sanpier | cap 8, 30 | - |
| gaozheng123/casmi26-531-full | 12-07 21:29 | unscored | sanpier | forces `KAGGLE_IS_COMPETITION_RERUN=1` so the commit run is a full run | none (a debugging aid) |
| gaozheng123/casmi26-531-mqs10 | 12-07 23:38 | unscored | sanpier | same, plus analog `MAX_QUERY_SPECTRA` 6 -> 10 (analog_core payload and hash changed for that line) | analog knob |
| abhirupdas10/lb-0-531-score-notebook v4 | 12-08 04:21 | unscored | sanpier, code hash identical | none | copy |
| exp493, exp495, exp496, exp499, exp500, rahulkrttty plus-dreams | 12-07 | unscored | DreaMS free form with knobs | - | expect 0.42 to 0.47 |

### 2.1 s531ft (static read; code identical to the 00:36 pull)

- **Change:** one block in the e160 cell. It searches `/kaggle/input` for `glacier_timstof.pt` and, if found, passes
  `--ckpt <path>` to both GLACIER calls; otherwise it prints "NOT FOUND (using stock GLACIER)" and runs stock. No
  other line differs from sanpier (15,017 against 15,006 code lines). The swap cell is untouched.
- **Where it acts:** GLACIER scores of same-formula candidates in ranks 2 to 25 (e160 weights, rank 1 locked), and
  through them arm b's audit. Arm a (ICE-blind lists) never sees GLACIER, so the 15 real swaps are the same.
- **Compliance:** 23 datasets and `popwenman/casmi26-scorer-train-v80` as in sanpier, plus **one kernel source with
  an empty name** (private or unlisted). The checkpoint therefore has no visible training code: **third-party
  weights we cannot use.** No `pc_src_mask` use and no NIST-derived input was added by this notebook. Whether the
  page 0.532 really ran with the checkpoint (and not the fallback) cannot be verified from outside; the +0.001 says
  something changed.
- **Size of the evidence:** +0.001, one account, one read. That is one molecule moving one place below rank 1.
  Consistent with our bank (GL-ALL flat on NP, drug +0.024 with se 0.021): small, not negative.

### 2.2 What the reads say about our stack

- **Arm a cap:** 15, 20 and 30 all read 0.531. No public case for raising the cap; none against 15 either. Keep 15.
  The private effect of swaps 16 to 30 is unknown, and the public gain of the whole arm is one molecule.
- **Swap-b:** our 6-of-6 read is 0.531; the public 4-of-4 read is still pending. Nothing to change.
- **DreaMS:** five public reads between 0.422 and 0.473 plus ours at 0.509. Loss grows with the DreaMS weight and
  with open rank 1. The kill stands; do not spend a slot on a lower dose.
- **Broad rank-1 unlocks:** a1b2 = 0.000 (twice), E1 = -0.071. Only the narrow, capped, library-guarded swap holds.
- **GLACIER-ft:** the drop-in is not negative on public (+0.001). This is the only public read on a fine-tuned
  forward model; it does not test the outside-vote form (primary 4).
- **Analog knobs (NB 16, MQS 10), inserts, FCLC, AS355:** closed.

## 3. Forum since 12-08 00:00 (read only)

- **New topics (2):** 765915 TsingyuL (rank 907, 0.527) and 765910 vumaniacom (rank 1675, 0.522). Both are
  disclosure lists. vumaniacom trains its own scorers on `train.parquet` plus predicted spectra fetched from the
  public ICEBERG PubChem atlas, and says the hosts allowed the atlas in topic 745134. The atlas model is
  NIST-trained, so under our own rules it stays out.
- **New comments:** 765292 (07:44), 765419 (08:05) and 746302 (05:45) each show one more comment in the topic list
  than the API returns (hidden or removed). 765431 gained an addendum by a team at rank 4941 (tblite descriptors).
- **Teams at 0.535 or more:** no post and no comment since 12-07 17:49. Checked by mapping the author and last
  commenter of all 271 topics to the board.
- **One weak hint:** HongTaeYang (0.531 -> 0.535 overnight, rank 84) posted disclosure 765782 at 12-07 17:19,
  before the jump. Beyond the sanpier inputs it lists `arsen123/casmi26-fraghub-novel-refs`,
  `aryanawasthiteykik/casmi26-gnps-community-cc0`, `sergiomalv/casmi-open-msms-spectra`,
  `yehudaitkin/casmi-zenodo-top128-novel-spectra` (extra reference spectra) and the two `n10705013/casmi26-align-*`
  DreaMS datasets, as things the team "uses or may use". No statement of what scored. No public notebook at 0.50 or
  more mounts the four reference-spectra sets, so there is no read for them.
- Nothing about DreaMS or other outside-embedding votes hurting, and nothing about NP vs drug share of the test set.

## 4. Candidate levers

| # | lever | public evidence | mechanism | composes with swap + fix + swap-b | compliance | build cost |
|---|---|---|---|---|---|---|
| 1 | **GLACIER-ft drop-in in the e160 cell** | s531ft v1 = 0.532 (+0.001), one account, author rank 144 | fine-tuned GLACIER checkpoint replaces stock GLACIER for same-formula ranks 2-25 | Yes. Acts before the swap; arm a unchanged; shifts arm b's 6-of-6 gate slightly (re-audit the fired lists); the fix bundle is independent | their checkpoint: **no** (source hidden, no training code). Our own GL-ALL checkpoint with our training code: yes | low: the arm exists (`make_glft.py`); one build + one GPU run of about base length; no new training |
| 2 | Swap library guard 0.70 | banany338 0-531-explained v2, pending; author rank 193 | swap skips lists with a library match of 0.70 to 0.825 | Yes, one constant in the swap cell (arms a and b) | clean | trivial (one line); wait for the read |
| 3 | Arm a cap 20 / 30 | 0.531 and 0.531 (xinghe0124, banany338) | more ICE-blind swaps | Yes | clean | trivial; **no gain shown** |
| 4 | Arms a + b, 4-of-4 gate | banany338 v26, pending | swap on ICE-covered lists | already in our stack with a stricter gate (0.531) | clean | none |
| 5 | Extra reference spectra (FragHub novel refs, Zenodo top-128, open MS/MS, GNPS community CC0) | none: listed by one 0.535 team as "may use" | more class-1 library hits | Yes (library stage, upstream of everything) | **unverified**: each set needs a NIST-origin check row by row; FragHub merges MoNA, which carries NIST-derived records | medium: audit 4 datasets, rebuild the extlib, one run. Our W7 audit found public libraries nearly exhausted (0 to 2 expected rank-1 hits) |
| 6 | E1 condition-group vote | 0.456 (-0.071) | broad rank 1-2 swap by one scorer | - | clean | **killed** |
| 7 | DreaMS at any dose, free or locked | 0.422 to 0.473 public, 0.509 ours | outside-embedding vote | - | clean | **killed** |
| 8 | NB 16, MQS 10, inserts, a1b2, FCLC, AS355 | 0.531 / 0.527 = 0.000 | knobs | - | clean | closed |

## 5. Recommendation

1. **GLACIER-ft drop-in as a rider on the swap + fix + swap-b stack** is the only public lever with a read above
   0.531. Expected public gain +0.001 (0.000 to +0.004); it would move us from the 0.531 tie (rank 699) to the
   0.532 tie (about rank 145) if it reproduces. Use our own checkpoint only. It is also the cheapest board test of
   the fine-tuned forward model before primary 4.
2. **Collect three pending public reads at about 15:00 UTC with one `ListKernels` pass:** library guard 0.70,
   arms a + b (4-of-4), cap 8. Take guard 0.70 into the finals only if it reads 0.532 or more.
3. **Do not spend slots on cap changes, DreaMS at any dose, E1 or analog knobs.** The public step that matters is
   +0.004 = one more correct leader; no public code shows how the 0.535 teams got it. Our remaining own levers
   (docs/PORTFOLIO.md) are the only route above 0.532.

## 6. Files

`<scratchpad>` = `/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad`.
Downloads: `<scratchpad>/w15/{api,board,forum,nb,flat}`; scripts: `<scratchpad>/w15/scripts/`.
Nothing was copied into the repo besides this file.
