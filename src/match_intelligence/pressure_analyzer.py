"""Scoring pressure & required-run-rate progression analyzer."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.innings_state import InningsState


def compute_pressure_index(innings: InningsState) -> dict[str, Any]:
    """Compute interpretable 0–100 pressure index for the batting side.

    - Innings 2 (chase): blends required run rate vs par (`14.0` rpo), wickets lost,
      and dot-ball burden from the last 12 deliveries.
    - Innings 1 (setting): blends current run rate shortfall vs `8.2` par, wickets lost,
      and recent dot balls.
    """
    recent = innings.recent_events[-12:]
    recent_legal = sum(1 for e in recent if e.get("is_legal_ball", True))
    recent_dots = sum(1 for e in recent if e.get("is_legal_ball", True) and int(e.get("runs_total", 0)) == 0)
    dot_ratio = (recent_dots / recent_legal) if recent_legal > 0 else 0.0
    wicket_ratio = innings.wickets / (2.0 if innings.is_super_over else 10.0)

    if innings.target is not None:
        rem = innings.required_runs or 0
        if rem <= 0:
            score = 0.0
            level = "low"
        elif innings.balls_remaining <= 0:
            score = 100.0
            level = "extreme"
        else:
            rrr = innings.required_run_rate or 0.0
            rrr_component = min(1.0, rrr / 16.0)
            score = round(min(100.0, max(0.0, 100.0 * (0.55 * rrr_component + 0.30 * wicket_ratio + 0.15 * dot_ratio))), 1)
            level = "extreme" if score >= 75 else "high" if score >= 55 else "moderate" if score >= 35 else "low"
    else:
        crr = innings.current_run_rate
        crr_shortfall = max(0.0, min(1.0, (9.0 - crr) / 5.0))
        score = round(min(100.0, max(0.0, 100.0 * (0.35 * crr_shortfall + 0.45 * wicket_ratio + 0.20 * dot_ratio))), 1)
        level = "high" if score >= 60 else "moderate" if score >= 35 else "low"

    return {
        "innings_number": innings.innings_number,
        "batting_team": innings.batting_team,
        "pressure_index": score,
        "pressure_level": level,
        "current_run_rate": innings.current_run_rate,
        "required_run_rate": innings.required_run_rate,
        "wickets_remaining": innings.wickets_remaining,
        "balls_remaining": innings.balls_remaining,
        "recent_dot_pct": round(dot_ratio * 100.0, 1),
    }
