"""
End-to-end Phase 1 canonical dataset pipeline orchestrator.

Reads raw Cricsheet JSON (primary) + Extended IPL CSV (supplementary),
normalizes teams & venues, validates all 14 quality checks, and writes
canonical Parquet (snappy-compressed) and CSV outputs to data/processed/.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .cricsheet_parser import iter_cricsheet_matches
from .data_validator import validate_canonical_tables
from .delivery_processor import build_deliveries_table
from .match_processor import build_matches_table
from .player_processor import build_officials_table, build_players_table
from .supplementary_enrichment import enrich_deliveries_from_extended_csv


def _write_table(records: list[dict[str, Any]], output_dir: Path, stem: str) -> dict[str, int]:
    """Write a canonical table to both snappy Parquet and UTF-8 CSV."""
    df = pd.DataFrame(records)
    parquet_path = output_dir / f"{stem}.parquet"
    csv_path = output_dir / f"{stem}.csv"
    df.to_parquet(parquet_path, engine="pyarrow", compression="snappy", index=False)
    df.to_csv(csv_path, index=False, encoding="utf-8")
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "parquet_bytes": int(parquet_path.stat().st_size),
        "csv_bytes": int(csv_path.stat().st_size),
    }


def run_phase1_pipeline(repo_root: Path) -> dict[str, Any]:
    """Execute the full canonical ingestion, enrichment, export, and validation pipeline."""
    cricsheet_dir = repo_root / "data" / "raw" / "cricsheet_json"
    extended_csv = repo_root / "data" / "raw" / "ipl_extended_csv" / "IPL.csv"
    processed_dir = repo_root / "data" / "processed"
    reports_dir = repo_root / "reports"
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # 1. Parse primary Cricsheet JSON source.
    parsed_matches = iter_cricsheet_matches(cricsheet_dir)
    source_match_count = len(parsed_matches)

    # 2. Build canonical tables.
    matches = build_matches_table(parsed_matches)
    deliveries = build_deliveries_table(parsed_matches)
    players = build_players_table(parsed_matches)
    officials = build_officials_table(parsed_matches)
    source_delivery_count = len(deliveries)

    # 3. Enrich deliveries with verified supplementary fields from Dataset C.
    enrichment_summary = enrich_deliveries_from_extended_csv(deliveries, extended_csv)

    # 4. Run automated validation suite (14 checks).
    validation_report = validate_canonical_tables(
        matches=matches,
        deliveries=deliveries,
        players=players,
        officials=officials,
        enrichment_summary=enrichment_summary,
        source_match_count=source_match_count,
        source_delivery_count=source_delivery_count,
    )

    # 5. Export canonical Parquet + CSV files.
    outputs = {
        "matches": _write_table(matches, processed_dir, "matches"),
        "deliveries": _write_table(deliveries, processed_dir, "deliveries"),
        "players": _write_table(players, processed_dir, "players"),
        "officials": _write_table(officials, processed_dir, "officials"),
    }

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "primary_source": "data/raw/cricsheet_json",
        "supplementary_source": "data/raw/ipl_extended_csv/IPL.csv",
        "output_directory": "data/processed",
        "outputs": outputs,
        "enrichment": enrichment_summary,
        "validation": validation_report,
    }

    validation_path = reports_dir / "phase1_validation.json"
    validation_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
