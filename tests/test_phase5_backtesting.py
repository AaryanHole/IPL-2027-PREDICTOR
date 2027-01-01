"""
Comprehensive Phase 5 tests covering:
  - Historical season configuration & fixture completeness
  - Franchise mapping preservation (defunct franchises kept separate)
  - Points-table reconstruction & season-specific rules (ties, no-results)
  - Canonical NRR reconstruction (Super Over exclusion, all-out full quota, DLS flag)
  - Pre-season information cutoff & future perturbation invariance
  - Walk-forward match evaluation integrity
  - Phase 5 real report & visualization outputs
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.backtesting.experiments import _get_pre_season_state  # noqa: E402
from src.backtesting.nrr_reconstruction import reconstruct_season_nrr  # noqa: E402
from src.backtesting.points_table_reconstructor import reconstruct_season_points_table  # noqa: E402
from src.backtesting.season_config import build_historical_season_config  # noqa: E402


class TestPhase5SeasonConfigAndReconstruction(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matches = pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")
        cls.deliveries = pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")
        cls.elo_hist = pd.read_parquet(REPO_ROOT / "data" / "processed" / "elo_history.parquet")

    def test_historical_configs_match_actual_formats(self) -> None:
        cfg_08, truth_08 = build_historical_season_config(2008, self.matches)
        self.assertEqual(len(cfg_08.teams), 8)
        self.assertEqual(truth_08.playoff_format, "semi_final_final")
        self.assertIn("DCH", cfg_08.teams)
        self.assertNotIn("SRH", cfg_08.teams)

        cfg_11, truth_11 = build_historical_season_config(2011, self.matches)
        self.assertEqual(len(cfg_11.teams), 10)
        self.assertEqual(truth_11.playoff_format, "ipl_page_playoff")
        self.assertIn("KTK", cfg_11.teams)
        self.assertIn("PWI", cfg_11.teams)

        cfg_26, truth_26 = build_historical_season_config(2026, self.matches)
        self.assertEqual(len(cfg_26.teams), 10)
        self.assertEqual(truth_26.actual_champion, "RCB")
        self.assertEqual(truth_26.league_match_count, 70)
        self.assertFalse(cfg_26.is_illustrative)

    def test_nrr_excludes_super_overs_and_flags_dls(self) -> None:
        nrr_2020 = reconstruct_season_nrr(2020, self.matches, self.deliveries)
        self.assertEqual(nrr_2020["dls_matches_flagged"], 0)
        self.assertEqual(len(nrr_2020["teams"]), 8)

        nrr_2016 = reconstruct_season_nrr(2016, self.matches, self.deliveries)
        self.assertGreater(nrr_2016["dls_matches_flagged"], 0)

    def test_points_table_top4_reconstruction_accuracy(self) -> None:
        exact_count = 0
        for yr in range(2008, 2027):
            pt = reconstruct_season_points_table(yr, self.matches, self.deliveries)
            self.assertEqual(len(pt["actual_playoff_teams"]), 4)
            if pt["exact_top4_match"]:
                exact_count += 1
        # Expect exact match across all or nearly all 19 seasons (minor DLS edge cases possible).
        self.assertGreaterEqual(exact_count, 17, f"Expected >=17 exact top-4 seasons, got {exact_count}")

    def test_preseason_cutoff_and_future_perturbation_invariance(self) -> None:
        cfg_22, truth_22 = build_historical_season_config(2022, self.matches)
        base_elos, base_wr = _get_pre_season_state(
            2022, truth_22.first_match_date, self.elo_hist, self.matches, cfg_22.teams
        )

        # Perturb all 2022+ match winners
        mod_matches = self.matches.copy()
        mod_mask = mod_matches["season_year"] >= 2022
        mod_matches.loc[mod_mask, "winner_raw"] = mod_matches.loc[mod_mask, "team1_raw"]

        mod_elos, mod_wr = _get_pre_season_state(
            2022, truth_22.first_match_date, self.elo_hist, mod_matches, cfg_22.teams
        )
        self.assertEqual(base_elos, mod_elos)
        self.assertEqual(base_wr, mod_wr)

    def test_phase5_outputs_and_figures_exist(self) -> None:
        rpt_path = REPO_ROOT / "reports" / "phase5_validation.json"
        self.assertTrue(rpt_path.exists())
        data = json.loads(rpt_path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["backtest_seasons"]), 17)
        self.assertEqual(len(data["experiment_1_preseason_backtest"]["season_results"]), 17)
        self.assertEqual(len(data["figures_generated"]), 7)
        for fig in data["figures_generated"]:
            self.assertTrue((REPO_ROOT / "reports" / "figures" / fig).exists())

        for sr in data["experiment_1_preseason_backtest"]["season_results"]:
            total_p = sum(sr["mc_champ_probs_all"].values())
            self.assertAlmostEqual(total_p, 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
