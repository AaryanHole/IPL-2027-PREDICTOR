"""Phase 10 — Ball-by-Ball Match Intelligence, Dynamic Win Probability & Replay API."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.match_intelligence.batting_intelligence import batter_vs_bowler_history
from src.match_intelligence.live_adapter import HistoricalReplayProvider
from src.match_intelligence.match_probability import (
    METRICS_PATH,
    DynamicWinProbabilityEngine,
    baseline_batting_team_prob,
)
from src.match_intelligence.replay_engine import replay_match

REPO_ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/match-intelligence", tags=["match-intelligence"])


@lru_cache(maxsize=1)
def _load_matches() -> pd.DataFrame:
    return pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")


@lru_cache(maxsize=1)
def _load_deliveries() -> pd.DataFrame:
    return pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")


@lru_cache(maxsize=1)
def _load_engine() -> DynamicWinProbabilityEngine:
    return DynamicWinProbabilityEngine()


@lru_cache(maxsize=16)
def _cached_replay(match_id: str) -> dict[str, Any]:
    return replay_match(match_id, _load_matches(), _load_deliveries(), _load_engine())


class MatchStateScenarioRequest(BaseModel):
    team1: str = Field(..., min_length=2, max_length=12)
    team2: str = Field(..., min_length=2, max_length=12)
    batting_team: str = Field(..., min_length=2, max_length=12)
    innings_number: int = Field(2, ge=1, le=4)
    runs: int = Field(100, ge=0, le=400)
    wickets_remaining: int = Field(6, ge=0, le=10)
    balls_remaining: int = Field(48, ge=0, le=120)
    target: int | None = Field(180, ge=1, le=401)
    is_super_over: bool = False


@router.get("/feed-status")
def get_feed_status() -> dict[str, Any]:
    provider = HistoricalReplayProvider(_load_deliveries())
    st = provider.status()
    return {
        "provider_name": st.provider_name,
        "is_live": st.is_live,
        "healthy": st.healthy,
        "last_updated": st.last_updated,
        "provenance": st.provenance,
        "message": st.message,
        "external_live_api_configured": False,
    }


@router.get("/model-metrics")
def get_model_metrics() -> dict[str, Any]:
    val_path = REPO_ROOT / "reports" / "phase10_validation.json"
    if val_path.exists():
        return json.loads(val_path.read_text(encoding="utf-8"))
    if METRICS_PATH.exists():
        return {"model_evaluation": json.loads(METRICS_PATH.read_text(encoding="utf-8"))}
    raise HTTPException(status_code=503, detail="Phase 10 model metrics not generated yet.")


@router.get("/matches")
def list_replay_matches(
    season: int | None = Query(None, ge=2008, le=2026),
    team: str | None = Query(None, min_length=2, max_length=12),
    super_over_only: bool = Query(False),
    limit: int = Query(30, ge=1, le=100),
) -> dict[str, Any]:
    df = _load_matches().copy()
    if season is not None:
        df = df[df["season_year"] == season]
    if team:
        t = team.upper()
        df = df[
            (df["team1_franchise_id"].astype(str).str.upper() == t)
            | (df["team2_franchise_id"].astype(str).str.upper() == t)
        ]
    if super_over_only:
        df = df[df["super_over_occurred"].astype(bool)]
    df = df.sort_values("date", ascending=False).head(limit)

    items = []
    for row in df.to_dict(orient="records"):
        items.append(
            {
                "match_id": str(row["match_id"]),
                "season_year": int(row["season_year"]),
                "date": str(row["date"]),
                "stage": None if pd.isna(row.get("stage")) else str(row["stage"]),
                "team1": str(row.get("team1_franchise_id") or row["team1_raw"]),
                "team2": str(row.get("team2_franchise_id") or row["team2_raw"]),
                "venue": str(row.get("venue_canonical") or row.get("venue_raw") or "Unknown"),
                "outcome_type": str(row.get("outcome_type", "normal")),
                "winner": None if pd.isna(row.get("winner_franchise_id")) else str(row["winner_franchise_id"]),
                "super_over_occurred": bool(row.get("super_over_occurred", False)),
                "total_runs": int(row.get("total_runs", 0)),
                "total_deliveries": int(row.get("total_deliveries", 0)),
            }
        )
    return {"count": len(items), "source": "historical_replay_cricsheet", "matches": items}


@router.get("/replay/{match_id}")
def get_match_replay(match_id: str) -> dict[str, Any]:
    try:
        return _cached_replay(str(match_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/replay/{match_id}/state")
def get_match_state_at_seq(match_id: str, seq: int | None = Query(None, ge=1)) -> dict[str, Any]:
    try:
        rep = _cached_replay(str(match_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    timeline = rep["timeline"]
    if not timeline:
        return {"match_id": match_id, "step": None, "state": rep["match_state"]}
    idx = min(len(timeline) - 1, (seq - 1) if seq is not None else len(timeline) - 1)
    return {
        "match_id": match_id,
        "seq": idx + 1,
        "total_deliveries": len(timeline),
        "step": timeline[idx],
        "is_live": False,
        "source": rep["source"],
    }


@router.get("/replay/{match_id}/probabilities")
def get_match_probabilities(match_id: str) -> dict[str, Any]:
    try:
        rep = _cached_replay(str(match_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return rep["probability_history"]


@router.get("/replay/{match_id}/partnerships")
def get_match_partnerships(match_id: str) -> dict[str, Any]:
    try:
        rep = _cached_replay(str(match_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "match_id": match_id,
        "partnerships": {k: v["partnerships"] for k, v in rep["analytics"].items()},
    }


@router.get("/matchup")
def get_batter_vs_bowler(
    batter: str = Query(..., min_length=2),
    bowler: str = Query(..., min_length=2),
    before_date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> dict[str, Any]:
    res = batter_vs_bowler_history(
        deliveries_df=_load_deliveries(),
        batter_query=batter,
        bowler_query=bowler,
        before_date=before_date,
        matches_df=_load_matches() if before_date else None,
    )
    res["before_date"] = before_date
    res["leak_free_cutoff_applied"] = before_date is not None
    return res


@router.post("/scenario")
def simulate_match_state_scenario(req: MatchStateScenarioRequest) -> dict[str, Any]:
    t1, t2, bat = req.team1.upper(), req.team2.upper(), req.batting_team.upper()
    if t1 == t2:
        raise HTTPException(status_code=422, detail="team1 and team2 must be distinct.")
    if bat not in (t1, t2):
        raise HTTPException(status_code=422, detail="batting_team must match either team1 or team2.")
    engine = _load_engine()
    p_bat = engine.predict_batting_team_prob(
        innings_number=req.innings_number,
        runs=req.runs,
        wickets_remaining=req.wickets_remaining,
        balls_remaining=req.balls_remaining,
        target=req.target if req.innings_number >= 2 else None,
        is_super_over=req.is_super_over,
    )
    p_base = baseline_batting_team_prob(
        innings_number=req.innings_number,
        runs=req.runs,
        wickets_remaining=req.wickets_remaining,
        balls_remaining=req.balls_remaining,
        target=req.target if req.innings_number >= 2 else None,
        is_super_over=req.is_super_over,
    )
    p1 = round(p_bat if bat == t1 else 1.0 - p_bat, 4)
    p2 = round(1.0 - p1, 4)
    rem_runs = max(0, (req.target or 0) - req.runs) if req.innings_number >= 2 and req.target else None
    rrr = round((rem_runs * 6.0) / req.balls_remaining, 2) if (rem_runs is not None and req.balls_remaining > 0) else None
    return {
        "model_name": engine.model_name,
        "team1": t1,
        "team2": t2,
        "batting_team": bat,
        "win_prob_team1": p1,
        "win_prob_team2": p2,
        "batting_team_prob": round(p_bat, 4),
        "heuristic_baseline_batting_prob": round(p_base, 4),
        "runs_needed": rem_runs,
        "required_run_rate": rrr,
        "disclaimer": "In-match statistical estimate from historical IPL ball-by-ball states; not a guaranteed outcome.",
    }
