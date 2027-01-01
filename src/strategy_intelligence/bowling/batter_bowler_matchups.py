"""Shrinkage-backed historical batter-vs-bowler matchup analyzer."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence import confidence_tier, shrink_rate

NON_BOWLER_WICKETS = {"run out", "retired hurt", "retired out", "obstructing the field", "handled the ball", "timed out"}


def compute_top_matchups(
    deliveries_df: pd.DataFrame,
    batter_query: str | None = None,
    bowler_query: str | None = None,
    min_balls: int = 18,
    limit: int = 30,
    before_date: str | None = None,
    matches_df: pd.DataFrame | None = None,
) -> list[dict[str, Any]]:
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    if before_date and matches_df is not None:
        valid_ids = set(matches_df[matches_df["date"].astype(str) < before_date]["match_id"].astype(str))
        df = df[df["match_id"].astype(str).isin(valid_ids)]

    if batter_query:
        q = batter_query.lower()
        df = df[df["batter"].astype(str).str.lower().str.contains(q, regex=False)]
    if bowler_query:
        q = bowler_query.lower()
        df = df[df["bowler"].astype(str).str.lower().str.contains(q, regex=False)]

    df["is_faced"] = ~df["is_wide"].astype(bool)
    df["is_b_wkt"] = df["is_wicket"].astype(bool) & (~df["wicket_kind"].astype(str).str.lower().isin(NON_BOWLER_WICKETS))
    df["is_dot"] = df["is_faced"] & (df["runs_batter"] == 0)

    grp = (
        df.groupby(["batter_id", "batter", "bowler_id", "bowler"], as_index=False)
        .agg(
            balls=("is_faced", "sum"),
            runs=("runs_batter", "sum"),
            dismissals=("is_b_wkt", "sum"),
            dots=("is_dot", "sum"),
            matches=("match_id", "nunique"),
        )
    )
    grp = grp[grp["balls"] >= min_balls].copy()
    grp = grp.sort_values(["balls", "dismissals"], ascending=[False, False]).head(limit)

    out: list[dict[str, Any]] = []
    for r in grp.itertuples(index=False):
        shrunk_rpb = shrink_rate(float(r.runs), float(r.balls), 1.30, 36.0)
        out.append(
            {
                "batter_id": str(r.batter_id),
                "batter": str(r.batter),
                "bowler_id": str(r.bowler_id),
                "bowler": str(r.bowler),
                "matches": int(r.matches),
                "balls": int(r.balls),
                "runs": int(r.runs),
                "dismissals": int(r.dismissals),
                "raw_strike_rate": round((r.runs / max(1, r.balls)) * 100.0, 2),
                "shrunk_strike_rate": round(shrunk_rpb * 100.0, 2),
                "dot_pct": round((r.dots / max(1, r.balls)) * 100.0, 2),
                "average": round(r.runs / r.dismissals, 2) if r.dismissals > 0 else None,
                "confidence": confidence_tier(int(r.balls), min_low=18, min_med=48, min_high=90),
                "sample_warning": r.balls < 48,
            }
        )
    return out
