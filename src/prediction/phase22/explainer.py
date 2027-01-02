"""Exact mathematical explanations for damped Elo (1-feature) & Phase 10 in-match LogReg (10-feature)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from src.match_intelligence.match_probability import IN_MATCH_FEATURES, MODEL_DIR, build_state_features

REPO_ROOT = Path(__file__).resolve().parents[3]


def _sigmoid(z: float) -> float:
    if z >= 35:
        return 1.0
    if z <= -35:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def explain_damped_elo(elo_diff_pre: float, slope: float = 0.08, elo_std: float = 55.0) -> dict[str, Any]:
    """Exact mathematical explanation of the single-feature Phase 20 damped Elo baseline."""
    z = (float(elo_diff_pre) / max(1e-6, elo_std)) * float(slope)
    prob = _sigmoid(z)
    return {
        "model": "phase18_damped_elo",
        "feature_count": 1,
        "input_feature": "elo_diff_pre",
        "elo_diff_pre": round(float(elo_diff_pre), 2),
        "standardized_diff": round(float(elo_diff_pre) / max(1e-6, elo_std), 4),
        "logistic_slope": round(float(slope), 5),
        "logit": round(float(z), 5),
        "predicted_prob_team1": round(float(prob), 5),
        "predicted_prob_team2": round(float(1.0 - prob), 5),
        "reference_prob": 0.5,
        "equation": "P(team1) = sigmoid((elo_diff_pre / elo_std) * slope)",
        "note": (
            "This model uses ONLY one predictive feature (elo_diff_pre). "
            "No artificial SHAP decomposition is fabricated for a 1-feature logistic curve."
        ),
    }


def load_in_match_pipeline():
    p = MODEL_DIR / "model.joblib"
    if not p.exists():
        return None
    return joblib.load(p)


def explain_in_match_state(
    innings_number: int,
    runs: int,
    wickets_remaining: int,
    balls_remaining: int,
    target: int | None = None,
    overs_limit: int = 20,
    pipe: Any | None = None,
) -> dict[str, Any]:
    """Exact additive log-odds feature attribution for the Phase 10 Logistic Regression model.

    Verifies `intercept + sum(contrib_i) == logit(p)` to machine precision.
    """
    model = pipe if pipe is not None else load_in_match_pipeline()
    if model is None:
        raise RuntimeError("Phase 10 in-match model artifact not found.")

    feats = build_state_features(
        innings_number=innings_number,
        runs=runs,
        wickets_remaining=wickets_remaining,
        balls_remaining=balls_remaining,
        target=target,
        overs_limit=overs_limit,
    )
    x = np.array([feats[k] for k in IN_MATCH_FEATURES], dtype=float)
    scaler = model.named_steps["scaler"]
    clf = model.named_steps["clf"]
    z_vec = (x - scaler.mean_) / scaler.scale_
    coefs = clf.coef_[0]
    intercept = float(clf.intercept_[0])

    contribs = coefs * z_vec
    total_logit = intercept + float(contribs.sum())
    prob = _sigmoid(total_logit)
    direct_prob = float(model.predict_proba(x.reshape(1, -1))[0, 1])

    items = []
    for name, val, z_i, w_i, c_i in zip(IN_MATCH_FEATURES, x, z_vec, coefs, contribs):
        items.append(
            {
                "feature": name,
                "value": round(float(val), 4),
                "standardized_value": round(float(z_i), 4),
                "coefficient": round(float(w_i), 5),
                "log_odds_contribution": round(float(c_i), 5),
                "direction": "positive" if c_i >= 0 else "negative",
            }
        )
    items.sort(key=lambda r: -abs(r["log_odds_contribution"]))

    return {
        "model": "phase10_in_match_logistic_regression",
        "intercept_logit": round(intercept, 5),
        "sum_contributions_logit": round(float(contribs.sum()), 5),
        "reconstructed_logit": round(total_logit, 5),
        "reconstructed_prob": round(prob, 5),
        "model_direct_prob": round(direct_prob, 5),
        "reconstruction_abs_error": round(abs(prob - direct_prob), 8),
        "contributions": items,
        "disclaimer": (
            "Additive log-odds contributions explain the statistical model output; "
            "they do NOT prove real-world causation."
        ),
    }


def sensitivity_check(
    innings_number: int = 2,
    runs: int = 120,
    wickets_remaining: int = 6,
    balls_remaining: int = 36,
    target: int = 180,
) -> dict[str, Any]:
    """Hypothetical controlled input sensitivity checks rejecting impossible cricket states."""
    if not (0 <= wickets_remaining <= 10 and 0 <= balls_remaining <= 120 and runs >= 0 and target >= 1):
        raise ValueError("Impossible cricket match state supplied.")

    pipe = load_in_match_pipeline()
    base = explain_in_match_state(innings_number, runs, wickets_remaining, balls_remaining, target, pipe=pipe)
    base_p = base["model_direct_prob"]

    scenarios = [
        ("Plus 10 runs (same balls & wickets)", runs + 10, wickets_remaining, balls_remaining),
        ("Lose 1 wicket (same score & balls)", runs, max(0, wickets_remaining - 1), balls_remaining),
        ("Lose 2 wickets (same score & balls)", runs, max(0, wickets_remaining - 2), balls_remaining),
        ("Plus 6 balls remaining", runs, wickets_remaining, min(120, balls_remaining + 6)),
        ("Minus 6 balls remaining", runs, wickets_remaining, max(0, balls_remaining - 6)),
    ]
    results = []
    for label, r, w, b in scenarios:
        res = explain_in_match_state(innings_number, r, w, b, target, pipe=pipe)
        p = res["model_direct_prob"]
        results.append(
            {
                "scenario": label,
                "runs": r,
                "wickets_remaining": w,
                "balls_remaining": b,
                "predicted_prob": round(p, 5),
                "delta_prob": round(p - base_p, 5),
            }
        )

    return {
        "base_state": {
            "innings_number": innings_number,
            "runs": runs,
            "wickets_remaining": wickets_remaining,
            "balls_remaining": balls_remaining,
            "target": target,
        },
        "base_prob": round(base_p, 5),
        "scenarios": results,
        "disclaimer": "Hypothetical model-input sensitivity analyses; not causal interventions.",
    }
