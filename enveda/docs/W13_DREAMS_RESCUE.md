# W13: DREAMS-RESCUE (hukumjailer's DreaMS-GINE as a rescue source for truths the 0.527 fork loses), 2026-12-07

Verdict: **PENDING (bank v1 not landed yet).** No arm notebook was built or pushed; nothing was submitted.

## Question

Our base pipeline (the 0.527 fork) loses a truth in two ways: (a) the truth is in its candidate pool but cut before the
final top 25; (b) the truth is inside the ppm window of the structure databases but never enters the pool. Can
hukumjailer's fold-honest DreaMS-GINE scorer (spectrum - structure contrastive model, two folds) put those truths back?
Kill test as in docs/W9_ISDB.md: share of all molecules whose truth is NOT in the final top 25 but IS in the DreaMS top
10 of the window. Bar 3 %.

## Method

Window kernel (scripts/make_dreams_rescue.py, CPU, private, internet off; run as w13-dreams-window-both, version 1
pushed 2026-12-07 17:41 UTC: bank v1 first, then bank np, in one session because the account's 5 batch CPU sessions
were full):

- Target T = median neutral mass over the molecule's spectra (precursor m/z and adduct), corrected Tc = T * (1 - 1.5e-6)
  (the instrument offset with the sign the fork's dual-sync cell gets wrong, docs/W10_FIX.md).
- Window = every candidate of the fork's structure databases: the v4g pool and the PubChem prior (with its delta and
  growth supplements) within 10 ppm, the LOTUS / NPAtlas knowledge table within 15 ppm (the fork's LOTUS fill). The
  kernel keeps the union of the corrected and uncorrected windows and stores both ppm values, so the analysis can use
  either; deduplicated by the database key.
- Every window candidate scored with DreaMS-GINE fold 0 and fold 1 (W2's scripts/hj_cell.py, sha256-pinned sources,
  inlined verbatim; third-party code runs only inside the private kernel) and their mean.
- Fold honesty: bank v1 molecules are out of train for both folds; bank np = the 250 enveda-np-examples, whose keys
  are excluded from every DreaMS-GINE fit.

Analysis (scripts/eval_dreams_rescue.py, local, data only): truth ranks in the final top 25 (bank_lists_final.csv), in
the pre-cut pool (every list of every stage, the scorers' top 25, frozen evidence, and the fork's pool dumps fetched
with `make_dreams_rescue.py fetch-extra`), in the window; DreaMS rank of the truth over distinct metric keys; rescue
counts; a gated insert of the DreaMS top 1 at rank k = 2, 3, 5 when it is not listed and its margin (z of the best
minus the second-best distinct key, z over the window) is high; strata NP-like / drug-like / negative mode.

## NP proxy (before bank v1; W2's out-of-fold pool, 1,045 queries)

Biased proxy: the pool is DreaMS's own top 40, so the "window" is much smaller than the real one.

| base list | rescue share (truth cut, DreaMS top 10) | NP stratum | negative mode | gated insert, margin >= 1, k = 3 |
|---|---|---|---|---|
| B3 (strong base) | 0.29 % (3 / 1,045; top 3: 0) | 2 / 711 | 1 / 316 | 4 fires, 0 truths |
| B1 (weaker base) | 0.77 % (8 / 1,045) | 6 / 711 (0.84 %) | - | 7 fires, 2 truths, dMRR +0.0006 |

Both far under the 3 % bar.

## Bank v1 (fork side measured; DreaMS window pending)

Bank v1 landed 20:56 UTC (dist/kaggle/output/casmi26-0527-bank-v1_vcurrent). Final lists (bank_lists_final.csv): truth
top 1 208 / 400, top 25 317 / 400, MRR 0.6048 (fork alone 0.6028). Lost (outside the final 25): 83 molecules; the 3 %
bar is 12 of them rescued into the DreaMS top 10. Pool visible locally = union of every stage list and the scorers' top
25 / FC / AN2 (about 34 per molecule); the fork's e004 pre-cut dumps are not in main's fetch and were not fetched (the
12-07 rule: no agent calls the API on casmi26-0527-bank-v1).

The window kernel w13-dreams-window-both (v1, pushed 17:41 UTC) was RUNNING at 21:28 UTC. To finish:

    python scripts/make_dreams_rescue.py fetch --bank both --version-tag v1
    python scripts/eval_dreams_rescue.py bank --bank-dir dist/kaggle/output/casmi26-0527-bank-v1_vcurrent \
        --window dist/kaggle/output/w13-dreams-window-both_v1/w13_window_scores.parquet --json <out.json>
    python scripts/eval_dreams_rescue.py window --window <same> --truth data/processed/bank_np/bank_truth.parquet

(run the eval through a script file, not stdin: casmi.metric spawns workers). Reports rescue counts top 1 / 3 / 10 / 25
by stratum (all, npq, np_like, drug, neg_any, pos_only, lib / weak / nonweak), the tail fill (last j slots replaced by
the DreaMS top-j non-listed candidates) and the gated insert (k = 2, 3, 5) with MRR delta and 90 % bootstrap CI.

## Bank np (pending)

## Files

- scripts/make_dreams_rescue.py (kernel builder: notebook / push / status / wait / fetch / fetch-extra)
- scripts/eval_dreams_rescue.py (analysis: bank / window)
- dist/kaggle/dreams_rescue/ (notebooks, pushes.jsonl)
