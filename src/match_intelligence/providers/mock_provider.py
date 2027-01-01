"""Deterministic mock provider supporting delivery-level & scorecard-only fixtures for tests."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.match_intelligence.providers.base_provider import (
    BaseCricketProvider,
    NormalizedDelivery,
    NormalizedMatch,
    NormalizedScorecard,
    ProviderCapabilities,
)
from src.match_intelligence.providers.provider_health import ProviderHealthMonitor


class MockCricketProvider(BaseCricketProvider):
    """Offline mock provider for unit/integration testing without external API calls."""

    def __init__(
        self,
        name: str = "mock_delivery_provider",
        supports_ball_by_ball: bool = True,
        matches: list[NormalizedMatch] | None = None,
        scorecards: dict[str, NormalizedScorecard] | None = None,
        deliveries: dict[str, list[NormalizedDelivery]] | None = None,
        daily_quota_limit: int = 1000,
    ) -> None:
        self.name = name
        self.capabilities = ProviderCapabilities(
            upcoming_matches=True,
            live_status=True,
            scorecard=True,
            innings_info=True,
            batting_bowling_stats=supports_ball_by_ball,
            ball_by_ball=supports_ball_by_ball,
            match_result=True,
            requires_api_key=False,
            daily_quota_limit=daily_quota_limit,
            attribution_required=False,
            data_mode="SIMULATED DATA",
        )
        self._matches = list(matches or [])
        self._scorecards = dict(scorecards or {})
        self._deliveries = dict(deliveries or {})
        self.monitor = ProviderHealthMonitor(
            provider_name=self.name,
            daily_quota_limit=daily_quota_limit,
            cache_ttl_seconds=0.0,
        )

    def is_configured(self) -> bool:
        return True

    def get_matches(self) -> list[NormalizedMatch]:
        if not self.monitor.quota.consume(1):
            return []
        self.monitor.mark_success()
        return list(self._matches)

    def get_match_detail(self, match_id: str) -> NormalizedMatch | None:
        for m in self._matches:
            if m.match_id == match_id:
                return m
        return None

    def get_scorecard(self, match_id: str) -> NormalizedScorecard | None:
        if not self.monitor.quota.consume(1):
            return None
        self.monitor.mark_success()
        return self._scorecards.get(match_id)

    def get_deliveries(self, match_id: str, after_sequence: int = 0) -> list[NormalizedDelivery]:
        if not self.capabilities.ball_by_ball:
            return []
        if not self.monitor.quota.consume(1):
            return []
        self.monitor.mark_success()
        rows = self._deliveries.get(match_id, [])
        return [d for d in rows if d.sequence_id > after_sequence]

    def health(self) -> dict[str, Any]:
        return self.monitor.report(
            configured=True,
            data_mode=self.capabilities.data_mode,
            note=f"Deterministic offline test fixture provider ({datetime.now(timezone.utc).isoformat()}).",
        )
