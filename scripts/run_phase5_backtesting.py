#!/usr/bin/env python3
"""CLI entry point for Phase 5 historical backtesting and reliability validation."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.backtesting.experiments import (  # noqa: E402
    run_convergence_study_2026,
    run_experiment_1_preseason_backtest,
    run_experiment_2_walk_forward_matches,
)
from src.backtesting.phase5_report import generate_phase5_figures  # noqa: E402

BACKTEST_SEASONS = tuple(range(2010, 2027))  # 17 seasons (each has >= 2 prior seasons)


def main() -> int:
    processed_dir = REPO_ROOT / "data" / "processed"
    reports_dir = REPO_ROOT / "reports"
    fig_dir = reports_dir / "figures"
    elo_dir = REPO_ROOT / "models" / "elo_baseline"

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    deliveries = pd.read_parquet(processed_dir / "deliveries.parquet")
    elo_hist = pd.read_parquet(processed_dir / "elo_history.parquet")

    exp1 = run_experiment_1_preseason_backtest(
        seasons=BACKTEST_SEASONS,
        matches_df=matches,
        deliveries_df=deliveries,
        elo_history_df=elo_hist,
        phase3_elo_dir=elo_dir,
        n_simulations=20_000,
        seed=42,
    )
    exp2 = run_experiment_2_walk_forward_matches(
        seasons=BACKTEST_SEASONS,
        matches_df=matches,
        elo_history_df=elo_hist,
        phase3_elo_dir=elo_dir,
    )
    conv = run_convergence_study_2026(
        matches_df=matches,
        elo_history_df=elo_hist,
        phase3_elo_dir=elo_dir,
    )
    figs = generate_phase5_figures(exp1, exp2, conv, fig_dir)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "backtest_seasons": list(BACKTEST_SEASONS),
        "experiment_1_preseason_backtest": exp1,
        "experiment_2_walk_forward_matches": exp2,
        "convergence_study_2026": conv,
        "figures_generated": figs,
    }
    (reports_dir / "phase5_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    ptv = exp1["points_table_reconstruction_all_19_seasons"]
    print(f"Phase 5 complete — {len(BACKTEST_SEASONS)} seasons backtested (2010–2026)")
    print(f"Points-table reconstruction (2008–2026): {ptv['exact_top4_seasons']}/{ptv['total_seasons']} exact top-4 seasons ({ptv['total_playoff_team_matches']}/{ptv['total_possible_playoff_slots']} playoff teams)")
    print("\n--- Baseline Comparison (2010–2026) ---")
    for m, s in exp1["baseline_comparison"].items():
        print(f"  {m:<20} P(champ)={s['mean_champ_prob']*100:.2f}%  Rank={s['mean_champ_rank']:.2f}  Top1={s['top1_hit_rate']*100:.1f}%  Top3={s['top3_coverage']*100:.1f}%  LogScore={s['mean_log_score']:.4f}  PO={s['mean_playoff_overlap_out_of_4']:.2f}/4")
    agg = exp2["aggregate_phase3_elo_baseline"]
    print(f"\nWalk-forward match eval (n={agg['n_matches']}): LogLoss={agg['log_loss']:.5f}, Brier={agg['brier_score']:.5f}, AUC={agg['roc_auc']:.5f}, Acc={agg['accuracy']:.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
