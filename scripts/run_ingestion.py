#!/usr/bin/env python3
"""CLI entry point to run the Phase 1 canonical dataset pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_processing.pipeline import run_phase1_pipeline  # noqa: E402


def main() -> int:
    summary = run_phase1_pipeline(REPO_ROOT)
    val = summary["validation"]
    enr = summary["enrichment"]
    print(f"Phase 1 pipeline completed — status: {val['overall_status']}")
    print(
        f"Validation: {val['passed']} passed, {val['warnings']} warnings, {val['failed']} failed "
        f"(total {val['total_checks']})"
    )
    print(
        f"Enrichment: {enr['matched_deliveries']:,}/{enr['canonical_deliveries']:,} "
        f"({enr['coverage_pct']:.4f}%), conflicts rejected: {enr['attribute_conflicts_rejected']}"
    )
    for name, info in summary["outputs"].items():
        pq_mb = info["parquet_bytes"] / (1024 * 1024)
        csv_mb = info["csv_bytes"] / (1024 * 1024)
        print(
            f"  {name}: {info['rows']:,} rows x {info['columns']} cols "
            f"(parquet: {pq_mb:.2f} MB, csv: {csv_mb:.2f} MB)"
        )
    return 0 if val["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
