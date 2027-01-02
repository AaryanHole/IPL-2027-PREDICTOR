"""Rolling-window calibration monitoring, season breakdown, and drift detection."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.prediction.phase20.evaluation_protocol import clip_probs, compute_ece
from src.prediction.phase21.drift_detection import detect_page_hinkley_drift
from src.prediction.phase23.calibration_metrics import compute_full_calibration_metrics


def compute_season_calibration(
    df_preds: pd.DataFrame, prob_col: str = "p1"
) -> list[dict[str, Any]]:
    """Season-wise calibration reliability across chronological seasons."""
    rows: list[dict[str, Any]] = []
    for yr in sorted(df_preds["season_year"].unique().tolist()):
        sub = df_preds[df_preds["season_year"] == yr]
        y = sub["y1"].to_numpy(dtype=int)
        p = clip_probs(sub[prob_col].to_numpy(dtype=float))
        metrics = compute_full_calibration_metrics(y, p, n_bins=5)
        rows.append(
            {
                "season": int(yr),
                "is_holdout": bool(int(yr) == 2026),
                "mean_predicted": round(float(p.mean()), 5),
                "observed_rate": round(float(y.mean()), 5),
                "bias": round(float(y.mean() - p.mean()), 5),
                **metrics,
            }
        )
    return rows


def compute_rolling_calibration(
    df_preds: pd.DataFrame,
    prob_col: str = "p1",
    window: int = 50,
    step: int = 10,
) -> list[dict[str, Any]]:
    """Chronological rolling-window calibration stability tracker."""
    y_all = df_preds["y1"].to_numpy(dtype=int)
    p_all = clip_probs(df_preds[prob_col].to_numpy(dtype=float))
    s_all = df_preds["season_year"].to_numpy(dtype=int)
    n = len(y_all)
    if n < window:
        return []

    out: list[dict[str, Any]] = []
    for end in range(window, n + 1, step):
        start = end - window
        y_w = y_all[start:end]
        p_w = p_all[start:end]
        brier = float(np.mean((p_w - y_w) ** 2))
        ece = compute_ece(y_w, p_w, n_bins=5)
        out.append(
            {
                "match_end_idx": int(end),
                "season_end": int(s_all[end - 1]),
                "window_size": int(window),
                "rolling_ece": ece,
                "rolling_brier": round(brier, 5),
                "mean_predicted": round(float(p_w.mean()), 5),
                "observed_rate": round(float(y_w.mean()), 5),
                "abs_bias": round(abs(float(y_w.mean() - p_w.mean())), 5),
            }
        )
    return out


def compute_calibration_drift(
    df_preds: pd.DataFrame, prob_col: str = "p1"
) -> dict[str, Any]:
    """Run Page-Hinkley drift test on absolute calibration residuals and Brier scores."""
    y = df_preds["y1"].to_numpy(dtype=int)
    p = clip_probs(df_preds[prob_col].to_numpy(dtype=float))
    abs_err = np.abs(y - p)
    brier_err = (y - p) ** 2
    ph_abs = detect_page_hinkley_drift(abs_err, delta=0.005, threshold=1.5, min_samples=40)
    ph_brier = detect_page_hinkley_drift(brier_err, delta=0.005, threshold=1.5, min_samples=40)
    return {
        "n_matches": int(len(y)),
        "abs_error_drift": ph_abs,
        "brier_drift": ph_brier,
        "summary": (
            "No statistically significant calibration drift detected."
            if not ph_abs["drift_detected"] and not ph_brier["drift_detected"]
            else "Calibration drift alert triggered; inspect window indices before adapting."
        ),
    }
