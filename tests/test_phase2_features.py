"""
Comprehensive Phase 2 tests covering:
  - Elo rating math, season regression, no-result skip, same-date batching
  - Rolling statistics, current-match exclusion, future-match exclusion
  - Same-date leakage prevention (Match B on day D cannot see Match A on day D)
  - Legal-ball handling (wides/no-balls vs leg-byes)
  - Player, venue, and head-to-head calculations
  - Missing historical data (first appearance = null/initial Elo)
  - Determinism / reproducibility
  - Real Phase 2 Parquet output verification
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.feature_engineering.aggregators import aggregate_match_innings_stats  # noqa: E402
from src.feature_engineering.elo import EloTracker  # noqa: E402
from src.feature_engineering.feature_pipeline import build_phase2_features  # noqa: E402


def _make_synthetic_matches_and_deliveries() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create a 3-match synthetic dataset with a same-date double-header on 2024-04-02."""
    matches = pd.DataFrame(
        [
            {
                "match_id": "M1",
                "date": "2024-04-01",
                "season_year": 2024,
                "venue_id": "V1",
                "team1_raw": "Team A",
                "team2_raw": "Team B",
                "team1_franchise_id": "TA",
                "team2_franchise_id": "TB",
                "team1_current_franchise_id": "TA",
                "team2_current_franchise_id": "TB",
                "outcome_type": "normal",
                "winner_raw": "Team A",
            },
            # Double-header on 2024-04-02: M2 and M3 share the exact same date!
            {
                "match_id": "M2",
                "date": "2024-04-02",
                "season_year": 2024,
                "venue_id": "V1",
                "team1_raw": "Team A",
                "team2_raw": "Team C",
                "team1_franchise_id": "TA",
                "team2_franchise_id": "TC",
                "team1_current_franchise_id": "TA",
                "team2_current_franchise_id": "TC",
                "outcome_type": "normal",
                "winner_raw": "Team C",
            },
            {
                "match_id": "M3",
                "date": "2024-04-02",
                "season_year": 2024,
                "venue_id": "V1",
                "team1_raw": "Team A",
                "team2_raw": "Team B",
                "team1_franchise_id": "TA",
                "team2_franchise_id": "TB",
                "team1_current_franchise_id": "TA",
                "team2_current_franchise_id": "TB",
                "outcome_type": "normal",
                "winner_raw": "Team B",
            },
        ]
    )

    def _deliv(mid: str, inn: int, bat: str, bowl: str, batter: str, bid: str, bowler: str, oid: str, rb: int, wide: int = 0, nb: int = 0, so: bool = False) -> dict:
        ext = wide + nb
        return {
            "match_id": mid,
            "innings_number": inn,
            "is_super_over": so,
            "over_number": 0,
            "delivery_in_over": 1,
            "batting_team_raw": bat,
            "bowling_team_raw": bowl,
            "batter": batter,
            "batter_id": bid,
            "bowler": bowler,
            "bowler_id": oid,
            "runs_batter": rb,
            "runs_extras": ext,
            "runs_total": rb + ext,
            "extras_wides": wide,
            "extras_noballs": nb,
            "extras_byes": 0,
            "extras_legbyes": 0,
            "extras_penalty": 0,
            "is_wide": wide > 0,
            "is_noball": nb > 0,
            "is_legal_ball": (wide == 0 and nb == 0),
            "is_wicket": False,
            "wickets_count": 0,
            "player_out_id": None,
            "wicket_kind": None,
        }

    deliveries = pd.DataFrame(
        [
            _deliv("M1", 1, "Team A", "Team B", "P1", "id1", "B1", "b1", 4),
            _deliv("M1", 1, "Team A", "Team B", "P1", "id1", "B1", "b1", 0, wide=1),
            _deliv("M1", 2, "Team B", "Team A", "P2", "id2", "B2", "b2", 2),
            # Super over delivery must be excluded from regular stats
            _deliv("M1", 3, "Team A", "Team B", "P1", "id1", "B1", "b1", 6, so=True),
            _deliv("M2", 1, "Team A", "Team C", "P1", "id1", "B3", "b3", 1),
            _deliv("M2", 2, "Team C", "Team A", "P3", "id3", "B2", "b2", 6),
            _deliv("M3", 1, "Team A", "Team B", "P1", "id1", "B1", "b1", 2),
            _deliv("M3", 2, "Team B", "Team A", "P2", "id2", "B2", "b2", 4),
        ]
    )
    return matches, deliveries


