"""
Model factories, symmetric probability wrapper, and artifact persistence.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .features import APPROVED_DIFF_FEATURES, APPROVED_ELO_FEATURES, negate_features

RANDOM_SEED: int = 42
MODEL_VERSION: str = "1.0.0"


def build_model_estimators(random_seed: int = RANDOM_SEED) -> dict[str, tuple[Pipeline, list[str]]]:
    """
    Create fresh, regularized sklearn pipelines paired with approved feature lists.

    Imputers and scalers live INSIDE each Pipeline so they fit exclusively on
    each training fold (zero preprocessing leakage).
    """
    return {
        "elo_baseline": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=random_seed)),
                ]
            ),
            list(APPROVED_ELO_FEATURES),
        ),
        "logistic_regression": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(C=0.2, max_iter=1000, random_state=random_seed)),
                ]
            ),
            list(APPROVED_DIFF_FEATURES),
        ),
        "random_forest": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                    (
                        "clf",
                        RandomForestClassifier(
                            n_estimators=400,
                            max_depth=4,
                            min_samples_leaf=25,
                            max_features="sqrt",
                            random_state=random_seed,
                            n_jobs=1,
                        ),
                    ),
                ]
            ),
            list(APPROVED_DIFF_FEATURES),
        ),
        "hist_gradient_boosting": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                    (
                        "clf",
                        HistGradientBoostingClassifier(
                            max_iter=120,
                            max_depth=3,
                            learning_rate=0.03,
                            min_samples_leaf=30,
                            l2_regularization=3.0,
                            random_state=random_seed,
                        ),
                    ),
                ]
            ),
            list(APPROVED_DIFF_FEATURES),
        ),
    }


def predict_proba_symmetric(estimator: Any, X: pd.DataFrame) -> np.ndarray:
    """
    Compute team-order-invariant Team-1 win probabilities:
      p_sym(x) = 0.5 * (f(x) + (1 - f(-x)))

    Guarantees p(Team 1, Team 2) + p(Team 2, Team 1) == 1.0 exactly.
    """
    p_fwd = estimator.predict_proba(X)[:, 1]
    p_rev = estimator.predict_proba(negate_features(X))[:, 1]
    p_sym = 0.5 * (p_fwd + (1.0 - p_rev))
    return np.clip(p_sym, 1e-6, 1.0 - 1e-6)


@dataclass
class SymmetricMatchPredictor:
    """Reusable inference wrapper enforcing approved features and symmetry."""

    model_name: str
    estimator: Any
    feature_names: list[str]
    calibrator: Any | None = None
    calibration_method: str = "none"
    model_version: str = MODEL_VERSION
    training_cutoff_date: str = ""

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict symmetric (and optionally calibrated) Team-1 win probabilities."""
        X_sel = X[self.feature_names]
        raw_p = predict_proba_symmetric(self.estimator, X_sel)
        if self.calibrator is None or self.calibration_method == "none":
            return raw_p
        # Apply calibrator symmetrically in probability space.
        if self.calibration_method == "sigmoid":
            cal_fwd = self.calibrator.predict_proba(raw_p.reshape(-1, 1))[:, 1]
            cal_rev = self.calibrator.predict_proba((1.0 - raw_p).reshape(-1, 1))[:, 1]
        else:
            cal_fwd = self.calibrator.predict(raw_p)
            cal_rev = self.calibrator.predict(1.0 - raw_p)
        p_sym = 0.5 * (cal_fwd + (1.0 - cal_rev))
        return np.clip(p_sym, 1e-6, 1.0 - 1e-6)

    def predict_match_proba(self, team1_vs_team2_features: dict[str, float | None]) -> dict[str, float]:
        """Single-match prediction helper accepting pre-match differential dict."""
        row = {col: team1_vs_team2_features.get(col, np.nan) for col in self.feature_names}
        p1 = float(self.predict_proba(pd.DataFrame([row]))[0])
        return {
            "team1_win_prob": round(p1, 6),
            "team2_win_prob": round(1.0 - p1, 6),
        }


def save_model_artifact(
    artifact_dir: Path,
    predictor: SymmetricMatchPredictor,
    metadata: dict[str, Any],
) -> None:
    """Persist model pipeline, optional calibrator, approved features, and metadata."""
    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(predictor.estimator, artifact_dir / "model.joblib")
    if predictor.calibrator is not None:
        joblib.dump(predictor.calibrator, artifact_dir / "calibrator.joblib")
    (artifact_dir / "approved_features.json").write_text(
        json.dumps(predictor.feature_names, indent=2), encoding="utf-8"
    )
    (artifact_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def load_model_artifact(artifact_dir: Path) -> SymmetricMatchPredictor:
    """Load a saved model artifact back into a SymmetricMatchPredictor."""
    estimator = joblib.load(artifact_dir / "model.joblib")
    features = json.loads((artifact_dir / "approved_features.json").read_text(encoding="utf-8"))
    meta = json.loads((artifact_dir / "metadata.json").read_text(encoding="utf-8"))
    cal_path = artifact_dir / "calibrator.joblib"
    calibrator = joblib.load(cal_path) if cal_path.exists() else None
    return SymmetricMatchPredictor(
        model_name=meta["model_name"],
        estimator=estimator,
        feature_names=features,
        calibrator=calibrator,
        calibration_method=meta.get("calibration_method", "none"),
        model_version=meta.get("model_version", MODEL_VERSION),
        training_cutoff_date=meta.get("training_cutoff_date", ""),
    )
