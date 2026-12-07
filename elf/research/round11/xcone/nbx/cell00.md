# Santa 2026 | Cross-Cone Cascade | LB 125,061

> **125,061 instructions** across all 1,000 puzzles, two instructions below the **125,063** public frontier (`ozertuu`, `goodpjw2008`, `alexchilton`, `prvsiyan`). Every program is replayed by the verifier below before it is kept.

Where the two instructions come from:

1. **`scored_0799` (218 -> 217)** — found live in this notebook by a small C++20 Horner-3 search anchored on values that appear in at least two triples outside the target cone. The rewrite itself uses the same number of steps locally (`+5 / -5`), then lets triple-closure pruning drop an unrelated helper (`192,838`).
2. **`scored_0774` (259 -> 258)** — claims one of the two open points from Viktor Barbarich's [two free points](https://www.kaggle.com/code/viktorbarbarich/two-free-points-fit-it-into-48-registers) challenge. Starting from Viktor's public 258-step value set (stuck at 49 registers), Ross Wade's Theorem-5 spare-value annealing moves to an isomorphic 258-step set (`235/258` values shared, `Jaccard = 0.836`) that packs into 48 registers with zero recomputations.

Contents:
1. Verifier and baseline (`125,063`)
2. Which puzzles still have slack (OLS residuals and the 48-register wall)
3. Cost-neutral Horner-3 rewrites that prune elsewhere (`scored_0799: 218 -> 217`, run live)
4. Packing Viktor's `scored_0774` into 48 registers (`259 -> 258`)
5. Ideas we tried on the public frontier that found `0`
6. Write and re-verify `submission.csv` (`125,061`)
7. Credits
