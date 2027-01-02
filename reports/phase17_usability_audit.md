# Phase 17 — Usability Audit

## Improvements Delivered (Preserving Phase 16 Pastel Theme)
- **Eliminated Duplicate Page Headings:** Removed redundant internal `<h2>` headers on `StrategyCentrePage` and `MatchIntelligencePage` so every page uses the single unified `PageHeader` with breadcrumbs and provenance badge, cutting wasted vertical scroll above the fold.
- **Extended Plain-English Glossary (`metricExplanations.ts`):** Added **Ranking Accuracy (`ROC-AUC`)** and **Repeated Tournament Simulation (`Monte Carlo`)** with cricket-specific examples (bringing total documented concepts to `12`).
- **Clearer Direction & Legend Cues:** Added explicit `Lower is better` / `Higher is better` cues on KPI cards (`OverviewPage`, `HistoricalBacktestPage`), added `Legend` and `ChartExplanation` on the Playoff & Final chart, and wired `MetricInfoTooltip` to `Latest Simulation Runs` and `Walk-Forward AUC`.
- **Zero Backend Changes:** All API contracts, prediction models, simulation seeds, and datasets remain untouched.
