# Phase 10 — Match Intelligence Analytics

Implemented modules under `src/match_intelligence/`:

- **Batting & Matchup Intelligence (`batting_intelligence.py`):** innings batting tables, boundary %, and historical batter-vs-bowler matchups supporting optional `before_date` anti-leakage cutoff.
- **Bowling Intelligence (`bowling_intelligence.py`):** overs, runs conceded (excluding byes/legbyes/penalties), bowler wickets, economy, dot-ball %.
- **Partnership Analyzer (`partnership_analyzer.py`):** wicket-by-wicket stands, runs, balls, run rate, 50+ stands count.
- **Momentum Analyzer (`momentum_analyzer.py`):** rolling 12-ball momentum index `(rpo - 8.0) - 1.5 * wickets` bounded to `[-10, +10]`, plus probability swing tracking.
- **Pressure Analyzer (`pressure_analyzer.py`):** 0–100 interpretable pressure index combining required run rate (or setting shortfall), wickets lost, and recent dot-ball burden.
