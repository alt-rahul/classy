# W18 src0: board notebooks without the PubChem source-group column

2026-12-08, W18. Standing rule (docs/AGENT_RULES.md line 27, ROADMAP item 12): a final submission never uses the
`pc_src_mask` column of the public PubChem prior tables. Its bit 0 marks a spectral-library depositor, the NIST Mass
Spectrometry Data Center included (frozen markdown cell 11). `pool_popularity.csv` and `BENCHMARK_SOURCES.csv` carry
the decoded groups as `src_*` columns. src0 notebooks never load or read either form.

Status: both twins built and smoke-tested. Nothing pushed or submitted; main pushes.

| arm | slug | parent (exact stack) |
|---|---|---|
| `fix-dreams-swapb-last-src0` | `casmi26-0527-fix-dreams-swapb-last-src0` | dist/kaggle/hjrrf/casmi26-0527-fix-dreams-swapb-last.ipynb (45 cells) |
| `swap-fix-src0` | `casmi26-0527-swap-fix-src0` | dist/kaggle/fix/casmi26-0527-swap-fix.ipynb (43 cells) |

Builder: `scripts/make_src0.py`, which only edits text statically (no third-party code runs). Tests:
`tests/test_make_src0.py`. W15's `scripts/make_bank_np.py` calls `make_src0.apply_src0(nb)`.

## 1. What was patched

The fork reads the column in three places. All three are patched; each edit must apply exactly once.

1. Frozen 0.465 pipeline. It is `FROZEN_B64` in the pinned-sources cell 6 (`c802e720`): V66AG base85 + lzma,
   then base64 JSON. Four frozen cells change.
   - Cell 26: `SRC_BONUS, SRC_BITS = 0.0, 0` (was `0.5, 1`). The `assert os.path.exists(... 'pc_src_mask.npy')`
     is removed. Its print is kept, so the log shows `depositor-source bonus 0.0 bits 0`.
   - Cell 34, inside the `V17_PATCH` literal (edited on its value, written back with `repr`). `CORE` and `RUNNER`
     keep every byte.
     - `init_worker` no longer loads `pc_src_mask.npy` (`_W['sm']`).
     - The `probe_one` bonus term is removed.
     - The tier alignment loop drops `'sm'`.
     - The multi-store `init_worker` no longer requires or loads `delta_pc_src_mask.npy` / `growth_pc_src_mask.npy`,
       nor their companion flags `delta_pc_src_observed.npy` / `growth_pc_src_observed.npy`. `probe_one` never
       read those flags. Every other array keeps its existence and row-alignment asserts.
     - `_window_bundle` no longer gathers these arrays.
   - Cells 12 and 14: EDA tables, display only, inside try/except. They no longer read or name
     `src_spectral_library`, `src_metabolite_pathway`, `src_chebi`, `src_toxicology` or `src_lipidmaps`.
   - `FROZEN_SHA256` `d1e757c2b71b46e6e8a5777f14302a4737d0fdbcd56d8365093c039b93c5fd88` becomes
     `cb9e98a1d1bbee95427941da7649f54a794e440759d24f81c5f2ed7e21cce9c8`. It is the only pin on the frozen
     notebook: cell 7 `materialise_sources`, runner.py and the p5tail runner all compare against this variable.
     The cell's V66AG sha256 pin is recomputed by the repack. The JSON layout is compact and is kept byte for byte.
2. e160 cell 37 (`035e4aed`, `_E160_CELL35_Z`, zlib + base64, no pin). `_fc_catalogue` now loads and reads only
   `lsid, lpmid, lotus_refs, np`, from both `pool_*.npy` and the annotation parquet. It still returns 5-tuples, with
   src = 0, so `breadth = 0` in `_fc_evidence_order`. Packed-source sha16 `767b33c3bba141b2` becomes
   `2a65a538c6e10770`. No cell checks this body.
