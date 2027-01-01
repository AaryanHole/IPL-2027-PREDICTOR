"""Team-level bowling strategy synthesis."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence.bowling.bowler_phase_analyzer import analyze_bowling_phases
from src.strategy_intelligence.bowling.bowling_role_classifier import classify_bowling_roles


def evaluate_team_bowling_strategy(
    deliveries_df: pd.DataFrame,
    team_id: str,
    before_date: str | None = None,
    matches_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    df = deliveries_df
    if before_date and matches_df is not None:
        allowed_ids = set(matches_df[matches_df["date"].astype(str) < before_date]["match_id"].astype(str))
        df = df[df["match_id"].astype(str).isin(allowed_ids)]

    res = analyze_bowling_phases(df, team_filter=team_id, min_balls_per_phase=36)
    roles = classify_bowling_roles(res["bowler_profiles"])[:20]

    return {
        "team_id": team_id.upper(),
        "before_date": before_date,
        "phase_profile": res["phases"],
        "bowler_profiles": res["bowler_profiles"][:30],
        "bowler_roles": roles,
        "methodology": "Empirical Bayes shrinkage toward phase-specific economy prior (60-ball weight).",
        "rules_note": "Standard IPL 20-over bowling cap enforced: max 4 overs per bowler.",
    }
