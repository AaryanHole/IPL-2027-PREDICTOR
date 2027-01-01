# IPL 2027 PREDICTOR — Phase 4 Simulation Results (Illustrative Config)

> **DISCLAIMER:** These are **simulated historical-baseline championship probabilities** using an **illustrative 70-match schedule** and the **Phase 3 `elo_baseline` model** (modest predictive signal: 2026 holdout AUC `0.52099`, Log Loss `0.69131`). They are **NOT** official IPL 2027 predictions and do not include unconfirmed 2027 squads, auctions, injuries, or schedule.

---

## 1. Primary Simulation — Scenario A (Historical Elo Baseline, $\alpha = 0.25$)

- **Simulations executed:** `50,000` (seed `42`)
- **Total simulated seasons across Scenarios A–F:** `150,000`
- **Probability sum verification:** $\sum P(\text{Champion}) = 1.000000$, $\sum P(\text{Playoff}) = 4.000000$, $\sum P(\text{Final}) = 2.000000$.

| Team | Regressed Elo (2027) | Champ Prob | 95% Sampling CI (MC only) | Final Prob | Playoff Prob | Avg Points |
| --- | ---: | ---: | :---: | ---: | ---: | ---: |
| `RCB` | 1566.77 | **13.87%** | [13.57% – 14.18%] | 26.5% | 48.2% | 14.79 |
| `GT` | 1533.52 | 11.71% | [11.43% – 12.00%] | 22.8% | 44.0% | 14.41 |
| `SRH` | 1522.92 | 11.36% | [11.09% – 11.64%] | 22.3% | 42.8% | 14.29 |
| `DC` | 1503.27 | 10.17% | [9.91% – 10.44%] | 20.7% | 40.9% | 14.10 |
| `PBKS` | 1502.95 | 9.81% | [9.55% – 10.08%] | 20.0% | 40.0% | 14.01 |
| `RR` | 1499.56 | 9.74% | [9.48% – 10.00%] | 19.4% | 39.2% | 13.95 |
| `KKR` | 1493.45 | 9.44% | [9.19% – 9.70%] | 19.1% | 39.3% | 13.93 |
| `CSK` | 1468.03 | 8.39% | [8.15% – 8.64%] | 17.3% | 36.6% | 13.66 |
| `LSG` | 1456.46 | 7.75% | [7.52% – 7.99%] | 16.1% | 34.8% | 13.45 |
| `MI` | 1458.32 | 7.74% | [7.51% – 7.98%] | 15.8% | 34.2% | 13.40 |

*(Note: 95% Wilson CIs reflect **Monte Carlo sampling uncertainty only**, NOT real-world model or squad uncertainty.)*

---

## 2. Convergence Check (`RCB` & `GT`, Scenario A)

| Simulations ($n$) | `RCB` Champ % | `GT` Champ % |
| ---: | ---: | ---: |
| 100 | 12.00% | 19.00% |
| 500 | 14.80% | 12.20% |
| 1,000 | 14.80% | 11.70% |
| 2,500 | 14.24% | 12.52% |
| 5,000 | 13.80% | 12.02% |
| 10,000 | 14.29% | 11.56% |
| 25,000 | 13.83% | 11.66% |
| 50,000 | **13.87%** | **11.71%** |

*(Estimates stabilize within ~0.3 percentage points by 10,000–50,000 runs.)*

---

## 3. Visualizations

![Championship Probabilities](figures/phase4_championship_probs.png)
![Playoff Qualification](figures/phase4_playoff_probs.png)
![Final Appearances](figures/phase4_final_probs.png)
![Position Distribution](figures/phase4_position_distribution.png)
![Convergence](figures/phase4_convergence.png)
