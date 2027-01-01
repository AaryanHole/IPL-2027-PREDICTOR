"""
Reusable parser for Cricsheet IPL JSON files (schema versions 1.0.0 and 1.1.0).

Extracts raw structured records without inventing missing values or discarding
deliveries, extras, or Super Overs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def normalize_season_year(raw_season: Any) -> int | None:
    """
    Convert raw Cricsheet season labels to integer calendar year.

    Examples:
      '2007/08' -> 2008
      '2009/10' -> 2010
      '2020/21' -> 2020 (IPL 2020 took place Sep-Nov 2020)
      '2026'    -> 2026
    """
    if raw_season is None:
        return None
    text = str(raw_season).strip()
    if not text:
        return None
    if text == "2020/21":
        return 2020
    if "/" in text:
        parts = text.split("/")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            century = parts[0][:2]
            suffix = parts[1] if len(parts[1]) == 4 else century + parts[1].zfill(2)
            return int(suffix)
    return int(text) if text.isdigit() else None


def parse_match_json(json_path: Path) -> dict[str, Any]:
    """
    Parse a single Cricsheet JSON match file into a normalized dict structure.

    Handles both schema versions 1.0.0 and 1.1.0 and missing optional fields.
    """
    with json_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    meta = payload.get("meta") or {}
    info = payload.get("info") or {}
    innings = payload.get("innings") or []
    match_id = json_path.stem

    registry_people: dict[str, str] = {}
    registry = info.get("registry") or {}
    if isinstance(registry.get("people"), dict):
        registry_people = {str(k): str(v) for k, v in registry["people"].items()}

    dates = [str(d) for d in (info.get("dates") or [])]
    teams = [str(t) for t in (info.get("teams") or [])]
    event = info.get("event") or {}
    toss = info.get("toss") or {}
    outcome = info.get("outcome") or {}
    officials = info.get("officials") or {}
    players_by_team = info.get("players") or {}
    pom_list = info.get("player_of_match") or []

    return {
        "match_id": match_id,
        "data_version": str(meta.get("data_version", "")).strip() or None,
        "season_raw": str(info.get("season", "")).strip() or None,
        "season_year": normalize_season_year(info.get("season")),
        "date": dates[0] if dates else None,
        "dates_count": len(dates),
        "event_name": str(event.get("name", "")).strip() or None,
        "match_number": event.get("match_number"),
        "stage": str(event.get("stage", "")).strip() or None,
        "match_type": str(info.get("match_type", "")).strip() or None,
        "gender": str(info.get("gender", "")).strip() or None,
        "team_type": str(info.get("team_type", "")).strip() or None,
        "overs": int(info["overs"]) if info.get("overs") is not None else None,
        "balls_per_over": int(info["balls_per_over"]) if info.get("balls_per_over") is not None else None,
        "venue_raw": str(info.get("venue", "")).strip() or None,
        "city_raw": str(info.get("city", "")).strip() or None,
        "teams": teams,
        "toss_winner_raw": str(toss.get("winner", "")).strip() or None,
        "toss_decision": str(toss.get("decision", "")).strip() or None,
        "outcome": outcome,
        "player_of_match": str(pom_list[0]).strip() if pom_list else None,
        "officials": officials,
        "players_by_team": players_by_team,
        "registry_people": registry_people,
        "innings": innings,
    }


def iter_cricsheet_matches(dataset_dir: Path) -> list[dict[str, Any]]:
    """Load and parse all JSON match files from the Cricsheet directory."""
    json_files = sorted(p for p in dataset_dir.iterdir() if p.is_file() and p.suffix.lower() == ".json")
    return [parse_match_json(path) for path in json_files]
