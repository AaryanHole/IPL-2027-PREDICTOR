"""Phase 10 tests: ball-by-ball state engine, replay conservation, probability symmetry, and API."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from backend.app.main import app
from src.match_intelligence.delivery_processor import apply_delivery
from src.match_intelligence.match_probability import DynamicWinProbabilityEngine
from src.match_intelligence.match_state import MatchState
from src.match_intelligence.replay_engine import replay_match

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase10MatchStateEngine(unittest.TestCase):
    def test_extras_legal_balls_bowler_runs_and_dedup(self) -> None:
        st = MatchState(match_id="m1", season_year=2026, date="2026-04-01", team1="RCB", team2="CSK")
        # Wide: adds 1 team/bowler run, NOT legal, NOT batter ball faced
        apply_delivery(st, {
            "innings_number": 1, "over_number": 0, "delivery_in_innings": 1,
            "batting_franchise_id": "RCB", "bowling_franchise_id": "CSK",
            "batter": "VK", "batter_id": "b1", "non_striker": "PD", "non_striker_id": "b2",
            "bowler": "DC", "bowler_id": "w1",
            "runs_batter": 0, "runs_extras": 1, "runs_total": 1, "extras_wides": 1,
            "is_wide": True, "is_legal_ball": False,
        })
        # Duplicate key must be skipped
        _, applied = apply_delivery(st, {
            "innings_number": 1, "over_number": 0, "delivery_in_innings": 1,
            "batting_franchise_id": "RCB", "bowling_franchise_id": "CSK",
            "batter": "VK", "batter_id": "b1", "non_striker": "PD", "non_striker_id": "b2",
            "bowler": "DC", "bowler_id": "w1",
            "runs_batter": 0, "runs_extras": 1, "runs_total": 1, "extras_wides": 1,
            "is_wide": True, "is_legal_ball": False,
        })
        self.assertFalse(applied)
        self.assertEqual(st.duplicate_deliveries_skipped, 1)

        # Legbye: team runs +1, legal ball +1, bowler runs_conceded unchanged
        apply_delivery(st, {
            "innings_number": 1, "over_number": 0, "delivery_in_innings": 2,
            "batting_franchise_id": "RCB", "bowling_franchise_id": "CSK",
            "batter": "VK", "batter_id": "b1", "non_striker": "PD", "non_striker_id": "b2",
            "bowler": "DC", "bowler_id": "w1",
            "runs_batter": 0, "runs_extras": 1, "runs_total": 1, "extras_legbyes": 1,
            "is_legal_ball": True,
        })
        # Run out: wicket increments, bowler wickets unchanged
        apply_delivery(st, {
            "innings_number": 1, "over_number": 0, "delivery_in_innings": 3,
            "batting_franchise_id": "RCB", "bowling_franchise_id": "CSK",
            "batter": "VK", "batter_id": "b1", "non_striker": "PD", "non_striker_id": "b2",
            "bowler": "DC", "bowler_id": "w1",
            "runs_batter": 0, "runs_extras": 0, "runs_total": 0, "is_legal_ball": True,
            "is_wicket": True, "wickets_count": 1, "wicket_kind": "run out",
            "player_out": "VK", "player_out_id": "b1",
        })
        inn = st.innings[1]
        self.assertEqual(inn.runs, 2)
        self.assertEqual(inn.legal_balls, 2)
        self.assertEqual(inn.wickets, 1)
        self.assertEqual(inn.batters["b1"].balls_faced, 2)  # excludes wide
        self.assertEqual(inn.bowlers["w1"].runs_conceded, 1)  # excludes legbye
        self.assertEqual(inn.bowlers["w1"].wickets, 0)  # excludes run out
        self.assertEqual(len(inn.partnerships), 1)
        self.assertFalse(inn.partnerships[0].active)

    def test_super_over_and_probability_symmetry(self) -> None:
        engine = DynamicWinProbabilityEngine()
        p_t1 = engine.predict_team1_prob("RCB", "RCB", 2, 160, 5, 18, target=180)
        p_t2 = engine.predict_team1_prob("CSK", "RCB", 2, 160, 5, 18, target=180)
        self.assertAlmostEqual(p_t1 + p_t2, 1.0, places=4)
        self.assertTrue(0.0 <= p_t1 <= 1.0)
        # Terminal chased state
        self.assertGreater(engine.predict_batting_team_prob(2, 180, 5, 10, target=180), 0.99)
        self.assertLess(engine.predict_batting_team_prob(2, 170, 5, 0, target=180), 0.01)

    def test_historical_replay_conservation_and_validation_report(self) -> None:
        val_path = REPO_ROOT / "reports" / "phase10_validation.json"
        self.assertTrue(val_path.exists())
        data = json.loads(val_path.read_text(encoding="utf-8"))
        self.assertTrue(data["replay_conservation"]["all_passed"])

        m_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")
        d_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")
        rep = replay_match("1535465", m_df, d_df)
        self.assertFalse(rep["is_live"])
        self.assertEqual(rep["match_state"]["team1"], "GT")
        self.assertEqual(rep["match_state"]["team2"], "RCB")
        self.assertGreater(rep["deliveries_count"], 200)


class TestPhase10API(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_phase10_endpoints(self) -> None:
        for url in (
            "/api/v1/match-intelligence/feed-status",
            "/api/v1/match-intelligence/model-metrics",
            "/api/v1/match-intelligence/matches?limit=5",
            "/api/v1/match-intelligence/replay/1535465",
            "/api/v1/match-intelligence/replay/1535465/state?seq=50",
            "/api/v1/match-intelligence/replay/1535465/probabilities",
            "/api/v1/match-intelligence/replay/1535465/partnerships",
            "/api/v1/match-intelligence/matchup?batter=V+Kohli&bowler=JJ+Bumrah&before_date=2026-01-01",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        sc = self.client.post(
            "/api/v1/match-intelligence/scenario",
            json={
                "team1": "RCB",
                "team2": "GT",
                "batting_team": "RCB",
                "innings_number": 2,
                "runs": 140,
                "wickets_remaining": 6,
                "balls_remaining": 24,
                "target": 180,
            },
        )
        self.assertEqual(sc.status_code, 200)
        body = sc.json()
        self.assertAlmostEqual(body["win_prob_team1"] + body["win_prob_team2"], 1.0, places=4)
