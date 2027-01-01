"""
Explicit approved feature specification, binary target preparation,
antisymmetric Team-1/Team-2 feature construction, and chronological
expanding-window split definitions for Phase 3.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

# Fixed validation & locked holdout seasons (strictly chronological).
VALIDATION_SEASONS: tuple[int, ...] = (2022, 2023, 2024, 2025)
LOCKED_HOLDOUT_SEASON: int = 2026

# Elo-only baseline approved feature list.
APPROVED_ELO_FEATURES: list[str] = ["elo_diff_pre"]

# Approved antisymmetric pre-match differential features (Team 1 - Team 2).
# Every feature negates cleanly when Team 1 and Team 2 are swapped.
APPROVED_DIFF_FEATURES: list[str] = [
    "elo_diff_pre",
    "diff_win_rate_career",
    "diff_win_rate_last5",
    "diff_win_rate_last10",
    "diff_runs_per_inn_last5",
    "diff_runs_per_inn_last10",
    "diff_runs_std_last10",
    "diff_bat_sr_career",
    "diff_bat_boundary_pct_career",
    "diff_bat_pp_rpo",
    "diff_bat_mid_rpo",
    "diff_bat_death_rpo",
    "diff_bowl_econ_career",
    "diff_bowl_econ_last5",
    "diff_bowl_dot_pct_career",
    "diff_bowl_death_econ",
    "diff_wkts_per_inn_last5",
    "diff_venue_win_rate_prior",
    "h2h_diff_centered",
    "h2h_last5_diff_centered",
]

# Documented exclusions (never enter the pre-match prediction model).
EXCLUDED_FEATURES_DOCUMENTED: dict[str, str] = {
    "target_*": "Post-match outcome labels (direct target leakage).",
    "winner_raw / match_won_by / win_outcome": "Post-match outcome fields.",
    "player_of_match / final innings totals": "Post-match statistics unavailable before match start.",
    "super_over_occurred / eliminator_*": "Post-match tie-breaker outcomes.",
    "toss_winner / toss_decision": "Excluded from pre-toss match prediction model (not known before toss).",
    "actual playing XI / player_match_features": "Excluded until independently verified as announced pre-match (IPL 2027 Impact Player / late lineup changes).",
    "venue_avg_inn1_score / venue_chase_win_rate": "Symmetric across Team 1 & Team 2; add no direct Team-1-vs-Team-2 signal without toss/innings assignment.",
    "match_id / date / venue_id / team*_key / franchise_id": "Identifiers / metadata; excluded to prevent memorization of historical team labels.",
}


def _safe_diff(df: pd.DataFrame, col1: str, col2: str) -> pd.Series:
    return pd.to_numeric(df[col1], errors="coerce") - pd.to_numeric(df[col2], errors="coerce")


def prepare_binary_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame, dict[str, Any]]:
    """
    Build clean binary classification dataset from historical_feature_dataset.parquet.

    Target:
      1 = Team 1 wins (normal decisive match)
      0 = Team 2 wins (normal decisive match)

    Ties (16) and no-results (9) are explicitly excluded from binary training/evaluation.
    """
    df_sorted = df.sort_values(["date", "match_id"]).reset_index(drop=True)
    outcome_counts = {str(k): int(v) for k, v in df_sorted["target_outcome_type"].value_counts(dropna=False).items()}

    normal = df_sorted.loc[df_sorted["target_outcome_type"] == "normal"].copy().reset_index(drop=True)
    # Build exact antisymmetric differential feature matrix.
    feat = pd.DataFrame(index=normal.index)
    feat["elo_diff_pre"] = pd.to_numeric(normal["elo_diff_pre"], errors="coerce")
    feat["diff_win_rate_career"] = pd.to_numeric(normal["diff_win_rate_career"], errors="coerce")
    feat["diff_win_rate_last5"] = pd.to_numeric(normal["diff_win_rate_last5"], errors="coerce")
    feat["diff_win_rate_last10"] = pd.to_numeric(normal["diff_win_rate_last10"], errors="coerce")
    feat["diff_runs_per_inn_last5"] = pd.to_numeric(normal["diff_runs_per_inn_last5"], errors="coerce")
    feat["diff_runs_per_inn_last10"] = _safe_diff(normal, "t1_runs_per_inn_last10", "t2_runs_per_inn_last10")
    feat["diff_runs_std_last10"] = _safe_diff(normal, "t1_runs_std_last10", "t2_runs_std_last10")
    feat["diff_bat_sr_career"] = pd.to_numeric(normal["diff_bat_sr_career"], errors="coerce")
    feat["diff_bat_boundary_pct_career"] = _safe_diff(normal, "t1_bat_boundary_pct_career", "t2_bat_boundary_pct_career")
    feat["diff_bat_pp_rpo"] = _safe_diff(normal, "t1_bat_pp_rpo", "t2_bat_pp_rpo")
    feat["diff_bat_mid_rpo"] = _safe_diff(normal, "t1_bat_mid_rpo", "t2_bat_mid_rpo")
    feat["diff_bat_death_rpo"] = pd.to_numeric(normal["diff_bat_death_rpo"], errors="coerce")
    feat["diff_bowl_econ_career"] = pd.to_numeric(normal["diff_bowl_econ_career"], errors="coerce")
    feat["diff_bowl_econ_last5"] = pd.to_numeric(normal["diff_bowl_econ_last5"], errors="coerce")
    feat["diff_bowl_dot_pct_career"] = _safe_diff(normal, "t1_bowl_dot_pct_career", "t2_bowl_dot_pct_career")
    feat["diff_bowl_death_econ"] = pd.to_numeric(normal["diff_bowl_death_econ"], errors="coerce")
    feat["diff_wkts_per_inn_last5"] = _safe_diff(normal, "t1_wkts_per_inn_last5", "t2_wkts_per_inn_last5")
    feat["diff_venue_win_rate_prior"] = _safe_diff(normal, "t1_venue_win_rate_prior", "t2_venue_win_rate_prior")
    # Center H2H win rate around 0.5 so swapping Team 1 and Team 2 cleanly negates it.
    feat["h2h_diff_centered"] = pd.to_numeric(normal["h2h_team1_win_rate_prior"], errors="coerce") - 0.5
    feat["h2h_last5_diff_centered"] = pd.to_numeric(normal["h2h_team1_win_rate_last5"], errors="coerce") - 0.5

    # Guarantee column order matches APPROVED_DIFF_FEATURES.
    feat = feat[APPROVED_DIFF_FEATURES]
    y = normal["target_team1_win"].astype(int).to_numpy()
    meta = normal[["match_id", "date", "season_year", "team1_key", "team2_key", "venue_id"]].copy()

    summary = {
        "total_input_matches": int(len(df_sorted)),
        "outcome_counts_input": outcome_counts,
        "binary_matches_kept": int(len(normal)),
        "excluded_ties": int(outcome_counts.get("tie", 0)),
        "excluded_no_results": int(outcome_counts.get("no_result", 0)),
        "team1_wins": int((y == 1).sum()),
        "team2_wins": int((y == 0).sum()),
        "team1_win_rate": round(float(y.mean()), 4),
    }
    return feat, y, meta, summary


def negate_features(X: pd.DataFrame) -> pd.DataFrame:
    """Return the exact feature matrix corresponding to swapping Team 1 and Team 2."""
    return -X.copy()


def get_expanding_window_splits(
    meta: pd.DataFrame,
    val_seasons: tuple[int, ...] = VALIDATION_SEASONS,
    holdout_season: int = LOCKED_HOLDOUT_SEASON,
) -> tuple[list[tuple[int, np.ndarray, np.ndarray]], np.ndarray, np.ndarray]:
    """
    Generate strictly chronological expanding-window splits by season.

    Returns:
      - splits: list of (val_season, train_indices, val_indices)
      - pre_holdout_train_idx: all indices strictly prior to holdout_season
      - holdout_idx: indices belonging to holdout_season (LOCKED)

    Verifies that no date spans across train and validation boundaries.
    """
    seasons = meta["season_year"].to_numpy()
    dates = meta["date"].to_numpy()
    splits: list[tuple[int, np.ndarray, np.ndarray]] = []

    for vs in val_seasons:
        train_idx = np.where(seasons < vs)[0]
        val_idx = np.where(seasons == vs)[0]
        if len(train_idx) == 0 or len(val_idx) == 0:
            raise ValueError(f"Empty train or validation split for season {vs}")
        if set(dates[train_idx]) & set(dates[val_idx]):
            raise AssertionError(f"Same-date overlap detected in split for season {vs}")
        if dates[train_idx].max() >= dates[val_idx].min():
            raise AssertionError(f"Chronological violation in split for season {vs}")
        splits.append((vs, train_idx, val_idx))

    pre_holdout_train_idx = np.where(seasons < holdout_season)[0]
    holdout_idx = np.where(seasons == holdout_season)[0]
    if set(dates[pre_holdout_train_idx]) & set(dates[holdout_idx]):
        raise AssertionError("Same-date overlap detected between pre-holdout train and locked holdout")

    return splits, pre_holdout_train_idx, holdout_idx
