"""Overview dashboard endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import provide_data_store
from backend.app.schemas.overview import OverviewResponse
from backend.app.services.analytics_service import get_overview_payload
from backend.app.services.data_store import DataStore

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewResponse)
def read_overview(store: DataStore = Depends(provide_data_store)) -> dict:
    return get_overview_payload(store)
