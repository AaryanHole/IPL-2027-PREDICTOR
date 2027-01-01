"""Unified Player Intelligence table builder with strict temporal cutoff support."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.feature_engineering.aggregators import aggregate_match_innings_stats

from .batting_analytics import compute_player_batting_metrics
from .bowling_analytics import compute_player_bowling_metrics
from .phase_analytics import compute_player_phase_metrics
from .player_form import compute_player_recent_form
from .player_role_classifier import classify_player_role
from .player_strength import compute_player_strength_scores


def build_player_intelligence(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    players_df: pd.DataFrame,
    cutoff_date: str | None = None,
    wk_player_ids: set[str] | None = None,
) -> pd.DataFrame:
    """
    Build comprehensive player intelligence strictly from matches with
    date < cutoff_date (or all completed matches if cutoff_date is None).
    """
    if cutoff_date is not None:
        elig_matches = matches_df.loc[matches_df["date"] < cutoff_date].copy()
    else:
        elig_matches = matches_df.copy()

    elig_ids = set(elig_matches["match_id"].astype(str))
    elig_deliv = deliveries_df.loc[deliveries_df["match_id"].astype(str).isin(elig_ids)].copy()

    _, _, pbat, pbowl = aggregate_match_innings_stats(elig_deliv)
    bat_df = compute_player_batting_metrics(pbat)
    bowl_df = compute_player_bowling_metrics(pbowl)
    phase_df = compute_player_phase_metrics(pbat, pbowl)
    form_df = compute_player_recent_form(pbat, pbowl, elig_matches, window=10)

    # Experience (appearances strictly before cutoff)
    exp_bat = pbat[["match_id", "player_id"]].drop_duplicates()
    exp_bowl = pbowl[["match_id", "player_id"]].drop_duplicates()
    exp_all = (
        pd.concat([exp_bat, exp_bowl], ignore_index=True)
        .drop_duplicates()
        .groupby("player_id", as_index=False)
        .agg(ipl_matches_prior=("match_id", "count"))
    )

    merged = (
        players_df[["player_id", "player_name", "matches_listed", "last_match_date"]]
        .merge(exp_all, on="player_id", how="inner")
        .merge(bat_df.drop(columns=["player_name"], errors="ignore"), on="player_id", how="left")
        .merge(bowl_df.drop(columns=["player_name"], errors="ignore"), on="player_id", how="left")
        .merge(phase_df, on="player_id", how="left")
        .merge(form_df, on="player_id", how="left")
    )

    wk_ids = wk_player_ids or set()
    rows_out: list[dict[str, Any]] = []
    for rec in merged.to_dict(orient="records"):
        bat_b = int(rec["bat_balls"]) if pd.notna(rec.get("bat_balls")) else 0
        bowl_b = int(rec["bowl_balls"]) if pd.notna(rec.get("bowl_balls")) else 0
        rec["role"] = classify_player_role(bat_b, bowl_b, is_wk_hint=(rec["player_id"] in wk_ids))
        scores = compute_player_strength_scores(rec)
        rec.update(scores)
        rows_out.append(rec)

    out_df = pd.DataFrame(rows_out)
    out_df = out_df.sort_values(
        by=["overall_rating", "ipl_matches_prior"],
        ascending=[False, False],
        na_position="last",
    ).reset_index(drop=True)
    return out_df


def save_player_intelligence(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, engine="pyarrow", compression="snappy", index=False)
