"""Phase 12 tests: shrinkage, bowling 4-over cap, matchups, partnerships, tactical simulation & API."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from src.strategy_intelligence import shrink_rate
from src.strategy_intelligence.bowling.bowling_allocation import validate_and_score_allocation
from src.strategy_intelligence.simulation.tactical_simulator import compare_tactical_scenarios

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase12Core(unittest.TestCase):
    def test_shrinkage_pulls_small_sample_toward_prior(self) -> None:
        raw_small = 24.0 / 6.0  # inflated 400 SR in 6 balls
        shrunk_small = shrink_rate(24.0, 6.0, 1.30, 60.0)
        self.assertLess(shrunk_small, raw_small)
        self.assertAlmostEqual(shrunk_small, (24.0 + 78.0) / 66.0, places=3)

    def test_bowling_4_over_cap_enforced(self) -> None:
        ok = validate_and_score_allocation({"B1": 4, "B2": 4, "B3": 4, "B4": 4, "B5": 4}, 20)
        self.assertTrue(ok["valid"])
        bad = validate_and_score_allocation({"B1": 5, "B2": 4, "B3": 4, "B4": 4, "B5": 3}, 20)
        self.assertFalse(bad["valid"])
        self.assertTrue(any("exceeds max 4" in v for v in bad["violations"]))

    def test_tactical_simulator_reproducible(self) -> None:
        r1 = compare_tactical_scenarios(n_sim=500, seed=123)
        r2 = compare_tactical_scenarios(n_sim=500, seed=123)
        self.assertEqual(r1["baseline_strategy"]["mean_win_prob"], r2["baseline_strategy"]["mean_win_prob"])
        self.assertEqual(r1["alternative_strategy"]["mean_win_prob"], r2["alternative_strategy"]["mean_win_prob"])

    def test_validation_report_exists(self) -> None:
        p = REPO_ROOT / "reports" / "phase12_validation.json"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertTrue(data["bowling_cap_validation"]["invalid_5_over_rejected"])


class TestPhase12API(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_strategy_endpoints(self) -> None:
        for url in (
            "/api/v1/strategy/validation",
            "/api/v1/strategy/batting/RCB",
            "/api/v1/strategy/bowling/MI",
            "/api/v1/strategy/matchups?min_balls=36&limit=10",
            "/api/v1/strategy/partnerships?team=RCB&limit=10",
            "/api/v1/strategy/decisions",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        sim = self.client.post("/api/v1/strategy/simulate", json={"n_sim": 400, "seed": 7})
        self.assertEqual(sim.status_code, 200)
        self.assertIn("baseline_strategy", sim.json())

        alloc = self.client.post(
            "/api/v1/strategy/bowling/validate-allocation",
            json={"allocation": {"Bumrah": 5, "Boult": 4}, "innings_overs_limit": 20},
        )
        self.assertEqual(alloc.status_code, 200)
        self.assertFalse(alloc.json()["valid"])
