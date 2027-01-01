# Phase 11 — Dynamic Prediction Integration

- Reuses the validated Phase 10 `logistic_regression` in-match win probability model (`models/in_match_win_prob/model.joblib`).
- Appends a new probability snapshot **only** when verified `(innings_number, runs, wickets_remaining, balls_remaining)` state changes.
- Records `source`, `data_mode` (`LIVE DATA` / `PERIODIC SCORECARD` / `SIMULATED DATA`), `provider_timestamp`, and local `retrieved_at` separately.
- Never retrains automatically on live match feeds and never exposes API keys to the React client.
