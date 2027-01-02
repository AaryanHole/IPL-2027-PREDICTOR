# IPL 2027 PREDICTOR

An academic sports analytics and machine learning forecasting system that estimates championship probabilities for **IPL 2027** using historical Indian Premier League ball-by-ball and match-level data (`2008–2026`), chronologically validated ML models, Monte Carlo tournament simulation, historical backtesting, a FastAPI backend, and an interactive React + TypeScript analytics dashboard.

> **Status:** **Phases 0–23 Complete** — Production-ready multi-colour pastel light-theme IPL 2027 Cricket Analytics & Prediction Platform: canonical data pipeline, leak-free features, ML model comparison, Phases 18–23 optimization, Elo audit, canonical paired bootstrap, concept drift intelligence & safe adaptation (`retain_phase18_damped_elo_baseline`), prediction explainability & exact additive attribution, adaptive temporal calibration intelligence (`retain_phase18_damped_elo_uncalibrated`), Monte Carlo simulation, 17-season backtesting, verified IPL 2027 squads, match intelligence, free live adapters, strategy intelligence, FastAPI API, and 18-page code-split React platform.
>
> **Academic Disclaimer:** All IPL 2027 championship probabilities are **simulated model estimates** under an illustrative tournament schedule (official 2027 match-by-match fixtures are not yet published as of `2027-01-01`). They are **not** official predictions or guarantees. No betting, wagering, or fabricated injury/fixture data is included.

---

## Features
- **Phase 0:** Raw dataset audit across 3 overlapping archives (SHA-256 verified, 1,243 matches, 295,732 deliveries).
- **Phase 1:** Canonical Parquet/CSV pipeline with franchise/venue normalization, 100% verified enrichment, and 14/14 data validation checks.
- **Phase 2:** Exploratory analytics (5 figures) & chronologically leak-free features (same-date batching, Elo, rolling form, phase splits, H2H, venue).
- **Phase 3:** Match-winner ML comparison (`elo_baseline`, `logistic_regression`, `random_forest`, `hist_gradient_boosting`) using expanding-window CV (`2022–2025`) + locked `2026` holdout (`elo_baseline` selected: Log Loss `0.69131`, AUC `0.52099`).
- **Phase 4:** Vectorized Monte Carlo engine (`50,000` baseline + `20,000` × 5 sensitivity scenarios A–F = `150,000` simulated seasons).
- **Phase 5:** Historical backtesting (`2010–2026`, 17 seasons), walk-forward match eval (`1,104` matches), and canonical points-table/NRR reconstruction (`18/19` exact top-4 seasons, `75/76` playoff teams).
- **Phase 6:** Versioned FastAPI REST API (`/api/v1`) + interactive React/TypeScript/Recharts dashboard.
- **Phase 7:** Verified IPL 2027 squad ingestion (`131` entries across 10 franchises, `77.86%` matched to Cricsheet IDs), 9-module Player Intelligence & Squad Strength engine, A–D model comparison, and 50k Elo-only vs Squad-aware simulations.
- **Phase 8:** Advanced model diagnostics (`corr(Elo, Squad) = 0.0533`, bootstrap 95% AUC CIs on locked `n=72` 2026 holdout), Models A–G comparison, player availability uncertainty, squad perturbation sensitivity, 5-source uncertainty decomposition, and **Robustness** UI page.
- **Phase 9:** Official IPL 2027 data finalization & reconciliation (`0` duplicate conflicts, overseas cap `<= 8` compliant), fixture ingestion & change-tracking framework, timestamped player availability intelligence, pre-toss vs post-toss **Match Centre** (`POST /api/v1/matches/predict-v2` + prediction history), and **Data & Sources** freshness monitor.
- **Phase 10:** Ball-by-ball Match Intelligence engine (`src/match_intelligence/`), chronologically validated in-match win probability model (`logistic_regression`: 2026 holdout Log Loss `0.53040`, ROC-AUC `0.8028`), offline Cricsheet historical replay (`12/12` exact conservation), provider-independent `LiveFeedProvider` adapter, `/api/v1/match-intelligence/*` API, and **Live Replay** interactive UI.
- **Phase 11:** Optional free-only live cricket provider architecture (`src/match_intelligence/providers/`: `CricketData.org` 100 hits/day via `CRICKETDATA_API_KEY`, `SportScore` no-key via `ENABLE_SPORTSCORE_FEED=true` with required attribution, deterministic `MockCricketProvider`), delivery synchronization engine (`src/match_intelligence/synchronization/`: dedup, gap detection, scorecard reconciliation, state recovery), quota/cache/circuit-breaker monitoring, and `/api/v1/match-intelligence/live/*` API with automatic offline `HISTORICAL REPLAY` fallback.
- **Phase 12:** Advanced IPL Strategy Intelligence (`src/strategy_intelligence/`: batting-order shrinkage analyzer, phase-specific batting/bowling engines, 4-over bowling cap validator, batter-bowler matchups, partnership intelligence, tactical decision engine, reproducible 2-over Monte Carlo simulator), `/api/v1/strategy/*` API, and **Strategy Centre** interactive UI.
- **Phase 22:** Prediction Explainability, Feature Attribution & Decision Transparency (`src/prediction/phase22/`: exact 1-feature logistic explanation for protected `phase18_damped_elo`, exact additive log-odds reconstruction with `0.0` error for Phase 10 in-match `logistic_regression`, held-out permutation importance & temporal stability across `2022–2023` / `2024–2025` / `2026`, `11`-pair correlation audit, counterfactual sensitivity checks), `/api/v1/explainability/*` API, and **Explainability** interactive UI (17th page).
- **Phase 23:** Adaptive Prediction Calibration & Temporal Reliability Intelligence (`src/prediction/phase23/`: strict walk-forward calibration benchmark comparing `uncalibrated_baseline`, `platt_scaling`, `temperature_scaling`, `isotonic_regression`, and `beta_calibration`; Wilson 95% CIs; Murphy decomposition; rolling 50-match stability; Page-Hinkley calibration drift; conservative governance returning `retain_phase18_damped_elo_uncalibrated`), `/api/v1/calibration/*` API, and **Calibration** interactive UI (18th page).

