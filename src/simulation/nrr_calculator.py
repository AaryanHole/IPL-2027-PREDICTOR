"""
Approximate Net Run Rate (NRR) estimation grounded in historical IPL match margins.

IMPORTANT LIMITATION:
  A binary match-winner model does NOT predict exact ball-by-ball scores or overs.
  NRR values generated here are **statistically approximate proxies** sampled from
  the empirical historical distribution of completed T20 match run-rate differentials,
  used solely as a realistic league-stage tiebreaker inside Monte Carlo simulations.
  They are NEVER official IPL NRR values.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class NRRProxyDistribution:
    """Empirical per-match run-rate-differential parameters (runs per over)."""

    mean_abs_rpo_diff: float
    std_abs_rpo_diff: float
    sample_matches: int
    source_note: str = "Approximate proxy from historical normal IPL matches (not official NRR)"

    def sample_winner_rpo_diff(self, rng: np.random.Generator, size: int | tuple[int, ...]) -> np.ndarray:
        """
        Sample strictly positive winning-team run-rate differential (runs/over).

        Uses a truncated-normal proxy calibrated to historical completed matches.
        """
        raw = rng.normal(loc=self.mean_abs_rpo_diff, scale=self.std_abs_rpo_diff, size=size)
        return np.clip(raw, 0.05, 5.5)


def estimate_nrr_distribution_from_matches(matches: pd.DataFrame) -> NRRProxyDistribution:
    """
    Estimate winning-team run-rate-differential distribution from historical
    completed normal IPL matches (win_by_runs or win_by_wickets).
    """
    normal = matches.loc[matches["outcome_type"] == "normal"].copy()
    rpo_diffs: list[float] = []

    for row in normal.itertuples(index=False):
        if pd.notna(row.win_by_runs):
            # Runs margin over a standard 20-over match.
            rpo_diffs.append(float(row.win_by_runs) / 20.0)
        elif pd.notna(row.win_by_wickets):
            # Empirical proxy: teams winning by w wickets typically finish ~0.18 * w RPO ahead.
            rpo_diffs.append(max(0.05, float(row.win_by_wickets) * 0.18))

    arr = np.asarray(rpo_diffs, dtype=float)
    return NRRProxyDistribution(
        mean_abs_rpo_diff=round(float(arr.mean()), 4),
        std_abs_rpo_diff=round(float(arr.std(ddof=1)), 4),
        sample_matches=int(len(arr)),
    )


def calculate_nrr(runs_for: float, overs_for: float, runs_against: float, overs_against: float) -> float:
    """Exact cricket Net Run Rate formula with safe zero-overs handling."""
    if overs_for <= 0.0 or overs_against <= 0.0:
        return 0.0
    return (runs_for / overs_for) - (runs_against / overs_against)
