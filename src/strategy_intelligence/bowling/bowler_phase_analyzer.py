"""Phase-specific bowling effectiveness with empirical Bayes economy shrinkage."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.strategy_intelligence import confidence_tier, shrink_rate

PRIOR_ECON_BY_PHASE = {"powerplay": 7.9, "middle": 7.7, "death": 9.8}
NON_BOWLER_WICKETS = {"run out", "retired hurt", "retired out", "obstructing the field", "handled the ball", "timed out"}


def analyze_bowling_phases(
    deliveries_df: pd.DataFrame,
    team_filter: str | None = None,
    min_balls_per_phase: int = 36,
) -> dict[str, Any]:
    df = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    if team_filter:
        t = team_filter.upper()
        alias_map = {"RCB": {"RCB", "RCB_BLR"}, "DC": {"DC", "DD"}, "PBKS": {"PBKS", "KXIP"}}
        df = df[df["bowling_franchise_id"].astype(str).str.upper().isin(alias_map.get(t, {t}))]

    df["phase"] = "death"
    df.loc[df["over_number"] < 15, "phase"] = "middle"
    df.loc[df["over_number"] < 6, "phase"] = "powerplay"
    df["bowler_runs"] = df["runs_batter"] + df["extras_wides"] + df["extras_noballs"]
    df["is_b_wkt"] = df["is_wicket"].astype(bool) & (~df["wicket_kind"].astype(str).str.lower().isin(NON_BOWLER_WICKETS))
    df["is_dot"] = df["is_legal_ball"].astype(bool) & (df["bowler_runs"] == 0)

    summary_phases: dict[str, Any] = {}
    bowler_profiles: list[dict[str, Any]] = []

    for p in ("powerplay", "middle", "death"):
        sub = df[df["phase"] == p]
        legal = int(sub["is_legal_ball"].sum())
        runs = int(sub["bowler_runs"].sum())
        wkts = int(sub["is_b_wkt"].sum())
        dots = int(sub["is_dot"].sum())
        summary_phases[p] = {
            "legal_balls": legal,
            "runs_conceded": runs,
            "wickets": wkts,
            "economy": round((runs * 6.0) / max(1, legal), 2),
            "strike_rate": round(legal / wkts, 2) if wkts > 0 else None,
            "dot_pct": round((dots / max(1, legal)) * 100.0, 2),
            "confidence": confidence_tier(legal),
        }

        grp = (
            sub.groupby(["bowler_id", "bowler"], as_index=False)
            .agg(legal_balls=("is_legal_ball", "sum"), runs=("bowler_runs", "sum"), wickets=("is_b_wkt", "sum"), dots=("is_dot", "sum"))
        )
        grp = grp[grp["legal_balls"] >= min_balls_per_phase]
        prior_rpb = PRIOR_ECON_BY_PHASE[p] / 6.0
        for r in grp.itertuples(index=False):
            shrunk_econ = shrink_rate(float(r.runs), float(r.legal_balls), prior_rpb, 60.0) * 6.0
            bowler_profiles.append(
                {
                    "player_id": str(r.bowler_id),
                    "player_name": str(r.bowler),
                    "phase": p,
                    "legal_balls": int(r.legal_balls),
                    "runs_conceded": int(r.runs),
                    "wickets": int(r.wickets),
                    "raw_economy": round((r.runs * 6.0) / max(1, r.legal_balls), 2),
                    "shrunk_economy": round(shrunk_econ, 2),
                    "dot_pct": round((r.dots / max(1, r.legal_balls)) * 100.0, 2),
                    "bowling_sr": round(r.legal_balls / r.wickets, 2) if r.wickets > 0 else None,
                    "confidence": confidence_tier(int(r.legal_balls)),
                }
            )

    bowler_profiles.sort(key=lambda x: (x["phase"], x["shrunk_economy"]))
    return {
        "team": team_filter.upper() if team_filter else "ALL",
        "phases": summary_phases,
        "bowler_profiles": bowler_profiles,
    }
