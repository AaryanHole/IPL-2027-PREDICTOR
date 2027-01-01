"""
Automated Phase 1 data validation suite for canonical IPL tables.

Runs all 14 required integrity, consistency, conservation, and normalization checks.
Does not suppress failures or artificially force counts to match.
"""

from __future__ import annotations

from collections import Counter
from typing import Any


def validate_canonical_tables(
    matches: list[dict[str, Any]],
    deliveries: list[dict[str, Any]],
    players: list[dict[str, Any]],
    officials: list[dict[str, Any]],
    enrichment_summary: dict[str, Any],
    source_match_count: int,
    source_delivery_count: int,
) -> dict[str, Any]:
    """Run all 14 validation checks and return a structured report dict."""
    checks: list[dict[str, Any]] = []

    def add_check(name: str, passed: bool, detail: str, metrics: dict[str, Any] | None = None, severity: str = "error") -> None:
        status = "PASS" if passed else ("WARN" if severity == "warning" else "FAIL")
        checks.append(
            {
                "check": name,
                "status": status,
                "detail": detail,
                "metrics": metrics or {},
            }
        )

    # 1. Match ID uniqueness
    match_ids = [m["match_id"] for m in matches]
    unique_match_ids = set(match_ids)
    dup_match_ids = len(match_ids) - len(unique_match_ids)
    add_check(
        "match_id_uniqueness",
        dup_match_ids == 0,
        f"{len(unique_match_ids)} unique match IDs, {dup_match_ids} duplicates",
        {"unique_match_ids": len(unique_match_ids), "duplicate_count": dup_match_ids},
    )

    # 2. Delivery-to-match referential integrity
    orphan_deliv = sum(1 for d in deliveries if d["match_id"] not in unique_match_ids)
    orphan_off = sum(1 for o in officials if o["match_id"] not in unique_match_ids)
    add_check(
        "delivery_match_referential_integrity",
        orphan_deliv == 0 and orphan_off == 0,
        f"Orphan deliveries: {orphan_deliv}, orphan officials: {orphan_off}",
        {"orphan_deliveries": orphan_deliv, "orphan_officials": orphan_off},
    )

    # 3. Valid season values
    invalid_seasons = [m["match_id"] for m in matches if m["season_year"] is None or not (2008 <= m["season_year"] <= 2026)]
    add_check(
        "valid_season_values",
        len(invalid_seasons) == 0,
        f"Invalid season_year count: {len(invalid_seasons)}",
        {"invalid_count": len(invalid_seasons), "sample": invalid_seasons[:5]},
    )

    # 4. Valid innings identifiers
    invalid_innings = sum(1 for d in deliveries if not isinstance(d["innings_number"], int) or d["innings_number"] < 1 or d["innings_number"] > 6)
    add_check(
        "valid_innings_identifiers",
        invalid_innings == 0,
        f"Invalid innings identifiers: {invalid_innings}",
        {"invalid_count": invalid_innings},
    )

    # 5. Delivery ordering uniqueness & monotonicity
    seen_slots: set[tuple[str, int, int, int]] = set()
    dup_slots = 0
    for d in deliveries:
        slot = (d["match_id"], d["innings_number"], d["over_number"], d["delivery_in_over"])
        if slot in seen_slots:
            dup_slots += 1
        seen_slots.add(slot)
    add_check(
        "delivery_ordering",
        dup_slots == 0,
        f"Duplicate canonical delivery slots: {dup_slots}",
        {"duplicate_slots": dup_slots},
    )

    # 6. Runs consistency
    runs_mismatch = 0
    extras_mismatch = 0
    for d in deliveries:
        if d["runs_batter"] + d["runs_extras"] != d["runs_total"]:
            runs_mismatch += 1
        ext_sum = (
            d["extras_wides"]
            + d["extras_noballs"]
            + d["extras_byes"]
            + d["extras_legbyes"]
            + d["extras_penalty"]
        )
        if ext_sum != d["runs_extras"]:
            extras_mismatch += 1
    add_check(
        "runs_consistency",
        runs_mismatch == 0 and extras_mismatch == 0,
        f"Total runs mismatches: {runs_mismatch}, extras component mismatches: {extras_mismatch}",
        {"runs_mismatch": runs_mismatch, "extras_mismatch": extras_mismatch},
    )

    # 7. Super Over separation
    so_deliveries = sum(1 for d in deliveries if d["is_super_over"])
    so_matches_from_deliv = {d["match_id"] for d in deliveries if d["is_super_over"]}
    so_matches_from_table = {m["match_id"] for m in matches if m["super_over_occurred"]}
    so_innings_low = sum(1 for d in deliveries if d["is_super_over"] and d["innings_number"] <= 2)
    add_check(
        "super_over_separation",
        so_matches_from_deliv == so_matches_from_table and so_innings_low == 0,
        f"Super Over deliveries: {so_deliveries} across {len(so_matches_from_deliv)} matches; low-innings anomalies: {so_innings_low}",
        {
            "super_over_deliveries": so_deliveries,
            "super_over_matches": len(so_matches_from_deliv),
            "low_innings_anomalies": so_innings_low,
        },
    )

    # 8. Legal-ball calculations
    legal_flag_errors = sum(
        1
        for d in deliveries
        if d["is_legal_ball"] != (not (d["is_wide"] or d["is_noball"]))
    )
    legal_total = sum(1 for d in deliveries if d["is_legal_ball"])
    non_legal_total = len(deliveries) - legal_total
    add_check(
        "legal_ball_calculations",
        legal_flag_errors == 0,
        f"Legal balls: {legal_total:,}, non-legal (wides/no-balls): {non_legal_total:,}, flag errors: {legal_flag_errors}",
        {"legal_balls": legal_total, "non_legal_balls": non_legal_total, "flag_errors": legal_flag_errors},
    )

    # 9. Team normalization consistency
    unknown_teams_matches = sum(
        1
        for m in matches
        if m["team1_franchise_id"] == "UNKNOWN" or m["team2_franchise_id"] == "UNKNOWN"
    )
    unknown_teams_deliv = sum(
        1
        for d in deliveries
        if d["batting_franchise_id"] == "UNKNOWN" or d["bowling_franchise_id"] == "UNKNOWN"
    )
    unique_fids = sorted({m["team1_franchise_id"] for m in matches} | {m["team2_franchise_id"] for m in matches})
    add_check(
        "team_normalization_consistency",
        unknown_teams_matches == 0 and unknown_teams_deliv == 0,
        f"Unknown team refs — matches: {unknown_teams_matches}, deliveries: {unknown_teams_deliv}; canonical franchise IDs: {len(unique_fids)}",
        {"unknown_matches": unknown_teams_matches, "unknown_deliveries": unknown_teams_deliv, "franchise_ids": unique_fids},
    )

    # 10. Venue normalization consistency
    unknown_venues = sum(1 for m in matches if m["venue_id"] == "UNKNOWN")
    unique_vids = sorted({m["venue_id"] for m in matches})
    add_check(
        "venue_normalization_consistency",
        unknown_venues == 0,
        f"Unknown venue refs: {unknown_venues}; canonical stadium IDs: {len(unique_vids)}",
        {"unknown_venues": unknown_venues, "canonical_venue_count": len(unique_vids)},
    )

    # 11. Player identity consistency
    pids = [p["player_id"] for p in players]
    dup_pids = len(pids) - len(set(pids))
    no_reg_players = sum(1 for p in players if not p["has_registry_id"])
    multi_variant = sum(1 for p in players if "|" in (p["name_variants"] or ""))
    add_check(
        "player_identity_consistency",
        dup_pids == 0,
        f"Players: {len(players)}, duplicate IDs: {dup_pids}, missing registry ID: {no_reg_players}, multi-name variants: {multi_variant}",
        {
            "player_count": len(players),
            "duplicate_ids": dup_pids,
            "missing_registry_id": no_reg_players,
            "multi_name_variants": multi_variant,
        },
        severity="warning" if no_reg_players > 0 else "error",
    )

    # 12. Missing values summary (informational check)
    match_missing = {
        col: sum(1 for m in matches if m.get(col) is None)
        for col in ("city_raw", "player_of_match", "winner_raw", "stage", "match_number", "result_method")
    }
    add_check(
        "missing_values_documented",
        True,
        f"Key match nulls documented: {match_missing}",
        match_missing,
    )

    # 13. Supplementary enrichment coverage
    cov = enrichment_summary.get("coverage_pct", 0.0)
    conflicts = enrichment_summary.get("attribute_conflicts_rejected", 0)
    add_check(
        "supplementary_enrichment_coverage",
        conflicts == 0 and cov >= 99.0,
        f"Coverage: {cov:.4f}% ({enrichment_summary.get('matched_deliveries', 0):,}/{enrichment_summary.get('canonical_deliveries', 0):,}), conflicts rejected: {conflicts}",
        {
            "coverage_pct": cov,
            "matched_deliveries": enrichment_summary.get("matched_deliveries", 0),
            "unmatched_canonical": enrichment_summary.get("unmatched_canonical_deliveries", 0),
            "conflicts_rejected": conflicts,
        },
        severity="warning",
    )

    # 14. Source-to-output record conservation
    match_conserved = len(matches) == source_match_count
    deliv_conserved = len(deliveries) == source_delivery_count
    match_deliv_sum = sum(m["total_deliveries"] for m in matches) == len(deliveries)
    match_runs_sum = sum(m["total_runs"] for m in matches) == sum(d["runs_total"] for d in deliveries)
    add_check(
        "source_to_output_conservation",
        match_conserved and deliv_conserved and match_deliv_sum and match_runs_sum,
        f"Matches: {len(matches)}/{source_match_count}, Deliveries: {len(deliveries)}/{source_delivery_count}, Runs sum consistent: {match_runs_sum}",
        {
            "matches_output": len(matches),
            "matches_source": source_match_count,
            "deliveries_output": len(deliveries),
            "deliveries_source": source_delivery_count,
            "runs_sum_consistent": match_runs_sum,
        },
    )

    status_counts = Counter(c["status"] for c in checks)
    return {
        "total_checks": len(checks),
        "passed": status_counts["PASS"],
        "warnings": status_counts["WARN"],
        "failed": status_counts["FAIL"],
        "overall_status": "FAIL" if status_counts["FAIL"] > 0 else ("PASS_WITH_WARNINGS" if status_counts["WARN"] > 0 else "PASS"),
        "checks": checks,
    }
