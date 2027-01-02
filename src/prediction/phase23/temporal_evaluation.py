"""Strict chronological walk-forward calibration evaluation for Phase 23."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.prediction.phase20.canonical_dataset import load_canonical_decisive_matches
from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, HOLDOUT_SEASON, OOF_SEASONS
from src.prediction.phase20.paired_comparison import paired_bootstrap_diff
from src.prediction.phase23.calibration_metrics import (
    compute_full_calibration_metrics,
    compute_reliability_bins,
)
from src.prediction.phase23.calibrators import (
    fit_predict_beta,
    fit_predict_isotonic,
    fit_predict_platt,
    fit_predict_temperature,
)

EXTENDED_START_SEASON = 2015


def build_extended_damped_elo_oof(
    df: pd.DataFrame | None = None,
    c_val: float = 0.5,
    start_season: int = EXTENDED_START_SEASON,
) -> pd.DataFrame:
    """Generate strictly chronological OOF predictions of `phase18_damped_elo`.

    Uses `season_year < yr` exclusively to fit each season's antisymmetric LogReg damper.
    """
    data = df if df is not None else load_canonical_decisive_matches()
    seasons = sorted(int(s) for s in data["season_year"].unique() if int(s) >= start_season)
    rows: list[dict[str, Any]] = []
    for yr in seasons:
        tr = data[data["season_year"] < yr]
        va = data[data["season_year"] == yr]
        if len(tr) < 50 or len(va) == 0:
            continue
        x_tr = tr[["elo_diff_pre"]].to_numpy(dtype=float)
        y_tr = tr["target_team1_win"].to_numpy(dtype=int)
        clf = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=c_val, max_iter=500, random_state=DEFAULT_SEED)),
            ]
        )
        clf.fit(np.vstack([x_tr, -x_tr]), np.concatenate([y_tr, 1 - y_tr]))
        p_va = clf.predict_proba(va[["elo_diff_pre"]].to_numpy(dtype=float))[:, 1]
        for mid, y1, p1 in zip(
            va["match_id"].astype(str),
            va["target_team1_win"].astype(int),
            p_va,
        ):
            rows.append(
                {
                    "match_id": mid,
                    "season_year": yr,
                    "p1": float(p1),
                    "y1": int(y1),
                }
            )
    return pd.DataFrame(rows)


def run_walk_forward_calibration_benchmark(
    oof_df: pd.DataFrame | None = None,
    n_boot: int = 2000,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Compare uncalibrated baseline vs 4 walk-forward post-hoc calibrators.

    For each season `yr` in `[2022, 2023, 2024, 2025]` and locked `[2026]`,
    every calibrator is fitted STRICTLY on earlier OOF predictions (`season_year < yr`).
    """
    ext = oof_df if oof_df is not None else build_extended_damped_elo_oof()
    target_seasons = OOF_SEASONS + [HOLDOUT_SEASON]

    preds: dict[str, list[dict[str, Any]]] = {
        "uncalibrated_baseline": [],
        "platt_scaling": [],
        "temperature_scaling": [],
        "isotonic_regression": [],
        "beta_calibration": [],
    }
    learned_temperatures: dict[str, float] = {}
    calibration_train_counts: dict[str, int] = {}

    for yr in target_seasons:
        tr = ext[ext["season_year"] < yr]
        va = ext[ext["season_year"] == yr]
        p_tr = tr["p1"].to_numpy(dtype=float)
        y_tr = tr["y1"].to_numpy(dtype=int)
        p_va = va["p1"].to_numpy(dtype=float)
        y_va = va["y1"].to_numpy(dtype=int)
        mids = va["match_id"].astype(str).tolist()
        calibration_train_counts[str(yr)] = int(len(tr))

        p_platt = fit_predict_platt(p_tr, y_tr, p_va)
        p_temp, t_opt = fit_predict_temperature(p_tr, y_tr, p_va)
        learned_temperatures[str(yr)] = t_opt
        p_iso = fit_predict_isotonic(p_tr, y_tr, p_va)
        p_beta = fit_predict_beta(p_tr, y_tr, p_va)

        method_arrays = {
            "uncalibrated_baseline": p_va,
            "platt_scaling": p_platt,
            "temperature_scaling": p_temp,
            "isotonic_regression": p_iso,
            "beta_calibration": p_beta,
        }
        for name, arr in method_arrays.items():
            for mid, y1, p1 in zip(mids, y_va, arr):
                preds[name].append(
                    {"match_id": mid, "season_year": yr, "p1": float(p1), "y1": int(y1)}
                )

    pred_dfs = {k: pd.DataFrame(v) for k, v in preds.items()}
    base_oof = pred_dfs["uncalibrated_baseline"]
    base_val = base_oof[base_oof["season_year"].isin(OOF_SEASONS)]
    base_hold = base_oof[base_oof["season_year"] == HOLDOUT_SEASON]

    base_val_metrics = compute_full_calibration_metrics(
        base_val["y1"].to_numpy(dtype=int), base_val["p1"].to_numpy(dtype=float)
    )
    base_hold_metrics = compute_full_calibration_metrics(
        base_hold["y1"].to_numpy(dtype=int), base_hold["p1"].to_numpy(dtype=float)
    )

    method_summaries: list[dict[str, Any]] = []
    reliability_by_method: dict[str, list[dict[str, Any]]] = {}

    for name, mdf in pred_dfs.items():
        m_val = mdf[mdf["season_year"].isin(OOF_SEASONS)]
        m_hold = mdf[mdf["season_year"] == HOLDOUT_SEASON]
        val_metrics = compute_full_calibration_metrics(
            m_val["y1"].to_numpy(dtype=int), m_val["p1"].to_numpy(dtype=float)
        )
        hold_metrics = compute_full_calibration_metrics(
            m_hold["y1"].to_numpy(dtype=int), m_hold["p1"].to_numpy(dtype=float)
        )
        reliability_by_method[name] = compute_reliability_bins(
            m_val["y1"].to_numpy(dtype=int), m_val["p1"].to_numpy(dtype=float), n_bins=5
        )
        entry: dict[str, Any] = {
            "method": name,
            "oof_2022_2025": val_metrics,
            "locked_holdout_2026": hold_metrics,
        }
        if name != "uncalibrated_baseline":
            entry["paired_vs_baseline"] = paired_bootstrap_diff(
                base_val["y1"].to_numpy(dtype=int),
                base_val["p1"].to_numpy(dtype=float),
                m_val["p1"].to_numpy(dtype=float),
                n_boot=n_boot,
                seed=seed,
            )
            entry["paired_vs_baseline_holdout_2026"] = paired_bootstrap_diff(
                base_hold["y1"].to_numpy(dtype=int),
                base_hold["p1"].to_numpy(dtype=float),
                m_hold["p1"].to_numpy(dtype=float),
                n_boot=n_boot,
                seed=seed,
            )
        method_summaries.append(entry)

    return {
        "extended_oof_df": ext,
        "prediction_frames": pred_dfs,
        "calibration_train_counts": calibration_train_counts,
        "learned_temperatures": learned_temperatures,
        "baseline_oof_metrics": base_val_metrics,
        "baseline_holdout_metrics": base_hold_metrics,
        "method_summaries": method_summaries,
        "reliability_bins_2022_2025": reliability_by_method,
    }
