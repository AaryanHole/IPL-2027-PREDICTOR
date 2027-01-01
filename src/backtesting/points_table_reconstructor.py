"""
Historical IPL league-stage points-table reconstruction (2008-2026).

Applies season-specific rules:
  - Normal win = 2 pts, loss = 0 pts.
  - Tied league match decided by Super Over / eliminator = 2 pts to eliminator winner.
  - No-result = 1 pt each.
  - Tiebreaking order: (points, wins, nrr, wickets_per_fair_ball).
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from .nrr_reconstruction import reconstruct_season_nrr
from .season_config import _resolve_match_team_keys, _resolve_winner_key


def reconstruct_season_points_table(
    season_year: int,
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
) -> dict[str, Any]:
    """Reconstruct league-stage standings and validate top-4 vs actual playoff qualifiers."""
    s_df = _resolve_match_team_keys(matches_df.loc[matches_df["season_year"] == season_year])
    league_df = s_df.loc[s_df["stage"].isna()].sort_values(["date", "match_id"])
    playoff_df = s_df.loc[s_df["stage"].notna()]

    teams = sorted(set(league_df["t1_key"]).union(set(league_df["t2_key"])))
    table: dict[str, dict[str, Any]] = {
        t: {"team": t, "played": 0, "wins": 0, "losses": 0, "no_results": 0, "ties_won": 0, "ties_lost": 0, "points": 0}
        for t in teams
    }

    for r in league_df.itertuples(index=False):
        t1, t2 = str(r.t1_key), str(r.t2_key)
        table[t1]["played"] += 1
        table[t2]["played"] += 1

        if r.outcome_type == "no_result":
            table[t1]["no_results"] += 1
            table[t2]["no_results"] += 1
            table[t1]["points"] += 1
            table[t2]["points"] += 1
        else:
            winner = _resolve_winner_key(r)
            if winner == t1:
                table[t1]["wins"] += 1
                table[t1]["points"] += 2
                table[t2]["losses"] += 1
                if r.outcome_type == "tie":
                    table[t1]["ties_won"] += 1
                    table[t2]["ties_lost"] += 1
            elif winner == t2:
                table[t2]["wins"] += 1
                table[t2]["points"] += 2
                table[t1]["losses"] += 1
                if r.outcome_type == "tie":
                    table[t2]["ties_won"] += 1
                    table[t1]["ties_lost"] += 1
            else:
                # Fallback if ever unresolved tie
                table[t1]["points"] += 1
                table[t2]["points"] += 1

    nrr_info = reconstruct_season_nrr(season_year, matches_df, deliveries_df)
    rows: list[dict[str, Any]] = []
    for t, row in table.items():
        ni = nrr_info["teams"].get(t, {})
        rows.append(
            {
                **row,
                "nrr": ni.get("nrr", 0.0),
                "wickets_per_fair_ball": ni.get("wickets_per_fair_ball", 0.0),
                "dls_matches_involved": ni.get("dls_matches_involved", 0),
            }
        )

    rows.sort(
        key=lambda x: (x["points"], x["wins"], x["nrr"], x["wickets_per_fair_ball"], x["team"]),
        reverse=True,
    )
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank

    recon_top4 = {r["team"] for r in rows[:4]}
    actual_top4 = set(playoff_df["t1_key"]).union(set(playoff_df["t2_key"]))
    overlap = len(recon_top4 & actual_top4)

    return {
        "season_year": season_year,
        "standings": rows,
        "reconstructed_top4": sorted(recon_top4),
        "actual_playoff_teams": sorted(actual_top4),
        "top4_overlap_count": overlap,
        "exact_top4_match": overlap == 4,
        "dls_matches_flagged": nrr_info["dls_matches_flagged"],
        "no_result_matches_excluded": nrr_info["no_result_matches_excluded"],
    }
