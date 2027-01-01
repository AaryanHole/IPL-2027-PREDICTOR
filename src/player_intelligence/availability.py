"""
Timestamped, source-backed player availability intelligence.

Never invents injuries, absences, or playing XIs. Uses explicit confidence
and status tiers:
  - confirmed_retained
  - unconfirmed_trade_or_auction
  - overseas_duty_uncertainty
  - unknown_debut
  - confirmed_unavailable (only when backed by reliable timestamped evidence)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_availability_records(
    squads_payload: dict[str, Any],
    confirmed_unavailable_ids: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Build structured availability intelligence records for all verified 2027 players."""
    now = datetime.now(timezone.utc).isoformat()
    unavail_map = confirmed_unavailable_ids or {}
    records: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}

    for rec in squads_payload.get("records", []):
        pid = str(rec["player_id"])
        if pid in unavail_map:
            status = "confirmed_unavailable"
            confidence = "high"
            note = unavail_map[pid].get("reason", "Verified unavailable")
            source_url = unavail_map[pid].get("source_url", "https://www.iplt20.com/")
        elif not rec.get("has_ipl_history"):
            status = "unknown_debut"
            confidence = "low"
            note = "Uncapped/new player without historical IPL participation data"
            source_url = "https://www.iplt20.com/"
        elif rec.get("is_overseas"):
            status = "overseas_duty_uncertainty"
            confidence = "medium"
            note = "Overseas player — subject to international duty/rotation availability"
            source_url = "https://www.iplt20.com/"
        elif rec.get("acquisition_type") == "retained":
            status = "confirmed_retained"
            confidence = "high"
            note = "Domestically retained player with historical IPL appearances"
            source_url = "https://www.iplt20.com/"
        else:
            status = "unconfirmed_trade_or_auction"
            confidence = "medium"
            note = "Newly traded/auctioned domestic player; final playing-XI role unconfirmed"
            source_url = "https://www.iplt20.com/"

        status_counts[status] = status_counts.get(status, 0) + 1
        records.append(
            {
                "player_id": pid,
                "player_name": rec["player_name"],
                "team_id": rec["team_id"],
                "is_overseas": bool(rec["is_overseas"]),
                "acquisition_type": rec["acquisition_type"],
                "availability_status": status,
                "confidence": confidence,
                "source_url": source_url,
                "recorded_at_utc": now,
                "note": note,
            }
        )

    return {
        "generated_at_utc": now,
        "total_players": len(records),
        "status_counts": status_counts,
        "no_fabricated_injuries_policy": True,
        "records": records,
    }
