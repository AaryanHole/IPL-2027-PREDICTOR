"""Phase 22 tests: exact logistic explanation, additive reconstruction, impossible states & API."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from src.prediction.phase22.explainer import explain_damped_elo, explain_in_match_state, sensitivity_check

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase22Explainability(unittest.TestCase):
    def test_single_feature_elo_exact_math(self) -> None:
        r0 = explain_damped_elo(0.0)
        self.assertAlmostEqual(r0["predicted_prob_team1"], 0.5, places=5)
        rp = explain_damped_elo(55.0)
        rn = explain_damped_elo(-55.0)
        self.assertAlmostEqual(rp["predicted_prob_team1"] + rn["predicted_prob_team1"], 1.0, places=5)
        self.assertEqual(rp["feature_count"], 1)

    def test_in_match_additive_reconstruction_exact(self) -> None:
        res = explain_in_match_state(2, 120, 6, 36, target=180)
        self.assertLess(res["reconstruction_abs_error"], 1e-6)
        self.assertEqual(len(res["contributions"]), 10)

    def test_impossible_state_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sensitivity_check(2, 120, 12, 36, target=180)  # 12 wickets remaining impossible

    def test_phase22_report_and_api_endpoints(self) -> None:
        p = REPO_ROOT / "reports" / "phase22" / "phase22_validation.json"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertIn("global_permutation_importance_2022_2025", data)

        client = TestClient(app)
        for url in (
            "/api/v1/explainability/summary",
            "/api/v1/explainability/models",
            "/api/v1/explainability/global",
            "/api/v1/explainability/stability",
            "/api/v1/explainability/elo-explanation?elo_diff_pre=65",
            "/api/v1/explainability/live-state?innings_number=2&runs=120&wickets_remaining=6&balls_remaining=36&target=180",
            "/api/v1/explainability/sensitivity?innings_number=2&runs=120&wickets_remaining=6&balls_remaining=36&target=180",
        ):
            r = client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")
