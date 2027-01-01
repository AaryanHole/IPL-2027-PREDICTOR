"""Pydantic schemas for /api/v1/matches/predict."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class MatchPredictRequest(BaseModel):
    team1: str = Field(..., min_length=2, max_length=10, examples=["RCB"])
    team2: str = Field(..., min_length=2, max_length=10, examples=["CSK"])
    elo_regression: float = Field(default=0.25, ge=0.0, le=1.0)
    logit_scale: float = Field(default=1.0, gt=0.1, le=2.0)


class MatchPredictResponse(BaseModel):
    team1: str
    team1_full_name: str
    team2: str
    team2_full_name: str
    team1_elo: float
    team2_elo: float
    elo_diff: float
    team1_win_prob: float
    team2_win_prob: float
    model_name: str
    model_version: str
    features_used: list[str]
    contributing_context: dict[str, Any]
    explanation: str
    limitations: list[str]
