"""Evaluates candidate batting & bowling tactical options using Phase 10 probability engine."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.match_probability import DynamicWinProbabilityEngine
from src.strategy_intelligence import confidence_tier
from src.strategy_intelligence.batting.batting_resource_manager import evaluate_batting_resources
from src.strategy_intelligence.decision_engine.decision_state import DecisionState


def _candidate_outcome(
    engine: DynamicWinProbabilityEngine,
    state: DecisionState,
    label: str,
    category: str,
    delta_runs_next_2ov: int,
    delta_wkts_next_2ov: int,
    sample_balls: int,
    evidence: str,
    limitation: str,
) -> dict[str, Any]:
    next_balls = max(0, state.balls_remaining - 12)
    next_runs = state.runs + max(0, delta_runs_next_2ov)
    next_wkts_rem = max(0, state.wickets_remaining - max(0, delta_wkts_next_2ov))

    p_base = engine.predict_batting_team_prob(
        innings_number=state.innings_number,
        runs=state.runs,
        wickets_remaining=state.wickets_remaining,
        balls_remaining=state.balls_remaining,
        target=state.target if state.innings_number >= 2 else None,
        overs_limit=state.overs_limit,
    )
    p_after = engine.predict_batting_team_prob(
        innings_number=state.innings_number,
        runs=next_runs,
        wickets_remaining=next_wkts_rem,
        balls_remaining=next_balls,
        target=state.target if state.innings_number >= 2 else None,
        overs_limit=state.overs_limit,
    )
    return {
        "candidate": label,
        "category": category,
        "baseline_win_prob": round(p_base, 4),
        "projected_win_prob": round(p_after, 4),
        "delta_win_prob": round(p_after - p_base, 4),
        "assumed_next_2_overs": f"+{delta_runs_next_2ov} runs, -{delta_wkts_next_2ov} wkt",
        "historical_evidence": evidence,
        "sample_size_balls": sample_balls,
        "confidence": confidence_tier(sample_balls),
        "limitations": limitation,
    }


def evaluate_tactical_decisions(
    state: DecisionState,
    engine: DynamicWinProbabilityEngine | None = None,
) -> dict[str, Any]:
    eng = engine or DynamicWinProbabilityEngine()
    resources = evaluate_batting_resources(
        runs=state.runs,
        wickets_remaining=state.wickets_remaining,
        balls_remaining=state.balls_remaining,
        target=state.target if state.innings_number >= 2 else None,
        overs_limit=state.overs_limit,
    )

    candidates = [
        _candidate_outcome(
            eng, state, "Balanced Strike Rotation", "batting", 16, 0, 1800,
            "Historical IPL middle-to-death low-risk overs average ~8.0 rpo with minimal wicket loss.",
            "Assumes execution without wicket loss; actual outcomes depend on bowler quality.",
        ),
        _candidate_outcome(
            eng, state, "Aggressive Boundary Push", "batting", 24, 1, 1400,
            "High-intent boundary approach lifts run rate (~12 rpo) while carrying elevated dismissal risk.",
            "Loss of 2 wickets quickly reverses the expected gain.",
        ),
        _candidate_outcome(
            eng, state, "Preserve Wickets (Anchor)", "batting", 12, 0, 1500,
            "Low-risk consolidation preserves resources for final-over acceleration.",
            "Can leave an unsustainable RRR if executed too late in a chase.",
        ),
        _candidate_outcome(
            eng, state, "Deploy Death Specialist / Attacking Pace", "bowling", 14, 1, 1200,
            "Restricting opposition to ~7 rpo with 1 wicket in 2 overs shifts chase probability meaningfully.",
            "Evaluated from historical phase averages, not pitch/trajectory physics.",
        ),
    ]
    candidates.sort(key=lambda c: -c["projected_win_prob"] if c["category"] == "batting" else c["projected_win_prob"])

    return {
        "state": state.to_dict(),
        "model_name": eng.model_name,
        "resource_context": resources,
        "candidates": candidates,
        "disclaimer": (
            "Hypothetical 2-over tactical scenarios evaluated with the Phase 10 in-match model. "
            "Not guaranteed outcomes or causal proof."
        ),
    }
