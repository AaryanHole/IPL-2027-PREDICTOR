"""Phase 23 API routes: Adaptive Prediction Calibration & Temporal Reliability."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/calibration", tags=["calibration"])

REPO_ROOT = Path(__file__).resolve().parents[4]
REPORT_PATH = REPO_ROOT / "reports" / "phase23" / "phase23_validation.json"


def _load_report() -> dict[str, Any]:
    if not REPORT_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Phase 23 calibration report not found. Run scripts/run_phase23_calibration.py.",
        )
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


@router.get("/summary")
def calibration_summary() -> dict[str, Any]:
    rep = _load_report()
    return {
        "phase": rep["phase"],
        "generated_at": rep["generated_at"],
        "baseline_model": rep["baseline_model"],
        "extended_oof_total": rep["extended_oof_total"],
        "oof_n_matches": rep["oof_n_matches"],
        "holdout_n_matches": rep["holdout_n_matches"],
        "calibration_train_counts": rep["calibration_train_counts"],
        "learned_temperatures": rep["learned_temperatures"],
        "governance": rep["governance"],
        "drift_summary": rep["calibration_drift"]["summary"],
        "limitations": rep["limitations"],
    }


@router.get("/methods")
def calibration_methods() -> dict[str, Any]:
    rep = _load_report()
    return {
        "baseline_model": rep["baseline_model"],
        "methods": rep["method_comparison"],
    }


@router.get("/reliability")
def calibration_reliability(
    method: str = Query("uncalibrated_baseline"),
) -> dict[str, Any]:
    rep = _load_report()
    bins_map = rep["reliability_bins_2022_2025"]
    if method not in bins_map:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown calibration method '{method}'. Available: {list(bins_map.keys())}",
        )
    return {
        "method": method,
        "available_methods": list(bins_map.keys()),
        "bins": bins_map[method],
    }


@router.get("/seasons")
def calibration_seasons() -> dict[str, Any]:
    rep = _load_report()
    return {"seasons": rep["season_calibration"]}


@router.get("/rolling")
def calibration_rolling() -> dict[str, Any]:
    rep = _load_report()
    return {"rolling": rep["rolling_calibration_2022_2025"]}


@router.get("/drift")
def calibration_drift() -> dict[str, Any]:
    rep = _load_report()
    return rep["calibration_drift"]


@router.get("/governance")
def calibration_governance() -> dict[str, Any]:
    rep = _load_report()
    return rep["governance"]
