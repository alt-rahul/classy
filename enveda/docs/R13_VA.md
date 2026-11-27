# R13 - class-3 virtual-analog (VA) tier: design, public comparison, pool schema

Owner: R13. Code: `src/casmi/va.py` (tier, reader, reach), `scripts/build_va.py` (stages), the VA
section at the end of `src/casmi/db.py` (lookup), `tests/test_va.py`. Numbers: section 5 (filled
from the runs of 2026-11-27).

## 1. What the tier is

Every one-edit product of every seed, stored as a mass-sorted database tier and served by
`db.CandidateDB.lookup(..., tiers=(..., "va"))`. A lookup without "va" calls the original code
with the original arguments, so `tiers=("np", "pubchem")` returns exactly what it did before
(tested in `tests/test_va.py::test_db_lookup_with_va_tier`).

- Seeds (`va.seed_table(..., all_train=True)`, 1,094,128): the 854,475 NP-tier structures
  (source "np"), the 59,134 train structures outside the NP tier with spectra in a library other
  than enveda-180 / drug_plus ("train"), and the other 180,519 train structures ("train_x":
  enveda-180 and drug_plus only; lowest provenance priority).
- Rules (`va.va_rules()`, 107): the 74 rules of `casmi.generate` (codes 0-73, unchanged) plus 33
  extension rules (codes 74-106, `va._X_EXT`) so that the tier covers every one of the 45 public
  `derive.py` transforms: 8 edits we lacked (aromatic methoxylation, O-ethylation, CH3 -> COOH,
  aromatic amination and chlorination, feruloylation, galloylation, demethoxylation) with their
  inverses, and "_ext" rules that add only the sites where a public SMARTS is wider than ours
  (OH on heteroatoms, CH2/CH3 next to heteroatoms, sp2 C-H, acyl carbonyl reduction, ...).
- Products: sanitised, single fragment, net charge 0, elements in `formula.ELEMENTS`, mass 100 to
  1,300 Da, novel = ik14 in none of PubChem (90M keys), NP tier, train. Per ik14: provenance of
  the preferred seed (lowest `pri`), `rule` = lowest rule code that makes it from that seed,
  `n_seeds` (distinct seeds), `n_pairs` (seed-rule pairs).
- Holdout hits (`va_holdout_hits.parquet`, `va.HIT_COLUMNS`): products that are a holdout truth
  (by ik14 or metric key), whatever their novelty, with every rule code (`rules`). C3h / C3e
  masks are applied per molecule on this table, so no rebuild per cell is needed.

Build: 4 Kaggle CPU kernels `casmi-va-build-<i>` (seed_id % 4), merge kernel
`casmi-va-build-merge`, dataset `casmi-db-va` (shards `mass_XXXX.parquet` 10 Da, `seeds.parquet`,
`_index.json` with rule statistics; layout and columns in `va.VA_COLUMNS`).

## 2. Public "Virtual NPs" (pulled 2026-11-27, `data/external/kaggle_notebooks/`)

Notebooks read: mathleteutd/casmi26-virtual-nps-reach-rank-2-gated-rank-1 (and its 4 siblings),
ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products (origin of the tier),
goodpjw2008/enveda-casmi-virtual-np-e180x-1-1-lb-0-509, rajrajak99 ...-adduct-gated-vnps-518,
ozertuu 0.509, jtheyogi 0.515. All use the same tier (dataset ishankarnick/casmi26-vt0) and the
same cell (`vt_core.py`, `vt_runner.py`, decoded into the scratchpad, not stored).

| | public casmi26-vt0 | ours (casmi-db-va) |
|---|---|---|
| seeds | 710,701 (casmi26-v2-pool: train incl. enveda-180, COCONUT, LOTUS) | 1,094,128 (NP tier = COCONUT + LOTUS + NPAtlas + others, all train) |
| edits | 45 single-step `derive.py` transforms | 107 (our 74 + 33 covering all 45 public ones) |
| removed | products already in the pool | products in PubChem, NP tier or train (PubChem rows are in our PubChem tier) |
| PubChem products | kept, flag `vt_pc` | not in the tier (already candidates) |
| row features | `npar` (parents), `tfmask` (transforms), learned prior `vt_lp` (GBM + 3 MLPs, positives = derivatives that are pool structures, leave-one-out) | preferred seed id + all seed priors, rule, `n_seeds`, `n_pairs`, rule NP rate; holdout hits with every rule |
| window | -3.0 to +4.6 ppm (median about 2,800 rows) | `cfg.mass_tol_ppm` = 10 ppm, narrow counts also reported |
| scoring | FPNet fingerprint logits z-scored in the window + 0.25 x learned prior, top 50, then two spectrum-structure scorers re-order the top 40 | encoder E1 (con, fpcos, bern), seed spectral similarity, analog Tanimoto terms, provenance: features for the R8 ranker |
| ranking / gate | separate merge after the pipeline: rank 1 needs score margin 1.5 over the leader (1.25 / 2.0 when the adduct pattern favours / opposes it), lower ranks margin 1.0 (0.6), at most 10 inserts, 8 more at ranks 3-10; only on molecules with library max >= 0.825, an ExtLib change or a negative spectrum | one joint ranker over LIB + NP + PubChem + VA (+ GEN), R8 rank-1 gate fitted out of fold |
| measured value | board +0.002 to +0.008 (0.505 -> 0.509); tier-only top 25: 0.000 in the weak group, 0.024 outside | section 5 |

