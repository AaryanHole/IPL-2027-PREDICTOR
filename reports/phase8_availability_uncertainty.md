# IPL 2027 PREDICTOR — Phase 8 Player Availability Uncertainty

No injury rumours or unconfirmed withdrawals are fabricated. Verified IPL 2027 squad entries (`131` players across 10 franchises) are explicitly categorized into:
1. `confirmed_retained` — domestically retained players with IPL history.
2. `unconfirmed_trade_or_auction` — domestic traded/auction acquisitions awaiting role confirmation.
3. `overseas_duty_uncertainty` — overseas players exposed to international-schedule/rotation uncertainty.
4. `unknown_debut` — uncapped/new players without historical IPL records (`stats = NULL`).

Teams with larger shares of `overseas_duty_uncertainty` + `unknown_debut` receive proportionally higher rating volatility in the availability uncertainty Monte Carlo scenario (`availability_prob`). Per-team counts are stored verbatim in `reports/phase8_validation.json`.
