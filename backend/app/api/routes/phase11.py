"""Phase 11 — Optional Free Live Cricket Provider & Synchronization API."""

from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.match_intelligence.providers.provider_registry import ProviderRegistry
from src.match_intelligence.synchronization.delivery_sync import DeliverySynchronizer
from src.match_intelligence.synchronization.match_state_recovery import MatchStateStore

router = APIRouter(prefix="/match-intelligence/live", tags=["live-match-centre"])

_REGISTRY = ProviderRegistry()
_STORE = MatchStateStore()
_SYNC_LOCK = threading.Lock()
_SYNCHRONIZERS: dict[str, DeliverySynchronizer] = {}
_REFRESH_IN_PROGRESS = False
_LAST_REFRESH_AT: str | None = None


class RefreshResponse(BaseModel):
    status: str
    refreshed_at: str
    any_live_provider_configured: bool
    matches_count: int
    sources_used: list[str]
    fallback_mode: str
    message: str


@router.get("/providers")
def list_live_providers() -> dict[str, Any]:
    return {
        "providers": _REGISTRY.list_providers(),
        "free_only_policy": True,
        "fallback_mode": "HISTORICAL REPLAY",
        "attribution_notice": "If SportScore is enabled, visible attribution 'Powered by SportScore' is required.",
    }


@router.get("/providers/health")
def get_live_providers_health() -> dict[str, Any]:
    summary = _REGISTRY.health_summary()
    summary["last_refresh_at"] = _LAST_REFRESH_AT
    return summary


@router.get("/matches")
def get_live_matches() -> dict[str, Any]:
    res = _REGISTRY.fetch_all_matches()
    res["last_refresh_at"] = _LAST_REFRESH_AT
    return res


@router.get("/matches/{match_id}")
def get_live_match_detail(match_id: str) -> dict[str, Any]:
    detail = _REGISTRY.fetch_match_detail(match_id)
    if detail is None:
        recovered = _STORE.load(match_id)
        if recovered is not None:
            return {"recovered_from_store": True, "data_mode": "PERIODIC SCORECARD", "snapshot": recovered}
        raise HTTPException(
            status_code=404,
            detail=f"Live match '{match_id}' not found on configured free providers. Use historical replay for canonical IPL matches.",
        )
    return detail.to_dict()


@router.get("/matches/{match_id}/scorecard")
def get_live_match_scorecard(match_id: str) -> dict[str, Any]:
    sc = _REGISTRY.fetch_scorecard(match_id)
    if sc is None:
        raise HTTPException(
            status_code=404,
            detail=f"No live scorecard available for '{match_id}'. Optional free provider may be unconfigured or offline.",
        )
    with _SYNC_LOCK:
        if match_id not in _SYNCHRONIZERS:
            _SYNCHRONIZERS[match_id] = DeliverySynchronizer(
                match_id=match_id,
                team1=sc.batting_team,
                team2=sc.bowling_team,
                store=_STORE,
            )
        sync_res = _SYNCHRONIZERS[match_id].ingest_scorecard_only(sc)
    return {"scorecard": sc.to_dict(), "sync": sync_res}


@router.get("/matches/{match_id}/deliveries")
def get_live_match_deliveries(
    match_id: str,
    after_sequence: int = Query(0, ge=0),
) -> dict[str, Any]:
    rows = _REGISTRY.fetch_deliveries(match_id, after_sequence=after_sequence)
    if not rows:
        return {
            "match_id": match_id,
            "deliveries": [],
            "count": 0,
            "data_mode": "PERIODIC SCORECARD",
            "note": "No ball-by-ball deliveries available from configured free-tier providers. Never fabricated.",
        }
    return {
        "match_id": match_id,
        "deliveries": [d.to_dict() for d in rows],
        "count": len(rows),
        "data_mode": rows[0].data_mode,
    }


@router.get("/matches/{match_id}/probabilities")
def get_live_match_probabilities(match_id: str) -> dict[str, Any]:
    with _SYNC_LOCK:
        sync = _SYNCHRONIZERS.get(match_id)
        if sync is not None:
            return {
                "match_id": match_id,
                "probability_history": sync.probability_history,
                "sync_monitor": sync.monitor.to_dict(),
            }
    recovered = _STORE.load(match_id)
    if recovered is not None:
        return {
            "match_id": match_id,
            "probability_history": recovered.get("probability_history", []),
            "sync_monitor": recovered.get("sync_monitor"),
        }
    return {
        "match_id": match_id,
        "probability_history": [],
        "note": "No synchronized live probabilities recorded yet for this match ID.",
    }


@router.post("/providers/refresh", response_model=RefreshResponse)
def refresh_live_providers() -> RefreshResponse:
    global _REFRESH_IN_PROGRESS, _LAST_REFRESH_AT
    with _SYNC_LOCK:
        if _REFRESH_IN_PROGRESS:
            return RefreshResponse(
                status="already_running",
                refreshed_at=datetime.now(timezone.utc).isoformat(),
                any_live_provider_configured=bool(_REGISTRY.health_summary()["any_live_provider_configured"]),
                matches_count=0,
                sources_used=[],
                fallback_mode="HISTORICAL REPLAY",
                message="A provider refresh is already in progress.",
            )
        _REFRESH_IN_PROGRESS = True
    try:
        res = _REGISTRY.fetch_all_matches()
        now = datetime.now(timezone.utc).isoformat()
        _LAST_REFRESH_AT = now
        any_cfg = bool(_REGISTRY.health_summary()["any_live_provider_configured"])
        return RefreshResponse(
            status="ok",
            refreshed_at=now,
            any_live_provider_configured=any_cfg,
            matches_count=int(res["count"]),
            sources_used=list(res["sources_used"]),
            fallback_mode="HISTORICAL REPLAY",
            message=str(res["note"]),
        )
    finally:
        with _SYNC_LOCK:
            _REFRESH_IN_PROGRESS = False
