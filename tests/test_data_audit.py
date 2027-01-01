"""
Automated Phase 0 tests for dataset audit, extraction, parsing, overlap,
duplicate detection, missing-value analysis, and validation logic.

Compatible with both pytest and Python's built-in unittest runner.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_datasets as audit_mod  # noqa: E402


class TestAuditHelpers(unittest.TestCase):
    """Unit tests for core audit helper functions."""

    def test_normalize_season(self) -> None:
        self.assertEqual(audit_mod.normalize_season("2007/08"), "2008")
        self.assertEqual(audit_mod.normalize_season("2009/10"), "2010")
        self.assertEqual(audit_mod.normalize_season("2020/21"), "2020")
        self.assertEqual(audit_mod.normalize_season("2026"), "2026")
        self.assertEqual(audit_mod.normalize_season(""), "UNKNOWN")

    def test_missing_value_detection(self) -> None:
        self.assertTrue(audit_mod.is_blank(""))
        self.assertTrue(audit_mod.is_blank("   "))
        self.assertTrue(audit_mod.is_blank(None))
        self.assertFalse(audit_mod.is_blank("NA"))
        self.assertTrue(audit_mod.is_sentinel_missing("NA"))
        self.assertTrue(audit_mod.is_sentinel_missing("Unknown"))
        self.assertFalse(audit_mod.is_sentinel_missing("Mumbai Indians"))

    def test_type_inference_and_resolution(self) -> None:
        self.assertEqual(audit_mod.infer_value_type("42"), "int")
        self.assertEqual(audit_mod.infer_value_type("3.14"), "float")
        self.assertEqual(audit_mod.infer_value_type("False"), "bool")
        self.assertEqual(audit_mod.infer_value_type("NA"), "missing")
        self.assertEqual(audit_mod.infer_value_type("RCB"), "str")

    def test_zip_classification_and_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zpath = root / "sample_json.zip"
            sample_match = {
                "meta": {"data_version": "1.0.0"},
                "info": {
                    "season": "2025",
                    "dates": ["2025-04-01"],
                    "teams": ["Team A", "Team B"],
                    "venue": "Test Stadium",
                    "city": "Test City",
                    "outcome": {"winner": "Team A"},
                },
                "innings": [
                    {
                        "team": "Team A",
                        "overs": [
                            {
                                "over": 0,
                                "deliveries": [
                                    {"batter": "P1", "bowler": "B1", "runs": {"total": 4}}
                                ],
                            }
                        ],
                    }
                ],
            }
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("999001.json", json.dumps(sample_match))

            self.assertEqual(audit_mod.classify_zip_archive(zpath), "cricsheet_json")
            archives = audit_mod.inspect_archives(root, extract=True)
            self.assertEqual(len(archives), 1)
            self.assertEqual(len(archives[0]["sha256"]), 64)
            extracted = root / "data/raw/cricsheet_json/999001.json"
            self.assertTrue(extracted.exists())

            summary, idx = audit_mod.audit_cricsheet_json(root / "data/raw/cricsheet_json")
            self.assertEqual(summary["total_matches"], 1)
            self.assertEqual(summary["total_deliveries"], 1)
            self.assertEqual(summary["parse_error_count"], 0)
            self.assertEqual(idx["999001"]["runs_total"], 4)

    def test_csv_profiling_duplicates_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "sample.csv"
            csv_path.write_text(
                "match_id,season,innings,over,ball,runs_total,note\n"
                "100,2024,1,0,1,4,NA\n"
                "100,2024,1,0,1,4,NA\n"
                "100,2024,1,0,2,1,\n",
                encoding="utf-8",
            )
            prof = audit_mod.profile_csv_file(
                csv_path,
                match_id_col="match_id",
                season_col="season",
                delivery_key_cols=["match_id", "innings", "over", "ball"],
            )
            self.assertEqual(prof["total_rows"], 3)
            self.assertEqual(prof["unique_match_ids"], 1)
            self.assertEqual(prof["duplicate_rows"], 1)
            self.assertEqual(prof["duplicate_delivery_keys"], 1)
            note_schema = next(c for c in prof["schema"] if c["column"] == "note")
            self.assertEqual(note_schema["blank_missing"], 1)
            self.assertEqual(note_schema["sentinel_missing"], 2)


class TestRepositoryPhase0Artifacts(unittest.TestCase):
    """Integration tests verifying actual Phase 0 repository artifacts and report."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.audit_json_path = REPO_ROOT / "reports" / "dataset_audit.json"
        cls.audit_md_path = REPO_ROOT / "reports" / "dataset_audit.md"
        cls.audit_data = json.loads(cls.audit_json_path.read_text(encoding="utf-8"))

    def test_required_files_exist(self) -> None:
        required = [
            "AGENTS.md",
            "README.md",
            ".gitignore",
            "requirements.txt",
            "scripts/audit_datasets.py",
            "reports/dataset_audit.json",
            "reports/dataset_audit.md",
            "tests/test_data_audit.py",
        ]
        for rel in required:
            self.assertTrue((REPO_ROOT / rel).exists(), f"Missing required file: {rel}")

    def test_original_archives_preserved_and_hashed(self) -> None:
        archives = self.audit_data["archives"]
        self.assertEqual(len(archives), 3)
        for arch in archives:
            zpath = REPO_ROOT / arch["filename"]
            self.assertTrue(zpath.exists(), f"Archive missing: {arch['filename']}")
            self.assertEqual(zpath.stat().st_size, arch["size_bytes"])
            self.assertEqual(audit_mod.compute_sha256(zpath), arch["sha256"])

    def test_extracted_directories_non_empty(self) -> None:
        for rel in audit_mod.DATASET_DIRS.values():
            target = REPO_ROOT / rel
            self.assertTrue(target.is_dir(), f"Missing extracted directory: {rel}")
            self.assertGreater(len(list(target.iterdir())), 0, f"Empty directory: {rel}")

    def test_cricsheet_json_clean_parse(self) -> None:
        ds_a = self.audit_data["datasets"]["cricsheet_json"]
        self.assertEqual(ds_a["parse_error_count"], 0)
        self.assertEqual(len(ds_a["duplicate_match_ids"]), 0)
        self.assertEqual(ds_a["exact_duplicate_deliveries"], 0)
        self.assertGreater(ds_a["total_matches"], 1000)

    def test_cross_dataset_overlap_recorded(self) -> None:
        ov = self.audit_data["comparison"]["match_id_overlap"]
        self.assertGreater(ov["intersection_all_three"], 1000)
        self.assertEqual(ov["dataset_a_count"], self.audit_data["datasets"]["cricsheet_json"]["unique_match_ids"])
        self.assertEqual(
            ov["dataset_b_count"],
            self.audit_data["datasets"]["ipl_csv_bundle"]["match_info_csv"]["unique_match_ids"],
        )
        self.assertEqual(ov["dataset_c_count"], self.audit_data["datasets"]["ipl_extended_csv"]["unique_match_ids"])

    def test_markdown_report_contains_key_sections(self) -> None:
        md = self.audit_md_path.read_text(encoding="utf-8")
        for heading in [
            "SHA-256",
            "Match ID Overlap",
            "Season-Wise Match Counts",
            "Primary Dataset Recommendation",
            "Data Quality & Leakage Analysis",
            "Additional Data Required for IPL 2027",
        ]:
            self.assertIn(heading, md)


if __name__ == "__main__":
    unittest.main()
