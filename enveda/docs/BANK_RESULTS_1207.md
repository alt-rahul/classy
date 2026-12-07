Bank `v1` run `casmi26-0527-bank-v1_v1`, base `submission_pre_rrf.csv`: 400 molecules (lists 400; weak 268, nonweak 79, lib 53, ICE-blind 21), e160 status 'applied'. Fork MRR@25 0.6028, top-1 0.515, recall@25 0.792.
- note: library_max as e160 uses it (frozen evidence max LIB_MAX) from bank_dump.json
- note: weak flags from the kernel dump (268); recomputed 268, agree on 400 of 400 lists
- note: npq split: top quarter by NP_Score (>= -1.01, n 100; median of all -1.46, of npq -0.71)

Candidate recall (share of truths):

| split | n | final_mrr | final_r1 | final_25 | pre_overlay_25 | pre_overlay_any | scorers_top25 | frozen_pool | any_layer |
|---|---|---|---|---|---|---|---|---|---|
| all | 400 | 0.603 | 0.515 | 0.792 | 0.792 | 0.792 | 0.792 | 0.800 | 0.807 |
| weak | 268 | 0.663 | 0.575 | 0.836 | 0.836 | 0.836 | 0.836 | 0.847 | 0.851 |
| nonweak | 79 | 0.614 | 0.519 | 0.861 | 0.861 | 0.861 | 0.861 | 0.873 | 0.873 |
| lib | 53 | 0.283 | 0.207 | 0.472 | 0.472 | 0.472 | 0.472 | 0.453 | 0.491 |
| ice_blind | 21 | 0.287 | 0.143 | 0.619 | 0.619 | 0.619 | 0.619 | 0.619 | 0.619 |
| ice_covered | 379 | 0.620 | 0.536 | 0.802 | 0.802 | 0.802 | 0.802 | 0.810 | 0.818 |
| npq | 100 | 0.539 | 0.450 | 0.750 | 0.750 | 0.750 | 0.750 | 0.760 | 0.770 |

Per layer file (all molecules):

| file | MRR | top-1 | in 25 |
|---|---|---|---|
| bank_lists_final.csv | 0.6048 | 0.520 | 0.792 |
| bank_lists_fork.csv | 0.6028 | 0.515 | 0.792 |
| bank_lists_nlc.csv | 0.6023 | 0.515 | 0.792 |
| submission.csv | 0.6048 | 0.520 | 0.792 |
| submission_before_agree.csv | 0.5948 | 0.515 | 0.792 |
| submission_before_mass_lead.csv | 0.5087 | 0.388 | 0.800 |
| submission_before_vt.csv | 0.6051 | 0.515 | 0.790 |
| submission_pre_apex_extlib.csv | 0.5330 | 0.390 | 0.800 |
| submission_pre_aprior.csv | 0.5348 | 0.390 | 0.790 |
| submission_pre_c2probe.csv | 0.6023 | 0.515 | 0.792 |
| submission_pre_dualsync.csv | 0.5354 | 0.390 | 0.800 |
| submission_pre_e160.csv | 0.5948 | 0.515 | 0.792 |
| submission_pre_e180x.csv | 0.5115 | 0.365 | 0.790 |
| submission_pre_fr325.csv | 0.5242 | 0.390 | 0.790 |
| submission_pre_n1c.csv | 0.5112 | 0.393 | 0.800 |
| submission_pre_n1c_dl1.csv | 0.5112 | 0.390 | 0.800 |
| submission_pre_nlc.csv | 0.6028 | 0.515 | 0.792 |
| submission_pre_npf.csv | 0.5115 | 0.365 | 0.790 |
| submission_pre_npx.csv | 0.5379 | 0.390 | 0.790 |
| submission_pre_overlay.csv | 0.5948 | 0.515 | 0.792 |
| submission_pre_p5tail.csv | 0.5330 | 0.390 | 0.800 |
| submission_pre_strat.csv | 0.6000 | 0.507 | 0.792 |
| submission_pre_uniq.csv | 0.5379 | 0.390 | 0.790 |

Arms against the fork (all molecules; CI = paired bootstrap 90%; precision = gained / (gained + lost), Wilson 90%; verdict GATE = delta >= +0.005 with CI above 0, KILL = CI below 0):

