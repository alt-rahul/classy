# G6: coverage map, where the truth leaves the fork's candidate funnel (2026-12-08)

Agent G6 (gold-hunt wave). Question from main: how often is the truth not in our final top 25, or not in the
candidate pool at all, on test-like molecules, and can a candidate source we have not exhausted raise coverage enough
to matter?

## 0. Verdict

**No coverage hole of 2% or more of test molecules is fixable by a candidate source. Pivot rule applied: map
reported, no arm built, no GPU, no submission.**

**G3 item B (full-bit FPNet scoring of the whole PubChem tier instead of the ECFP4 pre-shortlist): KILLED (section 7).**
Two private CPU kernels replayed the PubChem channel on bank v1, and the replay matches the bank run on 352 / 352
in-channel truths.
- Only 11 of the 69 in-PubChem truths that miss our top 25 (16%) are lost at the pre-shortlist. That is under the
  quarter bar.
- Scoring every window row with all bits brings 2 of those 11 into the channel's 25, at ranks 11 and 25, and none
  into the top 5.
- Over all 381 in-PubChem truths the whole-window variant is worth about +0.005 MRR on bank v1. 27 of its 29 rank
  changes are truths that were already in the shortlist. They move because z-normalising over the whole window
  rescales the popularity weight. On the NP-heavy test this projects to about +0.0003 to +0.0008.
- The cost would be +0.5 to +1.2 h of rerun time.
- The VT tier is already scored with all bits on every row.

- Every truth that is in a database reaches the fork's database window: 387 / 387 on bank v1 and 250 / 250
  np-examples (all masses, including the 28 above 600 Da). Mass error, adduct handling, the PubChem tier's mass range,
  InChIKey14 / tautomer / salt matching and negative mode each lose 0 of 622 measured truths.
- What the funnel loses after the window is a ranking loss, not a sourcing loss. On bank v1 (out-of-train timsTOF,
  the only honest view of the PubChem route):
  - 7.3% of molecules: truth in the window but beyond the PubChem channel's 25 (deep fingerprint + popularity loss);
  - 2.5%: truth at PubChem channel ranks 6-25, which the gated merge never interleaves;
  - 5.8%: truth in the PubChem top 5, but a false library match >= 0.9 shields the list from PubChem.
  Projected onto the NP-heavy test (most NP class-2 truths enter through the COCONUT pool, not PubChem), each of these
  is 0.1 to 1.1% of test molecules.
