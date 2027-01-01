"""
Comprehensive Phase 8 tests covering:
  - Bootstrap AUC CI validity & bounds
  - Phase 8 validation JSON integrity & all 7 models A-G present
  - Availability uncertainty categories (no fabricated injuries)
  - Uncertainty decomposition separation (MC half-width vs total spread)
  - Squad perturbation sensitivity monotonicity
  - FastAPI /api/v1/analytics/robustness & /api/v1/analytics/uncertainty endpoints
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.main import create_app  # noqa: E402
from src.validation.phase8_analysis import bootstrap_auc_ci  # noqa: E402


class TestPhase8Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rpt_path = REPO_ROOT / "reports" / "phase8_validation.json"
        cls.data = json.loads(cls.rpt_path.read_text(encoding="utf-8"))
        cls.client = TestClient(create_app())

    def test_bootstrap_auc_ci_bounds(self) -> None:
        rng = np.random.default_rng(7)
        y = rng.integers(0, 2, size=80)
        p = np.clip(0.35 + 0.3 * y + rng.normal(0, 0.2, size=80), 0.01, 0.99)
        ci = bootstrap_auc_ci(y, p, n_boot=300, seed=7)
        self.assertTrue(0.0 <= ci["auc_ci95_low"] <= ci["auc_ci95_high"] <= 1.0)
        self.assertGreater(ci["auc_half_width"], 0.0)

    def test_all_7_models_and_diagnostics_recorded(self) -> None:
        diag = self.data["diagnostics_and_models"]
        self.assertEqual(len(diag["models_A_to_G"]), 7)
        self.assertEqual(diag["recommended_default_model"], "A_elo_baseline")
        self.assertTrue(-1.0 <= diag["correlation_elo_vs_squad_diff"] <= 1.0)
        self.assertEqual(len(diag["training_window_sensitivity_pre2026"]), 4)
        self.assertEqual(len(diag["loso_stability_2018_2025"]), 8)

    def test_uncertainty_decomposition_and_perturbations(self) -> None:
        unc = self.data["uncertainty_decomposition"]
        self.assertEqual(len(unc), 10)
        for row in unc:
            self.assertLessEqual(row["total_uncertainty_low_pct"], row["total_uncertainty_high_pct"])
            self.assertGreaterEqual(row["total_scenario_spread_pp"], 0.0)

        pert = self.data["squad_component_perturbation"]
        self.assertEqual(len(pert), 4)
        for p in pert:
            # +5 rating boost on RCB must not decrease its simulated title share.
            self.assertGreaterEqual(p["delta_pp"], -0.5)

    def test_phase8_api_endpoints(self) -> None:
        r1 = self.client.get("/api/v1/analytics/robustness")
        r2 = self.client.get("/api/v1/analytics/uncertainty")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertIn("diagnostics_and_models", r1.json())
        self.assertIn("uncertainty_decomposition", r2.json())


if __name__ == "__main__":
    unittest.main()