| arm | dMRR | 90% CI | MRR | changed | r1 changed | gained | lost | precision | verdict |
|---|---|---|---|---|---|---|---|---|---|
| nlc | -0.0006 | [-0.0015, +0.0002] | 0.6023 | 53 | 0 | 0 | 0 | - | neg |
| wtr | +0.0113 | [+0.0069, +0.0161] | 0.6141 | 268 | 0 | 0 | 0 | - | GATE |
| nlc+wtr | +0.0111 | [+0.0067, +0.0158] | 0.6139 | 283 | 0 | 0 | 0 | - | GATE |
| swap_a15 | +0.0025 | [-0.0008, +0.0067] | 0.6053 | 12 | 12 | 2 | 0 | 1.00 [0.42, 1.00] | flat |
| swap_a25 | +0.0025 | [-0.0008, +0.0067] | 0.6053 | 12 | 12 | 2 | 0 | 1.00 [0.42, 1.00] | flat |
| swap_ab | +0.0124 | [+0.0051, +0.0209] | 0.6153 | 27 | 27 | 9 | 0 | 1.00 [0.77, 1.00] | GATE |
| nlc+swap_a15 | +0.0019 | [-0.0014, +0.0062] | 0.6048 | 65 | 12 | 2 | 0 | 1.00 [0.42, 1.00] | flat |
| arb_k5 | +0.0037 | [+0.0000, +0.0088] | 0.6066 | 10 | 10 | 4 | 1 | 0.80 [0.43, 0.95] | flat |
| arb_k5_lm065 | +0.0112 | [+0.0063, +0.0175] | 0.6141 | 15 | 15 | 9 | 0 | 1.00 [0.77, 1.00] | GATE |
| arb_k5_lm065_nocap | +0.0125 | [+0.0063, +0.0200] | 0.6153 | 22 | 22 | 11 | 1 | 0.92 [0.70, 0.98] | GATE |
| swap_a15+arb_k5 | +0.0062 | [+0.0008, +0.0124] | 0.6090 | 22 | 22 | 6 | 1 | 0.86 [0.55, 0.97] | GATE |
| w4a | +0.0157 | [+0.0087, +0.0235] | 0.6186 | 79 | 9 | 6 | 1 | 0.86 [0.55, 0.97] | GATE |
| w4b | +0.0249 | [+0.0134, +0.0371] | 0.6277 | 79 | 32 | 15 | 3 | 0.83 [0.65, 0.93] | GATE |
| ltr_lgbm | +0.0918 | [+0.0683, +0.1158] | 0.6946 | 400 | 154 | 62 | 19 | 0.77 [0.68, 0.83] | GATE |
| ltr_lgbm_lock | +0.0343 | [+0.0260, +0.0427] | 0.6372 | 400 | 0 | 0 | 0 | - | GATE |
| ltr_lgbm_nonlib | +0.0813 | [+0.0592, +0.1037] | 0.6841 | 347 | 118 | 56 | 17 | 0.77 [0.68, 0.84] | GATE |
| ltr_plr | +0.0957 | [+0.0757, +0.1157] | 0.6986 | 400 | 112 | 51 | 4 | 0.93 [0.85, 0.97] | GATE |
| ltr_plr_lock | +0.0351 | [+0.0272, +0.0431] | 0.6379 | 400 | 0 | 0 | 0 | - | GATE |
| ltr_plr_nonlib | +0.0827 | [+0.0643, +0.1019] | 0.6856 | 347 | 86 | 45 | 4 | 0.92 [0.83, 0.96] | GATE |

