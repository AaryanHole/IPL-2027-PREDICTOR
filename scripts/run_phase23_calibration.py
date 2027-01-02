"""Run Phase 23 temporal calibration & reliability intelligence pipeline."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.prediction.phase20.canonical_dataset import load_canonical_decisive_matches  # noqa: E402
from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, OOF_SEASONS  # noqa: E402
from src.prediction.phase23 import (  # noqa: E402
    build_extended_damped_elo_oof,
    compute_calibration_drift,
    compute_rolling_calibration,
    compute_season_calibration,
    evaluate_calibration_governance,
    run_walk_forward_calibration_benchmark,
)


def _fmt_ci(ci: list[float]) -> str:
    return f"[{ci[0]:+.5f}, {ci[1]:+.5f}]"


def _write_reports(payload: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "phase23_validation.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    methods = payload["method_comparison"]
    gov = payload["governance"]
    seasons = payload["season_calibration"]
    drift = payload["calibration_drift"]
    bins_base = payload["reliability_bins_2022_2025"]["uncalibrated_baseline"]

    lines_summary = [
        "# Phase 23 — Adaptive Prediction Calibration & Reliability Summary",
        "",
        f"- **Generated:** `{payload['generated_at']}`",
        f"- **Seed:** `{payload['seed']}`",
        f"- **Protected baseline:** `phase18_damped_elo` (unchanged)",
        f"- **OOF validation window:** `2022–2025` (`n={payload['oof_n_matches']}` decisive matches)",
        f"- **Locked holdout:** `2026` (`n={payload['holdout_n_matches']}` decisive matches, never used for selection)",
        f"- **Extended calibration history:** `2015–2025` walk-forward OOF (`n={payload['extended_oof_total']}`)",
        "",
        "## Governance Decision",
        "",
        f"**Decision:** `{gov['decision']}`",
        "",
        gov["rationale"],
        "",
        "## Walk-Forward Method Comparison (`2022–2025` OOF)",
        "",
        "| Method | Log Loss | Brier | ECE (eq) | ECE (q) | Slope | Intercept | ΔLL vs Base | 95% Bootstrap CI | Sig. |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for m in methods:
        o = m["oof_2022_2025"]
        pb = m.get("paired_vs_baseline")
        if pb:
            d_str = f"{pb['delta_log_loss_b_minus_a']:+.5f}"
            ci_str = _fmt_ci(pb["delta_log_loss_ci95"])
            sig_str = "Yes" if pb["statistically_significant_95"] else "No"
        else:
            d_str, ci_str, sig_str = "—", "—", "baseline"
        lines_summary.append(
            f"| `{m['method']}` | {o['log_loss']:.5f} | {o['brier_score']:.5f} | "
            f"{o['ece']:.5f} | {o['ece_quantile']:.5f} | {o['calibration_slope']:.3f} | "
            f"{o['calibration_intercept']:+.3f} | {d_str} | {ci_str} | {sig_str} |"
        )
    lines_summary.extend(
        [
            "",
            "## Locked 2026 Holdout (Evaluation Only)",
            "",
            "| Method | Log Loss | Brier | ECE (eq) | Slope | Intercept | ΔLL vs Base | 95% CI |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for m in methods:
        h = m["locked_holdout_2026"]
        pbh = m.get("paired_vs_baseline_holdout_2026")
        if pbh:
            d_str = f"{pbh['delta_log_loss_b_minus_a']:+.5f}"
            ci_str = _fmt_ci(pbh["delta_log_loss_ci95"])
        else:
            d_str, ci_str = "—", "—"
        lines_summary.append(
            f"| `{m['method']}` | {h['log_loss']:.5f} | {h['brier_score']:.5f} | "
            f"{h['ece']:.5f} | {h['calibration_slope']:.3f} | {h['calibration_intercept']:+.3f} | "
            f"{d_str} | {ci_str} |"
        )
    (out_dir / "phase23_calibration_comparison.md").write_text(
        "\n".join(lines_summary) + "\n", encoding="utf-8"
    )

    lines_rel = [
        "# Phase 23 — Reliability Bins & Season-Wise Calibration",
        "",
        "## Uncalibrated `phase18_damped_elo` Quantile Reliability Bins (`2022–2025`, `n="
        + str(payload["oof_n_matches"])
        + "`)",
        "",
        "| Probability Bin | Count | Mean Pred | Observed Rate | Gap | Wilson 95% CI |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for b in bins_base:
        lines_rel.append(
            f"| `{b['bin']}` | {b['count']} | {b['mean_predicted']:.4f} | "
            f"{b['observed_rate']:.4f} | {b['signed_gap']:+.4f} | "
            f"[{b['ci95_low']:.3f}, {b['ci95_high']:.3f}] |"
        )
    lines_rel.extend(
        [
            "",
            "## Season-Wise Calibration (`uncalibrated_baseline`)",
            "",
            "| Season | Holdout? | Matches | Mean Pred | Obs Rate | Bias | Log Loss | Brier | ECE | Slope |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for s in seasons:
        lines_rel.append(
            f"| {s['season']} | {'Yes' if s['is_holdout'] else 'No'} | {s['n_matches']} | "
            f"{s['mean_predicted']:.4f} | {s['observed_rate']:.4f} | {s['bias']:+.4f} | "
            f"{s['log_loss']:.5f} | {s['brier_score']:.5f} | {s['ece']:.5f} | {s['calibration_slope']:.3f} |"
        )
    (out_dir / "phase23_reliability_and_seasons.md").write_text(
        "\n".join(lines_rel) + "\n", encoding="utf-8"
    )

    lines_gov = [
        "# Phase 23 — Calibration Drift & Governance Audit",
        "",
        "## Calibration Drift Detection (Page-Hinkley, `2022–2025` OOF)",
        "",
        f"- **Summary:** {drift['summary']}",
        f"- **Abs residual drift detected:** `{drift['abs_error_drift']['drift_detected']}` (max stat: `{drift['abs_error_drift']['max_ph_stat']}`, threshold: `{drift['abs_error_drift']['threshold']}`)",
        f"- **Brier score drift detected:** `{drift['brier_drift']['drift_detected']}` (max stat: `{drift['brier_drift']['max_ph_stat']}`, threshold: `{drift['brier_drift']['threshold']}`)",
        "",
        "## Governance Audit Log",
        "",
        "| Candidate | Decision | Δ Log Loss | ECE Delta | Sig. 95% | Reason |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ]
    for entry in gov["audit_log"]:
        lines_gov.append(
            f"| `{entry['candidate']}` | `{entry['decision']}` | {entry['delta_log_loss']:+.5f} | "
            f"{entry['ece_delta']:+.5f} | {'Yes' if entry['significant_95'] else 'No'} | {entry['reason']} |"
        )
    (out_dir / "phase23_drift_and_governance.md").write_text(
        "\n".join(lines_gov) + "\n", encoding="utf-8"
    )


def main() -> None:
    df = load_canonical_decisive_matches()
    ext_oof = build_extended_damped_elo_oof(df)
    bench = run_walk_forward_calibration_benchmark(ext_oof, n_boot=2000, seed=DEFAULT_SEED)

    base_oof_all = bench["prediction_frames"]["uncalibrated_baseline"]
    base_val_only = base_oof_all[base_oof_all["season_year"].isin(OOF_SEASONS)].reset_index(drop=True)

    season_cal = compute_season_calibration(base_oof_all)
    rolling_cal = compute_rolling_calibration(base_val_only, window=50, step=10)
    drift = compute_calibration_drift(base_val_only)

    candidates = [m for m in bench["method_summaries"] if m["method"] != "uncalibrated_baseline"]
    governance = evaluate_calibration_governance(
        bench["baseline_oof_metrics"],
        candidates,
        min_samples=150,
        max_ece_regression=0.005,
    )

    payload = {
        "phase": 23,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": DEFAULT_SEED,
        "baseline_model": "phase18_damped_elo",
        "extended_oof_total": int(len(ext_oof)),
        "oof_n_matches": int(bench["baseline_oof_metrics"]["n_matches"]),
        "holdout_n_matches": int(bench["baseline_holdout_metrics"]["n_matches"]),
        "calibration_train_counts": bench["calibration_train_counts"],
        "learned_temperatures": bench["learned_temperatures"],
        "method_comparison": bench["method_summaries"],
        "reliability_bins_2022_2025": bench["reliability_bins_2022_2025"],
        "season_calibration": season_cal,
        "rolling_calibration_2022_2025": rolling_cal,
        "calibration_drift": drift,
        "governance": governance,
        "limitations": [
            "Pre-match IPL T20 outcomes carry very high irreducible variance (uncertainty ~ 0.250).",
            "Post-hoc calibration cannot manufacture discriminative signal that is absent in Elo differentials.",
            "Locked 2026 holdout (n=72) is evaluation-only and carries wide sampling uncertainty.",
            "Calibration slopes on narrow probability ranges (|p - 0.5| ~ 0.02) are inherently noisy.",
        ],
    }
    _write_reports(payload, REPO_ROOT / "reports" / "phase23")
    print(
        f"Phase 23 complete | OOF n={payload['oof_n_matches']} | "
        f"Holdout n={payload['holdout_n_matches']} | Decision={governance['decision']}"
    )
    for m in payload["method_comparison"]:
        o = m["oof_2022_2025"]
        pb = m.get("paired_vs_baseline")
        d = f"{pb['delta_log_loss_b_minus_a']:+.5f} {pb['delta_log_loss_ci95']}" if pb else "baseline"
        print(f"  {m['method']:22s} LL={o['log_loss']:.5f} Brier={o['brier_score']:.5f} ECE={o['ece']:.5f} | {d}")


if __name__ == "__main__":
    main()
