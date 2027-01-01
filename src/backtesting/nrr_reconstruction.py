"""
Canonical Net Run Rate (NRR) reconstruction from regular-innings deliveries.

Implements official IPL playing-condition rules:
  - Excludes Super Over innings (is_super_over == False).
  - Excludes no-result matches from NRR totals.
  - All-out full-quota adjustment: when a team loses >= 10 wickets in a regular
    innings, overs faced is set to the full scheduled quota (20.0 overs, unless
    DLS-flagged).
  - Explicitly flags DLS-adjusted matches (cannot reconstruct exact revised
    par target overs solely from raw Cricsheet JSON).
  - Also calculates wickets per fair ball bowled for secondary tiebreak checks.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.feature_engineering.constants import get_franchise_key


def reconstruct_season_nrr(
    season_year: int,
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
) -> dict[str, Any]:
    """Reconstruct league-stage NRR and wickets/fair-ball for a single season."""
    s_matches = matches_df.loc[
        (matches_df["season_year"] == season_year) & (matches_df["stage"].isna())
    ].copy()

    if s_matches.empty:
        return {"teams": {}, "dls_matches_flagged": 0, "no_result_matches_excluded": 0}

    s_matches["t1_key"] = [
        get_franchise_key(f, c) for f, c in zip(s_matches["team1_franchise_id"], s_matches["team1_current_franchise_id"])
    ]
    s_matches["t2_key"] = [
        get_franchise_key(f, c) for f, c in zip(s_matches["team2_franchise_id"], s_matches["team2_current_franchise_id"])
    ]

    dls_ids = set(s_matches.loc[s_matches["result_method"].notna(), "match_id"].astype(str))
    nr_ids = set(s_matches.loc[s_matches["outcome_type"] == "no_result", "match_id"].astype(str))
    eligible_ids = set(s_matches["match_id"].astype(str)) - nr_ids

    raw_to_key: dict[tuple[str, str], str] = {}
    scheduled_overs: dict[str, float] = {}
    for r in s_matches.itertuples(index=False):
        mid = str(r.match_id)
        raw_to_key[(mid, str(r.team1_raw))] = str(r.t1_key)
        raw_to_key[(mid, str(r.team2_raw))] = str(r.t2_key)
        scheduled_overs[mid] = float(r.overs) if pd.notna(r.overs) else 20.0

    # Aggregate regular-innings deliveries only (strictly exclude Super Overs).
    reg = deliveries_df.loc[
        deliveries_df["match_id"].astype(str).isin(eligible_ids) & (~deliveries_df["is_super_over"])
    ].copy()

    inn = (
        reg.groupby(["match_id", "innings_number", "batting_team_raw", "bowling_team_raw"], as_index=False)
        .agg(
            runs=("runs_total", "sum"),
            legal_balls=("is_legal_ball", "sum"),
            wickets=("wickets_count", "sum"),
        )
    )

    stats: dict[str, dict[str, float]] = {}
    teams_all = sorted(set(s_matches["t1_key"]).union(set(s_matches["t2_key"])))
    for t in teams_all:
        stats[t] = {
            "runs_for": 0.0,
            "overs_for": 0.0,
            "runs_against": 0.0,
            "overs_against": 0.0,
            "wickets_taken": 0.0,
            "fair_balls_bowled": 0.0,
            "dls_matches": 0.0,
        }

    for r in inn.itertuples(index=False):
        mid = str(r.match_id)
        bat_key = raw_to_key.get((mid, str(r.batting_team_raw)))
        bowl_key = raw_to_key.get((mid, str(r.bowling_team_raw)))
        if bat_key is None or bowl_key is None:
            continue

        quota = scheduled_overs.get(mid, 20.0)
        legal_balls = float(r.legal_balls)
        wickets = float(r.wickets)
        runs = float(r.runs)

        # Official full-quota adjustment when bowled out (unless DLS-adjusted).
        if wickets >= 10.0 and mid not in dls_ids:
            overs_effective = quota
        else:
            overs_effective = legal_balls / 6.0

        stats[bat_key]["runs_for"] += runs
        stats[bat_key]["overs_for"] += overs_effective
        stats[bowl_key]["runs_against"] += runs
        stats[bowl_key]["overs_against"] += overs_effective
        stats[bowl_key]["wickets_taken"] += wickets
        stats[bowl_key]["fair_balls_bowled"] += legal_balls

    for mid in dls_ids & eligible_ids:
        row = s_matches.loc[s_matches["match_id"].astype(str) == mid].iloc[0]
        stats[str(row["t1_key"])]["dls_matches"] += 1.0
        stats[str(row["t2_key"])]["dls_matches"] += 1.0

    results: dict[str, dict[str, Any]] = {}
    for t, st in stats.items():
        for_rate = (st["runs_for"] / st["overs_for"]) if st["overs_for"] > 0 else 0.0
        ag_rate = (st["runs_against"] / st["overs_against"]) if st["overs_against"] > 0 else 0.0
        wpfb = (st["wickets_taken"] / st["fair_balls_bowled"]) if st["fair_balls_bowled"] > 0 else 0.0
        results[t] = {
            "runs_for": round(st["runs_for"], 1),
            "overs_for": round(st["overs_for"], 3),
            "runs_against": round(st["runs_against"], 1),
            "overs_against": round(st["overs_against"], 3),
            "nrr": round(for_rate - ag_rate, 4),
            "wickets_per_fair_ball": round(wpfb, 5),
            "dls_matches_involved": int(st["dls_matches"]),
        }

    return {
        "teams": results,
        "dls_matches_flagged": int(len(dls_ids & eligible_ids)),
        "no_result_matches_excluded": int(len(nr_ids)),
    }
