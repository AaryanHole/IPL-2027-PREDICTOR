"""
League-stage points table and configurable tiebreaker logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class StandingRow:
    team: str
    played: int = 0
    wins: int = 0
    losses: int = 0
    ties: int = 0
    no_results: int = 0
    points: int = 0
    nrr_proxy: float = 0.0  # Explicitly labelled approximate NRR proxy


def rank_standings(
    rows: list[StandingRow],
    custom_tiebreaker: Callable[[StandingRow], tuple] | None = None,
) -> list[StandingRow]:
    """
    Sort standings descending by points, then approximate NRR (or custom tiebreaker).

    Tiebreakers are replaceable when official IPL 2027 regulations are published.
    """
    if custom_tiebreaker is not None:
        return sorted(rows, key=custom_tiebreaker, reverse=True)
    return sorted(rows, key=lambda r: (r.points, r.nrr_proxy, r.wins, r.team), reverse=True)
