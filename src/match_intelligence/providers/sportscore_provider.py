"""Optional SportScore Cricket API free-tier adapter (no key required, attribution mandatory)."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import httpx

from src.match_intelligence.providers.base_provider import (
    BaseCricketProvider,
    NormalizedDelivery,
    NormalizedMatch,
    NormalizedScorecard,
    ProviderCapabilities,
)
from src.match_intelligence.providers.provider_health import ProviderHealthMonitor
from src.match_intelligence.providers.response_normalizer import (
    normalize_sportscore_match,
    parse_compact_score,
)

logger = logging.getLogger(__name__)
DEFAULT_BASE_URL = "https://api.sportscore.com/v1"


class SportScoreProvider(BaseCricketProvider):
    """Free-tier SportScore adapter. Requires visible 'Powered by SportScore' attribution."""

    name = "sportscore"
    capabilities = ProviderCapabilities(
        upcoming_matches=True,
        live_status=True,
        scorecard=True,
        innings_info=True,
        batting_bowling_stats=False,
        ball_by_ball=False,
        match_result=True,
        requires_api_key=False,
        daily_quota_limit=10000,
        attribution_required=True,
        attribution_text="Powered by SportScore",
        attribution_url="https://sportscore.com",
        data_mode="PERIODIC SCORECARD",
    )

    def __init__(self, enabled: bool | None = None, base_url: str | None = None, timeout_seconds: float = 6.0) -> None:
        env_flag = os.getenv("ENABLE_SPORTSCORE_FEED", "false").strip().lower()
        self._enabled = (env_flag in ("1", "true", "yes")) if enabled is None else bool(enabled)
        self._base_url = (base_url or os.getenv("SPORTSCORE_API_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self._timeout = timeout_seconds
        self.monitor = ProviderHealthMonitor(
            provider_name=self.name,
            daily_quota_limit=self.capabilities.daily_quota_limit,
            cache_ttl_seconds=60.0,
            failure_threshold=3,
            recovery_seconds=120.0,
        )

    def is_configured(self) -> bool:
        return self._enabled

    def _get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if not self.is_configured():
            return None
        cache_key = f"{path}:{sorted((params or {}).items())}"
        cached = self.monitor.cache.get(cache_key)
        if cached is not None:
            return cached
        if not self.monitor.breaker.allow_request() or not self.monitor.quota.can_consume(1):
            return None

        url = f"{self._base_url}/{path.lstrip('/')}"
        for attempt in range(2):
            try:
                if not self.monitor.quota.consume(1):
                    return None
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
                self.monitor.cache.set(cache_key, payload)
                self.monitor.mark_success()
                return payload
            except Exception as exc:
                self.monitor.mark_failure(type(exc).__name__)
                logger.warning("SportScore request failed (%s attempt %d): %s", path, attempt + 1, type(exc).__name__)
                if attempt == 0:
                    time.sleep(0.5)
        return None

    def get_matches(self) -> list[NormalizedMatch]:
        payload = self._get_json("cricket/matches")
        rows = payload.get("data") if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            return []
        return [normalize_sportscore_match(item) for item in rows]

    def get_match_detail(self, match_id: str) -> NormalizedMatch | None:
        payload = self._get_json(f"cricket/matches/{match_id}")
        row = payload.get("data") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else payload
        if not isinstance(row, dict):
            return None
        return normalize_sportscore_match(row)

    def get_scorecard(self, match_id: str) -> NormalizedScorecard | None:
        detail = self.get_match_detail(match_id)
        if detail is None:
            return None
        parsed = parse_compact_score(detail.team2_score) or parse_compact_score(detail.team1_score)
        if parsed is None:
            return None
        runs, wkts, ov_str, legal = parsed
        return NormalizedScorecard(
            match_id=detail.match_id,
            provider=self.name,
            data_mode=self.capabilities.data_mode,
            is_live=detail.is_live,
            status_text=detail.status_text,
            innings_number=2 if detail.team2_score else 1,
            batting_team=detail.team2 if detail.team2_score else detail.team1,
            bowling_team=detail.team1 if detail.team2_score else detail.team2,
            runs=runs,
            wickets=wkts,
            overs=ov_str,
            legal_balls=legal,
            provider_timestamp=detail.provider_timestamp,
            retrieved_at=detail.retrieved_at,
            note="Powered by SportScore. Periodic scorecard only; ball-by-ball deliveries unavailable.",
        )

    def get_deliveries(self, match_id: str, after_sequence: int = 0) -> list[NormalizedDelivery]:
        return []

    def health(self) -> dict[str, Any]:
        note = (
            "Enabled via ENABLE_SPORTSCORE_FEED=true. Attribution required: Powered by SportScore."
            if self.is_configured()
            else "Optional: set ENABLE_SPORTSCORE_FEED=true to enable free SportScore feed (no API key required)."
        )
        return self.monitor.report(self.is_configured(), self.capabilities.data_mode, note=note)
