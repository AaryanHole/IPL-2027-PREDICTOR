"""Reproducible Monte Carlo tactical what-if simulator."""

from __future__ import annotations

from typing import Any

import numpy as np

from src.match_intelligence.match_probability import DynamicWinProbabilityEngine


def _mc_strategy(
    rng: np.random.Generator,
    engine: DynamicWinProbabilityEngine,
    innings_number: int,
    runs: int,
    wickets_remaining: int,
    balls_remaining: int,
    target: int | None,
    mean_runs_2ov: float,
    std_runs_2ov: float,
    wicket_prob_2ov: float,
    n_sim: int,
) -> dict[str, Any]:
    sim_runs = np.maximum(0, np.round(rng.normal(mean_runs_2ov, std_runs_2ov, size=n_sim))).astype(int)
    sim_wkts = (rng.random(size=n_sim) < wicket_prob_2ov).astype(int)
    next_balls = max(0, balls_remaining - 12)

    probs = np.empty(n_sim, dtype=float)
    # Sample unique (r, w) cells to stay fast & exact even for 10,000+ simulations
    cache: dict[tuple[int, int], float] = {}
    for i in range(n_sim):
        key = (int(sim_runs[i]), int(sim_wkts[i]))
        if key not in cache:
            cache[key] = engine.predict_batting_team_prob(
                innings_number=innings_number,
                runs=runs + key[0],
                wickets_remaining=max(0, wickets_remaining - key[1]),
                balls_remaining=next_balls,
                target=target if innings_number >= 2 else None,
            )
        probs[i] = cache[key]

    mean_p = float(probs.mean())
    std_p = float(probs.std(ddof=1)) if n_sim > 1 else 0.0
    se_p = std_p / np.sqrt(max(1, n_sim))
    return {
        "n_sim": n_sim,
        "mean_win_prob": round(mean_p, 4),
        "std_outcome_prob": round(std_p, 4),
        "sampling_se": round(float(se_p), 5),
        "sampling_ci_95": [round(max(0.0, mean_p - 1.96 * se_p), 4), round(min(1.0, mean_p + 1.96 * se_p), 4)],
        "p10_win_prob": round(float(np.percentile(probs, 10)), 4),
        "p50_win_prob": round(float(np.percentile(probs, 50)), 4),
        "p90_win_prob": round(float(np.percentile(probs, 90)), 4),
        "mean_runs_next_2ov": round(float(sim_runs.mean()), 2),
        "wicket_rate_next_2ov": round(float(sim_wkts.mean()), 3),
    }


def compare_tactical_scenarios(
    innings_number: int = 2,
    runs: int = 110,
    wickets_remaining: int = 6,
    balls_remaining: int = 42,
    target: int | None = 175,
    baseline_mean_runs: float = 16.0,
    baseline_std_runs: float = 5.5,
    baseline_wicket_prob: float = 0.25,
    alt_mean_runs: float = 22.0,
    alt_std_runs: float = 8.0,
    alt_wicket_prob: float = 0.45,
    n_sim: int = 2000,
    seed: int = 42,
    engine: DynamicWinProbabilityEngine | None = None,
) -> dict[str, Any]:
    """Compare baseline vs alternative 2-over tactical approach via seeded Monte Carlo."""
    eng = engine or DynamicWinProbabilityEngine()
    rng_a = np.random.default_rng(seed)
    rng_b = np.random.default_rng(seed + 1000)

    base = _mc_strategy(
        rng_a, eng, innings_number, runs, wickets_remaining, balls_remaining, target,
        baseline_mean_runs, baseline_std_runs, baseline_wicket_prob, n_sim,
    )
    alt = _mc_strategy(
        rng_b, eng, innings_number, runs, wickets_remaining, balls_remaining, target,
        alt_mean_runs, alt_std_runs, alt_wicket_prob, n_sim,
    )
    diff = round(alt["mean_win_prob"] - base["mean_win_prob"], 4)
    return {
        "seed": seed,
        "n_sim": n_sim,
        "model_name": eng.model_name,
        "state": {
            "innings_number": innings_number,
            "runs": runs,
            "wickets_remaining": wickets_remaining,
            "balls_remaining": balls_remaining,
            "target": target,
        },
        "baseline_strategy": base,
        "alternative_strategy": alt,
        "expected_delta_win_prob": diff,
        "preferred": "alternative" if diff > 0 else "baseline",
        "uncertainty_note": (
            "sampling_ci_95 captures Monte Carlo sampling variance only; real-world model and execution "
            "uncertainty are substantially wider."
        ),
    }
