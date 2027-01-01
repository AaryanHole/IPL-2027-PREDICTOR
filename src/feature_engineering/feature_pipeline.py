"""
Chronologically leak-free Phase 2 feature engineering pipeline.

Core guarantee (Same-Date Batching):
  Matches are grouped strictly by ascending `date`. For every date `d`:
    1. READ PHASE:  Snapshot ALL pre-match features for every match on date `d`
                    using ONLY state accumulated from matches with `date < d`.
    2. COMMIT PHASE: Update Elo, team histories, rolling buffers, player stats,
                    venue stats, and head-to-head counters with matches from `d`.

Outputs (saved to data/processed/):
  - elo_history.parquet
  - team_match_features.parquet
  - player_match_features.parquet
  - venue_features.parquet
  - historical_feature_dataset.parquet
"""

from __future__ import annotations

import json
import math
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .aggregators import aggregate_match_innings_stats
from .constants import (
    MIN_BAT_BALLS_FOR_RATE,
    MIN_BOWL_BALLS_FOR_RATE,
    MIN_TEAM_MATCHES_FOR_CONSISTENCY,
    get_franchise_key,
)
from .elo import EloTracker


def _safe_div(num: float, den: float, scale: float = 1.0) -> float | None:
    if den <= 0:
        return None
    return (num / den) * scale


def _safe_std(values: list[float], min_len: int = MIN_TEAM_MATCHES_FOR_CONSISTENCY) -> float | None:
    if len(values) < min_len:
        return None
    return float(np.std(values, ddof=1))


def _infer_player_role(bat_balls: int, bowl_balls: int) -> str:
    """Data-driven historical role indicator based strictly on prior involvement."""
    total = bat_balls + bowl_balls
    if total < 30:
        return "insufficient_data"
    bat_share = bat_balls / total
    if bat_share >= 0.75:
        return "batter"
    if bat_share <= 0.25:
        return "bowler"
    return "allrounder"


class _TeamState:
    def __init__(self) -> None:
        self.matches_played = 0
        self.decisive_matches = 0
        self.wins = 0
        self.ties = 0
        self.recent_results: deque[float] = deque(maxlen=10)
        self.recent_runs_scored: deque[int] = deque(maxlen=10)
        self.recent_wickets_taken: deque[int] = deque(maxlen=10)
        self.recent_runs_conceded: deque[int] = deque(maxlen=10)
        self.recent_legal_balls_bowled: deque[int] = deque(maxlen=10)
        # Career batting accumulators
        self.bat_innings = 0
        self.bat_runs = 0
        self.bat_balls = 0
        self.bat_wickets = 0
        self.bat_boundaries = 0
        self.bat_phase_runs = {"pp": 0, "mid": 0, "death": 0}
        self.bat_phase_balls = {"pp": 0, "mid": 0, "death": 0}
        # Career bowling accumulators
        self.bowl_innings = 0
        self.bowl_runs = 0
        self.bowl_balls = 0
        self.bowl_wickets = 0
        self.bowl_dots = 0
        self.bowl_boundaries = 0
        self.bowl_phase_runs = {"pp": 0, "mid": 0, "death": 0}
        self.bowl_phase_balls = {"pp": 0, "mid": 0, "death": 0}
        # Venue-specific record: venue_id -> [wins, decisive, innings_runs, innings_count]
        self.venue_stats: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])


class _PlayerState:
    def __init__(self, player_name: str = "") -> None:
        self.player_name = player_name
        self.matches_appeared = 0
        self.bat_innings = 0
        self.bat_runs = 0
        self.bat_balls = 0
        self.bat_dismissals = 0
        self.bat_boundaries = 0
        self.bat_pp_runs = 0
        self.bat_pp_balls = 0
        self.bat_mid_runs = 0
        self.bat_mid_balls = 0
        self.bat_death_runs = 0
        self.bat_death_balls = 0
        self.recent_bat_runs: deque[int] = deque(maxlen=10)
        self.recent_bat_balls: deque[int] = deque(maxlen=10)

        self.bowl_innings = 0
        self.bowl_runs = 0
        self.bowl_balls = 0
        self.bowl_wickets = 0
        self.bowl_dots = 0
        self.bowl_boundaries = 0
        self.bowl_pp_runs = 0
        self.bowl_pp_balls = 0
        self.bowl_mid_runs = 0
        self.bowl_mid_balls = 0
        self.bowl_death_runs = 0
        self.bowl_death_balls = 0
        self.recent_bowl_wickets: deque[int] = deque(maxlen=10)
        self.recent_bowl_runs: deque[int] = deque(maxlen=10)
        self.recent_bowl_balls: deque[int] = deque(maxlen=10)


