"""Phase 19 tests: verify data quality audit, Elo sweep, and Murphy Brier decomposition."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhase19Audit(unittest.TestCase):
    def test_phase19_validation_report(self) -> None:
        p = REPO_ROOT / "reports" / "phase19_validation.json"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf-8"))
        dq = data["data_quality"]
        self.assertEqual(dq["duplicate_match_ids"], 0)
        self.assertTrue(dq["dates_chronologically_sorted"])
        self.assertEqual(dq["missing_elo_diff"], 0)

        # Verify Elo sweep covered 20 configs (5 K x 4 regression)
        self.assertEqual(data["elo_sweep_summary"]["configs_tested"], 20)

        # Verify Murphy Brier decomposition identity: BS == reliability - resolution + uncertainty
        for split in ("hist_2010_2025", "oof_2022_2025", "holdout_2026"):
            d = data["brier_decomposition"][split]
            self.assertAlmostEqual(
                d["reconstructed_bs"],
                d["reliability"] - d["resolution"] + d["uncertainty"],
                places=4,
            )
