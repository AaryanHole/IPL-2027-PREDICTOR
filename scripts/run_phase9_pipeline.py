#!/usr/bin/env python3
"""CLI entry point for Phase 9 official data finalization, monitoring & readiness validation."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_processing.ipl2027_final.fixture_ingestion import ingest_official_fixtures, save_fixture_snapshot  # noqa: E402
from src.data_processing.ipl2027_final.reconciliation import reconcile_final_squads  # noqa: E402
from src.data_processing.ipl2027_final.refresh_monitor import build_data_freshness_report  # noqa: E402
from src.player_intelligence.availability import build_availability_records  # noqa: E402


def main() -> int:
    external_dir = REPO_ROOT / "data" / "external" / "ipl2027"
    reports_dir = REPO_ROOT / "reports"
    squads_payload = json.loads((external_dir / "squads_2027.json").read_text(encoding="utf-8"))

    reconciliation = reconcile_final_squads(squads_payload)
    fixtures = ingest_official_fixtures(raw_fixtures=None)
    save_fixture_snapshot(fixtures, external_dir / "fixtures_2027_status.json")
    availability = build_availability_records(squads_payload)
    freshness = build_data_freshness_report(REPO_ROOT)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "reconciliation": reconciliation,
        "fixtures_status": fixtures,
        "availability_summary": {
            "total_players": availability["total_players"],
            "status_counts": availability["status_counts"],
            "no_fabricated_injuries_policy": availability["no_fabricated_injuries_policy"],
        },
        "data_freshness": freshness,
    }
    (reports_dir / "phase9_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Phase 9 complete — {reconciliation['total_verified_players']} players across {reconciliation['total_teams']} teams")
    print(f"  Conflicts: {len(reconciliation['duplicate_conflicts'])}, Overseas cap compliant: {reconciliation['all_overseas_compliant']}")
    print(f"  Official 2027 fixtures published: {fixtures['official_schedule_published']} ({fixtures['schedule_status']})")
    print(f"  Availability breakdown: {availability['status_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
