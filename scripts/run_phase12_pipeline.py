"""Phase 12 pipeline: validate batting, bowling, matchups, partnerships & tactical simulation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.strategy_intelligence.batting.batting_strategy_evaluator import evaluate_team_batting_strategy
from src.strategy_intelligence.batting.partnership_strategy import analyze_team_partnerships
from src.strategy_intelligence.bowling.batter_bowler_matchups import compute_top_matchups
from src.strategy_intelligence.bowling.bowling_allocation import validate_and_score_allocation
from src.strategy_intelligence.bowling.bowling_plan_evaluator import evaluate_team_bowling_strategy
from src.strategy_intelligence.decision_engine.decision_state import DecisionState
from src.strategy_intelligence.decision_engine.strategy_evaluator import evaluate_tactical_decisions
from src.strategy_intelligence.simulation.tactical_simulator import compare_tactical_scenarios


def main() -> None:
    m_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")
    d_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")

    cutoff = "2026-01-01"
    bat_rcb = evaluate_team_batting_strategy(d_df, "RCB", before_date=cutoff, matches_df=m_df)
    bowl_mi = evaluate_team_bowling_strategy(d_df, "MI", before_date=cutoff, matches_df=m_df)
    partners = analyze_team_partnerships(d_df, m_df, team_filter=None, min_balls=60, limit=10)
    matchups = compute_top_matchups(d_df, min_balls=36, limit=10, before_date=cutoff, matches_df=m_df)

    # Validate bowling 4-over cap rule
    valid_alloc = validate_and_score_allocation({"B1": 4, "B2": 4, "B3": 4, "B4": 4, "B5": 4}, 20)
    invalid_alloc = validate_and_score_allocation({"B1": 5, "B2": 4, "B3": 4, "B4": 4, "B5": 3}, 20)

    decisions = evaluate_tactical_decisions(
        DecisionState(team1="RCB", team2="GT", batting_team="RCB", innings_number=2, runs=110, wickets_remaining=6, balls_remaining=42, target=175)
    )
    sim = compare_tactical_scenarios(n_sim=5000, seed=42)

    report = {
        "phase": 12,
        "chronological_cutoff": cutoff,
        "batting_sample_team": "RCB",
        "batting_phases_rcb": bat_rcb["phase_profile"],
        "bowling_sample_team": "MI",
        "bowling_phases_mi": bowl_mi["phase_profile"],
        "top_partnerships_count": partners["count"],
        "top_partnership": partners["partnerships"][0] if partners["partnerships"] else None,
        "top_matchups_count": len(matchups),
        "top_matchup": matchups[0] if matchups else None,
        "bowling_cap_validation": {
            "valid_4_over_cap": valid_alloc["valid"],
            "invalid_5_over_rejected": not invalid_alloc["valid"],
        },
        "tactical_decision_sample": {
            "candidates_count": len(decisions["candidates"]),
            "model_name": decisions["model_name"],
        },
        "tactical_simulation_5000": sim,
        "limitations": [
            "Cricsheet data lacks pitch speed, swing/seam trajectory, and fielding placement coordinates.",
            "Tactical simulations represent hypothetical 2-over distributions, not guaranteed causal gains.",
            "Small-sample matchups and positions apply empirical Bayes shrinkage and confidence warnings.",
        ],
    }
    out = REPO_ROOT / "reports" / "phase12_validation.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Phase 12 validation complete -> {out}")
    print(f"  RCB top phase profile (death SR): {bat_rcb['phase_profile']['death']['strike_rate']}")
    print(f"  MI bowling death econ: {bowl_mi['phase_profile']['death']['economy']}")
    print(f"  Top partnership: {report['top_partnership']['batter1']} & {report['top_partnership']['batter2']} ({report['top_partnership']['runs']} runs)")
    print(f"  Tactical MC (5k): base={sim['baseline_strategy']['mean_win_prob']} vs alt={sim['alternative_strategy']['mean_win_prob']} (delta={sim['expected_delta_win_prob']})")


if __name__ == "__main__":
    main()
