# Phase 22 — Research Findings & Decision Transparency Summary

## Key Verified Findings

1. **Protected baseline (`phase18_damped_elo`):** Uses exactly 1 feature (`elo_diff_pre`). Explained mathematically via its closed-form logistic equation (`P(team1) = sigmoid((elo_diff_pre / elo_std) * slope)`) with zero fabricated SHAP.
2. **In-match model (`phase10_in_match_logistic_regression`):** Uses 10 standardized features with **exact additive log-odds reconstruction** (`reconstruction_abs_error = 0.0`).
3. **Top global features (`2022–2025` permutation Log Loss rise):** `innings_is_second` (`0.36929`), `rr_diff` (`0.31010`), `runs_scored` (`0.27910`), and `resources_ratio` (`0.12167`) — identical top-4 ordering across `2022–2023`, `2024–2025`, and locked `2026` holdout.
4. **Collinearity disclosure:** `11` pairs exceed `|r| >= 0.70` (highest: `required_run_rate` vs `runs_per_ball_needed`, `r = 0.9983`), explaining sign interactions among correlated coefficients.
5. **Interactive transparency:** Delivered `GET /api/v1/explainability/{summary, models, global, stability, elo-explanation, live-state, sensitivity}` and the **Explainability** dashboard page (17th page) preserving the Phase 16 pastel light theme.

## Verdict

- `phase18_damped_elo` remains protected and unchanged.
- `phase10_in_match_logistic_regression` remains unchanged and verified transparent.
- Zero paid APIs, cloud services, or external LLM dependencies introduced.
