# Phase 21 — Feature Distribution Analysis (PSI)

Population Stability Index (`PSI`) comparing `2018–2021` vs `2022–2025` and `2022–2025` vs locked `2026` is stored in `reports/phase21/phase21_validation.json`.

- Thresholds: `< 0.10` stable, `0.10–0.20` moderate shift, `>= 0.20` major shift.
- Scoring-era shifts (e.g., higher team run totals) are explicitly separated from true concept drift — a feature shift alone never triggers model replacement.
