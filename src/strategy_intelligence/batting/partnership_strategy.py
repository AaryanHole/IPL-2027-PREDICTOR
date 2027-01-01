"""Historical partnership intelligence & chase success breakdown."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence import confidence_tier


def analyze_team_partnerships(
    deliveries_df: pd.DataFrame,
    matches_df: pd.DataFrame,
    team_filter: str | None = None,
    min_balls: int = 24,
    limit: int = 25,
) -> dict[str, Any]:
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    if team_filter:
        t = team_filter.upper()
        alias_map = {"RCB": {"RCB", "RCB_BLR"}, "DC": {"DC", "DD"}, "PBKS": {"PBKS", "KXIP"}}
        df = df[df["batting_franchise_id"].astype(str).str.upper().isin(alias_map.get(t, {t}))]

    # Canonical unordered batting pair key
    b1 = df["batter"].astype(str)
    b2 = df["non_striker"].astype(str)
    df["pair_a"] = b1.where(b1 <= b2, b2)
    df["pair_b"] = b2.where(b1 <= b2, b1)
    df["is_faced"] = ~df["is_wide"].astype(bool)

    winners = matches_df[["match_id", "winner_franchise_id"]].copy()
    winners["match_id"] = winners["match_id"].astype(str)
    df["match_id"] = df["match_id"].astype(str)
    df = df.merge(winners, on="match_id", how="left")
    df["won_match"] = df["batting_franchise_id"].astype(str) == df["winner_franchise_id"].astype(str)

    stands = (
        df.groupby(["pair_a", "pair_b"], as_index=False)
        .agg(
            runs=("runs_total", "sum"),
            balls=("is_legal_ball", "sum"),
            matches=("match_id", "nunique"),
            wickets=("wickets_count", "sum"),
            win_matches=("won_match", "mean"),
        )
    )
    stands = stands[stands["balls"] >= min_balls].copy()
    stands["run_rate"] = (stands["runs"] * 6.0) / stands["balls"].clip(lower=1)
    stands["runs_per_match"] = stands["runs"] / stands["matches"].clip(lower=1)
    stands = stands.sort_values(["runs", "run_rate"], ascending=[False, False]).head(limit)

    items: list[dict[str, Any]] = []
    for r in stands.itertuples(index=False):
        items.append(
            {
                "batter1": str(r.pair_a),
                "batter2": str(r.pair_b),
                "matches": int(r.matches),
                "runs": int(r.runs),
                "balls": int(r.balls),
                "run_rate": round(float(r.run_rate), 2),
                "runs_per_match": round(float(r.runs_per_match), 1),
                "wickets_lost": int(r.wickets),
                "match_win_rate_when_batting": round(float(r.win_matches) * 100.0, 1),
                "confidence": confidence_tier(int(r.balls), min_low=24, min_med=90, min_high=240),
            }
        )
    return {"team": team_filter.upper() if team_filter else "ALL", "count": len(items), "partnerships": items}
