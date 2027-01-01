"""Historical backtesting endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import provide_data_store
from backend.app.services.data_store import DataStore
from backend.app.services.historical_service import (
    get_historical_champion_predictions,
    get_historical_model_performance,
    get_historical_season,
    get_historical_summary,
    list_historical_seasons,
)

router = APIRouter(prefix="/historical", tags=["historical"])


@router.get("/summary")
def read_historical_summary(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_historical_summary(store)


@router.get("/seasons")
def read_historical_seasons(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return list_historical_seasons(store)


@router.get("/seasons/{year}")
def read_historical_season(year: int, store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_historical_season(store, year)


@router.get("/model-performance")
def read_historical_model_perf(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_historical_model_performance(store)


@router.get("/champion-predictions")
def read_champion_predictions(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_historical_champion_predictions(store)
