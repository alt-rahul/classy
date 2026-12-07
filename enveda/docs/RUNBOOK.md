# Runbook: when train.parquet lands

Put the file at `enveda/data/raw/train.parquet`. Run from `enveda/`. Timings are projections from the synthetic rehearsal (WP6/WP7) on this 4-core machine.

| Step | Command | Expected time | Notes |
|---|---|---|---|
| 1 | `nice -n 10 python scripts/ingest_train.py --stage all --n-jobs 3` | 10-15 min | Streams by row group, about 4 GB peak RAM. Writes `data/processed/train/spectra/*.parquet`, `structures.parquet`, `public_test_truth.parquet`. |
| 2 | `nohup nice -n 10 python scripts/ingest_train.py --stage mkey --mkey-jobs 4 > logs/mkey.out 2>&1 &` | 1-2 h, background | Metric key for every structure; steps 3-4 do not wait for it. |
| 3 | `nice -n 10 python scripts/ingest_train.py --stage library` | 3-5 min | Uses `Library.build(precleaned=True)` when cleaning settings match. |
| 4 | `nice -n 10 python scripts/make_splits.py --n-jobs 2` | 20-40 min | Writes `splits/holdout_v1.csv` (commit it). |
| 5 | `python scripts/ingest_train.py --stage audit` (after step 2) | 1 min | Writes `docs/DATA_AUDIT.md`; take `mass_tol_ppm` from its section 11. |
| 6 | `python scripts/evaluate.py --config configs/b0_npdb.yaml --tag b0_npdb_prior --n-jobs 2` | about 6 min | First honest numbers (b0b with PubChem about 40 min). |

Then, per PLAN.md section 6: WP8 (library match baseline, second submission) -> WP9 training (`scripts/train_fpmodel.py --exclude-holdout --hours 4`, 3 cores) -> WP10 features + Baseline 2 -> WP11 ranker and WP12 formula fit + GEN stage -> WP14 Kaggle packaging -> WP15 ablations.

Rules that bite:
- Model training must filter with `splits.training_exclusion(holdout, structures).filter(df)`.
- Candidate fingerprints must use `chem.morgan_fps` / `maccs_fps` / `fp_mol` (InChI round trip), never `morgan_fp(std_mol(...))`.
- WP8 must pass `queries` with `molecule_id` to `Library.search_by_mass` so validation exclusions apply per molecule.
- Numba caches need a writable `NUMBA_CACHE_DIR` on Kaggle.

## Standing orders from the user (2026-11-20)

- Keep iterating to improve the score: new methods plus tuning, no idle time. Use any available compute, including Kaggle notebooks (GPU) for heavy training.
- Fable agents design new methods conceptually; Opus agents implement and execute.
- Submit every time a better score is found (better = local worst-case-blend validation improvement beyond noise, confirmed by public LB once known).
- Before every submission, check (via `scripts/kaggle_submit.py --check`, which reads the Kaggle submissions list) that the competition cap of 5 submissions per UTC day is not reached. The former 55-minute gap between submissions was lifted by the user on 2026-12-07: "as long as they are beyond the score threshold ... there are no more time restrictions on submitting submissions". The score threshold is the "No trivial submissions" rule below.
- All Kaggle datasets and notebooks stay private. Log every submission in `docs/SUBMISSIONS.md`.

## Competition facts (from the Kaggle API, 2026-11-20)

- Slug `enveda-CASMI26-molecule-id-mass-spectra`, id 143318. Notebook-only submissions, 5 per day, team size 5.
- Merger and new-entrant deadline 2026-12-07 23:59 UTC; final deadline 2026-12-14 23:59 UTC.
- Scoring image: Python 3.12, internet off, RDKit from dataset `metric/rdkit-2026-3-3-wheel`.
- train.parquet has no spectrum_id or molecule_id columns (2,539,608 rows, 21 row groups).

## Strategy pivot (2026-11-20, after docs/RESEARCH.md)

- The public 0.495 notebook line already contains most of PLAN.md and more. Strategy: fork-and-extend. A private fork of the best public notebook is the base, the fallback submission and a candidate/feature source; our components are measured as gains over it.
- The CPU MLP fingerprint model (WP9) is superseded as the main model by a contrastive peak-token transformer trained on Kaggle GPUs (RESEARCH item 1), which is also the carrier for simulated-spectra training of the NP tier (item 2).
- Validate and fit rankers on NP-like structures only (enveda-np-examples masks first); random synthetic timsTOF holdouts mis-rank pipelines.
- Never prune the pool by a library-similarity signal before ranking.
- Public board is about 125 molecules: differences under 0.01 are noise.

## Standing orders update (2026-11-27)

- Use Fable agents sparingly (expensive): only for genuinely hard design questions. Opus agents implement.
- No trivial submissions: submit only when the expected board score beats our best board score (or when a submission is needed to validate the LB proxy on a new component class).
- Pivot rule: anything that, after testing, improves the LB proxy P(A) by less than +0.010 is "not working": keep it switchable but off, and pivot effort elsewhere.
- Use every resource: Kaggle notebooks (public code, datasets), Kaggle CPU/GPU kernels, the web (papers, GitHub, public team logs), external data allowed by the host.
- Board state 2026-11-27: top 0.562; public notebooks about 0.509-0.515. Ours: fork 0.495, own pipeline b1 0.207 (proxy predicted 0.204: local validation trusted).

## Pending submission decision (2026-11-28 00:40 UTC)

Two merge kernels (fork 0.510 + R8 ranker, `casmi26-a2-fork-merge`) are ready or building:
- v4: "b, else a" - replace the fork's rank 1 in the weak group when R8 p_true >= 0.6, else put our top-1 at rank 2 when p >= 0.1. Simulator central +0.039 (pessimistic +0.021), but +0.018 at d=0.7 and +0.002 at d=0.5.
- v5: "a" - our top-1 at rank 2 when p >= 0.2 (rank 1 never changes). Central +0.018, never below +0.002 in the grid.

d = share of validation hits that hold on the board, read from #5 (R8 alone, P(A) 0.483): d is about board(#5) / 0.483.
Rule: d >= 0.85 -> submit v4; 0.6 <= d < 0.85 -> submit v5; d < 0.6 -> submit neither, fix transfer first (the C2-PC weighting is the suspect).

Outcome (2026-11-28 00:54 UTC): #5 scored 0.346, d = 0.72, so v5 is the choice. Note: the gap is almost entirely the C2-PC cell (docs/PROGRESS.md section 3), so the simulator's numbers for both kernels are optimistic; re-run them without C2-PC before any further merge decision.
