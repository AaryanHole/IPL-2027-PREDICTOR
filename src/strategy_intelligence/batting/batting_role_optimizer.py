"""Shrinkage-backed batting role suitability classifier."""

from __future__ import annotations

from typing import Any


def classify_batting_roles(order_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign primary tactical batting role using shrunk position performance."""
    classified: list[dict[str, Any]] = []
    for row in order_rows:
        pg = row["position_group"]
        sr = row["shrunk_strike_rate"]
        b_pct = row["boundary_pct"]
        if pg == "top_1_3":
            role = "powerplay_enforcer" if sr >= 138 and b_pct >= 17 else "top_order_anchor"
        elif pg == "middle_4_5":
            role = "middle_overs_aggressor" if sr >= 136 else "middle_overs_stabilizer"
        else:
            role = "death_finisher" if sr >= 140 else "utility_lower_order"
        classified.append({**row, "tactical_role": role})
    return classified
