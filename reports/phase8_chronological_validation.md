# IPL 2027 PREDICTOR — Phase 8 Advanced Chronological Validation

Implemented inside `src/validation/phase8_analysis.py` without touching or tuning against the locked `2026` holdout:
- **Expanding-window CV:** `2022–2025` out-of-fold validation.
- **Sliding-window sensitivity (`2, 4, 6` seasons vs `expanding_all`):** Recorded verbatim in `reports/phase8_validation.json`.
- **Leave-One-Season-Out (LOSO) stability (`2018–2025`):** Compares `elo_diff_pre` vs `squad_diff` Log Loss per season strictly pre-2026.
- **Feature drift diagnostics:** Tracks standard deviation of `elo_diff_pre` and `squad_diff` across pre-2022, 2022–2025, and 2026 eras.
- **Raw univariate AUC by season (`2016–2026`):** Exposed interactively in the **Robustness** dashboard page.
