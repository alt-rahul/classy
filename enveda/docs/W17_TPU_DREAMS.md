# W17: Kaggle TPU (and CPU) for DreaMS-family training

Agent W17, 2026-12-08. Goal: make the account's unused TPU quota usable for W12's own DreaMS-GINE chain
(docs/W12_DREAMS.md section 7), probe it within 30 TPU minutes, and leave a recipe. Scope as of 04:00 UTC (main):
probe and recipe only. The gine-full training run and any bank scoring are HELD until main says otherwise.

Files of W17: `scripts/w17_tpu_train.py` (the trainer), `scripts/make_w17_tpu.py` (notebooks, push, wait, fetch),
`tests/test_w17_tpu.py`. No third-party code ran on this machine: the author's notebook is read as text, and the
tests cover only our own numpy batch code.

## 0. Answer first

- **Not run: the sessions were full at 03:50 UTC.** Both probe pushes were refused by Kaggle: "Maximum batch TPU
  session count of 1 reached" and "Maximum batch CPU session count of 5 reached". Main confirmed that neither main nor
  W16 held the TPU slot, and stopped the retries at about 04:00 (CPU sessions go to W15's bank-np scoring). No W17
  kernel exists on Kaggle ("No runs found" for both slugs), so nothing is queued and nothing needed deleting.
- So it is still unknown whether torch_xla works on the Kaggle TPU image, and what the TPU speed is. Everything needed
  to find out is built and validated offline (sections 2 and 5): one push runs the probe in at most 30 TPU minutes.
- Why it was stopped: W16 (docs/FABLE_COMPUTE_1208.md) rates more DreaMS-family votes (DG-ENS: gine-full and extra
  seeds) at about +0.001 on the board, P(>= +0.010) 0.02. The RRF passes on about a fifth of a vote's standalone gain.
  Run this only if a lever needs DreaMS-family training again.
- Estimates, not measured (FLOP counts against the author's T4 log, section 3):
  - TPU v3-8, one core: about 0.2-0.3 s per unfrozen micro-batch vs 0.69 s on the T4, so about 1-1.5 h of
    training and about 1.5-2 h per stage-B job with prepare and compiles. To be confirmed by the probe.
  - Kaggle CPU kernel (4 cores): about 45-65 s per unfrozen micro-batch, so over 150 h for the 12,800 micro-batches
    of one job. Not practical for stage B; the CPU path is useful only for checks and bank scoring.
- The gine-full training run (`gine-fullhj-tpu`, bank key dgT) and its bank scoring are HELD by main. The push refuses
  without `--allow-train`.

## 1. Why the author's trainer cannot run on TPU as is

The author's GINE trainer (`train_dreams_gine.py`, carried byte for byte by W12) is written for one CUDA device:
- Every micro-batch has a different shape: 128 positives plus a variable number of same-formula hard negatives (up
  to 96 x 16), and a variable number of graph nodes and edges. PyTorch/XLA compiles one graph per input shape, so
  every step would recompile.
- `float(loss.item())` per micro-batch and the adduct range check in `encode_spectra` (`if adduct.max() >= ...`)
  read device values on the host. On XLA each read stalls the pipeline.
- `FourierFeatures` computes the m/z phase as `x @ b` (inner dimension 1). On TPU a matmul runs with bf16 inputs by
  default; phases up to about 1e4 rad would lose all precision. The author already forces fp32 there on the T4.
- fp16 autocast, GradScaler and gradient checkpointing are CUDA-side tools.

## 2. Our trainer: scripts/w17_tpu_train.py

It imports the author's modules from /kaggle/working (CFG, `augment_spec_batch`, `evaluate_val_mrr`,
`export_fp16_fourier_fp32`, `build_mol_graph_cache`, the model classes) and keeps the recipe: the same CFG, the same
sampler with the same numpy RNG stream (seed 20261203), loss, optimizer groups and learning rates, cosine schedule
over 6,400 steps, gradient clipping 1.0, spectrum tower frozen in epochs 1-2, SWA from epoch 12, the same lean export
and reload check. The model modules are not changed on disk, so the output directory carries the pinned sources that
`scripts/hj_cell.py` accepts.

Changes, all at run time:
1. Fixed shapes. Molecules are padded to M_PAD slots (128 + 96 x 16 + 1 pad slot, rounded to 64: 1,728). Nodes and
   edges are padded to N_PAD / E_PAD, which are 1.1 x the largest of 300 simulated micro-batches (own RNG, so the
   training stream is untouched), rounded to 2,048. Pad nodes and pad edges belong to the pad slot only. Pad
   molecules are masked out of the logits with -1e4, as the author masks duplicate positives. A micro-batch that
   would still overflow drops its last hard negatives; the count is reported (`batch_stats.dropped`).
2. No host read inside a step: the loss is summed on the device; `encode_spectra` is replaced by the same code without
   the adduct range check (the prepare step writes ids 0-16 only; asserted on the data).
3. The Fourier phase is computed as the broadcast product `x * b` in fp32, which equals `x @ b` for an inner
   dimension of 1.
4. fp32 parameters, no autocast, no GradScaler, no gradient checkpointing. TPU matmuls run as bf16 passes with fp32
   accumulation (XLA default precision; `--precision high|highest` is available).
5. The epoch monitor is the author's `evaluate_val_mrr`, verbatim, on a CPU copy of the weights (the TPU host has many
   cores).
