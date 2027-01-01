"""Phase-specific batting analytics: Powerplay (0-5), Middle (6-14), Death (15-19)."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence import confidence_tier, shrink_rate

PRIOR_RPB = {"powerplay": 1.30, "middle": 1.25, "death": 1.62}


def analyze_batting_phases(
    deliveries_df: pd.DataFrame,
    team_filter: str | None = None,
) -> dict[str, Any]:
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    if team_filter:
        t = team_filter.upper()
        alias_map = {"RCB": {"RCB", "RCB_BLR"}, "DC": {"DC", "DD"}, "PBKS": {"PBKS", "KXIP"}}
        df = df[df["batting_franchise_id"].astype(str).str.upper().isin(alias_map.get(t, {t}))]

    df["phase"] = "death"
    df.loc[df["over_number"] < 15, "phase"] = "middle"
    df.loc[df["over_number"] < 6, "phase"] = "powerplay"
    df["is_faced"] = ~df["is_wide"].astype(bool)
    df["is_boundary"] = df["runs_batter"].isin([4, 6])
    df["is_dot"] = df["is_faced"] & (df["runs_batter"] == 0)

    phases: dict[str, Any] = {}
    for p in ("powerplay", "middle", "death"):
        sub = df[df["phase"] == p]
        balls = int(sub["is_faced"].sum())
        runs = int(sub["runs_total"].sum())
        bat_runs = int(sub["runs_batter"].sum())
        bounds = int(sub["is_boundary"].sum())
        dots = int(sub["is_dot"].sum())
        wkts = int(sub["wickets_count"].sum())
        rpb = shrink_rate(float(bat_runs), float(balls), PRIOR_RPB[p], 60.0)
        phases[p] = {
            "runs_total": runs,
            "runs_batter": bat_runs,
            "balls_faced": balls,
            "wickets_lost": wkts,
            "run_rate": round((runs * 6.0) / max(1, int(sub["is_legal_ball"].sum())), 2),
            "strike_rate": round((bat_runs / max(1, balls)) * 100.0, 2),
            "shrunk_strike_rate": round(rpb * 100.0, 2),
            "boundary_pct": round((bounds / max(1, balls)) * 100.0, 2),
            "balls_per_boundary": round(balls / bounds, 2) if bounds > 0 else None,
            "dot_pct": round((dots / max(1, balls)) * 100.0, 2),
            "balls_per_wicket": round(balls / wkts, 2) if wkts > 0 else None,
            "confidence": confidence_tier(balls),
        }
    return {"team": team_filter.upper() if team_filter else "ALL", "phases": phases}
