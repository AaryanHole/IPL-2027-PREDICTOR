"""Dynamic in-match win probability models with chronological validation.

Strictly separates in-match state from post-match outcomes and enforces:
- Bounds `[0, 1]`
- Exact team-order symmetry: `P(team1 wins) + P(team2 wins) == 1.0`
- Chronological train/val (`<=2021` train, `2022–2025` val, `2026` locked holdout)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = REPO_ROOT / "models" / "in_match_win_prob"
METRICS_PATH = MODEL_DIR / "validation_metrics.json"

IN_MATCH_FEATURES = [
    "innings_is_second",
    "runs_scored",
    "wickets_remaining",
    "balls_remaining",
    "current_run_rate",
    "runs_needed",
    "required_run_rate",
    "rr_diff",
    "runs_per_ball_needed",
    "resources_ratio",
]


def _sigmoid(x: float) -> float:
    if x >= 35:
        return 1.0
    if x <= -35:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def build_state_features(
    innings_number: int,
    runs: int,
    wickets_remaining: int,
    balls_remaining: int,
    target: int | None = None,
    overs_limit: int = 20,
    is_super_over: bool = False,
) -> dict[str, float]:
    """Compute leak-free numerical features for a single ball-by-ball state."""
    max_balls = 6 if is_super_over else max(1, overs_limit * 6)
    balls_bowled = max(0, max_balls - balls_remaining)
    crr = (runs * 6.0 / balls_bowled) if balls_bowled > 0 else 8.0
    max_w = 2.0 if is_super_over else 10.0
    resources = (max(0, wickets_remaining) / max_w) * (max(0, balls_remaining) / max_balls)

    is_second = 1.0 if (innings_number == 2 or (is_super_over and innings_number % 2 == 0)) else 0.0
    if is_second > 0.5 and target is not None and target > 0:
        runs_needed = max(0.0, float(target - runs))
        rrr = (runs_needed * 6.0 / balls_remaining) if balls_remaining > 0 else (0.0 if runs_needed <= 0 else 36.0)
        rrr = min(36.0, rrr)
        rr_diff = crr - rrr
        rpb = runs_needed / max(1, balls_remaining) if runs_needed > 0 else 0.0
    else:
        runs_needed = 0.0
        rrr = 0.0
        rr_diff = crr - 8.2
        rpb = 0.0

    return {
        "innings_is_second": is_second,
        "runs_scored": float(runs),
        "wickets_remaining": float(max(0, wickets_remaining)),
        "balls_remaining": float(max(0, balls_remaining)),
        "current_run_rate": float(crr),
        "runs_needed": runs_needed,
        "required_run_rate": float(rrr),
        "rr_diff": float(rr_diff),
        "runs_per_ball_needed": float(min(6.0, rpb)),
        "resources_ratio": float(resources),
    }


def baseline_batting_team_prob(
    innings_number: int,
    runs: int,
    wickets_remaining: int,
    balls_remaining: int,
    target: int | None = None,
    is_super_over: bool = False,
) -> float:
    """Transparent heuristic baseline probability for the currently batting side."""
    if innings_number == 2 and target is not None and target > 0:
        rem = target - runs
        if rem <= 0:
            return 0.999
        if balls_remaining <= 0 or wickets_remaining <= 0:
            return 0.001
        rrr = (rem * 6.0) / balls_remaining
        z = -0.32 * (rrr - 8.5) + 0.42 * (wickets_remaining - 5.0) + 0.015 * (balls_remaining - 60.0)
        return max(0.001, min(0.999, _sigmoid(z)))

    if is_super_over and target is not None and target > 0:
        rem = target - runs
        if rem <= 0:
            return 0.999
        if balls_remaining <= 0 or wickets_remaining <= 0:
            return 0.001
        rrr = (rem * 6.0) / balls_remaining
        return max(0.001, min(0.999, _sigmoid(-0.22 * (rrr - 10.0) + 0.5 * (wickets_remaining - 1.0))))

    # Innings 1: compare projected score vs IPL par (~170)
    max_balls = 6 if is_super_over else 120
    bowled = max(1, max_balls - balls_remaining)
    crr = (runs * 6.0) / bowled
    par_rpo = 10.0 if is_super_over else 8.4
    z = 0.28 * (crr - par_rpo) + 0.16 * (wickets_remaining - 7.0)
    return max(0.05, min(0.95, _sigmoid(z)))


def _prepare_training_frame(matches_df: pd.DataFrame, deliveries_df: pd.DataFrame) -> pd.DataFrame:
    """Build ball-level training table strictly from regular decisive IPL matches."""
    decisive = matches_df[
        (matches_df["outcome_type"] == "normal") & matches_df["winner_franchise_id"].notna()
    ][["match_id", "season_year", "date", "winner_franchise_id", "overs"]].copy()
    decisive["match_id"] = decisive["match_id"].astype(str)

    # Compute first-innings totals to derive chase target cleanly without post-match leakage of winner
    reg = deliveries_df[~deliveries_df["is_super_over"].astype(bool)].copy()
    reg["match_id"] = reg["match_id"].astype(str)
    reg = reg[reg["match_id"].isin(set(decisive["match_id"]))]
    reg = reg.sort_values(["match_id", "innings_number", "over_number", "delivery_in_innings"], kind="mergesort")

    inn1_totals = reg[reg["innings_number"] == 1].groupby("match_id")["runs_total"].sum() + 1
    reg["target"] = np.where(reg["innings_number"] == 2, reg["match_id"].map(inn1_totals), np.nan)

    # Cumulative state after each delivery
    grp = reg.groupby(["match_id", "innings_number"], sort=False)
    reg["cum_runs"] = grp["runs_total"].cumsum()
    reg["cum_wkts"] = grp["wickets_count"].cumsum()
    reg["cum_legal"] = grp["is_legal_ball"].cumsum()

    reg = reg.merge(decisive, on="match_id", how="inner")
    reg["max_balls"] = reg["overs"].fillna(20).astype(int) * 6
    reg["balls_remaining"] = np.maximum(0, reg["max_balls"] - reg["cum_legal"])
    reg["wickets_remaining"] = np.maximum(0, 10 - reg["cum_wkts"])
    reg["batting_team_won"] = (reg["batting_franchise_id"].astype(str) == reg["winner_franchise_id"].astype(str)).astype(int)

    # Subsample every 3rd legal delivery to keep training fast & reduce autocorrelation
    reg = reg[reg["is_legal_ball"].astype(bool) & ((reg["cum_legal"] % 3 == 0) | (reg["is_wicket"].astype(bool)) | (reg["balls_remaining"] == 0))]

    max_b = reg["max_balls"].astype(float)
    bowled = np.maximum(1.0, max_b - reg["balls_remaining"].astype(float))
    crr = (reg["cum_runs"].astype(float) * 6.0) / bowled
    is_second = (reg["innings_number"] == 2).astype(float)
    runs_needed = np.where(is_second > 0.5, np.maximum(0.0, reg["target"].fillna(0.0) - reg["cum_runs"].astype(float)), 0.0)
    rrr = np.where(
        is_second > 0.5,
        np.where(reg["balls_remaining"] > 0, np.minimum(36.0, runs_needed * 6.0 / np.maximum(1.0, reg["balls_remaining"].astype(float))), np.where(runs_needed <= 0, 0.0, 36.0)),
        0.0,
    )
    rr_diff = np.where(is_second > 0.5, crr - rrr, crr - 8.2)
    rpb = np.where(is_second > 0.5, np.minimum(6.0, runs_needed / np.maximum(1.0, reg["balls_remaining"].astype(float))), 0.0)
    resources = (reg["wickets_remaining"].astype(float) / 10.0) * (reg["balls_remaining"].astype(float) / max_b)

    out = pd.DataFrame(
        {
            "match_id": reg["match_id"].values,
            "season_year": reg["season_year"].astype(int).values,
            "innings_is_second": is_second.values,
            "runs_scored": reg["cum_runs"].astype(float).values,
            "wickets_remaining": reg["wickets_remaining"].astype(float).values,
            "balls_remaining": reg["balls_remaining"].astype(float).values,
            "current_run_rate": crr.values,
            "runs_needed": runs_needed,
            "required_run_rate": rrr,
            "rr_diff": rr_diff,
            "runs_per_ball_needed": rpb,
            "resources_ratio": resources.values,
            "target_val": reg["target"].values,
            "y": reg["batting_team_won"].astype(int).values,
        }
    )
    return out


def _eval_preds(y_true: np.ndarray, p: np.ndarray) -> dict[str, float]:
    p_clip = np.clip(p, 1e-6, 1.0 - 1e-6)
    return {
        "log_loss": round(float(log_loss(y_true, p_clip)), 5),
        "brier_score": round(float(brier_score_loss(y_true, p_clip)), 5),
        "roc_auc": round(float(roc_auc_score(y_true, p_clip)), 5) if len(np.unique(y_true)) > 1 else 0.5,
        "accuracy": round(float(((p_clip >= 0.5).astype(int) == y_true).mean()), 5),
        "n_states": int(len(y_true)),
    }


def train_and_evaluate_in_match_models(
    matches_path: Path | None = None,
    deliveries_path: Path | None = None,
) -> dict[str, Any]:
    """Chronologically train & evaluate in-match win probability models and persist winner."""
    m_path = matches_path or (REPO_ROOT / "data" / "processed" / "matches.parquet")
    d_path = deliveries_path or (REPO_ROOT / "data" / "processed" / "deliveries.parquet")
    matches_df = pd.read_parquet(m_path)
    deliveries_df = pd.read_parquet(d_path)

    frame = _prepare_training_frame(matches_df, deliveries_df)
    train_df = frame[frame["season_year"] <= 2021]
    val_df = frame[(frame["season_year"] >= 2022) & (frame["season_year"] <= 2025)]
    holdout_df = frame[frame["season_year"] == 2026]

    X_train, y_train = train_df[IN_MATCH_FEATURES].values, train_df["y"].values
    X_val, y_val = val_df[IN_MATCH_FEATURES].values, val_df["y"].values
    X_hold, y_hold = holdout_df[IN_MATCH_FEATURES].values, holdout_df["y"].values

    # Heuristic baseline predictions
    val_base = np.array(
        [
            baseline_batting_team_prob(
                innings_number=2 if r.innings_is_second > 0.5 else 1,
                runs=int(r.runs_scored),
                wickets_remaining=int(r.wickets_remaining),
                balls_remaining=int(r.balls_remaining),
                target=int(r.target_val) if pd.notna(r.target_val) else None,
            )
            for r in val_df.itertuples()
        ]
    )
    hold_base = np.array(
        [
            baseline_batting_team_prob(
                innings_number=2 if r.innings_is_second > 0.5 else 1,
                runs=int(r.runs_scored),
                wickets_remaining=int(r.wickets_remaining),
                balls_remaining=int(r.balls_remaining),
                target=int(r.target_val) if pd.notna(r.target_val) else None,
            )
            for r in holdout_df.itertuples()
        ]
    )

    logreg = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=0.5, max_iter=500, random_state=42))])
    logreg.fit(X_train, y_train)

    hgb = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=150, random_state=42)
    hgb.fit(X_train, y_train)

    results = {
        "baseline_heuristic": {
            "val_2022_2025": _eval_preds(y_val, val_base),
            "holdout_2026": _eval_preds(y_hold, hold_base),
        },
        "logistic_regression": {
            "val_2022_2025": _eval_preds(y_val, logreg.predict_proba(X_val)[:, 1]),
            "holdout_2026": _eval_preds(y_hold, logreg.predict_proba(X_hold)[:, 1]),
        },
        "hist_gradient_boosting": {
            "val_2022_2025": _eval_preds(y_val, hgb.predict_proba(X_val)[:, 1]),
            "holdout_2026": _eval_preds(y_hold, hgb.predict_proba(X_hold)[:, 1]),
        },
    }

    # Select strictly on validation (2022–2025) log loss, never tuning on locked 2026 holdout
    candidates = [("logistic_regression", logreg), ("hist_gradient_boosting", hgb)]
    best_name, best_model = min(candidates, key=lambda kv: results[kv[0]]["val_2022_2025"]["log_loss"])

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, MODEL_DIR / "model.joblib")
    joblib.dump(logreg, MODEL_DIR / "logistic_regression.joblib")
    joblib.dump(hgb, MODEL_DIR / "hist_gradient_boosting.joblib")

    summary = {
        "selected_model": best_name,
        "selection_criterion": "lowest validation (2022-2025) log_loss; 2026 locked holdout untouched",
        "features": IN_MATCH_FEATURES,
        "splits": {
            "train_le_2021_states": int(len(train_df)),
            "val_2022_2025_states": int(len(val_df)),
            "holdout_2026_states": int(len(holdout_df)),
        },
        "models": results,
    }
    METRICS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


class DynamicWinProbabilityEngine:
    """Loads persisted chronological in-match model (falls back cleanly to heuristic)."""

    def __init__(self) -> None:
        self._model = None
        self.model_name = "baseline_heuristic"
        model_file = MODEL_DIR / "model.joblib"
        if model_file.exists():
            try:
                self._model = joblib.load(model_file)
                if METRICS_PATH.exists():
                    meta = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
                    self.model_name = str(meta.get("selected_model", "in_match_ml"))
                else:
                    self.model_name = "in_match_ml"
            except Exception:
                self._model = None
                self.model_name = "baseline_heuristic"

    def predict_batting_team_prob(
        self,
        innings_number: int,
        runs: int,
        wickets_remaining: int,
        balls_remaining: int,
        target: int | None = None,
        overs_limit: int = 20,
        is_super_over: bool = False,
    ) -> float:
        """Predict bounded win probability `[0, 1]` for the currently batting side."""
        # Terminal exact states for chases
        if target is not None and target > 0 and (innings_number == 2 or (is_super_over and innings_number % 2 == 0)):
            if runs >= target:
                return 0.999
            if balls_remaining <= 0 or wickets_remaining <= 0:
                return 0.001

        if self._model is not None and not is_super_over:
            feats = build_state_features(
                innings_number=innings_number,
                runs=runs,
                wickets_remaining=wickets_remaining,
                balls_remaining=balls_remaining,
                target=target,
                overs_limit=overs_limit,
                is_super_over=is_super_over,
            )
            X = np.array([[feats[k] for k in IN_MATCH_FEATURES]], dtype=float)
            prob = float(self._model.predict_proba(X)[0, 1])
            return round(max(0.001, min(0.999, prob)), 4)

        return round(
            baseline_batting_team_prob(
                innings_number=innings_number,
                runs=runs,
                wickets_remaining=wickets_remaining,
                balls_remaining=balls_remaining,
                target=target,
                is_super_over=is_super_over,
            ),
            4,
        )

    def predict_team1_prob(
        self,
        team1: str,
        batting_team: str,
        innings_number: int,
        runs: int,
        wickets_remaining: int,
        balls_remaining: int,
        target: int | None = None,
        overs_limit: int = 20,
        is_super_over: bool = False,
    ) -> float:
        p_bat = self.predict_batting_team_prob(
            innings_number=innings_number,
            runs=runs,
            wickets_remaining=wickets_remaining,
            balls_remaining=balls_remaining,
            target=target,
            overs_limit=overs_limit,
            is_super_over=is_super_over,
        )
        return round(p_bat if batting_team == team1 else 1.0 - p_bat, 4)
