#!/usr/bin/env python3
"""
Reusable, reproducible Phase 0 dataset audit script for IPL 2027 PREDICTOR.

Audits the three raw IPL dataset archives and their extracted contents:
  - Dataset A: Cricsheet JSON  (data/raw/cricsheet_json/)
  - Dataset B: IPL CSV bundle  (data/raw/ipl_csv_bundle/)
  - Dataset C: Extended IPL CSV (data/raw/ipl_extended_csv/)

Uses only the Python standard library (>= 3.10) and resolves all paths
relative to the repository root (no hardcoded absolute local paths).

Outputs:
  - reports/dataset_audit.json
  - reports/dataset_audit.md
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Placeholder strings commonly used for missing data in CSV exports.
SENTINEL_MISSING = {"na", "n/a", "null", "none", "nan", "unknown"}

# Expected mapping from archive content signature to dataset directory.
DATASET_DIRS = {
    "cricsheet_json": Path("data/raw/cricsheet_json"),
    "ipl_csv_bundle": Path("data/raw/ipl_csv_bundle"),
    "ipl_extended_csv": Path("data/raw/ipl_extended_csv"),
}

# Known IPL franchise name transitions / inconsistencies to flag for Phase 1.
FRANCHISE_NOTES = {
    "Delhi Daredevils": "Renamed to Delhi Capitals in 2019",
    "Delhi Capitals": "Formerly Delhi Daredevils",
    "Kings XI Punjab": "Renamed to Punjab Kings in 2021",
    "Punjab Kings": "Formerly Kings XI Punjab",
    "Royal Challengers Bangalore": "Renamed to Royal Challengers Bengaluru in 2024",
    "Royal Challengers Bengaluru": "Formerly Royal Challengers Bangalore",
    "Rising Pune Supergiants": "Variant spelling of Rising Pune Supergiant",
    "Rising Pune Supergiant": "Variant spelling of Rising Pune Supergiants",
    "Deccan Chargers": "Defunct franchise (2008-2012)",
    "Kochi Tuskers Kerala": "Defunct franchise (2011)",
    "Pune Warriors": "Defunct franchise (2011-2013)",
    "Gujarat Lions": "Temporary franchise (2016-2017)",
}


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file without loading it fully into RAM."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest().upper()


def is_blank(value: Any) -> bool:
    """Return True if a value is None, empty string, or whitespace."""
    if value is None:
        return True
    return str(value).strip() == ""


def is_sentinel_missing(value: Any) -> bool:
    """Return True if a non-blank string represents a missing-value sentinel."""
    if is_blank(value):
        return False
    return str(value).strip().lower() in SENTINEL_MISSING


def normalize_season(raw_season: Any) -> str:
    """
    Normalize IPL season labels to a 4-digit year string for comparison.

    Examples:
      '2007/08' -> '2008'
      '2020/21' -> '2020' (IPL 2020 was played Sep-Nov 2020)
      '2026'    -> '2026'
    """
    s = str(raw_season).strip()
    if not s:
        return "UNKNOWN"
    if s == "2020/21":
        return "2020"
    if "/" in s:
        parts = s.split("/")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            century = parts[0][:2]
            suffix = parts[1] if len(parts[1]) == 4 else century + parts[1].zfill(2)
            return suffix
    return s


def infer_value_type(value: str) -> str:
    """Lightweight type inference for CSV column profiling."""
    stripped = value.strip()
    if stripped == "" or stripped.lower() in SENTINEL_MISSING:
        return "missing"
    lowered = stripped.lower()
    if lowered in {"true", "false"}:
        return "bool"
    try:
        int(stripped)
        return "int"
    except ValueError:
        pass
    try:
        float(stripped)
        return "float"
    except ValueError:
        pass
    return "str"


def resolve_column_type(type_counts: Counter[str]) -> str:
    """Collapse observed value types into a single representative dtype label."""
    observed = {k for k, v in type_counts.items() if v > 0 and k != "missing"}
    if not observed:
        return "empty"
    if observed == {"int"}:
        return "int"
    if observed <= {"int", "float"}:
        return "float"
    if observed == {"bool"}:
        return "bool"
    if len(observed) == 1:
        return next(iter(observed))
    return f"mixed({','.join(sorted(observed))})"


def classify_zip_archive(zip_path: Path) -> str | None:
    """Identify which of the three expected datasets a ZIP archive holds."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    if "IPL.csv" in names:
        return "ipl_extended_csv"
    if "ipl_match_ball_by_ball_data.csv" in names and "ipl_match_info_data.csv" in names:
        return "ipl_csv_bundle"
    if any(n.endswith(".json") for n in names):
        return "cricsheet_json"
    return None


