## 1. Verifier and baseline (125,063)

Every candidate program is checked against the exact calculator rules: 48 registers, starting values in `0..k-1`, positive integer results `<= value_limit`, exact division, every target hit at least once, length `<= 4,096`, JSON cell `<= 131,072` bytes. Peak register pressure is tracked per register-resident instance (so an evicted and recomputed value like `63,814` in `scored_0470` does not double-count across the gap).
