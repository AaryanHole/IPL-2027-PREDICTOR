"""
Transform parsed Cricsheet match payloads into the canonical matches table.
"""

from __future__ import annotations

from typing import Any

from .team_normalizer import normalize_team
from .venue_normalizer import normalize_venue


def build_match_record(parsed: dict[str, Any]) -> dict[str, Any]:
    """Build a single canonical match row from a parsed Cricsheet match dict."""
    teams = parsed["teams"]
    team1_raw = teams[0] if len(teams) > 0 else None
    team2_raw = teams[1] if len(teams) > 1 else None
    t1 = normalize_team(team1_raw)
    t2 = normalize_team(team2_raw)

    venue_map = normalize_venue(parsed.get("venue_raw"), parsed.get("city_raw"))

    toss_winner_raw = parsed.get("toss_winner_raw")
    toss_team = normalize_team(toss_winner_raw) if toss_winner_raw else None

    outcome = parsed.get("outcome") or {}
    raw_result = str(outcome.get("result", "")).strip().lower()
    if raw_result == "tie":
        outcome_type = "tie"
    elif raw_result == "no result":
        outcome_type = "no_result"
    elif outcome.get("winner"):
        outcome_type = "normal"
    else:
        outcome_type = raw_result or "unknown"

    winner_raw = str(outcome.get("winner", "")).strip() or None
    winner_team = normalize_team(winner_raw) if winner_raw else None

    eliminator_raw = str(outcome.get("eliminator", "")).strip() or None
    eliminator_team = normalize_team(eliminator_raw) if eliminator_raw else None

    by_obj = outcome.get("by") or {}
    win_by_runs = int(by_obj["runs"]) if "runs" in by_obj and by_obj["runs"] is not None else None
    win_by_wickets = int(by_obj["wickets"]) if "wickets" in by_obj and by_obj["wickets"] is not None else None
    result_method = str(outcome.get("method", "")).strip() or None

    registry = parsed.get("registry_people") or {}
    pom_name = parsed.get("player_of_match")
    pom_id = registry.get(pom_name) if pom_name else None

    innings_list = parsed.get("innings") or []
    so_innings_count = sum(1 for inn in innings_list if bool(inn.get("super_over", False)))
    reg_innings_count = len(innings_list) - so_innings_count

    total_deliveries = 0
    total_runs = 0
    for inn in innings_list:
        for over_obj in inn.get("overs") or []:
            for delivery in over_obj.get("deliveries") or []:
                total_deliveries += 1
                total_runs += int((delivery.get("runs") or {}).get("total", 0))

    match_number = parsed.get("match_number")
    match_number_str = str(match_number) if match_number is not None else None

    return {
        "match_id": str(parsed["match_id"]),
        "data_version": parsed.get("data_version"),
        "season_raw": parsed.get("season_raw"),
        "season_year": parsed.get("season_year"),
        "date": parsed.get("date"),
        "dates_count": int(parsed.get("dates_count", 0)),
        "event_name": parsed.get("event_name"),
        "match_number": match_number_str,
        "stage": parsed.get("stage"),
        "match_type": parsed.get("match_type"),
        "gender": parsed.get("gender"),
        "team_type": parsed.get("team_type"),
        "overs": parsed.get("overs"),
        "balls_per_over": parsed.get("balls_per_over"),
        "team1_raw": team1_raw,
        "team2_raw": team2_raw,
        "team1_franchise_id": t1.franchise_id,
        "team2_franchise_id": t2.franchise_id,
        "team1_display": t1.display_name,
        "team2_display": t2.display_name,
        "team1_current_franchise_id": t1.current_franchise_id,
        "team2_current_franchise_id": t2.current_franchise_id,
        "venue_raw": parsed.get("venue_raw"),
        "city_raw": parsed.get("city_raw"),
        "venue_id": venue_map.venue_id,
        "venue_canonical": venue_map.venue_canonical,
        "city_canonical": venue_map.city_canonical,
        "country": venue_map.country,
        "toss_winner_raw": toss_winner_raw,
        "toss_winner_franchise_id": toss_team.franchise_id if toss_team else None,
        "toss_decision": parsed.get("toss_decision"),
        "outcome_type": outcome_type,
        "result_method": result_method,
        "winner_raw": winner_raw,
        "winner_franchise_id": winner_team.franchise_id if winner_team else None,
        "eliminator_raw": eliminator_raw,
        "eliminator_franchise_id": eliminator_team.franchise_id if eliminator_team else None,
        "win_by_runs": win_by_runs,
        "win_by_wickets": win_by_wickets,
        "player_of_match": pom_name,
        "player_of_match_id": pom_id,
        "super_over_occurred": so_innings_count > 0,
        "innings_count": len(innings_list),
        "regular_innings_count": reg_innings_count,
        "super_over_innings_count": so_innings_count,
        "total_deliveries": total_deliveries,
        "total_runs": total_runs,
    }


def build_matches_table(parsed_matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build deterministically ordered canonical match records."""
    records = [build_match_record(m) for m in parsed_matches]
    records.sort(key=lambda r: (r["date"] or "", r["match_id"]))
    return records
