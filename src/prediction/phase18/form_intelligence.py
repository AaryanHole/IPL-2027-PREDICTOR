"""Leak-free recency-weighted form, consistency, and opponent-adjusted team features."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_recency_form_features(df: pd.DataFrame) -> pd.DataFrame:
    """Derive strictly pre-match antisymmetric form & consistency differentials.

    Uses only pre-computed strictly-prior columns from `historical_feature_dataset.parquet`
    so zero future information or target leakage can enter.
    """
    out = df.copy()

    def _safe_diff(c1: str, c2: str) -> pd.Series:
        s1 = pd.to_numeric(out[c1], errors="coerce")
        s2 = pd.to_numeric(out[c2], errors="coerce")
        return (s1 - s2).fillna(0.0)

    # Exponentially recency-weighted win-rate composite (more weight on last5 than last10/career)
    w_wr_1 = (
        0.50 * pd.to_numeric(out["t1_win_rate_last5"], errors="coerce").fillna(0.5)
        + 0.30 * pd.to_numeric(out["t1_win_rate_last10"], errors="coerce").fillna(0.5)
        + 0.20 * pd.to_numeric(out["t1_win_rate_career"], errors="coerce").fillna(0.5)
    )
    w_wr_2 = (
        0.50 * pd.to_numeric(out["t2_win_rate_last5"], errors="coerce").fillna(0.5)
        + 0.30 * pd.to_numeric(out["t2_win_rate_last10"], errors="coerce").fillna(0.5)
        + 0.20 * pd.to_numeric(out["t2_win_rate_career"], errors="coerce").fillna(0.5)
    )
    out["p18_recency_wr_diff"] = w_wr_1 - w_wr_2

    # Form acceleration (recent 5 vs career baseline — positive = heating up)
    t1_accel = pd.to_numeric(out["t1_win_rate_last5"], errors="coerce").fillna(0.5) - pd.to_numeric(
        out["t1_win_rate_career"], errors="coerce"
    ).fillna(0.5)
    t2_accel = pd.to_numeric(out["t2_win_rate_last5"], errors="coerce").fillna(0.5) - pd.to_numeric(
        out["t2_win_rate_career"], errors="coerce"
    ).fillna(0.5)
    out["p18_form_momentum_diff"] = t1_accel - t2_accel

    # Batting & bowling consistency differential (lower std = more consistent)
    out["p18_runs_consistency_diff"] = -_safe_diff("t1_runs_std_last10", "t2_runs_std_last10")
    out["p18_wkts_consistency_diff"] = -_safe_diff("t1_wkts_std_last10", "t2_wkts_std_last10")

    # Recency-weighted scoring vs conceding balance (runs/inn last5 - opponent economy last5 proxy)
    out["p18_runs_form_diff"] = _safe_diff("t1_runs_per_inn_last5", "t2_runs_per_inn_last5")
    out["p18_econ_form_diff"] = -_safe_diff("t1_bowl_econ_last5", "t2_bowl_econ_last5")  # higher = tighter bowling

    # Phase balance differential (death batting RPO - death bowling economy)
    t1_death_net = pd.to_numeric(out["t1_bat_death_rpo"], errors="coerce").fillna(9.5) - pd.to_numeric(
        out["t1_bowl_death_econ"], errors="coerce"
    ).fillna(9.5)
    t2_death_net = pd.to_numeric(out["t2_bat_death_rpo"], errors="coerce").fillna(9.5) - pd.to_numeric(
        out["t2_bowl_death_econ"], errors="coerce"
    ).fillna(9.5)
    out["p18_death_net_diff"] = t1_death_net - t2_death_net

    # Experience differential (log1p dampens huge franchise age gaps)
    n1 = np.log1p(pd.to_numeric(out["t1_matches_prior"], errors="coerce").fillna(0.0).clip(lower=0.0))
    n2 = np.log1p(pd.to_numeric(out["t2_matches_prior"], errors="coerce").fillna(0.0).clip(lower=0.0))
    out["p18_experience_diff"] = n1 - n2

    return out
