# IPL 2027 PREDICTOR — Phase 8 Model Comparison (Models A–G)

| Model | OOF 2022–25 Log Loss | Locked 2026 Log Loss | Locked 2026 AUC | 2026 Bootstrap 95% AUC CI |
| --- | ---: | ---: | ---: | :---: |
| **`A_elo_baseline`** *(default)* | 0.69844 | **0.69131** | **0.5210** | `[0.341, 0.621]` |
| `B_franchise_lr` | 0.71435 | 0.69763 | 0.4774 | — |
| `C_squad_only` | 0.68973 | 0.69740 | 0.4444 | `[0.302, 0.592]` |
| `D_elo_plus_squad` | 0.69050 | 0.69802 | 0.4280 | `[0.288, 0.577]` |
| `E_random_forest` | 0.69084 | 0.69542 | 0.5029 | `[0.357, 0.641]` |
| `F_hist_gradient_boosting` | **0.68930** | 0.69634 | 0.4955 | `[0.350, 0.638]` |
| `G_conservative_ensemble` (50/50 Elo+Squad) | 0.69169 | 0.69544 | 0.4370 | `[0.295, 0.587]` |

**Key Finding:** `F_hist_gradient_boosting` (`0.68930`) and `C_squad_only` (`0.68973`) achieved the best `2022–2025` OOF Log Loss, while `A_elo_baseline` achieved the best locked `2026` Log Loss (`0.69131`) and AUC (`0.5210`). Because all 2026 bootstrap CIs overlap heavily, `A_elo_baseline` is retained as the conservative default.
