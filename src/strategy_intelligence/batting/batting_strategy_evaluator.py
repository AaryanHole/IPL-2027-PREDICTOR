"""Team-level batting strategy synthesis."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence.batting.batting_order_analyzer import analyze_batting_order
from src.strategy_intelligence.batting.batting_role_optimizer import classify_batting_roles
from src.strategy_intelligence.batting.phase_batting_analyzer import analyze_batting_phases


def evaluate_team_batting_strategy(
    deliveries_df: pd.DataFrame,
    team_id: str,
    before_date: str | None = None,
    matches_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    df = deliveries_df
    if before_date and matches_df is not None:
        allowed_ids = set(matches_df[matches_df["date"].astype(str) < before_date]["match_id"].astype(str))
        df = df[df["match_id"].astype(str).isin(allowed_ids)]

    phases = analyze_batting_phases(df, team_filter=team_id)
    order_rows = analyze_batting_order(df, team_filter=team_id, min_balls=30)
    roles = classify_batting_roles(order_rows[:25])

    return {
        "team_id": team_id.upper(),
        "before_date": before_date,
        "phase_profile": phases["phases"],
        "batting_order_profiles": roles,
        "methodology": "Empirical Bayes shrinkage toward position-group prior (60-ball weight).",
        "disclaimer": "Historical evidence only; small samples flagged with sample_warning=true.",
    }
