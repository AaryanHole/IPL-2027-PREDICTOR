# Phase 20 — Season-Wise Analysis & Squad Turnover Notes

Per-era and per-season metrics (`2018_2021`, `2022`, `2023`, `2024`, `2025`, locked `2026` holdout) are recorded in `reports/phase20/phase20_validation.json` under `season_analysis`.

- **Mega-auction transition effect:** Aggressive undamped Elo (`K=20, reg=0.25`) performs worst in high-turnover transition years (`2022–2025`), while both damped Phase 18 Elo and high-regression raw Elo (`K=10, reg=0.75`) remain closer to `0.693`.
- **Locked 2026 holdout (`n=72`):** Never used to choose configurations.
