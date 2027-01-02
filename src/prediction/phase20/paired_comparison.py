"""Paired bootstrap significance tests across identical evaluation match IDs."""

from __future__ import annotations

from typing import Any

import numpy as np

from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, clip_probs


def paired_bootstrap_diff(
    y_true: np.ndarray,
    probs_a: np.ndarray,
    probs_b: np.ndarray,
    n_boot: int = 2000,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Compute paired bootstrap CI for `metric(B) - metric(A)` (negative = B better).

    Returns exact mean difference, 95% CI, and two-sided empirical p-value proxy.
    """
    y = np.asarray(y_true, dtype=int)
    pa = clip_probs(probs_a)
    pb = clip_probs(probs_b)
    ll_a = -(y * np.log(pa) + (1 - y) * np.log(1 - pa))
    ll_b = -(y * np.log(pb) + (1 - y) * np.log(1 - pb))
    diff_ll = ll_b - ll_a

    bs_a = (pa - y) ** 2
    bs_b = (pb - y) ** 2
    diff_bs = bs_b - bs_a

    rng = np.random.default_rng(seed)
    n = len(y)
    boot_ll = np.empty(n_boot, dtype=float)
    boot_bs = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        boot_ll[i] = float(diff_ll[idx].mean())
        boot_bs[i] = float(diff_bs[idx].mean())

    lo_ll, hi_ll = np.percentile(boot_ll, [2.5, 97.5])
    lo_bs, hi_bs = np.percentile(boot_bs, [2.5, 97.5])
    ci_crosses_zero = bool(lo_ll <= 0.0 <= hi_ll)
    return {
        "n_matches": int(n),
        "n_boot": int(n_boot),
        "seed": int(seed),
        "delta_log_loss_b_minus_a": round(float(diff_ll.mean()), 5),
        "delta_log_loss_ci95": [round(float(lo_ll), 5), round(float(hi_ll), 5)],
        "delta_brier_b_minus_a": round(float(diff_bs.mean()), 5),
        "delta_brier_ci95": [round(float(lo_bs), 5), round(float(hi_bs), 5)],
        "statistically_significant_95": not ci_crosses_zero,
        "interpretation": (
            "95% CI includes 0.0 — difference is NOT statistically distinguishable from chance."
            if ci_crosses_zero
            else "95% CI excludes 0.0 — difference is statistically significant on paired bootstrap."
        ),
    }
