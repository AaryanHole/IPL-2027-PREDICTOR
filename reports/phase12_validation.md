# Phase 12 — Validation Summary

- **Chronological Cutoff:** `2026-01-01` applied for validation checks in `reports/phase12_validation.json`.
- **Batting Position Coverage:** `supp_bat_pos` populated for `295,732 / 295,732` canonical deliveries (`100%`).
- **Bowling Rules:** 4-over cap validated (`5`-over allocation rejected).
- **Shrinkage:** Small-sample batting, bowling, and matchup estimates shrunk toward phase/position priors.
- **API & UI:** Added `/api/v1/strategy/*` endpoints and **Strategy Centre** page (`Batting Strategy`, `Bowling Strategy`, `Player Matchups`, `Partnerships`, `Tactical Simulator`).
- **Limitations:** Cricsheet lacks ball trajectory, swing/seam, pitch maps, and fielding coordinates; hypothetical tactical simulations are not guaranteed causal improvements.
