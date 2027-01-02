# Phase 22 — Feature Interactions & Correlation Audit

Found **`11`** high-correlation feature pairs (`|r| >= 0.70`) inside the Phase 10 in-match feature set.

| Feature A | Feature B | Pearson `r` |
| --- | --- | ---: |
| `required_run_rate` | `runs_per_ball_needed` | 0.9983 |
| `balls_remaining` | `resources_ratio` | 0.9698 |
| `runs_scored` | `balls_remaining` | -0.9347 |
| `runs_scored` | `resources_ratio` | -0.8830 |
| `wickets_remaining` | `resources_ratio` | 0.8317 |
| `innings_is_second` | `runs_needed` | 0.7979 |
| `innings_is_second` | `runs_per_ball_needed` | 0.7973 |
| `innings_is_second` | `required_run_rate` | 0.7956 |
| `wickets_remaining` | `balls_remaining` | 0.7522 |
| `required_run_rate` | `rr_diff` | -0.7448 |
| `rr_diff` | `runs_per_ball_needed` | -0.7415 |

## Implication

Because several rate and resource variables are near-linear transforms of one another (e.g., `required_run_rate` vs `runs_per_ball_needed`, `r = 0.9983`), permutation importance is shared across correlated groups, and individual standardized coefficients can carry counterintuitive signs (e.g., `current_run_rate` has `-0.71770` conditional on `rr_diff` and `runs_scored`). No features were automatically dropped so the Phase 10 model remains untouched.
