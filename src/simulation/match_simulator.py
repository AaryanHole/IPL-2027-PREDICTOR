"""
Single-match stochastic simulation helper (supports optional no-result outcomes).
"""

from __future__ import annotations

import numpy as np


def simulate_single_match(
    rng: np.random.Generator,
    team1: str,
    team2: str,
    team1_win_prob: float,
    no_result_prob: float = 0.0,
) -> str | None:
    """
    Simulate one fixture outcome.

    Returns:
      - team1 if team1 wins
      - team2 if team2 wins
      - None if match is a no-result (washout/abandoned)
    """
    if no_result_prob > 0.0 and float(rng.random()) < no_result_prob:
        return None
    return team1 if float(rng.random()) < team1_win_prob else team2
