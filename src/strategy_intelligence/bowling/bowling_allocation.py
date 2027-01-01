"""IPL bowling quota constraint validator (max 4 overs in standard 20-over innings)."""

from __future__ import annotations

import math
from typing import Any


def max_overs_per_bowler(innings_overs_limit: int = 20) -> int:
    """Standard IPL rule: ceil(innings_overs / 5), capped at 4 for 20-over matches."""
    if innings_overs_limit <= 0:
        return 0
    return max(1, math.ceil(innings_overs_limit / 5.0))


def validate_and_score_allocation(
    allocation: dict[str, int],
    innings_overs_limit: int = 20,
    bowler_expected_econ: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Validate bowling over allocation against IPL quota constraints."""
    cap = max_overs_per_bowler(innings_overs_limit)
    violations: list[str] = []
    total_overs = 0
    for bowler, overs in allocation.items():
        if overs < 0:
            violations.append(f"{bowler}: negative overs ({overs})")
        if overs > cap:
            violations.append(f"{bowler}: exceeds max {cap} overs ({overs})")
        total_overs += int(overs)
    if total_overs > innings_overs_limit:
        violations.append(f"total overs ({total_overs}) exceeds innings limit ({innings_overs_limit})")

    expected_runs = None
    if bowler_expected_econ:
        expected_runs = round(sum(allocation[b] * bowler_expected_econ.get(b, 8.4) for b in allocation), 2)

    return {
        "valid": len(violations) == 0,
        "max_overs_per_bowler": cap,
        "total_overs_allocated": total_overs,
        "innings_overs_limit": innings_overs_limit,
        "violations": violations,
        "expected_runs_conceded": expected_runs,
    }
