"""Service backing POST /api/v1/matches/predict."""

from __future__ import annotations

from typing import Any

from backend.app.config import TEAM_FULL_NAMES
from backend.app.core.exceptions import PredictorAPIError
from backend.app.services.data_store import DataStore
from backend.app.services.team_service import _validate_team, compare_two_teams
from src.simulation.match_probability import EloMatchProbabilityEngine
from src.simulation.uncertainty import regress_elos


def predict_match_outcome(
    store: DataStore,
    team1: str,
    team2: str,
    elo_regression: float = 0.25,
    logit_scale: float = 1.0,
) -> dict[str, Any]:
    t1 = _validate_team(team1)
    t2 = _validate_team(team2)
    if t1 == t2:
        raise PredictorAPIError("team1 and team2 must be distinct franchises.", status_code=400)

    phase3 = store.get_json_report("phase3_validation.json")
    post_elos = store.get_post_2026_elos()
    adj_elos = regress_elos(post_elos, alpha=elo_regression)
    elo1, elo2 = float(adj_elos[t1]), float(adj_elos[t2])

    base_engine = store.get_elo_engine()
    engine = EloMatchProbabilityEngine(
        model_pipeline=base_engine.model_pipeline,
        mode="phase3_elo_baseline",
        logit_scale=logit_scale,
    )
    p1, p2 = engine.predict_match_proba(elo1, elo2)

    comp = compare_two_teams(store, t1, t2)
    elo_diff = elo1 - elo2
    favored = TEAM_FULL_NAMES[t1] if p1 > p2 else (TEAM_FULL_NAMES[t2] if p2 > p1 else "Even matchup")
    explanation = (
        f"Based on the Phase 3 uncalibrated elo_baseline model with inter-season regression α={elo_regression:.2f}, "
        f"{t1} ({elo1:.1f}) vs {t2} ({elo2:.1f}) yields an Elo differential of {elo_diff:+.1f}. "
        f"Symmetrized pre-toss probabilities modestly favor {favored} ({max(p1, p2)*100:.1f}% vs {min(p1, p2)*100:.1f}%)."
    )

    return {
        "team1": t1,
        "team1_full_name": TEAM_FULL_NAMES[t1],
        "team2": t2,
        "team2_full_name": TEAM_FULL_NAMES[t2],
        "team1_elo": round(elo1, 2),
        "team2_elo": round(elo2, 2),
        "elo_diff": round(elo_diff, 2),
        "team1_win_prob": round(p1, 6),
        "team2_win_prob": round(p2, 6),
        "model_name": "elo_baseline",
        "model_version": phase3["model_version"],
        "features_used": ["elo_diff_pre"],
        "contributing_context": {
            "head_to_head": comp["head_to_head"],
            "elo_post_2026_diff": round(post_elos[t1] - post_elos[t2], 2),
            "career_win_pct_diff": round(comp["team1"]["win_pct"] - comp["team2"]["win_pct"], 2),
            "logit_scale": logit_scale,
            "elo_regression": elo_regression,
        },
        "explanation": explanation,
        "limitations": [
            "Pre-toss historical Elo carries modest predictive signal (2026 holdout AUC: 0.521).",
            "Does not account for unconfirmed IPL 2027 squads, toss result, venue conditions, or injuries.",
            "T20 cricket has substantial single-match variance.",
        ],
    }
