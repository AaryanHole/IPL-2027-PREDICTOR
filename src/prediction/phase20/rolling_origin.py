"""Pre-batched same-date-isolated Elo and LogReg-damped rolling-origin evaluators."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, HOLDOUT_SEASON, OOF_SEASONS


def build_day_batches(df: pd.DataFrame) -> list[tuple[int, list[tuple[str, str, str, int]]]]:
    batches: list[tuple[int, list[tuple[str, str, str, int]]]] = []
    cur_date: str | None = None
    cur_yr = 0
    cur_rows: list[tuple[str, str, str, int]] = []
    for d, yr, mid, t1, t2, y1 in zip(
        df["date"].astype(str),
        df["season_year"].astype(int),
        df["match_id"].astype(str),
        df["team1_key"].astype(str),
        df["team2_key"].astype(str),
        df["target_team1_win"].astype(int),
    ):
        if cur_date is not None and d != cur_date:
            batches.append((cur_yr, cur_rows))
            cur_rows = []
        cur_date = d
        cur_yr = yr
        cur_rows.append((mid, t1, t2, y1))
    if cur_rows:
        batches.append((cur_yr, cur_rows))
    return batches


def run_raw_elo_series(
    batches: list[tuple[int, list[tuple[str, str, str, int]]]],
    k_factor: float,
    season_regression: float,
    scale: float = 400.0,
    init_rating: float = 1500.0,
) -> pd.DataFrame:
    """Raw chess-formula Elo predictions with strict same-date freezing."""
    ratings: dict[str, float] = {}
    last_season: int | None = None
    rows: list[dict[str, Any]] = []

    for yr, day_rows in batches:
        if last_season is not None and yr != last_season:
            for t in list(ratings.keys()):
                ratings[t] = init_rating + (1.0 - season_regression) * (ratings[t] - init_rating)
        last_season = yr

        updates: list[tuple[str, str, float]] = []
        for mid, t1, t2, y1 in day_rows:
            r1 = ratings.get(t1, init_rating)
            r2 = ratings.get(t2, init_rating)
            p1 = 1.0 / (1.0 + 10.0 ** ((r2 - r1) / scale))
            rows.append({"match_id": mid, "season_year": yr, "elo_diff": r1 - r2, "p1": p1, "y1": y1})
            delta = k_factor * (y1 - p1)
            updates.append((t1, t2, delta))

        for t1, t2, delta in updates:
            ratings[t1] = ratings.get(t1, init_rating) + delta
            ratings[t2] = ratings.get(t2, init_rating) - delta

    return pd.DataFrame(rows)


def run_damped_elo_logreg(df: pd.DataFrame, c_val: float = 0.5) -> tuple[pd.DataFrame, dict[int, float]]:
    """Reproduce Phase 18 antisymmetric LogReg-damped Elo baseline cleanly."""
    rows: list[dict[str, Any]] = []
    slopes: dict[int, float] = {}

    for yr in OOF_SEASONS + [HOLDOUT_SEASON]:
        tr = df[df["season_year"] < yr]
        va = df[df["season_year"] == yr]
        X_tr = tr[["elo_diff_pre"]].to_numpy(dtype=float)
        y_tr = tr["target_team1_win"].to_numpy(dtype=int)
        clf = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=c_val, max_iter=500, random_state=DEFAULT_SEED))])
        clf.fit(np.vstack([X_tr, -X_tr]), np.concatenate([y_tr, 1 - y_tr]))
        slopes[yr] = round(float(clf.named_steps["clf"].coef_[0][0]), 5)
        p_va = clf.predict_proba(va[["elo_diff_pre"]].to_numpy(dtype=float))[:, 1]
        for mid, y1, p1 in zip(va["match_id"].astype(str), va["target_team1_win"].astype(int), p_va):
            rows.append({"match_id": mid, "season_year": yr, "p1": float(p1), "y1": int(y1)})

    return pd.DataFrame(rows), slopes
