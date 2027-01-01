"""
Versioned match-specific prediction engine supporting:
  - Pre-toss mode (strictly excludes toss information!)
  - Post-toss mode (optional bounded venue chase-bias adjustment when toss is known)
  - Exact team-order symmetry guaranteed in BOTH modes
  - Persistent append-only prediction history logging
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.simulation.match_probability import EloMatchProbabilityEngine
from src.simulation.uncertainty import regress_elos


def _apply_post_toss_logit_shift(base_prob: float, shift: float) -> float:
    p = float(np.clip(base_prob, 1e-6, 1.0 - 1e-6))
    logit = float(np.log(p / (1.0 - p))) + shift
    return float(np.clip(1.0 / (1.0 + np.exp(-logit)), 1e-6, 1.0 - 1e-6))


def predict_match_v2(
    team1: str,
    team2: str,
    post_2026_elos: dict[str, float],
    squad_strengths: dict[str, float],
    elo_engine: EloMatchProbabilityEngine,
    mode: str = "pre_toss",
    toss_winner: str | None = None,
    toss_decision: str | None = None,
    elo_regression: float = 0.25,
    use_squad_adjustment: bool = False,
    historical_field_first_edge: float = 0.045,  # Observed Phase 2 ~54.7% vs 50% field-first association
    model_version: str = "2.0.0",
) -> dict[str, Any]:
    """
    Generate a symmetric, explainable pre-toss or post-toss match probability.

    Pre-toss mode strictly ignores toss_winner and toss_decision (prevents leakage).
    """
    if mode not in {"pre_toss", "post_toss"}:
        raise ValueError("mode must be 'pre_toss' or 'post_toss'")

    adj_elos = regress_elos(post_2026_elos, alpha=elo_regression)
    sq_mean = float(np.mean(list(squad_strengths.values()))) if squad_strengths else 50.0
    elo1 = float(adj_elos[team1])
    elo2 = float(adj_elos[team2])

    if use_squad_adjustment:
        elo1 += 3.0 * (float(squad_strengths.get(team1, sq_mean)) - sq_mean)
        elo2 += 3.0 * (float(squad_strengths.get(team2, sq_mean)) - sq_mean)

    p1_base, _ = elo_engine.predict_match_proba(elo1, elo2)

    toss_shift = 0.0
    if mode == "post_toss" and toss_winner in {team1, team2} and toss_decision in {"bat", "field"}:
        # Small symmetric empirical shift grounded in Phase 2 observational toss-decision association.
        mag = historical_field_first_edge * (1.0 if toss_decision == "field" else -0.5)
        toss_shift = mag if toss_winner == team1 else -mag

    p1 = _apply_post_toss_logit_shift(p1_base, toss_shift)
    p2 = 1.0 - p1

    features_used = ["elo_diff_pre"]
    if use_squad_adjustment:
        features_used.append("squad_strength_diff")
    if mode == "post_toss" and toss_shift != 0.0:
        features_used.extend(["toss_winner", "toss_decision"])

    return {
        "prediction_id": uuid.uuid4().hex[:12],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model_name": "elo_plus_squad_v2" if use_squad_adjustment else "elo_baseline",
        "model_version": model_version,
        "mode": mode,
        "team1": team1,
        "team2": team2,
        "team1_effective_elo": round(elo1, 2),
        "team2_effective_elo": round(elo2, 2),
        "team1_win_prob": round(p1, 6),
        "team2_win_prob": round(p2, 6),
        "pre_toss_team1_win_prob": round(p1_base, 6),
        "toss_logit_shift": round(toss_shift, 4),
        "toss_winner": toss_winner if mode == "post_toss" else None,
        "toss_decision": toss_decision if mode == "post_toss" else None,
        "features_used": features_used,
        "explanation": (
            f"{mode.replace('_', '-').title()} estimate using {'Elo + Squad hybrid' if use_squad_adjustment else 'Phase 3 Elo baseline'}: "
            f"{team1} ({p1*100:.1f}%) vs {team2} ({p2*100:.1f}%)."
        ),
    }


def append_prediction_history(history_path: Path, entry: dict[str, Any], max_entries: int = 200) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    if history_path.exists():
        try:
            items = json.loads(history_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            items = []
    items.insert(0, entry)
    history_path.write_text(json.dumps(items[:max_entries], indent=2), encoding="utf-8")


def read_prediction_history(history_path: Path, limit: int = 50) -> list[dict[str, Any]]:
    if not history_path.exists():
        return []
    try:
        items = json.loads(history_path.read_text(encoding="utf-8"))
        return items[:limit]
    except json.JSONDecodeError:
        return []
