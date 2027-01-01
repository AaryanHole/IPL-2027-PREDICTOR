"""Batting-order position analyzer with empirical Bayes shrinkage."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence import confidence_tier, shrink_rate

PRIOR_SR_BY_GROUP = {"top_1_3": 1.32, "middle_4_5": 1.28, "finisher_6_plus": 1.34}
PRIOR_WEIGHT_BALLS = 60.0


def _pos_group(pos: int) -> str:
    if pos <= 3:
        return "top_1_3"
    if pos <= 5:
        return "middle_4_5"
    return "finisher_6_plus"


def analyze_batting_order(
    deliveries_df: pd.DataFrame,
    team_filter: str | None = None,
    min_balls: int = 30,
) -> list[dict[str, Any]]:
    """Evaluate historical player performance by batting position with shrinkage."""
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    if team_filter:
        t = team_filter.upper()
        alias_map = {"RCB": {"RCB", "RCB_BLR"}, "DC": {"DC", "DD"}, "PBKS": {"PBKS", "KXIP"}}
        allowed = alias_map.get(t, {t})
        df = df[df["batting_franchise_id"].astype(str).str.upper().isin(allowed)]

    df = df[df["supp_bat_pos"].notna()].copy()
    df["pos_int"] = pd.to_numeric(df["supp_bat_pos"], errors="coerce").fillna(0).astype(int)
    df = df[df["pos_int"].between(1, 11)]
    df["pos_group"] = df["pos_int"].apply(_pos_group)
    df["is_faced"] = ~df["is_wide"].astype(bool)
    df["is_boundary"] = df["runs_batter"].isin([4, 6])
    df["is_dot"] = df["is_faced"] & (df["runs_batter"] == 0)

    grp = (
        df.groupby(["batter_id", "batter", "pos_group"], as_index=False)
        .agg(
            runs=("runs_batter", "sum"),
            balls=("is_faced", "sum"),
            boundaries=("is_boundary", "sum"),
            dots=("is_dot", "sum"),
            dismissals=("is_wicket", "sum"),
            innings=("match_id", "nunique"),
        )
    )
    grp = grp[grp["balls"] >= min_balls].copy()

    results: list[dict[str, Any]] = []
    for row in grp.itertuples(index=False):
        prior_rpb = PRIOR_SR_BY_GROUP.get(row.pos_group, 1.30)
        shrunk_rpb = shrink_rate(float(row.runs), float(row.balls), prior_rpb, PRIOR_WEIGHT_BALLS)
        raw_sr = (row.runs / row.balls) * 100.0 if row.balls > 0 else 0.0
        results.append(
            {
                "player_id": str(row.batter_id),
                "player_name": str(row.batter),
                "position_group": str(row.pos_group),
                "innings": int(row.innings),
                "balls": int(row.balls),
                "runs": int(row.runs),
                "raw_strike_rate": round(raw_sr, 2),
                "shrunk_strike_rate": round(shrunk_rpb * 100.0, 2),
                "average": round(row.runs / row.dismissals, 2) if row.dismissals > 0 else None,
                "boundary_pct": round((row.boundaries / row.balls) * 100.0, 2) if row.balls > 0 else 0.0,
                "dot_pct": round((row.dots / row.balls) * 100.0, 2) if row.balls > 0 else 0.0,
                "confidence": confidence_tier(int(row.balls)),
                "sample_warning": row.balls < 120,
            }
        )
    results.sort(key=lambda r: (-r["shrunk_strike_rate"], -r["balls"]))
    return results
