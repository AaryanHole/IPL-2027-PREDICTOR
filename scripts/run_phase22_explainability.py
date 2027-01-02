"""Run Phase 22 explainability audit: coefficients, permutation importance, correlations & stability."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.match_intelligence.match_probability import IN_MATCH_FEATURES, _prepare_training_frame
from src.prediction.phase22.explainer import explain_damped_elo, explain_in_match_state, load_in_match_pipeline, sensitivity_check


def _permutation_importance(
    pipe: Any,
    X: np.ndarray,
    y: np.ndarray,
    n_repeats: int = 5,
    seed: int = 42,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    base_p = np.clip(pipe.predict_proba(X)[:, 1], 1e-6, 1 - 1e-6)
    base_ll = float(log_loss(y, base_p))

    out = []
    for idx, fname in enumerate(IN_MATCH_FEATURES):
        deltas = []
        for _ in range(n_repeats):
            Xp = X.copy()
            rng.shuffle(Xp[:, idx])
            pp = np.clip(pipe.predict_proba(Xp)[:, 1], 1e-6, 1 - 1e-6)
            deltas.append(float(log_loss(y, pp)) - base_ll)
        out.append(
            {
                "feature": fname,
                "mean_log_loss_increase": round(float(np.mean(deltas)), 5),
                "std_log_loss_increase": round(float(np.std(deltas)), 5),
                "coefficient": round(float(pipe.named_steps["clf"].coef_[0][idx]), 5),
            }
        )
    out.sort(key=lambda r: -r["mean_log_loss_increase"])
    return out


def main() -> None:
    pipe = load_in_match_pipeline()
    if pipe is None:
        raise RuntimeError("Phase 10 model missing.")

    m_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "matches.parquet")
    d_df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "deliveries.parquet")
    frame = _prepare_training_frame(m_df, d_df)

    val_df = frame[(frame["season_year"] >= 2022) & (frame["season_year"] <= 2025)]
    X_val = val_df[IN_MATCH_FEATURES].to_numpy(dtype=float)
    y_val = val_df["y"].to_numpy(dtype=int)

    # 1. Held-out permutation importance (2022-2025)
    perm_val = _permutation_importance(pipe, X_val, y_val, n_repeats=5, seed=42)

    # 2. Period stability across 2022-2023 vs 2024-2025 vs locked 2026
    stability = {}
    for label, mask in [
        ("2022_2023", frame["season_year"].isin([2022, 2023])),
        ("2024_2025", frame["season_year"].isin([2024, 2025])),
        ("2026_holdout", frame["season_year"] == 2026),
    ]:
        sub = frame[mask]
        stability[label] = _permutation_importance(
            pipe, sub[IN_MATCH_FEATURES].to_numpy(dtype=float), sub["y"].to_numpy(dtype=int), n_repeats=3, seed=42
        )[:5]

    # 3. High-correlation pairs (|r| >= 0.70) on 2022-2025 validation states
    corr = val_df[IN_MATCH_FEATURES].corr().fillna(0.0)
    high_corr = []
    for i, c1 in enumerate(IN_MATCH_FEATURES):
        for c2 in IN_MATCH_FEATURES[i + 1 :]:
            val = float(corr.loc[c1, c2])
            if abs(val) >= 0.70:
                high_corr.append({"feature_a": c1, "feature_b": c2, "pearson_r": round(val, 4)})
    high_corr.sort(key=lambda r: -abs(r["pearson_r"]))

    # 4. Exact reconstruction example & sensitivity check
    sample_live = explain_in_match_state(2, 120, 6, 36, target=180, pipe=pipe)
    sample_elo = explain_damped_elo(elo_diff_pre=65.0)
    sens = sensitivity_check(2, 120, 6, 36, target=180)

    out_dir = REPO_ROOT / "reports" / "phase22"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "phase": 22,
        "seed": 42,
        "models_audited": [
            {
                "name": "phase18_damped_elo",
                "features": ["elo_diff_pre"],
                "explanation_method": "Exact 1-feature logistic curve (no artificial SHAP)",
            },
            {
                "name": "phase10_in_match_logistic_regression",
                "features": IN_MATCH_FEATURES,
                "explanation_method": "Exact additive log-odds + held-out permutation importance",
            },
        ],
        "global_permutation_importance_2022_2025": perm_val,
        "attribution_stability": stability,
        "high_correlation_pairs": high_corr,
        "sample_damped_elo_explanation": sample_elo,
        "sample_in_match_explanation": sample_live,
        "sample_sensitivity": sens,
    }
    (out_dir / "phase22_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Phase 22 Explainability Audit Complete:")
    print(f"  Top 3 permutation features: {[(r['feature'], r['mean_log_loss_increase']) for r in perm_val[:3]]}")
    print(f"  Additive reconstruction abs error: {sample_live['reconstruction_abs_error']}")
    print(f"  High-correlation pairs (|r|>=0.70): {len(high_corr)}")


if __name__ == "__main__":
    main()