3. Fork cell 13 (`3d46a71b`, DocPrior, V66AG sha256-pinned; the pin is recomputed). `_load_pop_prior` reads
   `['inchikey14', 'pop', 'np_coconut', 'np_lotus']` only.
   - `spec_map = {}`, so the `0.12 x spectral-library flag` term of `pxm_merge` is 0.
   - The NP flag ORs `np_coconut` and `np_lotus` only. `src_natural_product` is dropped.
   - This third reader was found by the scanner's GROUP pattern. Main's pattern misses the decoded `src_*` columns.

## 2. Proof: `make_src0.py check NOTEBOOK`

`check` decodes every layer and fails on any PRIMARY or GROUP match in executable code. The layers are:
- every cell;
- every long string literal, as base64 or base85, then raw, zlib or lzma, recursively;
- the inner frozen notebook, cell by cell, including the `CORE`, `V17_PATCH` and `RUNNER` literals;
- the `MODULES` strings.

The patterns:
- PRIMARY: `src_mask|pc_src|depositor-source`.
- GROUP: the decoded `src_*` group columns.

Each match is classified as markdown, data, prose, comment, docstring, log, assert-message, nested (a long literal
scanned as its own layer) or CODE. A tokenize failure counts as CODE, so the check fails closed.

| notebook | layers | PRIMARY | GROUP | uses (CODE) | result |
|---|---|---|---|---|---|
| fix-dreams-swapb-last (parent) | 210 | 9 | 9 | 13 | FAILED |
| fix-dreams-swapb-last-src0 | 210 | 3 | 0 | 0 | OK |
| swap-fix (parent) | 206 | 9 | 9 | 13 | FAILED |
| swap-fix-src0 | 206 | 3 | 0 | 0 | OK |
| bank-np as pushed (dist/kaggle/w15, src0 from fd4fabb) | 213 | 3 | 0 | 0 | OK |

The three remaining PRIMARY mentions in each src0 notebook, none of them a load or a use:
- `[log]` frozen cell 26: `print('depositor-source bonus', SRC_BONUS, 'bits', SRC_BITS, flush=True)`.
- `[nested]` frozen cell 34: the `V17_PATCH` literal itself. It is scanned as its own layer, and that layer has no
  use.
- `[comment]` in V17: `_SRC_BONUS = float(os.environ.get('CASMI_SRC_BONUS', '0')); ...   # v5 depositor-source
  bonus`. `static_checks` asserts that `_SRC_BONUS` and `_SRC_BITS` each occur once in `probe_core2`, here, so
  they are read from the environment and never used.

`check` also lists two other kinds of mention without failing:
- INFO (16): the `SRC_BONUS` lines of cell 26, the markdown sentence of frozen cell 13, `spec_map` (now always
  empty), and the dead default `np.full(..., 1 if key == 'src_observed' else 0)` in `_window_bundle`. None is on a
  file-reading line.
- Bare `'src'` constants (4): `pq.read_table(pool, columns=['key', 'src'])` and `pm['src'] >= 2` in fork cells 23
  (NPX) and 25 (E180X). This is `pool_meta.parquet` of the casmi26-v2-pool assets, a different dataset. Its `src` is
  the pool member's origin code; the cell's own docstring says `>= 2` means COCONUT / LOTUS / NPAtlas. It is compared
  with `>=`, not used as a bit mask, and it is not depositor data.

Two checks outside the notebook:
- V17 imports `aligned_public_priors` from the popularity-dataset directory, next to `pc_src_mask.npy`. I fetched
  that single file once and only read it (1178 bytes, sha256 `89873c7312c16be2...`). `load_lotus_refs` loads only
  `pc_lotus_refs.npy`; `lotus_log_prior` and `validate_pubchemlite_annotations` load nothing.
- Modules imported at run time from other mounted datasets and kernels (engine, ICE, GL, analog, VT) are not in the
  notebook. The scan cannot see them, and none of them comes from the popularity dataset.

