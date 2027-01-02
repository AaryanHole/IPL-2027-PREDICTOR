"""Run Phase 21 concept drift detection, PSI monitoring & safe adaptive Elo benchmark."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.prediction.phase20.canonical_dataset import load_canonical_decisive_matches
from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, HOLDOUT_SEASON, OOF_SEASONS, clip_probs, compute_metrics
from src.prediction.phase20.paired_comparison import paired_bootstrap_diff
from src.prediction.phase20.rolling_origin import build_day_batches, run_damped_elo_logreg, run_raw_elo_series
from src.prediction.phase21.adaptation_controller import AdaptationController
from src.prediction.phase21.adaptive_elo import run_adaptive_elo
from src.prediction.phase21.drift_detection import compute_psi, detect_page_hinkley_drift


def main() -> None:
    df = load_canonical_decisive_matches()
    batches = build_day_batches(df)

    # 1. Reference (2018-2021) vs Recent (2022-2025) vs Locked Holdout (2026) PSI feature drift
    ref = df[(df["season_year"] >= 2018) & (df["season_year"] <= 2021)]
    rec = df[df["season_year"].isin(OOF_SEASONS)]
    ho = df[df["season_year"] == HOLDOUT_SEASON]

    psi_features: dict[str, Any] = {}
    for col in ("elo_diff_pre", "diff_win_rate_last5", "diff_runs_per_inn_last5", "diff_bowl_econ_last5", "venue_avg_inn1_score"):
        if col in df.columns:
            p_rec = compute_psi(ref[col].to_numpy(dtype=float), rec[col].to_numpy(dtype=float))
            p_ho = compute_psi(rec[col].to_numpy(dtype=float), ho[col].to_numpy(dtype=float))
            severity = "major" if max(p_rec, p_ho) >= 0.20 else "moderate" if max(p_rec, p_ho) >= 0.10 else "stable"
            psi_features[col] = {
                "psi_2018_21_vs_2022_25": p_rec,
                "psi_2022_25_vs_2026": p_ho,
                "severity": severity,
            }

    # 2. Competing Elo strategies on identical match IDs
    damped_df, _ = run_damped_elo_logreg(df, c_val=0.5)
    fixed_k20_df = run_raw_elo_series(batches, k_factor=20.0, season_regression=0.25)
    fixed_k10_df = run_raw_elo_series(batches, k_factor=10.0, season_regression=0.75)
    adaptive_df = run_adaptive_elo(batches, base_k=12.0, min_k=8.0, max_k=20.0, season_regression=0.50)

    def _slice_oof(pdf):
        return pdf[pdf["season_year"].isin(OOF_SEASONS)].sort_values("match_id")

    def _slice_ho(pdf):
        return pdf[pdf["season_year"] == HOLDOUT_SEASON].sort_values("match_id")

    d_oof, d_ho = _slice_oof(damped_df), _slice_ho(damped_df)
    a_oof, a_ho = _slice_oof(adaptive_df), _slice_ho(adaptive_df)
    k20_oof, k20_ho = _slice_oof(fixed_k20_df), _slice_ho(fixed_k20_df)
    k10_oof, k10_ho = _slice_oof(fixed_k10_df), _slice_ho(fixed_k10_df)

    y_oof = d_oof["y1"].to_numpy(dtype=int)
    p_damped_oof = clip_probs(d_oof["p1"].to_numpy(dtype=float))
    p_adapt_oof = clip_probs(a_oof["p1"].to_numpy(dtype=float))
    ll_stream = -(y_oof * np.log(p_damped_oof) + (1 - y_oof) * np.log(1 - p_damped_oof))

    # 3. Page-Hinkley error drift check on chronological OOF 2022-2025 stream
    ph_res = detect_page_hinkley_drift(ll_stream, delta=0.005, threshold=1.5, min_samples=40)

    # 4. Paired bootstrap comparison & safe adaptation controller
    paired_adapt_vs_damped = paired_bootstrap_diff(y_oof, p_damped_oof, p_adapt_oof, n_boot=2000, seed=DEFAULT_SEED)
    controller = AdaptationController(baseline_model="phase18_damped_elo", min_sample_size=100, min_ll_improvement=0.003)
    decision = controller.evaluate_candidate(
        candidate_name="adaptive_k_elo",
        sample_size=len(y_oof),
        baseline_ll=compute_metrics(y_oof, p_damped_oof)["log_loss"],
        candidate_ll=compute_metrics(y_oof, p_adapt_oof)["log_loss"],
        significant_95=paired_adapt_vs_damped["statistically_significant_95"],
    )

    # 5. Season-wise stability timeline (2022-2026)
    timeline = []
    for yr in OOF_SEASONS + [HOLDOUT_SEASON]:
        d_s = damped_df[damped_df["season_year"] == yr]
        a_s = adaptive_df[adaptive_df["season_year"] == yr]
        k20_s = fixed_k20_df[fixed_k20_df["season_year"] == yr]
        timeline.append(
            {
                "season": yr,
                "n_matches": int(len(d_s)),
                "damped_p20_ll": compute_metrics(d_s["y1"].to_numpy(), d_s["p1"].to_numpy())["log_loss"],
                "adaptive_k_ll": compute_metrics(a_s["y1"].to_numpy(), a_s["p1"].to_numpy())["log_loss"],
                "fixed_k20_ll": compute_metrics(k20_s["y1"].to_numpy(), k20_s["p1"].to_numpy())["log_loss"],
                "is_locked_holdout": yr == HOLDOUT_SEASON,
            }
        )

    out_dir = REPO_ROOT / "reports" / "phase21"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "phase": 21,
        "model_health": "healthy_stable" if not ph_res["drift_detected"] else "drift_alert_review",
        "feature_drift_psi": psi_features,
        "page_hinkley_error_drift": ph_res,
        "comparison": {
            "phase20_damped_elo": {
                "oof_2022_2025": compute_metrics(y_oof, p_damped_oof),
                "holdout_2026": compute_metrics(d_ho["y1"].to_numpy(), d_ho["p1"].to_numpy()),
            },
            "adaptive_k_elo": {
                "oof_2022_2025": compute_metrics(y_oof, p_adapt_oof),
                "holdout_2026": compute_metrics(a_ho["y1"].to_numpy(), a_ho["p1"].to_numpy()),
            },
            "fixed_k20_raw_elo": {
                "oof_2022_2025": compute_metrics(k20_oof["y1"].to_numpy(), k20_oof["p1"].to_numpy()),
                "holdout_2026": compute_metrics(k20_ho["y1"].to_numpy(), k20_ho["p1"].to_numpy()),
            },
            "fixed_k10_r75_raw_elo": {
                "oof_2022_2025": compute_metrics(k10_oof["y1"].to_numpy(), k10_oof["p1"].to_numpy()),
                "holdout_2026": compute_metrics(k10_ho["y1"].to_numpy(), k10_ho["p1"].to_numpy()),
            },
        },
        "paired_adaptive_vs_damped_oof": paired_adapt_vs_damped,
        "adaptation_decision": decision,
        "season_stability_timeline": timeline,
        "active_model_after_governance": controller.active_model,
    }
    (out_dir / "phase21_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Phase 21 Drift & Safe Adaptation Benchmark Complete:")
    print(f"  Model health: {report['model_health']} (PH alerts={ph_res['alert_count']}, max_stat={ph_res['max_ph_stat']})")
    print(f"  Damped P20 OOF LL:  {report['comparison']['phase20_damped_elo']['oof_2022_2025']['log_loss']}")
    print(f"  Adaptive-K OOF LL:  {report['comparison']['adaptive_k_elo']['oof_2022_2025']['log_loss']}")
    print(f"  Fixed K20 OOF LL:   {report['comparison']['fixed_k20_raw_elo']['oof_2022_2025']['log_loss']}")
    print(f"  Governance action:  {decision['action']} -> active={controller.active_model} ({decision['reason']})")


if __name__ == "__main__":
    main()
