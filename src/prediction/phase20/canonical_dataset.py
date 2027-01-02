"""Single canonical match dataset loader enforcing strict chronological ordering."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]


def load_canonical_decisive_matches(path: Path | None = None) -> pd.DataFrame:
    """Load decisive binary IPL matches sorted identically by `(date, match_id)`."""
    src = path or (REPO_ROOT / "data" / "processed" / "historical_feature_dataset.parquet")
    df = pd.read_parquet(src)
    dec = df[(df["target_outcome_type"] == "normal") & df["target_team1_win"].notna()].copy()
    dec = dec.sort_values(["date", "match_id"], kind="mergesort").reset_index(drop=True)
    dec["match_id"] = dec["match_id"].astype(str)
    dec["season_year"] = dec["season_year"].astype(int)
    dec["target_team1_win"] = dec["target_team1_win"].astype(int)
    return dec
