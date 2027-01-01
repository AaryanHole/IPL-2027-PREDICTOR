"""Telemetry tracker for synchronized feeds."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class SyncMonitor:
    match_id: str
    accepted_deliveries: int = 0
    duplicates_skipped: int = 0
    missing_sequences_count: int = 0
    scorecard_updates: int = 0
    reconciliation_ok: bool = True
    last_sync_at: str | None = None
    data_mode: str = "PERIODIC SCORECARD"

    def mark_sync(self, mode: str) -> None:
        self.data_mode = mode
        self.last_sync_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
