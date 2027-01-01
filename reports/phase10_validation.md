# Phase 10 — Validation Summary

- **Baseline (Phase 0–9):** `76/76` pytest tests passing.
- **Dynamic Win Probability:** Chronological split (`<=2021` train, `2022–2025` val, locked `2026` holdout). Selected `logistic_regression` (val LL `0.53108`, AUC `0.8018`; 2026 LL `0.53040`, AUC `0.8028`).
- **Replay Conservation:** `12/12` exact matches (runs & deliveries) across 10 recent matches + 2 Super Over matches.
- **API Endpoints:** Added `/api/v1/match-intelligence/*` (feed status, model metrics, match list, full replay, state at `seq`, probabilities, partnerships, leak-free matchup, what-if scenario).
- **UI:** Added **Live Replay** (`MatchIntelligencePage.tsx`) clearly labelled `HISTORICAL REPLAY · CRICSHEET (NOT LIVE)`.
- **Limitations:** No external live cricket score API is configured; historical replay runs completely offline. In-match features exclude batter/bowler identity priors and venue-specific adjustments to preserve parsimony and avoid overfitting.
