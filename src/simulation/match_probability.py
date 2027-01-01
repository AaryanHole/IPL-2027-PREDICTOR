"""
Match win-probability engine integrating the selected Phase 3 `elo_baseline` model.

Important technical finding from Phase 3:
  The unconstrained Platt/sigmoid calibrator fitted on 2022-2025 OOF (where AUC < 0.50)
  slightly inverted the slope of elo_diff_pre. Therefore, this simulation engine
  uses the **uncalibrated monotonic Phase 3 `elo_baseline` sklearn Pipeline**, which
  achieved the best locked 2026 holdout metrics (LogLoss=0.69131, Brier=0.24908,
  AUC=0.52099) and preserves strict monotonicity with respect to Elo difference.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


class EloMatchProbabilityEngine:
    """Symmetric, monotonic Elo-based match win probability engine."""

    def __init__(
        self,
        model_pipeline: Any | None = None,
        mode: str = "phase3_elo_baseline",
        logit_scale: float = 1.0,
        elo_scale: float = 400.0,
    ) -> None:
        if mode not in {"phase3_elo_baseline", "standard_logistic_elo"}:
            raise ValueError(f"Unsupported probability engine mode: {mode!r}")
        if mode == "phase3_elo_baseline" and model_pipeline is None:
            raise ValueError("model_pipeline is required for mode='phase3_elo_baseline'")
        if logit_scale <= 0:
            raise ValueError("logit_scale must be strictly positive")

        self.model_pipeline = model_pipeline
        self.mode = mode
        self.logit_scale = float(logit_scale)
        self.elo_scale = float(elo_scale)

    @classmethod
    def from_phase3_artifact(
        cls,
        artifact_dir: Path,
        logit_scale: float = 1.0,
    ) -> EloMatchProbabilityEngine:
        """Load the saved Phase 3 `elo_baseline` pipeline without modifying it."""
        pipe = joblib.load(artifact_dir / "model.joblib")
        return cls(model_pipeline=pipe, mode="phase3_elo_baseline", logit_scale=logit_scale)

    def predict_proba_from_diff(self, elo_diff: np.ndarray | float) -> np.ndarray:
        """
        Compute strictly symmetric Team-1 win probability from (elo1 - elo2).

        Applies optional `logit_scale` around 0 in log-odds space to support
        variance/sharpness sensitivity scenarios.
        """
        diff = np.asarray(elo_diff, dtype=float)
        scalar = diff.ndim == 0
        orig_shape = diff.shape
        diff_flat = np.atleast_1d(diff).ravel()

        if self.mode == "phase3_elo_baseline":
            df_fwd = pd.DataFrame({"elo_diff_pre": diff_flat})
            df_rev = pd.DataFrame({"elo_diff_pre": -diff_flat})
            p_fwd = self.model_pipeline.predict_proba(df_fwd)[:, 1]
            p_rev = self.model_pipeline.predict_proba(df_rev)[:, 1]
            p_base = 0.5 * (p_fwd + (1.0 - p_rev))
        else:
            p_base = 1.0 / (1.0 + 10.0 ** (-diff_flat / self.elo_scale))

        p_base = np.clip(p_base, 1e-6, 1.0 - 1e-6)
        if self.logit_scale != 1.0:
            logits = np.log(p_base / (1.0 - p_base)) * self.logit_scale
            p_out = 1.0 / (1.0 + np.exp(-logits))
        else:
            p_out = p_base

        p_out = np.clip(p_out, 1e-6, 1.0 - 1e-6)
        return p_out[0] if scalar else p_out.reshape(orig_shape)

    def predict_match_proba(self, elo_team1: float, elo_team2: float) -> tuple[float, float]:
        """Return (P(team1 wins), P(team2 wins)) with exact symmetry."""
        p1 = float(self.predict_proba_from_diff(elo_team1 - elo_team2))
        return p1, 1.0 - p1

    def check_monotonicity(self) -> dict[str, Any]:
        """Verify predicted win probability increases monotonically with elo_diff."""
        grid = np.linspace(-300.0, 300.0, 121)
        probs = self.predict_proba_from_diff(grid)
        diffs = np.diff(probs)
        return {
            "is_monotone_non_decreasing": bool(np.all(diffs >= -1e-12)),
            "is_strictly_increasing": bool(np.all(diffs > 0.0)),
            "prob_at_minus_150": round(float(self.predict_proba_from_diff(-150.0)), 5),
            "prob_at_0": round(float(self.predict_proba_from_diff(0.0)), 5),
            "prob_at_plus_150": round(float(self.predict_proba_from_diff(150.0)), 5),
        }
