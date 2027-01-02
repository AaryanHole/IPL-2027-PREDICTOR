# Phase 19 — Elo Methodology Audit (20-Config Sweep)

Tested `K in {10, 16, 20, 24, 32}` × `season_regression in {0.0, 0.25, 0.50, 0.75}` with strict same-date isolation.

- **Default (`K=20, reg=0.25`):** `2010–25` Log Loss `0.69680`, `2022–25` OOF Log Loss `0.70882`.
- **Best `2010–25` (`K=10, reg=0.25`):** Log Loss **`0.69245`** (below `0.69315` coin-flip baseline).
- **Best `2022–25` OOF (`K=10, reg=0.75`):** Log Loss **`0.69619`** (`-0.01263` vs `K=20, reg=0.25`).

**Key Finding:** Standard `K=20` slightly overreacts to single-match noise in T20 cricket; gentler updates (`K=10`) and stronger inter-season regression (`0.50–0.75` after mega-auctions) produce measurably better chronological Log Loss. No locked `2026` holdout data was used for selection.
