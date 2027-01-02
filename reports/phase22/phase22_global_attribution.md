# Phase 22 — Global Feature Attribution (2022–2025 Validation)

Held-out permutation importance measured on chronological `2022–2025` validation data (`seed=42`) using Log Loss deterioration for `phase10_in_match_logistic_regression`.

| Rank | Feature | Mean Log Loss Increase | Std | Standardized Coefficient |
| ---: | --- | ---: | ---: | ---: |
| 1 | `innings_is_second` | 0.36929 | 0.00432 | 1.56776 |
| 2 | `rr_diff` | 0.31010 | 0.00289 | 1.61292 |
| 3 | `runs_scored` | 0.27910 | 0.00238 | 1.23526 |
| 4 | `resources_ratio` | 0.12167 | 0.00213 | 0.75756 |
| 5 | `current_run_rate` | 0.09636 | 0.00262 | -0.71770 |
| 6 | `runs_needed` | 0.07978 | 0.00202 | -0.65052 |
| 7 | `wickets_remaining` | 0.04704 | 0.00055 | 0.43827 |
| 8 | `required_run_rate` | 0.03065 | 0.00083 | -0.44258 |
| 9 | `runs_per_ball_needed` | 0.03051 | 0.00132 | -0.44090 |
| 10 | `balls_remaining` | 0.00647 | 0.00017 | 0.12399 |

## Interpretation Notes

- Importance reflects statistical reliance of the fitted model on each feature, **not** causal real-world impact.
- Because `11` feature pairs exhibit high collinearity (`|r| >= 0.70`), individual permutation scores should be interpreted alongside the correlation audit.
