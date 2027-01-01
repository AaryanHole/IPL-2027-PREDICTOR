"""Rolling momentum & wicket-loss impact analyzer."""

from __future__ import annotations

from typing import Any


def compute_momentum_series(
    timeline: list[dict[str, Any]],
    window_balls: int = 12,
) -> dict[str, Any]:
    """Compute rolling momentum score over recent legal deliveries.

    Momentum score combines batting run rate (relative to par 8.0 rpo) minus a
    wicket-loss penalty (`-1.5` per wicket in window). Explicitly bounded to `[-10, +10]`.
    """
    if not timeline:
        return {"window_balls": window_balls, "points": [], "largest_swing": None}

    points: list[dict[str, Any]] = []
    largest_swing: dict[str, Any] | None = None
    prev_prob: float | None = None

    for idx, step in enumerate(timeline):
        start = max(0, idx - window_balls + 1)
        win = timeline[start : idx + 1]
        win_runs = sum(int(w.get("runs_total", 0)) for w in win)
        win_legal = sum(1 for w in win if w.get("is_legal_ball", True))
        win_wkts = sum(1 for w in win if w.get("is_wicket", False))
        rpo = (win_runs * 6.0) / win_legal if win_legal > 0 else 0.0
        raw_momentum = (rpo - 8.0) - (win_wkts * 1.5)
        momentum = round(max(-10.0, min(10.0, raw_momentum)), 2)

        wp_team1 = float(step.get("win_prob_team1", 0.5))
        swing = round(wp_team1 - prev_prob, 4) if prev_prob is not None else 0.0
        prev_prob = wp_team1

        pt = {
            "seq": idx + 1,
            "innings_number": step.get("innings_number", 1),
            "overs_str": step.get("overs_str", "0.0"),
            "score": step.get("score", "0/0"),
            "momentum": momentum,
            "rolling_rpo": round(rpo, 2),
            "window_wickets": win_wkts,
            "prob_swing_team1": swing,
            "is_wicket": bool(step.get("is_wicket", False)),
            "runs_total": int(step.get("runs_total", 0)),
        }
        points.append(pt)
        if largest_swing is None or abs(swing) > abs(largest_swing["prob_swing_team1"]):
            largest_swing = pt

    return {
        "window_balls": window_balls,
        "points": points,
        "largest_swing": largest_swing,
    }
