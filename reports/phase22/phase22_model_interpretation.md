# Phase 22 — Model Interpretation Audit

## Models Audited

| Model | Feature Count | Features | Explanation Method |
| --- | ---: | --- | --- |
| `phase18_damped_elo` | 1 | `elo_diff_pre` | Exact 1-feature logistic transformation (no artificial SHAP) |
| `phase10_in_match_logistic_regression` | 10 | `innings_is_second`, `runs_scored`, `wickets_remaining`, `balls_remaining`, `current_run_rate`, `runs_needed`, `required_run_rate`, `rr_diff`, `runs_per_ball_needed`, `resources_ratio` | Exact additive log-odds + held-out permutation importance |

## Core Principle

The protected Phase 20 baseline (`phase18_damped_elo`) accepts only a single input (`elo_diff_pre`). Manufacturing multi-feature SHAP plots for a 1-feature monotonic curve would be misleading; instead, it is explained directly via its closed-form equation:

`P(team1) = sigmoid((elo_diff_pre / elo_std) * slope)`

Multi-feature attribution is applied where genuine multi-feature structure exists: the Phase 10 standardized in-match `logistic_regression` model (10 inputs).
