#!/usr/bin/env python3
"""CLI entry point to run Phase 3 match winner modeling & evaluation."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.models.train_pipeline import run_phase3_pipeline  # noqa: E402


def main() -> int:
    res = run_phase3_pipeline(REPO_ROOT)
    print("Phase 3 modeling & evaluation complete.")
    print(f"Pre-holdout train cutoff: {res['training_cutoff_date']} ({res['pre_holdout_matches']} matches)")
    print(f"Locked 2026 holdout: {res['holdout_matches']} matches")
    print(f"Selected best model (2022-2025 OOF Log Loss): {res['best_model_selected_pre_holdout']} (cal={res['selected_calibration_methods'][res['best_model_selected_pre_holdout']]})")
    print("\n--- 2022-2025 OOF Validation (Uncalibrated) ---")
    for name, info in res["cv_results_2022_2025"].items():
        m = info["aggregate_oof_2022_2025"]
        print(f"  {name:<24} LogLoss={m['log_loss']:.4f}  Brier={m['brier_score']:.4f}  AUC={m['roc_auc']:.4f}  Acc={m['accuracy']:.4f}  ECE={m['ece']:.4f}")
    print("\n--- Locked 2026 Holdout (Uncalibrated) ---")
    for name, info in res["locked_holdout_2026"].items():
        m = info["uncalibrated"]
        print(f"  {name:<24} LogLoss={m['log_loss']:.4f}  Brier={m['brier_score']:.4f}  AUC={m['roc_auc']:.4f}  Acc={m['accuracy']:.4f}  ECE={m['ece']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
