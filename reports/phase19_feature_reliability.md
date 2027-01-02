# Phase 19 — Feature Reliability Audit

Missingness, standard deviation, and linear correlation with `target_team1_win` across decisive IPL matches are recorded in `reports/phase19_validation.json` under `feature_reliability`.

- Team-level rolling stats show weak univariate correlations with individual T20 match outcomes, consistent with the high single-match variance of 20-over cricket.
- Venue history is missing for debut/neutral fixtures and must remain shrunk toward `0.50` rather than treated as strong signal.
