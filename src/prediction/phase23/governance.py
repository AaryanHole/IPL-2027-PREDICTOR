"""Safe calibration governance and audit history recording."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def evaluate_calibration_governance(
    baseline_metrics: dict[str, Any],
    candidate_results: list[dict[str, Any]],
    min_samples: int = 150,
    max_ece_regression: float = 0.005,
) -> dict[str, Any]:
    """Approve a post-hoc calibrator ONLY with significant paired OOF improvement.

    Defaults conservatively to `retain_uncalibrated_baseline`.
    """
    n_samples = int(baseline_metrics.get("n_matches", 0))
    base_ece = float(baseline_metrics.get("ece", 0.0))
    base_ll = float(baseline_metrics.get("log_loss", 0.0))
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    audit_log: list[dict[str, Any]] = []
    approved: list[dict[str, Any]] = []

    for cand in candidate_results:
        name = str(cand["method"])
        test = cand.get("paired_vs_baseline", {})
        delta_ll = float(test.get("delta_log_loss_b_minus_a", 0.0))
        sig = bool(test.get("statistically_significant_95", False))
        ece = float(cand["oof_2022_2025"]["ece"])
        ece_diff = round(ece - base_ece, 5)

        if n_samples < min_samples:
            decision = "rejected"
            reason = f"Insufficient sample size ({n_samples} < {min_samples})."
        elif not (sig and delta_ll < 0.0):
            decision = "rejected"
            reason = (
                f"Paired 95% CI does not show statistically significant Log Loss gain "
                f"(delta={delta_ll:+.5f}, CI={test.get('delta_log_loss_ci95')})."
            )
        elif ece_diff > max_ece_regression:
            decision = "rejected"
            reason = f"ECE regressed by {ece_diff:+.5f} (> +{max_ece_regression:.5f})."
        else:
            decision = "approved"
            reason = (
                f"Significant Log Loss improvement ({delta_ll:+.5f}) with acceptable "
                f"ECE delta ({ece_diff:+.5f})."
            )
            approved.append(cand)

        audit_log.append(
            {
                "timestamp": ts,
                "candidate": name,
                "decision": decision,
                "delta_log_loss": round(delta_ll, 5),
                "ece_delta": ece_diff,
                "significant_95": sig,
                "reason": reason,
            }
        )

    if approved:
        best = min(approved, key=lambda c: float(c["oof_2022_2025"]["log_loss"]))
        selected = str(best["method"])
        overall_decision = f"adopt_{selected}"
        rationale = f"Selected {selected} after passing sample, significance, and ECE checks."
    else:
        selected = "uncalibrated_baseline"
        overall_decision = "retain_phase18_damped_elo_uncalibrated"
        rationale = (
            "No post-hoc calibrator achieved a statistically significant 95% paired bootstrap "
            f"Log Loss improvement over phase18_damped_elo (OOF LL={base_ll:.5f}, ECE={base_ece:.5f}). "
            "Retaining the protected uncalibrated baseline prevents overfitting on small T20 samples."
        )

    return {
        "decision": overall_decision,
        "selected_method": selected,
        "baseline_protected": True,
        "min_samples_required": min_samples,
        "max_ece_regression_allowed": max_ece_regression,
        "rationale": rationale,
        "audit_log": audit_log,
    }
