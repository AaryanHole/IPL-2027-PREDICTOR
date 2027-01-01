"""
Transform parsed Cricsheet innings into the canonical deliveries table.

Key guarantees:
  - Preserves original delivery sequence (delivery_in_over, delivery_in_innings).
  - Explicitly distinguishes legal balls from wides and no-balls.
  - Preserves Super Over deliveries separately (is_super_over flag).
  - Never drops or merges re-bowled extras or multi-wicket events.
"""

from __future__ import annotations

from typing import Any

from .team_normalizer import normalize_team


def build_delivery_records_for_match(parsed: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract all deliveries for a single parsed Cricsheet match."""
    match_id = str(parsed["match_id"])
    registry = parsed.get("registry_people") or {}
    teams = parsed.get("teams") or []
    innings_list = parsed.get("innings") or []
    records: list[dict[str, Any]] = []

    for inn_idx, inn in enumerate(innings_list, start=1):
        batting_raw = str(inn.get("team", "")).strip() or None
        # Derive bowling team from match teams when not explicitly given on innings.
        other_teams = [t for t in teams if t != batting_raw]
        bowling_raw = other_teams[0] if len(other_teams) == 1 else None
        bat_map = normalize_team(batting_raw)
        bowl_map = normalize_team(bowling_raw)
        is_super_over = bool(inn.get("super_over", False))

        delivery_in_innings = 0
        legal_ball_in_innings = 0

        for over_obj in inn.get("overs") or []:
            over_number = int(over_obj.get("over", 0))
            legal_ball_in_over = 0

            for delivery_in_over, delivery in enumerate(over_obj.get("deliveries") or [], start=1):
                delivery_in_innings += 1
                extras_obj = delivery.get("extras") or {}
                runs_obj = delivery.get("runs") or {}

                extras_wides = int(extras_obj.get("wides", 0) or 0)
                extras_noballs = int(extras_obj.get("noballs", 0) or 0)
                extras_byes = int(extras_obj.get("byes", 0) or 0)
                extras_legbyes = int(extras_obj.get("legbyes", 0) or 0)
                extras_penalty = int(extras_obj.get("penalty", 0) or 0)

                is_wide = extras_wides > 0
                is_noball = extras_noballs > 0
                # Byes, legbyes, and penalty runs do not invalidate the delivery by themselves.
                is_legal_ball = not (is_wide or is_noball)

                if is_legal_ball:
                    legal_ball_in_over += 1
                    legal_ball_in_innings += 1

                extra_types = "|".join(sorted(k for k, v in extras_obj.items() if v)) or None

                batter = str(delivery.get("batter", "")).strip() or None
                bowler = str(delivery.get("bowler", "")).strip() or None
                non_striker = str(delivery.get("non_striker", "")).strip() or None

                wickets_list = delivery.get("wickets") or []
                is_wicket = len(wickets_list) > 0
                if is_wicket:
                    players_out = [str(w.get("player_out", "")).strip() for w in wickets_list if w.get("player_out")]
                    kinds = [str(w.get("kind", "")).strip() for w in wickets_list if w.get("kind")]
                    all_fielders: list[str] = []
                    for w in wickets_list:
                        for f in w.get("fielders") or []:
                            fname = str(f.get("name", "")).strip() if isinstance(f, dict) else str(f).strip()
                            if fname:
                                all_fielders.append(fname)
                    player_out = "|".join(players_out) or None
                    player_out_id = (
                        "|".join(registry.get(p, "UNKNOWN") for p in players_out) if players_out else None
                    )
                    wicket_kind = "|".join(kinds) or None
                    fielders = "|".join(all_fielders) or None
                else:
                    player_out = None
                    player_out_id = None
                    wicket_kind = None
                    fielders = None

                records.append(
                    {
                        "match_id": match_id,
                        "innings_number": inn_idx,
                        "is_super_over": is_super_over,
                        "batting_team_raw": batting_raw,
                        "batting_franchise_id": bat_map.franchise_id,
                        "bowling_team_raw": bowling_raw,
                        "bowling_franchise_id": bowl_map.franchise_id,
                        "over_number": over_number,
                        "delivery_in_over": delivery_in_over,
                        "delivery_in_innings": delivery_in_innings,
                        "is_wide": is_wide,
                        "is_noball": is_noball,
                        "is_legal_ball": is_legal_ball,
                        "legal_ball_in_over": legal_ball_in_over,
                        "legal_ball_in_innings": legal_ball_in_innings,
                        "batter": batter,
                        "batter_id": registry.get(batter) if batter else None,
                        "bowler": bowler,
                        "bowler_id": registry.get(bowler) if bowler else None,
                        "non_striker": non_striker,
                        "non_striker_id": registry.get(non_striker) if non_striker else None,
                        "runs_batter": int(runs_obj.get("batter", 0) or 0),
                        "runs_extras": int(runs_obj.get("extras", 0) or 0),
                        "runs_total": int(runs_obj.get("total", 0) or 0),
                        "extras_wides": extras_wides,
                        "extras_noballs": extras_noballs,
                        "extras_byes": extras_byes,
                        "extras_legbyes": extras_legbyes,
                        "extras_penalty": extras_penalty,
                        "extra_types": extra_types,
                        "is_wicket": is_wicket,
                        "wickets_count": len(wickets_list),
                        "player_out": player_out,
                        "player_out_id": player_out_id,
                        "wicket_kind": wicket_kind,
                        "fielders": fielders,
                    }
                )

    return records


def build_deliveries_table(parsed_matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build deterministically ordered canonical delivery records across all matches."""
    all_records: list[dict[str, Any]] = []
    for match in parsed_matches:
        all_records.extend(build_delivery_records_for_match(match))
    all_records.sort(key=lambda r: (r["match_id"], r["innings_number"], r["over_number"], r["delivery_in_over"]))
    return all_records