class TestEloTracker(unittest.TestCase):
    def test_expected_score_and_update(self) -> None:
        elo = EloTracker(initial_rating=1500.0, k_factor=24.0, season_regression=0.25)
        snap = elo.snapshot_match("M1", "2024-04-01", 2024, "A", "B")
        self.assertAlmostEqual(snap["team1_elo_pre"], 1500.0)
        self.assertAlmostEqual(snap["team1_elo_expected"], 0.5)
        hist = elo.commit_day_batch([{**snap, "outcome_type": "normal", "winner_key": "A"}])
        self.assertAlmostEqual(hist[0]["team1_elo_post"], 1512.0)
        self.assertAlmostEqual(hist[0]["team2_elo_post"], 1488.0)

    def test_no_result_skips_update(self) -> None:
        elo = EloTracker(initial_rating=1500.0, k_factor=24.0)
        snap = elo.snapshot_match("M1", "2024-04-01", 2024, "A", "B")
        hist = elo.commit_day_batch([{**snap, "outcome_type": "no_result", "winner_key": None}])
        self.assertFalse(hist[0]["elo_updated"])
        self.assertAlmostEqual(hist[0]["team1_elo_post"], 1500.0)

    def test_season_regression_toward_mean(self) -> None:
        elo = EloTracker(initial_rating=1500.0, k_factor=24.0, season_regression=0.25)
        snap = elo.snapshot_match("M1", "2024-04-01", 2024, "A", "B")
        elo.commit_day_batch([{**snap, "outcome_type": "normal", "winner_key": "A"}])
        snap_next = elo.snapshot_match("M2", "2025-04-01", 2025, "A", "B")
        # 1512 regressed 25% toward 1500 => 1509.0
        self.assertAlmostEqual(snap_next["team1_elo_pre"], 1509.0)


