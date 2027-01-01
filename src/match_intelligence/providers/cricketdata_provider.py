"""Optional CricketData.org free-tier adapter (100 hits/day, server-side env key only)."""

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
    normalize_cricketdata_match,
    normalize_cricketdata_scorecard,
)

logger = logging.getLogger(__name__)
BASE_URL = "https://api.cricapi.com/v1"


class CricketDataProvider(BaseCricketProvider):
    """Free-tier CricketData.org provider. Never calls paid/fantasy endpoints."""

    name = "cricketdata"
    capabilities = ProviderCapabilities(
        upcoming_matches=True,
        live_status=True,
        scorecard=True,
        innings_info=True,
        batting_bowling_stats=False,  # Restricted on free tier
        ball_by_ball=False,  # Restricted on free tier
        match_result=True,
        requires_api_key=True,
        daily_quota_limit=100,
        attribution_required=True,
        attribution_text="CricketData.org (free tier, 100 hits/day)",
        attribution_url="https://cricketdata.org/",
        data_mode="PERIODIC SCORECARD",
    )

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 6.0) -> None:
        self._api_key = api_key if api_key is not None else os.getenv("CRICKETDATA_API_KEY", "").strip()
        self._timeout = timeout_seconds
        self.monitor = ProviderHealthMonitor(
            provider_name=self.name,
            daily_quota_limit=self.capabilities.daily_quota_limit,
            cache_ttl_seconds=120.0,  # Conserve 100 hits/day free quota
            failure_threshold=3,
            recovery_seconds=180.0,
        )

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _get_json(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if not self.is_configured():
            return None
        cache_key = f"{endpoint}:{sorted((params or {}).items())}"
        cached = self.monitor.cache.get(cache_key)
        if cached is not None:
            return cached
        if not self.monitor.breaker.allow_request() or not self.monitor.quota.can_consume(1):
            return None

        req_params = {"apikey": self._api_key, **(params or {})}
        url = f"{BASE_URL}/{endpoint.lstrip('/')}"
        for attempt in range(2):
            try:
                if not self.monitor.quota.consume(1):
                    return None
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.get(url, params=req_params)
                resp.raise_for_status()
                payload = resp.json()
                if str(payload.get("status", "")).lower() == "failure":
                    msg = str(payload.get("reason") or "API returned failure status")
                    self.monitor.mark_failure(msg)
                    return None
                self.monitor.cache.set(cache_key, payload)
                self.monitor.mark_success()
                return payload
            except Exception as exc:
                self.monitor.mark_failure(type(exc).__name__)
                logger.warning("CricketData request failed (%s attempt %d): %s", endpoint, attempt + 1, type(exc).__name__)
                if attempt == 0:
                    time.sleep(0.5)
        return None

    def get_matches(self) -> list[NormalizedMatch]:
        payload = self._get_json("cricScore")
        if not payload or not isinstance(payload.get("data"), list):
            return []
        return [normalize_cricketdata_match(item) for item in payload["data"]]

    def get_match_detail(self, match_id: str) -> NormalizedMatch | None:
        payload = self._get_json("match_info", {"id": match_id})
        if not payload or not isinstance(payload.get("data"), dict):
            return None
        return normalize_cricketdata_match(payload["data"])

    def get_scorecard(self, match_id: str) -> NormalizedScorecard | None:
        payload = self._get_json("match_info", {"id": match_id})
        if not payload or not isinstance(payload.get("data"), dict):
            return None
        return normalize_cricketdata_scorecard(payload["data"])

    def get_deliveries(self, match_id: str, after_sequence: int = 0) -> list[NormalizedDelivery]:
        # Intentionally returns empty on free tier; never fabricates ball-by-ball deliveries.
        return []

    def health(self) -> dict[str, Any]:
        note = (
            "Configured via CRICKETDATA_API_KEY env var (free tier: 100 hits/day, periodic scorecard only)."
            if self.is_configured()
            else "Optional: set CRICKETDATA_API_KEY in server environment to enable free 100 hits/day feed."
        )
        return self.monitor.report(self.is_configured(), self.capabilities.data_mode, note=note)
