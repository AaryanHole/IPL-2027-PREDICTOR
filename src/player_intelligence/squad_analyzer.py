"""Squad composition analyzer: roles, overseas balance, depth & historical coverage."""

from __future__ import annotations

from typing import Any

import pandas as pd


def analyze_squad_composition(
    team_id: str,
    squad_records: list[dict[str, Any]],
    player_intel_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Summarize verified composition metrics without inventing missing stats."""
    total = len(squad_records)
    overseas = sum(1 for r in squad_records if r.get("is_overseas"))
    domestic = total - overseas
    retained = sum(1 for r in squad_records if r.get("acquisition_type") == "retained")
    traded = sum(1 for r in squad_records if r.get("acquisition_type") == "traded")
    auction = sum(1 for r in squad_records if r.get("acquisition_type") == "auction")
    wk_count = sum(1 for r in squad_records if r.get("is_wk_hint"))

    role_counts: dict[str, int] = {}
    with_history = 0
    total_exp = 0
    for r in squad_records:
        pi = player_intel_map.get(r["player_id"])
        if pi and pi.get("has_reliable_rating"):
            with_history += 1
        if pi:
            total_exp += int(pi.get("ipl_matches_prior") or 0)
            role = str(pi.get("role", "insufficient_data"))
        else:
            role = "wicketkeeper_batter" if r.get("is_wk_hint") else "insufficient_data"
        role_counts[role] = role_counts.get(role, 0) + 1

    return {
        "team_id": team_id,
        "squad_size_verified": total,
        "domestic_count": domestic,
        "overseas_count": overseas,
        "retained_count": retained,
        "traded_count": traded,
        "auction_count": auction,
        "wicketkeeper_count": wk_count,
        "players_with_reliable_ipl_rating": with_history,
        "historical_coverage_pct": round((with_history / total) * 100.0, 1) if total else 0.0,
        "avg_ipl_experience": round(total_exp / total, 1) if total else 0.0,
        "role_counts": role_counts,
    }
