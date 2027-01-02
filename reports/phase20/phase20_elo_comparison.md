# Phase 20 — Elo Configuration Comparison (20 Configs)

All 20 Phase 19 raw Elo configurations (`K ∈ {10, 16, 20, 24, 32}` × `season_regression ∈ {0.0, 0.25, 0.50, 0.75}`) were re-evaluated on identical `288` OOF matches alongside the Phase 18 LogReg-damped baseline. Full table is in `reports/phase20/phase20_validation.json`.

- **Phase 18 damped Elo baseline:** `0.69840` OOF LL
- **Best raw Elo (`raw_elo_k10_r75`):** `0.69619` OOF LL
- **Default raw Elo (`raw_elo_k20_r25`):** `0.70882` OOF LL
