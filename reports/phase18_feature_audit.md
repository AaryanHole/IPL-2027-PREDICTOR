# Phase 18 — Pre-Match Feature Audit

- **Input dataset:** `data/processed/historical_feature_dataset.parquet` (`1,243` matches, `1,218` decisive binary matches, `109` columns).
- **Splits:** Expanding-window OOF `2022–2025` (`288` matches) and strictly locked `2026` holdout (`72` matches).
- **Excluded to prevent leakage:** all `target_*` columns, post-match innings totals, `player_of_match`, toss winner/decision (pre-toss model), unverified playing XIs, and raw identifiers (`match_id`, `date`, `venue_id`, franchise labels).
- **Antisymmetry check:** Every engineered differential satisfies `f(T1, T2) = -f(T2, T1)` and passes automated finite/no-NaN checks in `tests/test_phase18_optimization.py`.
