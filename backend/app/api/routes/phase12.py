"""Phase 12 — Strategy Intelligence, Matchups, Partnerships & Tactical Simulation API."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.strategy_intelligence.batting.batting_strategy_evaluator import evaluate_team_batting_strategy
from src.strategy_intelligence.batting.partnership_strategy import analyze_team_partnerships
from src.strategy_intelligence.bowling.batter_bowler_matchups import compute_top_matchups
from src.strategy_intelligence.bowling.bowling_allocation import validate_and_score_allocation
from src.strategy_intelligence.bowling.bowling_plan_evaluator import evaluate_team_bowling_strategy
from src.strategy_intelligence.decision_engine.decision_state import DecisionState
from src.strategy_intelligence.decision_engine.strategy_evaluator import evaluate_tactical_decisions
from src.strategy_intelligence.simulation.tactical_simulator import compare_tactical_scenarios

REPO_ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/strategy", tags=["strategy-intelligence"])


@lru_cache(maxsize=1)
def _matches() -> pd.DataFrame:
    return pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")


@lru_cache(maxsize=1)
def _deliveries() -> pd.DataFrame:
    return pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")


class TacticalSimRequest(BaseModel):
    innings_number: int = Field(2, ge=1, le=2)
    runs: int = Field(110, ge=0, le=350)
    wickets_remaining: int = Field(6, ge=1, le=10)
    balls_remaining: int = Field(42, ge=6, le=120)
    target: int | None = Field(175, ge=1, le=360)
    baseline_mean_runs: float = Field(16.0, ge=0.0, le=36.0)
    baseline_std_runs: float = Field(5.5, ge=0.5, le=15.0)
    baseline_wicket_prob: float = Field(0.25, ge=0.0, le=1.0)
    alt_mean_runs: float = Field(22.0, ge=0.0, le=36.0)
    alt_std_runs: float = Field(8.0, ge=0.5, le=15.0)
    alt_wicket_prob: float = Field(0.45, ge=0.0, le=1.0)
    n_sim: int = Field(2000, ge=200, le=20000)
    seed: int = Field(42, ge=0, le=999999)


class BowlingAllocationRequest(BaseModel):
    allocation: dict[str, int]
    innings_overs_limit: int = Field(20, ge=1, le=20)


@router.get("/validation")
def get_strategy_validation() -> dict[str, Any]:
    path = REPO_ROOT / "reports" / "phase12_validation.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Phase 12 validation report not generated yet.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/batting/{team_id}")
def get_batting_strategy(
    team_id: str,
    before_date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> dict[str, Any]:
    return evaluate_team_batting_strategy(_deliveries(), team_id, before_date=before_date, matches_df=_matches())


@router.get("/bowling/{team_id}")
def get_bowling_strategy(
    team_id: str,
    before_date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> dict[str, Any]:
    return evaluate_team_bowling_strategy(_deliveries(), team_id, before_date=before_date, matches_df=_matches())


@router.post("/bowling/validate-allocation")
def check_bowling_allocation(req: BowlingAllocationRequest) -> dict[str, Any]:
    return validate_and_score_allocation(req.allocation, innings_overs_limit=req.innings_overs_limit)


@router.get("/matchups")
def get_matchups(
    batter: str | None = Query(None),
    bowler: str | None = Query(None),
    min_balls: int = Query(18, ge=6, le=200),
    limit: int = Query(25, ge=1, le=100),
    before_date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> dict[str, Any]:
    rows = compute_top_matchups(
        _deliveries(),
        batter_query=batter,
        bowler_query=bowler,
        min_balls=min_balls,
        limit=limit,
        before_date=before_date,
        matches_df=_matches() if before_date else None,
    )
    return {
        "count": len(rows),
        "min_balls": min_balls,
        "before_date": before_date,
        "matchups": rows,
        "methodology": "Empirical Bayes shrinkage toward 130 SR prior (36-ball weight).",
    }


@router.get("/partnerships")
def get_partnerships(
    team: str | None = Query(None),
    min_balls: int = Query(36, ge=12, le=300),
    limit: int = Query(20, ge=1, le=60),
) -> dict[str, Any]:
    return analyze_team_partnerships(_deliveries(), _matches(), team_filter=team, min_balls=min_balls, limit=limit)


@router.get("/decisions")
def get_tactical_decisions(
    team1: str = Query("RCB"),
    team2: str = Query("GT"),
    batting_team: str = Query("RCB"),
    innings_number: int = Query(2, ge=1, le=2),
    runs: int = Query(110, ge=0, le=350),
    wickets_remaining: int = Query(6, ge=1, le=10),
    balls_remaining: int = Query(42, ge=6, le=120),
    target: int = Query(175, ge=1, le=360),
) -> dict[str, Any]:
    st = DecisionState(
        team1=team1.upper(),
        team2=team2.upper(),
        batting_team=batting_team.upper(),
        innings_number=innings_number,
        runs=runs,
        wickets_remaining=wickets_remaining,
        balls_remaining=balls_remaining,
        target=target if innings_number == 2 else None,
    )
    return evaluate_tactical_decisions(st)


@router.post("/simulate")
def run_tactical_simulation(req: TacticalSimRequest) -> dict[str, Any]:
    return compare_tactical_scenarios(**req.model_dump())
