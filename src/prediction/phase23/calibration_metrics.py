"""Calibration metrics, slope/intercept, reliability bins, and Murphy decomposition."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression

from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, clip_probs, compute_metrics


def _logit(p: np.ndarray) -> np.ndarray:
    cp = clip_probs(p)
    return np.log(cp / (1.0 - cp))


def _wilson_ci(successes: float, n: int, z: float = 1.95996) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    phat = successes / n
    denom = 1.0 + (z * z) / n
    center = (phat + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((phat * (1.0 - phat) + (z * z) / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 5), round(min(1.0, center + half), 5))


def compute_calibration_slope_intercept(
    y_true: np.ndarray, probs: np.ndarray
) -> dict[str, float]:
    """Fit logistic recalibration `logit(y=1) = intercept + slope * logit(p)`.

    Ideal calibration has `intercept = 0.0` and `slope = 1.0`.
    """
    y = np.asarray(y_true, dtype=int)
    p = clip_probs(probs)
    if len(y) < 10 or len(np.unique(y)) < 2 or float(np.std(p)) < 1e-8:
        return {"calibration_intercept": 0.0, "calibration_slope": 1.0}

    x = _logit(p).reshape(-1, 1)
    # Very weak regularization preserves true recalibration slope while preventing divergence
    clf = LogisticRegression(C=100.0, max_iter=500, random_state=DEFAULT_SEED)
    clf.fit(x, y)
    return {
        "calibration_intercept": round(float(clf.intercept_[0]), 5),
        "calibration_slope": round(float(clf.coef_[0][0]), 5),
    }


def compute_murphy_decomposition(
    y_true: np.ndarray, probs: np.ndarray, n_bins: int = 5
) -> dict[str, float]:
    """Murphy (1973) decomposition: `Brier = Reliability - Resolution + Uncertainty`."""
    y = np.asarray(y_true, dtype=float)
    p = clip_probs(probs)
    n = len(y)
    if n == 0:
        return {"reliability": 0.0, "resolution": 0.0, "uncertainty": 0.0}
    y_bar = float(y.mean())
    uncertainty = y_bar * (1.0 - y_bar)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    rel = 0.0
    res = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p < hi if i < n_bins - 1 else p <= hi)
        nk = int(mask.sum())
        if nk > 0:
            pk = float(p[mask].mean())
            yk = float(y[mask].mean())
            rel += (nk / n) * ((pk - yk) ** 2)
            res += (nk / n) * ((yk - y_bar) ** 2)
    return {
        "reliability": round(float(rel), 5),
        "resolution": round(float(res), 5),
        "uncertainty": round(float(uncertainty), 5),
    }


def compute_reliability_bins(
    y_true: np.ndarray,
    probs: np.ndarray,
    n_bins: int = 5,
    strategy: str = "quantile",
) -> list[dict[str, Any]]:
    """Build reliability diagram bins with sample counts and Wilson 95% CIs."""
    y = np.asarray(y_true, dtype=int)
    p = clip_probs(probs)
    if len(y) == 0:
        return []

    if strategy == "quantile":
        edges = np.quantile(p, np.linspace(0.0, 1.0, n_bins + 1))
        edges[0] = min(edges[0], float(p.min()))
        edges[-1] = max(edges[-1], float(p.max()))
        edges = np.unique(edges)
        if len(edges) < 2:
            edges = np.array([float(p.min()) - 1e-6, float(p.max()) + 1e-6])
    else:
        edges = np.linspace(0.0, 1.0, n_bins + 1)

    out: list[dict[str, Any]] = []
    for i in range(len(edges) - 1):
        lo, hi = float(edges[i]), float(edges[i + 1])
        mask = (p >= lo) & (p < hi if i < len(edges) - 2 else p <= hi)
        nk = int(mask.sum())
        if nk == 0:
            continue
        mean_p = float(p[mask].mean())
        obs_rate = float(y[mask].mean())
        ci_lo, ci_hi = _wilson_ci(float(y[mask].sum()), nk)
        out.append(
            {
                "bin": f"{lo:.3f}–{hi:.3f}",
                "bin_low": round(lo, 4),
                "bin_high": round(hi, 4),
                "count": nk,
                "mean_predicted": round(mean_p, 5),
                "observed_rate": round(obs_rate, 5),
                "abs_gap": round(abs(obs_rate - mean_p), 5),
                "signed_gap": round(obs_rate - mean_p, 5),
                "ci95_low": ci_lo,
                "ci95_high": ci_hi,
            }
        )
    return out


def compute_full_calibration_metrics(
    y_true: np.ndarray, probs: np.ndarray, n_bins: int = 5
) -> dict[str, Any]:
    """Combined Phase 20 core metrics + slope/intercept, MCE, and Murphy breakdown."""
    base = compute_metrics(y_true, probs)
    slope_int = compute_calibration_slope_intercept(y_true, probs)
    murphy = compute_murphy_decomposition(y_true, probs, n_bins=n_bins)
    q_bins = compute_reliability_bins(y_true, probs, n_bins=n_bins, strategy="quantile")
    mce_q = round(max((b["abs_gap"] for b in q_bins), default=0.0), 5)
    ece_q = 0.0
    n = max(1, int(len(y_true)))
    for b in q_bins:
        ece_q += (b["count"] / n) * b["abs_gap"]
    return {
        **base,
        "ece_quantile": round(float(ece_q), 5),
        "mce_quantile": mce_q,
        **slope_int,
        **murphy,
    }
