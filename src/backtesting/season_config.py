"""
Historically accurate IPL season configuration builder (2008-2026).

Uses actual historical league-stage fixtures from data/processed/matches.parquet
(never the 2027 illustrative schedule) and preserves defunct/temporary franchises
distinctly while maintaining continuity for renamed active franchises.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.feature_engineering.constants import get_franchise_key
from src.simulation.tournament_config import Fixture, TournamentConfig


@dataclass(frozen=True)
class HistoricalSeasonGroundTruth:
    season_year: int
    playoff_format: str  # "semi_final_final" (2008-2010) or "ipl_page_playoff" (2011-2026)
    first_match_date: str
    teams: tuple[str, ...]
    league_match_count: int
    playoff_match_count: int
    actual_playoff_teams: tuple[str, ...]
    actual_champion: str
    actual_runner_up: str


def _resolve_match_team_keys(matches_df: pd.DataFrame) -> pd.DataFrame:
    df = matches_df.copy()
    df["t1_key"] = [
        get_franchise_key(f, c) for f, c in zip(df["team1_franchise_id"], df["team1_current_franchise_id"])
    ]
    df["t2_key"] = [
        get_franchise_key(f, c) for f, c in zip(df["team2_franchise_id"], df["team2_current_franchise_id"])
    ]
    return df


def _resolve_winner_key(row: Any) -> str | None:
    if pd.notna(row.winner_raw):
        if row.winner_raw == row.team1_raw:
            return str(row.t1_key)
        if row.winner_raw == row.team2_raw:
            return str(row.t2_key)
    if pd.notna(row.eliminator_raw):
        if row.eliminator_raw == row.team1_raw:
            return str(row.t1_key)
        if row.eliminator_raw == row.team2_raw:
            return str(row.t2_key)
    return None


def build_historical_season_config(
    season_year: int,
    matches_df: pd.DataFrame,
    no_result_prob: float = 0.0072,
) -> tuple[TournamentConfig, HistoricalSeasonGroundTruth]:
    """Build exact historical TournamentConfig + verified ground truth for season_year."""
    mdf = _resolve_match_team_keys(matches_df.loc[matches_df["season_year"] == season_year].sort_values(["date", "match_id"]))
    if mdf.empty:
        raise ValueError(f"No matches found for season {season_year}")

    league_df = mdf.loc[mdf["stage"].isna()].reset_index(drop=True)
    playoff_df = mdf.loc[mdf["stage"].notna()].reset_index(drop=True)

    teams = tuple(sorted(set(mdf["t1_key"]).union(set(mdf["t2_key"]))))
    fixtures = tuple(
        Fixture(match_number=i + 1, team1=str(r.t1_key), team2=str(r.t2_key))
        for i, r in enumerate(league_df.itertuples(index=False))
    )

    playoff_format = "semi_final_final" if season_year <= 2010 else "ipl_page_playoff"
    actual_po_teams = tuple(sorted(set(playoff_df["t1_key"]).union(set(playoff_df["t2_key"]))))

    final_rows = playoff_df.loc[playoff_df["stage"] == "Final"]
    if final_rows.empty:
        raise ValueError(f"No Final match found for season {season_year}")
    fin = final_rows.iloc[-1]
    champ = _resolve_winner_key(fin)
    if champ is None:
        raise ValueError(f"Could not determine champion for season {season_year}")
    runner_up = str(fin.t2_key) if champ == str(fin.t1_key) else str(fin.t1_key)

    cfg = TournamentConfig(
        name=f"IPL {season_year} Historical League Config",
        season_year=season_year,
        teams=teams,
        fixtures=fixtures,
        points_win=2,
        points_tie=1,
        points_no_result=1,
        points_loss=0,
        playoff_teams=4,
        resolve_ties_by_super_over=True,
        no_result_prob=no_result_prob,
        is_illustrative=False,
        metadata={
            "schedule_status": "actual_historical_fixtures",
            "playoff_format": playoff_format,
            "first_match_date": str(mdf["date"].min()),
        },
    )
    cfg.validate()

    truth = HistoricalSeasonGroundTruth(
        season_year=season_year,
        playoff_format=playoff_format,
        first_match_date=str(mdf["date"].min()),
        teams=teams,
        league_match_count=int(len(league_df)),
        playoff_match_count=int(len(playoff_df)),
        actual_playoff_teams=actual_po_teams,
        actual_champion=champ,
        actual_runner_up=runner_up,
    )
    return cfg, truth
