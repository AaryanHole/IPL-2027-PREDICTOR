# Phase 22 — Counterfactual Sensitivity Analysis

Base chase state: `innings=2, runs=120, wickets_remaining=6, balls_remaining=36, target=180` (`base_prob = 0.58306`).

| Scenario | Runs | Wkts Rem. | Balls Rem. | Predicted Prob. | Delta Prob. |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plus 10 runs (same balls & wickets) | 130 | 6 | 36 | 0.81500 | +0.23194 |
| Lose 1 wicket (same score & balls) | 120 | 5 | 36 | 0.51350 | -0.06956 |
| Lose 2 wickets (same score & balls) | 120 | 4 | 36 | 0.44342 | -0.13964 |
| Plus 6 balls remaining | 120 | 6 | 42 | 0.75036 | +0.16730 |
| Minus 6 balls remaining | 120 | 6 | 30 | 0.33221 | -0.25085 |

> Hypothetical model-input sensitivity analyses; not causal interventions.
