# Phase 23 — Adaptive Prediction Calibration & Reliability Summary

- **Generated:** `2027-01-02T13:39:47Z`
- **Seed:** `42`
- **Protected baseline:** `phase18_damped_elo` (unchanged)
- **OOF validation window:** `2022–2025` (`n=288` decisive matches)
- **Locked holdout:** `2026` (`n=72` decisive matches, never used for selection)
- **Extended calibration history:** `2015–2025` walk-forward OOF (`n=766`)

## Governance Decision

**Decision:** `retain_phase18_damped_elo_uncalibrated`

No post-hoc calibrator achieved a statistically significant 95% paired bootstrap Log Loss improvement over phase18_damped_elo (OOF LL=0.69840, ECE=0.00274). Retaining the protected uncalibrated baseline prevents overfitting on small T20 samples.

## Walk-Forward Method Comparison (`2022–2025` OOF)

| Method | Log Loss | Brier | ECE (eq) | ECE (q) | Slope | Intercept | ΔLL vs Base | 95% Bootstrap CI | Sig. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `uncalibrated_baseline` | 0.69840 | 0.25261 | 0.00274 | 0.04070 | -1.474 | +0.018 | — | — | baseline |
| `platt_scaling` | 0.69593 | 0.25139 | 0.02647 | 0.06487 | -4.167 | -0.369 | -0.00247 | [-0.00993, +0.00471] | No |
| `temperature_scaling` | 0.69426 | 0.25056 | 0.00328 | 0.03466 | -5.746 | +0.018 | -0.00413 | [-0.00881, +0.00039] | No |
| `isotonic_regression` | 0.69950 | 0.25316 | 0.01888 | 0.07472 | -3.329 | -0.190 | +0.00110 | [-0.00488, +0.00700] | No |
| `beta_calibration` | 0.69579 | 0.25132 | 0.02644 | 0.06486 | -4.103 | -0.363 | -0.00261 | [-0.01019, +0.00467] | No |

## Locked 2026 Holdout (Evaluation Only)

| Method | Log Loss | Brier | ECE (eq) | Slope | Intercept | ΔLL vs Base | 95% CI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `uncalibrated_baseline` | 0.69131 | 0.24908 | 0.12275 | 0.902 | -0.504 | — | — |
| `platt_scaling` | 0.68494 | 0.24590 | 0.10757 | 0.037 | -0.508 | -0.00637 | [-0.01758, +0.00511] |
| `temperature_scaling` | 0.69295 | 0.24990 | 0.12483 | 0.809 | -0.510 | +0.00164 | [-0.00741, +0.01044] |
| `isotonic_regression` | 0.68638 | 0.24662 | 0.11118 | 0.861 | -0.463 | -0.00493 | [-0.01336, +0.00347] |
| `beta_calibration` | 0.68497 | 0.24592 | 0.10761 | 0.037 | -0.508 | -0.00634 | [-0.01759, +0.00519] |
