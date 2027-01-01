# Phase 12 — Player Matchups

Module: `src/strategy_intelligence/bowling/batter_bowler_matchups.py`

- Evaluates historical batter-vs-bowler encounters with minimum sample gating (`min_balls >= 18` by default, `36+` for validation report).
- Applies empirical Bayes shrinkage toward `130` SR prior (`36`-ball weight) and flags `sample_warning = true` below `48` balls.
- Supports optional `before_date` anti-leakage cutoff.
- Does **not** fabricate swing, seam, pitch behavior, or fielding placement coordinates absent from Cricsheet.
