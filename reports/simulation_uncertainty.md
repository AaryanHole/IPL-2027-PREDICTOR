# IPL 2027 PREDICTOR — Phase 4 Uncertainty & Sensitivity Analysis

Because the Phase 3 match model carries **modest predictive signal** (2026 holdout AUC `0.52099`), single-point championship estimates must **never** be read in isolation. We explicitly distinguish:
- **Monte Carlo sampling uncertainty:** ±0.25–0.31 percentage points at `n = 50,000` (shrinks as $1/\sqrt{n}$).
- **Real-world model & parameter uncertainty:** Up to **16.0 percentage points** spread across plausible assumptions for `RCB` (shown below — does **NOT** shrink by running more simulations!).

---

## Cross-Scenario Championship Probability Comparison (%)

- **A:** Historical Elo Baseline (`elo_baseline`, $\alpha=0.25$, `n=50,000`)
- **B:** Rating Uncertainty ($\sigma=50$ Elo Gaussian noise per sim, `n=20,000`)
- **C:** Higher Match Variance (`logit_scale=0.60`, `n=20,000`)
- **D:** Neutral Equal-Strength Null (`all=1500.0`, `n=20,000`)
- **E:** Full Carry-Over Elo (no regression $\alpha=0.00$, `n=20,000`)
- **F:** Standard Textbook Logistic Elo (`scale=400`, $\alpha=0.25$, `n=20,000`)

| Team | A: Base | B: Noise=50 | C: Var=0.6 | D: Neutral | E: NoReg | F: StdLog | Cross-Scenario Spread |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `RCB` | 13.87% | 13.29% | 12.23% | 9.98% | 15.57% | 25.97% | **16.00 pp** |
| `GT` | 11.71% | 11.77% | 10.61% | 9.93% | 12.56% | 16.40% | 6.48 pp |
| `SRH` | 11.36% | 11.24% | 10.98% | 9.96% | 11.37% | 13.16% | 3.21 pp |
| `DC` | 10.17% | 10.05% | 10.07% | 9.92% | 10.37% | 9.25% | 1.12 pp |
| `PBKS` | 9.81% | 10.04% | 10.17% | 10.04% | 9.49% | 8.82% | 1.35 pp |
| `RR` | 9.74% | 9.23% | 9.96% | 10.11% | 9.65% | 8.25% | 1.85 pp |
| `KKR` | 9.44% | 10.29% | 9.65% | 9.74% | 9.10% | 7.49% | 2.80 pp |
| `CSK` | 8.39% | 8.53% | 9.08% | 9.87% | 7.81% | 4.42% | 5.45 pp |
| `LSG` | 7.75% | 7.79% | 8.80% | 10.41% | 7.08% | 3.08% | 7.32 pp |
| `MI` | 7.74% | 7.76% | 8.46% | 10.06% | 7.01% | 3.16% | 6.91 pp |

---

## Key Interpretation

1. **Rank stability:** Across all non-null Elo scenarios (`A, B, C, E, F`), **`RCB`**, **`GT`**, and **`SRH`** consistently hold the top 3 simulated championship odds based on post-2026 Elo.
2. **Calibration caution:** Notice how the textbook Elo logistic formula (`F: scale=400`) assigns `RCB` **25.97%** vs the empirically fitted Phase 3 `elo_baseline` (**13.87%**). That gap shows why **empirical fitting on historical IPL data matters** — textbook Elo dramatically overestimates win-probability gaps in high-variance T20 cricket!
3. **Neutral sanity check (`D`):** Every team lands right around `10.0%` (`9.74%–10.41%`), confirming zero hidden structural bias in the illustrative schedule or playoff simulator.

![Scenario Comparison](figures/phase4_scenario_comparison.png)
