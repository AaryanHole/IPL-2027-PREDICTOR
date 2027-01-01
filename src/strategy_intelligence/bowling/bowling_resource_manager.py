"""Remaining bowling quota tracker respecting IPL 4-over maximum."""

from __future__ import annotations

from typing import Any

from src.strategy_intelligence.bowling.bowling_allocation import max_overs_per_bowler


def remaining_bowling_quota(
    bowler_legal_balls_bowled: dict[str, int],
    innings_overs_limit: int = 20,
) -> dict[str, Any]:
    cap = max_overs_per_bowler(innings_overs_limit)
    out: dict[str, Any] = {}
    for bowler, balls in bowler_legal_balls_bowled.items():
        overs_bowled = balls / 6.0
        rem = max(0.0, round(cap - overs_bowled, 2))
        out[bowler] = {
            "legal_balls_bowled": balls,
            "overs_bowled": f"{balls // 6}.{balls % 6}",
            "overs_remaining": rem,
            "quota_exhausted": balls >= cap * 6,
        }
    return {"max_overs_per_bowler": cap, "bowlers": out}
