"""Team analytics & comparison endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from backend.app.core.dependencies import provide_data_store
from backend.app.schemas.teams import TeamCompareResponse, TeamDetailResponse, TeamListResponse
from backend.app.services.data_store import DataStore
from backend.app.services.team_service import compare_two_teams, get_team_detail, list_team_summaries

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("", response_model=TeamListResponse)
def get_teams(store: DataStore = Depends(provide_data_store)) -> dict:
    return {"teams": list_team_summaries(store)}


@router.get("/compare", response_model=TeamCompareResponse)
def compare_teams(
    team1: str = Query(..., description="First franchise ID (e.g. RCB)"),
    team2: str = Query(..., description="Second franchise ID (e.g. CSK)"),
    store: DataStore = Depends(provide_data_store),
) -> dict:
    return compare_two_teams(store, team1, team2)


@router.get("/{team_id}", response_model=TeamDetailResponse)
def get_team(team_id: str, store: DataStore = Depends(provide_data_store)) -> dict:
    return get_team_detail(store, team_id)