- The large miss on the board (about 53 of 125 public answers absent, about 51 of them in the weak group) is class 3.
  The weak group holds almost no near-misses (ranks 2-25 worth about 0.001, ishankarnick's reversal probe), while a
  database-reachable population behaves like bank v1's weak group: 26% of its truths at ranks 2-25 for 57% at
  rank 1. Class 3 at 39% or more of the test leaves at most about 5 public molecules (4%) that are reachable and
  absent. Most of those are ranking losses inside windows we already score.
- The truths are in our windows. Only a better ranker over those windows can recover them: DreaMS was measured at
  0.3-0.8%, ISDB at under 1.1%, both KILLED. Adding sources, slots or depth only lengthens a tail that the board says
  is empty.

## 1. Data and method

All local, data only. No third-party code was run locally. Script: `scripts/g6_coverage.py run` (about 4 min). Test:
`tests/test_g6_coverage.py`. Section 7 adds two private Kaggle CPU kernels of ours, in which the fork's casmi code runs.

| input | what it gives |
|---|---|
| `dist/kaggle/output/casmi26-0527-bank-v1_vcurrent` (400 out-of-train Enveda-180 timsTOF molecules, src-on) | final lists, every stage snapshot, frozen evidence (top 25 with channel ranks) |
| `dist/kaggle/output/casmi26-0527-bank-np_v1` (222 np-examples of 250, mass <= 600 Da, src0, truths masked from train / ExtLib A, B / ext-ref) | the same |
| `<run>/w13extra/` (**new today**: one `make_dreams_rescue.py fetch-extra` listing per bank kernel, our own kernels, no polling) | the pre-cut channel lists: `pc_lists.json` (PubChem channel, 25 per molecule), `e004_candidate_inputs.json` (prefusion, Engine 1 top 60 `base_tail`, engine 2, fusion overflow), `eng_lists.json`, `vt_lists.json`, `outsider_ours.parquet` |
| `dist/kaggle/output/w13-dreams-window-both_v1` (W13's CPU window kernel, complete 12-08 00:42, never analysed for coverage) | every row of the fork's structure databases within 10 ppm (pool = train + COCONUT; PubChem tier 105.9 M + delta + growth) or 15 ppm (LOTUS / NPAtlas table) of T and of Tc = T (1 - 1.5e-6), with source bits; 650 molecules (bank v1 400 + all 250 np-examples) |
| bank truths | `data/processed/bank`, `data/processed/bank_np/run222` |

Funnel categories (first match; `g6_coverage.category`):
- `A_noDB`: not in PubChem or an NP database;
- `in25`: in the final top 25;
- `D_pc1-5`: in the PubChem channel's top 5 but lost (`D_shield`: of those, `library_max >= 0.9`);
- `C_pc6-25`: only at PubChem channel ranks 6-25;
- `E_cut_late`: in some other pre-cut list;
- `B_window_only`: in the database window but in no channel list.

How the fork sources candidates (decoded statically from the frozen 0.465 notebook cells 26, 34, 36-39 and 43, plus
the v4n engine source shipped in the fork output, `v43_v4code/casmi/engine.py`):
- **Target.** The median over the molecule's spectra of `chem.neutral_mass(precursor_mz, adduct)`. The table covers
  all ten test adducts plus dimers; unknown adducts give NaN and are dropped.
- **Engine 1 (pool route).** Every pool structure (train + COCONUT, 710,701) within 10 ppm of the target, falling
  back to 30 ppm if the window is empty. A 4-booster LightGBM ranks them and keeps the top 60, which are then
  re-ranked by popularity.
- **PubChem channel (non-pool structures only).** The +-10 ppm PubChem window (median 14,367 rows on bank v1, 7,908 on
  np).
  - Pass 1: partial ECFP f.z, top 5,000, plus the top 200 by popularity.
  - Pass 2: full f.z, S = z(f.z) + 0.15 pop, where pop = ln SID + ln PMID + 1.0 NP member + 0.5 ln LOTUS + 0.5
    synonyms (frozen cell 26; final 2 drops the source-group term). The z-score is taken over the pass-2 set.
    Section 7 replays this channel exactly.
  - Lists 25.
- **Gated merge (cell 43).** Only the channel's top 5 are interleaved into the main list (slots 4/8/12/16/20, or
  2/4/6/8/10). The channel's rank 1 leads the list when S > 6 and pop >= 5. Lists with `library_max >= 0.9` are left
  untouched, so PubChem never enters them. Ranks 6-25 go to the outsider pool, which is neural-scored for the tail
  fills.

## 2. The funnel

| level | bank v1 (n 400) | bank np (n 222) |
|---|---|---|
| in PubChem or an NP database | 387 (96.8%) | 222 (100%) |
| truth mass within 10 ppm of T or Tc | 400 (100%) | 222 (100%) |
| truth row in the fork's DB window | 387 (96.8%) | 222 (100%) |
| ... via the PubChem tier / delta / growth | 387 | 217 (of the other 5, four are 133-149 Da, below the tier's floor of about 150 Da and the test's 157 Da minimum; one is not in PubChem; all 5 are in the pool) |
| ... via the pool (train + COCONUT) | 6 | 222 |
| in the PubChem channel's 25 | 352 (88.0%) | 0 (pool structures are excluded from the channel) |
| in the PubChem channel's top 5 | 317 (79.3%) | 0 |
| in Engine 1's top 60 | 14 | 222 (truth at Engine 1 rank 1.2 on average: leak, see below) |
| in any pre-cut list | 371 (92.8%) | 222 (100%) |
| in the final top 25 | 317 (79.3%) | 221 (99.5%) |
| rank 1 | 208 (52.0%) | 169 (76.1%) |
| final MRR@25 | 0.6048 | 0.8542 |

Lost truths by category (share of all molecules):

| stratum | n | A_noDB | B_window_only | C_pc6-25 | D_pc1-5 (shield) | E_cut_late | in25 |
|---|---|---|---|---|---|---|---|
| bank v1 all | 400 | 13 (3.3%) | 29 (7.3%) | 10 (2.5%) | 30 (23) (7.5%) | 1 | 317 |
| bank v1 npq (most NP-like quarter) | 100 | 7 | 6 | 3 | 8 (5) | 1 | 75 |
| bank v1 weak | 268 | 12 | 18 | 8 | 5 (0) | 1 | 224 |
| bank v1 nonweak | 79 | 1 | 7 | 2 | 1 (0) | 0 | 68 |
| bank v1 lib (library_max >= 0.825) | 53 | 0 | 4 | 0 | 24 (23) | 0 | 25 |
| bank v1 has a negative spectrum | 87 | 1 | 8 | 2 | 5 (4) | 0 | 71 |
| bank np all | 222 | 0 | 0 | 0 | 0 | 1 | 221 |

Details:
- **PubChem channel rank of the truth (bank v1).**
  - Distribution: 1: 205, 2: 67, 3: 31, 4: 9, 5: 5, then 35 spread over ranks 6-24.
  - Of the 35 truths at ranks 6-25, the outsider fills and the other channels already bring 25 into the final 25
    (6 of them at rank 1). C is the remaining 10.
  - Of the 205 truths at channel rank 1, 147 end at final rank 1.
- **Library shield (bank v1).**
  - 27 lists have `library_max >= 0.9`, and every one of these matches is false, because the truths are out of train
    (Enveda-180's close analogs measured on the same instrument).
  - The PubChem channel had the truth in its top 5 in 26 of them, at rank 1 in 15.
  - The final lists hold it in only 4 of the 27 (2 at rank 1). This is the largest routing loss on bank v1.
  - bank np: 6 of 222 lists are shielded (2.7%), all with masked truths. Those truths are pool structures, so
    PubChem would not supply them anyway, and the main list still holds them (final ranks 1, 1, 1, 1, 5, 15).
- **Deep PubChem loss (B).** All 29 windows are large (6,334 to 33,548 PubChem rows, median 12,036). Section 7
  measured where each truth is lost:
  - 18 are inside the 5,000 + 200 pass-1 set, with an S rank of 34 to 2,016;
  - 11 are cut at pass 1. Their full f.z over the whole window ranks them 11 to 12,303 (median 2,271), so only 2
    of them would reach the channel's 25, at ranks 11 and 25.

  B is a ranking loss, not truncation.
- **bank np caveat.** Every np-example truth is a train structure. The FPNet and the LightGBM ranker were fitted on
  it, so Engine 1 puts it at rank 1.2 on average. bank np measures retrieval honestly (window and pool membership) but
  not the pool route's ranking.

## 3. Hole by hole

Test projection: share of hidden-test molecules lost, using class 1 / 2 / 3 = 16 / 40 / 44%, and 249 of 250
np-examples in COCONUT (pool route) for the NP part of class 2.

| hole (brief item) | measured | projected test share lost | fixable in the rerun? |
|---|---|---|---|
| not in any database (class 3) | bank v1 3.3%; np 0% | 39-45% (host: absent from PubChem and COCONUT; board-consistent range, section 4) | no (generation: VA / T1 board h = 0, KILLED) |
| mass window (truth beyond 10 ppm of the target) | 0 / 622. abs ppm vs T: p99 4.5 (v1), 6.3 (np), max 8.7; vs Tc: max 5.3 / 7.2. Enveda NP train spectra: 2 of 1,184 beyond 10 ppm; 0 of 250 molecules have a median beyond 10 ppm | < 0.2% | nothing to fix (the dual-sync 3 ppm gate sign is already fixed in final 2, W10 fix 1) |
| adduct coverage ([M+NH4]+, [M+Na]+, water losses) | the engine's `chem.neutral_mass` table covers all ten test adducts (plus dimers; unknown -> NaN, dropped from the median). 22 of 250 np-example molecules carry a water-loss spectrum; none has only water-loss spectra. ExtLib's missing two adducts are in final 2 (W10 fix 2) | ~0 | done |
| in-source fragments, dimers, isotopes | the host drops test spectra whose precursor is inconsistent with structure + adduct; no dimer adduct in the test list; Enveda labels clean (0 of 250 wrong) | ~0 | n/a |
| PubChem tier completeness | 387 / 387 in-PubChem bank v1 truths in the tier window; np 217 / 217 above 150 Da; the tier spans 150 to at least 1,108 Da (test 157-1,159) | ~0 | n/a |
| NP databases (COCONUT / LOTUS / NPAtlas) | already in: pool = train + COCONUT; LOTUS / NPAtlas table filled at 15 ppm; 250 / 250 np-examples in the window, 249 / 250 flagged COCONUT | ~0 | n/a |
| stereo / tautomer / salt / charge in the key match | 637 / 637 found by database InChIKey14; the same-formula metric-key rescan found nothing extra; the test has no [M]+ adduct (no permanently charged truths) | ~0 | n/a |
| negative-mode retrieval | same neutral-mass windows; bank v1 has-negative 82% in top 25 vs positive-only 79%; np 100% vs 99% | ~0 | n/a |
| PubChem depth / popularity ranking (B) | bank v1 7.3% of molecules (7.5% of in-PubChem truths); 11 of 29 cut at the ECFP4 pre-shortlist, 18 after it (section 7) | 0.4-1.1% (PubChem-only class 2) | not by sourcing: needs a whole-window re-ranker (DreaMS 0.3-0.8%, ISDB < 1.1%, KILLED); lowering the popularity weight loses the +0.055 the prior earns on the board; full-bit whole-window scoring brings 2 of 400 into the channel's 25 at ranks 11-25 (G3 item B, KILLED) |
| PubChem channel ranks 6-25 never interleaved (C) | bank v1 2.5% (10 of 35 such truths; 25 already recovered) | 0.1-0.4% | yes (more slots or tail fill), but the truths would land at ranks 15-25: about +0.0005 |
| library shield blocks PubChem (D) | bank v1 5.8% (23 of 27 shielded lists), an Enveda-180-sibling artefact; np 2.7% of lists shielded falsely, truths in the pool | 0.3-0.5% (false shield x PubChem-only class 2 x channel top 5) | a rank-2 PubChem hedge in shielded lists is possible, but it costs class-1 rank-2 truths; net about 0. This is the routing side of G7's false-library-hit pocket (G7 owns it) |
| pool route ranking (COCONUT class 2 beyond Engine 1's top 60 / fusion 40) | not measurable honestly (np truths leaked into the ranker); W9 NP-OTHER with our own lists: 7-19% of truth-in-DB lists miss the top 25 | a ranking loss, not a coverage loss | the same lever as B (scorers); outside this brief |

## 4. Board consistency (weak group)

From docs/FABLE_SCORING_1207.md and KAGGLE_INTEL 11.3 (ishankarnick's stratum probes, 0.500-era lineage):

- Weak group: about 69 public molecules.
  - Rank 1 about 16 (0.127 of the score).
  - Reversing every weak list cost 0.121. The residual, 0.006, is the 16 rank-1 truths moved to rank 25 (0.0051)
    plus at most about 1 truth anywhere in ranks 2-25.
  - Absent about 52.
- Non-weak: rank 1 about 44, rank 2 about 10, absent about 2 to 8 (depending on the group size).
- Bank v1 weak group, where retrieval is database-reachable: rank 1 57%, ranks 2-25 26%, absent 16%. Ranks 2-25
  carry 0.088 of its 0.662 MRR (13%). bank np weak: 97 of 98 in the top 25.
  - If the 52 weak absentees were database-reachable truths that our scorers rank badly, the weak group would show
    several truths at ranks 2-25: about 7 at bank v1's rate, against at most 1 on the board.
  - So the absentees are mostly not in our windows (class 3), and class 3 is concentrated in positive-only lists.
  - Class 3 >= 39% (49 of 125) and about 53 absent leave at most about 5 public molecules (4%) that are
    database-reachable and absent. Recovering all 5 at rank 1 would be +0.040; at a realistic rescue rate of 20-30%
    to mean rank 3-5, about +0.002 to +0.004.

## 5. What this means for the gold hunt

- The 0.014 gap to gold is 1.75 public molecules moved from absent to rank 1, or about 3.5 moved from rank 2 to
  rank 1.
- Candidate coverage of database-reachable truths is already 100% at the window level. The fork's routing losses
  (C, D) are each under 0.5% of the test, and they would land low in the list.
- The remaining levers are (a) rank-1 decisions on the non-weak rank-2 population (about 10 public molecules) and
  (b) class-3 generation in the positive-only weak group. Neither is a candidate-source problem.
- A sourcing arm built from this map would be a C / D routing cell. Its expected board effect is +0.000 to +0.001,
  below what one public read can resolve, so none was built (pivot rule).

## 6. Files and commands

- `scripts/g6_coverage.py` (new): `python scripts/g6_coverage.py run [--out data/processed/g6]`. It writes
  `g6_funnel_v1.parquet`, `g6_funnel_np.parquet` (one row per molecule: final rank, channel ranks, window source
  bits, ppm errors, category) and `g6_levels.json` (the tables above). `data/processed/g6/` is gitignored.
- `tests/test_g6_coverage.py` (new): the categorizer.
- Fetched once, read-only: `dist/kaggle/output/casmi26-0527-bank-v1_vcurrent/w13extra/` and
  `casmi26-0527-bank-np_v1/w13extra/` (9 files each, 15 MB and 8 MB).
- Logs: `logs/g6_run2.log`.
- G3 item B step 0 (section 7):
  - `scripts/g6_prefilter.py` (new): `notebook | push | status | fetch --shard a|b`, then `analyse`. The analysis
    writes `data/processed/g6/g6_prefilter_v1.parquet` (one row per molecule) and `g6_prefilter.json`.
  - `tests/test_g6_prefilter.py` (new): the classifier, the rank buckets, and a driver lint (no source-group
    column, src0 settings, slug outside the casmi* prefix).
  - Kernels: `g6-prefilter-a` v1 (70 molecules, 1,886 s) and `g6-prefilter-b` v1 (330 molecules, 6,723 s). Both
    are private CPU kernels, internet off, both COMPLETE. Their outputs are in `dist/kaggle/output/g6-prefilter-{a,b}/`.
  - Log: `logs/g6_prefilter_analyse.log`.

## 7. G3 item B, step 0: the ECFP4 pre-shortlist (added 12-08, 21:40 UTC)

Question (main, from docs/G3_TOPTEAMS.md section B). The leaders may score every PubChem-tier and VT row with
full-bit FPNet, instead of the fork's ECFP4 top 5,000.

Step 0: on bank v1, split the in-PubChem truths that miss our top 25 into those lost AT the pre-shortlist and those
lost after it. The item is KILLED if fewer than a quarter are lost at the pre-shortlist.

**Method.**
- Two private CPU kernels: no GPU, internet off, slugs outside casmi*.
- Our driver (`scripts/g6_prefilter.py`) replays the fork's PubChem channel (frozen cell 34) with the src0
  settings of final 2:
  - the FPNet A + B + fold-safe fold 0 logits (x1.5, spectra[:16]);
  - the tier + delta + growth window of +-10 ppm;
  - pass 1: the ECFP4 block of the selected bits, top 5,000, union the top 200 by popularity;
  - pass 2: S = z(f.z) + 0.15 pop;
  - metric score key, pool keys dropped, 25 listed.
- The fork's own casmi v3 code (fingerprints, score key, model bank) runs only inside the kernel.
- The kernel also computes the full selected-bit f.z of every parsable window row: 5.71 M rows on bank v1, against
  2.00 M in pass 2. It then replays the list with wider shortlists (10,000 and 20,000 rows), with the whole window,
  and with the whole window without popularity.
- Truth rows are found by the database InChIKey14 arrays.
- **Validation.** The replay holds 352 / 352 of the truths that the bank run's channel listed, 350 of them at the
  same rank, and lists no truth that the bank run missed.

**Scope.**
- bank-np cannot be measured: every np-example truth is a pool structure, and the channel drops pool keys by design.
- The VT tier needs no measurement: its runner already scores every row of its -3 to +4.6 ppm window with all
  selected bits (vt_core step 3, "no shortlist"). Only the PubChem tier has a pre-shortlist.

**Where the 69 in-PubChem misses of bank v1 are lost.** 70 bank v1 truths are in a database but not in our final 25.
One of them, E, is a pool structure.

| where | n | share of 69 |
|---|---|---|
| cut at pass 1 (outside the ECFP4 top 5,000 and the popularity top 200) | 11 | 15.9% |
| inside the pass-1 set, S rank beyond 25 (rest of B) | 18 | 26.1% |
| channel ranks 6-25, never interleaved (C) | 10 | 14.5% |
| channel top 5, lost in the merge or the library shield (D) | 30 | 43.5% |

**Verdict: 11 / 69 = 16% < 25%. KILLED.** The value check agrees:
- For the 11 truths cut at pass 1, the whole-window full f.z ranks them 11 to 12,303 (median 2,271).
- FPNet itself puts 9 of the 11 at rank 79 or deeper. The ECFP pre-score was not what lost them.
- Under whole-window S, 2 enter the channel's 25 (m_4b8126 at 11, m_815584 at 25), and none enters the top 5.

**Whole-bank effect** (381 in-PubChem, non-pool bank v1 truths; channel lists of the replay):

| variant | channel rank 1 | top 5 | top 25 | channel MRR | est. final MRR change, bank v1 | extra rerun time: bank v1 / NP-like windows |
|---|---|---|---|---|---|---|
| fork (5,000 + 200) | 206 | 317 | 352 | 0.672 | 0 | 0 |
| shortlist 10,000 + 200 | 211 | 316 | 354 | 0.677 | +0.003 | +0.60 h / +0.34 h |
| shortlist 20,000 + 200 | 211 | 317 | 355 | 0.679 | +0.005 | +1.21 h / - |
| whole window, full bits | 211 | 317 | 355 | 0.679 | +0.005 | +1.17 h / +0.49 h |
| whole window, no popularity | 211 | 316 | 355 | 0.671 | churn: +28 / -23 at rank 1 | - |

- **The estimated final MRR change is crude.** Each truth is moved between bank v1's mean final reciprocal rank per
  (library shield, channel-rank bucket). The S > 6 promotion of the gated merge is not modelled, and a change of
  normalisation shifts S.
- **Most of the gain is not recall.**
  - Under the whole-window variant, 29 molecules change channel rank. 27 of them already had the truth in the
    5,200-row set.
  - The rank-1 gains (+6 / -1) all come from this set. The list orders by f.z + 0.15 sd pop, where sd is taken over
    whatever set is z-normalised, so a bigger set changes the effective popularity weight.
  - That is a popularity-weight retune on drug-like truths that PubChem popularity favours. It is not a coverage
    fix. The weight 0.15 was set on the board, where the prior earns +0.055.
- **Test projection.** The PubChem-only class-2 share of the NP-heavy test is about 5-15% of bank v1's (section 3).
  That gives about +0.0003 to +0.0008 on the test, below one public read and far below the 0.014 gap.

**Sizing (for the record; nothing built).**
- Measured on Kaggle CPU: raw fingerprint + full f.z cost 5.24 ms per row and core; the ECFP pass costs 0.46 ms.
- The fork's channel then costs (5.71 M x 0.46 + 2.00 M x 5.24) / 4 workers = 3,281 s. The bank run measured
  3,232 s.
- **Whole window on the fly: 7,490 s on bank v1 (+1.17 h).** On NP-like windows (np-examples, mean 8,071 rows) the
  cost is +0.49 h per 400 molecules.
  - Both land inside the frozen pipeline, before the analog guard (G4: 1.8-2.7 h of headroom there).
  - The fork's 4 h subprocess timeout holds.
  - It would use a third to three quarters of the 1.5-2 h of free rerun time for about +0.0005.
- **Own store (G3 step 1).**
  - Build: 105.9 M rows x 5.24 ms = 154 core-hours, about four 4-core CPU sessions of 10 h, and a 135 GB dataset.
    Our own rebuild is the only eligible form, because Iglovikov's store has no builder and no licence.
  - It would make the rerun scan cheap, but it buys the same +0.0005.
- If Iglovikov scores full bits, bank v1 says it is not where his 0.541 comes from.
