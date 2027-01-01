"""
Configurable IPL tournament structure and fixture schedule definitions.

Important: The complete official IPL 2027 league schedule is NOT yet confirmed.
`build_illustrative_ipl_2027_config` constructs a clearly labelled, balanced
illustrative 10-team, 70-match schedule (14 matches per team) strictly for
simulation engine verification and baseline estimation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ACTIVE_10_TEAMS: tuple[str, ...] = (
    "CSK",
    "DC",
    "GT",
    "KKR",
    "LSG",
    "MI",
    "PBKS",
    "RCB",
    "RR",
    "SRH",
)


@dataclass(frozen=True)
class Fixture:
    match_number: int
    team1: str
    team2: str


@dataclass(frozen=True)
class TournamentConfig:
    name: str
    season_year: int
    teams: tuple[str, ...]
    fixtures: tuple[Fixture, ...]
    points_win: int = 2
    points_tie: int = 1
    points_no_result: int = 1
    points_loss: int = 0
    playoff_teams: int = 4
    resolve_ties_by_super_over: bool = True
    no_result_prob: float = 0.0072  # Historical 9 / 1243 matches (~0.72%)
    is_illustrative: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        """Validate tournament integrity and raise ValueError on invalid config."""
        if len(self.teams) < self.playoff_teams:
            raise ValueError(f"Team count ({len(self.teams)}) must be >= playoff_teams ({self.playoff_teams})")
        if len(set(self.teams)) != len(self.teams):
            raise ValueError("Duplicate team IDs in tournament configuration")
        if self.playoff_teams != 4:
            raise ValueError("Standard IPL playoff bracket requires playoff_teams == 4")
        if not self.fixtures:
            raise ValueError("Tournament schedule must contain at least one fixture")
        if not (0.0 <= self.no_result_prob < 1.0):
            raise ValueError("no_result_prob must be in [0.0, 1.0)")
        if self.points_win < self.points_tie or self.points_tie < self.points_loss:
            raise ValueError("Points must satisfy points_win >= points_tie >= points_loss")

        team_set = set(self.teams)
        for fx in self.fixtures:
            if fx.team1 == fx.team2:
                raise ValueError(f"Invalid self-match fixture #{fx.match_number}: {fx.team1} vs {fx.team2}")
            if fx.team1 not in team_set or fx.team2 not in team_set:
                raise ValueError(f"Unknown team in fixture #{fx.match_number}: {fx.team1} vs {fx.team2}")

    def matches_per_team(self) -> dict[str, int]:
        counts = {t: 0 for t in self.teams}
        for fx in self.fixtures:
            counts[fx.team1] += 1
            counts[fx.team2] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "season_year": self.season_year,
            "teams": list(self.teams),
            "fixtures": [
                {"match_number": fx.match_number, "team1": fx.team1, "team2": fx.team2}
                for fx in self.fixtures
            ],
            "points_win": self.points_win,
            "points_tie": self.points_tie,
            "points_no_result": self.points_no_result,
            "points_loss": self.points_loss,
            "playoff_teams": self.playoff_teams,
            "resolve_ties_by_super_over": self.resolve_ties_by_super_over,
            "no_result_prob": self.no_result_prob,
            "is_illustrative": self.is_illustrative,
            "metadata": self.metadata,
        }

    @classmethod
    def from_json(cls, path: Path) -> TournamentConfig:
        data = json.loads(path.read_text(encoding="utf-8"))
        cfg = cls(
            name=data["name"],
            season_year=int(data["season_year"]),
            teams=tuple(data["teams"]),
            fixtures=tuple(Fixture(int(f["match_number"]), f["team1"], f["team2"]) for f in data["fixtures"]),
            points_win=int(data.get("points_win", 2)),
            points_tie=int(data.get("points_tie", 1)),
            points_no_result=int(data.get("points_no_result", 1)),
            points_loss=int(data.get("points_loss", 0)),
            playoff_teams=int(data.get("playoff_teams", 4)),
            resolve_ties_by_super_over=bool(data.get("resolve_ties_by_super_over", True)),
            no_result_prob=float(data.get("no_result_prob", 0.0072)),
            is_illustrative=bool(data.get("is_illustrative", True)),
            metadata=dict(data.get("metadata", {})),
        )
        cfg.validate()
        return cfg


def build_illustrative_ipl_2027_config(
    teams: tuple[str, ...] = ACTIVE_10_TEAMS,
    no_result_prob: float = 0.0072,
) -> TournamentConfig:
    """
    Build a clearly labelled illustrative 10-team, 70-match IPL-style schedule.

    Structure mirrors the recent IPL 2-group format:
      - Every team plays all 9 other teams once (45 matches)
      - Plus 5 additional intra-group/cross-group matches -> exact 14 matches/team (70 total).
    NOT the official IPL 2027 schedule.
    """
    if len(teams) != 10:
        raise ValueError("Illustrative IPL 2027 format expects exactly 10 teams.")

    team_list = list(teams)
    fixtures: list[Fixture] = []
    match_no = 1

    # Single round-robin: 10 choose 2 = 45 matches (each team plays 9).
    for i in range(10):
        for j in range(i + 1, 10):
            fixtures.append(Fixture(match_no, team_list[i], team_list[j]))
            match_no += 1

    # 2-group extra fixtures (each team plays 5 more -> 14 each, 70 total).
    # Circle/partner matching adds 25 unique return-leg pairs cleanly:
    for i in range(5):
        for j in range(i + 1, 5):
            # Intra-group A (10 matches; 4 extra per group-A team)
            fixtures.append(Fixture(match_no, team_list[j], team_list[i]))
            match_no += 1
            # Intra-group B (10 matches; 4 extra per group-B team)
            fixtures.append(Fixture(match_no, team_list[5 + j], team_list[5 + i]))
            match_no += 1
    for i in range(5):
        # Cross-group paired rivalry (5 matches; +1 extra per team -> total 14 each!)
        fixtures.append(Fixture(match_no, team_list[5 + i], team_list[i]))
        match_no += 1

    cfg = TournamentConfig(
        name="IPL 2027 Illustrative Simulation Config (NOT Official Schedule)",
        season_year=2027,
        teams=teams,
        fixtures=tuple(fixtures),
        points_win=2,
        points_tie=1,
        points_no_result=1,
        points_loss=0,
        playoff_teams=4,
        resolve_ties_by_super_over=True,
        no_result_prob=no_result_prob,
        is_illustrative=True,
        metadata={
            "schedule_status": "illustrative_balanced_70_match_proxy",
            "group_a": team_list[:5],
            "group_b": team_list[5:],
            "note": "Replace with official IPL 2027 schedule JSON via TournamentConfig.from_json() when announced.",
        },
    )
    cfg.validate()
    return cfg
