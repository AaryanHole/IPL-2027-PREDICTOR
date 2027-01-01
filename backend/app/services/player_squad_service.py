"""Service backing /api/v1/players, /api/v1/squads, /api/v1/analytics/squad-strength, and /api/v1/simulation/updated-predictions."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from backend.app.config import ACTIVE_10_TEAMS, REPO_ROOT
from backend.app.core.exceptions import ArtifactUnavailableError, ResourceNotFoundError
from backend.app.services.data_store import DataStore


def _clean_record(rec: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for k, v in rec.items():
        if isinstance(v, float) and pd.isna(v):
            out[k] = None
        else:
            out[k] = v
    return out


def _load_squads_json() -> dict[str, Any]:
    path = REPO_ROOT / "data" / "external" / "ipl2027" / "squads_2027.json"
    if not path.exists():
        raise ArtifactUnavailableError("IPL 2027 squads snapshot missing. Run scripts/run_phase7_pipeline.py.")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_squad_strengths(store: DataStore) -> list[dict[str, Any]]:
    path = store.processed_dir / "squad_strength_2027.json"
    if not path.exists():
        raise ArtifactUnavailableError("squad_strength_2027.json missing. Run scripts/run_phase7_pipeline.py.")
    return json.loads(path.read_text(encoding="utf-8"))


def _get_player_intel_df(store: DataStore) -> pd.DataFrame:
    return store.get_parquet("player_intelligence_2026.parquet")


def list_players(
    store: DataStore,
    team: str | None = None,
    role: str | None = None,
    search: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    intel = _get_player_intel_df(store)
    squads = _load_squads_json()
    team_map = {r["player_id"]: r["team_id"] for r in squads["records"]}
    acq_map = {r["player_id"]: r["acquisition_type"] for r in squads["records"]}
    ov_map = {r["player_id"]: r["is_overseas"] for r in squads["records"]}
    disp_map = {r["player_id"]: r["player_name"] for r in squads["records"]}

    df = intel.copy()
    df["team_2027"] = df["player_id"].map(team_map)
    df["acquisition_type"] = df["player_id"].map(acq_map)
    df["is_overseas"] = df["player_id"].map(ov_map)
    df["display_name"] = df["player_id"].map(disp_map).fillna(df["player_name"])

    if team:
        t = team.strip().upper()
        df = df.loc[df["team_2027"] == t]
    if role:
        df = df.loc[df["role"] == role.strip().lower()]
    if search:
        q = search.strip().lower()
        df = df.loc[
            df["display_name"].str.lower().str.contains(q, na=False)
            | df["player_name"].str.lower().str.contains(q, na=False)
        ]

    records = [_clean_record(r) for r in df.head(limit).to_dict(orient="records")]
    return {"total_matching": int(len(df)), "players": records}


def get_player_detail(store: DataStore, player_id: str) -> dict[str, Any]:
    intel = _get_player_intel_df(store)
    sub = intel.loc[intel["player_id"] == player_id]
    if sub.empty:
        raise ResourceNotFoundError(f"Player ID not found: {player_id!r}")
    rec = _clean_record(sub.iloc[0].to_dict())
    squads = _load_squads_json()
    sq_entry = next((r for r in squads["records"] if r["player_id"] == player_id), None)
    rec["squad_2027"] = sq_entry
    return rec


def compare_players(store: DataStore, player1: str, player2: str) -> dict[str, Any]:
    p1 = get_player_detail(store, player1)
    p2 = get_player_detail(store, player2)
    return {
        "player1": p1,
        "player2": p2,
        "overall_rating_diff": round(
            float(p1.get("overall_rating") or 0.0) - float(p2.get("overall_rating") or 0.0), 2
        )
        if p1.get("overall_rating") is not None and p2.get("overall_rating") is not None
        else None,
    }


def list_squads(store: DataStore) -> dict[str, Any]:
    squads = _load_squads_json()
    strengths = {r["team_id"]: r for r in _load_squad_strengths(store)}
    intel_map = {str(r["player_id"]): _clean_record(r) for r in _get_player_intel_df(store).to_dict(orient="records")}

    by_team: dict[str, list[dict[str, Any]]] = {t: [] for t in ACTIVE_10_TEAMS}
    for r in squads["records"]:
        pi = intel_map.get(r["player_id"])
        by_team.setdefault(r["team_id"], []).append(
            {
                **r,
                "role": pi["role"] if pi else ("wicketkeeper_batter" if r["is_wk_hint"] else "insufficient_data"),
                "overall_rating": pi.get("overall_rating") if pi else None,
                "batting_rating": pi.get("batting_rating") if pi else None,
                "bowling_rating": pi.get("bowling_rating") if pi else None,
                "ipl_matches_prior": pi.get("ipl_matches_prior") if pi else 0,
            }
        )

    out_teams = []
    for t in sorted(ACTIVE_10_TEAMS, key=lambda k: strengths[k]["overall_squad_strength"], reverse=True):
        out_teams.append(
            {
                "team_id": t,
                "strength": strengths[t],
                "players": sorted(
                    by_team.get(t, []),
                    key=lambda x: (x["overall_rating"] is not None, x["overall_rating"] or 0.0),
                    reverse=True,
                ),
            }
        )

    return {"metadata": squads["metadata"], "teams": out_teams}


def get_squad_detail(store: DataStore, team_id: str) -> dict[str, Any]:
    tid = team_id.strip().upper()
    if tid not in ACTIVE_10_TEAMS:
        raise ResourceNotFoundError(f"Unknown franchise ID: {team_id!r}")
    all_sq = list_squads(store)
    for t in all_sq["teams"]:
        if t["team_id"] == tid:
            return {"metadata": all_sq["metadata"], **t}
    raise ResourceNotFoundError(f"Squad not found: {team_id!r}")


def compare_squads(store: DataStore, team1: str, team2: str) -> dict[str, Any]:
    s1 = get_squad_detail(store, team1)
    s2 = get_squad_detail(store, team2)
    a, b = s1["strength"], s2["strength"]
    return {
        "team1": s1,
        "team2": s2,
        "metrics": [
            {"metric": "Overall Squad Strength", "team1": a["overall_squad_strength"], "team2": b["overall_squad_strength"]},
            {"metric": "Batting Strength", "team1": a["batting_strength"], "team2": b["batting_strength"]},
            {"metric": "Bowling Strength", "team1": a["bowling_strength"], "team2": b["bowling_strength"]},
            {"metric": "All-Rounder Strength", "team1": a["allrounder_strength"], "team2": b["allrounder_strength"]},
            {"metric": "Squad Balance", "team1": a["squad_balance_score"], "team2": b["squad_balance_score"]},
        ],
    }


def get_squad_strength_leaderboard(store: DataStore) -> dict[str, Any]:
    return {"leaderboard": _load_squad_strengths(store)}


def get_updated_predictions(store: DataStore) -> dict[str, Any]:
    p7 = store.get_json_report("phase7_validation.json")
    return {
        "data_acquisition": p7["data_acquisition"],
        "model_comparison": p7["model_comparison"],
        "simulation_comparison_50k": p7["simulation_comparison_50k"],
    }
