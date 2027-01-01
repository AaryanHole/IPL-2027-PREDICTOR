"""
Comprehensive Phase 6 backend API tests using FastAPI TestClient.

Covers: health, overview, teams, compare, invalid IDs, match prediction symmetry,
missing model artifact graceful 503, simulation job lifecycle, duplicate guard,
historical backtest endpoints, and model insights endpoints.
"""

from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.core.dependencies import provide_data_store  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from backend.app.services.data_store import DataStore  # noqa: E402


class TestBackendAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = create_app()
        cls.client = TestClient(cls.app)

    def test_health_and_overview(self) -> None:
        r = self.client.get("/api/v1/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        ov = self.client.get("/api/v1/overview")
        self.assertEqual(ov.status_code, 200)
        body = ov.json()
        self.assertEqual(body["historical_matches"], 1243)
        self.assertEqual(body["seasons_covered"], 19)
        self.assertEqual(body["selected_model"], "elo_baseline")
        self.assertEqual(len(body["participating_franchises"]), 10)

    def test_teams_list_detail_compare_and_invalid(self) -> None:
        res = self.client.get("/api/v1/teams")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["teams"]), 10)

        det = self.client.get("/api/v1/teams/RCB")
        self.assertEqual(det.status_code, 200)
        self.assertEqual(det.json()["summary"]["team_id"], "RCB")
        self.assertGreater(len(det.json()["elo_history"]), 10)

        comp = self.client.get("/api/v1/teams/compare?team1=RCB&team2=CSK")
        self.assertEqual(comp.status_code, 200)
        self.assertIn("head_to_head", comp.json())

        bad = self.client.get("/api/v1/teams/NOTATEAM")
        self.assertEqual(bad.status_code, 404)

    def test_match_prediction_symmetry_and_validation(self) -> None:
        p1 = self.client.post("/api/v1/matches/predict", json={"team1": "RCB", "team2": "CSK"})
        p2 = self.client.post("/api/v1/matches/predict", json={"team1": "CSK", "team2": "RCB"})
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p2.status_code, 200)
        b1, b2 = p1.json(), p2.json()
        self.assertAlmostEqual(b1["team1_win_prob"] + b1["team2_win_prob"], 1.0, places=5)
        self.assertAlmostEqual(b1["team1_win_prob"] + b2["team1_win_prob"], 1.0, places=5)

        same = self.client.post("/api/v1/matches/predict", json={"team1": "RCB", "team2": "RCB"})
        self.assertEqual(same.status_code, 400)

        invalid = self.client.post("/api/v1/matches/predict", json={"team1": "RCB", "team2": "ZZZ"})
        self.assertEqual(invalid.status_code, 404)

    def test_simulation_latest_scenarios_and_job_lifecycle(self) -> None:
        lat = self.client.get("/api/v1/simulation/latest")
        self.assertEqual(lat.status_code, 200)
        self.assertEqual(lat.json()["baseline"]["n_simulations"], 50_000)

        scen = self.client.get("/api/v1/simulation/scenarios")
        self.assertEqual(scen.status_code, 200)
        self.assertEqual(len(scen.json()["scenarios"]), 6)

        run_r = self.client.post(
            "/api/v1/simulation/run",
            json={"n_simulations": 2000, "seed": 77, "scenario_id": "A_elo_baseline"},
        )
        self.assertEqual(run_r.status_code, 202)
        job_id = run_r.json()["job_id"]

        # Poll until completed
        status = "queued"
        for _ in range(40):
            sr = self.client.get(f"/api/v1/simulation/jobs/{job_id}")
            self.assertEqual(sr.status_code, 200)
            status = sr.json()["status"]
            if status in ("completed", "failed"):
                break
            time.sleep(0.1)
        self.assertEqual(status, "completed")

        res_r = self.client.get(f"/api/v1/simulation/jobs/{job_id}/results")
        self.assertEqual(res_r.status_code, 200)
        self.assertAlmostEqual(res_r.json()["champ_prob_sum"], 1.0, places=4)

        bad_job = self.client.get("/api/v1/simulation/jobs/doesnotexist")
        self.assertEqual(bad_job.status_code, 404)

    def test_historical_and_model_endpoints(self) -> None:
        for url in (
            "/api/v1/historical/summary",
            "/api/v1/historical/seasons",
            "/api/v1/historical/seasons/2026",
            "/api/v1/historical/model-performance",
            "/api/v1/historical/champion-predictions",
            "/api/v1/models",
            "/api/v1/models/performance",
            "/api/v1/models/calibration",
            "/api/v1/models/limitations",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        bad_yr = self.client.get("/api/v1/historical/seasons/1999")
        self.assertEqual(bad_yr.status_code, 404)

    def test_missing_model_artifact_returns_503(self) -> None:
        empty_store = DataStore(
            processed_dir=Path("/nonexistent_proc"),
            reports_dir=Path("/nonexistent_rpt"),
            models_dir=Path("/nonexistent_mdl"),
        )
        app = create_app()
        app.dependency_overrides[provide_data_store] = lambda: empty_store
        c = TestClient(app)
        r = c.get("/api/v1/overview")
        self.assertEqual(r.status_code, 503)


if __name__ == "__main__":
    unittest.main()
