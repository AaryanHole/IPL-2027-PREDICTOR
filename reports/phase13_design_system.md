# Phase 13 — Design System

- **Canvas:** `#090e1a` (solid deep-navy; removed decorative radial glows)
- **Surfaces:** `#0c1220` (sidebar/header), `#0e1526` (`.panel`), `#0b1120` (`.panel-subtle`)
- **Borders:** subtle `slate-800` (`#1e293b`), crisp `rounded-xl` / `rounded-lg` geometry
- **Typography:** tabular numerals on all KPI values & data tables, uppercase tracking on `.kpi-label`
- **Restrained Accent Palette:** primary sky (`#38bdf8`), semantic statuses only (emerald = positive/high, amber = caution/low/replay, rose = error/insufficient, violet = periodic scorecard)
- **Reusable Explanation System (`frontend/src/components/ExplanationSystem.tsx`):** `MetricInfoTooltip`, `MetricExplanation`, `ChartExplanation`, `MethodologyPanel`, `DataSourceLabel`, `ConfidenceIndicator`, `SampleSizeIndicator`, `LimitationNotice`
- **Global Glossary:** slide-over `GlossaryDrawer` accessible from any page via the sidebar footer
