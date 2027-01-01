"""Persistent JSON snapshot store enabling match-state recovery across backend restarts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class MatchStateStore:
    """Writes and reloads synchronized match snapshots under a gitignored local directory."""

    def __init__(self, store_dir: Path | None = None) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        self.store_dir = store_dir or (repo_root / "data" / "external" / "live_sync")
        self.store_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, match_id: str) -> Path:
        safe = "".join(c for c in str(match_id) if c.isalnum() or c in ("-", "_"))
        return self.store_dir / f"{safe}.json"

    def save(self, match_id: str, snapshot: dict[str, Any]) -> Path:
        p = self._path(match_id)
        p.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        return p

    def load(self, match_id: str) -> dict[str, Any] | None:
        p = self._path(match_id)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
