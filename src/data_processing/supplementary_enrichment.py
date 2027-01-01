"""
Supplementary delivery enrichment from Dataset C (data/raw/ipl_extended_csv/IPL.csv).

Matches strictly on:
  - (match_id, innings_number, over_number, delivery_in_over)
AND verifies:
  - batter == delivery['batter']
  - bowler == delivery['bowler']
  - runs_batter == delivery['runs_batter']
  - runs_total == delivery['runs_total']

Never overrides primary Cricsheet fields. Unmatched or conflicting deliveries
are left null and explicitly counted in the enrichment coverage report.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

ENRICHMENT_COLUMNS = (
    "bat_pos",
    "non_striker_pos",
    "valid_ball",
    "runs_bowler",
    "runs_target",
    "review_batter",
    "team_reviewed",
    "review_decision",
    "umpires_call",
    "team_runs",
    "team_balls",
    "team_wicket",
    "batter_runs",
    "batter_balls",
    "bowler_wicket",
    "striker_out",
)

INT_COLS = {
    "bat_pos",
    "non_striker_pos",
    "valid_ball",
    "runs_bowler",
    "runs_target",
    "team_runs",
    "team_balls",
    "team_wicket",
    "batter_runs",
    "batter_balls",
    "bowler_wicket",
    "striker_out",
}

SENTINEL_EMPTY = {"", "na", "n/a", "null", "none", "nan", "unknown"}


def _parse_optional_int(value: str | None) -> int | None:
    if value is None:
        return None
    stripped = value.strip()
    if stripped.lower() in SENTINEL_EMPTY:
        return None
    try:
        return int(float(stripped))
    except ValueError:
        return None


def _parse_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if stripped.lower() in SENTINEL_EMPTY:
        return None
    return stripped


def enrich_deliveries_from_extended_csv(
    deliveries: list[dict[str, Any]],
    extended_csv_path: Path,
) -> dict[str, Any]:
    """
    Enrich canonical delivery dicts in place with verified Dataset C fields.

    Returns a detailed coverage and mismatch summary dictionary.
    """
    # Build lookup index on (match_id, innings_number, over_number, delivery_in_over).
    delivery_index: dict[tuple[str, int, int, int], dict[str, Any]] = {
        (d["match_id"], d["innings_number"], d["over_number"], d["delivery_in_over"]): d
        for d in deliveries
    }

    # Pre-initialize enrichment columns to None so schema is always consistent.
    for d in deliveries:
        for col in ENRICHMENT_COLUMNS:
            d[f"supp_{col}"] = None
        d["supp_matched"] = False

    seq_counter: dict[tuple[str, int, int], int] = defaultdict(int)
    csv_rows = 0
    matched = 0
    key_missing = 0
    attr_conflict = 0
    conflict_samples: list[dict[str, Any]] = []

    with extended_csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            csv_rows += 1
            mid = row["match_id"].strip()
            inn = int(row["innings"])
            over_num = int(row["over"])
            over_key = (mid, inn, over_num)
            seq_counter[over_key] += 1
            delivery_in_over = seq_counter[over_key]

            target = delivery_index.get((mid, inn, over_num, delivery_in_over))
            if target is None:
                key_missing += 1
                continue

            # Verify core delivery attributes before accepting enrichment.
            csv_batter = row["batter"].strip()
            csv_bowler = row["bowler"].strip()
            csv_rbat = int(row["runs_batter"] or 0)
            csv_rtot = int(row["runs_total"] or 0)

            if (
                csv_batter != (target["batter"] or "")
                or csv_bowler != (target["bowler"] or "")
                or csv_rbat != target["runs_batter"]
                or csv_rtot != target["runs_total"]
            ):
                attr_conflict += 1
                if len(conflict_samples) < 10:
                    conflict_samples.append(
                        {
                            "match_id": mid,
                            "innings": inn,
                            "over": over_num,
                            "delivery_in_over": delivery_in_over,
                            "cricsheet": (target["batter"], target["bowler"], target["runs_batter"], target["runs_total"]),
                            "dataset_c": (csv_batter, csv_bowler, csv_rbat, csv_rtot),
                        }
                    )
                continue

            for col in ENRICHMENT_COLUMNS:
                raw_val = row.get(col, "")
                if col in INT_COLS:
                    target[f"supp_{col}"] = _parse_optional_int(raw_val)
                else:
                    target[f"supp_{col}"] = _parse_optional_str(raw_val)
            target["supp_matched"] = True
            matched += 1

    total_deliveries = len(deliveries)
    unmatched_canonical = total_deliveries - matched

    non_null_counts = {
        f"supp_{col}": sum(1 for d in deliveries if d[f"supp_{col}"] is not None)
        for col in ENRICHMENT_COLUMNS
    }

    return {
        "source_csv": extended_csv_path.name,
        "csv_rows_read": csv_rows,
        "canonical_deliveries": total_deliveries,
        "matched_deliveries": matched,
        "unmatched_canonical_deliveries": unmatched_canonical,
        "csv_key_missing_in_canonical": key_missing,
        "attribute_conflicts_rejected": attr_conflict,
        "coverage_pct": round((matched / total_deliveries) * 100, 4) if total_deliveries else 0.0,
        "non_null_field_counts": non_null_counts,
        "conflict_samples": conflict_samples,
    }
