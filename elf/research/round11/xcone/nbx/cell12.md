## 5. Ideas we tried that found `0`

All runs below were tested on the converged public frontier (`125,068` at the time of testing) before settling on the two passes above:

| Idea | Scope | Wins | Observation |
|---|---|---:|---|
| Strict local Horner-3 (`|N| < |Rm|`, no cross-cone check) | 1,000 puzzles (62 s, 24 threads) | 0 | Missed `scored_0799` because the local replacement is cost-neutral (`+5 / -5`) before pruning `192,838` |
| Exact-division quotient bridge `T = (Q +- r) / D` | 1,000 puzzles | 0 | High-bit exact quotients rarely match existing pool divisors directly |
| Full-$S_1$ product near-miss + $D_2$ residual (`|N| < mffc`) | 1,000 puzzles | 0 | Single-cone product near-misses are already saturated by `triwalk` and GPU D2 passes |
| Hot outer multiplier $A \in C_{\text{hot}}$ + depth-2 residual | 1,000 puzzles (12 s, 24 threads) | 0 | Needed the hot bridge on the inner factor $B$ inside $A(r_1 \pm BC)$ |
| High-rebuild `triwalk` (`--rb 0.85 --deep 0.40`, `maxRm=10`) | 27 puzzles (top-20 OLS + 7 compact 40b) | 0 | Short single-notebook plateau walks stall without longer restarts |
| Direct scheduling of Viktor's fixed 258-step V-sets (`0774`, `0450`) | 4 seeds × (`all` + `ridge`) | 0 | Both fixed sets stayed at peak 49–50 (`min overflow 7..8`); changing the value set was required |
