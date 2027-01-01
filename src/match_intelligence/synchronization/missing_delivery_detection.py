"""Detects sequence gaps in incoming delivery feeds without fabricating missing deliveries."""

from __future__ import annotations

from typing import Any


def detect_missing_sequences(sequence_ids: list[int]) -> dict[str, Any]:
    """Return missing integer sequence IDs between min and max observed deliveries."""
    if not sequence_ids:
        return {"has_gaps": False, "missing_count": 0, "missing_sequences": []}
    uniq = sorted(set(int(s) for s in sequence_ids if s > 0))
    if len(uniq) <= 1:
        return {"has_gaps": False, "missing_count": 0, "missing_sequences": []}
    expected = set(range(uniq[0], uniq[-1] + 1))
    missing = sorted(expected - set(uniq))
    return {
        "has_gaps": len(missing) > 0,
        "missing_count": len(missing),
        "missing_sequences": missing[:50],  # cap payload size
        "min_seq": uniq[0],
        "max_seq": uniq[-1],
    }
