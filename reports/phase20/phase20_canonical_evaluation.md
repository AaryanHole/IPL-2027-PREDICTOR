# Phase 20 — Canonical Evaluation Protocol

Implemented under `src/prediction/phase20/`:
- **Dataset:** `data/processed/historical_feature_dataset.parquet`, decisive binary matches (`n=1,218`), sorted identically by `(date, match_id)`.
- **Splits:** `2022–2025` OOF (`n=288`) and strictly locked `2026` holdout (`n=72`).
- **Clipping & Seed:** `eps = 1e-6`, `seed = 42`, `2,000` paired bootstrap resamples.
- **Sample-ID assertion:** Every competing configuration was asserted to have the exact same ordered `match_id` list.
