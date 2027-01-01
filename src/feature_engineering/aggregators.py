"""
Per-match regular-innings (non-Super-Over) batting, bowling, and phase aggregators.

All denominators strictly separate legal balls (wides & no-balls excluded) from
batter balls faced (wides excluded, no-balls included).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .constants import BOWLER_WICKET_KINDS, get_phase


def _prepare_regular_deliveries(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Filter to regular innings (exclude Super Overs) and attach derived columns."""
    reg = deliveries.loc[~deliveries["is_super_over"]].copy()
    reg["phase"] = reg["over_number"].map(get_phase)
    reg["is_batter_ball"] = ~reg["is_wide"]
    reg["is_four"] = reg["runs_batter"] == 4
    reg["is_six"] = reg["runs_batter"] == 6
    reg["is_boundary"] = reg["is_four"] | reg["is_six"]
    reg["runs_conceded_bowler"] = reg["runs_batter"] + reg["extras_wides"] + reg["extras_noballs"]
    reg["is_bowler_dot"] = reg["is_legal_ball"] & (reg["runs_conceded_bowler"] == 0)
    reg["is_legal_int"] = reg["is_legal_ball"].astype(np.int64)
    reg["is_batter_ball_int"] = reg["is_batter_ball"].astype(np.int64)
    reg["is_boundary_int"] = reg["is_boundary"].astype(np.int64)
    reg["is_four_int"] = reg["is_four"].astype(np.int64)
    reg["is_six_int"] = reg["is_six"].astype(np.int64)
    reg["is_dot_int"] = reg["is_bowler_dot"].astype(np.int64)
    reg["is_wicket_int"] = reg["wickets_count"].astype(np.int64)
    # Credit bowler wickets only for bowler-attributed dismissal kinds.
    def _count_bowler_wickets(kind: object) -> int:
        if kind is None or (isinstance(kind, float) and np.isnan(kind)):
            return 0
        parts = [p.strip().lower() for p in str(kind).split("|") if p.strip()]
        return sum(1 for p in parts if p in BOWLER_WICKET_KINDS)

    reg["bowler_wicket_int"] = reg["wicket_kind"].map(_count_bowler_wickets).astype(np.int64)
    return reg


