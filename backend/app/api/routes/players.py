"""Player intelligence endpoints (/api/v1/players)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from backend.app.core.dependencies import provide_data_store
from backend.app.services.data_store import DataStore
from backend.app.services.player_squad_service import compare_players, get_player_detail, list_players

router = APIRouter(prefix="/players", tags=["players"])


@router.get("")
def read_players(
    team: str | None = Query(default=None),
    role: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    store: DataStore = Depends(provide_data_store),
) -> dict[str, Any]:
    return list_players(store, team=team, role=role, search=search, limit=limit)


@router.get("/compare")
def read_players_compare(
    player1: str = Query(...),
    player2: str = Query(...),
    store: DataStore = Depends(provide_data_store),
) -> dict[str, Any]:
    return compare_players(store, player1, player2)


@router.get("/{player_id}")
def read_player_detail(player_id: str, store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_player_detail(store, player_id)
