"""
Read-only cached data & artifact loader for the FastAPI backend.

Loads Parquet tables, JSON reports, and Phase 3 Elo model artifact ONCE into memory
instead of reading disk on every API request. Missing artifacts raise clear
ArtifactUnavailableError rather than fabricating fallback data.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.config import (
    ACTIVE_10_TEAMS,
    DATA_PROCESSED_DIR,
    MODELS_DIR,
    REPORTS_DIR,
)
from backend.app.core.exceptions import ArtifactUnavailableError
from src.simulation.match_probability import EloMatchProbabilityEngine
from src.simulation.nrr_calculator import NRRProxyDistribution, estimate_nrr_distribution_from_matches


class DataStore:
    """Immutable singleton cache holding loaded read-only project artifacts."""

    def __init__(
        self,
        processed_dir: Path = DATA_PROCESSED_DIR,
        reports_dir: Path = REPORTS_DIR,
        models_dir: Path = MODELS_DIR,
    ) -> None:
        self.processed_dir = processed_dir
        self.reports_dir = reports_dir
        self.models_dir = models_dir

        self._json_cache: dict[str, dict[str, Any]] = {}
        self._df_cache: dict[str, pd.DataFrame] = {}
        self._elo_engine: EloMatchProbabilityEngine | None = None
        self._nrr_dist: NRRProxyDistribution | None = None
        self._post_2026_elos: dict[str, float] | None = None

    def get_json_report(self, filename: str) -> dict[str, Any]:
        if filename not in self._json_cache:
            path = self.reports_dir / filename
            if not path.exists():
                raise ArtifactUnavailableError(f"Required report artifact missing: {filename}")
            self._json_cache[filename] = json.loads(path.read_text(encoding="utf-8"))
        return self._json_cache[filename]

    def get_parquet(self, filename: str) -> pd.DataFrame:
        if filename not in self._df_cache:
            path = self.processed_dir / filename
            if not path.exists():
                raise ArtifactUnavailableError(f"Required Parquet dataset missing: {filename}")
            self._df_cache[filename] = pd.read_parquet(path)
        return self._df_cache[filename]

    def get_elo_engine(self) -> EloMatchProbabilityEngine:
        if self._elo_engine is None:
            model_dir = self.models_dir / "elo_baseline"
            if not (model_dir / "model.joblib").exists():
                raise ArtifactUnavailableError("Phase 3 model artifact missing: models/elo_baseline/model.joblib")
            self._elo_engine = EloMatchProbabilityEngine.from_phase3_artifact(model_dir, logit_scale=1.0)
        return self._elo_engine

    def get_nrr_distribution(self) -> NRRProxyDistribution:
        if self._nrr_dist is None:
            matches = self.get_parquet("matches.parquet")
            self._nrr_dist = estimate_nrr_distribution_from_matches(matches)
        return self._nrr_dist

    def get_post_2026_elos(self) -> dict[str, float]:
        if self._post_2026_elos is None:
            elo_df = self.get_parquet("elo_history.parquet")
            latest: dict[str, float] = {}
            for row in elo_df.itertuples(index=False):
                latest[str(row.team1_key)] = float(row.team1_elo_post)
                latest[str(row.team2_key)] = float(row.team2_elo_post)
            self._post_2026_elos = {t: latest[t] for t in ACTIVE_10_TEAMS if t in latest}
        return dict(self._post_2026_elos)


@lru_cache(maxsize=1)
def get_data_store() -> DataStore:
    return DataStore()
