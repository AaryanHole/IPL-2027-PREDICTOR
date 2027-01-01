"""Phase-specific (Powerplay, Middle, Death) player batting & bowling analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd

MIN_PHASE_BALLS = 24  # 4 overs minimum for phase rate metrics


def compute_player_phase_metrics(
    player_bat_df: pd.DataFrame,
    player_bowl_df: pd.DataFrame,
) -> pd.DataFrame:
    """Return phase-wise batting SR and bowling economy per player_id."""
    bat_ph = (
        player_bat_df.groupby("player_id", as_index=False)
        .agg(
            bat_pp_runs=("pp_runs", "sum"),
            bat_pp_balls=("pp_balls", "sum"),
            bat_mid_runs=("mid_runs", "sum"),
            bat_mid_balls=("mid_balls", "sum"),
            bat_death_runs=("death_runs", "sum"),
            bat_death_balls=("death_balls", "sum"),
        )
    )
    for ph in ("pp", "mid", "death"):
        bat_ph[f"bat_{ph}_sr"] = np.where(
            bat_ph[f"bat_{ph}_balls"] >= MIN_PHASE_BALLS,
            (bat_ph[f"bat_{ph}_runs"] / bat_ph[f"bat_{ph}_balls"] * 100.0).round(2),
            np.nan,
        )

    bowl_ph = (
        player_bowl_df.groupby("player_id", as_index=False)
        .agg(
            bowl_pp_runs=("pp_runs", "sum"),
            bowl_pp_balls=("pp_balls", "sum"),
            bowl_mid_runs=("mid_runs", "sum"),
            bowl_mid_balls=("mid_balls", "sum"),
            bowl_death_runs=("death_runs", "sum"),
            bowl_death_balls=("death_balls", "sum"),
        )
    )
    for ph in ("pp", "mid", "death"):
        bowl_ph[f"bowl_{ph}_econ"] = np.where(
            bowl_ph[f"bowl_{ph}_balls"] >= MIN_PHASE_BALLS,
            (bowl_ph[f"bowl_{ph}_runs"] / bowl_ph[f"bowl_{ph}_balls"] * 6.0).round(2),
            np.nan,
        )

    merged = bat_ph.merge(bowl_ph, on="player_id", how="outer")
    return merged
