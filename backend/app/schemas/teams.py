"""Pydantic schemas for /api/v1/teams endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class TeamSummary(BaseModel):
    team_id: str
    full_name: str
    color: str
    elo_post_2026: float
    elo_regressed_2027: float
    decisive_matches: int
    wins: int
    win_pct: float
    runs_per_inn: float | None = None
    bat_strike_rate: float | None = None
    bowl_economy: float | None = None
    bowl_dot_pct: float | None = None
    wkts_per_inn: float | None = None


class TeamListResponse(BaseModel):
    teams: list[TeamSummary]


class TeamDetailResponse(BaseModel):
    summary: TeamSummary
    elo_history: list[dict[str, Any]]
    season_performance: list[dict[str, Any]]
    recent_form: dict[str, Any]
    venue_performance: list[dict[str, Any]]
    head_to_head: list[dict[str, Any]]


class TeamCompareResponse(BaseModel):
    team1: TeamSummary
    team2: TeamSummary
    elo_diff: float
    head_to_head: dict[str, Any]
    comparison_metrics: list[dict[str, Any]]
