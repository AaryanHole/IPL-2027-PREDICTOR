"""Batter analytics & historical batter-vs-bowler matchup summaries."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.match_intelligence.innings_state import InningsState


def summarize_batting(innings: InningsState) -> dict[str, Any]:
    """Compute structured batting summary for an innings."""
    rows = [b.to_dict() for b in innings.batters.values()]
    rows.sort(key=lambda r: (-r["runs"], r["balls"], r["name"]))
    top = rows[0] if rows else None
    total_balls = sum(r["balls"] for r in rows)
    total_fours = sum(r["fours"] for r in rows)
    total_sixes = sum(r["sixes"] for r in rows)
    boundary_runs = total_fours * 4 + total_sixes * 6
    return {
        "batting_team": innings.batting_team,
        "innings_number": innings.innings_number,
        "batters": rows,
        "top_scorer": top,
        "total_balls_faced": total_balls,
        "boundary_runs": boundary_runs,
        "boundary_pct": round((boundary_runs / innings.runs) * 100.0, 2) if innings.runs > 0 else 0.0,
    }


def batter_vs_bowler_history(
    deliveries_df: pd.DataFrame,
    batter_query: str,
    bowler_query: str,
    before_date: str | None = None,
    matches_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Historical batter-vs-bowler matchup from canonical deliveries.

    If `before_date` and `matches_df` are supplied, strictly excludes matches
    on or after `before_date` to prevent temporal leakage.
    """
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)]
    if before_date and matches_df is not None:
        valid_ids = set(matches_df[matches_df["date"].astype(str) < before_date]["match_id"].astype(str))
        df = df[df["match_id"].astype(str).isin(valid_ids)]

    bat_mask = (df["batter"].astype(str).str.lower() == batter_query.lower()) | (
        df["batter_id"].astype(str).str.lower() == batter_query.lower()
    )
    bowl_mask = (df["bowler"].astype(str).str.lower() == bowler_query.lower()) | (
        df["bowler_id"].astype(str).str.lower() == bowler_query.lower()
    )
    sub = df[bat_mask & bowl_mask]
    if sub.empty:
        return {
            "batter": batter_query,
            "bowler": bowler_query,
            "balls": 0,
            "runs": 0,
            "dismissals": 0,
            "fours": 0,
            "sixes": 0,
            "dots": 0,
            "strike_rate": None,
            "average": None,
            "dot_pct": None,
            "matches": 0,
        }

    non_wide = ~sub["is_wide"].astype(bool)
    balls = int(non_wide.sum())
    runs = int(sub["runs_batter"].sum())
    fours = int((sub["runs_batter"] == 4).sum())
    sixes = int((sub["runs_batter"] == 6).sum())
    dots = int((non_wide & (sub["runs_batter"] == 0)).sum())
    non_bowler = {
        "run out",
        "retired hurt",
        "retired out",
        "obstructing the field",
        "handled the ball",
        "timed out",
    }
    dismissals = int(
        (
            sub["is_wicket"].astype(bool)
            & (~sub["wicket_kind"].astype(str).str.lower().isin(non_bowler))
        ).sum()
    )
    return {
        "batter": str(sub["batter"].iloc[0]),
        "bowler": str(sub["bowler"].iloc[0]),
        "balls": balls,
        "runs": runs,
        "dismissals": dismissals,
        "fours": fours,
        "sixes": sixes,
        "dots": dots,
        "strike_rate": round((runs / balls) * 100.0, 2) if balls > 0 else None,
        "average": round(runs / dismissals, 2) if dismissals > 0 else None,
        "dot_pct": round((dots / balls) * 100.0, 2) if balls > 0 else None,
        "matches": int(sub["match_id"].nunique()),
    }
