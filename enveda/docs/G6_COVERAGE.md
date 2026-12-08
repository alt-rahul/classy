# G6: coverage map, where the truth leaves the fork's candidate funnel (2026-12-08)

Agent G6 (gold-hunt wave). Question from main: how often is the truth not in our final top 25, or not in the
candidate pool at all, on test-like molecules, and can a candidate source we have not exhausted raise coverage enough
to matter?

## 0. Verdict

**No coverage hole of 2% or more of test molecules is fixable by a candidate source. Pivot rule applied: map
reported, no arm built, nothing pushed (no GPU, no CPU kernel, no submission).**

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

All local, data only. No third-party code was run. Script: `scripts/g6_coverage.py run` (about 4 min). Test:
`tests/test_g6_coverage.py`.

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
  - Pass 2: full f.z, S = z(f.z) + 0.25 pop.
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
- **Deep PubChem loss (B).** All 29 windows are large (6,334 to 33,548 PubChem rows, median 12,036). The
  truth's S rank lies beyond 25. A truth cut at pass 1 (the 5,000 + 200 union) has a partial f.z outside the top
  5,000 (the top 40% of a median window) and no top-200 popularity, so it could not have reached the top 25 by S
  anyway. B is a ranking loss, not truncation.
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
| PubChem depth / popularity ranking (B) | bank v1 7.3% of molecules (7.5% of in-PubChem truths) | 0.4-1.1% (PubChem-only class 2) | not by sourcing: needs a whole-window re-ranker (DreaMS 0.3-0.8%, ISDB < 1.1%, KILLED); lowering the popularity weight loses the +0.055 the prior earns on the board |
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
