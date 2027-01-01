"""Classifies bowlers into tactical phase roles using shrunk economy."""

from __future__ import annotations

from typing import Any


def classify_bowling_roles(profiles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_player: dict[str, dict[str, Any]] = {}
    for row in profiles:
        pid = row["player_id"]
        if pid not in by_player:
            by_player[pid] = {
                "player_id": pid,
                "player_name": row["player_name"],
                "best_phase": row["phase"],
                "best_shrunk_economy": row["shrunk_economy"],
                "total_balls": 0,
                "total_wickets": 0,
                "phases": {},
            }
        entry = by_player[pid]
        entry["total_balls"] += row["legal_balls"]
        entry["total_wickets"] += row["wickets"]
        entry["phases"][row["phase"]] = row
        if row["shrunk_economy"] < entry["best_shrunk_economy"]:
            entry["best_phase"] = row["phase"]
            entry["best_shrunk_economy"] = row["shrunk_economy"]

    results = []
    for entry in by_player.values():
        bp = entry["best_phase"]
        role = (
            "powerplay_specialist"
            if bp == "powerplay"
            else "middle_overs_controller"
            if bp == "middle"
            else "death_specialist"
        )
        results.append({**entry, "tactical_role": role})
    results.sort(key=lambda r: (-r["total_wickets"], r["best_shrunk_economy"]))
    return results
