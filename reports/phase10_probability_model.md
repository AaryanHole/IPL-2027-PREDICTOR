# Phase 10 — Dynamic In-Match Win Probability Model

Trained chronologically on regular decisive IPL ball-by-ball states from `data/processed/deliveries.parquet` (strictly separating pre/in-match state from match winner; `<=2021` train, `2022–2025` validation, locked `2026` holdout).

## Model Comparison

| Model | Val 2022–25 Log Loss | Val AUC | Val Brier | 2026 Holdout Log Loss | 2026 Holdout AUC | 2026 Holdout Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_heuristic` | `0.63746` | `0.7231` | `0.21971` | `0.61228` | `0.7682` | `0.21122` |
| **`logistic_regression` (selected)** | **`0.53108`** | **`0.8018`** | **`0.18116`** | **`0.53040`** | **`0.8028`** | **`0.18212`** |
| `hist_gradient_boosting` | `0.53202` | `0.8035` | `0.18068` | `0.58047` | `0.7755` | `0.19887` |

Selection criterion: lowest validation (`2022–2025`) Log Loss. The locked `2026` holdout was not used for tuning or selection. Regularized `logistic_regression` generalizes better on `2026` than `hist_gradient_boosting` (`0.53040` vs `0.58047` Log Loss).

Probabilities are bounded to `[0, 1]` and enforce exact team-order symmetry (`P(team1) + P(team2) = 1.0`).
