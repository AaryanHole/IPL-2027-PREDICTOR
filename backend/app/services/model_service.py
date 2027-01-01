"""Service backing /api/v1/models endpoints (serves verified Phase 3 JSON)."""

from __future__ import annotations

from typing import Any

from backend.app.services.data_store import DataStore


def get_models_catalog(store: DataStore) -> dict[str, Any]:
    p3 = store.get_json_report("phase3_validation.json")
    return {
        "selected_model": p3["best_model_selected_pre_holdout"],
        "model_version": p3["model_version"],
        "random_seed": p3["random_seed"],
        "training_cutoff_date": p3["training_cutoff_date"],
        "pre_holdout_matches": p3["pre_holdout_matches"],
        "holdout_matches": p3["holdout_matches"],
        "validation_seasons": p3["validation_seasons"],
        "locked_holdout_season": p3["locked_holdout_season"],
        "approved_diff_features": p3["approved_diff_features"],
        "excluded_features_documented": p3["excluded_features_documented"],
        "models": list(p3["cv_results_2022_2025"].keys()),
        "feature_importances": p3["feature_importances"],
    }


def get_models_performance(store: DataStore) -> dict[str, Any]:
    p3 = store.get_json_report("phase3_validation.json")
    return {
        "cv_results_2022_2025": p3["cv_results_2022_2025"],
        "locked_holdout_2026": p3["locked_holdout_2026"],
        "selection_criterion": p3["selection_criterion"],
        "selected_model": p3["best_model_selected_pre_holdout"],
    }


def get_models_calibration(store: DataStore) -> dict[str, Any]:
    p3 = store.get_json_report("phase3_validation.json")
    return {
        "selected_calibration_methods": p3["selected_calibration_methods"],
        "calibration_loso_2022_2025": p3["calibration_loso_2022_2025"],
    }


def get_models_limitations(store: DataStore) -> dict[str, Any]:
    return {
        "predictive_signal_note": "The selected Elo baseline shows modest predictive signal (2026 holdout AUC: 0.521, walk-forward 2010–2026 AUC: 0.526).",
        "limitations": [
            "T20 franchise cricket exhibits high match-level variance and frequent squad turnover (mega-auctions).",
            "Multi-feature models (Logistic Regression, Random Forest, HistGradientBoosting) overfit historical noise across post-2022 regime shifts.",
            "Unconstrained Platt scaling fitted on 2022–2025 OOF slightly inverted Elo slope; simulation therefore uses the monotonic uncalibrated Elo pipeline.",
            "Pre-toss models exclude toss decision, Impact Player / final playing XI, injuries, and weather.",
            "Historical archives end on 2026-05-31; IPL 2027 squads and official schedule are not yet confirmed.",
        ],
    }
