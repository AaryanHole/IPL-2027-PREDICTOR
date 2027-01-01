"""Bowler analytics for ball-by-ball innings state."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.innings_state import InningsState


def summarize_bowling(innings: InningsState) -> dict[str, Any]:
    """Compute structured bowling summary for an innings."""
    rows = [b.to_dict() for b in innings.bowlers.values()]
    rows.sort(key=lambda r: (-r["wickets"], r["economy"], -r["legal_balls"], r["name"]))
    best = rows[0] if rows else None
    total_legal = sum(r["legal_balls"] for r in rows)
    total_dots = sum(r["dots"] for r in rows)
    total_extras = innings.extras_wides + innings.extras_noballs
    return {
        "bowling_team": innings.bowling_team,
        "innings_number": innings.innings_number,
        "bowlers": rows,
        "best_bowler": best,
        "total_legal_balls": total_legal,
        "dot_ball_pct": round((total_dots / total_legal) * 100.0, 2) if total_legal > 0 else 0.0,
        "bowling_extras": total_extras,
    }
