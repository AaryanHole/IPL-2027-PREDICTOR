"""Pydantic schemas for /api/v1/simulation endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ScenarioId = Literal[
    "A_elo_baseline",
    "B_rating_uncertainty",
    "C_higher_variance",
    "D_neutral_equal",
    "E_no_regression",
    "F_standard_logistic_elo",
]


class SimulationRunRequest(BaseModel):
    n_simulations: int = Field(default=10_000, ge=1_000, le=100_000)
    seed: int = Field(default=42, ge=0, le=999_999)
    scenario_id: ScenarioId = Field(default="A_elo_baseline")
    no_result_prob: float = Field(default=0.0072, ge=0.0, lt=0.25)


class SimulationJobResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    config: dict[str, Any]
    created_at_utc: str
    completed_at_utc: str | None = None
    error: str | None = None
