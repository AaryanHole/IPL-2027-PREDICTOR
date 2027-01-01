"""Sequential historical Cricsheet match replay engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.match_intelligence.batting_intelligence import summarize_batting
from src.match_intelligence.bowling_intelligence import summarize_bowling
from src.match_intelligence.delivery_processor import apply_delivery
from src.match_intelligence.match_probability import DynamicWinProbabilityEngine
from src.match_intelligence.match_state import MatchState
from src.match_intelligence.momentum_analyzer import compute_momentum_series
from src.match_intelligence.partnership_analyzer import analyze_partnerships
from src.match_intelligence.pressure_analyzer import compute_pressure_index
from src.match_intelligence.win_probability_history import WinProbabilityHistory

REPO_ROOT = Path(__file__).resolve().parents[2]


def _event_label(row: dict[str, Any]) -> str:
    if bool(row.get("is_wicket", False)):
        return f"W ({row.get('wicket_kind') or 'out'})"
    if bool(row.get("is_wide", False)):
        return f"{int(row.get('runs_total', 1))}wd"
    if bool(row.get("is_noball", False)):
        return f"{int(row.get('runs_total', 1))}nb"
    rb = int(row.get("runs_batter", 0))
    rt = int(row.get("runs_total", rb))
    if rb == 6:
        return "6"
    if rb == 4:
        return "4"
    if int(row.get("extras_byes", 0)) > 0:
        return f"{rt}b"
    if int(row.get("extras_legbyes", 0)) > 0:
        return f"{rt}lb"
    return str(rt)


def replay_match(
    match_id: str,
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    prob_engine: DynamicWinProbabilityEngine | None = None,
) -> dict[str, Any]:
    """Replay a historical IPL match ball-by-ball and return full intelligence payload."""
    m_sub = matches_df[matches_df["match_id"].astype(str) == str(match_id)]
    if m_sub.empty:
        raise ValueError(f"Unknown match_id: {match_id}")
    mrow = m_sub.iloc[0]

    d_sub = deliveries_df[deliveries_df["match_id"].astype(str) == str(match_id)].copy()
    d_sub = d_sub.sort_values(["innings_number", "over_number", "delivery_in_innings"], kind="mergesort")

    team1 = str(mrow.get("team1_franchise_id") or mrow.get("team1_raw"))
    team2 = str(mrow.get("team2_franchise_id") or mrow.get("team2_raw"))
    state = MatchState(
        match_id=str(match_id),
        season_year=int(mrow.get("season_year", 0)),
        date=str(mrow.get("date", "")),
        team1=team1,
        team2=team2,
        venue=str(mrow.get("venue_canonical") or mrow.get("venue_raw") or "Unknown"),
        venue_id=str(mrow.get("venue_id")) if pd.notna(mrow.get("venue_id")) else None,
        overs_limit=int(mrow.get("overs", 20)) if pd.notna(mrow.get("overs")) else 20,
        balls_per_over=int(mrow.get("balls_per_over", 6)) if pd.notna(mrow.get("balls_per_over")) else 6,
        toss_winner=str(mrow.get("toss_winner_franchise_id")) if pd.notna(mrow.get("toss_winner_franchise_id")) else None,
        toss_decision=str(mrow.get("toss_decision")) if pd.notna(mrow.get("toss_decision")) else None,
        result_method=str(mrow.get("result_method")) if pd.notna(mrow.get("result_method")) else None,
        outcome_type=str(mrow.get("outcome_type", "normal")),
        actual_winner=str(mrow.get("winner_franchise_id")) if pd.notna(mrow.get("winner_franchise_id")) else None,
    )

    engine = prob_engine or DynamicWinProbabilityEngine()
    history = WinProbabilityHistory(match_id=str(match_id), team1=team1, team2=team2)
    timeline: list[dict[str, Any]] = []

    seq = 0
    for row in d_sub.to_dict(orient="records"):
        state, applied = apply_delivery(state, row)
        if not applied:
            continue
        inn = state.current_innings
        if inn is None:
            continue
        seq += 1
        p1 = engine.predict_team1_prob(
            team1=team1,
            batting_team=inn.batting_team,
            innings_number=inn.innings_number,
            runs=inn.runs,
            wickets_remaining=inn.wickets_remaining,
            balls_remaining=inn.balls_remaining,
            target=inn.target,
            overs_limit=inn.overs_limit,
            is_super_over=inn.is_super_over,
        )
        ev_label = _event_label(row)
        ev = history.record(
            seq=seq,
            innings_number=inn.innings_number,
            overs_str=inn.overs_str,
            score=f"{inn.runs}/{inn.wickets}",
            runs=inn.runs,
            wickets=inn.wickets,
            target=inn.target,
            rrr=inn.required_run_rate,
            crr=inn.current_run_rate,
            prob_team1=p1,
            event_label=ev_label,
            is_wicket=bool(row.get("is_wicket", False)),
            is_legal_ball=bool(row.get("is_legal_ball", True)),
            runs_total=int(row.get("runs_total", 0)),
        )
        ev["batting_team"] = inn.batting_team
        ev["bowling_team"] = inn.bowling_team
        ev["batter"] = str(row.get("batter", ""))
        ev["bowler"] = str(row.get("bowler", ""))
        ev["non_striker"] = str(row.get("non_striker", ""))
        ev["runs_batter"] = int(row.get("runs_batter", 0))
        ev["runs_extras"] = int(row.get("runs_extras", 0))
        ev["is_super_over"] = bool(inn.is_super_over)
        ev["wicket_kind"] = str(row.get("wicket_kind")) if pd.notna(row.get("wicket_kind")) else None
        ev["player_out"] = str(row.get("player_out")) if pd.notna(row.get("player_out")) else None
        ev["batter_runs_so_far"] = inn.batters[str(row.get("batter_id") or row.get("batter"))].runs if str(row.get("batter_id") or row.get("batter")) in inn.batters else 0
        ev["batter_balls_so_far"] = inn.batters[str(row.get("batter_id") or row.get("batter"))].balls_faced if str(row.get("batter_id") or row.get("batter")) in inn.batters else 0
        ev["bowler_figures_so_far"] = (
            f"{inn.bowlers[str(row.get('bowler_id') or row.get('bowler'))].wickets}/{inn.bowlers[str(row.get('bowler_id') or row.get('bowler'))].runs_conceded}"
            if str(row.get("bowler_id") or row.get("bowler")) in inn.bowlers
            else "0/0"
        )
        timeline.append(ev)

    state.is_complete = True
    momentum = compute_momentum_series(timeline, window_balls=12)

    innings_analytics: dict[str, Any] = {}
    for k, inn in sorted(state.innings.items()):
        innings_analytics[str(k)] = {
            "batting": summarize_batting(inn),
            "bowling": summarize_bowling(inn),
            "partnerships": analyze_partnerships(inn),
            "pressure": compute_pressure_index(inn),
        }

    return {
        "source": "historical_replay_cricsheet",
        "is_live": False,
        "model_name": engine.model_name,
        "match_state": state.snapshot(),
        "actual_winner": state.actual_winner,
        "deliveries_count": len(timeline),
        "timeline": timeline,
        "probability_history": history.to_dict(),
        "momentum": momentum,
        "analytics": innings_analytics,
    }
