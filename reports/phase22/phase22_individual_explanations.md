# Phase 22 — Individual Prediction Explanations

## 1. Damped Elo Baseline (`phase18_damped_elo`)

Sample input: `elo_diff_pre = 65.0`

- `standardized_diff`: `1.1818`
- `logistic_slope`: `0.08`
- `logit`: `0.09455`
- `predicted_prob_team1`: `0.52362` (`52.36%`)
- `predicted_prob_team2`: `0.47638` (`47.64%`)
- `reference_prob`: `0.50`
- Equation: `P(team1) = sigmoid((elo_diff_pre / elo_std) * slope)`

No artificial SHAP decomposition is fabricated for this single-feature model.

## 2. In-Match Model (`phase10_in_match_logistic_regression`)

Sample chase state: `innings=2, runs=120, wickets_remaining=6, balls_remaining=36, target=180`

- `intercept_logit`: `-0.24796`
- `sum_contributions_logit`: `0.58330`
- `reconstructed_logit`: `0.33534`
- `reconstructed_prob`: `0.58306`
- `model_direct_prob`: `0.58306`
- **`reconstruction_abs_error`: `0.0`** (exact additive reconstruction verified)

| Feature | Value | Std. Value | Coef | Log-Odds Contribution | Direction |
| --- | ---: | ---: | ---: | ---: | --- |
| `innings_is_second` | 1.0 | 1.0384 | 1.56776 | +1.62801 | positive |
| `runs_scored` | 120.0 | 0.9042 | 1.23526 | +1.11692 | positive |
| `resources_ratio` | 0.18 | -0.8023 | 0.75756 | -0.60781 | negative |
| `current_run_rate` | 8.5714 | 0.5667 | -0.71770 | -0.40670 | negative |
| `runs_per_ball_needed` | 1.6667 | 0.7882 | -0.44090 | -0.34751 | negative |
| `required_run_rate` | 10.0 | 0.7843 | -0.44258 | -0.34710 | negative |
| `wickets_remaining` | 6.0 | -0.6546 | 0.43827 | -0.28688 | negative |
| `runs_needed` | 60.0 | 0.2863 | -0.65052 | -0.18624 | negative |
| `rr_diff` | -1.4286 | 0.0661 | 1.61292 | +0.10665 | positive |
| `balls_remaining` | 36.0 | -0.6939 | 0.12399 | -0.08604 | negative |

> Additive log-odds contributions explain the statistical model output; they do NOT prove real-world causation.
