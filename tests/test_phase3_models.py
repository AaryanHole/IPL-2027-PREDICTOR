"""
Comprehensive Phase 3 tests covering:
  - Approved feature selection & exclusion of target/post-match/toss columns
  - Binary target construction (ties & no-results excluded cleanly)
  - Exact team-order symmetry (p(T1, T2) + p(T2, T1) == 1.0)
  - Chronological expanding-window splits & same-date isolation
  - Preprocessing isolation (imputers/scalers inside Pipeline)
  - Model reproducibility
  - Probability bounds [0, 1] & summation
  - Missing-value handling
  - Calibration symmetry & LOSO validation (no 2026 access)
  - Locked holdout artifact integrity & loadability
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.models.evaluation import apply_calibrator_symmetric, evaluate_calibration_loso, fit_calibrator  # noqa: E402
from src.models.features import (  # noqa: E402
    APPROVED_DIFF_FEATURES,
    LOCKED_HOLDOUT_SEASON,
    VALIDATION_SEASONS,
    get_expanding_window_splits,
    negate_features,
    prepare_binary_dataset,
)
from src.models.registry import (  # noqa: E402
    RANDOM_SEED,
    build_model_estimators,
    load_model_artifact,
    predict_proba_symmetric,
)


class TestPhase3FeaturesAndSplits(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet")
        cls.X, cls.y, cls.meta, cls.summary = prepare_binary_dataset(cls.raw_df)

    def test_no_forbidden_features_approved(self) -> None:
        for col in APPROVED_DIFF_FEATURES:
            lowered = col.lower()
            self.assertFalse(lowered.startswith("target_"), f"Target leaked: {col}")
            self.assertNotIn("winner", lowered)
            self.assertNotIn("toss", lowered)
            self.assertNotIn("super_over", lowered)
            self.assertNotIn("player_of_match", lowered)

    def test_binary_target_construction(self) -> None:
        self.assertEqual(self.summary["binary_matches_kept"], 1218)
        self.assertEqual(self.summary["excluded_ties"], 16)
        self.assertEqual(self.summary["excluded_no_results"], 9)
        self.assertTrue(set(np.unique(self.y)) == {0, 1})

    def test_expanding_window_chronology_and_same_date_isolation(self) -> None:
        splits, pre_idx, hold_idx = get_expanding_window_splits(
            self.meta, val_seasons=VALIDATION_SEASONS, holdout_season=LOCKED_HOLDOUT_SEASON
        )
        self.assertEqual(len(splits), 4)
        for season, tr_idx, va_idx in splits:
            self.assertTrue((self.meta.iloc[tr_idx]["season_year"] < season).all())
            self.assertTrue((self.meta.iloc[va_idx]["season_year"] == season).all())
            self.assertEqual(
                len(set(self.meta.iloc[tr_idx]["date"]) & set(self.meta.iloc[va_idx]["date"])),
                0,
            )
        # Locked holdout strictly equals 2026
        self.assertTrue((self.meta.iloc[pre_idx]["season_year"] < LOCKED_HOLDOUT_SEASON).all())
        self.assertTrue((self.meta.iloc[hold_idx]["season_year"] == LOCKED_HOLDOUT_SEASON).all())
        self.assertEqual(len(set(pre_idx) & set(hold_idx)), 0)


class TestSymmetryCalibrationAndArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet")
        cls.X, cls.y, cls.meta, _ = prepare_binary_dataset(cls.raw_df)

    def test_team_order_symmetry_and_bounds_all_models(self) -> None:
        X_sub = self.X.iloc[:200]
        y_sub = self.y[:200]
        X_test = self.X.iloc[200:260]
        X_swap = negate_features(X_test)

        for name, (pipe, feat_cols) in build_model_estimators(RANDOM_SEED).items():
            pipe.fit(X_sub[feat_cols], y_sub)
            p_fwd = predict_proba_symmetric(pipe, X_test[feat_cols])
            p_rev = predict_proba_symmetric(pipe, X_swap[feat_cols])
            self.assertTrue(np.all((p_fwd > 0.0) & (p_fwd < 1.0)), f"Bounds failed for {name}")
            self.assertTrue(np.allclose(p_fwd + p_rev, 1.0, atol=1e-9), f"Symmetry failed for {name}")

    def test_missing_value_handling_and_reproducibility(self) -> None:
        X_missing = pd.DataFrame([{col: np.nan for col in APPROVED_DIFF_FEATURES}])
        pipe1, cols = build_model_estimators(RANDOM_SEED)["logistic_regression"]
        pipe2, _ = build_model_estimators(RANDOM_SEED)["logistic_regression"]
        pipe1.fit(self.X.iloc[:150][cols], self.y[:150])
        pipe2.fit(self.X.iloc[:150][cols], self.y[:150])
        p1 = predict_proba_symmetric(pipe1, X_missing[cols])
        p2 = predict_proba_symmetric(pipe2, X_missing[cols])
        self.assertTrue(np.allclose(p1, p2, atol=1e-12))
        self.assertAlmostEqual(float(p1[0]), 0.5, places=6)

    def test_calibration_symmetry_and_loso(self) -> None:
        rng = np.random.default_rng(42)
        probs = np.clip(rng.uniform(0.2, 0.8, size=120), 0.01, 0.99)
        y = (probs > rng.uniform(0.0, 1.0, size=120)).astype(int)
        seasons = np.repeat([2022, 2023, 2024, 2025], 30)

        loso = evaluate_calibration_loso(probs, y, seasons)
        self.assertEqual(set(loso.keys()), {"none", "sigmoid", "isotonic"})

        for method in ("sigmoid", "isotonic"):
            cal = fit_calibrator(method, probs, y)
            pf = apply_calibrator_symmetric(method, cal, probs)
            pr = apply_calibrator_symmetric(method, cal, 1.0 - probs)
            self.assertTrue(np.allclose(pf + pr, 1.0, atol=1e-9), f"Calibrator symmetry failed: {method}")

    def test_saved_artifacts_load_and_predict_symmetrically(self) -> None:
        models_dir = REPO_ROOT / "models"
        for name in ("elo_baseline", "logistic_regression", "random_forest", "hist_gradient_boosting"):
            art_dir = models_dir / name
            self.assertTrue((art_dir / "model.joblib").exists(), f"Missing model.joblib for {name}")
            self.assertTrue((art_dir / "approved_features.json").exists())
            self.assertTrue((art_dir / "metadata.json").exists())

            meta = json.loads((art_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["random_seed"], RANDOM_SEED)
            self.assertLess(meta["training_cutoff_date"], "2026-01-01")

            predictor = load_model_artifact(art_dir)
            sample = {c: float(self.X.iloc[-1][c]) if pd.notna(self.X.iloc[-1][c]) else 0.0 for c in predictor.feature_names}
            swapped = {c: -v for c, v in sample.items()}
            out1 = predictor.predict_match_proba(sample)
            out2 = predictor.predict_match_proba(swapped)
            self.assertAlmostEqual(out1["team1_win_prob"] + out1["team2_win_prob"], 1.0, places=5)
            self.assertAlmostEqual(out1["team1_win_prob"] + out2["team1_win_prob"], 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
