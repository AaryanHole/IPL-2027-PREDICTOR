# Phase 14 — Usability Refinement Summary

- Added plain-English `MetricInfoTooltip` controls directly onto key metrics in `OverviewPage`, `HistoricalBacktestPage`, and `ModelInsightsPage` (joining `StrategyCentrePage`).
- Replaced raw `OOF LogLoss` / `OOF Brier` headers with `Validation Log Loss` / `Validation Brier` while retaining exact technical definitions inside tooltips and the global `Metrics Glossary`.
- Added contextual `ChartExplanation` captions under primary visualizations and expandable `MethodologyPanel` on `OverviewPage`.
- Verified all 15 pages display consistent `PageHeader` breadcrumbs and explicit data provenance badges (`SIMULATED DATA`, `HISTORICAL DATA`, `HISTORICAL REPLAY`, `VERIFIED SQUAD`).
