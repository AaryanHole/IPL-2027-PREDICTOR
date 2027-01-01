"""Structured state input for tactical decision evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class DecisionState:
    team1: str
    team2: str
    batting_team: str
    innings_number: int = 2
    runs: int = 110
    wickets_remaining: int = 6
    balls_remaining: int = 42
    target: int | None = 175
    overs_limit: int = 20

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
