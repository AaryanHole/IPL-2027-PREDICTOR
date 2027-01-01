"""Phase 9 FastAPI routes: fixtures, squad verification, availability, predict-v2, history, freshness & refresh."""

from __future__ import annotations

import json
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from backend.app.config import ACTIVE_10_TEAMS, REPO_ROOT
from backend.app.core.dependencies import provide_data_store
from backend.app.core.exceptions import PredictorAPIError
from backend.app.services.data_store import DataStore
from src.data_processing.ipl2027_final.fixture_ingestion import ingest_official_fixtures
from src.data_processing.ipl2027_final.reconciliation import reconcile_final_squads
from src.data_processing.ipl2027_final.refresh_monitor import build_data_freshness_report
from src.player_intelligence.availability import build_availability_records
from src.prediction.match_engine import append_prediction_history, predict_match_v2, read_prediction_history

router = APIRouter(tags=["phase9"])

HISTORY_PATH = REPO_ROOT / "data" / "processed" / "prediction_history.json"


class PredictV2Request(BaseModel):
    team1: str = Field(..., min_length=2, max_length=10)
    team2: str = Field(..., min_length=2, max_length=10)
    mode: Literal["pre_toss", "post_toss"] = "pre_toss"
    toss_winner: str | None = None
    toss_decision: Literal["bat", "field"] | None = None
    elo_regression: float = Field(default=0.25, ge=0.0, le=1.0)
    use_squad_adjustment: bool = False
    save_to_history: bool = True


def _load_squads_raw() -> dict[str, Any]:
    path = REPO_ROOT / "data" / "external" / "ipl2027" / "squads_2027.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _load_squad_strength_map(store: DataStore) -> dict[str, float]:
    path = store.processed_dir / "squad_strength_2027.json"
    if not path.exists():
        return {}
    return {r["team_id"]: float(r["overall_squad_strength"]) for r in json.loads(path.read_text(encoding="utf-8"))}


@router.get("/fixtures/status")
def read_fixtures_status() -> dict[str, Any]:
    return ingest_official_fixtures(raw_fixtures=None)


@router.get("/fixtures")
def read_fixtures() -> dict[str, Any]:
    return ingest_official_fixtures(raw_fixtures=None)


@router.get("/squads/verification")
def read_squads_verification() -> dict[str, Any]:
    return reconcile_final_squads(_load_squads_raw())


@router.get("/availability")
def read_availability(team: str | None = Query(default=None)) -> dict[str, Any]:
    data = build_availability_records(_load_squads_raw())
    if team:
        t = team.strip().upper()
        data["records"] = [r for r in data["records"] if r["team_id"] == t]
        data["total_players"] = len(data["records"])
    return data


@router.post("/matches/predict-v2")
def post_predict_v2(
    req: PredictV2Request,
    store: DataStore = Depends(provide_data_store),
) -> dict[str, Any]:
    t1 = req.team1.strip().upper()
    t2 = req.team2.strip().upper()
    if t1 not in ACTIVE_10_TEAMS or t2 not in ACTIVE_10_TEAMS:
        raise PredictorAPIError("Unknown franchise ID.", status_code=404)
    if t1 == t2:
        raise PredictorAPIError("team1 and team2 must be distinct.", status_code=400)

    tw = req.toss_winner.strip().upper() if req.toss_winner else None
    result = predict_match_v2(
        team1=t1,
        team2=t2,
        post_2026_elos=store.get_post_2026_elos(),
        squad_strengths=_load_squad_strength_map(store),
        elo_engine=store.get_elo_engine(),
        mode=req.mode,
        toss_winner=tw,
        toss_decision=req.toss_decision,
        elo_regression=req.elo_regression,
        use_squad_adjustment=req.use_squad_adjustment,
    )
    if req.save_to_history:
        append_prediction_history(HISTORY_PATH, result)
    return result


@router.get("/matches/predictions/history")
def read_pred_history(limit: int = Query(default=30, ge=1, le=200)) -> dict[str, Any]:
    return {"predictions": read_prediction_history(HISTORY_PATH, limit=limit)}


@router.get("/data/freshness")
def read_data_freshness() -> dict[str, Any]:
    return build_data_freshness_report(REPO_ROOT)


@router.post("/data/refresh")
def trigger_manual_refresh() -> dict[str, Any]:
    # Safe non-destructive refresh audit: reports current source status without overwriting verified snapshots.
    report = build_data_freshness_report(REPO_ROOT)
    return {
        "refresh_status": "checked_no_overwrite",
        "message": "Verified local snapshots preserved. Official IPL 2027 schedule still awaiting publication on iplt20.com.",
        "freshness": report,
    }
