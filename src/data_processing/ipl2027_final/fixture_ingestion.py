"""
Official IPL 2027 fixture ingestion, normalization, validation & change tracking.

Never fabricates official fixtures: when the official BCCI/iplt20.com schedule is
not yet published, explicitly reports `official_schedule_published = False` and
flags any fallback schedule as `illustrative_simulation_only`.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.data_processing.team_normalizer import normalize_team
from src.data_processing.venue_normalizer import normalize_venue


def _fixture_fingerprint(fixtures: list[dict[str, Any]]) -> str:
    payload = json.dumps(fixtures, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def ingest_official_fixtures(
    raw_fixtures: list[dict[str, Any]] | None,
    source_url: str = "https://www.iplt20.com/",
    previous_version: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Normalize and validate official IPL 2027 fixtures if provided.

    Detects duplicates, self-matches, missing fields, and schedule diffs
    (postponed, rescheduled, or venue-changed matches) across versions.
    """
    now = datetime.now(timezone.utc).isoformat()
    if not raw_fixtures:
        return {
            "official_schedule_published": False,
            "schedule_status": "unavailable_not_yet_published",
            "fallback_mode": "illustrative_simulation_only",
            "expected_tournament_window": {"start": "2027-03-27", "end": "2027-05-30"},
            "expected_total_matches": 74,
            "source_url": source_url,
            "checked_at_utc": now,
            "fixture_count": 0,
            "fixtures": [],
            "validation_issues": [],
            "changes_from_previous": [],
            "version_hash": None,
        }

    normalized: list[dict[str, Any]] = []
    issues: list[str] = []
    seen_match_keys: set[tuple[str, str, str]] = set()

    for idx, fx in enumerate(raw_fixtures, start=1):
        mid = str(fx.get("match_id") or f"IPL27-{idx:02d}")
        date_str = str(fx.get("date") or "").strip()
        t1 = normalize_team(fx.get("team1"))
        t2 = normalize_team(fx.get("team2"))
        venue = normalize_venue(fx.get("venue"), fx.get("city"))
        stage = str(fx.get("stage") or "league").strip().lower()
        status = str(fx.get("status") or "scheduled").strip().lower()

        if not date_str:
            issues.append(f"Fixture {mid}: missing date")
        if t1.franchise_id == "UNKNOWN" or t2.franchise_id == "UNKNOWN":
            issues.append(f"Fixture {mid}: unknown team ({fx.get('team1')} vs {fx.get('team2')})")
        if t1.franchise_id == t2.franchise_id:
            issues.append(f"Fixture {mid}: self-match ({t1.franchise_id})")

        key = (date_str, t1.franchise_id, t2.franchise_id)
        if key in seen_match_keys:
            issues.append(f"Fixture {mid}: duplicate schedule slot {key}")
        seen_match_keys.add(key)

        normalized.append(
            {
                "match_id": mid,
                "date": date_str,
                "team1": t1.current_franchise_id or t1.franchise_id,
                "team2": t2.current_franchise_id or t2.franchise_id,
                "venue_id": venue.venue_id,
                "venue_canonical": venue.venue_canonical,
                "city_canonical": venue.city_canonical,
                "stage": stage,
                "status": status,
                "source_url": source_url,
                "is_official": True,
            }
        )

    changes: list[dict[str, Any]] = []
    if previous_version and previous_version.get("fixtures"):
        prev_map = {f["match_id"]: f for f in previous_version["fixtures"]}
        for cur in normalized:
            prev = prev_map.get(cur["match_id"])
            if prev is None:
                changes.append({"match_id": cur["match_id"], "change": "added"})
            else:
                if prev["date"] != cur["date"]:
                    changes.append({"match_id": cur["match_id"], "change": "rescheduled", "from": prev["date"], "to": cur["date"]})
                if prev["venue_id"] != cur["venue_id"]:
                    changes.append({"match_id": cur["match_id"], "change": "venue_changed", "from": prev["venue_id"], "to": cur["venue_id"]})
                if prev["status"] != cur["status"]:
                    changes.append({"match_id": cur["match_id"], "change": "status_changed", "from": prev["status"], "to": cur["status"]})

    return {
        "official_schedule_published": True,
        "schedule_status": "official_verified",
        "fallback_mode": None,
        "source_url": source_url,
        "checked_at_utc": now,
        "fixture_count": len(normalized),
        "fixtures": sorted(normalized, key=lambda r: (r["date"], r["match_id"])),
        "validation_issues": issues,
        "changes_from_previous": changes,
        "version_hash": _fixture_fingerprint(normalized),
    }


def save_fixture_snapshot(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