6. Full train (`--val-fold -1`) follows W12's FULL_PATCH: an in-sample NP monitor of 2,000 spectra (seed + 7), and the
   final weights are the SWA average of epochs 12-16.

Checks the trainer runs with `--checks` (reported in `w17_probe.json`):
- `check_cpu.pack_max_abs`: molecule embeddings from our padded packing vs the author's `pack_graph_batch` (CPU).
- `check_cpu.fourier_max_abs`, `encode_spectra_max_abs`: the two patched methods vs the originals (CPU).
- `check_loss`: loss, InfoNCE, auxiliary loss and gradient norm of one real batch, dropout off, CPU fp32 vs XLA.
- `epoch0`: the epoch-0 monitor on identity fold 1, 600 queries. The author's T4 run printed val_comb_mrr25 0.62448.

## 3. T4 reference (the author's fold-1 GINE log, version 4)

- Prepare 612 s (4 workers), graph cache 102 s (2 workers).
- Epochs 1-2 (spectrum tower frozen): 184-190 s per epoch of 400 steps x 2 micro-batches, so about 0.23 s per
  micro-batch.
- Epochs 3-16: 570 s per epoch, including a 600-query monitor; about 0.69 s per micro-batch.
- Loss: epoch 1 mean 1.3308, epoch 3 1.2476, epoch 16 0.8814. Epoch 0 val_comb_mrr25 0.62448; SWA (2,000 queries)
  0.62961.
- About 2.3 h of training, 2.6 h per stage-B job with prepare and start-up.

## 4. Probe (task 1)

Built, not run (sessions full, see section 0). `w17-tpu-probe` (TPU v3-8, `machineShape` Tpu1VmV38,
`enableTpu` true, internet on, session cap 1,800 s; the trainer stops itself at 1,380 s):
1. `w17-env`: Python, cores, RAM, disk, pip versions; a subprocess imports torch_xla and runs one 4096 x 4096 matmul on
   the TPU (the notebook process never imports torch_xla, so the trainer subprocess can claim the TPU). If the import
   fails, it runs `pip install torch_xla[tpu]==<torch version> -f https://storage.googleapis.com/libtpu-releases/index.html`
   and tries again. RDKit: the 2026.3.3 wheel from metric/rdkit-2026-3-3-wheel, else `pip install rdkit==2026.3.3`.
2. `w17-chips`: 4 processes at once, one TPU chip each (`TPU_VISIBLE_CHIPS`, process bounds 1,1,1, separate ports,
   `ALLOW_MULTIPLE_LIBTPU_LOAD`). If all 4 report a device, 4 seeds can train in parallel in one session.
3. The author's setup and source cells, byte for byte; the author's prepare step on identity fold 1, 32 workers.
4. The trainer, `--mode probe --checks`: the checks of section 2, the epoch-0 monitor (expect about 0.6245), then 30
   optimizer steps in the frozen phase and 120 in the unfrozen phase. Per phase it reports s per step and per
   micro-batch after 5 warm-up steps, the warm-up time, XLA compile counts before and after (they must stop growing
   after the warm-up), device memory, and the mean loss of the first and last 10 steps. The batch stream is the
   author's fold-1 stream, so the frozen-phase loss should start near the author's epoch-1 mean of 1.33.
5. Output: `w17_env.json`, `w17_chips.json`, `w17_probe.json`, `w17_audit.json`; the 2.4 GB cache is deleted.

`w17-cpu-probe` (CPU kernel, 4 cores): the same code path with `--device cpu`, 2 frozen and 2 unfrozen steps, for the
CPU timing and a second epoch-0 check.

Read the probe (decision lines, fixed in advance):
- TPU works if `check_loss.rel_loss` < 0.01, `rel_grad` < 0.05, `epoch0.val_comb_mrr25` within 0.005 of 0.62448, the
  compile count stays flat after the warm-up, and the unfrozen s per micro-batch is under 0.69 (the T4).
- If torch_xla cannot be imported or installed, or the compile count keeps growing: TPU not workable; say so and stop.

## 5. Recipe for later agents