Adopted: the transform coverage (extension rules), seeding every train structure ("train_x",
kept or dropped by the reach evaluation), and the idea of a learned row prior (our version is
the R8 ranker over provenance features, trained on C3h groups, instead of a separate model).
Not adopted: keeping PubChem products (duplicates of our PubChem tier), the hand-set merge
margins (R8 learns the interleaving and gates rank 1).

## 3. Scored pools for R8 (`data/processed/va/`)

Built by `build_va.py valpack` (local), `windows` (Kaggle kernels `casmi-va-build-win-<i>`) and
`pools` (local). One row per (cell, molecule, candidate).

Files: `pools_C3h.parquet`, `pools_C3e.parquet` (NP-TIMS + NP-OTHER), `pools_C2.parquet` (VA rows
only, for the C1 / C2-NP / C2-PC groups of NP-TIMS, NP-OTHER and the fast SYN-TIMS molecules:
distractors), `pools_C2f.parquet` (fast panel, all tiers, truth in the DB tiers),
`window_stats.parquet` (per molecule: window sizes by tier at 10 ppm and at -3..+4.6 ppm),
`pools_info.json`, `eval_summary.json`.

Scope: `scope` = "all" for the fast-panel NP-TIMS + NP-OTHER molecules (NP, PubChem and VA rows
of the window, shortlisted), "va" for the other NP-OTHER and the fast SYN-TIMS molecules (VA rows
only). Shortlist per molecule: union of the top 150 by each encoder score over the window, the
top 100 VA rows by each, the top 30 VA rows by `va_n_seeds`, the top 50 DB rows by `pmid_count`,
and every truth row.

Cell masks (applied in `pools`): C3e removes the truth keys from the DB tiers and VA rows whose
only seed is a truth structure; C3h also removes every structure with Morgan-2 (4096) Tanimoto
>= 0.75 to the truth (DB rows by the c3h neighbour cache and `tan_truth`, VA rows by `tan_truth`)
and VA rows whose only seed is such a neighbour. Approximation: a VA row made by several seeds
keeps the preferred seed's provenance even when that seed is masked. The truth enters as a VA row
(`is_truth`, `from_hit`) only when an allowed seed makes it; provenance is then that of the best
allowed hit seed.

Columns:

| column | meaning |
|---|---|
| set, cell, molecule_id, mkey, fold, fast, scope | identity; `fold` for cross-fitting |
| query_mass | M of the query (io.mass_tables) |
| ik14, smiles, formula, mono_mass, ppm_err | candidate |
| tier | "np", "pubchem" or "va" (the tag R8 uses as source) |
| in_np, in_pubchem, np_row, pmid_count, pubmed_count, sid_count, n_cids, synonym_count, n_vendors, coconut_np_likeness | DB columns (NA on VA rows) |
| va_seed_id, va_rule, va_rule_name, va_n_seeds, va_n_pairs, va_rule_np_rate | VA provenance: preferred seed, rule code / id, number of seeds, seed-rule pairs, share of the rule's products that are known NP-tier structures |
| va_seed_tier, va_seed_ik14, va_seed_np_row, va_seed_mass, va_seed_in_train, va_seed_n_spectra, va_seed_sid_count, va_seed_pubmed_count, va_seed_np_likeness | seed priors (seed tier "np", "train" or "train_x") |
| va_seed_sim, va_seed_hit_rank | spectral similarity / rank of the seed among the molecule's top-20 analog hits (R6 hits, cell-masked), 0 / NA when the seed is not one |
| an_tan_max, an_tan_sum, an_tan_top1, an_best_sim | max and sum over the top-20 allowed analogs of sim^3 x Tanimoto(candidate, analog), Tanimoto to the best analog, best analog similarity |
| enc_con, enc_fpcos, enc_bern | encoder E1 (casmi-encoder-e1 focal_con, holdout-free) scores |
| enc_*_rank_all, enc_*_rank_va | rank in the full window (all tiers queried) and among VA rows, before the shortlist |
| tan_truth | Tanimoto to the truth (validation only, never a feature) |
| is_truth, from_hit, fp_ok | label; truth row inserted from the hit table; fingerprint parsed |

## 4. Reach and evaluation commands

    python scripts/build_va.py reach --cells C3h,C3e --variants --gen-table <gen run> --tag v2
    python scripts/build_va.py pools --parts dist/kaggle/output/casmi-va-build-win-* --cells C3h,C3e,C2,C2f
    python scripts/build_va.py evalpools

GEN reach is measured without the true formula: targets are every formula a seed reaches with
up to two edits inside the 10 ppm window of M (`va.window_formulas`).

## 5. Results

(filled below by the run of 2026-11-27)
