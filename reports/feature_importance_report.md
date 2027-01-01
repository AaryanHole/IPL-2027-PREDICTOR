# IPL 2027 PREDICTOR — Phase 3 Feature Importance Report

Feature importances were computed **strictly on pre-holdout training data (`2008–2025`, `1,146` matches)** — zero access to the locked `2026` holdout.

---

## 1. Top Features — `logistic_regression` (Standardized Coefficients)

| Rank | Feature | Signed Coef (`+` favors T1) | `|Coef|` |
| ---: | --- | ---: | ---: |
| 1 | `diff_bat_pp_rpo` | -0.23219 | 0.23219 |
| 2 | `diff_runs_per_inn_last10` | +0.20682 | 0.20682 |
| 3 | `diff_win_rate_career` | +0.20092 | 0.20092 |
| 4 | `diff_bat_mid_rpo` | -0.15120 | 0.15120 |
| 5 | `diff_bat_sr_career` | +0.12873 | 0.12873 |
| 6 | `diff_bat_boundary_pct_career` | +0.10951 | 0.10951 |
| 7 | `diff_runs_per_inn_last5` | -0.09778 | 0.09778 |
| 8 | `h2h_last5_diff_centered` | -0.08374 | 0.08374 |
| 9 | `diff_bowl_econ_career` | +0.08233 | 0.08233 |
| 10 | `diff_win_rate_last5` | -0.07816 | 0.07816 |

*(Note: Opposing signs on collinear features such as `diff_bat_pp_rpo`, `diff_runs_per_inn_last10`, and `diff_win_rate_career` are classic multicollinearity artifacts — confirming why single-feature `elo_baseline` generalized better out-of-sample.)*

---

## 2. Top Features — `random_forest` (Permutation Importance, Neg Log Loss)

| Rank | Feature | Mean Importance | Std |
| ---: | --- | ---: | ---: |
| 1 | `diff_bat_death_rpo` | 0.00752 | 0.00115 |
| 2 | `diff_bowl_death_econ` | 0.00645 | 0.00074 |
| 3 | `diff_runs_per_inn_last10` | 0.00603 | 0.00080 |
| 4 | `diff_bat_mid_rpo` | 0.00572 | 0.00045 |
| 5 | `diff_win_rate_career` | 0.00543 | 0.00060 |
| 6 | `diff_runs_std_last10` | 0.00408 | 0.00045 |
| 7 | `diff_bat_sr_career` | 0.00406 | 0.00053 |
| 8 | `diff_bat_boundary_pct_career` | 0.00362 | 0.00071 |
| 9 | `elo_diff_pre` | 0.00338 | 0.00028 |
| 10 | `diff_bowl_econ_last5` | 0.00334 | 0.00036 |

---

## 3. Top Features — `hist_gradient_boosting` (Permutation Importance, Neg Log Loss)

1. `diff_bat_mid_rpo` (`0.01730`), 2. `diff_runs_std_last10` (`0.01633`), 3. `diff_runs_per_inn_last10` (`0.01453`), 4. `diff_bowl_death_econ` (`0.01436`), 5. `diff_bat_death_rpo` (`0.01106`), 6. `diff_win_rate_career` (`0.01068`).

![Feature Importance](figures/phase3_feature_importance.png)