def aggregate_match_innings_stats(deliveries: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Aggregate regular-innings deliveries into four lookup tables:
      1. team_innings: (match_id, innings_number, batting_team_raw, bowling_team_raw, ...)
      2. team_phase:   (match_id, batting_team_raw, bowling_team_raw, phase, ...)
      3. player_bat:   (match_id, batter_id, batter, batting_team_raw, ...)
      4. player_bowl:  (match_id, bowler_id, bowler, bowling_team_raw, ...)
    """
    reg = _prepare_regular_deliveries(deliveries)

    team_innings = (
        reg.groupby(["match_id", "innings_number", "batting_team_raw", "bowling_team_raw"], as_index=False)
        .agg(
            runs_scored=("runs_total", "sum"),
            runs_batter=("runs_batter", "sum"),
            runs_conceded_bowler=("runs_conceded_bowler", "sum"),
            legal_balls=("is_legal_int", "sum"),
            batter_balls=("is_batter_ball_int", "sum"),
            wickets_lost=("is_wicket_int", "sum"),
            bowler_wickets=("bowler_wicket_int", "sum"),
            fours=("is_four_int", "sum"),
            sixes=("is_six_int", "sum"),
            boundaries=("is_boundary_int", "sum"),
            dot_balls=("is_dot_int", "sum"),
        )
    )

    team_phase = (
        reg.groupby(["match_id", "batting_team_raw", "bowling_team_raw", "phase"], as_index=False)
        .agg(
            runs=("runs_total", "sum"),
            runs_conceded_bowler=("runs_conceded_bowler", "sum"),
            legal_balls=("is_legal_int", "sum"),
            batter_balls=("is_batter_ball_int", "sum"),
            wickets=("is_wicket_int", "sum"),
            bowler_wickets=("bowler_wicket_int", "sum"),
            boundaries=("is_boundary_int", "sum"),
            dot_balls=("is_dot_int", "sum"),
        )
    )

    # Track actual batter dismissals (handles rare non-striker run outs separately below).
    dismissal_rows: list[tuple[str, str]] = []
    wk_df = reg.loc[reg["is_wicket"] & reg["player_out_id"].notna(), ["match_id", "player_out_id"]]
    for mid, pid_str in wk_df.itertuples(index=False):
        for pid in str(pid_str).split("|"):
            pid = pid.strip()
            if pid and pid != "UNKNOWN":
                dismissal_rows.append((mid, pid))
    dismissal_counts = (
        pd.DataFrame(dismissal_rows, columns=["match_id", "player_id"])
        .value_counts()
        .reset_index(name="dismissals")
    )

    # Pre-compute vectorized phase masks for fast groupby sums (avoids slow per-group lambdas).
    is_pp = (reg["phase"] == "pp").astype(np.int64)
    is_mid = (reg["phase"] == "mid").astype(np.int64)
    is_death = (reg["phase"] == "death").astype(np.int64)
    reg["bat_pp_runs"] = reg["runs_batter"] * is_pp
    reg["bat_pp_balls"] = reg["is_batter_ball_int"] * is_pp
    reg["bat_mid_runs"] = reg["runs_batter"] * is_mid
    reg["bat_mid_balls"] = reg["is_batter_ball_int"] * is_mid
    reg["bat_death_runs"] = reg["runs_batter"] * is_death
    reg["bat_death_balls"] = reg["is_batter_ball_int"] * is_death
    reg["bowl_pp_runs"] = reg["runs_conceded_bowler"] * is_pp
    reg["bowl_pp_balls"] = reg["is_legal_int"] * is_pp
    reg["bowl_mid_runs"] = reg["runs_conceded_bowler"] * is_mid
    reg["bowl_mid_balls"] = reg["is_legal_int"] * is_mid
    reg["bowl_death_runs"] = reg["runs_conceded_bowler"] * is_death
    reg["bowl_death_balls"] = reg["is_legal_int"] * is_death

    player_bat = (
        reg.groupby(["match_id", "batter_id", "batting_team_raw"], as_index=False)
        .agg(
            player_name=("batter", "first"),
            runs=("runs_batter", "sum"),
            balls_faced=("is_batter_ball_int", "sum"),
            fours=("is_four_int", "sum"),
            sixes=("is_six_int", "sum"),
            boundaries=("is_boundary_int", "sum"),
            pp_runs=("bat_pp_runs", "sum"),
            pp_balls=("bat_pp_balls", "sum"),
            mid_runs=("bat_mid_runs", "sum"),
            mid_balls=("bat_mid_balls", "sum"),
            death_runs=("bat_death_runs", "sum"),
            death_balls=("bat_death_balls", "sum"),
        )
        .rename(columns={"batter_id": "player_id", "batting_team_raw": "team_raw"})
    )
    player_bat = player_bat.merge(dismissal_counts, on=["match_id", "player_id"], how="left")
    player_bat["dismissals"] = player_bat["dismissals"].fillna(0).astype(np.int64)

    player_bowl = (
        reg.groupby(["match_id", "bowler_id", "bowling_team_raw"], as_index=False)
        .agg(
            player_name=("bowler", "first"),
            runs_conceded=("runs_conceded_bowler", "sum"),
            legal_balls=("is_legal_int", "sum"),
            wickets=("bowler_wicket_int", "sum"),
            dot_balls=("is_dot_int", "sum"),
            boundaries_conceded=("is_boundary_int", "sum"),
            pp_runs=("bowl_pp_runs", "sum"),
            pp_balls=("bowl_pp_balls", "sum"),
            mid_runs=("bowl_mid_runs", "sum"),
            mid_balls=("bowl_mid_balls", "sum"),
            death_runs=("bowl_death_runs", "sum"),
            death_balls=("bowl_death_balls", "sum"),
        )
        .rename(columns={"bowler_id": "player_id", "bowling_team_raw": "team_raw"})
    )

    return team_innings, team_phase, player_bat, player_bowl
