# Submissions

Every leaderboard submission, appended by `scripts/kaggle_submit.py` (public score filled in by
`scripts/kaggle_submit.py --status`). Rules (docs/RUNBOOK.md, standing orders): at least 55
minutes between submissions, at most 5 per UTC day, always check with `--check` first.
Times are UTC. "kernel" is `owner/slug vN` of the private inference notebook that was run.

| # | submitted (UTC) | kernel | config | local validation | message | status | public score | ref |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-11-20 19:08:04 | ograhulrajkumar/casmi-inference v2 | b0_npdb | n/a (no local validation yet) | b0_npdb: NP-tier prior baseline (WP4), casmi-inference v2 | COMPLETE | 0.154 | 58630976 |
| 2 | 2026-11-20 20:04:10 | ograhulrajkumar/casmi26-taeyangg4-0495-fork v1 | public_fork_taeyangg4_0495 | n/a (public fork) | Private fork of public taeyangg4 0.495 notebook, unchanged (base for fork-and-extend) | COMPLETE | 0.495 | 58633848 |
| 3 | 2026-11-20 22:02:22 | ograhulrajkumar/casmi-inference v3 | b1_library | v1 NP-OTHER worst-case blend 0.343; v2 P(A) pending R1 | b1: library match + NP/PubChem prior (WP8) | COMPLETE | 0.207 | 58637333 |
| 4 | 2026-11-27 18:39:13 | ograhulrajkumar/casmi26-koushikrudra-0510-kmax1-fork v1 | public_fork_koushikrudra_0510 | n/a (public fork, claimed 0.510) | Private fork of public koushikrudra 0.510 kmax1 notebook, unchanged (Track A base) | COMPLETE | 0.510 | 59014941 |
| 5 | 2026-11-27 23:34:55 | ograhulrajkumar/casmi-inference v4 | r1_ranker | P(A) 0.483 [0.466, 0.498] | R8: LambdaRank joint ranker (b1 + R3 priors + R7 fragments + R6 analogs), casmi-inference v4 | COMPLETE | 0.346 | 59023258 |
| 6 | 2026-11-28 00:56:25 | ograhulrajkumar/casmi26-a2-fork-merge v5 | a2_merge_rank2_t0.2 | sim central +0.018 (optimistic: C2-PC inflated); #5 d=0.72 | A2 v5: fork 0.510 kmax1 + R8 ranker top-1 inserted at rank 2 (p>=0.2) in the weak group; fork rank 1 unchanged | COMPLETE | 0.508 | 59027277 |
| 7 | 2026-12-07 03:06:53 | ograhulrajkumar/casmi26-kozykappa-0527-fork v1 | public_fork_kozykappa_0527 | n/a (public fork, page 0.527) | Private fork of public kozykappa 0.527 (e160 + analog N12), unchanged: new base | COMPLETE | 0.527 | 59471558 |
| 8 | 2026-12-07 04:02:17 | ograhulrajkumar/casmi26-0527-va-insert v1 | va_insert_rank2_nseeds | C3h top-1 0.206 (n_seeds) | 0.527 fork + VA family-completion insert at rank 2 in the weak group (n_seeds order, no threshold); probe arm 1 of 3 | COMPLETE | 0.524 | 59473578 |
| 9 | 2026-12-07 05:11:49 | ograhulrajkumar/casmi26-0527-va-insert-c2 v1 | va_insert_control2 | n/a (control) | Control for #8: methane at rank 2 on exactly the molecules #8 changes (measures displacement cost) | COMPLETE | 0.524 | 59475880 |
| 10 | 2026-12-07 06:08:57 | ograhulrajkumar/casmi26-0527-va-joint v1 | va_joint_rank2_p010 | C3h top-1 0.280 (joint) | 0.527 fork + VA insert at rank 2 in the weak group, window ranked by the joint score (family + encoder), insert when p >= 0.10 | COMPLETE | 0.527 | 59477939 |
| 11 | 2026-12-07 07:04:54 | ograhulrajkumar/casmi26-0527-rrf-nw v1 | rrf_w4a_k10_w1 | n/a (board arm) | 0.527 fork + W4-a list-wide RRF (k=10) with the fork's own scorers on non-weak, non-library lists; leader changes only on family agreement at base rank 2-3 | COMPLETE | 0.523 | 59480158 |
| 12 | 2026-12-08 00:03:56 | ograhulrajkumar/casmi26-0527-swap v1 | swap_a | bank +0.0025 vs fork (arm a unanimous swap) | 0527 + sanpier rank-1 swap (ICE-blind, 4-of-4, cap 15) | COMPLETE | 0.531 | 59515979 |
| 13 | 2026-12-08 00:04:06 | ograhulrajkumar/casmi26-0527-swap-fix v1 | swap_fix_1234 | n/a (commit smoke: valid, 1/400 lists differ from swap v1) | 0527 swap + bug-fix bundle: dual-sync sign, ExtLib -2H2O/-H2O-H adducts, metric-key dedup, unconditional pre-UNIQ snapshot | COMPLETE | 0.531 | 59516006 |
| 14 | 2026-12-08 00:04:15 | ograhulrajkumar/casmi26-0527-swap-b v1 | swap_ab | bank: arm b adds 6-of-6 cap 10 on top of arm a | 0527 + sanpier swap arms a+b (b: 6-of-6, cap 10) | COMPLETE | 0.531 | 59516030 |
| 15 | 2026-12-08 00:21:00 | ograhulrajkumar/casmi26-0527-swap-dreams v1 | swap_dreams_w05_mlock50 | bank v1: +0.0174 vs stock-GL control [+0.0074,+0.0275], +0.0419 vs fork | 0527 + swap + DreaMS-GINE RRF W0.5 margin-lock q0.5 | COMPLETE | 0.509 | 59517135 |
| 16 | 2026-12-08 00:33:22 | ograhulrajkumar/casmi26-0527-dreams-swapb-last v1 | swap_dreams_w05_mlock50_libtail_swapblast | bank v1: +0.0119 vs swap-dreams [+0.005,+0.020], +0.0539 vs fork | 0527 + swap + DreaMS RRF + LIB-TAIL + swap-b last | COMPLETE | 0.513 | 59517768 |
