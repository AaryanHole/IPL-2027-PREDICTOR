"""Complete match-level state container supporting regular and Super Over innings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.match_intelligence.innings_state import InningsState


@dataclass
class MatchState:
    match_id: str
    season_year: int
    date: str
    team1: str
    team2: str
    venue: str = "Unknown"
    venue_id: str | None = None
    overs_limit: int = 20
    balls_per_over: int = 6
    toss_winner: str | None = None
    toss_decision: str | None = None
    result_method: str | None = None  # e.g. 'D/L' if DLS-affected
    outcome_type: str = "in_progress"
    actual_winner: str | None = None

    innings: dict[int, InningsState] = field(default_factory=dict)
    current_innings_number: int = 1
    seen_delivery_keys: set[tuple[int, int, int]] = field(default_factory=set)
    duplicate_deliveries_skipped: int = 0
    is_complete: bool = False

    def get_or_create_innings(
        self,
        innings_number: int,
        batting_team: str,
        bowling_team: str,
        is_super_over: bool = False,
        target: int | None = None,
    ) -> InningsState:
        if innings_number not in self.innings:
            computed_target = target
            if computed_target is None and innings_number == 2 and 1 in self.innings and not is_super_over:
                computed_target = self.innings[1].runs + 1
            elif computed_target is None and is_super_over and innings_number % 2 == 0 and (innings_number - 1) in self.innings:
                computed_target = self.innings[innings_number - 1].runs + 1
            self.innings[innings_number] = InningsState(
                innings_number=innings_number,
                batting_team=batting_team,
                bowling_team=bowling_team,
                is_super_over=is_super_over,
                overs_limit=self.overs_limit,
                balls_per_over=self.balls_per_over,
                target=computed_target,
            )
            if innings_number > 1 and (innings_number - 1) in self.innings:
                self.innings[innings_number - 1].is_complete = True
        self.current_innings_number = innings_number
        return self.innings[innings_number]

    @property
    def current_innings(self) -> InningsState | None:
        return self.innings.get(self.current_innings_number)

    @property
    def has_super_over(self) -> bool:
        return any(inn.is_super_over for inn in self.innings.values())

    def snapshot(self) -> dict[str, Any]:
        cur = self.current_innings
        return {
            "match_id": self.match_id,
            "season_year": self.season_year,
            "date": self.date,
            "team1": self.team1,
            "team2": self.team2,
            "venue": self.venue,
            "venue_id": self.venue_id,
            "toss_winner": self.toss_winner,
            "toss_decision": self.toss_decision,
            "result_method": self.result_method,
            "outcome_type": self.outcome_type,
            "has_super_over": self.has_super_over,
            "duplicate_deliveries_skipped": self.duplicate_deliveries_skipped,
            "current_innings_number": self.current_innings_number,
            "is_complete": self.is_complete,
            "innings": {str(k): v.snapshot() for k, v in sorted(self.innings.items())},
            "summary": {
                f"inn{k}": f"{v.batting_team} {v.runs}/{v.wickets} ({v.overs_str})"
                for k, v in sorted(self.innings.items())
            },
            "current_score": f"{cur.batting_team} {cur.runs}/{cur.wickets} ({cur.overs_str})" if cur else "Not started",
        }
