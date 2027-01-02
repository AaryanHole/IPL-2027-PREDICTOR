"""Lightweight statistical drift detectors: Page-Hinkley & Population Stability Index (PSI)."""

from __future__ import annotations

from typing import Any

import numpy as np


def compute_psi(expected: np.ndarray, actual: np.ndarray, n_bins: int = 6) -> float:
    """Population Stability Index comparing reference vs target feature distributions.

    Interpretation: `< 0.10` stable, `0.10–0.20` moderate shift, `>= 0.20` major shift.
    """
    e = np.asarray(expected, dtype=float)
    a = np.asarray(actual, dtype=float)
    e = e[np.isfinite(e)]
    a = a[np.isfinite(a)]
    if len(e) < 10 or len(a) < 10:
        return 0.0
    edges = np.quantile(e, np.linspace(0.0, 1.0, n_bins + 1))
    edges[0] -= 1e-6
    edges[-1] += 1e-6
    edges = np.unique(edges)
    if len(edges) < 3:
        return 0.0
    e_counts, _ = np.histogram(e, bins=edges)
    a_counts, _ = np.histogram(a, bins=edges)
    e_pct = np.clip(e_counts / max(1, e_counts.sum()), 1e-4, 1.0)
    a_pct = np.clip(a_counts / max(1, a_counts.sum()), 1e-4, 1.0)
    return round(float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct))), 5)


def detect_page_hinkley_drift(
    errors: np.ndarray,
    delta: float = 0.005,
    threshold: float = 1.5,
    min_samples: int = 40,
) -> dict[str, Any]:
    """One-sided Page-Hinkley test flagging sustained increases in prediction error."""
    arr = np.asarray(errors, dtype=float)
    if len(arr) < min_samples:
        return {"drift_detected": False, "alert_indices": [], "max_ph_stat": 0.0, "min_samples_met": False}

    mean_e = 0.0
    m_t = 0.0
    min_m = 0.0
    max_stat = 0.0
    alerts: list[int] = []

    for i, x in enumerate(arr, start=1):
        mean_e = mean_e + (x - mean_e) / i
        m_t = m_t + (x - mean_e - delta)
        min_m = min(min_m, m_t)
        ph_stat = m_t - min_m
        max_stat = max(max_stat, ph_stat)
        if i >= min_samples and ph_stat > threshold:
            alerts.append(i - 1)
            # Reset cumulative tracker after alert to detect subsequent regimes cleanly
            m_t = 0.0
            min_m = 0.0

    return {
        "drift_detected": len(alerts) > 0,
        "alert_count": len(alerts),
        "alert_indices": alerts,
        "max_ph_stat": round(float(max_stat), 4),
        "threshold": threshold,
        "delta": delta,
        "min_samples_met": True,
    }
