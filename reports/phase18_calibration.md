# Phase 18 — Probability Calibration Analysis

Platt scaling (`LogisticRegression`) and `IsotonicRegression` were fitted **strictly** on `2022–2025` OOF predictions of `elo_baseline` (`n=288`) without accessing `2026`.

- Full numerical breakdown (uncalibrated vs Platt vs Isotonic on locked `2026` holdout) is recorded in `reports/phase18_validation.json` under `calibration_check_on_elo_baseline`.
- On pre-match IPL T20 data, `elo_baseline` already achieved sharp calibration (`OOF ECE = 0.0027`); aggressive post-hoc calibration on small samples adds variance rather than reliable accuracy gains.
