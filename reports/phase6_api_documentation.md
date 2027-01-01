# IPL 2027 PREDICTOR — Phase 6 API Documentation

Base URL (local): `http://127.0.0.1:8000/api/v1`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check (`{"status": "ok"}`) |
| `GET` | `/overview` | Historical coverage, selected model, 2026 holdout metrics, latest simulation & disclaimer |
| `GET` | `/teams` | Active 10 franchise summaries (Elo, win %, batting & bowling) |
| `GET` | `/teams/{team_id}` | Team detail (Elo history, season win %, recent form, venue & H2H records) |
| `GET` | `/teams/compare?team1=RCB&team2=CSK` | Side-by-side comparison & H2H record |
| `POST` | `/matches/predict` | Symmetric pre-toss match win probability (`elo_regression`, `logit_scale`) |
| `GET` | `/simulation/latest` | Phase 4 baseline (`A_elo_baseline`, `n=50,000`) |
| `GET` | `/simulation/scenarios` | Full Scenarios A–F comparison and cross-scenario spread |
| `POST` | `/simulation/run` | Submit non-blocking Monte Carlo job (`202 Accepted`, duplicate-guarded) |
| `GET` | `/simulation/jobs/{job_id}` | Poll job status (`queued`/`running`/`completed`/`failed`) |
| `GET` | `/simulation/jobs/{job_id}/results` | Retrieve completed simulation results (`409` if still running) |
| `GET` | `/historical/summary` | Phase 5 backtest summary, baseline comparison & points-table accuracy |
| `GET` | `/historical/seasons` | Season-wise backtest results (`2010–2026`) |
| `GET` | `/historical/seasons/{year}` | Single season backtest detail (`404` for unsupported years) |
| `GET` | `/historical/model-performance` | Walk-forward match evaluation (`2010–2026`, `n=1,104`) |
| `GET` | `/historical/champion-predictions` | Pre-season champion predictions & baselines |
| `GET` | `/models` | Model catalog, approved/excluded features, feature importances |
| `GET` | `/models/performance` | Phase 3 expanding-window CV & locked 2026 holdout metrics |
| `GET` | `/models/calibration` | LOSO calibration comparisons (`none`, `sigmoid`, `isotonic`) |
| `GET` | `/models/limitations` | Scientific honesty & known limitations |
