"""Phase 21 tests: PSI, Page-Hinkley synthetic drift, adaptive Elo, governance & rollback."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

from src.prediction.phase21.adaptation_controller import AdaptationController
from src.prediction.phase21.adaptive_elo import run_adaptive_elo
from src.prediction.phase21.drift_detection import compute_psi, detect_page_hinkley_drift

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase21DriftAndAdaptation(unittest.TestCase):
    def test_psi_stable_vs_shifted(self) -> None:
        rng = np.random.default_rng(42)
        base = rng.normal(0.0, 1.0, size=500)
        same = rng.normal(0.0, 1.0, size=500)
        shifted = rng.normal(2.0, 1.0, size=500)
        self.assertLess(compute_psi(base, same), 0.10)
        self.assertGreater(compute_psi(base, shifted), 0.25)

    def test_page_hinkley_detects_synthetic_drift(self) -> None:
        rng = np.random.default_rng(7)
        stable = rng.normal(0.68, 0.03, size=80)
        drifted = np.concatenate([rng.normal(0.65, 0.02, size=80), rng.normal(0.88, 0.02, size=80)])
        self.assertFalse(detect_page_hinkley_drift(stable, delta=0.01, threshold=1.5)["drift_detected"])
        self.assertTrue(detect_page_hinkley_drift(drifted, delta=0.01, threshold=1.5)["drift_detected"])

    def test_adaptation_controller_guards_and_rollback(self) -> None:
        ctrl = AdaptationController(baseline_model="phase18_damped_elo", min_sample_size=100, min_ll_improvement=0.003)
        # Too small sample -> retains baseline
        r1 = ctrl.evaluate_candidate("cand", sample_size=50, baseline_ll=0.70, candidate_ll=0.68, significant_95=True)
        self.assertEqual(r1["action"], "retain_baseline")
        # Not significant -> retains baseline
        r2 = ctrl.evaluate_candidate("cand", sample_size=200, baseline_ll=0.70, candidate_ll=0.69, significant_95=False)
        self.assertEqual(r2["action"], "retain_baseline")
        # Adequate sample + significant + above margin -> adapts, then rolls back cleanly
        r3 = ctrl.evaluate_candidate("cand", sample_size=200, baseline_ll=0.70, candidate_ll=0.69, significant_95=True)
        self.assertEqual(r3["action"], "adapt")
        self.assertEqual(ctrl.active_model, "cand")
        rb = ctrl.rollback()
        self.assertEqual(rb["action"], "rollback")
        self.assertEqual(ctrl.active_model, "phase18_damped_elo")

    def test_adaptive_elo_bounded_k_and_validation_report(self) -> None:
        batches = [(2022, [("m1", "A", "B", 1)]), (2023, [("m2", "A", "B", 0)])]
        df = run_adaptive_elo(batches, base_k=12.0, min_k=8.0, max_k=20.0)
        self.assertTrue((df["k_used"] >= 8.0).all() and (df["k_used"] <= 20.0).all())

        p = REPO_ROOT / "reports" / "phase21" / "phase21_validation.json"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertIn("feature_drift_psi", data)
        self.assertIn("adaptation_decision", data)