def inspect_archives(repo_root: Path, extract: bool = False) -> list[dict[str, Any]]:
    """Inspect all root-level ZIP archives and record sizes, hashes, and entries."""
    archives_info: list[dict[str, Any]] = []
    for zip_path in sorted(repo_root.glob("*.zip")):
        dataset_key = classify_zip_archive(zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            total_uncompressed = sum(i.file_size for i in infos)
            entry_names = [i.filename for i in infos]
            if extract and dataset_key:
                target_dir = repo_root / DATASET_DIRS[dataset_key]
                target_dir.mkdir(parents=True, exist_ok=True)
                zf.extractall(target_dir)
        archives_info.append(
            {
                "filename": zip_path.name,
                "dataset_key": dataset_key,
                "size_bytes": zip_path.stat().st_size,
                "uncompressed_bytes": total_uncompressed,
                "sha256": compute_sha256(zip_path),
                "entry_count": len(entry_names),
                "sample_entries": entry_names[:5],
            }
        )
    return archives_info


def audit_cricsheet_json(dataset_dir: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Audit Dataset A: Cricsheet JSON match files."""
    all_files = sorted(p for p in dataset_dir.iterdir() if p.is_file())
    json_files = [p for p in all_files if p.suffix.lower() == ".json"]
    non_json_files = [p.name for p in all_files if p.suffix.lower() != ".json"]

    parse_errors: list[dict[str, str]] = []
    match_id_counts: Counter[str] = Counter()
    season_raw_counts: Counter[str] = Counter()
    season_norm_counts: Counter[str] = Counter()
    info_key_counts: Counter[str] = Counter()
    info_missing: Counter[str] = Counter()
    data_versions: Counter[str] = Counter()
    teams: Counter[str] = Counter()
    venues: Counter[str] = Counter()
    venue_city_pairs: Counter[str] = Counter()
    cities: Counter[str] = Counter()
    dates_all: list[str] = []

    total_deliveries = 0
    regular_deliveries = 0
    super_over_deliveries = 0
    duplicate_delivery_slots = 0
    exact_duplicate_deliveries = 0
    missing_winners = 0
    tied_matches = 0
    no_result_matches = 0
    dls_matches = 0
    abandoned_or_other_outcomes: Counter[str] = Counter()
    invalid_records: list[dict[str, Any]] = []
    match_index: dict[str, dict[str, Any]] = {}

    tracked_info_fields = [
        "city",
        "venue",
        "dates",
        "season",
        "teams",
        "toss",
        "outcome",
        "player_of_match",
        "officials",
        "players",
        "registry",
        "event",
        "match_type",
        "gender",
    ]

    for json_path in json_files:
        match_id = json_path.stem
        match_id_counts[match_id] += 1
        try:
            with json_path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (json.JSONDecodeError, OSError) as exc:
            parse_errors.append({"file": json_path.name, "error": str(exc)})
            continue

        meta = payload.get("meta", {})
        info = payload.get("info", {})
        innings_list = payload.get("innings", [])

        data_versions[str(meta.get("data_version", "MISSING"))] += 1
        for key in info.keys():
            info_key_counts[key] += 1

        for field in tracked_info_fields:
            if field not in info or info[field] in (None, "", [], {}):
                info_missing[field] += 1

        raw_season = str(info.get("season", "")).strip()
        norm_season = normalize_season(raw_season)
        season_raw_counts[raw_season or "MISSING"] += 1
        season_norm_counts[norm_season] += 1

        match_dates = info.get("dates", [])
        first_date = str(match_dates[0]) if match_dates else ""
        if first_date:
            dates_all.append(first_date)

        match_teams = [str(t) for t in info.get("teams", [])]
        for t in match_teams:
            teams[t] += 1

        venue = str(info.get("venue", "")).strip()
        city = str(info.get("city", "")).strip()
        if venue:
            venues[venue] += 1
            venue_city_pairs[f"{venue} | {city or 'MISSING'}"] += 1
        if city:
            cities[city] += 1

        outcome = info.get("outcome", {}) or {}
        winner = outcome.get("winner")
        result = outcome.get("result")
        method = outcome.get("method")

        if method:
            dls_matches += 1
        if result == "tie":
            tied_matches += 1
        elif result == "no result":
            no_result_matches += 1
        elif result:
            abandoned_or_other_outcomes[str(result)] += 1

        if is_blank(winner):
            missing_winners += 1

        if len(match_teams) != 2:
            invalid_records.append(
                {"match_id": match_id, "issue": "expected_2_teams", "value": match_teams}
            )
        if not innings_list and result != "no result":
            invalid_records.append(
                {"match_id": match_id, "issue": "empty_innings_non_no_result", "value": result}
            )

        match_runs = 0
        match_deliv = 0
        match_so_deliv = 0
        seen_slots: set[tuple[Any, ...]] = set()
        seen_exact: set[str] = set()

        for inn_idx, inn in enumerate(innings_list):
            is_so = bool(inn.get("super_over", False))
            for over_obj in inn.get("overs", []):
                over_num = over_obj.get("over")
                for ball_idx, delivery in enumerate(over_obj.get("deliveries", [])):
                    match_deliv += 1
                    total_deliveries += 1
                    if is_so:
                        super_over_deliveries += 1
                        match_so_deliv += 1
                    else:
                        regular_deliveries += 1

                    runs_obj = delivery.get("runs", {})
                    match_runs += int(runs_obj.get("total", 0))

                    # Slot key uses innings index, over number, and ball sequence index.
                    slot_key = (inn_idx, over_num, ball_idx)
                    if slot_key in seen_slots:
                        duplicate_delivery_slots += 1
                    seen_slots.add(slot_key)

                    exact_sig = json.dumps(
                        [inn_idx, over_num, ball_idx, delivery],
                        sort_keys=True,
                        separators=(",", ":"),
                    )
                    if exact_sig in seen_exact:
                        exact_duplicate_deliveries += 1
                    seen_exact.add(exact_sig)

        match_index[match_id] = {
            "season_raw": raw_season,
            "season_norm": norm_season,
            "date": first_date,
            "teams": sorted(match_teams),
            "venue": venue,
            "city": city,
            "winner": str(winner).strip() if winner else "",
            "eliminator": str(outcome.get("eliminator", "")).strip(),
            "result": str(result).strip() if result else "",
            "method": str(method).strip() if method else "",
            "deliveries_total": match_deliv,
            "deliveries_super_over": match_so_deliv,
            "runs_total": match_runs,
        }

    duplicate_match_ids = {k: v for k, v in match_id_counts.items() if v > 1}
    total_size = sum(p.stat().st_size for p in all_files)

    summary = {
        "dataset_name": "Dataset A: Cricsheet JSON",
        "directory": str(dataset_dir.as_posix()),
        "total_files": len(all_files),
        "json_file_count": len(json_files),
        "non_json_files": non_json_files,
        "total_size_bytes": total_size,
        "parse_error_count": len(parse_errors),
        "parse_errors": parse_errors[:20],
        "data_versions": dict(sorted(data_versions.items())),
        "total_matches": len(match_index),
        "unique_match_ids": len(match_id_counts),
        "duplicate_match_ids": duplicate_match_ids,
        "total_deliveries": total_deliveries,
        "regular_deliveries": regular_deliveries,
        "super_over_deliveries": super_over_deliveries,
        "duplicate_delivery_slots": duplicate_delivery_slots,
        "exact_duplicate_deliveries": exact_duplicate_deliveries,
        "date_range": {
            "min": min(dates_all) if dates_all else None,
            "max": max(dates_all) if dates_all else None,
        },
        "unique_seasons_raw": len(season_raw_counts),
        "season_counts_raw": dict(sorted(season_raw_counts.items())),
        "season_counts_normalized": dict(sorted(season_norm_counts.items())),
        "info_keys_presence": dict(sorted(info_key_counts.items())),
        "info_missing_counts": dict(sorted(info_missing.items())),
        "unique_team_count": len(teams),
        "teams": dict(sorted(teams.items())),
        "unique_venue_count": len(venues),
        "unique_city_count": len(cities),
        "venues": dict(sorted(venues.items())),
        "venue_city_pairs_count": len(venue_city_pairs),
        "missing_winners": missing_winners,
        "tied_matches": tied_matches,
        "no_result_matches": no_result_matches,
        "dls_matches": dls_matches,
        "other_outcomes": dict(abandoned_or_other_outcomes),
        "invalid_record_count": len(invalid_records),
        "invalid_records": invalid_records[:20],
    }
    return summary, match_index


def profile_csv_file(
    csv_path: Path,
    match_id_col: str = "match_id",
    season_col: str | None = "season",
    delivery_key_cols: list[str] | None = None,
    row_hook: Any = None,
) -> dict[str, Any]:
    """Stream-profile a CSV file for schema, types, missingness, and duplicates."""
    type_counts: dict[str, Counter[str]] = defaultdict(Counter)
    blank_counts: Counter[str] = Counter()
    sentinel_counts: Counter[str] = Counter()
    match_ids: Counter[str] = Counter()
    season_raw_counts: Counter[str] = Counter()
    season_norm_counts: Counter[str] = Counter()

    seen_rows: set[tuple[str, ...]] = set()
    duplicate_rows = 0
    seen_delivery_keys: set[tuple[str, ...]] = set()
    duplicate_delivery_keys = 0
    total_rows = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        headers = next(reader)
        col_idx = {h: i for i, h in enumerate(headers)}
        dk_indices = [col_idx[c] for c in (delivery_key_cols or []) if c in col_idx]
        mid_i = col_idx.get(match_id_col)
        sea_i = col_idx.get(season_col) if season_col else None

        for row in reader:
            total_rows += 1
            row_tuple = tuple(row)
            if row_tuple in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(row_tuple)

            if dk_indices:
                dk = tuple(row[i] if i < len(row) else "" for i in dk_indices)
                if dk in seen_delivery_keys:
                    duplicate_delivery_keys += 1
                else:
                    seen_delivery_keys.add(dk)

            if mid_i is not None and mid_i < len(row):
                match_ids[row[mid_i].strip()] += 1

            if sea_i is not None and sea_i < len(row):
                raw_s = row[sea_i].strip() or "MISSING"
                season_raw_counts[raw_s] += 1
                season_norm_counts[normalize_season(raw_s)] += 1

            for i, col in enumerate(headers):
                val = row[i] if i < len(row) else ""
                if is_blank(val):
                    blank_counts[col] += 1
                elif is_sentinel_missing(val):
                    sentinel_counts[col] += 1
                type_counts[col][infer_value_type(val)] += 1

            if row_hook is not None:
                row_hook(col_idx, row)

    columns_schema = [
        {
            "column": col,
            "inferred_type": resolve_column_type(type_counts[col]),
            "blank_missing": blank_counts[col],
            "sentinel_missing": sentinel_counts[col],
            "total_missing": blank_counts[col] + sentinel_counts[col],
            "missing_pct": round(((blank_counts[col] + sentinel_counts[col]) / total_rows) * 100, 2)
            if total_rows
            else 0.0,
        }
        for col in headers
    ]

    return {
        "file": csv_path.name,
        "size_bytes": csv_path.stat().st_size,
        "total_rows": total_rows,
        "column_count": len(headers),
        "columns": headers,
        "schema": columns_schema,
        "unique_match_ids": len(match_ids),
        "duplicate_rows": duplicate_rows,
        "duplicate_delivery_keys": duplicate_delivery_keys if dk_indices else None,
        "delivery_key_cols": delivery_key_cols if dk_indices else None,
        "match_id_counts": match_ids,
        "season_raw_counts": season_raw_counts,
        "season_norm_counts": season_norm_counts,
    }


def audit_csv_bundle(dataset_dir: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Audit Dataset B: ipl_match_info_data.csv and ipl_match_ball_by_ball_data.csv."""
    info_path = dataset_dir / "ipl_match_info_data.csv"
    bbb_path = dataset_dir / "ipl_match_ball_by_ball_data.csv"

    teams: Counter[str] = Counter()
    venues: Counter[str] = Counter()
    dates_all: list[str] = []
    missing_winners = 0
    tied_matches = 0
    no_result_matches = 0
    dls_matches = 0
    match_index: dict[str, dict[str, Any]] = {}

    def info_hook(col_idx: dict[str, int], row: list[str]) -> None:
        nonlocal missing_winners, tied_matches, no_result_matches, dls_matches
        mid = row[col_idx["match_id"]].strip()
        raw_s = row[col_idx["season"]].strip()
        norm_s = normalize_season(raw_s)
        dt = row[col_idx["date"]].strip()
        if dt:
            dates_all.append(dt)
        t1 = row[col_idx["team1"]].strip()
        t2 = row[col_idx["team2"]].strip()
        for t in (t1, t2):
            if t:
                teams[t] += 1
        venue = row[col_idx["venue"]].strip()
        if venue:
            venues[venue] += 1
        winner = row[col_idx["winner"]].strip()
        outcome = row[col_idx["outcome"]].strip()
        result_type = row[col_idx["result_type"]].strip()
        method = row[col_idx["method"]].strip()
        eliminator = row[col_idx["eliminator"]].strip()

        if is_blank(winner):
            missing_winners += 1
        if outcome.lower() == "tie" or result_type.lower() == "tie":
            tied_matches += 1
        if outcome.lower() == "no result" or result_type.lower() == "no result":
            no_result_matches += 1
        if method and not is_sentinel_missing(method):
            dls_matches += 1

        match_index[mid] = {
            "season_raw": raw_s,
            "season_norm": norm_s,
            "date": dt,
            "teams": sorted([t1, t2]),
            "venue": venue,
            "city": row[col_idx["city"]].strip(),
            "winner": winner,
            "eliminator": eliminator,
            "outcome": outcome,
            "method": method,
            "deliveries_total": 0,
            "runs_total": 0,
        }

    info_prof = profile_csv_file(info_path, match_id_col="match_id", season_col="season", row_hook=info_hook)

    bbb_runs_by_match: Counter[str] = Counter()
    bbb_deliv_by_match: Counter[str] = Counter()
    bbb_innings_vals: Counter[str] = Counter()

    def bbb_hook(col_idx: dict[str, int], row: list[str]) -> None:
        mid = row[col_idx["match_id"]].strip()
        inn = row[col_idx["innings"]].strip()
        bbb_innings_vals[inn] += 1
        bbb_deliv_by_match[mid] += 1
        try:
            r_bat = int(row[col_idx["runs_off_bat"]] or 0)
            r_ext = int(row[col_idx["extras"]] or 0)
            bbb_runs_by_match[mid] += r_bat + r_ext
        except ValueError:
            pass

    bbb_prof = profile_csv_file(
        bbb_path,
        match_id_col="match_id",
        season_col="season",
        delivery_key_cols=["match_id", "innings", "over", "ball_in_over"],
        row_hook=bbb_hook,
    )

    for mid, mdata in match_index.items():
        mdata["deliveries_total"] = bbb_deliv_by_match.get(mid, 0)
        mdata["runs_total"] = bbb_runs_by_match.get(mid, 0)

    info_mids = set(info_prof["match_id_counts"].keys())
    bbb_mids = set(bbb_prof["match_id_counts"].keys())
    dup_info_mids = {k: v for k, v in info_prof["match_id_counts"].items() if v > 1}

    all_files = sorted(p for p in dataset_dir.iterdir() if p.is_file())
    summary = {
        "dataset_name": "Dataset B: IPL CSV Bundle",
        "directory": str(dataset_dir.as_posix()),
        "total_files": len(all_files),
        "total_size_bytes": sum(p.stat().st_size for p in all_files),
        "match_info_csv": {
            k: v
            for k, v in info_prof.items()
            if k not in {"match_id_counts", "season_raw_counts", "season_norm_counts"}
        },
        "ball_by_ball_csv": {
            k: v
            for k, v in bbb_prof.items()
            if k not in {"match_id_counts", "season_raw_counts", "season_norm_counts"}
        },
        "innings_distribution": dict(sorted(bbb_innings_vals.items())),
        "duplicate_match_ids_in_info": dup_info_mids,
        "info_only_match_ids": sorted(info_mids - bbb_mids),
        "bbb_only_match_ids": sorted(bbb_mids - info_mids),
        "date_range": {
            "min": min(dates_all) if dates_all else None,
            "max": max(dates_all) if dates_all else None,
        },
        "unique_seasons_raw": len(info_prof["season_raw_counts"]),
        "season_counts_raw": dict(sorted(info_prof["season_raw_counts"].items())),
        "season_counts_normalized": dict(sorted(info_prof["season_norm_counts"].items())),
        "unique_team_count": len(teams),
        "teams": dict(sorted(teams.items())),
        "unique_venue_count": len(venues),
        "venues": dict(sorted(venues.items())),
        "missing_winners": missing_winners,
        "tied_matches": tied_matches,
        "no_result_matches": no_result_matches,
        "dls_matches": dls_matches,
    }
    return summary, match_index


def audit_extended_csv(dataset_dir: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Audit Dataset C: Extended IPL CSV (IPL.csv)."""
    csv_path = dataset_dir / "IPL.csv"
    match_index: dict[str, dict[str, Any]] = {}
    innings_vals: Counter[str] = Counter()
    teams: Counter[str] = Counter()
    venues: Counter[str] = Counter()
    dates_all: list[str] = []

    def ext_hook(col_idx: dict[str, int], row: list[str]) -> None:
        mid = row[col_idx["match_id"]].strip()
        inn = row[col_idx["innings"]].strip()
        innings_vals[inn] += 1
        try:
            r_tot = int(row[col_idx["runs_total"]] or 0)
        except ValueError:
            r_tot = 0

        if mid not in match_index:
            raw_s = row[col_idx["season"]].strip()
            dt = row[col_idx["date"]].strip()
            if dt:
                dates_all.append(dt)
            t_bat = row[col_idx["batting_team"]].strip()
            t_bowl = row[col_idx["bowling_team"]].strip()
            venue = row[col_idx["venue"]].strip()
            winner = row[col_idx["match_won_by"]].strip()
            so_winner = row[col_idx["superover_winner"]].strip()
            result_type = row[col_idx["result_type"]].strip()
            method = row[col_idx["method"]].strip()
            match_index[mid] = {
                "season_raw": raw_s,
                "season_norm": normalize_season(raw_s),
                "date": dt,
                "teams": {t_bat, t_bowl} - {""},
                "venue": venue,
                "city": row[col_idx["city"]].strip(),
                "winner": "" if is_sentinel_missing(winner) else winner,
                "superover_winner": "" if is_sentinel_missing(so_winner) else so_winner,
                "result_type": "" if is_sentinel_missing(result_type) else result_type,
                "method": "" if is_sentinel_missing(method) else method,
                "deliveries_total": 0,
                "runs_total": 0,
            }
        else:
            match_index[mid]["teams"].add(row[col_idx["batting_team"]].strip())
            match_index[mid]["teams"].add(row[col_idx["bowling_team"]].strip())
            match_index[mid]["teams"].discard("")

        match_index[mid]["deliveries_total"] += 1
        match_index[mid]["runs_total"] += r_tot

    prof = profile_csv_file(
        csv_path,
        match_id_col="match_id",
        season_col="season",
        delivery_key_cols=["match_id", "innings", "over", "ball"],
        row_hook=ext_hook,
    )

    missing_winners = 0
    tied_matches = 0
    no_result_matches = 0
    dls_matches = 0
    season_match_raw: Counter[str] = Counter()
    season_match_norm: Counter[str] = Counter()

    for mdata in match_index.values():
        mdata["teams"] = sorted(mdata["teams"])
        for t in mdata["teams"]:
            teams[t] += 1
        if mdata["venue"]:
            venues[mdata["venue"]] += 1
        season_match_raw[mdata["season_raw"] or "MISSING"] += 1
        season_match_norm[mdata["season_norm"]] += 1
        if is_blank(mdata["winner"]):
            missing_winners += 1
        if mdata["result_type"].lower() == "tie" or not is_blank(mdata["superover_winner"]):
            tied_matches += 1
        if mdata["result_type"].lower() == "no result":
            no_result_matches += 1
        if not is_blank(mdata["method"]):
            dls_matches += 1

    all_files = sorted(p for p in dataset_dir.iterdir() if p.is_file())
    summary = {
        "dataset_name": "Dataset C: Extended IPL CSV",
        "directory": str(dataset_dir.as_posix()),
        "total_files": len(all_files),
        "total_size_bytes": sum(p.stat().st_size for p in all_files),
        "ipl_csv": {
            k: v
            for k, v in prof.items()
            if k not in {"match_id_counts", "season_raw_counts", "season_norm_counts"}
        },
        "innings_distribution": dict(sorted(innings_vals.items())),
        "total_matches": len(match_index),
        "unique_match_ids": len(match_index),
        "date_range": {
            "min": min(dates_all) if dates_all else None,
            "max": max(dates_all) if dates_all else None,
        },
        "unique_seasons_raw": len(season_match_raw),
        "season_counts_raw": dict(sorted(season_match_raw.items())),
        "season_counts_normalized": dict(sorted(season_match_norm.items())),
        "unique_team_count": len(teams),
        "teams": dict(sorted(teams.items())),
        "unique_venue_count": len(venues),
        "venues": dict(sorted(venues.items())),
        "missing_winners": missing_winners,
        "tied_matches": tied_matches,
        "no_result_matches": no_result_matches,
        "dls_matches": dls_matches,
    }
    return summary, match_index


def compare_datasets(
    idx_a: dict[str, dict[str, Any]],
    idx_b: dict[str, dict[str, Any]],
    idx_c: dict[str, dict[str, Any]],
    sum_a: dict[str, Any],
    sum_b: dict[str, Any],
    sum_c: dict[str, Any],
) -> dict[str, Any]:
    """Compare match IDs, seasons, deliveries, and core fields across A, B, and C."""
    set_a, set_b, set_c = set(idx_a), set(idx_b), set(idx_c)
    common_all = sorted(set_a & set_b & set_c)

    def summarize_diffs(left: dict[str, Any], right: dict[str, Any], left_name: str, right_name: str) -> dict[str, Any]:
        shared = sorted(set(left) & set(right))
        winner_diff = []
        venue_diff = []
        runs_diff = []
        deliv_diff = []
        season_diff = []
        for mid in shared:
            l, r = left[mid], right[mid]
            if l["winner"] != r["winner"]:
                winner_diff.append({"match_id": mid, left_name: l["winner"], right_name: r["winner"]})
            if l["venue"] != r["venue"]:
                venue_diff.append({"match_id": mid, left_name: l["venue"], right_name: r["venue"]})
            if l["runs_total"] != r["runs_total"]:
                runs_diff.append({"match_id": mid, left_name: l["runs_total"], right_name: r["runs_total"]})
            if l["deliveries_total"] != r["deliveries_total"]:
                deliv_diff.append({"match_id": mid, left_name: l["deliveries_total"], right_name: r["deliveries_total"]})
            if l["season_norm"] != r["season_norm"]:
                season_diff.append({"match_id": mid, left_name: l["season_norm"], right_name: r["season_norm"]})
        return {
            "shared_matches": len(shared),
            "winner_mismatch_count": len(winner_diff),
            "winner_mismatches_sample": winner_diff[:10],
            "venue_mismatch_count": len(venue_diff),
            "venue_mismatches_sample": venue_diff[:10],
            "runs_mismatch_count": len(runs_diff),
            "runs_mismatches_sample": runs_diff[:10],
            "deliveries_mismatch_count": len(deliv_diff),
            "deliveries_mismatches_sample": deliv_diff[:10],
            "season_mismatch_count": len(season_diff),
            "season_mismatches_sample": season_diff[:10],
        }

    all_seasons = sorted(
        set(sum_a["season_counts_normalized"])
        | set(sum_b["season_counts_normalized"])
        | set(sum_c["season_counts_normalized"])
    )
    season_comparison = {
        s: {
            "dataset_a_cricsheet": sum_a["season_counts_normalized"].get(s, 0),
            "dataset_b_csv_bundle": sum_b["season_counts_normalized"].get(s, 0),
            "dataset_c_extended_csv": sum_c["season_counts_normalized"].get(s, 0),
        }
        for s in all_seasons
    }

    cols_b_all = set(sum_b["match_info_csv"]["columns"]) | set(sum_b["ball_by_ball_csv"]["columns"])
    cols_c = set(sum_c["ipl_csv"]["columns"])

    return {
        "match_id_overlap": {
            "dataset_a_count": len(set_a),
            "dataset_b_count": len(set_b),
            "dataset_c_count": len(set_c),
            "intersection_all_three": len(common_all),
            "a_only": sorted(set_a - set_b - set_c),
            "b_only": sorted(set_b - set_a - set_c),
            "c_only": sorted(set_c - set_a - set_b),
            "a_minus_b": sorted(set_a - set_b),
            "b_minus_a": sorted(set_b - set_a),
            "a_minus_c": sorted(set_a - set_c),
            "c_minus_a": sorted(set_c - set_a),
            "b_minus_c": sorted(set_b - set_c),
            "c_minus_b": sorted(set_c - set_b),
        },
        "season_comparison_normalized": season_comparison,
        "delivery_counts": {
            "dataset_a_total": sum_a["total_deliveries"],
            "dataset_a_regular": sum_a["regular_deliveries"],
            "dataset_a_super_over": sum_a["super_over_deliveries"],
            "dataset_b_total": sum_b["ball_by_ball_csv"]["total_rows"],
            "dataset_c_total": sum_c["ipl_csv"]["total_rows"],
        },
        "consistency_a_vs_b": summarize_diffs(idx_a, idx_b, "A", "B"),
        "consistency_a_vs_c": summarize_diffs(idx_a, idx_c, "A", "C"),
        "consistency_b_vs_c": summarize_diffs(idx_b, idx_c, "B", "C"),
        "extended_csv_extra_columns_vs_bundle": sorted(cols_c - cols_b_all),
    }


def format_mb(num_bytes: int) -> str:
    """Format byte count as MB with two decimal places."""
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def build_markdown_report(audit: dict[str, Any]) -> str:
    """Generate a comprehensive human-readable Markdown audit report."""
    a = audit["datasets"]["cricsheet_json"]
    b = audit["datasets"]["ipl_csv_bundle"]
    c = audit["datasets"]["ipl_extended_csv"]
    comp = audit["comparison"]
    ov = comp["match_id_overlap"]

    lines: list[str] = [
        "# IPL 2027 PREDICTOR — Phase 0 Comprehensive Dataset Audit",
        "",
        f"- **Generated (UTC):** `{audit['generated_at_utc']}`",
        f"- **Audit Script:** `scripts/audit_datasets.py` (Python stdlib, reproducible)",
        f"- **Repository Root:** relative (no hardcoded local paths)",
        "",
        "---",
        "",
        "## 1. Original ZIP Archives & Integrity (SHA-256)",
        "",
        "| Archive Filename | Mapped Dataset | Compressed Size | Uncompressed Size | Entries | SHA-256 |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]

    for arch in audit["archives"]:
        lines.append(
            f"| `{arch['filename']}` | `{arch['dataset_key']}` | {format_mb(arch['size_bytes'])} "
            f"| {format_mb(arch['uncompressed_bytes'])} | {arch['entry_count']} | `{arch['sha256']}` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. High-Level Dataset Summary",
            "",
            "| Metric | Dataset A (Cricsheet JSON) | Dataset B (IPL CSV Bundle) | Dataset C (Extended IPL CSV) |",
            "| --- | ---: | ---: | ---: |",
            f"| Directory | `{a['directory']}` | `{b['directory']}` | `{c['directory']}` |",
            f"| Extracted files | {a['total_files']} ({a['json_file_count']} JSON, {len(a['non_json_files'])} other) | {b['total_files']} CSV | {c['total_files']} CSV |",
            f"| Uncompressed size | {format_mb(a['total_size_bytes'])} | {format_mb(b['total_size_bytes'])} | {format_mb(c['total_size_bytes'])} |",
            f"| Total matches | {a['total_matches']} | {b['match_info_csv']['total_rows']} | {c['total_matches']} |",
            f"| Unique match IDs | {a['unique_match_ids']} | {b['match_info_csv']['unique_match_ids']} | {c['unique_match_ids']} |",
            f"| Total deliveries | {a['total_deliveries']:,} ({a['regular_deliveries']:,} reg + {a['super_over_deliveries']:,} SO) | {b['ball_by_ball_csv']['total_rows']:,} | {c['ipl_csv']['total_rows']:,} |",
            f"| Columns / schema | Nested JSON (v{', '.join(a['data_versions'].keys())}) | {b['match_info_csv']['column_count']} (info) + {b['ball_by_ball_csv']['column_count']} (bbb) | {c['ipl_csv']['column_count']} |",
            f"| Date range | {a['date_range']['min']} to {a['date_range']['max']} | {b['date_range']['min']} to {b['date_range']['max']} | {c['date_range']['min']} to {c['date_range']['max']} |",
            f"| Unique raw seasons | {a['unique_seasons_raw']} | {b['unique_seasons_raw']} | {c['unique_seasons_raw']} |",
            f"| Unique team names | {a['unique_team_count']} | {b['unique_team_count']} | {c['unique_team_count']} |",
            f"| Unique venues | {a['unique_venue_count']} | {b['unique_venue_count']} | {c['unique_venue_count']} |",
            f"| Missing winners | {a['missing_winners']} | {b['missing_winners']} | {c['missing_winners']} |",
            f"| Tied matches | {a['tied_matches']} | {b['tied_matches']} | {c['tied_matches']} |",
            f"| No-result matches | {a['no_result_matches']} | {b['no_result_matches']} | {c['no_result_matches']} |",
            f"| DLS / method matches | {a['dls_matches']} | {b['dls_matches']} | {c['dls_matches']} |",
            "",
            "---",
            "",
            "## 3. Match ID Overlap & Cross-Dataset Consistency",
            "",
            f"- **Intersection across all three datasets:** `{ov['intersection_all_three']}` matches",
            f"- **Dataset A only:** {len(ov['a_only'])} {ov['a_only'][:10]}",
            f"- **Dataset B only:** {len(ov['b_only'])} {ov['b_only'][:10]}",
            f"- **Dataset C only:** {len(ov['c_only'])} {ov['c_only'][:10]}",
            f"- **A minus B:** {len(ov['a_minus_b'])} | **B minus A:** {len(ov['b_minus_a'])}",
            f"- **A minus C:** {len(ov['a_minus_c'])} | **C minus A:** {len(ov['c_minus_a'])}",
            f"- **B minus C:** {len(ov['b_minus_c'])} | **C minus B:** {len(ov['c_minus_b'])}",
            "",
            "| Comparison Pair | Shared Matches | Season Mismatches | Winner Mismatches | Venue Mismatches | Runs Mismatches | Delivery Count Mismatches |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for label, key in [
        ("A (JSON) vs B (CSV Bundle)", "consistency_a_vs_b"),
        ("A (JSON) vs C (Extended CSV)", "consistency_a_vs_c"),
        ("B (CSV Bundle) vs C (Extended CSV)", "consistency_b_vs_c"),
    ]:
        d = comp[key]
        lines.append(
            f"| {label} | {d['shared_matches']} | {d['season_mismatch_count']} | {d['winner_mismatch_count']} "
            f"| {d['venue_mismatch_count']} | {d['runs_mismatch_count']} | {d['deliveries_mismatch_count']} |"
        )

    lines.extend(
        [
            "",
            "> **Note on Venue Mismatches:** Dataset B (`ipl_match_info_data.csv`) often appends `, City` to the venue name (e.g., `M Chinnaswamy Stadium, Bangalore`), whereas Datasets A and C store `venue` and `city` separately.",
            "",
            "---",
            "",
            "## 4. Season-Wise Match Counts (Normalized Year)",
            "",
            "| Season | Dataset A (JSON) | Dataset B (CSV Bundle) | Dataset C (Extended CSV) |",
            "| --- | ---: | ---: | ---: |",
        ]
    )

    for s, counts in comp["season_comparison_normalized"].items():
        lines.append(
            f"| {s} | {counts['dataset_a_cricsheet']} | {counts['dataset_b_csv_bundle']} | {counts['dataset_c_extended_csv']} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Duplicates, Missing Values & Validation Findings",
            "",
            "### Dataset A: Cricsheet JSON",
            f"- Non-JSON files: `{a['non_json_files']}`",
            f"- Parse errors: `{a['parse_error_count']}`",
            f"- Duplicate match IDs: `{len(a['duplicate_match_ids'])}`",
            f"- Duplicate delivery slots `(innings_idx, over, ball_idx)`: `{a['duplicate_delivery_slots']}`",
            f"- Exact duplicate deliveries: `{a['exact_duplicate_deliveries']}`",
            f"- Invalid records flagged: `{a['invalid_record_count']}`",
            "- Missing `info` fields:",
        ]
    )
    for field, cnt in a["info_missing_counts"].items():
        lines.append(f"  - `{field}`: {cnt}")

    lines.extend(
        [
            "",
            "### Dataset B: IPL CSV Bundle",
            f"- `ipl_match_info_data.csv` duplicate rows: `{b['match_info_csv']['duplicate_rows']}`",
            f"- `ipl_match_info_data.csv` duplicate match IDs: `{len(b['duplicate_match_ids_in_info'])}`",
            f"- `ipl_match_ball_by_ball_data.csv` duplicate rows: `{b['ball_by_ball_csv']['duplicate_rows']}`",
            f"- `ipl_match_ball_by_ball_data.csv` duplicate `(match_id, innings, over, ball_in_over)` keys: `{b['ball_by_ball_csv']['duplicate_delivery_keys']}` *(Note: wides/no-balls can share the same over/ball number before re-bowling)*",
            f"- Innings distribution: `{b['innings_distribution']}`",
            f"- Info-only match IDs (no ball-by-ball rows): `{b['info_only_match_ids']}`",
            f"- Ball-by-ball-only match IDs (no info row): `{b['bbb_only_match_ids']}`",
            "",
            "### Dataset C: Extended IPL CSV (`IPL.csv`)",
            f"- Duplicate full rows: `{c['ipl_csv']['duplicate_rows']}`",
            f"- Duplicate `(match_id, innings, over, ball)` keys: `{c['ipl_csv']['duplicate_delivery_keys']}` *(Note: extras/re-bowled deliveries can legitimately repeat `ball` within an over)*",
            f"- Innings distribution: `{c['innings_distribution']}`",
            "- Columns with missing values (blank or sentinel `NA`/`Unknown` > 0%):",
        ]
    )
    for col_info in c["ipl_csv"]["schema"]:
        if col_info["total_missing"] > 0:
            lines.append(
                f"  - `{col_info['column']}` ({col_info['inferred_type']}): "
                f"{col_info['blank_missing']:,} blank + {col_info['sentinel_missing']:,} sentinel "
                f"({col_info['missing_pct']}%)"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. Team Name Inconsistencies (Canonicalization Required in Phase 1)",
            "",
            "| Team Name (Raw in Dataset A) | Appearances | Note |",
            "| --- | ---: | --- |",
        ]
    )
    for team, count in a["teams"].items():
        note = FRANCHISE_NOTES.get(team, "Active / consistent")
        lines.append(f"| `{team}` | {count} | {note} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 7. Extra Columns in Dataset C vs Dataset B",
            "",
            f"Dataset C (`IPL.csv`) contains **{len(comp['extended_csv_extra_columns_vs_bundle'])}** columns not present in Dataset B:",
            "",
            ", ".join(f"`{col}`" for col in comp["extended_csv_extra_columns_vs_bundle"]),
            "",
            "Notable analytical additions include: `bat_pos`, `non_striker_pos`, `valid_ball`, `runs_bowler`, `runs_target`, `review_batter`/`review_decision`/`umpires_call` (DRS), `team_runs`, `team_balls`, `team_wicket`, `batter_runs`, `batter_balls`, `bowler_wicket`, `batting_partners`, `striker_out`, `new_batter`/`next_batter`, and `superover_winner`.",
            "",
            "---",
            "",
            "## 8. Primary Dataset Recommendation",
            "",
            "1. **Primary Source of Truth — Dataset A (`data/raw/cricsheet_json/`):**",
            "   - Official upstream Cricsheet JSON (versions 1.0.0 / 1.1.0), exact match-level hierarchy, zero CSV sentinel ambiguity (`'NA'`/`'Unknown'`), clean separation of `super_over` innings, explicit player `registry` IDs, officials, and outcome metadata.",
            "2. **Supplementary Analytics Table — Dataset C (`data/raw/ipl_extended_csv/IPL.csv`):**",
            "   - Rich pre-computed cumulative delivery state (`team_runs`, `team_wicket`, `batter_runs`, `batter_balls`, `bat_pos`, `runs_target`, DRS fields) useful for verification and feature cross-checking once parsed carefully for sentinel strings.",
            "3. **Cross-Verification Source — Dataset B (`data/raw/ipl_csv_bundle/`):**",
            "   - Useful lightweight tabular cross-check with `striker_id`/`non_striker_id`/`bowler_id` Cricsheet registry hashes and flat `ipl_match_info_data.csv`.",
            "",
            "**Rule:** Never concatenate A, B, and C — they represent the same historical IPL matches. Use Dataset A as canonical and join only verified supplementary fields by `match_id`.",
            "",
            "---",
            "",
            "## 9. Machine Learning Data Quality & Leakage Analysis",
            "",
            "### A. Pre-Match Prediction Features (SAFE before match start)",
            "- Historical team strength (rolling Elo / Glicko / win rate up to `t - 1`).",
            "- Recent team form (last 5 / 10 matches strictly before `date`).",
            "- Historical batting & bowling strength (run rate, strike rate, economy, wicket rate, powerplay/death splits prior to match).",
            "- Player consistency & form metrics computed exclusively from prior matches.",
            "- Venue historical bias (average first-innings score, chase win %, spin/pace wicket ratios prior to match).",
            "- Head-to-head statistics (strictly prior meetings, accounting for franchise renames).",
            "- Confirmed squad composition / playing XI strength prior to match.",
            "",
            "### B. In-Match Prediction Features (ONLY for live win-probability models)",
            "- Current score, overs completed, balls remaining, wickets lost.",
            "- Required run rate vs current run rate, target score.",
            "- Current batter and bowler prior statistics and live match figures.",
            "",
            "### C. Post-Match Information (STRICTLY FORBIDDEN in pre-match features)",
            "- `winner` / `match_won_by` (target variable only).",
            "- `win_outcome`, `winner_runs`, `winner_wickets`, `result_type`, `superover_winner`.",
            "- `player_of_match`.",
            "- Final innings totals, final wicket counts, or full-match aggregates (`team_runs` at end of innings).",
            "- Future season stats, end-of-season points table rankings, or playoff qualification flags.",
            "",
            "### Recommended Chronological Validation Strategy",
            "- **Strict chronological split by season** (never random K-fold across matches/seasons).",
            "- Recommended expanding-window evaluation (e.g., train on 2008–2021 → validate 2022; train 2008–2022 → validate 2023; train 2008–2023 → validate 2024; train 2008–2024 → validate 2025; final holdout test: **2026**).",
            "- Recompute all encoders, Elo ratings, scalers, and rolling aggregations **strictly within each training window** to eliminate temporal leakage.",
            "",
            "---",
            "",
            "## 10. Additional Data Required for IPL 2027 Prediction",
            "",
            "The current archives cover historical IPL matches through the end of the 2026 season (`" + str(a["date_range"]["max"]) + "`). To generate accurate IPL 2027 tournament winner probabilities, later phases will need:",
            "1. **IPL 2027 confirmed squads & auction/retention outcomes** (players traded, released, retained, bought).",
            "2. **Injury, availability, and workload updates** (national duty conflicts, withdrawals).",
            "3. **IPL 2027 schedule, venues, and format** (home/away balance, playoff structure).",
            "4. **Recent non-IPL T20 form (optional external data)** (T20Is, domestic T20 leagues between May 2026 and March 2027).",
            "5. **Franchise rename & venue canonicalization mapping tables** (created in Phase 1).",
            "",
        ]
    )

    return "\n".join(lines)


def run_audit(repo_root: Path, output_dir: Path, extract: bool = False) -> dict[str, Any]:
    """Execute the full Phase 0 audit and write JSON + Markdown reports."""
    archives = inspect_archives(repo_root, extract=extract)
    sum_a, idx_a = audit_cricsheet_json(repo_root / DATASET_DIRS["cricsheet_json"])
    sum_b, idx_b = audit_csv_bundle(repo_root / DATASET_DIRS["ipl_csv_bundle"])
    sum_c, idx_c = audit_extended_csv(repo_root / DATASET_DIRS["ipl_extended_csv"])
    comparison = compare_datasets(idx_a, idx_b, idx_c, sum_a, sum_b, sum_c)

    audit: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "archives": archives,
        "datasets": {
            "cricsheet_json": sum_a,
            "ipl_csv_bundle": sum_b,
            "ipl_extended_csv": sum_c,
        },
        "comparison": comparison,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "dataset_audit.json"
    md_path = output_dir / "dataset_audit.md"
    json_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    md_path.write_text(build_markdown_report(audit), encoding="utf-8")
    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit IPL 2027 PREDICTOR raw datasets.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for audit reports (defaults to <root>/reports).",
    )
    parser.add_argument(
        "--extract",
        action="store_true",
        help="Extract root ZIP archives into data/raw/ before auditing.",
    )
    args = parser.parse_args()
    repo_root = args.root.resolve()
    output_dir = (args.output_dir or (repo_root / "reports")).resolve()

    audit = run_audit(repo_root=repo_root, output_dir=output_dir, extract=args.extract)
    ov = audit["comparison"]["match_id_overlap"]
    print(f"Audit complete. Reports written to {output_dir}")
    print(
        f"Match IDs — A: {ov['dataset_a_count']}, B: {ov['dataset_b_count']}, "
        f"C: {ov['dataset_c_count']}, Intersection: {ov['intersection_all_three']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
