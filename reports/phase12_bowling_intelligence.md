# Phase 12 — Bowling Strategy Intelligence

Package: `src/strategy_intelligence/bowling/`

- Computes phase-specific bowling economy, strike rate, dot-ball %, and **empirical Bayes shrunk economy** (`60`-ball prior weight toward phase priors: powerplay `7.9`, middle `7.7`, death `9.8`).
- Strictly excludes non-bowler dismissals (`run out`, `retired hurt`, etc.) and byes/legbyes/penalties from bowler figures.
- Enforces the IPL **4-over maximum per bowler** in standard 20-over innings (`bowling_allocation.py`: `valid_4_over_cap = True`, `invalid_5_over_rejected = True`).
- Sample chronological check (`MI`, `before_date=2026-01-01`): death-over bowling economy **`9.50`**.
