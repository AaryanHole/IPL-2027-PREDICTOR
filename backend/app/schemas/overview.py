"""Pydantic schemas for /api/v1/overview."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class OverviewResponse(BaseModel):
    historical_matches: int
    seasons_covered: int
    date_range: dict[str, str]
    participating_franchises: list[str]
    selected_model: str
    model_version: str
    selected_model_holdout_2026: dict[str, Any]
    latest_simulation: dict[str, Any]
    simulation_config: dict[str, Any]
    data_freshness: str
    disclaimer: str
    limitations: list[str]