class _VenueState:
    def __init__(self) -> None:
        self.matches = 0
        self.decisive_matches = 0
        self.chase_wins = 0
        self.bat_first_wins = 0
        self.inn1_runs = 0
        self.inn1_count = 0
        self.inn2_runs = 0
        self.inn2_count = 0
        self.total_wickets = 0
        self.total_innings = 0
        self.total_boundaries = 0
        self.total_dots = 0
        self.total_legal_balls = 0
        self.phase_runs = {"pp": 0, "mid": 0, "death": 0}
        self.phase_balls = {"pp": 0, "mid": 0, "death": 0}


def _snapshot_team(
    st: _TeamState,
    opp_key: str,
    venue_id: str,
    h2h_history: dict[tuple[str, str], deque[float]],
    h2h_totals: dict[tuple[str, str], list[float]],
    team_key: str,
) -> dict[str, Any]:
    res_list = list(st.recent_results)
    res_5 = res_list[-5:]
    res_10 = res_list[-10:]
    runs_5 = list(st.recent_runs_scored)[-5:]
    runs_10 = list(st.recent_runs_scored)[-10:]
    wkts_5 = list(st.recent_wickets_taken)[-5:]
    wkts_10 = list(st.recent_wickets_taken)[-10:]
    rc_5 = list(st.recent_runs_conceded)[-5:]
    lb_5 = list(st.recent_legal_balls_bowled)[-5:]
    rc_10 = list(st.recent_runs_conceded)[-10:]
    lb_10 = list(st.recent_legal_balls_bowled)[-10:]

    vs = st.venue_stats[venue_id]
    pair = (team_key, opp_key)
    h2h_tot = h2h_totals[pair]
    h2h_recent = list(h2h_history[pair])[-5:]

    return {
        "matches_prior": st.matches_played,
        "decisive_prior": st.decisive_matches,
        "win_rate_career": _safe_div(st.wins, st.decisive_matches),
        "win_rate_last5": _safe_div(sum(res_5), len(res_5)) if res_5 else None,
        "win_rate_last10": _safe_div(sum(res_10), len(res_10)) if res_10 else None,
        "runs_per_inn_career": _safe_div(st.bat_runs, st.bat_innings),
        "runs_per_inn_last5": float(np.mean(runs_5)) if runs_5 else None,
        "runs_per_inn_last10": float(np.mean(runs_10)) if runs_10 else None,
        "runs_std_last10": _safe_std([float(x) for x in runs_10]),
        "bat_avg_career": _safe_div(st.bat_runs, st.bat_wickets),
        "bat_sr_career": _safe_div(st.bat_runs, st.bat_balls, 100.0) if st.bat_balls >= MIN_BAT_BALLS_FOR_RATE else None,
        "bat_boundary_pct_career": _safe_div(st.bat_boundaries, st.bat_balls, 100.0) if st.bat_balls >= MIN_BAT_BALLS_FOR_RATE else None,
        "bat_dismissal_rate_career": _safe_div(st.bat_wickets, st.bat_balls, 100.0) if st.bat_balls >= MIN_BAT_BALLS_FOR_RATE else None,
        "bat_pp_rpo": _safe_div(st.bat_phase_runs["pp"], st.bat_phase_balls["pp"], 6.0),
        "bat_mid_rpo": _safe_div(st.bat_phase_runs["mid"], st.bat_phase_balls["mid"], 6.0),
        "bat_death_rpo": _safe_div(st.bat_phase_runs["death"], st.bat_phase_balls["death"], 6.0),
        "wkts_per_inn_career": _safe_div(st.bowl_wickets, st.bowl_innings),
        "wkts_per_inn_last5": float(np.mean(wkts_5)) if wkts_5 else None,
        "wkts_per_inn_last10": float(np.mean(wkts_10)) if wkts_10 else None,
        "wkts_std_last10": _safe_std([float(x) for x in wkts_10]),
        "bowl_econ_career": _safe_div(st.bowl_runs, st.bowl_balls, 6.0) if st.bowl_balls >= MIN_BOWL_BALLS_FOR_RATE else None,
        "bowl_econ_last5": _safe_div(sum(rc_5), sum(lb_5), 6.0) if sum(lb_5) > 0 else None,
        "bowl_econ_last10": _safe_div(sum(rc_10), sum(lb_10), 6.0) if sum(lb_10) > 0 else None,
        "bowl_sr_career": _safe_div(st.bowl_balls, st.bowl_wickets),
        "bowl_dot_pct_career": _safe_div(st.bowl_dots, st.bowl_balls, 100.0) if st.bowl_balls >= MIN_BOWL_BALLS_FOR_RATE else None,
        "bowl_boundary_conceded_pct": _safe_div(st.bowl_boundaries, st.bowl_balls, 100.0) if st.bowl_balls >= MIN_BOWL_BALLS_FOR_RATE else None,
        "bowl_pp_econ": _safe_div(st.bowl_phase_runs["pp"], st.bowl_phase_balls["pp"], 6.0),
        "bowl_mid_econ": _safe_div(st.bowl_phase_runs["mid"], st.bowl_phase_balls["mid"], 6.0),
        "bowl_death_econ": _safe_div(st.bowl_phase_runs["death"], st.bowl_phase_balls["death"], 6.0),
        "venue_matches_prior": int(vs[1]),
        "venue_win_rate_prior": _safe_div(vs[0], vs[1]),
        "venue_avg_score_prior": _safe_div(vs[2], vs[3]),
        "h2h_matches_prior": int(h2h_tot[1]),
        "h2h_win_rate_prior": _safe_div(h2h_tot[0], h2h_tot[1]),
        "h2h_win_rate_last5": _safe_div(sum(h2h_recent), len(h2h_recent)) if h2h_recent else None,
    }


