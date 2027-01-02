"""Phase 22 — Prediction Explainability & Feature Attribution API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from src.prediction.phase22.explainer import explain_damped_elo, explain_in_match_state, sensitivity_check

REPO_ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/explainability", tags=["explainability"])


def _load_report() -> dict[str, Any]:
    path = REPO_ROOT / "reports" / "phase22" / "phase22_validation.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Phase 22 explainability report not generated yet.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/summary")
def get_explainability_summary() -> dict[str, Any]:
    return _load_report()


@router.get("/models")
def get_explainability_models() -> dict[str, Any]:
    return {"models": _load_report()["models_audited"]}


@router.get("/global")
def get_global_attribution() -> dict[str, Any]:
    r = _load_report()
    return {
        "model": "phase10_in_match_logistic_regression",
        "importance": r["global_permutation_importance_2022_2025"],
        "high_correlation_pairs": r["high_correlation_pairs"],
    }


@router.get("/stability")
def get_attribution_stability() -> dict[str, Any]:
    return {"stability": _load_report()["attribution_stability"]}


@router.get("/elo-explanation")
def get_elo_explanation(elo_diff_pre: float = Query(65.0, ge=-400.0, le=400.0)) -> dict[str, Any]:
    return explain_damped_elo(elo_diff_pre=elo_diff_pre)


@router.get("/live-state")
def get_live_state_explanation(
    innings_number: int = Query(2, ge=1, le=2),
    runs: int = Query(120, ge=0, le=400),
    wickets_remaining: int = Query(6, ge=0, le=10),
    balls_remaining: int = Query(36, ge=0, le=120),
    target: int = Query(180, ge=1, le=401),
) -> dict[str, Any]:
    return explain_in_match_state(
        innings_number=innings_number,
        runs=runs,
        wickets_remaining=wickets_remaining,
        balls_remaining=balls_remaining,
        target=target if innings_number == 2 else None,
    )


@router.get("/sensitivity")
def get_sensitivity(
    innings_number: int = Query(2, ge=1, le=2),
    runs: int = Query(120, ge=0, le=400),
    wickets_remaining: int = Query(6, ge=0, le=10),
    balls_remaining: int = Query(36, ge=0, le=120),
    target: int = Query(180, ge=1, le=401),
) -> dict[str, Any]:
    try:
        return sensitivity_check(innings_number, runs, wickets_remaining, balls_remaining, target)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
