# IPL 2027 PREDICTOR — Phase 9 Prediction Engine Report

- **Module:** `src/prediction/match_engine.py` (`v2.0.0`)
- **Pre-toss mode:** Strictly ignores `toss_winner` and `toss_decision` (zero toss leakage).
- **Post-toss mode:** Applies bounded symmetric empirical field-first adjustment grounded in Phase 2 observational association (`historical_field_first_edge = 0.045`).
- **Exact symmetry:** Verified for both modes (`p(T1, T2) + p(T2, T1) == 1.0`).
- **History logging:** Append-only versioned JSON log (`data/processed/prediction_history.json`).
