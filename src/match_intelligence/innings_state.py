"""Innings-level mutable state for ball-by-ball IPL match reconstruction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class BatterLine:
    player_id: str
    name: str
    runs: int = 0
    balls_faced: int = 0  # Legal balls + no-balls (wides do not count)
    fours: int = 0
    sixes: int = 0
    dots: int = 0
    is_out: bool = False
    dismissal_kind: str | None = None
    bowler_dismissal: str | None = None

    @property
    def strike_rate(self) -> float:
        return round((self.runs / self.balls_faced) * 100.0, 2) if self.balls_faced > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "runs": self.runs,
            "balls": self.balls_faced,
            "fours": self.fours,
            "sixes": self.sixes,
            "dots": self.dots,
            "strike_rate": self.strike_rate,
            "is_out": self.is_out,
            "dismissal_kind": self.dismissal_kind,
            "bowler_dismissal": self.bowler_dismissal,
        }


@dataclass
class BowlerLine:
    player_id: str
    name: str
    legal_balls: int = 0
    runs_conceded: int = 0  # Batter runs + wides + no-balls (excludes byes/legbyes/penalty)
    wickets: int = 0  # Excludes run out / retired hurt / obstructing / retired out
    wides: int = 0
    noballs: int = 0
    dots: int = 0
    fours_conceded: int = 0
    sixes_conceded: int = 0

    @property
    def overs(self) -> str:
        return f"{self.legal_balls // 6}.{self.legal_balls % 6}"

    @property
    def economy(self) -> float:
        return round((self.runs_conceded * 6.0) / self.legal_balls, 2) if self.legal_balls > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "legal_balls": self.legal_balls,
            "overs": self.overs,
            "runs_conceded": self.runs_conceded,
            "wickets": self.wickets,
            "economy": self.economy,
            "wides": self.wides,
            "noballs": self.noballs,
            "dots": self.dots,
            "fours_conceded": self.fours_conceded,
            "sixes_conceded": self.sixes_conceded,
        }


@dataclass
class PartnershipRecord:
    wicket_number: int  # 1 = opening stand, 2 = 2nd wicket stand, etc.
    batter1_id: str
    batter1_name: str
    batter2_id: str
    batter2_name: str
    runs: int = 0
    balls: int = 0  # Legal deliveries in partnership
    batter1_runs: int = 0
    batter2_runs: int = 0
    extras: int = 0
    fours: int = 0
    sixes: int = 0
    active: bool = True

    @property
    def run_rate(self) -> float:
        return round((self.runs * 6.0) / self.balls, 2) if self.balls > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "wicket_number": self.wicket_number,
            "batter1_id": self.batter1_id,
            "batter1_name": self.batter1_name,
            "batter2_id": self.batter2_id,
            "batter2_name": self.batter2_name,
            "runs": self.runs,
            "balls": self.balls,
            "run_rate": self.run_rate,
            "batter1_runs": self.batter1_runs,
            "batter2_runs": self.batter2_runs,
            "extras": self.extras,
            "fours": self.fours,
            "sixes": self.sixes,
            "active": self.active,
        }


@dataclass
class InningsState:
    innings_number: int
    batting_team: str
    bowling_team: str
    is_super_over: bool = False
    overs_limit: int = 20
    balls_per_over: int = 6
    target: int | None = None

    runs: int = 0
    wickets: int = 0
    legal_balls: int = 0
    deliveries_processed: int = 0

    extras_total: int = 0
    extras_wides: int = 0
    extras_noballs: int = 0
    extras_byes: int = 0
    extras_legbyes: int = 0
    extras_penalty: int = 0

    fours: int = 0
    sixes: int = 0
    dots: int = 0

    # Phase splits: powerplay (0-5), middle (6-14), death (15-19)
    phase_runs: dict[str, int] = field(default_factory=lambda: {"powerplay": 0, "middle": 0, "death": 0})
    phase_balls: dict[str, int] = field(default_factory=lambda: {"powerplay": 0, "middle": 0, "death": 0})
    phase_wickets: dict[str, int] = field(default_factory=lambda: {"powerplay": 0, "middle": 0, "death": 0})

    batters: dict[str, BatterLine] = field(default_factory=dict)
    bowlers: dict[str, BowlerLine] = field(default_factory=dict)
    partnerships: list[PartnershipRecord] = field(default_factory=list)
    current_batter_pair: tuple[str, str] | None = None
    last_striker_id: str | None = None
    last_non_striker_id: str | None = None
    last_bowler_id: str | None = None
    recent_events: list[dict[str, Any]] = field(default_factory=list)
    fall_of_wickets: list[dict[str, Any]] = field(default_factory=list)
    is_complete: bool = False

    @property
    def max_legal_balls(self) -> int:
        return (self.balls_per_over if self.is_super_over else self.overs_limit * self.balls_per_over)

    @property
    def balls_remaining(self) -> int:
        return max(0, self.max_legal_balls - self.legal_balls)

    @property
    def wickets_remaining(self) -> int:
        max_w = 2 if self.is_super_over else 10
        return max(0, max_w - self.wickets)

    @property
    def current_run_rate(self) -> float:
        return round((self.runs * 6.0) / self.legal_balls, 2) if self.legal_balls > 0 else 0.0

    @property
    def required_runs(self) -> int | None:
        if self.target is None:
            return None
        return max(0, self.target - self.runs)

    @property
    def required_run_rate(self) -> float | None:
        if self.target is None:
            return None
        rem_runs = self.target - self.runs
        if rem_runs <= 0:
            return 0.0
        if self.balls_remaining <= 0:
            return None
        return round((rem_runs * 6.0) / self.balls_remaining, 2)

    @property
    def overs_str(self) -> str:
        return f"{self.legal_balls // self.balls_per_over}.{self.legal_balls % self.balls_per_over}"

    @property
    def current_partnership(self) -> PartnershipRecord | None:
        return self.partnerships[-1] if self.partnerships else None

    def snapshot(self) -> dict[str, Any]:
        return {
            "innings_number": self.innings_number,
            "batting_team": self.batting_team,
            "bowling_team": self.bowling_team,
            "is_super_over": self.is_super_over,
            "runs": self.runs,
            "wickets": self.wickets,
            "wickets_remaining": self.wickets_remaining,
            "legal_balls": self.legal_balls,
            "balls_remaining": self.balls_remaining,
            "overs": self.overs_str,
            "overs_limit": 1 if self.is_super_over else self.overs_limit,
            "target": self.target,
            "required_runs": self.required_runs,
            "current_run_rate": self.current_run_rate,
            "required_run_rate": self.required_run_rate,
            "extras": {
                "total": self.extras_total,
                "wides": self.extras_wides,
                "noballs": self.extras_noballs,
                "byes": self.extras_byes,
                "legbyes": self.extras_legbyes,
                "penalty": self.extras_penalty,
            },
            "boundaries": {"fours": self.fours, "sixes": self.sixes, "dots": self.dots},
            "phases": {
                p: {
                    "runs": self.phase_runs[p],
                    "balls": self.phase_balls[p],
                    "wickets": self.phase_wickets[p],
                    "run_rate": round((self.phase_runs[p] * 6.0) / self.phase_balls[p], 2)
                    if self.phase_balls[p] > 0
                    else 0.0,
                }
                for p in ("powerplay", "middle", "death")
            },
            "current_partnership": self.current_partnership.to_dict() if self.current_partnership else None,
            "partnerships": [p.to_dict() for p in self.partnerships],
            "batters": [b.to_dict() for b in self.batters.values()],
            "bowlers": [b.to_dict() for b in self.bowlers.values()],
            "fall_of_wickets": list(self.fall_of_wickets),
            "is_complete": self.is_complete,
        }
