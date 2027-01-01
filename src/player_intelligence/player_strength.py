"""
Shrinkage-adjusted player strength indices (0–100 scale, neutral prior = 50.0).

Uses empirical-Bayes sample shrinkage so players with few IPL balls are pulled
conservatively toward league average rather than treated as 0 or extreme outliers.
Missing/insufficient historical data sets `has_reliable_rating = False`.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

# Shrinkage pseudo-sample sizes (equivalent prior balls).
BAT_SHRINKAGE_BALLS = 180.0
BOWL_SHRINKAGE_BALLS = 180.0

# League-average T20 reference benchmarks (2008-2026 regular IPL innings).
REF_BAT_SR = 132.0
REF_BAT_RPI = 22.0
REF_BOWL_ECON = 8.20
REF_BOWL_WPB = 1.0 / 21.0  # ~1 wicket every 21 legal balls


def _clamp(val: float, lo: float = 15.0, hi: float = 95.0) -> float:
    return max(lo, min(hi, val))


def compute_player_strength_scores(row: dict[str, Any]) -> dict[str, Any]:
    """Compute explainable batting, bowling, and overall strength indices (0–100)."""
    bat_balls = float(row.get("bat_balls") or 0.0)
    bowl_balls = float(row.get("bowl_balls") or 0.0)

    # Batting score (shrinkage-adjusted SR + runs/inn blend)
    if bat_balls > 0:
        w_bat = bat_balls / (bat_balls + BAT_SHRINKAGE_BALLS)
        raw_sr = float(row["bat_sr"]) if pd.notna(row.get("bat_sr")) else REF_BAT_SR
        raw_rpi = float(row["bat_runs_per_inn"]) if pd.notna(row.get("bat_runs_per_inn")) else REF_BAT_RPI
        shrunk_sr = w_bat * raw_sr + (1.0 - w_bat) * REF_BAT_SR
        shrunk_rpi = w_bat * raw_rpi + (1.0 - w_bat) * REF_BAT_RPI
        # Incorporate recent form modestly when available (20% recent / 80% career)
        if pd.notna(row.get("recent_bat_sr")):
            shrunk_sr = 0.80 * shrunk_sr + 0.20 * float(row["recent_bat_sr"])
        bat_rating = _clamp(50.0 + (shrunk_sr - REF_BAT_SR) * 0.45 + (shrunk_rpi - REF_BAT_RPI) * 0.70)
    else:
        bat_rating = None

    # Bowling score (shrinkage-adjusted economy + wickets/ball blend)
    if bowl_balls > 0:
        w_bowl = bowl_balls / (bowl_balls + BOWL_SHRINKAGE_BALLS)
        raw_econ = float(row["bowl_econ"]) if pd.notna(row.get("bowl_econ")) else REF_BOWL_ECON
        raw_wpb = (float(row.get("bowl_wickets") or 0.0) / bowl_balls)
        shrunk_econ = w_bowl * raw_econ + (1.0 - w_bowl) * REF_BOWL_ECON
        shrunk_wpb = w_bowl * raw_wpb + (1.0 - w_bowl) * REF_BOWL_WPB
        if pd.notna(row.get("recent_bowl_econ")):
            shrunk_econ = 0.80 * shrunk_econ + 0.20 * float(row["recent_bowl_econ"])
        bowl_rating = _clamp(50.0 + (REF_BOWL_ECON - shrunk_econ) * 8.5 + (shrunk_wpb - REF_BOWL_WPB) * 650.0)
    else:
        bowl_rating = None

    # Overall rating: best discipline for specialists, synergy bonus for true all-rounders.
    has_bat = bat_rating is not None and bat_balls >= 30
    has_bowl = bowl_rating is not None and bowl_balls >= 30
    if has_bat and has_bowl:
        assert bat_rating is not None and bowl_rating is not None
        high, low = max(bat_rating, bowl_rating), min(bat_rating, bowl_rating)
        # All-rounder value adds 30% of secondary discipline contribution above neutral.
        overall = _clamp(high + 0.30 * max(0.0, low - 45.0))
        reliable = True
    elif has_bat:
        overall = bat_rating
        reliable = True
    elif has_bowl:
        overall = bowl_rating
        reliable = True
    else:
        overall = None
        reliable = False

    def _r(v: float | None) -> float | None:
        return round(v, 2) if v is not None and not math.isnan(v) else None

    return {
        "batting_rating": _r(bat_rating),
        "bowling_rating": _r(bowl_rating),
        "overall_rating": _r(overall),
        "has_reliable_rating": reliable,
        "confidence_weight": round(
            (bat_balls + bowl_balls) / (bat_balls + bowl_balls + 240.0), 3
        ),
    }
