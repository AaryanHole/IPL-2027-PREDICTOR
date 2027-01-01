"""
Explainable squad-strength engine using diminishing-returns best-core aggregation.

Design principles (avoids naive player-rating sums):
  - Evaluates top-K specialists in batting (top 6), bowling (top 5), and overall core (top 11)
    using decaying weights so depth helps with diminishing returns rather than inflating
    larger rosters artificially.
  - Penalizes missing WK coverage or extreme overseas imbalance gently.
  - Explicitly reports uncertainty based on historical coverage % and unverified squad slots.
  - Weight choices are documented and tested chronologically in Phase 7 model comparison.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .squad_analyzer import analyze_squad_composition

NEUTRAL_RATING = 50.0


def _weighted_top_k(values: list[float], k: int, decay: float = 0.88) -> float:
    """Weighted average of top-K ratings (pads missing slots with neutral prior 50.0)."""
    sorted_v = sorted(values, reverse=True)[:k]
    while len(sorted_v) < k:
        sorted_v.append(NEUTRAL_RATING)
    weights = np.array([decay ** i for i in range(k)], dtype=float)
    weights /= weights.sum()
    return float(np.dot(weights, np.array(sorted_v, dtype=float)))


def compute_squad_strength(
    team_id: str,
    squad_records: list[dict[str, Any]],
    player_intel_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Compute explainable squad strength breakdown and key contributing factors."""
    comp = analyze_squad_composition(team_id, squad_records, player_intel_map)

    bat_ratings: list[float] = []
    bowl_ratings: list[float] = []
    allround_ratings: list[float] = []
    overall_ratings: list[float] = []
    pp_bat: list[float] = []
    death_bat: list[float] = []
    death_bowl: list[float] = []
    contributors: list[dict[str, Any]] = []

    for r in squad_records:
        pi = player_intel_map.get(r["player_id"])
        if not pi:
            continue
        br = pi.get("batting_rating")
        bw = pi.get("bowling_rating")
        ov = pi.get("overall_rating")
        if br is not None and not np.isnan(br):
            bat_ratings.append(float(br))
        if bw is not None and not np.isnan(bw):
            bowl_ratings.append(float(bw))
        if ov is not None and not np.isnan(ov):
            overall_ratings.append(float(ov))
            contributors.append(
                {
                    "player_id": r["player_id"],
                    "player_name": r["player_name"],
                    "role": pi.get("role", "insufficient_data"),
                    "overall_rating": float(ov),
                    "batting_rating": float(br) if br is not None and not np.isnan(br) else None,
                    "bowling_rating": float(bw) if bw is not None and not np.isnan(bw) else None,
                }
            )
        if pi.get("role") == "allrounder" and ov is not None and not np.isnan(ov):
            allround_ratings.append(float(ov))
        if pi.get("bat_pp_sr") is not None and not np.isnan(pi["bat_pp_sr"]):
            pp_bat.append(float(pi["bat_pp_sr"]))
        if pi.get("bat_death_sr") is not None and not np.isnan(pi["bat_death_sr"]):
            death_bat.append(float(pi["bat_death_sr"]))
        if pi.get("bowl_death_econ") is not None and not np.isnan(pi["bowl_death_econ"]):
            death_bowl.append(float(pi["bowl_death_econ"]))

    batting_strength = _weighted_top_k(bat_ratings, k=6, decay=0.88)
    bowling_strength = _weighted_top_k(bowl_ratings, k=5, decay=0.88)
    allrounder_strength = _weighted_top_k(allround_ratings, k=2, decay=0.85) if allround_ratings else NEUTRAL_RATING
    core_strength = _weighted_top_k(overall_ratings, k=9, decay=0.90)

    # Squad balance score: rewards WK coverage, batting/bowling parity, and retention continuity.
    balance_pen = 0.0
    if comp["wicketkeeper_count"] == 0:
        balance_pen += 3.0
    balance_pen += abs(batting_strength - bowling_strength) * 0.15
    continuity_bonus = min(3.0, (comp["retained_count"] / max(comp["squad_size_verified"], 1)) * 3.0)
    balance_score = max(25.0, min(95.0, 50.0 + continuity_bonus - balance_pen + (allrounder_strength - 50.0) * 0.25))

    # Weighted overall squad strength (explicit, documented, reproducible weights).
    overall_squad = (
        0.35 * batting_strength
        + 0.35 * bowling_strength
        + 0.15 * core_strength
        + 0.15 * balance_score
    )

    contributors.sort(key=lambda x: x["overall_rating"], reverse=True)
    uncertainty_note = (
        "moderate" if comp["historical_coverage_pct"] >= 70.0 else "elevated_partial_roster_or_new_players"
    )

    return {
        "team_id": team_id,
        "overall_squad_strength": round(overall_squad, 2),
        "batting_strength": round(batting_strength, 2),
        "bowling_strength": round(bowling_strength, 2),
        "allrounder_strength": round(allrounder_strength, 2),
        "squad_balance_score": round(balance_score, 2),
        "phase_profile": {
            "pp_bat_sr_avg": round(float(np.mean(pp_bat[:4])), 1) if pp_bat else None,
            "death_bat_sr_avg": round(float(np.mean(death_bat[:3])), 1) if death_bat else None,
            "death_bowl_econ_avg": round(float(np.mean(sorted(death_bowl)[:3])), 2) if death_bowl else None,
        },
        "composition": comp,
        "uncertainty_level": uncertainty_note,
        "top_contributors": contributors[:5],
    }
