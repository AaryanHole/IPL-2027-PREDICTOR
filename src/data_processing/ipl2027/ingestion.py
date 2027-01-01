"""
Reproducible IPL 2027 squad ingestion, Cricsheet registry matching, and validation.

Writes normalized artifacts to data/external/ipl2027/:
  - squads_2027.json
  - squads_2027.parquet
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .squad_data import IPL_2027_METADATA, PLAYER_NAME_ALIASES, VERIFIED_SQUADS_2027


def _norm_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _unregistered_id(name: str) -> str:
    digest = hashlib.sha256(name.strip().lower().encode("utf-8")).hexdigest()[:8]
    return f"IPL27_NEW_{digest}"


def _build_player_lookup(players_df: pd.DataFrame) -> tuple[dict[str, str], dict[str, str]]:
    """Return (norm_name -> player_id, norm_last_name -> player_id if unique)."""
    by_name: dict[str, str] = {}
    last_buckets: dict[str, list[str]] = {}
    for r in players_df.itertuples(index=False):
        pid = str(r.player_id)
        for cand in [str(r.player_name)] + str(r.name_variants or "").split("|"):
            cand = cand.strip()
            if not cand:
                continue
            by_name[_norm_key(cand)] = pid
            parts = cand.split()
            if len(parts) >= 2:
                last_buckets.setdefault(_norm_key(parts[-1]), []).append(pid)

    unique_last = {k: list(set(v))[0] for k, v in last_buckets.items() if len(set(v)) == 1}
    return by_name, unique_last


def ingest_ipl2027_squads(
    players_df: pd.DataFrame,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Normalize and validate all 10 verified IPL 2027 squads against players.parquet.

    Raises ValueError if duplicate player assignments exist across teams.
    """
    by_name, _ = _build_player_lookup(players_df)
    seen_players: dict[str, str] = {}
    records: list[dict[str, Any]] = []
    team_counts: dict[str, int] = {}

    for team_id in sorted(VERIFIED_SQUADS_2027.keys()):
        roster = VERIFIED_SQUADS_2027[team_id]
        team_counts[team_id] = len(roster)
        for pname, acq_type, is_overseas, is_wk_hint, note in roster:
            # Resolve player ID using explicit alias first, then direct normalized name.
            alias = PLAYER_NAME_ALIASES.get(pname, pname)
            pid = by_name.get(_norm_key(alias)) or by_name.get(_norm_key(pname))
            has_ipl_history = pid is not None
            if pid is None:
                pid = _unregistered_id(pname)

            # Enforce strict no-duplicate rule across all 10 squads.
            if pid in seen_players:
                raise ValueError(
                    f"Duplicate player assignment detected: {pname!r} ({pid}) in both "
                    f"{seen_players[pid]} and {team_id}"
                )
            seen_players[pid] = team_id

            records.append(
                {
                    "season_year": 2027,
                    "team_id": team_id,
                    "player_id": pid,
                    "player_name": pname,
                    "has_ipl_history": has_ipl_history,
                    "acquisition_type": acq_type,
                    "is_overseas": bool(is_overseas),
                    "is_wk_hint": bool(is_wk_hint),
                    "verification_status": "verified_snapshot",
                    "source_note": note,
                }
            )

    matched_count = sum(1 for r in records if r["has_ipl_history"])
    summary = {
        "metadata": IPL_2027_METADATA,
        "total_teams": len(team_counts),
        "total_players_recorded": len(records),
        "matched_to_historical_registry": matched_count,
        "uncapped_or_new_players": len(records) - matched_count,
        "match_rate_pct": round((matched_count / len(records)) * 100, 2) if records else 0.0,
        "players_per_team": team_counts,
        "records": records,
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "squads_2027.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        pd.DataFrame(records).to_parquet(
            output_dir / "squads_2027.parquet", engine="pyarrow", compression="snappy", index=False
        )

    return summary
