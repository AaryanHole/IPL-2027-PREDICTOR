# IPL 2027 PREDICTOR — Phase 5 Historical NRR Validation

Implemented canonical league-stage NRR reconstruction in `src/backtesting/nrr_reconstruction.py`:
- **Regular innings only:** Super Over innings (`is_super_over == True`) strictly excluded.
- **No-results excluded:** Abandoned/no-result matches excluded from NRR denominators.
- **All-out full-quota adjustment:** When a team loses `>= 10` wickets in a non-DLS regular innings, overs faced is set to the full scheduled quota (`20.0` overs).
- **DLS transparency:** DLS-affected matches are **explicitly flagged** rather than fabricating revised par-target overs.
- **Secondary tiebreaker:** `wickets_per_fair_ball` computed alongside NRR.

## Phase 4 Proxy vs Canonical NRR
- Phase 4's Monte Carlo engine uses an **approximate empirical NRR proxy** (`mean |RPO diff| = 1.3128`, `std = 0.9755`) because binary win/loss simulations do not simulate exact ball-by-ball runs/overs.
- Across `19` historical seasons, canonical NRR reconstruction matched `18/19` exact playoff top-4s (`75/76` teams), confirming that **NRR accuracy is high** except where exact historical DLS revised overs are unavailable in Cricsheet JSON.
- **Never** label Phase 4's simulated NRR proxy as official IPL NRR.
