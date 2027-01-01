"""Bowling analytics using legal deliveries only and strict minimum-sample thresholds."""

from __future__ import annotations

import numpy as np
import pandas as pd

MIN_BOWL_BALLS = 30


def compute_player_bowling_metrics(player_bowl_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate career bowling stats per player_id preserving nulls below thresholds."""
    if player_bowl_df.empty:
        return pd.DataFrame()

    grp = (
        player_bowl_df.groupby("player_id", as_index=False)
        .agg(
            player_name=("player_name", "first"),
            bowl_innings=("match_id", "count"),
            bowl_runs=("runs_conceded", "sum"),
            bowl_balls=("legal_balls", "sum"),
            bowl_wickets=("wickets", "sum"),
            bowl_dots=("dot_balls", "sum"),
            bowl_boundaries_conceded=("boundaries_conceded", "sum"),
        )
    )
    grp["bowl_econ"] = np.where(grp["bowl_balls"] >= MIN_BOWL_BALLS, (grp["bowl_runs"] / grp["bowl_balls"] * 6.0).round(2), np.nan)
    grp["bowl_sr"] = np.where(grp["bowl_wickets"] > 0, (grp["bowl_balls"] / grp["bowl_wickets"]).round(2), np.nan)
    grp["bowl_dot_pct"] = np.where(grp["bowl_balls"] >= MIN_BOWL_BALLS, (grp["bowl_dots"] / grp["bowl_balls"] * 100.0).round(2), np.nan)
    grp["bowl_boundary_conceded_pct"] = np.where(grp["bowl_balls"] >= MIN_BOWL_BALLS, (grp["bowl_boundaries_conceded"] / grp["bowl_balls"] * 100.0).round(2), np.nan)
    return grp
