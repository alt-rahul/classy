## 3. Cost-neutral rewrites that prune elsewhere (`scored_0799: 218 -> 217`)

Drop a target $T$'s exclusive cone (its MFFC, of size $m$) and call the remaining values $K$. Standard cone-rewrite searches ask for a replacement of size $< m$. On the `125,063` frontier, strictly shorter single-cone Horner-3 rewrites return `0 / 1,000`.

A **same-size** replacement ($|N| = m$) can still save an instruction globally if at least one new intermediate $B \in N$ creates a second arithmetic triple in $K$ and allows triple-closure pruning to drop some unrelated helper whose critical-consumer count falls from `1 -> 0`. A necessary condition for $B \in D_1(K)$ to do that is:

$$B \in C_{\text{hot}}(K) = \{ w \in D_1(K) : \operatorname{cnt}_K(w) \ge 2 \}$$

where $\operatorname{cnt}_K(w)$ is the number of distinct triples over $K$ containing $w$. Because $|C_{\text{hot}}(K)| \approx 1{,}150$ (roughly 2% of $|D_1(K)| \approx 60{,}000$), anchoring 3-stage Horner factorizations

$$T = r_0 \pm A \cdot (r_1 \pm B \cdot C), \qquad A, r_0, r_1 \in K,\; B \in C_{\text{hot}}(K),\; C \in K \cup D_1(K)$$

cuts the exact modular search by $>50\times$. Below we compile `cascade_horner3_standalone.cpp` and run it live on the 32 OLS-flagged puzzles (`exc >= +2.0`) in a few seconds. (We also ran the same binary across all 1,000 puzzles in ~143 s on Kaggle CPU; `scored_0799` is the only hit.)
