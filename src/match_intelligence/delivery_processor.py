"""Canonical cricket scoring rules & sequential delivery processor."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.innings_state import BatterLine, BowlerLine, InningsState, PartnershipRecord
from src.match_intelligence.match_state import MatchState

NON_BOWLER_WICKET_KINDS = {
    "run out",
    "retired hurt",
    "retired out",
    "obstructing the field",
    "handled the ball",
    "timed out",
    "hit the ball twice",
}


def format_overs(legal_balls: int, balls_per_over: int = 6) -> str:
    return f"{legal_balls // balls_per_over}.{legal_balls % balls_per_over}"


def _phase_for_over(over_number: int) -> str:
    if over_number < 6:
        return "powerplay"
    if over_number < 15:
        return "middle"
    return "death"


def _clean_str(val: Any, default: str = "") -> str:
    if val is None:
        return default
    s = str(val)
    return default if s in ("nan", "None", "") else s


def _clean_int(val: Any, default: int = 0) -> int:
    if val is None:
        return default
    try:
        if val != val:  # NaN
            return default
        return int(val)
    except (TypeError, ValueError):
        return default


def apply_delivery(state: MatchState, row: dict[str, Any]) -> tuple[MatchState, bool]:
    """Apply a single canonical delivery row to `state`.

    Returns `(state, applied)` where `applied=False` if the delivery key is a duplicate.
    Enforces cricket scoring rules for wides, no-balls, byes, legbyes, penalties,
    partnerships, innings transitions, and Super Overs.
    """
    innings_num = _clean_int(row.get("innings_number"), 1)
    over_num = _clean_int(row.get("over_number"), 0)
    deliv_in_inn = _clean_int(row.get("delivery_in_innings"), 0)
    dedup_key = (innings_num, over_num, deliv_in_inn)
    if deliv_in_inn > 0 and dedup_key in state.seen_delivery_keys:
        state.duplicate_deliveries_skipped += 1
        return state, False
    if deliv_in_inn > 0:
        state.seen_delivery_keys.add(dedup_key)

    is_super_over = bool(row.get("is_super_over", False)) or innings_num >= 3
    batting_team = _clean_str(row.get("batting_franchise_id") or row.get("batting_team_raw"), state.team1)
    bowling_team = _clean_str(row.get("bowling_franchise_id") or row.get("bowling_team_raw"), state.team2)
    target_val = row.get("supp_runs_target")
    target = _clean_int(target_val, 0) if target_val is not None and target_val == target_val else None
    inn: InningsState = state.get_or_create_innings(
        innings_number=innings_num,
        batting_team=batting_team,
        bowling_team=bowling_team,
        is_super_over=is_super_over,
        target=target if target and target > 0 else None,
    )

    batter_name = _clean_str(row.get("batter"), "Unknown")
    batter_id = _clean_str(row.get("batter_id"), batter_name)
    non_striker_name = _clean_str(row.get("non_striker"), "Unknown")
    non_striker_id = _clean_str(row.get("non_striker_id"), non_striker_name)
    bowler_name = _clean_str(row.get("bowler"), "Unknown")
    bowler_id = _clean_str(row.get("bowler_id"), bowler_name)

    runs_batter = _clean_int(row.get("runs_batter"))
    runs_extras = _clean_int(row.get("runs_extras"))
    runs_total = _clean_int(row.get("runs_total"), runs_batter + runs_extras)
    wides = _clean_int(row.get("extras_wides"))
    noballs = _clean_int(row.get("extras_noballs"))
    byes = _clean_int(row.get("extras_byes"))
    legbyes = _clean_int(row.get("extras_legbyes"))
    penalty = _clean_int(row.get("extras_penalty"))

    is_wide = bool(row.get("is_wide", wides > 0))
    is_noball = bool(row.get("is_noball", noballs > 0))
    is_legal = bool(row.get("is_legal_ball", (not is_wide and not is_noball)))

    # Ensure batter/non-striker/bowler lines exist
    if batter_id not in inn.batters:
        inn.batters[batter_id] = BatterLine(player_id=batter_id, name=batter_name)
    if non_striker_id not in inn.batters:
        inn.batters[non_striker_id] = BatterLine(player_id=non_striker_id, name=non_striker_name)
    if bowler_id not in inn.bowlers:
        inn.bowlers[bowler_id] = BowlerLine(player_id=bowler_id, name=bowler_name)

    # Partnership tracking
    pair_ids = tuple(sorted((batter_id, non_striker_id)))
    if not inn.partnerships or not inn.partnerships[-1].active or inn.current_batter_pair != pair_ids:
        if inn.partnerships and inn.partnerships[-1].active:
            inn.partnerships[-1].active = False
        inn.partnerships.append(
            PartnershipRecord(
                wicket_number=inn.wickets + 1,
                batter1_id=batter_id,
                batter1_name=batter_name,
                batter2_id=non_striker_id,
                batter2_name=non_striker_name,
            )
        )
        inn.current_batter_pair = pair_ids
    partnership = inn.partnerships[-1]

    # Team runs & extras
    inn.runs += runs_total
    inn.deliveries_processed += 1
    inn.extras_total += runs_extras
    inn.extras_wides += wides
    inn.extras_noballs += noballs
    inn.extras_byes += byes
    inn.extras_legbyes += legbyes
    inn.extras_penalty += penalty
    if is_legal:
        inn.legal_balls += 1

    phase = _phase_for_over(over_num)
    if not is_super_over:
        inn.phase_runs[phase] += runs_total
        if is_legal:
            inn.phase_balls[phase] += 1

    # Batter updates (wides do not count as balls faced)
    bat = inn.batters[batter_id]
    bat.runs += runs_batter
    if not is_wide:
        bat.balls_faced += 1
    if runs_batter == 4:
        bat.fours += 1
        inn.fours += 1
        partnership.fours += 1
    elif runs_batter == 6:
        bat.sixes += 1
        inn.sixes += 1
        partnership.sixes += 1
    if is_legal and runs_total == 0:
        inn.dots += 1
    if not is_wide and runs_batter == 0:
        bat.dots += 1

    # Bowler updates (byes/legbyes/penalties excluded from runs conceded)
    bowl = inn.bowlers[bowler_id]
    bowler_runs_this = runs_batter + wides + noballs
    bowl.runs_conceded += bowler_runs_this
    bowl.wides += wides
    bowl.noballs += noballs
    if is_legal:
        bowl.legal_balls += 1
    if is_legal and bowler_runs_this == 0:
        bowl.dots += 1
    if runs_batter == 4:
        bowl.fours_conceded += 1
    elif runs_batter == 6:
        bowl.sixes_conceded += 1

    # Partnership updates
    partnership.runs += runs_total
    partnership.extras += runs_extras
    if is_legal:
        partnership.balls += 1
    if batter_id == partnership.batter1_id:
        partnership.batter1_runs += runs_batter
    else:
        partnership.batter2_runs += runs_batter

    # Wicket handling
    is_wicket = bool(row.get("is_wicket", False))
    wickets_count = _clean_int(row.get("wickets_count"), 1 if is_wicket else 0)
    wicket_kind = _clean_str(row.get("wicket_kind"), "") or None
    player_out_id = _clean_str(row.get("player_out_id"), "")
    player_out_name = _clean_str(row.get("player_out"), "")
    if is_wicket and wickets_count > 0:
        inn.wickets += wickets_count
        if not is_super_over:
            inn.phase_wickets[phase] += wickets_count
        out_id = player_out_id or batter_id
        if out_id in inn.batters:
            inn.batters[out_id].is_out = True
            inn.batters[out_id].dismissal_kind = wicket_kind
            if wicket_kind and wicket_kind.lower() not in NON_BOWLER_WICKET_KINDS:
                inn.batters[out_id].bowler_dismissal = bowler_name
        if wicket_kind and wicket_kind.lower() not in NON_BOWLER_WICKET_KINDS:
            bowl.wickets += wickets_count
        inn.fall_of_wickets.append(
            {
                "wicket_number": inn.wickets,
                "score": inn.runs,
                "overs": inn.overs_str,
                "player_out": player_out_name or batter_name,
                "wicket_kind": wicket_kind,
                "bowler": bowler_name,
            }
        )
        partnership.active = False
        inn.current_batter_pair = None

    inn.last_striker_id = batter_id
    inn.last_non_striker_id = non_striker_id
    inn.last_bowler_id = bowler_id

    event = {
        "innings_number": innings_num,
        "over": over_num,
        "legal_ball_in_over": _clean_int(row.get("legal_ball_in_over"), 0),
        "delivery_in_innings": deliv_in_inn,
        "overs_str": inn.overs_str,
        "is_super_over": is_super_over,
        "batter": batter_name,
        "bowler": bowler_name,
        "non_striker": non_striker_name,
        "runs_batter": runs_batter,
        "runs_extras": runs_extras,
        "runs_total": runs_total,
        "extra_types": _clean_str(row.get("extra_types"), "") or None,
        "is_legal_ball": is_legal,
        "is_wicket": is_wicket,
        "wicket_kind": wicket_kind,
        "player_out": player_out_name or None,
        "score": f"{inn.runs}/{inn.wickets}",
        "runs": inn.runs,
        "wickets": inn.wickets,
        "target": inn.target,
        "rrr": inn.required_run_rate,
        "crr": inn.current_run_rate,
        "phase": "super_over" if is_super_over else phase,
    }
    inn.recent_events.append(event)
    if len(inn.recent_events) > 24:
        inn.recent_events = inn.recent_events[-24:]

    # Check innings completion
    if inn.target is not None and inn.runs >= inn.target:
        inn.is_complete = True
    elif inn.wickets_remaining <= 0 or inn.balls_remaining <= 0:
        inn.is_complete = True

    return state, True
