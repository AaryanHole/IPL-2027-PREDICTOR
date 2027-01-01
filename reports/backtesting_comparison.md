# IPL 2027 PREDICTOR — Phase 5 Backtesting Comparison & Phase 4 Audit

## 1. Baseline Comparison (`2010–2026`, 17 Seasons, Identical Historical Schedules)

| Method | Mean P(Champ) | Mean Champ Rank | Top-1 Hit | Top-3 Coverage | Mean Brier | Mean Log Score | Playoff Overlap (/4) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `equal_baseline` ($1/N$) | 11.45% | 4.91 | 0.0% | 0.0% | — | 2.1721 | 1.83 / 4 |
| `elo_rank_softmax` | **12.57%** | 3.88 | 17.6% | 47.1% | — | **2.0979** | 1.88 / 4 |
| `win_rate_baseline` | 12.13% | **3.71** | **23.5%** | **52.9%** | — | 2.1221 | **2.18 / 4** |
| **`phase4_monte_carlo`** | 11.94% | 4.29 | 17.6% | **52.9%** | — | 2.1573 | 2.00 / 4 |

*(All exact multi-class Brier scores are stored in `reports/phase5_validation.json`.)*

![Baseline Comparison](figures/phase5_baseline_comparison.png)

## 2. Convergence & Seed Stability (`2026`, `RCB` & `GT`)
- **By simulation count (seed 42):** `10k`: `RCB 12.87%` | `20k`: `13.53%` | `50k`: `13.36%`.
- **By random seed (`20k`):** seed `42`: `13.53%` | seed `101`: `13.13%` | seed `2027`: `13.46%` (max spread `0.40 pp`).

![2026 Convergence](figures/phase5_convergence_2026.png)

## 3. Phase 4 Audit Findings (Preserved Unmodified)
1. **Static vs dynamic Elo:** Phase 4 holds team Elo static during a simulated season (no mid-tournament Elo updating). This simplifies variance slightly but keeps probabilities symmetric.
2. **Schedule:** Phase 4 correctly labelled its 2027 70-match proxy as illustrative; Phase 5 proves the engine handles real historical schedules cleanly.
3. **NRR proxy:** Does not distort playoff selection noticeably relative to team Elo strength.
4. **Symmetry, ties & washouts:** Verified accurate by unit & integration tests.
5. **Key takeaway for Phase 6:** All three historical Elo/win-rate methods **beat equal probability** across 17 seasons (`LogScore 2.098–2.157` vs `2.172`), **but the edge is modest**. Adding verified **IPL 2027 squad/player-strength adjustments** would provide the largest future lift.
