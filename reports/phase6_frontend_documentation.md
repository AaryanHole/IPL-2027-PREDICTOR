# IPL 2027 PREDICTOR — Phase 6 Frontend Documentation

## 1. Stack
- React 18, TypeScript, Vite 5, Tailwind CSS 3, Recharts, Lucide React
- Tests: Vitest + React Testing Library + jsdom

## 2. Pages Implemented (`frontend/src/pages/`)
1. **Overview (`OverviewPage.tsx`)** — Championship leaderboard, playoff/final bar charts, standings table with 95% MC sampling CIs, disclaimer & limitations.
2. **Team Analytics (`TeamAnalyticsPage.tsx`)** — Selector across all 10 active franchises, KPI cards, season-end Elo line chart, season win% bar chart, H2H & venue tables.
3. **Match Predictor (`MatchPredictorPage.tsx`)** — Interactive pre-toss predictor with Team 1/2 dropdowns, Swap button (verified exact symmetry), regression slider, probability bar, context & limitations.
4. **Simulator (`SimulatorPage.tsx`)** — Async job submission across Scenarios A–F, count & seed controls, live polling status, bar chart & results table.
5. **Scenario Analysis (`ScenarioAnalysisPage.tsx`)** — Grouped comparison bar chart across Scenarios A–F and assumption cards.
6. **Historical Backtesting (`HistoricalBacktestPage.tsx`)** — Phase 5 metrics (`18/19` points-table match, walk-forward AUC `0.5262`, top-3 coverage `52.9%`), season bar chart, and baseline comparison table.
7. **Model Insights (`ModelInsightsPage.tsx`)** — Expanding-window CV vs locked 2026 holdout comparison chart, metrics table, and scientific limitations.

## 3. Design System
- Deep navy palette (`#070b14` / `#0c1222` / `#131c33`) with restrained sky/violet/emerald/amber accents.
- Reusable `LoadingView`, `ErrorView`, and `EmptyView` states.
- Responsive sidebar layout collapsing cleanly on mobile viewports.
