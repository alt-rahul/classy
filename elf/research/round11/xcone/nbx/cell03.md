## 2. Which puzzles still have slack

Fitting a linear model $L \approx c_0 + c_T T + c_S S + c_B (\sum b_t - B T)$ within each dense-random bit bucket (`40b`, `50b`, `60b`) gives $R^2 \in [0.96, 0.99]$ and splits the remaining work into two regimes:

- **Positive OLS residuals (`L - L_hat >= +2.0`, 32 puzzles):** puzzles that sit noticeably above the trend line for their target count and bit-width, such as `scored_0799` (`+2.14`). These are the candidates we pass to the cross-cone search in Section 3.
- **The 48-register wall:** all **58 / 58 (100%)** dense-random 60-bit puzzles hit `peak_live == 48`. Puzzles like `scored_0774` (`-0.78`, already below the OLS line) are blocked by register pressure rather than missing a shorter target chain.
