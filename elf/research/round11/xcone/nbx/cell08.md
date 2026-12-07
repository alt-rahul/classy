## 4. Packing Viktor's `scored_0774` into 48 registers (`259 -> 258`)

In [two free points — fit it into 48 registers](https://www.kaggle.com/code/viktorbarbarich/two-free-points-fit-it-into-48-registers), Viktor Barbarich shared two 258-step DAGs (`scored_0774` at 49 registers, `scored_0450` at 50) that are one instruction shorter than the public 259-step programs, noting: *"if you can put those 258 steps (or any other 258 that make the same targets) into 48 registers, the two points are yours."*

Re-ordering Viktor's fixed 258-step value set for `scored_0774` alone stayed stuck at `peak = 49` (`23` steps above 48) across multiple schedulers and seeds. Instead, we move laterally across equal-length (`|V| = 258`) value sets using Ross Wade's **Theorem-5 bit-parallel Knaster-Tarski removability**:

- Swell the set with up to `16` cross-linked spare values from $P_1(V)$ plus small private-cone rebuilds.
- Compute exact acyclic removability $\rho[u]$ for all $N \le 384$ nodes simultaneously with 6-word bitsets (bit $j$ set iff $u$ remains derivable without node $j$), then greedily collapse back to `|V| = 258`.
- Feed the resulting diverse 258-step basins into a ridge-guided 48-register scheduler.

Below we run a 4-second live demo of the Theorem-5 basin hopper on Viktor's public `scored_0774` seed, then replay and verify the 258-step, 48-register program found by that pipeline (stored in plain text below rather than re-running a longer stochastic packing loop on every notebook commit).
