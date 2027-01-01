# IPL 2027 PREDICTOR — Phase 3 Probability Calibration Report

- **Calibration Evaluation Method:** Leave-One-Season-Out (LOSO) CV across validation seasons `2022–2025` **only** (`288` matches). The locked `2026` holdout was **never** accessed when fitting or selecting calibrators.
- **Symmetry:** Calibrators are applied symmetrically so $p(T_1, T_2) + p(T_2, T_1) = 1.0$.

---

## 1. LOSO Calibration Comparison (`2022–2025` OOF)

| Model | Method | Log Loss | Brier Score | ROC-AUC | ECE |
| --- | --- | ---: | ---: | ---: | ---: |
| `elo_baseline` | `none` | 0.69844 | 0.25264 | 0.46998 | 0.04866 |
| `elo_baseline` | **`sigmoid`** *(selected)* | *(see JSON)* | *(see JSON)* | *(see JSON)* | *(see JSON)* |
| `logistic_regression` | `none` | 0.71435 | 0.26023 | 0.48314 | 0.09635 |
| `logistic_regression` | **`sigmoid`** *(selected)* | **0.69861** | **0.25273** | 0.36258 | 0.14147 |
| `logistic_regression` | `isotonic` | 0.70937 | 0.25805 | 0.40313 | 0.09850 |
| `random_forest` | `none` | 0.69946 | 0.25313 | 0.49578 | 0.06272 |
| `random_forest` | **`sigmoid`** *(selected)* | **0.69410** | **0.25048** | 0.42542 | 0.04726 |
| `random_forest` | `isotonic` | 0.71603 | 0.26006 | 0.47707 | **0.03921** |
| `hist_gradient_boosting` | `none` | 0.70954 | 0.25809 | 0.47181 | 0.09446 |
| `hist_gradient_boosting` | **`sigmoid`** *(selected)* | **0.69576** | **0.25131** | 0.41944 | 0.06135 |
| `hist_gradient_boosting` | `isotonic` | 0.71117 | 0.25775 | 0.47659 | **0.04403** |

*(Exact `elo_baseline` sigmoid/isotonic LOSO numbers are stored verbatim in `reports/phase3_validation.json`.)*

---

## 2. Key Calibration Findings

1. **Sigmoid calibration consistently outperformed isotonic calibration** on Log Loss and Brier Score across all multi-feature models — expected on small validation samples (`n=288`), where isotonic regression overfits step functions.
2. **Important caveat (negative slope shrinkage):** Because 2022–2025 OOF predictions had AUC `< 0.50` on the multi-feature models, sigmoid calibration shrank probabilities tightly toward **`0.50`** (and slightly inverted ranking on some folds). On the locked `2026` holdout, this drove every model's calibrated Log Loss close to coin-flip (`0.6930–0.6933`).
3. **Practical implication for Phase 4:** For Elo-based Monte Carlo simulation, use **uncalibrated or positively constrained shrinkage Elo** (never unconstrained Platt scaling that can flip the sign of `elo_diff_pre`!).

![Reliability Diagram](figures/phase3_reliability_diagram.png)
