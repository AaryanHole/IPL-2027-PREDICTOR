"""Sample-size-shrunk venue advantage & head-to-head intelligence (strictly antisymmetric)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_shrunk_venue_features(
    df: pd.DataFrame,
    venue_prior_weight: float = 8.0,
    h2h_prior_weight: float = 6.0,
) -> pd.DataFrame:
    """Apply empirical Bayes shrinkage toward 0.50 for team-venue & H2H win rates."""
    out = df.copy()

    def _shrink_team_wr(wr_col: str, n_col: str, prior_k: float) -> pd.Series:
        wr = pd.to_numeric(out[wr_col], errors="coerce").fillna(0.5)
        n = pd.to_numeric(out[n_col], errors="coerce").fillna(0.0).clip(lower=0.0)
        return (wr * n + 0.5 * prior_k) / (n + prior_k)

    v1 = _shrink_team_wr("t1_venue_win_rate_prior", "t1_venue_matches_prior", venue_prior_weight)
    v2 = _shrink_team_wr("t2_venue_win_rate_prior", "t2_venue_matches_prior", venue_prior_weight)
    out["p18_venue_shrunk_diff"] = v1 - v2

    # Venue average score differential (shrunk by team sample at venue)
    s1 = pd.to_numeric(out["t1_venue_avg_score_prior"], errors="coerce")
    s2 = pd.to_numeric(out["t2_venue_avg_score_prior"], errors="coerce")
    v_par = pd.to_numeric(out["venue_avg_inn1_score"], errors="coerce").fillna(165.0)
    n1 = pd.to_numeric(out["t1_venue_matches_prior"], errors="coerce").fillna(0.0).clip(lower=0.0)
    n2 = pd.to_numeric(out["t2_venue_matches_prior"], errors="coerce").fillna(0.0).clip(lower=0.0)
    adj1 = (s1.fillna(v_par) * n1 + v_par * venue_prior_weight) / (n1 + venue_prior_weight)
    adj2 = (s2.fillna(v_par) * n2 + v_par * venue_prior_weight) / (n2 + venue_prior_weight)
    out["p18_venue_score_shrunk_diff"] = adj1 - adj2

    # Shrunk centered H2H advantage (0.0 when no prior meetings)
    h2h_wr = pd.to_numeric(out["h2h_team1_win_rate_prior"], errors="coerce").fillna(0.5)
    h2h_n = pd.to_numeric(out["h2h_matches_prior"], errors="coerce").fillna(0.0).clip(lower=0.0)
    out["p18_h2h_shrunk_diff"] = ((h2h_wr * h2h_n + 0.5 * h2h_prior_weight) / (h2h_n + h2h_prior_weight)) - 0.5

    # Ensure finite outputs everywhere
    for col in ("p18_venue_shrunk_diff", "p18_venue_score_shrunk_diff", "p18_h2h_shrunk_diff"):
        out[col] = np.nan_to_num(out[col].to_numpy(dtype=float), nan=0.0, posinf=0.0, neginf=0.0)

    return out
