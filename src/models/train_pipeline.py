"""
Phase 3 training, chronological CV, calibration, artifact persistence,
visualization, and locked 2026 holdout evaluation pipeline.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance

from .evaluation import (
    apply_calibrator_symmetric,
    evaluate_calibration_loso,
    evaluate_predictions,
    fit_calibrator,
)
from .features import (
    APPROVED_DIFF_FEATURES,
    EXCLUDED_FEATURES_DOCUMENTED,
    LOCKED_HOLDOUT_SEASON,
    VALIDATION_SEASONS,
    get_expanding_window_splits,
    prepare_binary_dataset,
)
from .registry import (
    MODEL_VERSION,
    RANDOM_SEED,
    SymmetricMatchPredictor,
    build_model_estimators,
    predict_proba_symmetric,
    save_model_artifact,
)


def _save_fig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()


def _extract_feature_importance(
    model_name: str,
    estimator: Any,
    feature_names: list[str],
    X_eval: pd.DataFrame,
    y_eval: np.ndarray,
) -> list[dict[str, Any]]:
    """Extract interpretable feature importance on validation/pre-holdout data."""
    if model_name in ("elo_baseline", "logistic_regression"):
        coefs = estimator.named_steps["clf"].coef_[0]
        rows = [
            {"feature": f, "importance": round(float(abs(c)), 5), "signed_coef": round(float(c), 5)}
            for f, c in zip(feature_names, coefs)
        ]
    else:
        perm = permutation_importance(
            estimator,
            X_eval[feature_names],
            y_eval,
            scoring="neg_log_loss",
            n_repeats=15,
            random_state=RANDOM_SEED,
        )
        rows = [
            {
                "feature": f,
                "importance": round(float(m), 5),
                "std": round(float(s), 5),
            }
            for f, m, s in zip(feature_names, perm.importances_mean, perm.importances_std)
        ]
    rows.sort(key=lambda r: r["importance"], reverse=True)
    return rows


def run_phase3_pipeline(repo_root: Path) -> dict[str, Any]:
    processed_dir = repo_root / "data" / "processed"
    models_dir = repo_root / "models"
    reports_dir = repo_root / "reports"
    fig_dir = reports_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_parquet(processed_dir / "historical_feature_dataset.parquet")
    X_all, y_all, meta, dataset_summary = prepare_binary_dataset(raw_df)
    splits, pre_holdout_idx, holdout_idx = get_expanding_window_splits(
        meta, val_seasons=VALIDATION_SEASONS, holdout_season=LOCKED_HOLDOUT_SEASON
    )

    training_cutoff_date = str(meta.iloc[pre_holdout_idx]["date"].max())
    holdout_min_date = str(meta.iloc[holdout_idx]["date"].min())
    holdout_max_date = str(meta.iloc[holdout_idx]["date"].max())

    # Collect out-of-fold validation predictions across 2022-2025 (strictly pre-2026).
    estimators_template = build_model_estimators(RANDOM_SEED)
    model_names = list(estimators_template.keys())

    cv_results: dict[str, Any] = {}
    oof_store: dict[str, dict[str, np.ndarray]] = {}
    calibration_results: dict[str, Any] = {}
    selected_cal_method: dict[str, str] = {}

    for name in model_names:
        per_season: dict[str, Any] = {}
        oof_probs_list: list[np.ndarray] = []
        oof_y_list: list[np.ndarray] = []
        oof_seasons_list: list[np.ndarray] = []
        oof_idx_list: list[np.ndarray] = []

        for val_season, tr_idx, va_idx in splits:
            fresh_pipe, feat_cols = build_model_estimators(RANDOM_SEED)[name]
            X_tr = X_all.iloc[tr_idx][feat_cols]
            y_tr = y_all[tr_idx]
            X_va = X_all.iloc[va_idx][feat_cols]
            y_va = y_all[va_idx]

            fresh_pipe.fit(X_tr, y_tr)
            p_va = predict_proba_symmetric(fresh_pipe, X_va)

            per_season[str(val_season)] = evaluate_predictions(y_va, p_va)
            oof_probs_list.append(p_va)
            oof_y_list.append(y_va)
            oof_seasons_list.append(np.full(len(va_idx), val_season, dtype=int))
            oof_idx_list.append(va_idx)

        oof_p = np.concatenate(oof_probs_list)
        oof_y = np.concatenate(oof_y_list)
        oof_s = np.concatenate(oof_seasons_list)
        oof_i = np.concatenate(oof_idx_list)

        oof_store[name] = {"probs": oof_p, "y": oof_y, "seasons": oof_s, "indices": oof_i}
        cv_results[name] = {
            "aggregate_oof_2022_2025": evaluate_predictions(oof_y, oof_p),
            "per_season": per_season,
        }

        # Evaluate calibration via LOSO on 2022-2025 ONLY (no peeking at 2026).
        cal_eval = evaluate_calibration_loso(oof_p, oof_y, oof_s)
        calibration_results[name] = cal_eval
        best_cal = min(cal_eval.keys(), key=lambda m: cal_eval[m]["log_loss"])
        selected_cal_method[name] = best_cal

    # Select best overall model strictly by 2022-2025 OOF Log Loss (before touching 2026!).
    best_model_name = min(
        model_names,
        key=lambda m: calibration_results[m][selected_cal_method[m]]["log_loss"],
    )
    best_uncal_model_name = min(
        model_names,
        key=lambda m: cv_results[m]["aggregate_oof_2022_2025"]["log_loss"],
    )

    # Fit final models on ALL pre-holdout data (2008-2025), save artifacts, evaluate ONCE on 2026.
    holdout_results: dict[str, Any] = {}
    feature_importances: dict[str, list[dict[str, Any]]] = {}

    X_pre = X_all.iloc[pre_holdout_idx]
    y_pre = y_all[pre_holdout_idx]
    X_hold = X_all.iloc[holdout_idx]
    y_hold = y_all[holdout_idx]

    for name in model_names:
        final_pipe, feat_cols = build_model_estimators(RANDOM_SEED)[name]
        final_pipe.fit(X_pre[feat_cols], y_pre)

        cal_method = selected_cal_method[name]
        calibrator = fit_calibrator(cal_method, oof_store[name]["probs"], oof_store[name]["y"])

        predictor = SymmetricMatchPredictor(
            model_name=name,
            estimator=final_pipe,
            feature_names=feat_cols,
            calibrator=calibrator,
            calibration_method=cal_method,
            model_version=MODEL_VERSION,
            training_cutoff_date=training_cutoff_date,
        )

        # Locked 2026 holdout evaluation (uncalibrated and selected calibrated)
        p_hold_uncal = predict_proba_symmetric(final_pipe, X_hold[feat_cols])
        p_hold_cal = apply_calibrator_symmetric(cal_method, calibrator, p_hold_uncal)

        holdout_results[name] = {
            "uncalibrated": evaluate_predictions(y_hold, p_hold_uncal),
            "selected_calibration_method": cal_method,
            "calibrated": evaluate_predictions(y_hold, p_hold_cal),
        }

        # Feature importance computed strictly on pre-holdout data (no 2026 leakage).
        fi = _extract_feature_importance(name, final_pipe, feat_cols, X_pre, y_pre)
        feature_importances[name] = fi

        # Save artifact
        artifact_meta = {
            "model_name": name,
            "model_version": MODEL_VERSION,
            "random_seed": RANDOM_SEED,
            "training_cutoff_date": training_cutoff_date,
            "training_matches": int(len(pre_holdout_idx)),
            "approved_features_count": len(feat_cols),
            "calibration_method": cal_method,
            "validation_oof_2022_2025": cv_results[name]["aggregate_oof_2022_2025"],
            "calibration_loso_2022_2025": calibration_results[name],
            "locked_holdout_2026": holdout_results[name],
        }
        save_model_artifact(models_dir / name, predictor, artifact_meta)

    # -------------------- Generate Visualizations --------------------
    plt.style.use("seaborn-v0_8-whitegrid")

    # Fig 1: Model comparison (OOF 2022-2025 vs Locked 2026 Holdout Log Loss & Brier)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    x = np.arange(len(model_names))
    w = 0.35
    val_ll = [cv_results[m]["aggregate_oof_2022_2025"]["log_loss"] for m in model_names]
    hold_ll = [holdout_results[m]["uncalibrated"]["log_loss"] for m in model_names]
    val_bs = [cv_results[m]["aggregate_oof_2022_2025"]["brier_score"] for m in model_names]
    hold_bs = [holdout_results[m]["uncalibrated"]["brier_score"] for m in model_names]

    axes[0].bar(x - w / 2, val_ll, w, label="OOF 2022–2025", color="#1f77b4")
    axes[0].bar(x + w / 2, hold_ll, w, label="Locked 2026", color="#ff7f0e")
    axes[0].axhline(0.6931, color="#cc3333", linestyle="--", linewidth=1, label="Coin flip (0.693)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([m.replace("_", "\n") for m in model_names], fontsize=8.5)
    axes[0].set_ylabel("Log Loss (lower is better)")
    axes[0].set_title("Log Loss: Expanding-Window CV vs Locked 2026")
    axes[0].legend(fontsize=8)

    axes[1].bar(x - w / 2, val_bs, w, label="OOF 2022–2025", color="#2ca02c")
    axes[1].bar(x + w / 2, hold_bs, w, label="Locked 2026", color="#d62728")
    axes[1].axhline(0.25, color="#cc3333", linestyle="--", linewidth=1, label="Coin flip (0.250)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([m.replace("_", "\n") for m in model_names], fontsize=8.5)
    axes[1].set_ylabel("Brier Score (lower is better)")
    axes[1].set_title("Brier Score: Expanding-Window CV vs Locked 2026")
    axes[1].legend(fontsize=8)
    _save_fig(fig_dir / "phase3_model_comparison.png")

    # Fig 2: Reliability diagrams (2022-2025 OOF)
    fig, ax = plt.subplots(figsize=(6.8, 5.8))
    ax.plot([0, 1], [0, 1], "k--", linewidth=1, label="Perfect calibration")
    for name in model_names:
        prob_true, prob_pred = calibration_curve(oof_store[name]["y"], oof_store[name]["probs"], n_bins=8, strategy="uniform")
        ax.plot(prob_pred, prob_true, marker="o", linewidth=1.8, label=name)
    ax.set_xlabel("Mean Predicted Probability (Team 1 Wins)")
    ax.set_ylabel("Observed Win Frequency")
    ax.set_title("Reliability Diagram — 2022–2025 Out-of-Fold Predictions")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase3_reliability_diagram.png")

    # Fig 3: Confusion matrices (2022-2025 OOF)
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 7.0))
    for ax, name in zip(axes.flat, model_names):
        cm = np.array(cv_results[name]["aggregate_oof_2022_2025"]["confusion_matrix"])
        im = ax.imshow(cm, cmap="Blues")
        ax.set_title(name, fontsize=10)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred T2", "Pred T1"])
        ax.set_yticklabels(["Act T2", "Act T1"])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=12, fontweight="bold")
    _save_fig(fig_dir / "phase3_confusion_matrices.png")

    # Fig 4: Feature Importance (Logistic Regression standardized |coef| & Best tree model)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6))
    lr_top = feature_importances["logistic_regression"][:12][::-1]
    axes[0].barh([r["feature"] for r in lr_top], [r["signed_coef"] for r in lr_top], color=["#2ca02c" if r["signed_coef"] >= 0 else "#d62728" for r in lr_top])
    axes[0].axvline(0, color="black", linewidth=0.8)
    axes[0].set_title("Logistic Regression Standardized Coefficients (Top 12)")
    axes[0].set_xlabel("Coefficient (+ favors Team 1)")

    rf_top = feature_importances["random_forest"][:12][::-1]
    axes[1].barh([r["feature"] for r in rf_top], [r["importance"] for r in rf_top], color="#4e79a7")
    axes[1].set_title("Random Forest Permutation Importance (Top 12)")
    axes[1].set_xlabel("Mean Decrease in Neg Log Loss")
    _save_fig(fig_dir / "phase3_feature_importance.png")

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "model_version": MODEL_VERSION,
        "dataset_summary": dataset_summary,
        "validation_seasons": list(VALIDATION_SEASONS),
        "locked_holdout_season": LOCKED_HOLDOUT_SEASON,
        "training_cutoff_date": training_cutoff_date,
        "holdout_date_range": {"min": holdout_min_date, "max": holdout_max_date},
        "pre_holdout_matches": int(len(pre_holdout_idx)),
        "holdout_matches": int(len(holdout_idx)),
        "approved_diff_features": APPROVED_DIFF_FEATURES,
        "excluded_features_documented": EXCLUDED_FEATURES_DOCUMENTED,
        "selection_criterion": "lowest_oof_2022_2025_log_loss_with_loso_calibration",
        "best_model_selected_pre_holdout": best_model_name,
        "best_uncalibrated_model_pre_holdout": best_uncal_model_name,
        "selected_calibration_methods": selected_cal_method,
        "cv_results_2022_2025": cv_results,
        "calibration_loso_2022_2025": calibration_results,
        "locked_holdout_2026": holdout_results,
        "feature_importances": feature_importances,
        "figures_generated": sorted(p.name for p in fig_dir.glob("phase3_*.png")),
    }

    (reports_dir / "phase3_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
