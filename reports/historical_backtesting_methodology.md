# IPL 2027 PREDICTOR — Phase 5 Historical Backtesting Methodology

---

## 1. Two Strictly Separated Experiments

### Experiment 1 — Pre-Season Championship Prediction (`2010–2026`, 17 seasons)
For each target season $Y \in \{2010, \dots, 2026\}$ (each having $\ge 2$ prior IPL seasons):
1. Build the **exact historical league schedule** from `data/processed/matches.parquet` (`stage IS NULL`).
2. Preserve historical team identities (`DCH`, `PWI`, `KTK`, `GL`, `RPS` kept separate from active franchises).
3. Compute pre-season Elo (`alpha = 0.25` inter-season regression toward `1500.0`), win rates, and NRR proxy distribution strictly from matches with `date < first_match_date(Y)`.
4. Run **`20,000` Monte Carlo simulations** (seed `42 + Y`) using the Phase 4 engine and read-only Phase 3 `elo_baseline` model.
5. Score predicted championship/playoff probabilities against verified actual outcomes.

### Experiment 2 — Walk-Forward Match Prediction (`2010–2026`, `1,104` decisive matches)
- Evaluates individual match probabilities using `elo_history.parquet` (`elo_diff_pre` computed strictly prior to match date with same-date isolation).
- Never mixes match-level walk-forward updates with Experiment 1 pre-season simulations.

---

## 2. Historical Tournament Formats

- **2008–2010:** 8 teams, semi-finals + final (`2010` also had 3rd-place playoff).
- **2011–2013:** 10 teams (`2011`), 9 teams (`2012–2013`), Page Playoff format.
- **2014–2021:** 8 teams, 14 league matches/team, Page Playoff format.
- **2022–2026:** 10 teams, 14 league matches/team, Page Playoff format.

*(Automated future-perturbation invariance tests in `tests/test_phase5_backtesting.py` verify that altering 2022+ winners produces zero change in 2022 pre-season inputs.)*
