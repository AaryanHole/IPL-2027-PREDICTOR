"""Deduplicates incoming live/replay delivery events cleanly."""

from __future__ import annotations

from src.match_intelligence.providers.base_provider import NormalizedDelivery


class EventDeduplicator:
    """Tracks seen `(match_id, innings, over, delivery_in_innings, sequence_id)` keys."""

    def __init__(self) -> None:
        self._seen: set[tuple[str, int, int, int]] = set()
        self.duplicates_skipped = 0

    def filter_new(self, deliveries: list[NormalizedDelivery]) -> list[NormalizedDelivery]:
        fresh: list[NormalizedDelivery] = []
        for d in sorted(deliveries, key=lambda x: (x.innings_number, x.sequence_id, x.delivery_in_innings)):
            key = (d.match_id, d.innings_number, d.over_number, d.delivery_in_innings)
            if key in self._seen:
                self.duplicates_skipped += 1
                continue
            self._seen.add(key)
            fresh.append(d)
        return fresh
