"""Reconciles periodic scorecard snapshots against reconstructed delivery totals."""

from __future__ import annotations

from typing import Any

from src.match_intelligence.providers.base_provider import NormalizedScorecard


def reconcile_scorecard(
    reconstructed_runs: int,
    reconstructed_wickets: int,
    reconstructed_legal_balls: int,
    scorecard: NormalizedScorecard | None,
) -> dict[str, Any]:
    """Flag discrepancies when a provider scorecard disagrees with delivery sums."""
    if scorecard is None:
        return {"reconciled": True, "scorecard_available": False, "discrepancies": []}

    discrepancies: list[str] = []
    if scorecard.runs != reconstructed_runs:
        discrepancies.append(f"runs: scorecard={scorecard.runs} vs deliveries={reconstructed_runs}")
    if scorecard.wickets != reconstructed_wickets:
        discrepancies.append(f"wickets: scorecard={scorecard.wickets} vs deliveries={reconstructed_wickets}")
    if scorecard.legal_balls != reconstructed_legal_balls:
        discrepancies.append(
            f"legal_balls: scorecard={scorecard.legal_balls} vs deliveries={reconstructed_legal_balls}"
        )

    return {
        "reconciled": len(discrepancies) == 0,
        "scorecard_available": True,
        "discrepancies": discrepancies,
        "authoritative_score": f"{scorecard.runs}/{scorecard.wickets} ({scorecard.overs})",
        "provider_timestamp": scorecard.provider_timestamp,
        "retrieved_at": scorecard.retrieved_at,
    }
