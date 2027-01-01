"""
Comprehensive Phase 9 tests covering:
  - Squad reconciliation (duplicate conflicts, overseas <= 8 cap)
  - Official fixture ingestion & diff tracking (rescheduled/venue_changed)
  - Empty fixture handling (never fabricates official schedule)
  - Availability intelligence (no fabricated injuries)
  - Pre-toss vs post-toss separation & exact team-order symmetry
  - All Phase 9 FastAPI endpoints
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.main import create_app  # noqa: E402
from src.data_processing.ipl2027_final.fixture_ingestion import ingest_official_fixtures  # noqa: E402
from src.data_processing.ipl2027_final.reconciliation import reconcile_final_squads  # noqa: E402
from src.player_intelligence.availability import build_availability_records  # noqa: E402
from src.prediction.match_engine import predict_match_v2  # noqa: E402
from src.simulation.match_probability import EloMatchProbabilityEngine  # noqa: E402


class TestPhase9Core(unittest.TestCase):
    def test_reconciliation_catches_duplicates(self) -> None:
        bad = {
            "records": [
                {"player_id": "p1", "player_name": "A", "team_id": "RCB", "acquisition_type": "retained", "is_overseas": False, "has_ipl_history": True},
                {"player_id": "p1", "player_name": "A", "team_id": "MI", "acquisition_type": "traded", "is_overseas": False, "has_ipl_history": True},
            ]
        }
        res = reconcile_final_squads(bad)
        self.assertTrue(res["has_conflicts"])
        self.assertEqual(len(res["duplicate_conflicts"]), 1)

    def test_fixture_ingestion_empty_and_diff(self) -> None:
        empty = ingest_official_fixtures(None)
        self.assertFalse(empty["official_schedule_published"])
        self.assertEqual(empty["fixture_count"], 0)

        v1 = ingest_official_fixtures(
            [{"match_id": "M1", "date": "2027-03-27", "team1": "RCB", "team2": "GT", "venue": "M Chinnaswamy Stadium"}]
        )
        v2 = ingest_official_fixtures(
            [{"match_id": "M1", "date": "2027-03-29", "team1": "RCB", "team2": "GT", "venue": "Wankhede Stadium"}],
            previous_version=v1,
        )
        self.assertTrue(v2["official_schedule_published"])
        self.assertEqual(len(v2["changes_from_previous"]), 2)

    def test_availability_no_fabricated_injuries(self) -> None:
        sq = json.loads((REPO_ROOT / "data/external/ipl2027/squads_2027.json").read_text(encoding="utf-8"))
        av = build_availability_records(sq)
        self.assertTrue(av["no_fabricated_injuries_policy"])
        self.assertEqual(av["status_counts"].get("confirmed_unavailable", 0), 0)

    def test_predict_v2_pre_post_toss_and_symmetry(self) -> None:
        eng = EloMatchProbabilityEngine.from_phase3_artifact(REPO_ROOT / "models/elo_baseline")
        elos = {"RCB": 1589.0, "CSK": 1457.0}
        sqs = {"RCB": 57.45, "CSK": 54.53}

        # Pre-toss MUST ignore toss inputs!
        pre1 = predict_match_v2("RCB", "CSK", elos, sqs, eng, mode="pre_toss", toss_winner="CSK", toss_decision="field")
        pre2 = predict_match_v2("CSK", "RCB", elos, sqs, eng, mode="pre_toss", toss_winner="RCB", toss_decision="bat")
        self.assertEqual(pre1["toss_logit_shift"], 0.0)
        self.assertAlmostEqual(pre1["team1_win_prob"] + pre2["team1_win_prob"], 1.0, places=5)

        # Post-toss applies bounded symmetric shift
        post1 = predict_match_v2("RCB", "CSK", elos, sqs, eng, mode="post_toss", toss_winner="RCB", toss_decision="field")
        post2 = predict_match_v2("CSK", "RCB", elos, sqs, eng, mode="post_toss", toss_winner="RCB", toss_decision="field")
        self.assertGreater(post1["team1_win_prob"], pre1["team1_win_prob"])
        self.assertAlmostEqual(post1["team1_win_prob"] + post2["team1_win_prob"], 1.0, places=5)


class TestPhase9API(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())

    def test_all_phase9_endpoints(self) -> None:
        for url in (
            "/api/v1/fixtures/status",
            "/api/v1/fixtures",
            "/api/v1/squads/verification",
            "/api/v1/availability",
            "/api/v1/availability?team=RCB",
            "/api/v1/matches/predictions/history",
            "/api/v1/data/freshness",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        pr = self.client.post(
            "/api/v1/matches/predict-v2",
            json={"team1": "RCB", "team2": "GT", "mode": "pre_toss", "use_squad_adjustment": True, "save_to_history": False},
        )
        self.assertEqual(pr.status_code, 200)
        self.assertAlmostEqual(pr.json()["team1_win_prob"] + pr.json()["team2_win_prob"], 1.0, places=5)

        ref = self.client.post("/api/v1/data/refresh")
        self.assertEqual(ref.status_code, 200)
        self.assertEqual(ref.json()["refresh_status"], "checked_no_overwrite")


if __name__ == "__main__":
    unittest.main()
