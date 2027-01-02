"""Phase 20 tests: discrepancy reproduction, paired bootstrap reproducibility, identical samples & holdout safety."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

from src.prediction.phase20.canonical_dataset import load_canonical_decisive_matches
from src.prediction.phase20.evaluation_protocol import OOF_SEASONS, clip_probs, compute_metrics
from src.prediction.phase20.paired_comparison import paired_bootstrap_diff

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase20Reproducibility(unittest.TestCase):
    def test_paired_bootstrap_reproducible(self) -> None:
        rng = np.random.default_rng(7)
        y = rng.integers(0, 2, size=100)
        pa = np.full(100, 0.5)
        pb = np.clip(0.5 + 0.05 * rng.standard_normal(100), 0.01, 0.99)
        r1 = paired_bootstrap_diff(y, pa, pb, n_boot=500, seed=42)
        r2 = paired_bootstrap_diff(y, pa, pb, n_boot=500, seed=42)
        self.assertEqual(r1["delta_log_loss_ci95"], r2["delta_log_loss_ci95"])
        self.assertEqual(r1["delta_brier_ci95"], r2["delta_brier_ci95"])

    def test_clipping_and_metrics_bounds(self) -> None:
        p = clip_probs(np.array([0.0, 0.5, 1.0]))
        self.assertTrue(np.all((p > 0.0) & (p < 1.0)))
        m = compute_metrics(np.array([0, 1, 0, 1]), np.array([0.5, 0.5, 0.5, 0.5]))
        self.assertAlmostEqual(m["log_loss"], np.log(2.0), places=4)
        self.assertAlmostEqual(m["brier_score"], 0.25, places=4)

    def test_canonical_dataset_sorted_and_holdout_exact(self) -> None:
        df = load_canonical_decisive_matches()
        self.assertTrue(df["date"].astype(str).is_monotonic_increasing)
        self.assertEqual(int((df["season_year"].isin(OOF_SEASONS)).sum()), 288)
        self.assertEqual(int((df["season_year"] == 2026).sum()), 72)

    def test_phase20_validation_report_explains_discrepancy(self) -> None:
        path = REPO_ROOT / "reports" / "phase20" / "phase20_validation.json"
        self.assertTrue(path.exists())
        data = json.loads(path.read_text(encoding="utf-8"))
        rc = data["discrepancy_root_cause"]
        self.assertLess(rc["phase18_damped_oof_log_loss"], rc["phase19_default_raw_oof_log_loss"])
        self.assertEqual(len(data["all_20_raw_elo_configs"]), 20)
        self.assertEqual(data["oof_match_count"], 288)
        self.assertEqual(data["holdout_2026_match_count"], 72)
        self.assertIn("2018_2021", data["season_analysis"]["raw_elo_k10_r75"])
        self.assertIn("2022", data["season_analysis"]["damped_p18"])
        self.assertIn("2026", data["season_analysis"]["damped_p18"])
