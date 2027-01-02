# Phase 20 — Reproducibility Audit: Phase 18 vs Phase 19 Discrepancy

## Exact Numbers on Identical Evaluation Set (`n = 288`, `2022–2025` OOF)
- **Phase 18 `elo_baseline` (LogReg-damped):** Log Loss **`0.69840`**, `mean |p - 0.5| = 0.02074`
- **Phase 19 default raw Elo (`K=20, reg=0.25`):** Log Loss **`0.70882`**, `mean |p - 0.5| = 0.04732`
- **Canonical parquet `team1_elo_expected` (raw):** Log Loss **`0.71198`**

## Root Cause
Phase 18 fitted a regularized `LogisticRegression(C=0.5)` slope on `elo_diff_pre` using antisymmetric augmentation, shrinking probabilities toward `0.50` (`mean |p - 0.5| = 0.021`). Phase 19 used the undamped chess formula (`1 / (1 + 10^((r2 - r1)/400))`), producing **2.3× larger probability swings** (`0.047`) that incurred higher Log Loss during high-variance mega-auction seasons.
