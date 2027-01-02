# Phase 19 — Prediction Error Analysis

Full season-wise Log Loss, Brier Score, and ROC-AUC (`2008–2026`) are stored in `reports/phase19_validation.json` under `season_errors_default_elo`.

- Errors peak during expansion / mega-auction transition seasons (`2022–2025`), when franchise squad identity changes abruptly while pre-match team Elo carries forward prior rosters.
- The locked `2026` holdout (`n=72`) sits right near the irreducible T20 variance floor (`~0.691–0.693` Log Loss).