def _snapshot_venue(vs: _VenueState, match_id: str, date: str, season_year: int, venue_id: str) -> dict[str, Any]:
    return {
        "match_id": match_id,
        "date": date,
        "season_year": season_year,
        "venue_id": venue_id,
        "venue_matches_prior": vs.matches,
        "venue_decisive_prior": vs.decisive_matches,
        "venue_chase_win_rate": _safe_div(vs.chase_wins, vs.decisive_matches),
        "venue_bat_first_win_rate": _safe_div(vs.bat_first_wins, vs.decisive_matches),
        "venue_avg_inn1_score": _safe_div(vs.inn1_runs, vs.inn1_count),
        "venue_avg_inn2_score": _safe_div(vs.inn2_runs, vs.inn2_count),
        "venue_avg_wickets_per_inn": _safe_div(vs.total_wickets, vs.total_innings),
        "venue_boundary_pct": _safe_div(vs.total_boundaries, vs.total_legal_balls, 100.0),
        "venue_dot_pct": _safe_div(vs.total_dots, vs.total_legal_balls, 100.0),
        "venue_pp_rpo": _safe_div(vs.phase_runs["pp"], vs.phase_balls["pp"], 6.0),
        "venue_mid_rpo": _safe_div(vs.phase_runs["mid"], vs.phase_balls["mid"], 6.0),
        "venue_death_rpo": _safe_div(vs.phase_runs["death"], vs.phase_balls["death"], 6.0),
    }


