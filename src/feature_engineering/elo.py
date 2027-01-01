"""
Chronological Elo rating engine with explicit parameters and same-date batching.

Rating formulas:
  - Expected score:   E_A = 1 / (1 + 10 ** ((R_B - R_A) / scale))
  - Post-match update: R_A' = R_A + K * (S_A - E_A)
    where S_A = 1.0 (win), 0.5 (tie), 0.0 (loss).
  - No-result matches do NOT update Elo ratings.
  - Between-season regression (applied once on a team's first match of a new season):
      R_reg = R + alpha * (initial_rating - R)

Same-date safety:
  All matches sharing a date read pre-match ratings BEFORE any outcome on that
  date is committed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .constants import ELO_INITIAL_RATING, ELO_K_FACTOR, ELO_SCALE, ELO_SEASON_REGRESSION


@dataclass
class _TeamEloState:
    rating: float
    last_season: int | None = None


class EloTracker:
    def __init__(
        self,
        initial_rating: float = ELO_INITIAL_RATING,
        k_factor: float = ELO_K_FACTOR,
        scale: float = ELO_SCALE,
        season_regression: float = ELO_SEASON_REGRESSION,
    ) -> None:
        self.initial_rating = float(initial_rating)
        self.k_factor = float(k_factor)
        self.scale = float(scale)
        self.season_regression = float(season_regression)
        self._state: dict[str, _TeamEloState] = {}

    def _effective_pre_rating(self, team_key: str, season_year: int) -> float:
        """Return team's pre-match Elo, applying between-season regression if new season."""
        st = self._state.get(team_key)
        if st is None:
            return self.initial_rating
        rating = st.rating
        if st.last_season is not None and season_year > st.last_season and self.season_regression > 0:
            rating = rating + self.season_regression * (self.initial_rating - rating)
        return rating

    def expected_score(self, rating_a: float, rating_b: float) -> float:
        """Return logistic expected win probability for team A vs team B."""
        return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / self.scale))

    def snapshot_match(
        self,
        match_id: str,
        date: str,
        season_year: int,
        team1_key: str,
        team2_key: str,
    ) -> dict[str, Any]:
        """Read pre-match Elo ratings for a match without mutating state."""
        r1 = self._effective_pre_rating(team1_key, season_year)
        r2 = self._effective_pre_rating(team2_key, season_year)
        e1 = self.expected_score(r1, r2)
        return {
            "match_id": match_id,
            "date": date,
            "season_year": season_year,
            "team1_key": team1_key,
            "team2_key": team2_key,
            "team1_elo_pre": r1,
            "team2_elo_pre": r2,
            "elo_diff_pre": r1 - r2,
            "team1_elo_expected": e1,
        }

    def commit_day_batch(self, day_updates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Commit Elo updates for all matches occurring on the same date.

        Expects each item to contain snapshot fields plus 'outcome_type' and
        'winner_key' (None for tie/no_result). Accumulates deltas from pre-day
        ratings so same-date matches never affect each other's pre-match Elo.
        """
        deltas: dict[str, float] = {}
        seasons_seen: dict[str, int] = {}
        base_ratings: dict[str, float] = {}
        history_rows: list[dict[str, Any]] = []

        for item in day_updates:
            t1 = item["team1_key"]
            t2 = item["team2_key"]
            season = int(item["season_year"])
            r1 = float(item["team1_elo_pre"])
            r2 = float(item["team2_elo_pre"])
            e1 = float(item["team1_elo_expected"])
            e2 = 1.0 - e1

            base_ratings.setdefault(t1, r1)
            base_ratings.setdefault(t2, r2)
            seasons_seen[t1] = season
            seasons_seen[t2] = season

            outcome_type = item["outcome_type"]
            winner_key = item.get("winner_key")

            if outcome_type == "no_result":
                d1 = 0.0
                d2 = 0.0
                elo_updated = False
            else:
                if outcome_type == "tie" or not winner_key:
                    s1, s2 = 0.5, 0.5
                elif winner_key == t1:
                    s1, s2 = 1.0, 0.0
                else:
                    s1, s2 = 0.0, 1.0
                d1 = self.k_factor * (s1 - e1)
                d2 = self.k_factor * (s2 - e2)
                elo_updated = True

            deltas[t1] = deltas.get(t1, 0.0) + d1
            deltas[t2] = deltas.get(t2, 0.0) + d2

            history_rows.append(
                {
                    "match_id": item["match_id"],
                    "date": item["date"],
                    "season_year": season,
                    "team1_key": t1,
                    "team2_key": t2,
                    "team1_elo_pre": r1,
                    "team2_elo_pre": r2,
                    "elo_diff_pre": r1 - r2,
                    "team1_elo_expected": e1,
                    "team1_elo_post": r1 + d1,
                    "team2_elo_post": r2 + d2,
                    "elo_delta_team1": d1,
                    "elo_updated": elo_updated,
                }
            )

        for team_key, base_r in base_ratings.items():
            self._state[team_key] = _TeamEloState(
                rating=base_r + deltas.get(team_key, 0.0),
                last_season=seasons_seen[team_key],
            )

        return history_rows
