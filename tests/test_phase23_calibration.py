"""Phase 23 tests: temporal calibration, symmetry, governance, and API endpoints."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from backend.app.main import app
from src.prediction.phase23 import (
    compute_calibration_slope_intercept,
    compute_reliability_bins,
    evaluate_calibration_governance,
    fit_predict_isotonic,
    fit_predict_platt,
    fit_predict_temperature,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase23Calibration(unittest.TestCase):
    def test_temperature_scaling_preserves_team_order_symmetry(self) -> None:
        rng = np.random.default_rng(42)
        p_tr = np.clip(0.5 + rng.normal(0.0, 0.08, 200), 0.1, 0.9)
        y_tr = (rng.random(200) < p_tr).astype(int)
        p_te = np.array([0.35, 0.45, 0.50, 0.55, 0.65])
        cal_a, temp = fit_predict_temperature(p_tr, y_tr, p_te)
        cal_b, _ = fit_predict_temperature(p_tr, y_tr, 1.0 - p_te)
        self.assertGreater(temp, 0.0)
        np.testing.assert_allclose(cal_a + cal_b, np.ones_like(p_te), atol=1e-6)

    def test_calibrators_stay_bounded_and_finite(self) -> None:
        rng = np.random.default_rng(7)
        p_tr = np.clip(0.5 + rng.normal(0.0, 0.1, 150), 0.05, 0.95)
        y_tr = (rng.random(150) < p_tr).astype(int)
        p_te = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
        for out in (
            fit_predict_platt(p_tr, y_tr, p_te),
            fit_predict_isotonic(p_tr, y_tr, p_te),
        ):
            self.assertTrue(np.all(np.isfinite(out)))
            self.assertTrue(np.all((out > 0.0) & (out < 1.0)))

    def test_reliability_bins_and_wilson_ci_bounds(self) -> None:
        rng = np.random.default_rng(12)
        p = np.linspace(0.2, 0.8, 100)
        y = (rng.random(100) < p).astype(int)
        bins = compute_reliability_bins(y, p, n_bins=5, strategy="quantile")
        self.assertEqual(sum(b["count"] for b in bins), 100)
        for b in bins:
            self.assertLessEqual(b["ci95_low"], b["observed_rate"])
            self.assertLessEqual(b["observed_rate"], b["ci95_high"])
        si = compute_calibration_slope_intercept(y, p)
        self.assertTrue(np.isfinite(si["calibration_slope"]))
        self.assertTrue(np.isfinite(si["calibration_intercept"]))

    def test_governance_retains_baseline_when_ci_crosses_zero(self) -> None:
        base = {"n_matches": 288, "log_loss": 0.6984, "ece": 0.00274}
        cands = [
            {
                "method": "temperature_scaling",
                "oof_2022_2025": {"log_loss": 0.69426, "ece": 0.00328},
                "paired_vs_baseline": {
                    "delta_log_loss_b_minus_a": -0.00413,
                    "delta_log_loss_ci95": [-0.00881, 0.00039],
                    "statistically_significant_95": False,
                },
            }
        ]
        gov = evaluate_calibration_governance(base, cands)
        self.assertEqual(gov["decision"], "retain_phase18_damped_elo_uncalibrated")
        self.assertEqual(gov["audit_log"][0]["decision"], "rejected")

    def test_validation_report_and_all_calibration_endpoints(self) -> None:
        rep_path = REPO_ROOT / "reports" / "phase23" / "phase23_validation.json"
        self.assertTrue(rep_path.exists())
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        self.assertEqual(rep["oof_n_matches"], 288)
        self.assertEqual(rep["holdout_n_matches"], 72)
        self.assertEqual(rep["governance"]["decision"], "retain_phase18_damped_elo_uncalibrated")

        client = TestClient(app)
        for path in (
            "/api/v1/calibration/summary",
            "/api/v1/calibration/methods",
            "/api/v1/calibration/reliability?method=uncalibrated_baseline",
            "/api/v1/calibration/seasons",
            "/api/v1/calibration/rolling",
            "/api/v1/calibration/drift",
            "/api/v1/calibration/governance",
        ):
            resp = client.get(path)
            self.assertEqual(resp.status_code, 200, f"Failed {path}: {resp.text}")


if __name__ == "__main__":
    unittest.main()