def _snapshot_player(
    pst: _PlayerState,
    match_id: str,
    date: str,
    season_year: int,
    player_id: str,
    team_key: str,
) -> dict[str, Any]:
    rb5 = list(pst.recent_bat_runs)[-5:]
    bb5 = list(pst.recent_bat_balls)[-5:]
    rb10 = list(pst.recent_bat_runs)[-10:]
    rw5 = list(pst.recent_bowl_wickets)[-5:]
    rc5 = list(pst.recent_bowl_runs)[-5:]
    lb5 = list(pst.recent_bowl_balls)[-5:]
    rw10 = list(pst.recent_bowl_wickets)[-10:]

    return {
        "match_id": match_id,
        "date": date,
        "season_year": season_year,
        "player_id": player_id,
        "player_name": pst.player_name,
        "team_key": team_key,
        "prior_matches": pst.matches_appeared,
        "inferred_role_prior": _infer_player_role(pst.bat_balls, pst.bowl_balls),
        "bat_innings_prior": pst.bat_innings,
        "bat_runs_prior": pst.bat_runs,
        "bat_balls_prior": pst.bat_balls,
        "bat_avg_prior": _safe_div(pst.bat_runs, pst.bat_dismissals),
        "bat_sr_prior": _safe_div(pst.bat_runs, pst.bat_balls, 100.0) if pst.bat_balls >= MIN_BAT_BALLS_FOR_RATE else None,
        "bat_boundary_pct_prior": _safe_div(pst.bat_boundaries, pst.bat_balls, 100.0) if pst.bat_balls >= MIN_BAT_BALLS_FOR_RATE else None,
        "bat_runs_last5_mean": float(np.mean(rb5)) if rb5 else None,
        "bat_sr_last5": _safe_div(sum(rb5), sum(bb5), 100.0) if sum(bb5) > 0 else None,
        "bat_runs_std_last10": _safe_std([float(x) for x in rb10]),
        "bat_pp_sr": _safe_div(pst.bat_pp_runs, pst.bat_pp_balls, 100.0),
        "bat_mid_sr": _safe_div(pst.bat_mid_runs, pst.bat_mid_balls, 100.0),
        "bat_death_sr": _safe_div(pst.bat_death_runs, pst.bat_death_balls, 100.0),
        "bowl_innings_prior": pst.bowl_innings,
        "bowl_wickets_prior": pst.bowl_wickets,
        "bowl_balls_prior": pst.bowl_balls,
        "bowl_econ_prior": _safe_div(pst.bowl_runs, pst.bowl_balls, 6.0) if pst.bowl_balls >= MIN_BOWL_BALLS_FOR_RATE else None,
        "bowl_sr_prior": _safe_div(pst.bowl_balls, pst.bowl_wickets),
        "bowl_dot_pct_prior": _safe_div(pst.bowl_dots, pst.bowl_balls, 100.0) if pst.bowl_balls >= MIN_BOWL_BALLS_FOR_RATE else None,
        "bowl_wickets_last5_mean": float(np.mean(rw5)) if rw5 else None,
        "bowl_econ_last5": _safe_div(sum(rc5), sum(lb5), 6.0) if sum(lb5) > 0 else None,
        "bowl_wickets_std_last10": _safe_std([float(x) for x in rw10]),
        "bowl_pp_econ": _safe_div(pst.bowl_pp_runs, pst.bowl_pp_balls, 6.0),
        "bowl_mid_econ": _safe_div(pst.bowl_mid_runs, pst.bowl_mid_balls, 6.0),
        "bowl_death_econ": _safe_div(pst.bowl_death_runs, pst.bowl_death_balls, 6.0),
    }


