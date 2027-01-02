"""Strictly chronological adaptive-K Elo with same-date freezing."""

from __future__ import annotations

from typing import Any

import pandas as pd


def run_adaptive_elo(
    batches: list[tuple[int, list[tuple[str, str, str, int]]]],
    base_k: float = 12.0,
    min_k: float = 8.0,
    max_k: float = 20.0,
    season_regression: float = 0.50,
    scale: float = 400.0,
    init_rating: float = 1500.0,
    mega_auction_years: set[int] | None = None,
) -> pd.DataFrame:
    """Adaptive-K Elo: elevates K modestly early in mega-auction/new-regime seasons,
    then decays K toward `min_k` as season evidence accumulates. Never leaks future outcomes.
    """
    auction_yrs = mega_auction_years if mega_auction_years is not None else {2011, 2014, 2018, 2022, 2025}
    ratings: dict[str, float] = {}
    last_season: int | None = None
    season_match_idx = 0
    rows: list[dict[str, Any]] = []

    for yr, day_rows in batches:
        if last_season is not None and yr != last_season:
            reg = max(season_regression, 0.65) if yr in auction_yrs else season_regression
            for t in list(ratings.keys()):
                ratings[t] = init_rating + (1.0 - reg) * (ratings[t] - init_rating)
            season_match_idx = 0
        last_season = yr

        updates: list[tuple[str, str, float]] = []
        for mid, t1, t2, y1 in day_rows:
            r1 = ratings.get(t1, init_rating)
            r2 = ratings.get(t2, init_rating)
            p1 = 1.0 / (1.0 + 10.0 ** ((r2 - r1) / scale))
            # Bounded adaptive K using only current-season match index (strictly prior)
            if yr in auction_yrs and season_match_idx < 25:
                k_eff = min(max_k, base_k + 4.0 * (1.0 - season_match_idx / 25.0))
            else:
                k_eff = max(min_k, base_k - 2.0 * min(1.0, season_match_idx / 40.0))
            rows.append(
                {
                    "match_id": mid,
                    "season_year": yr,
                    "elo_diff": r1 - r2,
                    "k_used": round(float(k_eff), 2),
                    "p1": p1,
                    "y1": y1,
                }
            )
            updates.append((t1, t2, k_eff * (y1 - p1)))
            season_match_idx += 1

        for t1, t2, delta in updates:
            ratings[t1] = ratings.get(t1, init_rating) + delta
            ratings[t2] = ratings.get(t2, init_rating) - delta

    return pd.DataFrame(rows)
