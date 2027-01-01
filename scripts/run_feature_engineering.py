#!/usr/bin/env python3
"""CLI entry point to run the Phase 2 leak-free feature engineering pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.feature_engineering.feature_pipeline import run_feature_engineering  # noqa: E402


def main() -> int:
    summary = run_feature_engineering(REPO_ROOT)
    print("Phase 2 feature engineering complete:")
    for name, info in summary["tables"].items():
        mb = info["parquet_bytes"] / (1024 * 1024)
        print(f"  {name}.parquet: {info['rows']:,} rows x {info['columns']} cols ({mb:.2f} MB)")
    print("Top 5 Elo ratings (post-2026, informational):")
    for row in summary["final_elo_snapshot_end_2026"][:5]:
        print(f"  {row['team_key']}: {row['elo_post_2026']} (last: {row['last_match_date']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
