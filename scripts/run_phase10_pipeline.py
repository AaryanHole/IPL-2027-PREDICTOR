"""Phase 10 pipeline: train in-match win probability models & verify historical replay."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.match_intelligence.match_probability import (
    DynamicWinProbabilityEngine,
    train_and_evaluate_in_match_models,
)
from src.match_intelligence.replay_engine import replay_match


def main() -> None:
    print("Training & evaluating Phase 10 in-match win probability models...")
    model_summary = train_and_evaluate_in_match_models()
    print(f"Selected model (by 2022-2025 val log_loss): {model_summary['selected_model']}")
    for name, metrics in model_summary["models"].items():
        v = metrics["val_2022_2025"]
        h = metrics["holdout_2026"]
        print(
            f"  {name:24s} | val LL={v['log_loss']:.5f} AUC={v['roc_auc']:.4f} Brier={v['brier_score']:.5f} "
            f"| 2026 LL={h['log_loss']:.5f} AUC={h['roc_auc']:.4f} Brier={h['brier_score']:.5f}"
        )

    matches_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")
    deliveries_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")
    engine = DynamicWinProbabilityEngine()

    # Verify conservation on 10 recent decisive matches + 2 Super Over matches
    recent_ids = (
        matches_df.sort_values("date", ascending=False)["match_id"].astype(str).head(10).tolist()
    )
    so_ids = (
        matches_df[matches_df["super_over_occurred"].astype(bool)]["match_id"]
        .astype(str)
        .head(2)
        .tolist()
    )
    check_ids = list(dict.fromkeys(recent_ids + so_ids))

    replay_checks = []
    mismatches = 0
    for mid in check_ids:
        rep = replay_match(mid, matches_df, deliveries_df, engine)
        expected_runs = int(
            deliveries_df[deliveries_df["match_id"].astype(str) == mid]["runs_total"].sum()
        )
        actual_runs = sum(
            int(inn["runs"]) for inn in rep["match_state"]["innings"].values()
        )
        expected_deliv = int(
            len(deliveries_df[deliveries_df["match_id"].astype(str) == mid])
        )
        actual_deliv = int(rep["deliveries_count"])
        ok = (expected_runs == actual_runs) and (expected_deliv == actual_deliv)
        if not ok:
            mismatches += 1
        replay_checks.append(
            {
                "match_id": mid,
                "date": rep["match_state"]["date"],
                "teams": f"{rep['match_state']['team1']} vs {rep['match_state']['team2']}",
                "has_super_over": rep["match_state"]["has_super_over"],
                "expected_runs": expected_runs,
                "replayed_runs": actual_runs,
                "expected_deliveries": expected_deliv,
                "replayed_deliveries": actual_deliv,
                "conservation_ok": ok,
                "final_prob_team1": rep["probability_history"]["entries"][-1]["win_prob_team1"]
                if rep["probability_history"]["entries"]
                else None,
                "actual_winner": rep["actual_winner"],
            }
        )

    report = {
        "phase": 10,
        "model_evaluation": model_summary,
        "replay_conservation": {
            "matches_checked": len(replay_checks),
            "mismatches": mismatches,
            "all_passed": mismatches == 0,
            "checks": replay_checks,
        },
        "live_adapter": {
            "provider_interface": "LiveFeedProvider (ABC)",
            "active_provider": "HistoricalReplayProvider",
            "external_live_api_configured": False,
        },
    }
    out_path = REPO_ROOT / "reports" / "phase10_validation.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Replay conservation: {len(replay_checks) - mismatches}/{len(replay_checks)} exact matches.")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
