"""Service backing /api/v1/teams endpoints."""

from __future__ import annotations

from typing import Any

import pandas as pd

from backend.app.config import ACTIVE_10_TEAMS, TEAM_COLORS, TEAM_FULL_NAMES
from backend.app.core.exceptions import ResourceNotFoundError
from backend.app.services.data_store import DataStore
from src.feature_engineering.constants import get_franchise_key
from src.simulation.uncertainty import regress_elos


def _validate_team(team_id: str) -> str:
    tid = team_id.strip().upper()
    if tid not in ACTIVE_10_TEAMS:
        raise ResourceNotFoundError(
            f"Unknown or inactive franchise ID: {team_id!r}. Supported: {list(ACTIVE_10_TEAMS)}"
        )
    return tid


def list_team_summaries(store: DataStore) -> list[dict[str, Any]]:
    eda = store.get_json_report("eda_stats.json")
    post_elos = store.get_post_2026_elos()
    reg_elos = regress_elos(post_elos, alpha=0.25)

    win_map = {r["team_key"]: r for r in eda["team_win_summary"]}
    bat_map = {r["bat_key"]: r for r in eda["team_batting_summary"]}
    bowl_map = {r["bowl_key"]: r for r in eda["team_bowling_summary"]}

    summaries: list[dict[str, Any]] = []
    for tid in ACTIVE_10_TEAMS:
        wm = win_map.get(tid, {})
        bm = bat_map.get(tid, {})
        bw = bowl_map.get(tid, {})
        summaries.append(
            {
                "team_id": tid,
                "full_name": TEAM_FULL_NAMES[tid],
                "color": TEAM_COLORS[tid],
                "elo_post_2026": round(post_elos.get(tid, 1500.0), 2),
                "elo_regressed_2027": round(reg_elos.get(tid, 1500.0), 2),
                "decisive_matches": int(wm.get("decisive_matches", 0)),
                "wins": int(wm.get("wins", 0)),
                "win_pct": float(wm.get("win_pct", 0.0)),
                "runs_per_inn": bm.get("runs_per_inn"),
                "bat_strike_rate": bm.get("strike_rate"),
                "bowl_economy": bw.get("economy"),
                "bowl_dot_pct": bw.get("dot_pct"),
                "wkts_per_inn": bw.get("wkts_per_inn"),
            }
        )
    summaries.sort(key=lambda r: r["elo_post_2026"], reverse=True)
    return summaries


