"""Phase 8 model robustness & 5-source uncertainty endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import provide_data_store
from backend.app.services.data_store import DataStore

router = APIRouter(prefix="/analytics", tags=["robustness"])


@router.get("/robustness")
def read_robustness(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    return store.get_json_report("phase8_validation.json")


@router.get("/uncertainty")
def read_uncertainty(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    p8 = store.get_json_report("phase8_validation.json")
    return {
        "uncertainty_decomposition": p8["uncertainty_decomposition"],
        "availability_summary_by_team": p8["availability_summary_by_team"],
        "squad_component_perturbation": p8["squad_component_perturbation"],
    }
