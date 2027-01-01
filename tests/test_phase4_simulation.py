"""
Comprehensive Phase 4 tests covering:
  - Tournament configuration validation & invalid schedule rejection
  - Match probability bounds, exact symmetry, and strict monotonicity
  - Single-match & no-result simulation
  - Points table & tiebreaking
  - IPL 4-team playoff bracket (Q1, Eliminator, Q2, Final, Champion)
  - Monte Carlo reproducibility, probability summation, Wilson sampling CIs
  - NRR approximation calculator
  - Sensitivity scenarios & neutral equal-strength symmetry
  - Phase 4 real output artifact verification
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.simulation.match_probability import EloMatchProbabilityEngine  # noqa: E402
from src.simulation.match_simulator import simulate_single_match  # noqa: E402
from src.simulation.monte_carlo import run_monte_carlo_tournament, wilson_ci  # noqa: E402
from src.simulation.nrr_calculator import NRRProxyDistribution, calculate_nrr  # noqa: E402
from src.simulation.playoff_simulator import simulate_ipl_playoffs  # noqa: E402
from src.simulation.points_table import StandingRow, rank_standings  # noqa: E402
from src.simulation.tournament_config import (  # noqa: E402
    ACTIVE_10_TEAMS,
    Fixture,
    TournamentConfig,
    build_illustrative_ipl_2027_config,
)


class TestTournamentConfigAndPoints(unittest.TestCase):
    def test_illustrative_config_balanced_14_each(self) -> None:
        cfg = build_illustrative_ipl_2027_config()
        cfg.validate()
        self.assertTrue(cfg.is_illustrative)
        self.assertEqual(len(cfg.teams), 10)
        self.assertEqual(len(cfg.fixtures), 70)
        mpt = cfg.matches_per_team()
        self.assertTrue(all(v == 14 for v in mpt.values()), f"Unbalanced matches: {mpt}")

    def test_invalid_schedule_rejected(self) -> None:
        with self.assertRaises(ValueError):
            TournamentConfig(
                name="bad",
                season_year=2027,
                teams=("A", "B", "C", "D"),
                fixtures=(Fixture(1, "A", "A"),),
            ).validate()
        with self.assertRaises(ValueError):
            TournamentConfig(
                name="bad",
                season_year=2027,
                teams=("A", "B", "C", "D"),
                fixtures=(Fixture(1, "A", "UNKNOWN"),),
            ).validate()
        with self.assertRaises(ValueError):
            TournamentConfig(
                name="bad",
                season_year=2027,
                teams=("A", "B", "C", "D"),
                fixtures=(),
            ).validate()

    def test_points_table_and_tiebreak(self) -> None:
        rows = [
            StandingRow("A", played=14, wins=8, points=16, nrr_proxy=0.10),
            StandingRow("B", played=14, wins=8, points=16, nrr_proxy=0.45),
            StandingRow("C", played=14, wins=9, points=18, nrr_proxy=-0.10),
        ]
        ranked = rank_standings(rows)
        self.assertEqual([r.team for r in ranked], ["C", "B", "A"])

    def test_exact_nrr_formula_and_zero_guard(self) -> None:
        self.assertAlmostEqual(calculate_nrr(180, 20, 160, 20), 1.0)
        self.assertEqual(calculate_nrr(180, 0, 160, 20), 0.0)


class TestProbabilityAndPlayoffs(unittest.TestCase):
    def test_phase3_engine_symmetry_bounds_monotonicity(self) -> None:
        eng = EloMatchProbabilityEngine.from_phase3_artifact(REPO_ROOT / "models" / "elo_baseline")
        mono = eng.check_monotonicity()
        self.assertTrue(mono["is_strictly_increasing"])
        self.assertAlmostEqual(mono["prob_at_0"], 0.5, places=6)

        for diff in (-200.0, -75.0, 0.0, 50.0, 180.0):
            p1, p2 = eng.predict_match_proba(1500.0 + diff, 1500.0)
            self.assertTrue(0.0 < p1 < 1.0)
            self.assertAlmostEqual(p1 + p2, 1.0, places=9)
            p_rev, _ = eng.predict_match_proba(1500.0, 1500.0 + diff)
            self.assertAlmostEqual(p1 + p_rev, 1.0, places=9)

    def test_single_match_no_result_and_playoff_bracket(self) -> None:
        rng = np.random.default_rng(7)
        self.assertIsNone(simulate_single_match(rng, "A", "B", 0.5, no_result_prob=0.999999))
        eng = EloMatchProbabilityEngine(mode="standard_logistic_elo")
        res = simulate_ipl_playoffs(rng, ("A", "B", "C", "D"), {"A": 1600, "B": 1550, "C": 1500, "D": 1450}, eng)
        self.assertIn(res.champion, {"A", "B", "C", "D"})
        self.assertIn(res.runner_up, {"A", "B", "C", "D"})
        self.assertNotEqual(res.champion, res.runner_up)
        self.assertEqual(res.q1_teams, ("A", "B"))
        self.assertEqual(res.elim_teams, ("C", "D"))
        self.assertIn(res.champion, res.final_teams)
        self.assertIn(res.runner_up, res.final_teams)


class TestMonteCarloAndArtifacts(unittest.TestCase):
    def test_reproducibility_summation_and_ci(self) -> None:
        cfg = build_illustrative_ipl_2027_config()
        eng = EloMatchProbabilityEngine.from_phase3_artifact(REPO_ROOT / "models" / "elo_baseline")
        elos = {t: 1500.0 for t in ACTIVE_10_TEAMS}
        nrr = NRRProxyDistribution(mean_abs_rpo_diff=1.2, std_abs_rpo_diff=0.8, sample_matches=100)

        r1 = run_monte_carlo_tournament(cfg, elos, eng, nrr, n_simulations=10_000, seed=123)
        r2 = run_monte_carlo_tournament(cfg, elos, eng, nrr, n_simulations=10_000, seed=123)
        self.assertEqual(r1["team_results"], r2["team_results"])
        self.assertAlmostEqual(r1["champ_prob_sum"], 1.0, places=5)
        self.assertAlmostEqual(r1["playoff_prob_sum"], 4.0, places=5)
        self.assertAlmostEqual(r1["final_prob_sum"], 2.0, places=5)

        lo, hi = wilson_ci(1000, 10_000)
        self.assertTrue(0.0 < lo < 0.10 < hi < 1.0)

        # Equal strength benchmark: every team should be close to 10%.
        for row in r1["team_results"]:
            self.assertTrue(0.08 <= row["champ_prob"] <= 0.12, f"Neutral drift: {row}")

    def test_phase4_report_and_figures_exist(self) -> None:
        report_path = REPO_ROOT / "reports" / "phase4_validation.json"
        self.assertTrue(report_path.exists())
        data = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["scenarios"]), 6)
        base = data["scenarios"]["A_elo_baseline"]
        self.assertEqual(base["n_simulations"], 50_000)
        self.assertAlmostEqual(base["champ_prob_sum"], 1.0, places=4)
        self.assertEqual(len(data["figures_generated"]), 6)
        for fig in data["figures_generated"]:
            self.assertTrue((REPO_ROOT / "reports" / "figures" / fig).exists())


if __name__ == "__main__":
    unittest.main()
