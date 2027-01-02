"""Shared canonical evaluation protocol (identical clipping, metrics, and seeds)."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

PROB_EPS = 1e-6
DEFAULT_SEED = 42
OOF_SEASONS = [2022, 2023, 2024, 2025]
HOLDOUT_SEASON = 2026


def clip_probs(probs: np.ndarray, eps: float = PROB_EPS) -> np.ndarray:
    return np.clip(np.asarray(probs, dtype=float), eps, 1.0 - eps)


def compute_ece(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 5) -> float:
    y = np.asarray(y_true, dtype=int)
    p = clip_probs(probs)
    n = len(y)
    if n == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p < hi if i < n_bins - 1 else p <= hi)
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(float(y[mask].mean()) - float(p[mask].mean()))
    return round(float(ece), 5)


def compute_metrics(y_true: np.ndarray, probs: np.ndarray) -> dict[str, Any]:
    y = np.asarray(y_true, dtype=int)
    p = clip_probs(probs)
    return {
        "n_matches": int(len(y)),
        "log_loss": round(float(log_loss(y, p)), 5),
        "brier_score": round(float(brier_score_loss(y, p)), 5),
        "roc_auc": round(float(roc_auc_score(y, p)), 5) if len(np.unique(y)) > 1 else 0.5,
        "accuracy": round(float(((p >= 0.5).astype(int) == y).mean()), 5),
        "ece": compute_ece(y, p),
        "mean_abs_edge": round(float(np.abs(p - 0.5).mean()), 5),
    }
