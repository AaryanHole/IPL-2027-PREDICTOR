"""Recent form analytics (last 10 appearances prior to prediction cutoff)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_player_recent_form(
    player_bat_df: pd.DataFrame,
    player_bowl_df: pd.DataFrame,
    match_dates_df: pd.DataFrame,
    window: int = 10,
) -> pd.DataFrame:
    """Compute rolling recent batting & bowling form per player_id."""
    dates = match_dates_df[["match_id", "date"]]

    bat = player_bat_df.merge(dates, on="match_id", how="left").sort_values(["player_id", "date", "match_id"])
    bat_recent = bat.groupby("player_id", as_index=False).tail(window)
    bat_form = (
        bat_recent.groupby("player_id", as_index=False)
        .agg(recent_bat_inn=("match_id", "count"), recent_bat_runs=("runs", "sum"), recent_bat_balls=("balls_faced", "sum"))
    )
    bat_form["recent_bat_runs_avg"] = (bat_form["recent_bat_runs"] / bat_form["recent_bat_inn"]).round(2)
    bat_form["recent_bat_sr"] = np.where(
        bat_form["recent_bat_balls"] >= 18,
        (bat_form["recent_bat_runs"] / bat_form["recent_bat_balls"] * 100.0).round(2),
        np.nan,
    )

    bowl = player_bowl_df.merge(dates, on="match_id", how="left").sort_values(["player_id", "date", "match_id"])
    bowl_recent = bowl.groupby("player_id", as_index=False).tail(window)
    bowl_form = (
        bowl_recent.groupby("player_id", as_index=False)
        .agg(
            recent_bowl_inn=("match_id", "count"),
            recent_bowl_wkts=("wickets", "sum"),
            recent_bowl_runs=("runs_conceded", "sum"),
            recent_bowl_balls=("legal_balls", "sum"),
        )
    )
    bowl_form["recent_bowl_econ"] = np.where(
        bowl_form["recent_bowl_balls"] >= 18,
        (bowl_form["recent_bowl_runs"] / bowl_form["recent_bowl_balls"] * 6.0).round(2),
        np.nan,
    )
    bowl_form["recent_bowl_wkts_avg"] = (bowl_form["recent_bowl_wkts"] / bowl_form["recent_bowl_inn"]).round(2)

    return bat_form.merge(bowl_form, on="player_id", how="outer")