---

## Technology Stack
- **Data & ML:** Python 3.14, Pandas, NumPy, PyArrow, Scikit-learn, Joblib, SciPy, Matplotlib
- **Backend:** FastAPI, Uvicorn, Pydantic, HTTPX
- **Frontend:** React 18, TypeScript, Vite 5, Tailwind CSS 3, Recharts, Lucide React
- **Testing:** Pytest, FastAPI TestClient, Vitest, React Testing Library

---

## Quick Start (Local)

### 1. Run Backend (`http://127.0.0.1:8000`)
```bash
pip install -r requirements.txt
python scripts/run_backend.py
```
- API Docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

### 2. Run Frontend (`http://127.0.0.1:5173`)
```bash
cd frontend
npm install
npm run dev
```
*(Vite proxies `/api` requests automatically to `http://127.0.0.1:8000`.)*

### 3. Reproduce Data / ML / Simulation Pipelines
```bash
python scripts/audit_datasets.py
python scripts/run_ingestion.py
python scripts/run_eda.py
python scripts/run_feature_engineering.py
python scripts/run_phase3_modeling.py
python scripts/run_tournament_simulation.py --n-sim 50000 --n-sens 20000 --seed 42
python scripts/run_phase5_backtesting.py
python scripts/run_phase7_pipeline.py
python scripts/run_phase8_pipeline.py
python scripts/run_phase9_pipeline.py
```

### 4. Run All Tests
```bash
# Backend + Phases 0-9 Python regression suite
pytest -v

# Frontend unit/component tests & production build
cd frontend
npm test
npm run build
```

---

## Known Limitations
- Historical Cricsheet archives end on **`2026-05-31`**.
- The selected Phase 3 `elo_baseline` model has **modest predictive signal** (`2026` holdout AUC `0.521`, bootstrap 95% CI `[0.341, 0.621]`).
- Official IPL 2027 match-by-match fixture schedule is **not yet published** as of `2027-01-01`; the tournament simulator falls back to an explicitly labelled illustrative schedule.
- Verified IPL 2027 core rosters (`131` entries, `102` matched to Cricsheet IDs) reflect confirmed published snapshots, with partial coverage noted for `PBKS` and `RR`; uncapped/new players retain `NULL` historical stats.
- Simulated league-stage NRR is an approximate empirical proxy (never official NRR).

See [AGENTS.md](AGENTS.md) for permanent engineering, anti-leakage, testing, and autonomous Git rules.