Cross-check with W15's `make_bank_np.src_mask_mentions`: the parents have 1 `np.load` src_mask line, the src0
notebooks have 0.

## 3. Diff vs the parent, cell for cell (`smoke`, `diff_report`)

- Changed cells: 6, 13 and 37 only. Ids, cell types, outputs, metadata and every other cell are identical. Notebook
  metadata gains `src0` only.
- Pinned cell body: only the `FROZEN_SHA256` and `FROZEN_B64` lines differ. `MODULES`, `MODULE_SHA256` and
  `MODEL_PINS` are unchanged, and every module still matches its sha256.
- Frozen notebook:
  - Only cells 12, 14, 26 and 34 differ. The other 55 of its 59 cells and the notebook metadata are identical.
  - Cell 34 is identical outside `V17_PATCH`.
  - `V17_PATCH` differs by the edits listed in section 1.
- e160: the source equals the parent's once `_fc_catalogue` is put back. The cell differs by the blob line plus one
  note line.
- DocPrior: three lines of `_load_pop_prior`.
- `notebook` rebuilds each parent with its own builder (make_hjrrf `fix-dreams-swapb-last`, make_fix `fix`). Both
  builders reproduce the dist/ parent cell for cell, apart from the DreaMS cell's `# git` stamp.
- Compiled, never executed: every notebook cell, every frozen code cell, `probe_core2` (= CORE + V17_PATCH),
  `pc_runner`, all `MODULES` and the e160 source.

Smoke:
- `python scripts/make_src0.py smoke --arm all`: OK for both arms.
- For the hj arm, `make_hjrrf.smoke` runs on the src0 notebook with every scorer stubbed. `commit` and `rerun` are
  applied, and the guard cases are kept.

Tests:
- `tests/test_make_src0.py`: 6 passed. They cover a synthetic fork with the real anchors (patch, pins, diff report,
  once-only edits, scan, the `check` CLI exit codes) and both real arms when dist/ is present.
- Full `pytest -q`: 698 passed.

## 4. Commands for main (not run by W18)

Push. This uses the parents' helper path: `make_swap._wait_slot` (scripts/gpu_slots.py, fewer than 2 casmi GPU
kernels), the lease in `logs/gpu_lease/<slug>` (agent `w18-src0`), `make_rrf._save`, and the parent's data
sources, kernel mounts, GPU T4, Docker image, private and internet-off settings. `push` rebuilds the notebook and
refuses to push if the scan finds a use.

    python scripts/make_src0.py push --arm fix-dreams-swapb-last-src0 --wait --fetch --poll-s 300
    python scripts/make_src0.py push --arm swap-fix-src0 --wait --fetch --poll-s 300

After the fetch, `verify` runs:
- the parent builder's output check (`make_hjrrf.check fix-dreams-swapb-last` or `make_fix.check fix`);
- a log check for `depositor-source bonus 0.0 bits 0`;
- a list diff against the parent's fetched output.

To re-run it by hand: `python scripts/make_src0.py verify --arm ... --version-tag v1`.

Submit, only under main's policy:

    python scripts/kaggle_submit.py --kernel casmi26-0527-fix-dreams-swapb-last-src0 --version 1 \
      --config swap_fix_1234_dreams_w05_mlock50_libtail_swapblast_src0 \
      --local-score "n/a (src0 twin of fix-dreams-swapb-last v1)" \
      --message "0527 swap + fix bundle + DreaMS RRF W0.5 mlock q0.5 + LIB-TAIL + swap-b last, src0 (no PubChem source-group column)"
    python scripts/kaggle_submit.py --kernel casmi26-0527-swap-fix-src0 --version 1 --config swap_fix_1234_src0 \
      --local-score "n/a (src0 twin of swap-fix v1)" \
      --message "0527 swap + bug-fix bundle, src0 (no PubChem source-group column)"

GPU budget: the parent `fix-dreams-swapb-last` v1 was pushed at 00:34 and COMPLETE by 02:02, about 1.5 h wall
including queue. Plan the src0 commit with at least that much GPU. PROGRESS reserves about 1.2 h.

