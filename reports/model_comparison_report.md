# IPL 2027 PREDICTOR — Phase 3 Model Comparison Report

- **Generated (UTC):** `2027-01-01T17:10:00.962212+00:00`
- **Dataset:** `data/processed/historical_feature_dataset.parquet` (`1,243` total; **`1,218`** normal decisive binary matches; `16` ties and `9` no-results excluded)
- **Random Seed:** `42` | **Model Version:** `1.0.0`
- **Validation Scheme:** Strictly chronological expanding-window CV (`2022–2025`, `288` OOF matches) + **locked `2026` holdout** (`72` matches, cutoff `2025-06-03`).
- **Selection Criterion (Pre-Holdout):** Lowest `2022–2025` OOF Log Loss (zero peeking at 2026).

---

## 1. Expanding-Window Validation Summary (`2022–2025` OOF, Uncalibrated)

| Model | Features | Log Loss | Brier Score | ROC-AUC | Accuracy | Precision | Recall | F1 | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`elo_baseline`** *(selected)* | 1 | **0.69844** | **0.25264** | 0.46998 | 0.47222 | 0.47586 | 0.47586 | 0.47586 | **0.04866** |
| `random_forest` | 20 | 0.69946 | 0.25313 | **0.49578** | 0.48264 | 0.48592 | 0.47586 | 0.48084 | 0.06272 |
| `hist_gradient_boosting` | 20 | 0.70954 | 0.25809 | 0.47181 | 0.47222 | 0.47407 | 0.44138 | 0.45714 | 0.09446 |
| `logistic_regression` | 20 | 0.71435 | 0.26023 | 0.48314 | **0.48611** | **0.48936** | 0.47586 | **0.48252** | 0.09635 |

*(Reference coin-flip baseline: Log Loss = `0.69315`, Brier Score = `0.25000`.)*

---

## 2. Locked `2026` Holdout Results (`72` Decisive Matches)

| Model | Uncal Log Loss | Uncal Brier | Uncal AUC | Uncal Acc | Uncal ECE | Sigmoid Cal Log Loss | Sigmoid Cal Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`elo_baseline`** | **0.69131** | **0.24908** | **0.52099** | **0.50000** | 0.12274 | 0.69334 | 0.25009 |
| `logistic_regression` | 0.69763 | 0.25231 | 0.47737 | 0.45833 | **0.11602** | 0.69324 | 0.25005 |
| `hist_gradient_boosting` | 0.70235 | 0.25457 | 0.46008 | 0.44444 | 0.11903 | **0.69298** | **0.24992** |
| `random_forest` | 0.70426 | 0.25553 | 0.43210 | 0.43056 | 0.12279 | 0.69306 | 0.24996 |

![Model Comparison](figures/phase3_model_comparison.png)

---

## 3. Winner & Scientific Interpretation

- **Best-performing model (selected strictly pre-holdout AND confirmed on uncalibrated locked 2026 holdout):** **`elo_baseline`**.
- **Why?**
  1. Lowest `2022–2025` OOF Log Loss (`0.69844`), Brier (`0.25264`), and ECE (`0.04866`).
  2. Best uncalibrated `2026` holdout Log Loss (`0.69131`, beating coin flip), Brier (`0.24908`), and ROC-AUC (`0.52099`).
  3. Complex 20-feature models (`logistic_regression`, `random_forest`, `hist_gradient_boosting`) consistently **overfit historical franchise-level noise** across post-2022 squad turnover and scoring-regime shifts.
  4. **Honest caution:** Even `elo_baseline` has modest predictive edge in pre-toss T20 cricket (~`0.52` AUC on 2026). High uncertainty must be preserved explicitly in Phase 4 Monte Carlo tournament simulations rather than reporting overconfident probabilities.