Kernel builders: `scripts/make_w17_tpu.py` (jobs `tpu-probe`, `cpu-probe`, `gine-fullhj-tpu`), the trainer
`scripts/w17_tpu_train.py`, tests `tests/test_w17_tpu.py` (4 pass). Built notebooks: `dist/kaggle/w17/`.

    python scripts/make_w17_tpu.py validate                       # builds all jobs, checks the author pins, compiles
    python scripts/make_w17_tpu.py push --job tpu-probe --wait --fetch [--retry-busy-s 1800]
    python scripts/make_w17_tpu.py fetch --job tpu-probe --version-tag v1    # dist/kaggle/output/w17-tpu-probe_v1
    # only after main's go:
    python scripts/make_w17_tpu.py push --job gine-fullhj-tpu --allow-train --wait --fetch

Rules that apply to every push:
- Check `python scripts/kaggle_quota.py` first. The account allows ONE batch TPU session and five CPU sessions; a push
  into a full slot is refused ("session count reached"), and `--retry-busy-s` retries every 300 s.
- Training kernels only may have internet on. Keep everything private. Slugs start with `w17-` (outside the casmi*
  GPU namespace). `wait` polls status every 300 s or more with single calls; `fetch` downloads only the small json
  files and the log, never the model or the cache.

To train another DreaMS-family variant on TPU:
1. Add a job to `JOBS` in `scripts/make_w17_tpu.py`: a new slug (`w17-...`, 50 characters at most), `accel` tpu,
   `mode` train, `val_fold` (-1 = full train, or 0 / 1 for a fold-honest model), a unique `out` directory name (it
   must not collide with dreams_gine_scorer / dreams_gine_fold1_scorer, which hj_cell prefers), a `version`, and a
   bank key starting with `dg` (hj_cell imports the DreaMS modules for `dg*` keys).
2. Seeds: add `"args": ["--seed", "<n>"]`. The seed drives the GINE initialisation, the batch stream, the
   augmentation and the in-sample monitor. Several seeds: one job per seed, run one after another (one TPU session at
   a time), or, if the probe's `w17_chips.json` shows 4 working chips, extend the trainer cell to start one trainer
   per chip with the `TPU_VISIBLE_CHIPS` environment of the chips cell (each about one core of work, about 16 GB HBM).
3. External data: the training data is whatever the author's prepare step writes to `/kaggle/working/dreams_gine_cache`
   (`molecules.parquet`, `spectra.parquet`, `mol_fp.u8`, `spec_x.f32`, `spec_meta.f32`, `meta_shapes.npy`). To add
   spectra, add a cell after `w17-prepare` that appends rows to those files in the same format (61 x 2 peaks with the
   precursor row first, the 4 meta values, adduct ids 0-16, identity fold, is_np) and rewrites `meta_shapes.npy`, then
   mount the data as a private dataset. Only host-approved, NIST-free sources (no NIST beyond GNPS-NIST14-MATCHES,
   never pc_src_mask). The trainer reads everything through these files, so it needs no change.
4. A different warm start: change `kernelDataSources` in `body()`; the prepare step finds the checkpoint by the path
   `dreams_v3_scorer/final_model.pt` under /kaggle/input.
5. Budget: set `timeout_s` (the session cap) about 1 h above the expected run and `budget_s` (the trainer's own stop,
   counted from the first cell) below it, so that SWA, export and the reload check always run before the cap.
6. Bank scoring of a finished model: `make_dg_train.bank_notebook({key: {"job": ..., "dir": <out>, "pin": sha256 of
   the fetched config.json, "tag": ...}})` in a CPU kernel with the bank-v1 kernel and dataset and our training kernel
   mounted (as `make_dg_train.bank_push` does), then `scripts/eval_dreams_bank.py ... --extra <hj_bank_scores.parquet>`.
   W12's rule (OWN_RULE: delta >= -0.002, 90% CI lower bound >= -0.010, npq >= -0.005 against dg0 + dg1) judges it;
   the row `w12_<key>+dg01_w05_mlock_q50_minus_robust` is the three-member mean (dg0 + dg1 + ours) against dg0 + dg1.

Open risks for the first real run:
- The Kaggle TPU image may lack torch_xla, or carry a torch whose torch_xla wheel is not on the libtpu index.
- Python version of the TPU image vs the RDKit 2026.3.3 wheel (the PyPI fallback needs internet, which these training
  kernels have).
- If optimizer scalars (learning rate, bias corrections) turn into graph constants in that torch_xla version, every
  step recompiles; the probe's compile counts show it. Fix: `torch_xla.amp.syncfree.AdamW` or `capturable=True`.
- Device memory: no gradient checkpointing; the graphormer bias input is (128, 61, 61, 980) floats, about 1.9 GB in
  fp32, well under the 16 GB per v3 core.
