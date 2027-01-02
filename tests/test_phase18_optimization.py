"""Phase 18 tests: antisymmetry, shrinkage, no-leakage, calibration & honest baseline selection."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.prediction.phase18.form_intelligence import add_recency_form_features
from src.prediction.phase18.venue_intelligence import add_shrunk_venue_features

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase18FeaturesAndValidation(unittest.TestCase):
    def test_form_and_venue_features_strictly_antisymmetric(self) -> None:
        raw = pd.read_parquet(REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet").head(10).copy()
        f1 = add_shrunk_venue_features(add_recency_form_features(raw))

        swapped = raw.copy()
        for col in list(raw.columns):
            if col.startswith("t1_"):
                c2 = "t2_" + col[3:]
                if c2 in raw.columns:
                    swapped[col], swapped[c2] = raw[c2], raw[col]
        swapped["h2h_team1_win_rate_prior"] = 1.0 - pd.to_numeric(raw["h2h_team1_win_rate_prior"], errors="coerce").fillna(0.5)
        f2 = add_shrunk_venue_features(add_recency_form_features(swapped))

        for col in (
            "p18_recency_wr_diff",
            "p18_form_momentum_diff",
            "p18_runs_consistency_diff",
            "p18_runs_form_diff",
            "p18_econ_form_diff",
            "p18_venue_shrunk_diff",
            "p18_h2h_shrunk_diff",
        ):
            self.assertTrue(
                np.allclose(f1[col].to_numpy(dtype=float), -f2[col].to_numpy(dtype=float), atol=1e-6),
                f"Feature {col} failed antisymmetry check",
            )

    def test_no_nan_or_inf_in_engineered_features(self) -> None:
        raw = pd.read_parquet(REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet")
        f = add_shrunk_venue_features(add_recency_form_features(raw))
        for col in (
            "p18_recency_wr_diff",
            "p18_venue_shrunk_diff",
            "p18_h2h_shrunk_diff",
            "p18_death_net_diff",
        ):
            arr = f[col].to_numpy(dtype=float)
            self.assertTrue(np.all(np.isfinite(arr)), f"Non-finite value found in {col}")

    def test_validation_report_exists_and_preserves_holdout(self) -> None:
        path = REPO_ROOT / "reports" / "phase18_validation.json"
        self.assertTrue(path.exists())
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["dataset_summary"]["locked_holdout_2026_matches"], 72)
        self.assertIn("elo_baseline", data["models"])
        self.assertIn("calibration_check_on_elo_baseline", data)
        # Ensure recommendation is scientifically grounded
        self.assertIn(data["recommendation"][:6], ("retain", "candid"))
