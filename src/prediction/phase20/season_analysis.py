"""Season-by-season evaluation breakdown helper."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.prediction.phase20.evaluation_protocol import compute_metrics


def analyze_by_season(pred_df: pd.DataFrame) -> dict[str, Any]:
    out: dict[str, Any] = {}
    era_18_21 = pred_df[(pred_df["season_year"] >= 2018) & (pred_df["season_year"] <= 2021)]
    if not era_18_21.empty:
        out["2018_2021"] = compute_metrics(
            era_18_21["y1"].to_numpy(dtype=int), era_18_21["p1"].to_numpy(dtype=float)
        )
    for yr in (2022, 2023, 2024, 2025, 2026):
        sub = pred_df[pred_df["season_year"] == yr]
        if not sub.empty:
            out[str(yr)] = compute_metrics(
                sub["y1"].to_numpy(dtype=int), sub["p1"].to_numpy(dtype=float)
            )
    return out
