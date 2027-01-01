"""Model insights & calibration endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import provide_data_store
from backend.app.services.data_store import DataStore
from backend.app.services.model_service import (
    get_models_calibration,
    get_models_catalog,
    get_models_limitations,
    get_models_performance,
)

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
def read_models_catalog(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_models_catalog(store)


@router.get("/performance")
def read_models_performance(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_models_performance(store)


@router.get("/calibration")
def read_models_calibration(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_models_calibration(store)


@router.get("/limitations")
def read_models_limitations(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return get_models_limitations(store)
