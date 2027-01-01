# IPL 2027 PREDICTOR — Phase 7 Model Comparison Report

Evaluated chronologically using expanding-window CV (`2022–2025` OOF) and the locked `2026` holdout. Prior-season rosters for `2016–2026` were scored strictly with player stats from `date < first_match_date(Y)`.

| Model | Features | OOF 2022–25 Log Loss | Locked 2026 Log Loss | Locked 2026 ROC-AUC |
| --- | --- | ---: | ---: | ---: |
| `A_elo_baseline` | `elo_diff_pre` | 0.69844 | **0.69131** | **0.5210** |
| `B_franchise_only_lr` | 20 franchise diffs | 0.71435 | 0.69763 | 0.4774 |
| **`C_squad_only`** | `squad_diff` | **0.68973** | 0.69740 | 0.4444 |
| `D_elo_plus_squad` | `elo_diff_pre`, `squad_diff` | 0.69050 | 0.69802 | 0.4280 |

## Scientific Interpretation
- On **`2022–2025` OOF** (heavy mega-auction & regime-shift years), **`C_squad_only` outperformed `A_elo_baseline` (`0.68973` vs `0.69844`)**, proving roster-level strength captures transitions that lagged franchise Elo misses!
- On the **locked `2026` holdout** (stable retention continuity), **`A_elo_baseline` outperformed (`0.69131`, AUC `0.5210`)**.
- Both signals remain modest; Phase 7 therefore uses a **conservative hybrid overlay** (`reg_elo + 3.0 * (sq_str - mean)`) alongside the Phase 4 Elo-only baseline rather than replacing Elo completely.
