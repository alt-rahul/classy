"""Run configuration: every tunable of the pipeline with its default (PLAN.md section 7).

Rules:
- Modules read tunables from the ``Config`` passed to them and never keep their own
  copy of a default listed here. Section numbers in comments refer to docs/PLAN.md.
- A YAML file in ``configs/`` overrides fields by name (flat keys). Unknown keys and
  wrong types are errors, so a typo cannot silently fall back to a default.
- ``Config`` is frozen: derive variants with ``cfg.replace(field=value)``.
- To add a tunable, append a field to the section that owns it (with the plan section
  in a comment). Do not rename or remove fields other modules use.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

__all__ = ["Config", "load_config", "save_config"]


@dataclass(frozen=True)
class Config:
    # --- General, determinism (7) ---------------------------------------------------
    seed: int = 20261118
    n_jobs: int = 4                          # worker processes / threads for heavy steps
    batch_molecules: int = 50                # molecules per inference batch (risk 14)
    pipeline_stages: tuple = ("mass", "pool", "features", "score", "assemble")  # WP4: stage order (7)
    pipeline_plugins: tuple = ()             # WP4: modules imported before a run; they register stages
    submission_tag: str = ""                 # WP4: predict.py default name submissions/YYYYMMDD_<tag>.csv

    # --- Neutral mass and tolerances (3.2, 3.3) --------------------------------------
    mass_tol_ppm: float = 10.0               # window: |m - M| <= max(ppm * M * 1e-6, min_da)
    mass_tol_min_da: float = 0.002
    mass_tol_wide_ppm: float = 20.0          # retry / padding window (4.8, risk 11)
    mass_cluster_ppm: float = 15.0           # linkage for clustering per-spectrum M (3.2)
    frag_tol_same_da: float = 0.01           # fragment matching, timsTOF vs timsTOF
    frag_tol_cross_da: float = 0.02          # fragment matching across instruments

    # --- Candidate databases (2.2, 2.3) -----------------------------------------------
    db_mass_min: float = 100.0
    db_mass_max: float = 1300.0
    db_elements: tuple = ("C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I")
    db_min_carbons: int = 3
    db_tiers: tuple = ("np", "pubchem")      # tiers queried at lookup ("with/without PubChem")

    # --- Spectrum preprocessing (4.1) -------------------------------------------------
    clean_max_above_precursor_da: float = 2.0   # drop peaks with m/z > precursor + this
    keep_precursor: bool = False             # False: exclude the precursor window below
    precursor_window_low_da: float = 0.5     # excluded window [prec - low, prec + high]
    precursor_window_high_da: float = 2.0
    intensity_floor: float = 0.005           # relative to base peak (0.5 percent)
    top_n_peaks: int = 100
    intensity_transform: str = "sqrt"        # "sqrt" or "none"
    consensus_merge_da: float = 0.01         # merge tolerance for consensus spectra
    min_peaks: int = 5                       # min peaks after cleaning (training filter 4.4)

    # --- Library matching and similarity (4.2, WP5) -----------------------------------
    entropy_weighted: bool = True            # ms_entropy weighted entropy similarity (Li 2021)
    lib_min_peaks: int = 1                   # library keeps spectra with >= this many clean peaks
    lib_build_batch_rows: int = 20000        # rows per streamed parquet batch in Library.build
    # WP8 additions (4.2; casmi.libmatch, the "lib" pipeline stage)
    lib_dir: str = ""                        # library directory; "" = paths.PROCESSED/library, relative = under PROCESSED
    lib_mass_tol_ppm: float = 10.0           # LIB candidate window (min width mass_tol_min_da)
    lib_sim: str = "cos_max"                 # lib_best_cos source: cos_max | ent_max | cons_cos | max_cos_cons | mean_cos_ent | graded

    # --- Analog search (4.3) ----------------------------------------------------------
    analog_bin_da: float = 0.05
    analog_coarse_top: int = 200             # exact modified cosine on this many coarse hits
    analog_top_k: int = 20
    analog_max_mz: float = 2000.0            # binned range (Da) of fragment and loss channels
    analog_unique_structures: bool = True    # open search keeps the best consensus per structure

    # --- Fingerprints (4.4) -----------------------------------------------------------
    fp_morgan_bits: int = 4096
    fp_morgan_radius: int = 2
    fp_use_maccs: bool = True                # append 167 MACCS keys
    fp_prob_min: float = 0.01                # clip for the Bernoulli log-likelihood
    fp_prob_max: float = 0.99
    fp_inchi_roundtrip: bool = True          # fingerprints on chem.fp_mol (std_mol + InChI round trip)

    # --- Fingerprint model (4.4) ------------------------------------------------------
    fpm_mz_bin_da: float = 0.1
    fpm_mz_max: float = 1300.0
    fpm_nl_max: float = 700.0
    fpm_hidden: int = 1024
    fpm_meta_hidden: int = 64
    fpm_n_blocks: int = 2
    fpm_dropout: float = 0.1
    fpm_pos_weight_max: float = 10.0         # per-bit positive weights clipped to [1, max]
    fpm_cosine_loss_weight: float = 0.5
    fpm_lr: float = 1e-3
    fpm_batch_size: int = 512
    fpm_threads: int = 3
    fpm_hours: float = 4.0                   # wall budget, 3 to 5 hours
    fpm_max_precursor_error_ppm: float = 20.0   # label-quality filter
    fpm_test_like_weight: float = 2.0        # test adduct and timsTOF spectra
    fpm_aug_peak_drop: float = 0.1
    fpm_aug_intensity_sigma: float = 0.3
    fpm_aug_noise_peaks_max: int = 10
    fpm_aug_noise_int_min: float = 0.005
    fpm_aug_noise_int_max: float = 0.02
    fpm_aug_consensus_prob: float = 0.3
    fpm_bpi_log_min: float = 3.0             # molecule-level weight: clip(log10 bpi) / 3
    fpm_bpi_log_max: float = 6.0
    # WP9 additions (4.4; values not fixed by the plan are marked "initial")
    fpm_mass_min: float = 100.0              # training filter on label mass (4.4)
    fpm_mass_max: float = 1300.0
    fpm_aug_consensus_members_max: int = 3   # consensus of 2 to this many spectra (4.4)
    fpm_aug_noise_mz_min: float = 20.0       # noise peaks m/z lower bound (test starts at 20)
    fpm_weight_decay: float = 0.01           # AdamW (initial: torch default)
    fpm_warmup_steps: int = 500              # linear LR warm-up (initial)
    fpm_lr_min_frac: float = 0.0             # cosine decays to lr * this
    fpm_epoch_size: int = 0                  # spectra drawn per epoch; 0 = n training spectra
    fpm_checkpoint_minutes: float = 20.0     # checkpoint (and validation) interval
    fpm_log_every_steps: int = 100           # loss-curve row interval
    fpm_bf16: bool = False                   # bfloat16 autocast for the matmuls (AMX CPUs)
    fpm_sparse_embedding: bool = False       # sparse embedding grads + SparseAdam for it
    fpm_fused_adamw: bool = True             # torch fused AdamW kernel (same maths, faster)
    fpm_prefetch: bool = True                # build the next batch in a background thread
    fpm_val_max_spectra: int = 4096          # holdout spectra monitored during training
    fpm_calib_l2: float = 1.0                # per-bit Platt scaling ridge toward identity
    fpm_calib_max_spectra_per_molecule: int = 16   # holdout queries per molecule (5.2)

    # --- Pool and ranker (4.5) --------------------------------------------------------
    pool_cap: int = 30000
    rank_neg_per_group: int = 2000
    rank_keep_top_fp: int = 200
    rank_n_trees: int = 500                  # 300 to 800
    rank_lr: float = 0.05
    rank_num_leaves: int = 31
    rank_min_data_in_leaf: int = 50
    rank_feature_fraction: float = 0.8
    rank_truncation_level: int = 25
    rank_class_weights: tuple = (0.4, 0.4, 0.2)   # group weights for C1 / C2 / C3
    rank_use_count_priors: bool = True       # False: the no-count-priors variant (5.6)

    # --- Deterministic fallback fusion (4.6) ------------------------------------------
    fusion_lib_cos_min: float = 0.7
    fusion_lib_min_matched: int = 4
    fusion_prior_coef: float = 0.1           # x log1p(pubmed_count)
    fusion_prior_cap: float = 0.3
    fusion_gen_factor: float = 0.5
    # Baseline 0 prior (fusion.prior_score, WP4): monotone weighted sum, weights >= 0.
    # NP-tier and LIB rows: the first seven; PubChem-only rows: the last two.
    fusion_w_np_sources: float = 1.0         # x number of NP sources (coconut, npatlas, lotus, pubchemlite)
    fusion_w_annotation: float = 0.5         # x coconut_annotation_level (0 to 5, missing 0)
    fusion_w_literature: float = 1.0         # x log1p(max(pubmed_count, pmid_count) + n_citations)
    fusion_w_organisms: float = 0.5          # x log1p(n_organisms)
    fusion_w_patents: float = 0.1            # x log1p(patent_count)
    fusion_w_anno_types: float = 0.5         # x log1p(anno_type_count)
    fusion_w_collections: float = 0.25       # x log1p(n_collections)
    fusion_w_pmid: float = 1.0               # PubChem-only: x log1p(pmid_count)
    fusion_w_n_cids: float = 0.25            # PubChem-only: x log1p(n_cids)
    # WP8 additions (4.6; off by default so other fusion users keep the plan rules)
    fusion_lib_weak: bool = False            # rule 1b: LIB below rule 1 but meaningful similarity
    fusion_lib_weak_cos_min: float = 0.5     # rule 1b: lib_best_cos >= this ...
    fusion_lib_weak_min_matched: int = 2     # ... and lib_n_matched >= this: 2 + cap + (1 - cap) x cos
    fusion_lib_demote: bool = False          # LIB with a measured similarity below the next value ...
    fusion_lib_demote_cos_max: float = 0.2   # ... drops below every NP-tier candidate (score = factor x z)
    fusion_lib_demote_factor: float = 1.0
    fusion_lib_weak_additive: bool = False   # rule 1b as rule 2 score + weight x clip((cos - weak_cos_min) / (1 - weak_cos_min), 0, 1)
    fusion_lib_weak_weight: float = 1.0

    # --- Formula enumeration (3.4) ----------------------------------------------------
    formula_hc_min: float = 0.2
    formula_hc_max: float = 3.1
    formula_nc_max: float = 1.3
    formula_oc_max: float = 1.2
    formula_p_max: int = 2
    formula_s_max: int = 3
    formula_halogen_max: int = 4
    formula_c_min: int = 1                   # WP12: at least this many carbons (>= 1 always)
    formula_expl_max: int = 2000             # WP12: formulas per molecule that get expl_frac
    formula_strict_tol_da: float = 0.002     # WP12: expl_frac_strict tolerance, max(da, ppm)
    formula_strict_tol_ppm: float = 10.0

    # --- Class 3 generator (4.7) ------------------------------------------------------
    gen_enabled: bool = True
    gen_n_formulas: int = 3
    gen_formula_min_prob: float = 0.05
    gen_n_analog_seeds: int = 20
    gen_n_db_seeds: int = 50
    gen_max_edits: int = 2
    gen_max_products: int = 3000
    gen_skip_lib_cos: float = 0.9
    gen_max_raw_per_seed: int = 3000         # WP12: two-edit raw products explored per seed
    gen_inverse_pairs: bool = False          # WP12: allow two edits whose deltas cancel
    gen_move_second: bool = False            # WP12: allow a zero-delta move as second edit

    # --- Final list assembly (4.8, risk 13) -------------------------------------------
    top_k: int = 25
    mkey_timeout_s: float = 10.0             # not fixed by the plan; initial guess
    mkey_cache: bool = True                  # WP4: read/write the disk mkey cache at inference
    assemble_mkey_margin: int = 5            # WP4: candidates keyed per round beyond those still needed
    pad_nearest_n: int = 100                 # WP4: NP-tier rows nearest in mass used as last padding

    # --- Validation (5) ---------------------------------------------------------------
    val_n_folds: int = 5
    val_n_syn_tims: int = 3000
    val_n_np_other: int = 3000
    val_max_spectra_per_molecule: int = 16
    val_min_base_peak_intensity: float = 1000.0
    val_c3_max_mkey: int = 5000              # above this, mkey only for Tanimoto >= min
    val_c3_tanimoto_min: float = 0.5
    val_blend_mixes: tuple = ((0.5, 0.3, 0.2), (0.3, 0.5, 0.2), (0.2, 0.4, 0.4),
                              (0.34, 0.33, 0.33))
    val_bootstrap_ci: float = 0.9
    val_bootstrap_n: int = 1000              # not fixed by the plan
    # WP7 additions (5.2; values not fixed by the plan are marked "initial")
    val_syn_np_fraction: float = 0.5         # SYN-TIMS share picked by highest NP-likeness
    val_target_mass_min: float = 157.0       # hidden test mass range and median (COMPETITION.md)
    val_target_mass_median: float = 348.0
    val_target_mass_max: float = 1159.0
    val_np_other_libs: tuple = ("riken", "gnps", "msdial", "massbank", "mona")
    val_np_other_min_spectra: int = 2        # query-usable test-adduct spectra in the query library
    val_np_other_mass_match: bool = True     # initial: NP-OTHER also follows the mass target (risk 17)
    val_query_max_abs_ppm: float = 20.0      # initial: organisers' precursor cut (set from DATA_AUDIT)
    val_query_peak_cut_da: float = 2.0       # test cleaning: drop peaks above precursor + this
    # R1 additions (ROADMAP 2: protocol v2, LB-proxy, class-mix probes; casmi.validation v2)
    val_v2_mixes: tuple = (("A", 0.17, 0.30, 0.15, 0.38), ("B", 0.16, 0.24, 0.12, 0.48),
                           ("C", 0.22, 0.36, 0.17, 0.25))   # name, pi C1, C2-NP, C2-PC, C3h (2.4)
    val_v2_board_b0: float = 0.154           # public score of b0 (NP-tier prior): calibrates w_obs (2.3.5)
    val_v2_alpha_max: float = 1.5            # w_obs = (1 + pmid_count) ** -alpha, alpha in [0, this]
    val_v2_c3h_tanimoto: float = 0.75        # C3h: Morgan-2 Tanimoto to the truth at or above this is removed
    val_v2_c3h_pubchem_ppm: float = 25.0     # C3h PubChem-only neighbours: rows within truth mass +- this
    val_v2_fast_sizes: tuple = (("NP-TIMS", 0), ("NP-OTHER", 750), ("SYN-TIMS", 500),
                                ("C2-ZEN", 300))          # fast panel per set (0 = all; 2.3.6)
    val_v2_pmid_edges: tuple = (1, 10, 100, 1000)   # pmid bins of the fast-panel strata (lower edges)
    val_v2_store_keep: int = 300             # stored pools: PubChem-only rows kept per molecule (top by score)
    val_v2_blind_mz: tuple = (50.5, 61.5, 72.5, 83.5, 94.5)   # blind audit spectrum (mass defect 0.5:
    val_v2_blind_int: tuple = (1.0, 0.8, 0.6, 0.4, 0.2)       # matches no real fragment)
    val_v2_adopt_gain: float = 0.005         # adoption: P(A) gain with paired 90 % interval above 0 (2.4)
    val_v2_board_se: float = 0.03            # class-mix probes: board standard error per probe (2.6)
    probe_rule: str = ""                     # probe submissions (2.6, casmi.probes): "" off | lib_hits | np_only | pubchem_only | novel
    probe_lib_cos_min: float = 0.7           # lib_hits probe: lib_best_cos at or above this ...
    probe_lib_min_matched: int = 4           # ... and lib_n_matched at or above this

    # --- Contrastive transformer encoder (RESEARCH.md roadmap item 1; casmi.encoder) ----
    # Architecture (saved with the checkpoint as EncoderSpec; these are the defaults).
    enc_d_model: int = 512
    enc_n_layers: int = 6
    enc_n_heads: int = 8
    enc_d_ff: int = 2048
    enc_dropout: float = 0.1
    enc_n_freq: int = 64                     # Fourier features per scalar (sin + cos each)
    enc_lambda_min: float = 0.01             # shortest Fourier wavelength (Da)
    enc_lambda_max: float = 2000.0           # longest Fourier wavelength (Da)
    enc_max_tokens: int = 150                # peak tokens per query (most intense over members)
    enc_max_members: int = 4                 # spectra merged into one query (1 to this)
    enc_max_peaks: int = 100                 # peaks read per member spectrum (= top_n_peaks)
    enc_emb_dim: int = 512                   # contrastive embedding width
    enc_tower_hidden: int = 1024             # molecule tower hidden width
    # Bundle (scripts/build_encoder_bundle.py)
    enc_neg_window_ppm: float = 10.0         # same-mass negative window (min width mass_tol_min_da)
    enc_neg_max: int = 256                   # stored negatives per structure (subsampled above)
    enc_neg_min: int = 16                    # topped up with nearest-mass candidates below
    enc_lib_shares: tuple = (("enveda-180", 0.20), ("pluskal_ms2", 0.12), ("gnps", 0.20),
                             ("riken", 0.135), ("mona", 0.10), ("massbank", 0.065),
                             ("msdial", 0.07), ("spectraverse", 0.07))   # sample share per library; rest pro rata n_groups^0.75
    # Training (scripts/train_encoder.py)
    enc_batch_size: int = 256
    enc_n_neg: int = 48                      # sampled same-mass negatives per query (+ in-batch)
    enc_lr: float = 3e-4
    enc_lr_min_frac: float = 0.02            # cosine (in wall time) decays to lr * this
    enc_weight_decay: float = 0.05
    enc_warmup_steps: int = 1000
    enc_grad_clip: float = 1.0
    enc_hours: float = 4.0                   # wall budget for the training loop
    enc_temperature: float = 0.05            # initial InfoNCE temperature (learned)
    enc_focal_gamma: float = 2.0
    enc_fp_loss_scale: float = 64.0          # fingerprint loss = sum over bits / this, mean over batch
    enc_k_probs: tuple = (0.35, 0.25, 0.2, 0.2)   # P(query merges k = 1..4 spectra)
    enc_aug_peak_drop: float = 0.1
    enc_aug_intensity_sigma: float = 0.25
    enc_aug_mz_ppm: float = 3.0
    enc_aug_noise_prob: float = 0.5          # per member spectrum
    enc_aug_noise_max: int = 8
    enc_aug_noise_int_min: float = 0.005
    enc_aug_noise_int_max: float = 0.03
    enc_eval_every_min: float = 30.0         # class 2 evaluation and checkpoint interval
    enc_log_every_steps: int = 100
    enc_query_mode: str = "all"              # inference aggregation: all | groups | singles
    enc_model_path: str = ""                 # pipeline stage "encoder": checkpoint, relative = under MODELS
    enc_device: str = "cpu"                  # pipeline stage "encoder": torch device
    enc_batch_queries: int = 256             # queries per forward pass at inference
    enc_pos_mz_offset_da: float = 0.000548   # subtracted from positive-mode fragment m/z of enc_offset_libs (bundle only; R7: one electron mass high, test corrected)
    enc_offset_libs: tuple = ("enveda-180", "enveda-np-examples")
    # R4 resume (2026-11-27): inference-time instrument token and the feature stage.
    enc_infer_instrument: str = "tta"        # "" = as measured | a family name (qtof, orbitrap, other) | "tta" = mean over qtof, orbitrap, other (E1: the timstof token carries the enveda-180 synthetic prior; NP-TIMS C2 0.44 -> 0.53)
    enc_cos_score: str = "fpcos"             # score behind feature enc_cos: fpcos (fingerprint-probability cosine) | con (contrastive tower cosine)
    enc_time_budget_s: float = 900.0         # stage "encoder": wall budget; molecules not reached keep NaN features
    enc_cand_batch: int = 16384              # candidates per tower / scoring batch
    enc_aug_inst_drop: float = 0.0           # training: P(instrument token -> "other") per query (E1 run 2)
    enc_train_lib_shares: tuple = ()         # training: replace the bundle's group weights with these library shares (() = keep)

    # --- MetFrag-lite fragment features (ROADMAP R7; casmi.fragments) -----------------
    frag_top_k: int = 100                    # candidates per molecule that get fragment features
    frag_rank_col: str = "score"             # pool column choosing the top K (absent: fusion.fuse)
    frag_max_cuts: int = 2                   # bond disconnections per fragment (1 or 2)
    frag_max_pairs: int = 20000              # above this many bond pairs only 1 cut is enumerated
    frag_tol_da: float = 0.005               # fragment m/z tolerance (Da) ...
    frag_tol_ppm: float = 0.0                # ... or this many ppm of the m/z, whichever is larger
    frag_h_shift_min: int = -2               # hydrogen shifts applied to neutral fragments
    frag_h_shift_max: int = 3
    frag_w_two: float = 0.6                  # credit of a peak explained only by two acyclic cuts
    frag_w_ring: float = 0.6                 # credit of a ring cleavage (two bonds of one ring system)
    frag_mz_offset_pos_da: float = 0.0       # subtracted from positive-mode fragment m/z before matching
    frag_mz_offset_neg_da: float = 0.0       # same for negative mode (R7 calibration, docs/EXPERIMENTS.md)
    frag_cache_dir: str = ""                 # "" = PROCESSED/cache/fragments, "none" = memory only
    frag_n_jobs: int = 1                     # processes for the fragments stage (0 = n_jobs)

    # --- External spectral libraries (ROADMAP R2; casmi.extlib, scripts/build_extlib.py) ----
    extlib_max_abs_ppm: float = 20.0         # precursor vs structure + adduct
    extlib_min_peaks: int = 3                # peaks left after spectra.clean
    extlib_dup_cos: float = 0.99             # near-identical spectra (same ik14 and adduct)
    extlib_dup_tol_da: float = 0.01          # fragment tolerance of that cosine
    extlib_calib_precision: float = 0.95     # rank-1 precision target of the per-source thresholds
    extlib_calib_max_molecules: int = 1500   # timsTOF query molecules per source for calibration
    extlib_calib_min_hits: int = 20          # fewest accepted queries for a threshold to count
    extlib_calib_max_absent: int = 6000      # truth-absent timsTOF query molecules per source (gate false-positive rate)
    extlib_calib_min_present: int = 100      # fewer truth-present queries: the source gets no gate
    # stage lib_ext (casmi.libmatch, appended by R2): external spectra as LIB candidates
    extlib_lib_dir: str = "extlib/library"   # external library index; relative = under PROCESSED
    # per source (name, cos, min matched): gate from build_extlib.py --stage calibrate (95 percent
    # rank-1 precision at the natural presence rate); sources without a row never pass
    extlib_thresholds: tuple = (("gnps", 0.95, 2), ("mona", 0.94, 4), ("msnlib", 0.95, 2))
    extlib_promote: bool = True              # gate passed: rule 1 (3 + cos) in the fallback fusion
    extlib_fail_mode: str = "cap"            # gate missed: "cap" = cosine counts below rule 1 (1b, demotion); "train" = as a train pair; "none" = ignored

    # --- Analog evidence features (ROADMAP R6; casmi.analogs) -------------------------
    analog_feat_top_k: int = 50              # analog hits per molecule that feed the features
    analog_feat_coarse_top: int = 500        # open-index shortlist rescored by modified cosine
    analog_feat_power: float = 4.0           # hit weight = modified cosine ** power (public 3 to 4)
    analog_feat_min_matched: int = 3         # hits with fewer matched peaks are dropped
    analog_feat_min_sim: float = 0.0         # hits below this modified cosine are dropped
    analog_feat_max_dm_da: float = 0.0       # |M - hit mass| limit in Da (0 = whole library; public 200)
    analog_feat_delta_tol_da: float = 0.01   # query-vs-hit mass difference matching an edit delta
    analog_feat_close_tanimoto: float = 0.6  # Tanimoto counted as a close hit (an_n_close)
    analog_feat_struct_top_k: int = 100      # candidates per molecule with scaffold / substructure features (0 = all)
    analog_feat_struct_hits: int = 20        # best hits used for the scaffold / substructure features
    analog_feat_rank_col: str = "score"      # pool column choosing the struct top K (absent: fusion.fuse)
    analog_feat_fp_path: str = ""            # optional precomputed hit fingerprints: <x>.npy + <x>_ik14.parquet ("" = on the fly)
    analog_feat_n_jobs: int = 1              # processes for candidate fingerprints (0 = n_jobs)

    # --- Virtual-analog tier (ROADMAP R13; casmi.va, scripts/build_va.py) --------------
    va_mass_min: float = 100.0               # products kept with mono_mass in [min, max] Da
    va_mass_max: float = 1300.0
    va_seed_max_heavy: int = 120             # seeds with more heavy atoms are skipped
    va_seed_time_s: float = 60.0             # rules stop on a seed after this many seconds
    va_exclude_libs: tuple = ("enveda-180", "drug_plus")  # train seeds need spectra outside these
    va_gen_n_seeds: int = 20                 # best seeds that get the on-demand second edit (GEN)

    # --- Kaggle inference guards (ROADMAP R9; casmi.guards, the inference notebook) -----
    # Only active under casmi.guards.run / supervise (the Kaggle notebook); other runs ignore them.
    guard_stage_budget_s: float = 20.0       # per stage: cumulative seconds per molecule before it trips (0 = off)
    guard_stage_budgets: tuple = ()          # per-stage overrides, "name=seconds per molecule" (e.g. "lib=5")
    guard_stage_grace_s: float = 600.0       # added to every stage budget (warm-up, numba compilation)
    guard_soft_deadline_s: float = 10800.0   # after notebook start: optional stages skipped, fast core stages
    guard_hard_deadline_s: float = 23400.0   # main pipeline process killed; its finished batches are kept
    guard_fallback_deadline_s: float = 28800.0  # fallback run for missing molecules killed (Kaggle limit 9 h)
    guard_fallback_config: str = "b0_npdb"   # configs/<name>.yaml for molecules the main run did not finish

    # --- Candidate table, PubChem shortlist, feature store (ROADMAP R5; casmi.features) ----
    # Shortlist (stage "r5_pool"): LIB, NP-tier, VA and GEN rows are always kept; PubChem-only
    # rows are kept when they pass any "criterion:n" of r5_pc_keep (top n of the molecule's
    # full PubChem-only pool by that criterion). Criteria: enc (encoder score, skipped while
    # absent), prior_fm (documentation prior within the top formula group), doc (documentation
    # prior), an1_max / an1_wmax / an1_wmean (pass-1 analog Tanimoto on fast fingerprints).
    # Never by library similarity.
    r5_pc_keep: tuple = ("enc:300", "prior_fm:100", "doc:50", "an1_max:150", "an1_wmean:150")
    r5_formula_top: int = 3                  # top formulas by explained intensity = "top group" ...
    r5_formula_gap: float = 0.05             # ... plus every formula within this of the best
    r5_va_keep: int = 0                      # VA-tier rows kept per molecule by pass-1 score (0 = all)
    r5_enc_scores_dir: str = "encoder"       # validation: PROCESSED/<this>/scores_<cell>.parquet joined when present ("" = off)
    r5_store_float32: bool = True            # feature tables: numeric features as float32
    r5_encoder: bool = False                 # r5_pool scores enc_cos (fpcos) / enc_ll (bern) itself with the cfg.enc_model_path encoder
    r5_enc_fast_fp: bool = True              # ... on the pass-1 fingerprints (non-NP rows unstandardised); False: chem.fp_mol for them

    # --- Joint ranker (ROADMAP R8; casmi.ranker, scripts/train_ranker.py, stage "rank") ---
    rank_model_dir: str = "ranker/v1"        # stage "rank": model directory, relative = under MODELS
    rank_groups: tuple = ("b1", "priors", "formula", "fragments", "analogs", "encoder", "context")
    rank_mix: str = "A"                      # group weights: this mix's cell shares x w_obs x w_fast
    rank_pc_weight_cap: float = 0.15         # C2-PC (synthetic) groups carry at most this share
    rank_c1o_share: float = 0.5              # share of the C1 weight carried by NP-OTHER C1 (C1o)
    rank_n_seeds: int = 5                    # seed bag for the final model
    rank_threads: int = 1                    # LightGBM threads (1: OpenMP spinning makes 3 threads 9x slower on a loaded machine)
    rank_min_sum_hessian: float = 1e-3
    rank_lambda_l2: float = 1.0
    rank_monotone_priors: bool = True        # +1 monotone constraints on raw count priors
    rank_gate: bool = True                   # rank-1 gate: the base ranker's leader unless the full margin is large
    rank_gate_groups: tuple = ("b1", "priors", "analogs", "encoder")   # base ranker features (robust)
    rank_gate_precision: float = 0.6         # replacements must be right at least this often (out of fold)
    rank_gate_threshold: float = 0.0         # fitted value (written to the model's meta by train_ranker.py)
    rank_train_keep: tuple = ("b1_score:60", "an1_tan_wmean:30", "frag_score:30", "doc:20")  # training rows per group: top k by each column ...
    rank_train_random: int = 40              # ... plus this many other rows drawn per group (hash of seed, group, ik14); 0 = all rows
    rank_max_bin: int = 63                   # LightGBM histogram bins
    rank_lib_twin_cos: float = 0.0           # stage rank: LIB rows with lib_best_cos >= this ... (0 = off)
    rank_lib_twin_min_matched: int = 8       # ... and lib_n_matched >= this go to the top (near-identical library spectrum)

    # --- Forward MS/MS model (FABLE_INTEL_1207 X3; casmi.fwdmodel, scripts/train_fwdmodel.py) ---
    fwd_model_path: str = "fwd/v1/fwd_model.npz"   # relative = under MODELS
    fwd_n_bins: int = 1500                   # nominal-mass bins (m/z / fwd_bin_scale, rounded)
    fwd_bin_scale: float = 1.0005            # removes the typical organic mass defect per Da
    fwd_fp_bits: int = 4096                  # Morgan count fingerprint of chem.fp_mol
    fwd_fp_radius: int = 2
    fwd_hidden: int = 1536
    fwd_blocks: int = 4
    fwd_meta_hidden: int = 128
    fwd_dropout: float = 0.2
    fwd_sigma_da: float = 0.01               # scoring: defect kernel width in Da (0 = binned cosine)
    fwd_inst: str = "measured"               # scoring: instrument input ("measured" or a family name)
    fwd_device: str = "auto"                 # cuda when available, else numpy on CPU
    fwd_batch: int = 4096                    # pairs per forward batch (CPU: at most 512)
    fwd_time_budget_s: float = 600.0         # score_lists: stop (NaN) after this many seconds
    fwd_train_lib_shares: tuple = (("enveda-180", 0.30), ("gnps", 0.18), ("riken", 0.12),
                                   ("pluskal_ms2", 0.10), ("mona", 0.08), ("msdial", 0.06),
                                   ("massbank", 0.06), ("spectraverse", 0.06),
                                   ("drug_plus", 0.03), ("masaryk", 0.01))
    fwd_train_np_boost: float = 1.5          # sampling weight factor for NP-tier structures
    fwd_train_batch: int = 1024
    fwd_train_lr: float = 1e-3
    fwd_train_wd: float = 0.01
    fwd_train_minutes: float = 40.0          # schedule length is fixed from the speed of the first 300 steps
    fwd_train_max_steps: int = 60000
    fwd_train_warmup: int = 1000
    fwd_defect_weight: float = 0.5           # loss weight of the defect Huber term (unit 0.01 Da)
    fwd_val_mod: int = 50                    # structures with hash % mod == 0: monitoring only
    fwd_train_threads: int = 0               # CPU training: torch threads (0 = torch default)

    def __post_init__(self) -> None:
        for f in dataclasses.fields(self):
            value = _coerce(f.name, f.default, getattr(self, f.name))
            object.__setattr__(self, f.name, value)

    def replace(self, **changes: Any) -> "Config":
        """Copy with some fields changed (validated like a YAML override)."""
        _check_keys(changes)
        return dataclasses.replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        """Plain dict with lists instead of tuples (YAML/JSON friendly)."""
        return {f.name: _to_plain(getattr(self, f.name)) for f in dataclasses.fields(self)}

    def overrides(self) -> dict[str, Any]:
        """Fields that differ from the defaults, for logs and docs/EXPERIMENTS.md."""
        return {f.name: _to_plain(getattr(self, f.name))
                for f in dataclasses.fields(self) if getattr(self, f.name) != f.default}


_FIELD_NAMES = frozenset(f.name for f in dataclasses.fields(Config))


def _check_keys(keys: Mapping[str, Any]) -> None:
    unknown = sorted(set(keys) - _FIELD_NAMES)
    if unknown:
        raise KeyError(f"unknown config key(s): {unknown}")


def _to_tuple(value: Any) -> Any:
    if isinstance(value, (list, tuple)):
        return tuple(_to_tuple(v) for v in value)
    return value


def _to_plain(value: Any) -> Any:
    if isinstance(value, (list, tuple)):
        return [_to_plain(v) for v in value]
    return value


def _coerce(name: str, default: Any, value: Any) -> Any:
    """Check ``value`` against the type of the field default; int -> float, list -> tuple."""
    def bad() -> TypeError:
        return TypeError(f"config key {name!r}: expected {type(default).__name__}, "
                         f"got {type(value).__name__} ({value!r})")

    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise bad()
        return value
    if isinstance(default, int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise bad()
        return value
    if isinstance(default, float):
        if isinstance(value, str):  # PyYAML reads "1e-3" (no dot) as a string
            try:
                return float(value)
            except ValueError:
                raise bad() from None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise bad()
        return float(value)
    if isinstance(default, str):
        if not isinstance(value, str):
            raise bad()
        return value
    if isinstance(default, tuple):
        if not isinstance(value, (list, tuple)):
            raise bad()
        return _to_tuple(value)
    return value


def load_config(path: str | Path | None = None) -> Config:
    """Defaults overridden by the YAML mapping in ``path`` (None or empty file: defaults)."""
    if path is None:
        return Config()
    import yaml  # lazy: keeps `import casmi` free of optional imports

    text = Path(path).read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise TypeError(f"{path}: top level must be a mapping, got {type(data).__name__}")
    _check_keys(data)
    return Config(**data)


def save_config(cfg: Config, path: str | Path) -> Path:
    """Write the full config as YAML (e.g. models/config_final.yaml for Kaggle)."""
    import yaml

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(cfg.to_dict(), sort_keys=False), encoding="utf-8")
    return p
