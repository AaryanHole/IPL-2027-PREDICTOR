# Phase 12 — Tactical What-If Simulation Results

Module: `src/strategy_intelligence/simulation/tactical_simulator.py`

- Seeded, reproducible vectorized Monte Carlo comparison (`5,000` sims, `seed=42`) evaluating a baseline vs alternative 2-over approach from chase state `110/4` chasing `175` with `42` balls left:
  - Baseline mean win probability: **`0.6159`**
  - Alternative mean win probability: **`0.7399`**
  - Expected delta: **`+0.1240`**
- Separately reports Monte Carlo **sampling 95% CI** from real-world model/execution uncertainty.
- Preserves the Phase 4 tournament Monte Carlo engine untouched.
