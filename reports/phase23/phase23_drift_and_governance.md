# Phase 23 — Calibration Drift & Governance Audit

## Calibration Drift Detection (Page-Hinkley, `2022–2025` OOF)

- **Summary:** No statistically significant calibration drift detected.
- **Abs residual drift detected:** `False` (max stat: `0.1408`, threshold: `1.5`)
- **Brier score drift detected:** `False` (max stat: `0.1445`, threshold: `1.5`)

## Governance Audit Log

| Candidate | Decision | Δ Log Loss | ECE Delta | Sig. 95% | Reason |
| --- | --- | ---: | ---: | --- | --- |
| `platt_scaling` | `rejected` | -0.00247 | +0.02373 | No | Paired 95% CI does not show statistically significant Log Loss gain (delta=-0.00247, CI=[-0.00993, 0.00471]). |
| `temperature_scaling` | `rejected` | -0.00413 | +0.00054 | No | Paired 95% CI does not show statistically significant Log Loss gain (delta=-0.00413, CI=[-0.00881, 0.00039]). |
| `isotonic_regression` | `rejected` | +0.00110 | +0.01614 | No | Paired 95% CI does not show statistically significant Log Loss gain (delta=+0.00110, CI=[-0.00488, 0.007]). |
| `beta_calibration` | `rejected` | -0.00261 | +0.02370 | No | Paired 95% CI does not show statistically significant Log Loss gain (delta=-0.00261, CI=[-0.01019, 0.00467]). |
