"""
Probability quality, classification, and calibration evaluation utilities.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) over equal-width probability bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            ece += (cnt / n) * abs(float(y_true[mask].mean()) - float(y_prob[mask].mean()))
    return float(ece)


def evaluate_predictions(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    """Compute full suite of probabilistic and thresholded classification metrics."""
    p = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    y = np.asarray(y_true, dtype=int)
    pred = (p >= threshold).astype(int)
    cm = confusion_matrix(y, pred, labels=[0, 1]).tolist()
    return {
        "n_matches": int(len(y)),
        "log_loss": round(float(log_loss(y, p, labels=[0, 1])), 5),
        "brier_score": round(float(brier_score_loss(y, p)), 5),
        "roc_auc": round(float(roc_auc_score(y, p)), 5) if len(np.unique(y)) > 1 else None,
        "accuracy": round(float(accuracy_score(y, pred)), 5),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 5),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 5),
        "f1_score": round(float(f1_score(y, pred, zero_division=0)), 5),
        "ece": round(compute_ece(y, p, n_bins=10), 5),
        "mean_predicted_prob": round(float(p.mean()), 5),
        "observed_positive_rate": round(float(y.mean()), 5),
        "confusion_matrix": cm,
    }


def fit_calibrator(method: str, probs_train: np.ndarray, y_train: np.ndarray) -> Any | None:
    """Fit post-hoc probability calibrator strictly on provided OOF validation data."""
    p = np.clip(np.asarray(probs_train, dtype=float), 1e-6, 1.0 - 1e-6)
    y = np.asarray(y_train, dtype=int)
    if method == "none":
        return None
    if method == "sigmoid":
        lr = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
        lr.fit(p.reshape(-1, 1), y)
        return lr
    if method == "isotonic":
        iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
        iso.fit(p, y)
        return iso
    raise ValueError(f"Unknown calibration method: {method!r}")


def apply_calibrator_symmetric(method: str, calibrator: Any | None, probs: np.ndarray) -> np.ndarray:
    """Apply fitted calibrator symmetrically so swapping teams sums to 1.0."""
    p = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
    if method == "none" or calibrator is None:
        return p
    if method == "sigmoid":
        cf = calibrator.predict_proba(p.reshape(-1, 1))[:, 1]
        cr = calibrator.predict_proba((1.0 - p).reshape(-1, 1))[:, 1]
    else:
        cf = calibrator.predict(p)
        cr = calibrator.predict(1.0 - p)
    return np.clip(0.5 * (cf + (1.0 - cr)), 1e-6, 1.0 - 1e-6)


def evaluate_calibration_loso(
    oof_probs: np.ndarray,
    oof_y: np.ndarray,
    oof_seasons: np.ndarray,
) -> dict[str, dict[str, Any]]:
    """
    Evaluate uncalibrated, sigmoid, and isotonic calibration using
    Leave-One-Season-Out CV across validation seasons (2022-2025 ONLY).

    Never accesses the locked 2026 holdout.
    """
    results: dict[str, dict[str, Any]] = {}
    unique_seasons = sorted(int(s) for s in np.unique(oof_seasons))

    for method in ("none", "sigmoid", "isotonic"):
        cal_preds = np.zeros_like(oof_probs, dtype=float)
        if method == "none":
            cal_preds = oof_probs.copy()
        else:
            for s in unique_seasons:
                tr_mask = oof_seasons != s
                va_mask = oof_seasons == s
                cal = fit_calibrator(method, oof_probs[tr_mask], oof_y[tr_mask])
                cal_preds[va_mask] = apply_calibrator_symmetric(method, cal, oof_probs[va_mask])
        results[method] = evaluate_predictions(oof_y, cal_preds)

    return results