def build_phase2_features(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
    output_dir: Path | None = None,
) -> dict[str, pd.DataFrame]:
    """
    Build all five chronologically leak-free Phase 2 feature tables.

    Can be called with subsets of matches/deliveries inside unit tests.
    """
    matches_sorted = matches.sort_values(["date", "match_id"]).reset_index(drop=True)
    team_inn, team_phase, player_bat, player_bowl = aggregate_match_innings_stats(deliveries)

    # Index pre-aggregated tables by match_id for O(1) per-day lookup.
    inn_by_match = {mid: grp for mid, grp in team_inn.groupby("match_id")}
    phase_by_match = {mid: grp for mid, grp in team_phase.groupby("match_id")}
    pbat_by_match = {mid: grp for mid, grp in player_bat.groupby("match_id")}
    pbowl_by_match = {mid: grp for mid, grp in player_bowl.groupby("match_id")}

    elo = EloTracker()
    team_states: dict[str, _TeamState] = defaultdict(_TeamState)
    player_states: dict[str, _PlayerState] = defaultdict(_PlayerState)
    venue_states: dict[str, _VenueState] = defaultdict(_VenueState)
    h2h_history: dict[tuple[str, str], deque[float]] = defaultdict(lambda: deque(maxlen=5))
    h2h_totals: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0.0])

    elo_rows: list[dict[str, Any]] = []
    team_feat_rows: list[dict[str, Any]] = []
    player_feat_rows: list[dict[str, Any]] = []
    venue_feat_rows: list[dict[str, Any]] = []
    match_feat_rows: list[dict[str, Any]] = []

    # Process strictly by calendar date (same-date batching prevents intra-day leakage).
    for match_date, day_df in matches_sorted.groupby("date", sort=True):
        day_str = str(match_date)
        elo_batch: list[dict[str, Any]] = []

        # ----------------- 1. READ / SNAPSHOT PHASE (date < match_date only) -----------------
        for row in day_df.itertuples(index=False):
            mid = str(row.match_id)
            season_year = int(row.season_year)
            t1_key = get_franchise_key(row.team1_franchise_id, row.team1_current_franchise_id)
            t2_key = get_franchise_key(row.team2_franchise_id, row.team2_current_franchise_id)
            winner_raw = row.winner_raw if pd.notna(row.winner_raw) else None
            winner_key: str | None = None
            if winner_raw:
                if winner_raw == row.team1_raw:
                    winner_key = t1_key
                elif winner_raw == row.team2_raw:
                    winner_key = t2_key
            venue_id = str(row.venue_id)
            outcome_type = str(row.outcome_type)

            # Elo snapshot (pre-match)
            elo_snap = elo.snapshot_match(mid, day_str, season_year, t1_key, t2_key)
            elo_batch.append({**elo_snap, "outcome_type": outcome_type, "winner_key": winner_key})

            # Venue snapshot (pre-match)
            v_snap = _snapshot_venue(venue_states[venue_id], mid, day_str, season_year, venue_id)
            venue_feat_rows.append(v_snap)

            # Team snapshots (pre-match)
            t1_snap = _snapshot_team(team_states[t1_key], t2_key, venue_id, h2h_history, h2h_totals, t1_key)
            t2_snap = _snapshot_team(team_states[t2_key], t1_key, venue_id, h2h_history, h2h_totals, t2_key)

            target_t1_win = None if outcome_type == "no_result" else (1.0 if winner_key == t1_key else (0.5 if outcome_type == "tie" else 0.0))
            target_t2_win = None if target_t1_win is None else (1.0 - target_t1_win)

            team_feat_rows.append(
                {
                    "match_id": mid,
                    "date": day_str,
                    "season_year": season_year,
                    "team_key": t1_key,
                    "opponent_key": t2_key,
                    "venue_id": venue_id,
                    "elo_pre": elo_snap["team1_elo_pre"],
                    "elo_expected": elo_snap["team1_elo_expected"],
                    **t1_snap,
                    "target_outcome_type": outcome_type,
                    "target_win": target_t1_win,
                }
            )
            team_feat_rows.append(
                {
                    "match_id": mid,
                    "date": day_str,
                    "season_year": season_year,
                    "team_key": t2_key,
                    "opponent_key": t1_key,
                    "venue_id": venue_id,
                    "elo_pre": elo_snap["team2_elo_pre"],
                    "elo_expected": 1.0 - elo_snap["team1_elo_expected"],
                    **t2_snap,
                    "target_outcome_type": outcome_type,
                    "target_win": target_t2_win,
                }
            )

            # Player snapshots (pre-match, for every player who appears in this match's deliveries)
            raw_to_key = {row.team1_raw: t1_key, row.team2_raw: t2_key}
            seen_players: dict[str, tuple[str, str]] = {}
            if mid in pbat_by_match:
                for pr in pbat_by_match[mid].itertuples(index=False):
                    seen_players[str(pr.player_id)] = (str(pr.player_name), raw_to_key.get(pr.team_raw, "UNKNOWN"))
            if mid in pbowl_by_match:
                for pr in pbowl_by_match[mid].itertuples(index=False):
                    seen_players.setdefault(str(pr.player_id), (str(pr.player_name), raw_to_key.get(pr.team_raw, "UNKNOWN")))

            for pid, (pname, pteam_key) in sorted(seen_players.items()):
                pst = player_states[pid]
                if not pst.player_name:
                    pst.player_name = pname
                player_feat_rows.append(_snapshot_player(pst, mid, day_str, season_year, pid, pteam_key))

            # Match-level combined dataset (pre-match features + differentials; targets clearly prefixed)
            def _diff(col: str) -> float | None:
                a, b = t1_snap.get(col), t2_snap.get(col)
                if a is None or b is None:
                    return None
                return float(a) - float(b)

            match_feat_rows.append(
                {
                    "match_id": mid,
                    "date": day_str,
                    "season_year": season_year,
                    "venue_id": venue_id,
                    "team1_key": t1_key,
                    "team2_key": t2_key,
                    "team1_franchise_id": row.team1_franchise_id,
                    "team2_franchise_id": row.team2_franchise_id,
                    "team1_elo_pre": elo_snap["team1_elo_pre"],
                    "team2_elo_pre": elo_snap["team2_elo_pre"],
                    "elo_diff_pre": elo_snap["elo_diff_pre"],
                    "team1_elo_expected": elo_snap["team1_elo_expected"],
                    **{f"t1_{k}": v for k, v in t1_snap.items()},
                    **{f"t2_{k}": v for k, v in t2_snap.items()},
                    "diff_win_rate_career": _diff("win_rate_career"),
                    "diff_win_rate_last5": _diff("win_rate_last5"),
                    "diff_win_rate_last10": _diff("win_rate_last10"),
                    "diff_runs_per_inn_last5": _diff("runs_per_inn_last5"),
                    "diff_bowl_econ_last5": _diff("bowl_econ_last5"),
                    "diff_bat_sr_career": _diff("bat_sr_career"),
                    "diff_bowl_econ_career": _diff("bowl_econ_career"),
                    "diff_bat_death_rpo": _diff("bat_death_rpo"),
                    "diff_bowl_death_econ": _diff("bowl_death_econ"),
                    "h2h_team1_win_rate_prior": t1_snap["h2h_win_rate_prior"],
                    "h2h_team1_win_rate_last5": t1_snap["h2h_win_rate_last5"],
                    "h2h_matches_prior": t1_snap["h2h_matches_prior"],
                    **{k: v for k, v in v_snap.items() if k not in {"match_id", "date", "season_year", "venue_id"}},
                    # Targets (strictly separated at end; NEVER enter feature matrix)
                    "target_outcome_type": outcome_type,
                    "target_winner_key": winner_key,
                    "target_team1_win": target_t1_win,
                }
            )

        # ----------------- 2. COMMIT / UPDATE PHASE (after all snapshots on date `d`) -----------------
        elo_rows.extend(elo.commit_day_batch(elo_batch))

        for row in day_df.itertuples(index=False):
            mid = str(row.match_id)
            t1_key = get_franchise_key(row.team1_franchise_id, row.team1_current_franchise_id)
            t2_key = get_franchise_key(row.team2_franchise_id, row.team2_current_franchise_id)
            raw_to_key = {row.team1_raw: t1_key, row.team2_raw: t2_key}
            venue_id = str(row.venue_id)
            outcome_type = str(row.outcome_type)
            winner_raw = row.winner_raw if pd.notna(row.winner_raw) else None
            winner_key = raw_to_key.get(winner_raw) if winner_raw else None

            # Update team outcome & H2H counters
            ts1, ts2 = team_states[t1_key], team_states[t2_key]
            ts1.matches_played += 1
            ts2.matches_played += 1

            if outcome_type != "no_result":
                ts1.decisive_matches += 1
                ts2.decisive_matches += 1
                if outcome_type == "tie" or not winner_key:
                    s1, s2 = 0.5, 0.5
                    ts1.ties += 1
                    ts2.ties += 1
                elif winner_key == t1_key:
                    s1, s2 = 1.0, 0.0
                    ts1.wins += 1
                else:
                    s1, s2 = 0.0, 1.0
                    ts2.wins += 1

                ts1.recent_results.append(s1)
                ts2.recent_results.append(s2)
                ts1.venue_stats[venue_id][0] += s1
                ts1.venue_stats[venue_id][1] += 1.0
                ts2.venue_stats[venue_id][0] += s2
                ts2.venue_stats[venue_id][1] += 1.0
                h2h_totals[(t1_key, t2_key)][0] += s1
                h2h_totals[(t1_key, t2_key)][1] += 1.0
                h2h_totals[(t2_key, t1_key)][0] += s2
                h2h_totals[(t2_key, t1_key)][1] += 1.0
                h2h_history[(t1_key, t2_key)].append(s1)
                h2h_history[(t2_key, t1_key)].append(s2)

            # Update venue & team innings stats
            vs = venue_states[venue_id]
            vs.matches += 1
            bat_first_key = None
            if mid in inn_by_match:
                for ir in inn_by_match[mid].itertuples(index=False):
                    bat_key = raw_to_key.get(ir.batting_team_raw)
                    bowl_key = raw_to_key.get(ir.bowling_team_raw)
                    if ir.innings_number == 1:
                        bat_first_key = bat_key
                        vs.inn1_runs += int(ir.runs_scored)
                        vs.inn1_count += 1
                    elif ir.innings_number == 2:
                        vs.inn2_runs += int(ir.runs_scored)
                        vs.inn2_count += 1
                    vs.total_wickets += int(ir.wickets_lost)
                    vs.total_innings += 1
                    vs.total_boundaries += int(ir.boundaries)
                    vs.total_dots += int(ir.dot_balls)
                    vs.total_legal_balls += int(ir.legal_balls)

                    if bat_key:
                        bst = team_states[bat_key]
                        bst.bat_innings += 1
                        bst.bat_runs += int(ir.runs_scored)
                        bst.bat_balls += int(ir.batter_balls)
                        bst.bat_wickets += int(ir.wickets_lost)
                        bst.bat_boundaries += int(ir.boundaries)
                        bst.recent_runs_scored.append(int(ir.runs_scored))
                        bst.venue_stats[venue_id][2] += float(ir.runs_scored)
                        bst.venue_stats[venue_id][3] += 1.0

                    if bowl_key:
                        ost = team_states[bowl_key]
                        ost.bowl_innings += 1
                        ost.bowl_runs += int(ir.runs_conceded_bowler)
                        ost.bowl_balls += int(ir.legal_balls)
                        ost.bowl_wickets += int(ir.bowler_wickets)
                        ost.bowl_dots += int(ir.dot_balls)
                        ost.bowl_boundaries += int(ir.boundaries)
                        ost.recent_wickets_taken.append(int(ir.bowler_wickets))
                        ost.recent_runs_conceded.append(int(ir.runs_conceded_bowler))
                        ost.recent_legal_balls_bowled.append(int(ir.legal_balls))

            if outcome_type == "normal" and winner_key and bat_first_key:
                vs.decisive_matches += 1
                if winner_key == bat_first_key:
                    vs.bat_first_wins += 1
                else:
                    vs.chase_wins += 1

            # Update phase stats
            if mid in phase_by_match:
                for pr in phase_by_match[mid].itertuples(index=False):
                    ph = str(pr.phase)
                    bat_key = raw_to_key.get(pr.batting_team_raw)
                    bowl_key = raw_to_key.get(pr.bowling_team_raw)
                    vs.phase_runs[ph] += int(pr.runs)
                    vs.phase_balls[ph] += int(pr.legal_balls)
                    if bat_key:
                        team_states[bat_key].bat_phase_runs[ph] += int(pr.runs)
                        team_states[bat_key].bat_phase_balls[ph] += int(pr.batter_balls)
                    if bowl_key:
                        team_states[bowl_key].bowl_phase_runs[ph] += int(pr.runs_conceded_bowler)
                        team_states[bowl_key].bowl_phase_balls[ph] += int(pr.legal_balls)

            # Update player states
            appeared_ids: set[str] = set()
            if mid in pbat_by_match:
                for pr in pbat_by_match[mid].itertuples(index=False):
                    pid = str(pr.player_id)
                    appeared_ids.add(pid)
                    pst = player_states[pid]
                    pst.bat_innings += 1
                    pst.bat_runs += int(pr.runs)
                    pst.bat_balls += int(pr.balls_faced)
                    pst.bat_dismissals += int(pr.dismissals)
                    pst.bat_boundaries += int(pr.boundaries)
                    pst.bat_pp_runs += int(pr.pp_runs)
                    pst.bat_pp_balls += int(pr.pp_balls)
                    pst.bat_mid_runs += int(pr.mid_runs)
                    pst.bat_mid_balls += int(pr.mid_balls)
                    pst.bat_death_runs += int(pr.death_runs)
                    pst.bat_death_balls += int(pr.death_balls)
                    pst.recent_bat_runs.append(int(pr.runs))
                    pst.recent_bat_balls.append(int(pr.balls_faced))

            if mid in pbowl_by_match:
                for pr in pbowl_by_match[mid].itertuples(index=False):
                    pid = str(pr.player_id)
                    appeared_ids.add(pid)
                    pst = player_states[pid]
                    pst.bowl_innings += 1
                    pst.bowl_runs += int(pr.runs_conceded)
                    pst.bowl_balls += int(pr.legal_balls)
                    pst.bowl_wickets += int(pr.wickets)
                    pst.bowl_dots += int(pr.dot_balls)
                    pst.bowl_boundaries += int(pr.boundaries_conceded)
                    pst.bowl_pp_runs += int(pr.pp_runs)
                    pst.bowl_pp_balls += int(pr.pp_balls)
                    pst.bowl_mid_runs += int(pr.mid_runs)
                    pst.bowl_mid_balls += int(pr.mid_balls)
                    pst.bowl_death_runs += int(pr.death_runs)
                    pst.bowl_death_balls += int(pr.death_balls)
                    pst.recent_bowl_wickets.append(int(pr.wickets))
                    pst.recent_bowl_runs.append(int(pr.runs_conceded))
                    pst.recent_bowl_balls.append(int(pr.legal_balls))

            for pid in appeared_ids:
                player_states[pid].matches_appeared += 1

    tables = {
        "elo_history": pd.DataFrame(elo_rows),
        "team_match_features": pd.DataFrame(team_feat_rows),
        "player_match_features": pd.DataFrame(player_feat_rows),
        "venue_features": pd.DataFrame(venue_feat_rows),
        "historical_feature_dataset": pd.DataFrame(match_feat_rows),
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        for name, df in tables.items():
            df.to_parquet(output_dir / f"{name}.parquet", engine="pyarrow", compression="snappy", index=False)

    return tables


def run_feature_engineering(repo_root: Path) -> dict[str, Any]:
    """Load canonical Phase 1 Parquet tables, build Phase 2 features, and save stats."""
    processed_dir = repo_root / "data" / "processed"
    reports_dir = repo_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    deliveries = pd.read_parquet(processed_dir / "deliveries.parquet")

    tables = build_phase2_features(matches, deliveries, output_dir=processed_dir)

    summary_tables: dict[str, Any] = {}
    for name, df in tables.items():
        pq_path = processed_dir / f"{name}.parquet"
        null_rates = {
            col: round(float(df[col].isna().mean() * 100), 2)
            for col in df.columns
            if df[col].isna().any()
        }
        summary_tables[name] = {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "parquet_bytes": int(pq_path.stat().st_size),
            "columns_with_nulls_count": len(null_rates),
            "null_pct_by_col": null_rates,
        }

    # Capture final Elo leaderboard as of end of 2026 season (informational only).
    elo_df = tables["elo_history"]
    latest_elo: dict[str, tuple[str, float]] = {}
    for r in elo_df.itertuples(index=False):
        latest_elo[str(r.team1_key)] = (str(r.date), float(r.team1_elo_post))
        latest_elo[str(r.team2_key)] = (str(r.date), float(r.team2_elo_post))
    elo_leaderboard = [
        {"team_key": k, "last_match_date": v[0], "elo_post_2026": round(v[1], 2)}
        for k, v in sorted(latest_elo.items(), key=lambda x: x[1][1], reverse=True)
    ]

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tables": summary_tables,
        "final_elo_snapshot_end_2026": elo_leaderboard,
    }
    (reports_dir / "feature_stats.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
