"""Registry discovering optional free cricket feed providers with offline fallback."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.providers.base_provider import (
    BaseCricketProvider,
    NormalizedDelivery,
    NormalizedMatch,
    NormalizedScorecard,
)
from src.match_intelligence.providers.cricketdata_provider import CricketDataProvider
from src.match_intelligence.providers.sportscore_provider import SportScoreProvider


class ProviderRegistry:
    """Manages optional free providers and always falls back cleanly to historical replay."""

    def __init__(self, providers: list[BaseCricketProvider] | None = None) -> None:
        self._providers: dict[str, BaseCricketProvider] = {}
        default_list = providers if providers is not None else [CricketDataProvider(), SportScoreProvider()]
        for p in default_list:
            self._providers[p.name] = p

    def list_providers(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in self._providers.values():
            out.append(
                {
                    "name": p.name,
                    "configured": p.is_configured(),
                    "capabilities": p.capabilities.to_dict(),
                    "health": p.health(),
                }
            )
        return out

    def health_summary(self) -> dict[str, Any]:
        items = [p.health() for p in self._providers.values()]
        any_configured = any(p.is_configured() for p in self._providers.values())
        any_healthy = any(item["healthy"] for item in items)
        return {
            "any_live_provider_configured": any_configured,
            "any_live_provider_healthy": any_healthy,
            "active_fallback": "canonical_cricsheet_replay",
            "fallback_mode": "HISTORICAL REPLAY",
            "providers": items,
        }

    def get(self, name: str) -> BaseCricketProvider | None:
        return self._providers.get(name)

    def fetch_all_matches(self) -> dict[str, Any]:
        matches: list[NormalizedMatch] = []
        sources_used: list[str] = []
        for p in self._providers.values():
            if not p.is_configured():
                continue
            rows = p.get_matches()
            if rows:
                matches.extend(rows)
                sources_used.append(p.name)
        return {
            "matches": [m.to_dict() for m in matches],
            "count": len(matches),
            "sources_used": sources_used,
            "data_mode": "PERIODIC SCORECARD" if sources_used else "HISTORICAL REPLAY",
            "fallback_active": len(sources_used) == 0,
            "note": (
                "Loaded from configured free-tier provider(s)."
                if sources_used
                else "No optional free live provider is currently configured or reachable. Historical replay remains active."
            ),
        }

    def fetch_match_detail(self, match_id: str) -> NormalizedMatch | None:
        for p in self._providers.values():
            if not p.is_configured():
                continue
            m = p.get_match_detail(match_id)
            if m is not None:
                return m
        return None

    def fetch_scorecard(self, match_id: str) -> NormalizedScorecard | None:
        for p in self._providers.values():
            if not p.is_configured():
                continue
            sc = p.get_scorecard(match_id)
            if sc is not None:
                return sc
        return None

    def fetch_deliveries(self, match_id: str, after_sequence: int = 0) -> list[NormalizedDelivery]:
        for p in self._providers.values():
            if not p.is_configured() or not p.capabilities.ball_by_ball:
                continue
            rows = p.get_deliveries(match_id, after_sequence=after_sequence)
            if rows:
                return rows
        return []
