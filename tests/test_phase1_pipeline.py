"""
Comprehensive Phase 1 tests covering:
  - Cricsheet JSON parser (v1.0.0 and v1.1.0, optional missing fields)
  - Extras, wides, no-balls & legal-ball counting
  - Super Over separation
  - Team normalization (renames vs defunct franchises preserved)
  - Venue normalization (city suffix handling, no distinct stadium merging)
  - Supplementary enrichment strict matching & conflict rejection
  - Real canonical Parquet outputs, referential integrity & conservation
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_processing.cricsheet_parser import normalize_season_year, parse_match_json  # noqa: E402
from src.data_processing.delivery_processor import build_delivery_records_for_match  # noqa: E402
from src.data_processing.match_processor import build_match_record  # noqa: E402
from src.data_processing.supplementary_enrichment import enrich_deliveries_from_extended_csv  # noqa: E402
from src.data_processing.team_normalizer import normalize_team  # noqa: E402
from src.data_processing.venue_normalizer import normalize_venue  # noqa: E402


class TestNormalizers(unittest.TestCase):
    def test_team_renames_preserve_historical_identity(self) -> None:
        dd = normalize_team("Delhi Daredevils")
        dc = normalize_team("Delhi Capitals")
        self.assertEqual(dd.franchise_id, "DD")
        self.assertEqual(dc.franchise_id, "DC")
        self.assertEqual(dd.current_franchise_id, "DC")
        self.assertEqual(dc.current_franchise_id, "DC")

        kxip = normalize_team("Kings XI Punjab")
        pbks = normalize_team("Punjab Kings")
        self.assertEqual(kxip.franchise_id, "KXIP")
        self.assertEqual(kxip.current_franchise_id, "PBKS")
        self.assertEqual(pbks.franchise_id, "PBKS")

        rcb_old = normalize_team("Royal Challengers Bangalore")
        rcb_new = normalize_team("Royal Challengers Bengaluru")
        self.assertEqual(rcb_old.franchise_id, "RCB_BLR")
        self.assertEqual(rcb_old.current_franchise_id, "RCB")
        self.assertEqual(rcb_new.franchise_id, "RCB")

    def test_defunct_franchises_not_merged(self) -> None:
        dch = normalize_team("Deccan Chargers")
        srh = normalize_team("Sunrisers Hyderabad")
        pwi = normalize_team("Pune Warriors")
        gl = normalize_team("Gujarat Lions")
        gt = normalize_team("Gujarat Titans")
        self.assertNotEqual(dch.franchise_id, srh.franchise_id)
        self.assertIsNone(dch.current_franchise_id)
        self.assertIsNone(pwi.current_franchise_id)
        self.assertNotEqual(gl.franchise_id, gt.franchise_id)
        self.assertIsNone(gl.current_franchise_id)

    def test_rps_spelling_variant_normalized(self) -> None:
        a = normalize_team("Rising Pune Supergiant")
        b = normalize_team("Rising Pune Supergiants")
        self.assertEqual(a.franchise_id, "RPS")
        self.assertEqual(b.franchise_id, "RPS")

    def test_unknown_team_explicit(self) -> None:
        unk = normalize_team("Future IPL Team")
        self.assertEqual(unk.franchise_id, "UNKNOWN")
        self.assertEqual(unk.status, "unknown")

    def test_venue_normalization_and_separation(self) -> None:
        v1 = normalize_venue("Wankhede Stadium")
        v2 = normalize_venue("Wankhede Stadium, Mumbai")
        v3 = normalize_venue("Brabourne Stadium, Mumbai")
        v4 = normalize_venue("Dr DY Patil Sports Academy, Mumbai")
        self.assertEqual(v1.venue_id, v2.venue_id)
        self.assertNotEqual(v1.venue_id, v3.venue_id)
        self.assertNotEqual(v1.venue_id, v4.venue_id)

        old_del = normalize_venue("Feroz Shah Kotla")
        new_del = normalize_venue("Arun Jaitley Stadium, Delhi")
        self.assertEqual(old_del.venue_id, new_del.venue_id)

        unk = normalize_venue("Unknown New Arena")
        self.assertEqual(unk.venue_id, "UNKNOWN")


class TestParserAndProcessors(unittest.TestCase):
    def _write_temp_json(self, payload: dict) -> Path:
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(payload, tmp)
        tmp.close()
        return Path(tmp.name)

    def test_season_year_normalization(self) -> None:
        self.assertEqual(normalize_season_year("2007/08"), 2008)
        self.assertEqual(normalize_season_year("2009/10"), 2010)
        self.assertEqual(normalize_season_year("2020/21"), 2020)
        self.assertEqual(normalize_season_year("2026"), 2026)

    def test_schema_versions_and_optional_fields(self) -> None:
        for version in ("1.0.0", "1.1.0"):
            path = self._write_temp_json(
                {
                    "meta": {"data_version": version},
                    "info": {
                        "season": "2025",
                        "dates": ["2025-04-02"],
                        "teams": ["Mumbai Indians", "Chennai Super Kings"],
                        "venue": "Wankhede Stadium",
                        "outcome": {"result": "no result"},
                    },
                    "innings": [],
                }
            )
            try:
                parsed = parse_match_json(path)
                row = build_match_record(parsed)
                self.assertEqual(row["data_version"], version)
                self.assertEqual(row["outcome_type"], "no_result")
                self.assertIsNone(row["city_raw"])
                self.assertIsNone(row["winner_raw"])
                self.assertIsNone(row["player_of_match"])
            finally:
                path.unlink(missing_ok=True)

    def test_extras_legal_balls_and_super_over(self) -> None:
        parsed = {
            "match_id": "999123",
            "teams": ["Team A", "Team B"],
            "registry_people": {"Bat1": "id1", "Bat2": "id2", "Bowl1": "id3"},
            "innings": [
                {
                    "team": "Team A",
                    "overs": [
                        {
                            "over": 0,
                            "deliveries": [
                                {
                                    "batter": "Bat1",
                                    "bowler": "Bowl1",
                                    "non_striker": "Bat2",
                                    "extras": {"wides": 1},
                                    "runs": {"batter": 0, "extras": 1, "total": 1},
                                },
                                {
                                    "batter": "Bat1",
                                    "bowler": "Bowl1",
                                    "non_striker": "Bat2",
                                    "extras": {"noballs": 1},
                                    "runs": {"batter": 4, "extras": 1, "total": 5},
                                },
                                {
                                    "batter": "Bat1",
                                    "bowler": "Bowl1",
                                    "non_striker": "Bat2",
                                    "extras": {"legbyes": 1},
                                    "runs": {"batter": 0, "extras": 1, "total": 1},
                                },
                            ],
                        }
                    ],
                },
                {
                    "team": "Team B",
                    "super_over": True,
                    "overs": [
                        {
                            "over": 0,
                            "deliveries": [
                                {
                                    "batter": "Bat2",
                                    "bowler": "Bowl1",
                                    "non_striker": "Bat1",
                                    "runs": {"batter": 6, "extras": 0, "total": 6},
                                }
                            ],
                        }
                    ],
                },
            ],
        }
        delivs = build_delivery_records_for_match(parsed)
        self.assertEqual(len(delivs), 4)
        # Wide -> not legal ball
        self.assertFalse(delivs[0]["is_legal_ball"])
        self.assertEqual(delivs[0]["delivery_in_over"], 1)
        self.assertEqual(delivs[0]["legal_ball_in_over"], 0)
        # No-ball -> not legal ball
        self.assertFalse(delivs[1]["is_legal_ball"])
        self.assertEqual(delivs[1]["delivery_in_over"], 2)
        self.assertEqual(delivs[1]["legal_ball_in_over"], 0)
        # Leg-bye -> legal ball!
        self.assertTrue(delivs[2]["is_legal_ball"])
        self.assertEqual(delivs[2]["delivery_in_over"], 3)
        self.assertEqual(delivs[2]["legal_ball_in_over"], 1)
        # Super over flagged separately
        self.assertTrue(delivs[3]["is_super_over"])
        self.assertEqual(delivs[3]["innings_number"], 2)

    def test_enrichment_matching_and_conflict_rejection(self) -> None:
        deliveries = [
            {
                "match_id": "100",
                "innings_number": 1,
                "over_number": 0,
                "delivery_in_over": 1,
                "batter": "A",
                "bowler": "B",
                "runs_batter": 4,
                "runs_total": 4,
            },
            {
                "match_id": "100",
                "innings_number": 1,
                "over_number": 0,
                "delivery_in_over": 2,
                "batter": "A",
                "bowler": "B",
                "runs_batter": 0,
                "runs_total": 0,
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "ext.csv"
            csv_path.write_text(
                "match_id,innings,over,batter,bowler,runs_batter,runs_total,"
                "bat_pos,non_striker_pos,valid_ball,runs_bowler,runs_target,"
                "review_batter,team_reviewed,review_decision,umpires_call,"
                "team_runs,team_balls,team_wicket,batter_runs,batter_balls,bowler_wicket,striker_out\n"
                "100,1,0,A,B,4,4,1,2,1,4,,,,,False,4,1,0,4,1,0,0\n"
                "100,1,0,WRONG,B,0,0,1,2,1,0,,,,,False,4,2,0,4,2,0,0\n",
                encoding="utf-8",
            )
            summary = enrich_deliveries_from_extended_csv(deliveries, csv_path)
            self.assertEqual(summary["matched_deliveries"], 1)
            self.assertEqual(summary["attribute_conflicts_rejected"], 1)
            self.assertTrue(deliveries[0]["supp_matched"])
            self.assertEqual(deliveries[0]["supp_bat_pos"], 1)
            self.assertFalse(deliveries[1]["supp_matched"])
            self.assertIsNone(deliveries[1]["supp_bat_pos"])


class TestCanonicalIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.processed = REPO_ROOT / "data" / "processed"
        cls.matches = pd.read_parquet(cls.processed / "matches.parquet")
        cls.deliveries = pd.read_parquet(cls.processed / "deliveries.parquet")
        cls.players = pd.read_parquet(cls.processed / "players.parquet")
        cls.officials = pd.read_parquet(cls.processed / "officials.parquet")
        cls.val_report = json.loads((REPO_ROOT / "reports" / "phase1_validation.json").read_text(encoding="utf-8"))

    def test_conservation_and_uniqueness(self) -> None:
        self.assertEqual(len(self.matches), 1243)
        self.assertEqual(self.matches["match_id"].nunique(), 1243)
        self.assertEqual(len(self.deliveries), 295732)
        self.assertEqual(self.players["player_id"].nunique(), len(self.players))

    def test_referential_integrity(self) -> None:
        match_ids = set(self.matches["match_id"])
        self.assertTrue(set(self.deliveries["match_id"]).issubset(match_ids))
        self.assertTrue(set(self.officials["match_id"]).issubset(match_ids))

    def test_runs_conservation(self) -> None:
        self.assertEqual(int(self.matches["total_runs"].sum()), int(self.deliveries["runs_total"].sum()))
        bad = (self.deliveries["runs_batter"] + self.deliveries["runs_extras"] != self.deliveries["runs_total"]).sum()
        self.assertEqual(int(bad), 0)

    def test_validation_zero_failures(self) -> None:
        self.assertEqual(self.val_report["validation"]["failed"], 0)
        self.assertEqual(self.val_report["validation"]["total_checks"], 14)

    def test_no_unknown_teams_or_venues(self) -> None:
        self.assertFalse((self.matches["team1_franchise_id"] == "UNKNOWN").any())
        self.assertFalse((self.matches["team2_franchise_id"] == "UNKNOWN").any())
        self.assertFalse((self.matches["venue_id"] == "UNKNOWN").any())

    def test_super_overs_separated(self) -> None:
        so = self.deliveries[self.deliveries["is_super_over"]]
        self.assertEqual(len(so), 175)
        self.assertTrue((so["innings_number"] >= 3).all())


if __name__ == "__main__":
    unittest.main()
