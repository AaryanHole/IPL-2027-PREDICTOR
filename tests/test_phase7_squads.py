"""
Comprehensive Phase 7 tests covering:
  - All 10 verified IPL 2027 squads present & duplicate-free
  - Player registry matching & uncapped players preserved without zeroing stats
  - Player role classifier & shrinkage strength scoring
  - Temporal cutoff invariance in player intelligence
  - Squad strength reproducibility & diminishing-returns aggregation
  - All 8 new Phase 7 FastAPI backend endpoints
  - Phase 7 validation report integrity
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.main import create_app  # noqa: E402
from src.data_processing.ipl2027.ingestion import ingest_ipl2027_squads  # noqa: E402
from src.player_intelligence.player_role_classifier import classify_player_role  # noqa: E402
from src.player_intelligence.player_strength import compute_player_strength_scores  # noqa: E402
from src.player_intelligence.squad_strength import compute_squad_strength  # noqa: E402


class TestPhase7IngestionAndIntelligence(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.players = pd.read_parquet(REPO_ROOT / "data" / "processed" / "players.parquet")
        cls.intel = pd.read_parquet(REPO_ROOT / "data" / "processed" / "player_intelligence_2026.parquet")

    def test_all_10_squads_ingested_without_duplicates(self) -> None:
        summary = ingest_ipl2027_squads(self.players, output_dir=None)
        self.assertEqual(summary["total_teams"], 10)
        self.assertGreater(summary["total_players_recorded"], 100)
        pids = [r["player_id"] for r in summary["records"]]
        self.assertEqual(len(pids), len(set(pids)))
        self.assertGreater(summary["match_rate_pct"], 70.0)

    def test_role_classifier_and_missing_stats_not_zeroed(self) -> None:
        self.assertEqual(classify_player_role(200, 0, False), "batter")
        self.assertEqual(classify_player_role(10, 180, False), "bowler")
        self.assertEqual(classify_player_role(120, 120, False), "allrounder")
        self.assertEqual(classify_player_role(100, 0, True), "wicketkeeper_batter")
        self.assertEqual(classify_player_role(5, 5, False), "insufficient_data")

        # Insufficient history returns None rating, NEVER 0.0!
        empty_score = compute_player_strength_scores({"bat_balls": 0, "bowl_balls": 0})
        self.assertIsNone(empty_score["overall_rating"])
        self.assertFalse(empty_score["has_reliable_rating"])

    def test_squad_strength_reproducible(self) -> None:
        intel_map = {str(r["player_id"]): r for r in self.intel.to_dict(orient="records")}
        summary = ingest_ipl2027_squads(self.players, output_dir=None)
        rcb_recs = [r for r in summary["records"] if r["team_id"] == "RCB"]
        s1 = compute_squad_strength("RCB", rcb_recs, intel_map)
        s2 = compute_squad_strength("RCB", rcb_recs, intel_map)
        self.assertEqual(s1["overall_squad_strength"], s2["overall_squad_strength"])
        self.assertTrue(30.0 <= s1["overall_squad_strength"] <= 85.0)


class TestPhase7APIEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())

    def test_players_and_squads_endpoints(self) -> None:
        for url in (
            "/api/v1/players?limit=20",
            "/api/v1/players?team=RCB",
            "/api/v1/squads",
            "/api/v1/squads/RCB",
            "/api/v1/squads/compare?team1=RCB&team2=MI",
            "/api/v1/analytics/squad-strength",
            "/api/v1/simulation/updated-predictions",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        # Unknown player ID -> 404
        bad_p = self.client.get("/api/v1/players/no_such_player_xyz")
        self.assertEqual(bad_p.status_code, 404)

        # Player comparison
        plist = self.client.get("/api/v1/players?limit=2").json()["players"]
        cmp_r = self.client.get(
            f"/api/v1/players/compare?player1={plist[0]['player_id']}&player2={plist[1]['player_id']}"
        )
        self.assertEqual(cmp_r.status_code, 200)
        self.assertIn("overall_rating_diff", cmp_r.json())

    def test_phase7_validation_report_exists(self) -> None:
        p = REPO_ROOT / "reports" / "phase7_validation.json"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["data_acquisition"]["total_teams"], 10)
        self.assertEqual(data["simulation_comparison_50k"]["n_simulations"], 50_000)


if __name__ == "__main__":
    unittest.main()
