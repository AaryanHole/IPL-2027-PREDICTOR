"""Batting resource curve & acceleration requirement helper."""

from __future__ import annotations

from typing import Any


def evaluate_batting_resources(
    runs: int,
    wickets_remaining: int,
    balls_remaining: int,
    target: int | None = None,
    overs_limit: int = 20,
) -> dict[str, Any]:
    """Compare current scoring trajectory against historical T20 resource expectations."""
    max_balls = max(1, overs_limit * 6)
    balls_used = max(0, max_balls - balls_remaining)
    w_frac = max(0.0, min(1.0, wickets_remaining / 10.0))
    b_frac = max(0.0, min(1.0, balls_remaining / max_balls))
    # Concave resource proxy (approximating DLS remaining resource share)
    resource_pct = round(100.0 * (b_frac ** 0.72) * (w_frac ** 0.58), 1)
    crr = round((runs * 6.0) / balls_used, 2) if balls_used > 0 else 0.0
    expected_par_total = 172.0
    projected_score = round(runs + (expected_par_total * (resource_pct / 100.0)), 1)

    rec = "balanced_tempo"
    rrr = None
    if target is not None and target > 0:
        needed = max(0, target - runs)
        rrr = round((needed * 6.0) / balls_remaining, 2) if balls_remaining > 0 else None
        if rrr is not None and rrr > 11.5 and wickets_remaining >= 4:
            rec = "accelerate_aggressively"
        elif rrr is not None and rrr <= 7.0:
            rec = "preserve_wickets_control"
        elif wickets_remaining <= 3:
            rec = "rebuild_strike_rotation"
    elif balls_remaining <= 30 and wickets_remaining >= 5:
        rec = "death_overs_acceleration"

    return {
        "resource_remaining_pct": resource_pct,
        "current_run_rate": crr,
        "required_run_rate": rrr,
        "projected_score_par_adjusted": projected_score,
        "recommended_mode": rec,
        "disclaimer": "Resource curve is an approximate T20 heuristic, not official DLS tables.",
    }