Splits (dMRR over the split's molecules, rank-1 truths +gained/-lost):

| arm | weak (n 268) | nonweak (n 79) | lib (n 53) | ice_blind (n 21) | ice_covered (n 379) | npq (n 100) |
|---|---|---|---|---|---|---|
| nlc | -0.0005 (+0/-0) | -0.0010 (+0/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | -0.0006 (+0/-0) | +0.0000 (+0/-0) |
| wtr | +0.0168 (+0/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0119 (+0/-0) | +0.0019 (+0/-0) |
| nlc+wtr | +0.0168 (+0/-0) | -0.0010 (+0/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0117 (+0/-0) | +0.0019 (+0/-0) |
| swap_a15 | +0.0000 (+0/-0) | +0.0124 (+2/-0) | +0.0000 (+0/-0) | +0.0468 (+2/-0) | +0.0000 (+0/-0) | +0.0120 (+2/-0) |
| swap_a25 | +0.0000 (+0/-0) | +0.0124 (+2/-0) | +0.0000 (+0/-0) | +0.0468 (+2/-0) | +0.0000 (+0/-0) | +0.0120 (+2/-0) |
| swap_ab | +0.0096 (+5/-0) | +0.0303 (+4/-0) | +0.0000 (+0/-0) | +0.0468 (+2/-0) | +0.0105 (+7/-0) | +0.0230 (+4/-0) |
| nlc+swap_a15 | -0.0005 (+0/-0) | +0.0114 (+2/-0) | +0.0000 (+0/-0) | +0.0468 (+2/-0) | -0.0006 (+0/-0) | +0.0120 (+2/-0) |
| arb_k5 | +0.0037 (+3/-1) | +0.0063 (+1/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0040 (+4/-1) | +0.0000 (+0/-0) |
| arb_k5_lm065 | +0.0149 (+8/-0) | +0.0063 (+1/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0119 (+9/-0) | +0.0050 (+1/-0) |
| arb_k5_lm065_nocap | +0.0168 (+10/-1) | +0.0063 (+1/-0) | +0.0000 (+0/-0) | +0.0000 (+0/-0) | +0.0132 (+11/-1) | +0.0050 (+1/-0) |
| swap_a15+arb_k5 | +0.0037 (+3/-1) | +0.0188 (+3/-0) | +0.0000 (+0/-0) | +0.0468 (+2/-0) | +0.0040 (+4/-1) | +0.0120 (+2/-0) |
| w4a | +0.0000 (+0/-0) | +0.0795 (+6/-1) | +0.0000 (+0/-0) | +0.0860 (+1/-0) | +0.0118 (+5/-1) | +0.0217 (+2/-1) |
| w4b | +0.0000 (+0/-0) | +0.1259 (+15/-3) | +0.0000 (+0/-0) | +0.2169 (+6/-0) | +0.0142 (+9/-3) | +0.0417 (+7/-2) |
| ltr_lgbm | +0.0785 (+40/-15) | +0.1450 (+16/-2) | +0.0794 (+6/-2) | +0.2130 (+6/-0) | +0.0851 (+56/-19) | +0.0948 (+16/-4) |
| ltr_lgbm_lock | +0.0301 (+0/-0) | +0.0536 (+0/-0) | +0.0266 (+0/-0) | +0.0598 (+0/-0) | +0.0329 (+0/-0) | +0.0332 (+0/-0) |
| ltr_lgbm_nonlib | +0.0785 (+40/-15) | +0.1450 (+16/-2) | +0.0000 (+0/-0) | +0.2130 (+6/-0) | +0.0740 (+50/-17) | +0.0764 (+14/-4) |
| ltr_plr | +0.0809 (+30/-3) | +0.1446 (+15/-1) | +0.0979 (+6/-0) | +0.1788 (+5/-0) | +0.0911 (+46/-4) | +0.1050 (+15/-2) |
| ltr_plr_lock | +0.0284 (+0/-0) | +0.0584 (+0/-0) | +0.0344 (+0/-0) | +0.0574 (+0/-0) | +0.0338 (+0/-0) | +0.0386 (+0/-0) |
| ltr_plr_nonlib | +0.0809 (+30/-3) | +0.1446 (+15/-1) | +0.0000 (+0/-0) | +0.1788 (+5/-0) | +0.0774 (+40/-4) | +0.0962 (+15/-2) |

Split deltas with paired bootstrap 90% CI and verdict (npq = top quarter by NP_Score):

| arm | npq (n 100) | weak (n 268) | nonweak (n 79) | lib (n 53) | ice_blind (n 21) |
|---|---|---|---|---|---|
| nlc | +0.0000 [+0.0000, +0.0000] flat | -0.0005 [-0.0019, +0.0004] neg | -0.0010 [-0.0032, +0.0000] neg | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| wtr | +0.0019 [-0.0012, +0.0055] flat | +0.0168 [+0.0103, +0.0237] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| nlc+wtr | +0.0019 [-0.0012, +0.0055] flat | +0.0168 [+0.0103, +0.0237] GATE | -0.0010 [-0.0032, +0.0000] neg | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| swap_a15 | +0.0120 [-0.0005, +0.0295] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0124 [-0.0040, +0.0331] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0468 [-0.0151, +0.1262] flat |
| swap_a25 | +0.0120 [-0.0005, +0.0295] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0124 [-0.0040, +0.0331] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0468 [-0.0151, +0.1262] flat |
| swap_ab | +0.0230 [+0.0042, +0.0460] GATE | +0.0096 [+0.0019, +0.0187] GATE | +0.0303 [+0.0044, +0.0605] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.0468 [-0.0151, +0.1262] flat |
| nlc+swap_a15 | +0.0120 [-0.0005, +0.0295] flat | -0.0005 [-0.0019, +0.0004] neg | +0.0114 [-0.0051, +0.0321] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0468 [-0.0151, +0.1262] flat |
| arb_k5 | +0.0000 [+0.0000, +0.0000] flat | +0.0037 [-0.0019, +0.0093] flat | +0.0063 [+0.0000, +0.0190] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| arb_k5_lm065 | +0.0050 [+0.0000, +0.0150] flat | +0.0149 [+0.0075, +0.0243] GATE | +0.0063 [+0.0000, +0.0190] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| arb_k5_lm065_nocap | +0.0050 [+0.0000, +0.0150] flat | +0.0168 [+0.0075, +0.0261] GATE | +0.0063 [+0.0000, +0.0190] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0000 [+0.0000, +0.0000] inert |
| swap_a15+arb_k5 | +0.0120 [-0.0005, +0.0295] flat | +0.0037 [-0.0019, +0.0093] flat | +0.0188 [-0.0013, +0.0422] flat | +0.0000 [+0.0000, +0.0000] inert | +0.0468 [-0.0151, +0.1262] flat |
| w4a | +0.0217 [+0.0039, +0.0412] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.0795 [+0.0445, +0.1164] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.0860 [+0.0357, +0.1389] GATE |
| w4b | +0.0417 [+0.0102, +0.0765] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.1259 [+0.0684, +0.1840] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.2169 [+0.1138, +0.3254] GATE |
| ltr_lgbm | +0.0948 [+0.0477, +0.1451] GATE | +0.0785 [+0.0503, +0.1069] GATE | +0.1450 [+0.0882, +0.2018] GATE | +0.0794 [+0.0193, +0.1423] GATE | +0.2130 [+0.1177, +0.3161] GATE |
| ltr_lgbm_lock | +0.0332 [+0.0168, +0.0515] GATE | +0.0301 [+0.0209, +0.0397] GATE | +0.0536 [+0.0348, +0.0734] GATE | +0.0266 [+0.0019, +0.0527] GATE | +0.0598 [+0.0257, +0.0966] GATE |
| ltr_lgbm_nonlib | +0.0764 [+0.0322, +0.1233] GATE | +0.0785 [+0.0503, +0.1069] GATE | +0.1450 [+0.0882, +0.2018] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.2130 [+0.1177, +0.3161] GATE |
| ltr_plr | +0.1050 [+0.0611, +0.1504] GATE | +0.0809 [+0.0591, +0.1027] GATE | +0.1446 [+0.0880, +0.2019] GATE | +0.0979 [+0.0481, +0.1520] GATE | +0.1788 [+0.0873, +0.2818] GATE |
| ltr_plr_lock | +0.0386 [+0.0214, +0.0571] GATE | +0.0284 [+0.0199, +0.0369] GATE | +0.0584 [+0.0383, +0.0796] GATE | +0.0344 [+0.0092, +0.0602] GATE | +0.0574 [+0.0251, +0.0931] GATE |
| ltr_plr_nonlib | +0.0962 [+0.0529, +0.1412] GATE | +0.0809 [+0.0591, +0.1027] GATE | +0.1446 [+0.0880, +0.2019] GATE | +0.0000 [+0.0000, +0.0000] inert | +0.1788 [+0.0873, +0.2818] GATE |

Learned reranker, MRR delta per CV repeat (fold assignment): ltr_lgbm [0.09177, 0.0984, 0.10106]; ltr_lgbm_lock [0.03432, 0.03423, 0.0356]; ltr_lgbm_nonlib [0.08125, 0.08722, 0.09137]; ltr_plr [0.09571, 0.09483, 0.09741]; ltr_plr_lock [0.03508, 0.035, 0.03501]; ltr_plr_nonlib [0.08274, 0.08186, 0.08431]
Full-fit models in `dist/kaggle/output/casmi26-0527-bank-v1_v1/ltr` ({'ltr_lgbm.txt': 136558, 'ltr_plr.json': 2591}); LightGBM top gain: v10_rank 8555.05, v9_rank 4158.8, v10_dlead 2251.14, v11_dlead 1154.84, pos 941.84, v10_z 510.58, v9_dlead 418.53, v11_raw 315.81

Gate statistics (swap: sanpier cell 41 verbatim (sha256 d89dd2323e1c1b3e)):

- swap_a15: {"swap_a": {"lists": 21, "with_isomer": 20, "eligible": 12, "no_agreement": 8, "lib_guarded": 1, "fired": 12, "cap": 15}}
- swap_a25: {"swap_a": {"lists": 21, "with_isomer": 20, "eligible": 12, "no_agreement": 8, "lib_guarded": 1, "fired": 12, "cap": 25}}
- swap_ab: {"swap_a": {"lists": 21, "with_isomer": 20, "eligible": 12, "no_agreement": 8, "lib_guarded": 1, "fired": 12, "cap": 15}, "swap_b": {"lists": 379, "with_isomer": 320, "eligible": 49, "no_agreement": 271, "lib_guarded": 52, "no_isomer": 7, "fired": 15, "cap": 15}}
- nlc+swap_a15: {"swap_a": {"lists": 21, "with_isomer": 20, "eligible": 12, "no_agreement": 8, "lib_guarded": 1, "fired": 12, "cap": 15}}
- arb_k5: {"arb": {"lists": 400, "scope_skipped": 21, "lib_skipped": 250, "short": 0, "too_few_active": 0, "no_vote": 119, "fam_veto": 0, "eligible": 10, "fired": 10, "cap": 15}}
- arb_k5_lm065: {"arb": {"lists": 400, "scope_skipped": 21, "lib_skipped": 137, "short": 0, "too_few_active": 0, "no_vote": 220, "fam_veto": 0, "eligible": 22, "fired": 15, "cap": 15}}
- arb_k5_lm065_nocap: {"arb": {"lists": 400, "scope_skipped": 21, "lib_skipped": 137, "short": 0, "too_few_active": 0, "no_vote": 220, "fam_veto": 0, "eligible": 22, "fired": 22, "cap": null}}
- swap_a15+arb_k5: {"swap_a": {"lists": 21, "with_isomer": 20, "eligible": 12, "no_agreement": 8, "lib_guarded": 1, "fired": 12, "cap": 15}, "arb": {"lists": 400, "scope_skipped": 21, "lib_skipped": 250, "short": 0, "too_few_active": 0, "no_vote": 119, "fam_veto": 0, "eligible": 10, "fired": 10, "cap": 15}}

Offline arms against the kernel's own lists (fidelity): {"nlc": {"file": "bank_lists_nlc.csv", "lists": 400, "identical": 400, "differ": []}, "nlc+swap_a15": {"file": "bank_lists_final.csv", "lists": 400, "identical": 400, "differ": []}, "swap_eligible": {"impl": "sanpier cell 41 verbatim (sha256 d89dd2323e1c1b3e)", "a": {"kernel": 12, "offline": 12, "both": 12}, "b": {"kernel": 49, "offline": 49, "both": 49}}, "weak_group": {"kernel": 268, "recomputed": 268, "both": 268}, "nlc_gate": {"kernel": 143, "offline": 143, "both": 143}}

Stage times, top 12 of 45 (total 4.95 h): cell 8: # Upstream V66AG code cell 8, stored losslessly to fit the source-size 11485 s; cell 32: # Upstream V66AG code cell 31, stored losslessly to fit the source-siz 2514 s; cell 35: # Cell 36: e160_0524_strat_k1_6p_h1n1 — Exact 0.524 Vanilla FC + AN2 + 1343 s; cell 17: # Upstream V66AG code cell 17, stored losslessly to fit the source-siz 1206 s; cell 31: import collections, json, math, os, time 443 s; cell 14: # Upstream V66AG code cell 14, stored losslessly to fit the source-siz 288 s; cell 19: # Upstream V66AG code cell 19, stored losslessly to fit the source-siz 114 s; cell 21: # Upstream V66AG code cell 21, stored losslessly to fit the source-siz 97 s; cell 22: # Upstream V66AG code cell 22, stored losslessly to fit the source-siz 82 s; cell 18: # Upstream V66AG code cell 18, stored losslessly to fit the source-siz 73 s; cell 16: # Upstream V66AG code cell 16, stored losslessly to fit the source-siz 63 s; cell 20: # Upstream V66AG code cell 20, stored losslessly to fit the source-siz 45 s

Caveat: bank v1 is drug-like (392 of 400 Enveda-180 structures, NP_Score median -1.46), unlike the natural-product-heavy test. A bank gain is a weed-out filter (kill when clearly negative), not a guarantee of a board gain.
