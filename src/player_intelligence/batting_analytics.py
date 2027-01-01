"""Batting analytics with strict minimum-sample thresholds (never treats missing data as zero)."""

from __future__ import annotations

import numpy as np
import pandas as pd

MIN_BAT_BALLS = 30
MIN_BAT_INNINGS_CONSISTENCY = 3


def compute_player_batting_metrics(player_bat_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate career batting stats per player_id preserving nulls below thresholds."""
    if player_bat_df.empty:
        return pd.DataFrame()

    grp = (
        player_bat_df.groupby("player_id", as_index=False)
        .agg(
            player_name=("player_name", "first"),
            bat_innings=("match_id", "count"),
            bat_runs=("runs", "sum"),
            bat_balls=("balls_faced", "sum"),
            bat_dismissals=("dismissals", "sum"),
            bat_fours=("fours", "sum"),
            bat_sixes=("sixes", "sum"),
            bat_boundaries=("boundaries", "sum"),
            bat_runs_std=("runs", lambda s: float(np.std(s, ddof=1)) if len(s) >= MIN_BAT_INNINGS_CONSISTENCY else np.nan),
        )
    )
    grp["bat_avg"] = np.where(grp["bat_dismissals"] > 0, (grp["bat_runs"] / grp["bat_dismissals"]).round(2), np.nan)
    grp["bat_sr"] = np.where(grp["bat_balls"] >= MIN_BAT_BALLS, (grp["bat_runs"] / grp["bat_balls"] * 100.0).round(2), np.nan)
    grp["bat_boundary_pct"] = np.where(grp["bat_balls"] >= MIN_BAT_BALLS, (grp["bat_boundaries"] / grp["bat_balls"] * 100.0).round(2), np.nan)
    grp["bat_runs_per_inn"] = (grp["bat_runs"] / grp["bat_innings"]).round(2)
    grp["bat_runs_std"] = grp["bat_runs_std"].round(2)
    return grp
