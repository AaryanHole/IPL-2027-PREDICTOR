"""
Build canonical players and officials tables from parsed Cricsheet match data.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from typing import Any

from .team_normalizer import normalize_team


def _fallback_player_id(player_name: str) -> str:
    """Deterministic fallback identifier when Cricsheet registry ID is absent."""
    digest = hashlib.sha256(player_name.strip().lower().encode("utf-8")).hexdigest()[:8]
    return f"NO_REG_{digest}"


def build_players_table(parsed_matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate unique players across all matches using Cricsheet registry IDs."""
    name_counts: dict[str, Counter[str]] = defaultdict(Counter)
    has_reg: dict[str, bool] = {}
    dates: dict[str, list[str]] = defaultdict(list)
    matches_seen: dict[str, set[str]] = defaultdict(set)
    teams_seen: dict[str, set[str]] = defaultdict(set)

    for match in parsed_matches:
        match_id = str(match["match_id"])
        match_date = match.get("date")
        registry = match.get("registry_people") or {}
        players_by_team = match.get("players_by_team") or {}

        for team_raw, player_list in players_by_team.items():
            team_map = normalize_team(team_raw)
            for pname in player_list or []:
                clean_name = str(pname).strip()
                if not clean_name:
                    continue
                if clean_name in registry:
                    pid = registry[clean_name]
                    has_reg[pid] = True
                else:
                    pid = _fallback_player_id(clean_name)
                    has_reg.setdefault(pid, False)

                name_counts[pid][clean_name] += 1
                matches_seen[pid].add(match_id)
                teams_seen[pid].add(team_map.franchise_id)
                if match_date:
                    dates[pid].append(match_date)

    records: list[dict[str, Any]] = []
    for pid in sorted(name_counts.keys()):
        counts = name_counts[pid]
        canonical_name = counts.most_common(1)[0][0]
        variants = "|".join(sorted(counts.keys()))
        player_dates = sorted(dates[pid])
        records.append(
            {
                "player_id": pid,
                "player_name": canonical_name,
                "name_variants": variants,
                "has_registry_id": bool(has_reg.get(pid, False)),
                "matches_listed": len(matches_seen[pid]),
                "first_match_date": player_dates[0] if player_dates else None,
                "last_match_date": player_dates[-1] if player_dates else None,
                "teams_played_for_ids": "|".join(sorted(teams_seen[pid])),
            }
        )

    return records


def build_officials_table(parsed_matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract match official assignments (umpires, TV umpire, reserve, referee)."""
    records: list[dict[str, Any]] = []
    role_map = {
        "umpires": "umpire",
        "tv_umpires": "tv_umpire",
        "reserve_umpires": "reserve_umpire",
        "match_referees": "match_referee",
    }

    for match in parsed_matches:
        match_id = str(match["match_id"])
        registry = match.get("registry_people") or {}
        officials = match.get("officials") or {}

        for src_key, role in role_map.items():
            for name in officials.get(src_key) or []:
                clean_name = str(name).strip()
                if not clean_name:
                    continue
                official_id = registry.get(clean_name)
                records.append(
                    {
                        "match_id": match_id,
                        "role": role,
                        "official_name": clean_name,
                        "official_id": official_id,
                    }
                )

    records.sort(key=lambda r: (r["match_id"], r["role"], r["official_name"]))
    return records
