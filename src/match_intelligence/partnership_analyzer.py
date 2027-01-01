"""Partnership breakdown & phase contribution analytics."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.innings_state import InningsState


def analyze_partnerships(innings: InningsState) -> dict[str, Any]:
    """Return all partnerships plus key summary metrics."""
    stands = [p.to_dict() for p in innings.partnerships]
    if not stands:
        return {
            "innings_number": innings.innings_number,
            "batting_team": innings.batting_team,
            "count": 0,
            "highest_stand": None,
            "avg_runs": 0.0,
            "avg_balls": 0.0,
            "stands_50_plus": 0,
            "partnerships": [],
        }
    highest = max(stands, key=lambda p: (p["runs"], -p["balls"]))
    return {
        "innings_number": innings.innings_number,
        "batting_team": innings.batting_team,
        "count": len(stands),
        "highest_stand": highest,
        "avg_runs": round(sum(p["runs"] for p in stands) / len(stands), 2),
        "avg_balls": round(sum(p["balls"] for p in stands) / len(stands), 2),
        "stands_50_plus": sum(1 for p in stands if p["runs"] >= 50),
        "partnerships": stands,
    }
