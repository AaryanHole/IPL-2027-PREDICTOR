"""Chronological expanding-window evaluation, calibration, ablation & bootstrap CIs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.prediction.phase18.form_intelligence import add_recency_form_features
from src.prediction.phase18.venue_intelligence import add_shrunk_venue_features

REPO_ROOT = Path(__file__).resolve().parents[3]
VAL_SEASONS = [2022, 2023, 2024, 2025]
HOLDOUT_SEASON = 2026

FEATURE_SETS = {
    "elo_only": ["elo_diff_pre"],
    "elo_plus_form": ["elo_diff_pre", "p18_recency_wr_diff", "p18_form_momentum_diff", "p18_runs_form_diff", "p18_econ_form_diff"],
    "elo_plus_venue": ["elo_diff_pre", "p18_venue_shrunk_diff", "p18_h2h_shrunk_diff"],
    "elo_plus_consistency": ["elo_diff_pre", "p18_runs_consistency_diff", "p18_wkts_consistency_diff", "p18_death_net_diff"],
    "phase18_full": [
        "elo_diff_pre",
        "p18_recency_wr_diff",
        "p18_form_momentum_diff",
        "p18_runs_consistency_diff",
        "p18_wkts_consistency_diff",
        "p18_runs_form_diff",
        "p18_econ_form_diff",
        "p18_death_net_diff",
        "p18_experience_diff",
        "p18_venue_shrunk_diff",
        "p18_venue_score_shrunk_diff",
        "p18_h2h_shrunk_diff",
    ],
}


def _ece(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 5) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    total = len(y_true)
    if total == 0:
        return 0.0
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (probs >= lo) & (probs < hi if i < n_bins - 1 else probs <= hi)
        if mask.sum() > 0:
            ece += (mask.sum() / total) * abs(float(y_true[mask].mean()) - float(probs[mask].mean()))
    return round(float(ece), 5)


def _metrics(y: np.ndarray, p: np.ndarray) -> dict[str, Any]:
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    return {
        "n_matches": int(len(y)),
        "log_loss": round(float(log_loss(y, pc)), 5),
        "brier_score": round(float(brier_score_loss(y, pc)), 5),
        "roc_auc": round(float(roc_auc_score(y, pc)), 5) if len(np.unique(y)) > 1 else 0.5,
        "accuracy": round(float(((pc >= 0.5).astype(int) == y).mean()), 5),
        "ece": _ece(y, pc),
    }


def _bootstrap_ci(y: np.ndarray, p: np.ndarray, n_boot: int = 1000, seed: int = 42) -> dict[str, list[float]]:
    rng = np.random.default_rng(seed)
    n = len(y)
    lls, aucs = [], []
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yb, pb = y[idx], pc[idx]
        if len(np.unique(yb)) < 2:
            continue
        lls.append(float(log_loss(yb, pb)))
        aucs.append(float(roc_auc_score(yb, pb)))
    return {
        "log_loss_ci95": [round(float(np.percentile(lls, 2.5)), 5), round(float(np.percentile(lls, 97.5)), 5)],
        "roc_auc_ci95": [round(float(np.percentile(aucs, 2.5)), 5), round(float(np.percentile(aucs, 97.5)), 5)],
    }


def _fit_predict_cv(df: pd.DataFrame, cols: list[str], model_kind: str = "logreg", c_val: float = 0.05) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[int, dict[str, Any]]]:
    """Symmetric expanding-window CV: trains on `(X, y)` + mirrored `(-X, 1-y)` to prevent team1 bias."""
    oof_y, oof_p = [], []
    season_breakdown: dict[int, dict[str, Any]] = {}

    def _make():
        if model_kind == "hgb":
            return HistGradientBoostingClassifier(max_depth=2, learning_rate=0.03, max_iter=60, min_samples_leaf=25, random_state=42)
        return Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=c_val, max_iter=500, random_state=42))])

    for yr in VAL_SEASONS:
        tr = df[df["season_year"] < yr]
        va = df[df["season_year"] == yr]
        X_tr = tr[cols].to_numpy(dtype=float)
        y_tr = tr["target_team1_win"].to_numpy(dtype=int)
        # Antisymmetric augmentation enforces P(A,B) + P(B,A) = 1.0
        X_aug = np.vstack([X_tr, -X_tr])
        y_aug = np.concatenate([y_tr, 1 - y_tr])

        clf = _make()
        clf.fit(X_aug, y_aug)
        X_va = va[cols].to_numpy(dtype=float)
        y_va = va["target_team1_win"].to_numpy(dtype=int)
        p_va = clf.predict_proba(X_va)[:, 1]
        oof_y.append(y_va)
        oof_p.append(p_va)
        season_breakdown[yr] = _metrics(y_va, p_va)

    # Fit final pre-holdout model strictly on < 2026
    tr_full = df[df["season_year"] < HOLDOUT_SEASON]
    ho = df[df["season_year"] == HOLDOUT_SEASON]
    X_f = tr_full[cols].to_numpy(dtype=float)
    y_f = tr_full["target_team1_win"].to_numpy(dtype=int)
    clf_f = _make()
    clf_f.fit(np.vstack([X_f, -X_f]), np.concatenate([y_f, 1 - y_f]))
    y_ho = ho["target_team1_win"].to_numpy(dtype=int)
    p_ho = clf_f.predict_proba(ho[cols].to_numpy(dtype=float))[:, 1]

    return np.concatenate(oof_y), np.concatenate(oof_p), y_ho, p_ho, season_breakdown


def run_phase18_optimization(dataset_path: Path | None = None) -> dict[str, Any]:
    path = dataset_path or (REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet")
    raw = pd.read_parquet(path)
    decisive = raw[(raw["target_outcome_type"] == "normal") & raw["target_team1_win"].notna()].copy()
    decisive = decisive.sort_values(["date", "match_id"], kind="mergesort").reset_index(drop=True)
    decisive["target_team1_win"] = decisive["target_team1_win"].astype(int)

    df = add_shrunk_venue_features(add_recency_form_features(decisive))

    models: dict[str, Any] = {}
    oof_store: dict[str, np.ndarray] = {}
    ho_store: dict[str, np.ndarray] = {}
    y_oof_ref: np.ndarray | None = None
    y_ho_ref: np.ndarray | None = None

    configs = [
        ("elo_baseline", "elo_only", "logreg", 0.5),
        ("elo_plus_form_logreg", "elo_plus_form", "logreg", 0.05),
        ("elo_plus_venue_logreg", "elo_plus_venue", "logreg", 0.05),
        ("elo_plus_consistency_logreg", "elo_plus_consistency", "logreg", 0.05),
        ("phase18_full_logreg", "phase18_full", "logreg", 0.02),
        ("phase18_hgb", "phase18_full", "hgb", 0.0),
    ]
    for name, fset, kind, c_val in configs:
        y_oof, p_oof, y_ho, p_ho, by_yr = _fit_predict_cv(df, FEATURE_SETS[fset], model_kind=kind, c_val=c_val)
        y_oof_ref, y_ho_ref = y_oof, y_ho
        oof_store[name], ho_store[name] = p_oof, p_ho
        models[name] = {
            "feature_set": fset,
            "n_features": len(FEATURE_SETS[fset]),
            "oof_2022_2025": _metrics(y_oof, p_oof),
            "holdout_2026": _metrics(y_ho, p_ho),
            "holdout_2026_bootstrap_ci": _bootstrap_ci(y_ho, p_ho),
            "by_season_2022_2025": {str(k): v for k, v in by_yr.items()},
        }

    # Constrained ensemble (50% elo_baseline + 50% elo_plus_form_logreg) — zero holdout tuning
    assert y_oof_ref is not None and y_ho_ref is not None
    ens_oof = 0.5 * oof_store["elo_baseline"] + 0.5 * oof_store["elo_plus_form_logreg"]
    ens_ho = 0.5 * ho_store["elo_baseline"] + 0.5 * ho_store["elo_plus_form_logreg"]
    models["constrained_ensemble_50_50"] = {
        "feature_set": "blend(elo_baseline, elo_plus_form_logreg)",
        "n_features": len(FEATURE_SETS["elo_plus_form"]),
        "oof_2022_2025": _metrics(y_oof_ref, ens_oof),
        "holdout_2026": _metrics(y_ho_ref, ens_ho),
        "holdout_2026_bootstrap_ci": _bootstrap_ci(y_ho_ref, ens_ho),
    }

    # Calibration check on elo_baseline strictly fitted on OOF 2022-2025 (zero 2026 access)
    base_oof, base_ho = oof_store["elo_baseline"], ho_store["elo_baseline"]
    platt = LogisticRegression(C=1.0, max_iter=500)
    platt.fit(base_oof.reshape(-1, 1), y_oof_ref)
    platt_ho = platt.predict_proba(base_ho.reshape(-1, 1))[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(base_oof, y_oof_ref)
    iso_ho = iso.predict(base_ho)

    # Select strictly by lowest OOF 2022-2025 log_loss
    best_name = min(models.keys(), key=lambda k: models[k]["oof_2022_2025"]["log_loss"])
    baseline_ll = models["elo_baseline"]["oof_2022_2025"]["log_loss"]
    best_ll = models[best_name]["oof_2022_2025"]["log_loss"]
    retain_baseline = (baseline_ll - best_ll) < 0.002  # Require meaningful margin over baseline

    return {
        "phase": 18,
        "dataset_summary": {
            "total_decisive_matches": int(len(df)),
            "oof_2022_2025_matches": int(len(y_oof_ref)),
            "locked_holdout_2026_matches": int(len(y_ho_ref)),
        },
        "models": models,
        "calibration_check_on_elo_baseline": {
            "uncalibrated_2026": _metrics(y_ho_ref, base_ho),
            "platt_sigmoid_2026": _metrics(y_ho_ref, platt_ho),
            "isotonic_2026": _metrics(y_ho_ref, iso_ho),
            "platt_coef": round(float(platt.coef_[0][0]), 4),
            "note": "Fitted strictly on 2022-2025 OOF predictions; 2026 holdout untouched during fitting.",
        },
        "best_by_oof_log_loss": best_name,
        "oof_improvement_over_elo_ll": round(baseline_ll - best_ll, 5),
        "recommendation": (
            "retain_elo_baseline"
            if retain_baseline
            else f"candidate_{best_name}_shows_modest_oof_gain"
        ),
        "feature_sets": FEATURE_SETS,
    }
