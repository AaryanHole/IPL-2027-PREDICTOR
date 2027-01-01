#!/usr/bin/env python3
"""CLI entry point for Phase 4 Monte Carlo IPL 2027 tournament simulation."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.simulation.nrr_calculator import estimate_nrr_distribution_from_matches  # noqa: E402
from src.simulation.simulation_report import generate_phase4_figures  # noqa: E402
from src.simulation.tournament_config import ACTIVE_10_TEAMS, build_illustrative_ipl_2027_config  # noqa: E402
from src.simulation.uncertainty import run_all_scenarios  # noqa: E402


def _load_post_2026_elos(elo_history_path: Path) -> dict[str, float]:
    elo_df = pd.read_parquet(elo_history_path)
    latest: dict[str, float] = {}
    for row in elo_df.itertuples(index=False):
        latest[str(row.team1_key)] = float(row.team1_elo_post)
        latest[str(row.team2_key)] = float(row.team2_elo_post)
    return {t: latest[t] for t in ACTIVE_10_TEAMS}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase 4 IPL 2027 Monte Carlo simulation.")
    parser.add_argument("--n-sim", type=int, default=50_000, help="Primary baseline simulation count.")
    parser.add_argument("--n-sens", type=int, default=20_000, help="Sensitivity scenario simulation count.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    processed_dir = REPO_ROOT / "data" / "processed"
    reports_dir = REPO_ROOT / "reports"
    fig_dir = reports_dir / "figures"

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    post_2026_elos = _load_post_2026_elos(processed_dir / "elo_history.parquet")
    nrr_dist = estimate_nrr_distribution_from_matches(matches)
    config = build_illustrative_ipl_2027_config()

    scenarios_out = run_all_scenarios(
        config=config,
        post_2026_elos=post_2026_elos,
        phase3_elo_dir=REPO_ROOT / "models" / "elo_baseline",
        nrr_dist=nrr_dist,
        n_simulations_primary=args.n_sim,
        n_simulations_sensitivity=args.n_sens,
        seed=args.seed,
    )
    figs = generate_phase4_figures(scenarios_out, fig_dir)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tournament_config_summary": {
            "name": config.name,
            "season_year": config.season_year,
            "is_illustrative": config.is_illustrative,
            "team_count": len(config.teams),
            "fixture_count": len(config.fixtures),
            "matches_per_team": config.matches_per_team(),
            "no_result_prob": config.no_result_prob,
            "metadata": config.metadata,
        },
        "nrr_proxy_distribution": {
            "mean_abs_rpo_diff": nrr_dist.mean_abs_rpo_diff,
            "std_abs_rpo_diff": nrr_dist.std_abs_rpo_diff,
            "sample_matches": nrr_dist.sample_matches,
            "source_note": nrr_dist.source_note,
        },
        "post_2026_elos": {k: round(v, 2) for k, v in post_2026_elos.items()},
        "figures_generated": figs,
        **scenarios_out,
    }
    (reports_dir / "phase4_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    base = scenarios_out["scenarios"]["A_elo_baseline"]
    print(f"Phase 4 complete — primary n={base['n_simulations']:,}, sum(P_champ)={base['champ_prob_sum']}")
    print("Scenario A (Historical Elo Baseline, alpha=0.25) — Simulated Championship Probabilities:")
    for row in base["team_results"]:
        print(
            f"  {row['team']:<5} Elo={row['elo_input']:>7.2f}  "
            f"Champ={row['champ_prob']*100:>5.2f}% [{row['champ_ci95_low']*100:.2f}-{row['champ_ci95_high']*100:.2f}]  "
            f"Final={row['final_prob']*100:>5.1f}%  PO={row['playoff_prob']*100:>5.1f}%  AvgPts={row['avg_points']:.2f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
