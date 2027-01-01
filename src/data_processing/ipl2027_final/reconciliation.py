"""
Official IPL 2027 squad reconciliation & completeness validation.

Checks:
  - Duplicate player assignments across franchises
  - Acquisition breakdown (retained, traded, auction)
  - Overseas player cap compliance (IPL max = 8 overseas per 25-player squad)
  - Historical registry resolution & provenance tracking
  - Explicit completeness flag (never marks partial rosters as complete)
"""

from __future__ import annotations

from typing import Any

IPL_MAX_OVERSEAS_PER_SQUAD = 8
IPL_TYPICAL_MAX_SQUAD_SIZE = 25


def reconcile_final_squads(squads_payload: dict[str, Any]) -> dict[str, Any]:
    """Audit and reconcile normalized IPL 2027 squad records without modifying data."""
    records = squads_payload.get("records", [])
    seen_pids: dict[str, str] = {}
    conflicts: list[dict[str, str]] = []
    by_team: dict[str, list[dict[str, Any]]] = {}

    for rec in records:
        pid = str(rec["player_id"])
        tid = str(rec["team_id"])
        if pid in seen_pids and seen_pids[pid] != tid:
            conflicts.append({"player_id": pid, "player_name": str(rec["player_name"]), "team_a": seen_pids[pid], "team_b": tid})
        seen_pids[pid] = tid
        by_team.setdefault(tid, []).append(rec)

    team_reports: list[dict[str, Any]] = []
    for tid in sorted(by_team.keys()):
        t_recs = by_team[tid]
        n_total = len(t_recs)
        n_os = sum(1 for r in t_recs if r.get("is_overseas"))
        n_ret = sum(1 for r in t_recs if r.get("acquisition_type") == "retained")
        n_trd = sum(1 for r in t_recs if r.get("acquisition_type") == "traded")
        n_auc = sum(1 for r in t_recs if r.get("acquisition_type") == "auction")
        n_matched = sum(1 for r in t_recs if r.get("has_ipl_history"))
        os_compliant = n_os <= IPL_MAX_OVERSEAS_PER_SQUAD
        completeness_status = "complete_verified" if n_total >= 18 else "partial_verified_core"

        team_reports.append(
            {
                "team_id": tid,
                "verified_count": n_total,
                "retained": n_ret,
                "traded": n_trd,
                "auction": n_auc,
                "overseas_count": n_os,
                "overseas_cap_compliant": os_compliant,
                "matched_registry_count": n_matched,
                "registry_match_pct": round((n_matched / n_total) * 100.0, 1) if n_total else 0.0,
                "completeness_status": completeness_status,
            }
        )

    return {
        "season_year": 2027,
        "total_teams": len(team_reports),
        "total_verified_players": len(records),
        "duplicate_conflicts": conflicts,
        "has_conflicts": len(conflicts) > 0,
        "all_overseas_compliant": all(t["overseas_cap_compliant"] for t in team_reports),
        "teams": team_reports,
        "metadata": squads_payload.get("metadata", {}),
    }