def get_team_detail(store: DataStore, team_id: str) -> dict[str, Any]:
    tid = _validate_team(team_id)
    summaries = {r["team_id"]: r for r in list_team_summaries(store)}
    matches = store.get_parquet("matches.parquet")
    elo_df = store.get_parquet("elo_history.parquet")
    tmf = store.get_parquet("team_match_features.parquet")

    # Elo trajectory (one entry per season end + latest match)
    elo_t = elo_df.loc[(elo_df["team1_key"] == tid) | (elo_df["team2_key"] == tid)].copy()
    elo_t["team_elo_post"] = elo_t.apply(
        lambda r: float(r["team1_elo_post"]) if r["team1_key"] == tid else float(r["team2_elo_post"]), axis=1
    )
    season_elo = (
        elo_t.sort_values("date")
        .groupby("season_year", as_index=False)
        .last()[["season_year", "date", "team_elo_post"]]
    )
    elo_history_out = [
        {"season_year": int(r.season_year), "date": str(r.date), "elo": round(float(r.team_elo_post), 2)}
        for r in season_elo.itertuples(index=False)
    ]

    # Season-wise win%
    m_df = matches.loc[matches["outcome_type"] == "normal"].copy()
    m_df["t1_key"] = [get_franchise_key(f, c) for f, c in zip(m_df["team1_franchise_id"], m_df["team1_current_franchise_id"])]
    m_df["t2_key"] = [get_franchise_key(f, c) for f, c in zip(m_df["team2_franchise_id"], m_df["team2_current_franchise_id"])]
    m_team = m_df.loc[(m_df["t1_key"] == tid) | (m_df["t2_key"] == tid)].copy()
    m_team["won"] = m_team.apply(
        lambda r: 1 if ((r["winner_raw"] == r["team1_raw"] and r["t1_key"] == tid) or (r["winner_raw"] == r["team2_raw"] and r["t2_key"] == tid)) else 0,
        axis=1,
    )
    m_team["opp_key"] = m_team.apply(lambda r: r["t2_key"] if r["t1_key"] == tid else r["t1_key"], axis=1)

    season_perf = (
        m_team.groupby("season_year", as_index=False)
        .agg(matches=("match_id", "count"), wins=("won", "sum"))
    )
    season_perf["win_pct"] = (season_perf["wins"] / season_perf["matches"] * 100).round(1)
    season_perf_out = season_perf.to_dict(orient="records")

    # Recent form (latest pre-match row snapshot from team_match_features)
    t_latest = tmf.loc[tmf["team_key"] == tid].sort_values("date").iloc[-1]
    def _clean(val: Any) -> float | None:
        return None if pd.isna(val) else round(float(val), 3)

    recent_form = {
        "as_of_date": str(t_latest["date"]),
        "win_rate_last5": _clean(t_latest["win_rate_last5"]),
        "win_rate_last10": _clean(t_latest["win_rate_last10"]),
        "runs_per_inn_last5": _clean(t_latest["runs_per_inn_last5"]),
        "bowl_econ_last5": _clean(t_latest["bowl_econ_last5"]),
        "bat_death_rpo": _clean(t_latest["bat_death_rpo"]),
        "bowl_death_econ": _clean(t_latest["bowl_death_econ"]),
    }

    # Venue performance (min 5 matches)
    venue_grp = (
        m_team.groupby(["venue_id", "venue_canonical"], as_index=False)
        .agg(matches=("match_id", "count"), wins=("won", "sum"))
    )
    venue_grp = venue_grp.loc[venue_grp["matches"] >= 5].copy()
    venue_grp["win_pct"] = (venue_grp["wins"] / venue_grp["matches"] * 100).round(1)
    venue_grp = venue_grp.sort_values("matches", ascending=False).head(10)

    # Head-to-head vs active 9 rivals
    h2h_rows = []
    for opp in ACTIVE_10_TEAMS:
        if opp == tid:
            continue
        sub = m_team.loc[m_team["opp_key"] == opp]
        if len(sub) > 0:
            w = int(sub["won"].sum())
            h2h_rows.append(
                {
                    "opponent": opp,
                    "matches": int(len(sub)),
                    "wins": w,
                    "losses": int(len(sub) - w),
                    "win_pct": round(w / len(sub) * 100, 1),
                }
            )
    h2h_rows.sort(key=lambda r: r["matches"], reverse=True)

    return {
        "summary": summaries[tid],
        "elo_history": elo_history_out,
        "season_performance": season_perf_out,
        "recent_form": recent_form,
        "venue_performance": venue_grp.to_dict(orient="records"),
        "head_to_head": h2h_rows,
    }


def compare_two_teams(store: DataStore, team1: str, team2: str) -> dict[str, Any]:
    t1 = _validate_team(team1)
    t2 = _validate_team(team2)
    if t1 == t2:
        raise ResourceNotFoundError("Please select two different franchises for comparison.")

    d1 = get_team_detail(store, t1)
    d2 = get_team_detail(store, t2)
    s1, s2 = d1["summary"], d2["summary"]

    h2h = next(
        (r for r in d1["head_to_head"] if r["opponent"] == t2),
        {"opponent": t2, "matches": 0, "wins": 0, "losses": 0, "win_pct": 0.0},
    )

    metrics = [
        {"metric": "Elo (Post-2026)", "team1": s1["elo_post_2026"], "team2": s2["elo_post_2026"]},
        {"metric": "Elo (2027 Regressed)", "team1": s1["elo_regressed_2027"], "team2": s2["elo_regressed_2027"]},
        {"metric": "Career Win %", "team1": s1["win_pct"], "team2": s2["win_pct"]},
        {"metric": "Runs / Innings", "team1": s1["runs_per_inn"], "team2": s2["runs_per_inn"]},
        {"metric": "Batting Strike Rate", "team1": s1["bat_strike_rate"], "team2": s2["bat_strike_rate"]},
        {"metric": "Bowling Economy", "team1": s1["bowl_economy"], "team2": s2["bowl_economy"]},
        {"metric": "Bowling Dot-Ball %", "team1": s1["bowl_dot_pct"], "team2": s2["bowl_dot_pct"]},
    ]

    return {
        "team1": s1,
        "team2": s2,
        "elo_diff": round(s1["elo_regressed_2027"] - s2["elo_regressed_2027"], 2),
        "head_to_head": h2h,
        "comparison_metrics": metrics,
    }
