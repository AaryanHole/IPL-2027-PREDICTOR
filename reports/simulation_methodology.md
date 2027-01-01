# IPL 2027 PREDICTOR — Phase 4 Simulation Methodology

---

## 1. Architecture (`src/simulation/`)

| Module | Responsibility |
| --- | --- |
| `tournament_config.py` | Configurable `TournamentConfig`, `Fixture`, JSON loader & validator, illustrative 70-match proxy |
| `match_probability.py` | Loads saved Phase 3 uncalibrated `elo_baseline` sklearn Pipeline; enforces exact symmetry & strict monotonicity |
| `nrr_calculator.py` | Empirical approximate NRR proxy distribution from historical normal matches + exact `calculate_nrr` helper |
| `points_table.py` | `StandingRow` and replaceable tiebreaker ranking logic |
| `match_simulator.py` | Single-match stochastic outcome helper (supports washouts/no-results) |
| `playoff_simulator.py` | Standard IPL 4-team bracket (Q1, Eliminator, Q2, Final) |
| `monte_carlo.py` | Vectorized NumPy engine (`10k`, `50k`, `100k+` runs), Wilson 95% sampling CIs, convergence trace |
| `uncertainty.py` | Runs Scenarios A–F comparing baseline, noise, variance, null, regression & logistic Elo |
| `simulation_report.py` | Generates 6 visualizations in `reports/figures/phase4_*.png` |

---

## 2. Match Probability Model Integration

- **Model integrated:** Phase 3 **`models/elo_baseline/model.joblib`** (uncalibrated monotonic pipeline).
- **Why uncalibrated?** Phase 3's unconstrained Platt/sigmoid calibrator fitted on `2022–2025` OOF (where AUC was `0.47`) slightly inverted the slope of `elo_diff_pre`. The uncalibrated `elo_baseline` achieved the **best locked 2026 holdout metrics** (Log Loss `0.69131`, Brier `0.24908`, AUC `0.52099`) and preserves **strictly increasing monotonicity** with respect to Elo difference.
- **Exact symmetry:** Every call averages $f(d)$ and $1 - f(-d)$, guaranteeing $P(T_1, T_2) + P(T_2, T_1) = 1.0$.

---

## 3. Approximate NRR Tiebreaker Methodology & Limitations

- A binary win/loss model cannot generate exact ball-by-ball runs or overs.
- From **`1,218`** historical completed normal IPL matches (`data/processed/matches.parquet`), we estimated the empirical winning-team run-rate differential proxy:
  - **Mean |RPO diff|:** `1.3128` runs/over
  - **Std |RPO diff|:** `0.9755` runs/over
- Each simulated match winner receives a truncated-normal positive RPO delta (loser receives the negative) strictly to break equal-points ties realistically.
- **Limitation:** Simulated NRR is an **approximate statistical proxy**, never official IPL NRR.
