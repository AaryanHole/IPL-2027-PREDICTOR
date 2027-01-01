"""
Standard IPL 4-team playoff bracket simulator:
  - Qualifier 1: 1st vs 2nd
  - Eliminator:  3rd vs 4th
  - Qualifier 2: Loser(Qualifier 1) vs Winner(Eliminator)
  - Final:       Winner(Qualifier 1) vs Winner(Qualifier 2)
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .match_probability import EloMatchProbabilityEngine


@dataclass(frozen=True)
class PlayoffResult:
    champion: str
    runner_up: str
    q1_teams: tuple[str, str]
    elim_teams: tuple[str, str]
    q2_teams: tuple[str, str]
    final_teams: tuple[str, str]


def simulate_ipl_playoffs(
    rng: np.random.Generator,
    top_four: tuple[str, str, str, str],
    team_elos: dict[str, float],
    prob_engine: EloMatchProbabilityEngine,
) -> PlayoffResult:
    """Simulate the standard IPL 4-team playoff bracket with no draws."""
    r1, r2, r3, r4 = top_four

    # Qualifier 1: 1st vs 2nd
    p_q1, _ = prob_engine.predict_match_proba(team_elos[r1], team_elos[r2])
    if float(rng.random()) < p_q1:
        q1_winner, q1_loser = r1, r2
    else:
        q1_winner, q1_loser = r2, r1

    # Eliminator: 3rd vs 4th
    p_el, _ = prob_engine.predict_match_proba(team_elos[r3], team_elos[r4])
    elim_winner = r3 if float(rng.random()) < p_el else r4

    # Qualifier 2: Loser(Q1) vs Winner(Elim)
    p_q2, _ = prob_engine.predict_match_proba(team_elos[q1_loser], team_elos[elim_winner])
    q2_winner = q1_loser if float(rng.random()) < p_q2 else elim_winner

    # Final: Winner(Q1) vs Winner(Q2)
    p_fin, _ = prob_engine.predict_match_proba(team_elos[q1_winner], team_elos[q2_winner])
    if float(rng.random()) < p_fin:
        champion, runner_up = q1_winner, q2_winner
    else:
        champion, runner_up = q2_winner, q1_winner

    return PlayoffResult(
        champion=champion,
        runner_up=runner_up,
        q1_teams=(r1, r2),
        elim_teams=(r3, r4),
        q2_teams=(q1_loser, elim_winner),
        final_teams=(q1_winner, q2_winner),
    )
