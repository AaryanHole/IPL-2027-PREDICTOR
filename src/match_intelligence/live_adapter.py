"""Provider-independent live score feed adapter & historical replay provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pandas as pd


@dataclass
class DeliveryEnvelope:
    """Standardized delivery wrapper carrying provenance and freshness metadata."""

    match_id: str
    source: str
    retrieved_at: str
    sequence_id: int
    payload: dict[str, Any]
    is_live: bool = False


@dataclass
class FeedStatus:
    provider_name: str
    is_live: bool
    healthy: bool
    last_updated: str
    provenance: str
    message: str
    missing_deliveries_detected: int = 0
    duplicate_deliveries_skipped: int = 0


class LiveFeedProvider(ABC):
    """Abstract adapter for future official/licensed live cricket score providers."""

    @abstractmethod
    def status(self) -> FeedStatus:
        ...

    @abstractmethod
    def fetch_deliveries(self, match_id: str, after_sequence: int = 0) -> list[DeliveryEnvelope]:
        ...


class HistoricalReplayProvider(LiveFeedProvider):
    """Offline replay provider backed by verified canonical Cricsheet deliveries."""

    def __init__(self, deliveries_df: pd.DataFrame) -> None:
        self._deliveries = deliveries_df

    def status(self) -> FeedStatus:
        return FeedStatus(
            provider_name="canonical_cricsheet_replay",
            is_live=False,
            healthy=True,
            last_updated=datetime.now(timezone.utc).isoformat(),
            provenance="data/processed/deliveries.parquet (Cricsheet verified)",
            message="Offline historical replay active. No external live API configured.",
        )

    def fetch_deliveries(self, match_id: str, after_sequence: int = 0) -> list[DeliveryEnvelope]:
        sub = self._deliveries[self._deliveries["match_id"].astype(str) == str(match_id)].copy()
        if sub.empty:
            return []
        sub = sub.sort_values(["innings_number", "over_number", "delivery_in_innings"], kind="mergesort")
        now = datetime.now(timezone.utc).isoformat()
        envelopes: list[DeliveryEnvelope] = []
        for idx, row in enumerate(sub.to_dict(orient="records"), start=1):
            if idx <= after_sequence:
                continue
            envelopes.append(
                DeliveryEnvelope(
                    match_id=str(match_id),
                    source="cricsheet_canonical",
                    retrieved_at=now,
                    sequence_id=idx,
                    payload=row,
                    is_live=False,
                )
            )
        return envelopes
