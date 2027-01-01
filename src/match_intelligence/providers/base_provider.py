"""Common provider interface, capability declarations & normalized schemas."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ProviderCapabilities:
    """Explicitly declares what a free-tier provider actually supports."""

    upcoming_matches: bool = True
    live_status: bool = True
    scorecard: bool = True
    innings_info: bool = True
    batting_bowling_stats: bool = False
    ball_by_ball: bool = False
    match_result: bool = True
    requires_api_key: bool = False
    daily_quota_limit: int = 100
    attribution_required: bool = False
    attribution_text: str | None = None
    attribution_url: str | None = None
    data_mode: str = "PERIODIC SCORECARD"  # LIVE DATA | PERIODIC SCORECARD | SIMULATED DATA | HISTORICAL REPLAY

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NormalizedMatch:
    match_id: str
    provider: str
    title: str
    team1: str
    team2: str
    status: str  # upcoming | live | completed | unknown
    status_text: str
    venue: str = "Unknown"
    series: str = ""
    start_time_utc: str | None = None
    provider_timestamp: str | None = None
    retrieved_at: str | None = None
    data_mode: str = "PERIODIC SCORECARD"
    is_live: bool = False
    team1_score: str | None = None
    team2_score: str | None = None
    winner: str | None = None
    ball_by_ball_available: bool = False
    attribution: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NormalizedScorecard:
    match_id: str
    provider: str
    data_mode: str
    is_live: bool
    status_text: str
    innings_number: int
    batting_team: str
    bowling_team: str
    runs: int
    wickets: int
    overs: str
    legal_balls: int
    target: int | None = None
    provider_timestamp: str | None = None
    retrieved_at: str | None = None
    batters: list[dict[str, Any]] = field(default_factory=list)
    bowlers: list[dict[str, Any]] = field(default_factory=list)
    summary_text: str | None = None
    raw_available: bool = True
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NormalizedDelivery:
    match_id: str
    provider: str
    sequence_id: int
    innings_number: int
    over_number: int
    delivery_in_innings: int
    batting_team: str
    bowling_team: str
    batter: str
    bowler: str
    non_striker: str
    runs_batter: int
    runs_extras: int
    runs_total: int
    extras_wides: int = 0
    extras_noballs: int = 0
    extras_byes: int = 0
    extras_legbyes: int = 0
    is_wide: bool = False
    is_noball: bool = False
    is_legal_ball: bool = True
    is_wicket: bool = False
    wickets_count: int = 0
    wicket_kind: str | None = None
    player_out: str | None = None
    provider_timestamp: str | None = None
    retrieved_at: str | None = None
    data_mode: str = "LIVE DATA"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BaseCricketProvider(ABC):
    """Abstract base adapter for optional free live cricket data providers."""

    name: str
    capabilities: ProviderCapabilities

    @abstractmethod
    def is_configured(self) -> bool:
        ...

    @abstractmethod
    def get_matches(self) -> list[NormalizedMatch]:
        ...

    @abstractmethod
    def get_match_detail(self, match_id: str) -> NormalizedMatch | None:
        ...

    @abstractmethod
    def get_scorecard(self, match_id: str) -> NormalizedScorecard | None:
        ...

    @abstractmethod
    def get_deliveries(self, match_id: str, after_sequence: int = 0) -> list[NormalizedDelivery]:
        ...

    @abstractmethod
    def health(self) -> dict[str, Any]:
        ...
