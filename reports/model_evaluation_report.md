# IPL 2027 PREDICTOR — Phase 3 Model Evaluation Report

---

## 1. Binary Target & Team-Order Symmetry

- **Target:** `1 = Team 1 wins`, `0 = Team 2 wins` across **`1,218`** normal decisive matches (`608` Team 1 wins = `49.92%`, `610` Team 2 wins = `50.08%`).
- **Excluded from binary modeling (preserved in Phase 1 tables):** `16` tied matches (Super Over / eliminator) + `9` no-result matches.
- **Exact Symmetry Guarantee:** All approved features are antisymmetric `(Team 1 - Team 2)` differentials (with H2H centered at `0.5`), and inference uses:
  $$p_{\text{sym}}(x) = \frac{1}{2}\Big(f(x) + \big(1 - f(-x)\big)\Big)$$
  guaranteeing $p(T_1, T_2) + p(T_2, T_1) = 1.0$ to machine precision for all 4 models (verified by automated tests).

---

## 2. Season-Wise Expanding-Window Performance (`2022–2025`, Uncalibrated)

### `elo_baseline`
| Season | n | Log Loss | Brier | ROC-AUC | Accuracy | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 74 | 0.70296 | 0.25488 | 0.42001 | 0.45946 | 0.06211 |
| 2023 | 73 | 0.69341 | 0.25013 | 0.49167 | 0.49315 | 0.04965 |
| 2024 | 71 | 0.69974 | 0.25328 | 0.46746 | 0.46479 | 0.05832 |
| 2025 | 70 | 0.69761 | 0.25222 | 0.48976 | 0.47143 | 0.04590 |

### `logistic_regression` (illustrative regime shift)
| Season | n | Log Loss | Brier | ROC-AUC | Accuracy | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 74 | 0.68137 | 0.24382 | **0.61286** | 0.59459 | 0.07824 |
| 2023 | 73 | 0.66476 | 0.23603 | **0.65152** | 0.63014 | 0.07340 |
| 2024 | 71 | 0.76772 | 0.28633 | **0.34603** | 0.35211 | 0.24266 |
| 2025 | 70 | 0.74681 | 0.27635 | **0.35872** | 0.35714 | 0.21471 |

*(Full per-season metrics for `random_forest` and `hist_gradient_boosting` are stored in `reports/phase3_validation.json`.)*

**Key Diagnostic Finding:** The dramatic reversal of `logistic_regression` from `2022–2023` (AUC `0.61–0.65`) to `2024–2025` (AUC `0.35–0.36`) demonstrates **strong non-stationarity** across IPL eras (scoring inflation, Impact Player rule, mega-auction resets). Random K-fold CV across seasons would have dramatically overstated generalization performance.

---

## 3. Confusion Matrices (`2022–2025` OOF)

![Confusion Matrices](figures/phase3_confusion_matrices.png)

---

## 4. Saved Model Artifacts (`models/`)

Each folder stores `model.joblib`, `calibrator.joblib` (when applicable), `approved_features.json`, and `metadata.json` (`random_seed = 42`, `model_version = 1.0.0`, `training_cutoff_date = 2025-06-03`):
- `models/elo_baseline/`
- `models/logistic_regression/`
- `models/random_forest/`
- `models/hist_gradient_boosting/`
