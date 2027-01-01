# IPL 2027 PREDICTOR — Phase 6 System Architecture

## 1. Overview
Phase 6 wraps the verified Phase 0–5 research pipeline into a clean, local, two-tier sports analytics web application:
- **Backend:** FastAPI (`127.0.0.1:8000`) serving versioned REST endpoints under `/api/v1`.
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS + Recharts (`127.0.0.1:5173`), proxying `/api` requests to FastAPI.

## 2. Backend Layers (`backend/app/`)
- `config.py` — repo-relative paths, CORS origins, active franchise metadata.
- `core/` — structured exception handlers (`PredictorAPIError`, `ResourceNotFoundError`, `ConflictError`, `ArtifactUnavailableError` → `503`) and dependency injection.
- `schemas/` — strict Pydantic request/response validation models.
- `services/` — read-only singleton `DataStore` cache (Parquet, JSON, and Phase 3 `elo_baseline` pipeline loaded once), team/match/analytics/historical/model services, and a non-blocking `ThreadPoolExecutor`-backed `SimulationJobManager` with duplicate-job prevention.
- `api/routes/` — thin FastAPI routers under `/api/v1`.

## 3. Design Principles
- Reuses `src/simulation/`, `src/feature_engineering/`, and Phase 3–5 artifacts as the single source of truth.
- Zero betting/gambling/wagering features.
- Transparent academic framing: every probability view separates estimated baseline odds from real-world certainty.
- No database required; all historical analytics are read-only cached in memory.
