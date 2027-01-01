#!/usr/bin/env python3
"""CLI entry point for Phase 8 advanced validation, diagnostics, and uncertainty analysis."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.validation.phase8_analysis import (  # noqa: E402
    run_availability_and_squad_sensitivity,
    run_phase8_diagnostics_and_models,
)


def main() -> int:
    processed_dir = REPO_ROOT / "data" / "processed"
    external_dir = REPO_ROOT / "data" / "external" / "ipl2027"
    reports_dir = REPO_ROOT / "reports"

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    deliveries = pd.read_parquet(processed_dir / "deliveries.parquet")
    players = pd.read_parquet(processed_dir / "players.parquet")
    elo_hist = pd.read_parquet(processed_dir / "elo_history.parquet")
    phase3 = json.loads((reports_dir / "phase3_validation.json").read_text(encoding="utf-8"))
    squads_json = json.loads((external_dir / "squads_2027.json").read_text(encoding="utf-8"))
    squad_strengths = json.loads((processed_dir / "squad_strength_2027.json").read_text(encoding="utf-8"))

    diag = run_phase8_diagnostics_and_models(matches, deliveries, players, elo_hist, phase3)
    unc = run_availability_and_squad_sensitivity(
        squads_json, squad_strengths, matches, elo_hist, REPO_ROOT / "models" / "elo_baseline", n_sim=20_000, seed=42
    )

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "diagnostics_and_models": diag,
        **unc,
    }
    (reports_dir / "phase8_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Phase 8 complete — corr(Elo, Squad) = {diag['correlation_elo_vs_squad_diff']}")
    print("Models A–G:")
    for k, v in diag["models_A_to_G"].items():
        ci = v.get("holdout_2026_auc_ci95", {})
        ci_str = f" [{ci['auc_ci95_low']:.3f}, {ci['auc_ci95_high']:.3f}]" if ci else ""
        print(f"  {k:<25} OOF_LL={v['oof_2022_2025']['log_loss']:.5f}  2026_LL={v['holdout_2026']['log_loss']:.5f}  2026_AUC={v['holdout_2026']['roc_auc']:.4f}{ci_str}")
    print("\nUncertainty Decomposition (top 3):")
    for r in unc["uncertainty_decomposition"][:3]:
        print(f"  {r['team']}: base={r['elo_only_prob']*100:.2f}%  MC_HW=±{r['mc_sampling_half_width_pp']:.2f}pp  TotalSpread={r['total_scenario_spread_pp']:.2f}pp  [{r['total_uncertainty_low_pct']:.2f}%–{r['total_uncertainty_high_pct']:.2f}%]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
