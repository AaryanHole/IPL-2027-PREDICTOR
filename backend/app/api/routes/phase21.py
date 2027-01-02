"""Phase 21 — Concept Drift Intelligence & Safe Model Adaptation API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

REPO_ROOT = Path(__file__).resolve().parents[4]
router = APIRouter(prefix="/drift", tags=["drift-intelligence"])


@router.get("/summary")
def get_drift_summary() -> dict[str, Any]:
    path = REPO_ROOT / "reports" / "phase21" / "phase21_validation.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Phase 21 drift intelligence report not generated yet.")
    return json.loads(path.read_text(encoding="utf-8"))
