"""Run Phase 20 canonical reproducibility benchmark & paired bootstrap tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.prediction.phase20.canonical_dataset import load_canonical_decisive_matches
from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, HOLDOUT_SEASON, OOF_SEASONS, compute_metrics
from src.prediction.phase20.paired_comparison import paired_bootstrap_diff
from src.prediction.phase20.rolling_origin import build_day_batches, run_damped_elo_logreg, run_raw_elo_series
from src.prediction.phase20.season_analysis import analyze_by_season


def main() -> None:
    df = load_canonical_decisive_matches()
    batches = build_day_batches(df)

    # 1. Phase 18 LogReg-damped Elo baseline (exact reproduction)
    damped_df, damped_slopes = run_damped_elo_logreg(df, c_val=0.5)
    damped_oof = damped_df[damped_df["season_year"].isin(OOF_SEASONS)].sort_values("match_id")
    damped_ho = damped_df[damped_df["season_year"] == HOLDOUT_SEASON].sort_values("match_id")

    # 2. All 20 Phase 19 raw Elo configurations on identical match IDs
    configs_summary: list[dict[str, Any]] = []
    pred_store: dict[str, pd.DataFrame] = {}

    for k in (10.0, 16.0, 20.0, 24.0, 32.0):
        for reg in (0.0, 0.25, 0.50, 0.75):
            key = f"raw_elo_k{int(k)}_r{int(reg * 100)}"
            pdf = run_raw_elo_series(batches, k_factor=k, season_regression=reg)
            pred_store[key] = pdf
            oof = pdf[pdf["season_year"].isin(OOF_SEASONS)].sort_values("match_id")
            ho = pdf[pdf["season_year"] == HOLDOUT_SEASON].sort_values("match_id")
            # Confirm identical match IDs against damped baseline
            assert list(oof["match_id"]) == list(damped_oof["match_id"])
            assert list(ho["match_id"]) == list(damped_ho["match_id"])
            configs_summary.append(
                {
                    "config_id": key,
                    "k_factor": k,
                    "season_regression": reg,
                    "oof_2022_2025": compute_metrics(oof["y1"].to_numpy(), oof["p1"].to_numpy()),
                    "holdout_2026": compute_metrics(ho["y1"].to_numpy(), ho["p1"].to_numpy()),
                }
            )

    best_raw = min(configs_summary, key=lambda c: c["oof_2022_2025"]["log_loss"])
    best_raw_oof = pred_store[best_raw["config_id"]][pred_store[best_raw["config_id"]]["season_year"].isin(OOF_SEASONS)].sort_values("match_id")
    def_raw_oof = pred_store["raw_elo_k20_r25"][pred_store["raw_elo_k20_r25"]["season_year"].isin(OOF_SEASONS)].sort_values("match_id")

    # 3. Paired bootstrap tests vs Phase 18 damped Elo baseline (n=288 OOF, seed=42, 2000 resamples)
    y_oof = damped_oof["y1"].to_numpy(dtype=int)
    p_damped = damped_oof["p1"].to_numpy(dtype=float)
    p_def_raw = def_raw_oof["p1"].to_numpy(dtype=float)
    p_best_raw = best_raw_oof["p1"].to_numpy(dtype=float)
    p_coin = np.full_like(p_damped, 0.5)

    paired_tests = {
        "best_raw_vs_damped_p18": paired_bootstrap_diff(y_oof, p_damped, p_best_raw, n_boot=2000, seed=DEFAULT_SEED),
        "default_raw_vs_damped_p18": paired_bootstrap_diff(y_oof, p_damped, p_def_raw, n_boot=2000, seed=DEFAULT_SEED),
        "best_raw_vs_default_raw": paired_bootstrap_diff(y_oof, p_def_raw, p_best_raw, n_boot=2000, seed=DEFAULT_SEED),
        "damped_p18_vs_coin_flip": paired_bootstrap_diff(y_oof, p_coin, p_damped, n_boot=2000, seed=DEFAULT_SEED),
        "best_raw_vs_coin_flip": paired_bootstrap_diff(y_oof, p_coin, p_best_raw, n_boot=2000, seed=DEFAULT_SEED),
    }

    # 4. Canonical `team1_elo_expected` check (explaining why Phase 19 K=20 diffed slightly from parquet column)
    canon_oof = df[df["season_year"].isin(OOF_SEASONS)].sort_values("match_id")
    canon_raw_metrics = compute_metrics(
        canon_oof["target_team1_win"].to_numpy(dtype=int),
        canon_oof["team1_elo_expected"].to_numpy(dtype=float),
    )

    out_dir = REPO_ROOT / "reports" / "phase20"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "phase": 20,
        "seed": DEFAULT_SEED,
        "oof_match_count": int(len(damped_oof)),
        "holdout_2026_match_count": int(len(damped_ho)),
        "discrepancy_root_cause": {
            "phase18_damped_oof_log_loss": compute_metrics(y_oof, p_damped)["log_loss"],
            "phase18_damped_mean_abs_edge": compute_metrics(y_oof, p_damped)["mean_abs_edge"],
            "phase18_learned_slopes_by_season": damped_slopes,
            "phase19_default_raw_oof_log_loss": compute_metrics(y_oof, p_def_raw)["log_loss"],
            "phase19_default_raw_mean_abs_edge": compute_metrics(y_oof, p_def_raw)["mean_abs_edge"],
            "canonical_parquet_raw_elo_oof": canon_raw_metrics,
            "explanation": (
                "Phase 18 fit a regularized LogisticRegression slope on elo_diff_pre, damping predictions "
                "near 0.50 (mean |p - 0.5| ≈ 0.015), whereas Phase 19 applied the raw undamped chess Elo "
                "formula (mean |p - 0.5| ≈ 0.054). Overconfident raw Elo probabilities suffered higher Log Loss "
                "during high-variance mega-auction seasons (2022-2025)."
            ),
        },
        "best_raw_elo_oof": best_raw,
        "damped_p18_metrics": {
            "oof_2022_2025": compute_metrics(y_oof, p_damped),
            "holdout_2026": compute_metrics(damped_ho["y1"].to_numpy(dtype=int), damped_ho["p1"].to_numpy(dtype=float)),
        },
        "paired_bootstrap_tests_oof_2022_2025": paired_tests,
        "season_analysis": {
            "damped_p18": analyze_by_season(damped_df),
            "raw_elo_k20_r25": analyze_by_season(pred_store["raw_elo_k20_r25"]),
            "raw_elo_k10_r75": analyze_by_season(pred_store["raw_elo_k10_r75"]),
        },
        "all_20_raw_elo_configs": configs_summary,
        "recommendation": (
            "retain_phase18_damped_elo_baseline"
            if not paired_tests["best_raw_vs_damped_p18"]["statistically_significant_95"]
            or paired_tests["best_raw_vs_damped_p18"]["delta_log_loss_b_minus_a"] >= 0
            else f"adopt_{best_raw['config_id']}"
        ),
    }

    (out_dir / "phase20_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Phase 20 Canonical Benchmark Complete:")
    print(f"  Phase 18 damped Elo OOF LL:  {report['discrepancy_root_cause']['phase18_damped_oof_log_loss']:.5f} (|p-0.5|={report['discrepancy_root_cause']['phase18_damped_mean_abs_edge']:.5f})")
    print(f"  Phase 19 default raw OOF LL: {report['discrepancy_root_cause']['phase19_default_raw_oof_log_loss']:.5f} (|p-0.5|={report['discrepancy_root_cause']['phase19_default_raw_mean_abs_edge']:.5f})")
    print(f"  Best raw Elo ({best_raw['config_id']}) OOF LL: {best_raw['oof_2022_2025']['log_loss']:.5f}")
    print(f"  Paired bootstrap (best_raw - damped_p18): ΔLL={paired_tests['best_raw_vs_damped_p18']['delta_log_loss_b_minus_a']:.5f}, CI={paired_tests['best_raw_vs_damped_p18']['delta_log_loss_ci95']}, sig={paired_tests['best_raw_vs_damped_p18']['statistically_significant_95']}")
    print(f"  Paired bootstrap (best_raw - default_raw): ΔLL={paired_tests['best_raw_vs_default_raw']['delta_log_loss_b_minus_a']:.5f}, CI={paired_tests['best_raw_vs_default_raw']['delta_log_loss_ci95']}, sig={paired_tests['best_raw_vs_default_raw']['statistically_significant_95']}")
    print(f"  Recommendation: {report['recommendation']}")


if __name__ == "__main__":
    main()
