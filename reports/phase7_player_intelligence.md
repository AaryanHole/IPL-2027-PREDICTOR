# IPL 2027 PREDICTOR — Phase 7 Player Intelligence Report

Built 9 modular components under `src/player_intelligence/` (`batting_analytics`, `bowling_analytics`, `phase_analytics`, `player_form`, `player_role_classifier`, `player_strength`, `player_features`, `squad_analyzer`, `squad_strength`).

- **Historical players profiled (`<= 2026-05-31`):** **804**
- **Players with reliable shrinkage-adjusted ratings ($\ge 30$ balls):** **686**
- **Method:** Empirical-Bayes shrinkage toward league averages (`BAT_SHRINKAGE_BALLS = 180`, `BOWL_SHRINKAGE_BALLS = 180`), blending `80%` career + `20%` recent 10-appearance form where available.
- **Role classification:** Verified WK hints (`wicketkeeper_batter`) or historical ball share (`batter` ≥ 75%, `bowler` ≤ 25%, `allrounder` between, `insufficient_data` < 30 balls).
- **Missing data:** Insufficient historical data returns `NULL` rating (never `0.0`).
