"""Phase 11 tests: free live provider contracts, quota/cache/breaker, sync engine, and API."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from src.match_intelligence.providers.base_provider import NormalizedDelivery, NormalizedScorecard
from src.match_intelligence.providers.cricketdata_provider import CricketDataProvider
from src.match_intelligence.providers.mock_provider import MockCricketProvider
from src.match_intelligence.providers.provider_health import CircuitBreaker, QuotaTracker, TTLCache
from src.match_intelligence.providers.response_normalizer import (
    normalize_cricketdata_match,
    normalize_cricketdata_scorecard,
    normalize_sportscore_match,
)
from src.match_intelligence.providers.sportscore_provider import SportScoreProvider
from src.match_intelligence.synchronization.delivery_sync import DeliverySynchronizer
from src.match_intelligence.synchronization.match_state_recovery import MatchStateStore
from src.match_intelligence.synchronization.missing_delivery_detection import detect_missing_sequences


class TestPhase11ProvidersAndReliability(unittest.TestCase):
    def test_free_provider_capabilities_honest(self) -> None:
        cd = CricketDataProvider(api_key="")
        ss = SportScoreProvider(enabled=False)
        self.assertFalse(cd.is_configured())
        self.assertFalse(cd.capabilities.ball_by_ball)
        self.assertEqual(cd.capabilities.daily_quota_limit, 100)
        self.assertFalse(ss.is_configured())
        self.assertFalse(ss.capabilities.ball_by_ball)
        self.assertTrue(ss.capabilities.attribution_required)

    def test_response_normalizers(self) -> None:
        m1 = normalize_cricketdata_match(
            {"id": "cd1", "name": "RCB vs CSK", "t1": "RCB", "t2": "CSK", "t1s": "182/6 (20.0)", "ms": "live"}
        )
        self.assertEqual(m1.status, "live")
        self.assertFalse(m1.ball_by_ball_available)
        sc = normalize_cricketdata_scorecard(
            {"id": "cd1", "score": [{"r": 120, "w": 3, "o": "13.2", "inning": "RCB Inning 1"}], "matchStarted": True}
        )
        self.assertIsNotNone(sc)
        self.assertEqual(sc.legal_balls, 80)

        m2 = normalize_sportscore_match(
            {"id": "ss1", "home_team": {"name": "MI"}, "away_team": {"name": "KKR"}, "status": "notstarted"}
        )
        self.assertEqual(m2.status, "upcoming")
        self.assertIn("SportScore", m2.attribution or "")

    def test_quota_cache_and_circuit_breaker(self) -> None:
        q = QuotaTracker(daily_limit=2)
        self.assertTrue(q.consume(1))
        self.assertTrue(q.consume(1))
        self.assertFalse(q.consume(1))
        self.assertTrue(q.snapshot()["exhausted"])

        cache = TTLCache(default_ttl_seconds=60.0)
        cache.set("k", {"v": 1})
        self.assertEqual(cache.get("k"), {"v": 1})
        self.assertIsNone(cache.get("missing"))

        cb = CircuitBreaker(failure_threshold=2, recovery_seconds=60.0)
        self.assertTrue(cb.allow_request())
        cb.record_failure("timeout")
        self.assertTrue(cb.allow_request())
        cb.record_failure("timeout")
        self.assertFalse(cb.allow_request())
        cb.record_success()
        self.assertTrue(cb.allow_request())


class TestPhase11Synchronization(unittest.TestCase):
    def test_delivery_dedup_gaps_reconciliation_and_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = MatchStateStore(store_dir=Path(tmp))
            sync = DeliverySynchronizer("m100", "RCB", "GT", store=store)

            d1 = NormalizedDelivery(
                match_id="m100", provider="mock", sequence_id=1, innings_number=1, over_number=0,
                delivery_in_innings=1, batting_team="RCB", bowling_team="GT",
                batter="VK", bowler="MS", non_striker="PD",
                runs_batter=4, runs_extras=0, runs_total=4, data_mode="SIMULATED DATA",
            )
            # Intentionally skip sequence_id=2 to test gap detection
            d3 = NormalizedDelivery(
                match_id="m100", provider="mock", sequence_id=3, innings_number=1, over_number=0,
                delivery_in_innings=3, batting_team="RCB", bowling_team="GT",
                batter="VK", bowler="MS", non_striker="PD",
                runs_batter=2, runs_extras=0, runs_total=2, data_mode="SIMULATED DATA",
            )
            res = sync.ingest_deliveries([d1, d1, d3])
            self.assertEqual(res["applied_deliveries"], 2)
            self.assertEqual(res["duplicates_skipped"], 1)
            self.assertTrue(res["gaps"]["has_gaps"])
            self.assertEqual(res["gaps"]["missing_sequences"], [2])

            # Scorecard discrepancy detected
            sc = NormalizedScorecard(
                match_id="m100", provider="mock", data_mode="PERIODIC SCORECARD", is_live=True,
                status_text="Live", innings_number=1, batting_team="RCB", bowling_team="GT",
                runs=8, wickets=0, overs="0.3", legal_balls=3,
            )
            sc_res = sync.ingest_scorecard_only(sc)
            self.assertFalse(sc_res["reconciliation"]["reconciled"])
            self.assertTrue(len(sc_res["reconciliation"]["discrepancies"]) >= 2)

            # Match state recovered from disk
            loaded = store.load("m100")
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["match_id"], "m100")
            self.assertGreaterEqual(len(loaded["probability_history"]), 2)

    def test_mock_scorecard_only_provider(self) -> None:
        mock = MockCricketProvider(name="mock_sc", supports_ball_by_ball=False)
        self.assertEqual(mock.get_deliveries("m1"), [])
        self.assertEqual(detect_missing_sequences([1, 2, 4])["missing_sequences"], [3])


class TestPhase11API(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_phase11_offline_endpoints(self) -> None:
        for url in (
            "/api/v1/match-intelligence/live/providers",
            "/api/v1/match-intelligence/live/providers/health",
            "/api/v1/match-intelligence/live/matches",
            "/api/v1/match-intelligence/live/matches/unknown_id/deliveries",
            "/api/v1/match-intelligence/live/matches/unknown_id/probabilities",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"Failed {url}: {r.text}")

        r_miss = self.client.get("/api/v1/match-intelligence/live/matches/unknown_id")
        self.assertEqual(r_miss.status_code, 404)
        r_sc = self.client.get("/api/v1/match-intelligence/live/matches/unknown_id/scorecard")
        self.assertEqual(r_sc.status_code, 404)

        ref = self.client.post("/api/v1/match-intelligence/live/providers/refresh")
        self.assertEqual(ref.status_code, 200)
        self.assertEqual(ref.json()["fallback_mode"], "HISTORICAL REPLAY")
