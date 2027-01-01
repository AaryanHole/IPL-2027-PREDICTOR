"""Squads, squad strength & updated 2027 predictions endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.app.core.dependencies import provide_data_store
from backend.app.services.data_store import DataStore
from backend.app.services.player_squad_service import (
    compare_squads,
    get_squad_detail,
    get_squad_strength_leaderboard,
    get_updated_predictions,
    list_squads,
)

router = APIRouter(tags=["squads"])


@router.get("/squads")
def read_squads(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return list_squads(store)


@router.get("/squads/compare")
def read_squads_compare(
    team1: str = Query(...),
    team2: str = Query(...),
    store: DataStore = Depends(provide_data_store),
) -> dict[str, Any]:
    return compare_squads(store, team1, team2)


@router.get("/squads/{team_id}")
def read_squad_detail(team_id: str, store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_squad_detail(store, team_id)


@router.get("/analytics/squad-strength")
def read_squad_strength(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_squad_strength_leaderboard(store)


@router.get("/simulation/updated-predictions")
def read_updated_predictions(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_updated_predictions(store)