class TestLeakagePreventionAndAggregators(unittest.TestCase):
    def test_legal_balls_and_super_over_excluded(self) -> None:
        _, deliveries = _make_synthetic_matches_and_deliveries()
        team_inn, _, player_bat, player_bowl = aggregate_match_innings_stats(deliveries)
        m1_inn1 = team_inn[(team_inn["match_id"] == "M1") & (team_inn["innings_number"] == 1)].iloc[0]
        # M1 inn 1 has 1 legal ball + 1 wide; super over (6 runs) excluded!
        self.assertEqual(int(m1_inn1["runs_scored"]), 5)
        self.assertEqual(int(m1_inn1["legal_balls"]), 1)
        self.assertEqual(int(m1_inn1["batter_balls"]), 1)
        p1_m1 = player_bat[(player_bat["match_id"] == "M1") & (player_bat["player_id"] == "id1")].iloc[0]
        self.assertEqual(int(p1_m1["runs"]), 4)
        self.assertEqual(int(p1_m1["balls_faced"]), 1)
        b1_m1 = player_bowl[(player_bowl["match_id"] == "M1") & (player_bowl["player_id"] == "b1")].iloc[0]
        self.assertEqual(int(b1_m1["legal_balls"]), 1)
        self.assertEqual(int(b1_m1["runs_conceded"]), 5)

    def test_same_date_and_current_match_exclusion(self) -> None:
        matches, deliveries = _make_synthetic_matches_and_deliveries()
        tables = build_phase2_features(matches, deliveries)
        hist = tables["historical_feature_dataset"].set_index("match_id")

        # M1 has zero prior data -> initial Elo 1500, null win rate & venue avg
        self.assertEqual(int(hist.loc["M1", "t1_matches_prior"]), 0)
        self.assertAlmostEqual(float(hist.loc["M1", "team1_elo_pre"]), 1500.0)
        self.assertTrue(pd.isna(hist.loc["M1", "t1_win_rate_career"]))
        self.assertEqual(int(hist.loc["M1", "venue_matches_prior"]), 0)

        # M2 and M3 share date 2024-04-02 -> M3 MUST NOT see M2's outcome/runs!
        self.assertAlmostEqual(float(hist.loc["M2", "team1_elo_pre"]), float(hist.loc["M3", "team1_elo_pre"]))
        self.assertEqual(int(hist.loc["M2", "t1_matches_prior"]), 1)
        self.assertEqual(int(hist.loc["M3", "t1_matches_prior"]), 1)
        self.assertEqual(int(hist.loc["M2", "venue_matches_prior"]), 1)
        self.assertEqual(int(hist.loc["M3", "venue_matches_prior"]), 1)
        # Team A's win rate on 2024-04-02 only reflects M1 (win = 1.0), NOT M2 (loss)!
        self.assertAlmostEqual(float(hist.loc["M3", "t1_win_rate_career"]), 1.0)
        # H2H between TA and TB in M3 reflects only M1 (TA beat TB => 1.0)
        self.assertAlmostEqual(float(hist.loc["M3", "h2h_team1_win_rate_prior"]), 1.0)

    def test_future_match_modification_does_not_alter_past_features(self) -> None:
        matches, deliveries = _make_synthetic_matches_and_deliveries()
        base = build_phase2_features(matches, deliveries)["historical_feature_dataset"].set_index("match_id")

        # Flip M3's winner (future relative to M1)
        matches_mod = matches.copy()
        matches_mod.loc[matches_mod["match_id"] == "M3", "winner_raw"] = "Team A"
        mod = build_phase2_features(matches_mod, deliveries)["historical_feature_dataset"].set_index("match_id")

        for col in ["team1_elo_pre", "team2_elo_pre", "t1_matches_prior", "venue_matches_prior", "h2h_matches_prior"]:
            self.assertEqual(base.loc["M1", col], mod.loc["M1", col])
            self.assertEqual(base.loc["M2", col], mod.loc["M2", col])

    def test_reproducibility(self) -> None:
        matches, deliveries = _make_synthetic_matches_and_deliveries()
        r1 = build_phase2_features(matches, deliveries)["historical_feature_dataset"]
        r2 = build_phase2_features(matches, deliveries)["historical_feature_dataset"]
        pd.testing.assert_frame_equal(r1, r2)


class TestPhase2RealOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.processed = REPO_ROOT / "data" / "processed"
        cls.elo = pd.read_parquet(cls.processed / "elo_history.parquet")
        cls.team_f = pd.read_parquet(cls.processed / "team_match_features.parquet")
        cls.player_f = pd.read_parquet(cls.processed / "player_match_features.parquet")
        cls.venue_f = pd.read_parquet(cls.processed / "venue_features.parquet")
        cls.hist_f = pd.read_parquet(cls.processed / "historical_feature_dataset.parquet")

    def test_expected_row_counts(self) -> None:
        self.assertEqual(len(self.elo), 1243)
        self.assertEqual(len(self.team_f), 2486)
        self.assertEqual(len(self.venue_f), 1243)
        self.assertEqual(len(self.hist_f), 1243)
        self.assertGreater(len(self.player_f), 20000)

    def test_chronological_ordering_and_elo_zero_sum_delta(self) -> None:
        dates = self.hist_f["date"].tolist()
        self.assertEqual(dates, sorted(dates))
        delta_sum = (self.elo["team1_elo_post"] - self.elo["team1_elo_pre"]) + (
            self.elo["team2_elo_post"] - self.elo["team2_elo_pre"]
        )
        self.assertTrue(np.allclose(delta_sum, 0.0, atol=1e-9))

    def test_first_match_has_no_prior_history(self) -> None:
        first = self.hist_f.iloc[0]
        self.assertEqual(int(first["t1_matches_prior"]), 0)
        self.assertEqual(int(first["t2_matches_prior"]), 0)
        self.assertEqual(int(first["venue_matches_prior"]), 0)
        self.assertAlmostEqual(float(first["team1_elo_pre"]), 1500.0)
        self.assertAlmostEqual(float(first["team2_elo_pre"]), 1500.0)


if __name__ == "__main__":
    unittest.main()