## 5. Expected effect (static estimate)

Where the bonus acts. Frozen cell 11 says the pool re-ordering keeps the unmodified prior, so the bonus acts only in
the PubChem channel:
- pass-1 documentation union: the top `POP_UNION = 200` candidates by pop;
- the channel score `S = z(fingerprint) + 0.15 pop`: +0.5 pop, so +0.075 in S, where z has unit SD;
- the promotion gate `(S > 6 and pop_top >= 5) or rel > 150`.

Size of the bonus:
- Next to the other pop terms, `ln(1+SID) + ln(1+PMID) + 1.0 np + 0.5 ln(1+LOTUS) + 0.5 ln(1+synonyms)`, it is
  small, a few percent of a documented compound's pop.
- A promotion can flip only for a leader that carries the bit, has `rel <= 150`, and has `pop_top` in [5.0, 5.5) or
  `S` in (6.0, 6.075].
- Inside the channel, only pairs whose S gap is under 0.075 can swap.

The two smaller readers:
- e160 breadth adds at most 1.35 x 1.10 x 0.10 = 0.15 to a score whose position term is `-ln(1+i)`. Rank 1 can
  move only to an old position 1 to 3, and e160 locks rank 1 otherwise.
- DocPrior: the 0.12 spectral-flag term acts only on library-hit lists (`lib_max >= 0.78`, ranks 2 to 25). The NP
  flag loses `src_natural_product`, which affects the 0.12 NP term and NP promotion (which needs `m_lib < 0.80` and
  a 0.04 margin).

Measured upstream:
- The frozen notebook's version table: main v52 against v3, where the only difference is this bonus. Public MRR@25
  is 0.451 against 0.451, so the difference is below board resolution.
- The panel replay (prior-only, w 0.5, in-sample): 0.8034 to 0.8086. On the panel, 89.8% of answers are flagged
  against 2.2% of competitors, because panel answers come from spectral libraries.

Bank v1, computed here from `frozen_candidate_evidence.parquet` and the bank truth, with no source column involved:
- The PubChem channel owns 185 of 400 frozen rank-1 answers, 139 of them correct.
- 304 of 320 truths in the frozen top 25 come only through PubChem.
- Bank v1 is 392 of 400 Enveda-180 drug-like structures, 96.8% in PubChem, which are likely library-deposited. A
  bank src0 replay would therefore overstate the loss on the NP-heavy test.

Expected public change: 0.000 to -0.002 MRR@25 (rank-1 flips only in the gate bands above). Any larger drop would
show up as rank-1 changes in the lists that `verify` diffs against the parent.

Offline replay:
- Not possible from the files here. The bank-v1 output dir has neither `pc_lists.json` nor
  `pubchem_promotion_audit.csv` (the fork smoke's copy of the audit is empty).
- `pc_lists.json` holds S and `top_pop` (bonus included) but no per-candidate bit, so the most it can give is a count
  of lists in the gate bands.
- An exact replay needs the bit, and reading the bit is forbidden.
- The src0 kernels themselves answer the question: `fetch` keeps `pc_lists.json` and `pubchem_promotion_audit.csv`.

## 6. Notes for main

- bank-np v1, pushed at 04:14, was built from the WIP snapshot fd4fabb. It has every bonus, e160, DocPrior and EDA
  edit; its check shows 0 loads or uses. It still loads the two companion flags `delta_pc_src_observed.npy` /
  `growth_pc_src_observed.npy`, which are existence-checked, row-aligned and gathered, but no score reads them.
  Later bank-np builds pick up the current `apply_src0` automatically.
- `make_src0.py check NOTEBOOK` works on any notebook: board, bank or bank-np. It is a superset of
  `make_bank_np.src_mask_mentions`: it adds decoded `src_*` columns, `MODULES` and nested literals, plus
  classification.
