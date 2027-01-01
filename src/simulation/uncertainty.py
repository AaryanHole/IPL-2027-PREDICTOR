"""
Uncertainty and sensitivity scenario suite for Phase 4 simulations.

Explicitly separates:
  - Monte Carlo sampling uncertainty (Wilson 95% CI width)
  - Real-world model & parameter uncertainty (spread across scenarios)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .match_probability import EloMatchProbabilityEngine
from .monte_carlo import run_monte_carlo_tournament
from .nrr_calculator import NRRProxyDistribution
from .tournament_config import TournamentConfig


def regress_elos(raw_elos: dict[str, float], alpha: float, mean_elo: float = 1500.0) -> dict[str, float]:
    """Apply inter-season Elo regression toward mean: R' = R + alpha * (mean - R)."""
    return {t: r + alpha * (mean_elo - r) for t, r in raw_elos.items()}


def run_all_scenarios(
    config: TournamentConfig,
    post_2026_elos: dict[str, float],
    phase3_elo_dir: Path,
    nrr_dist: NRRProxyDistribution,
    n_simulations_primary: int = 50_000,
    n_simulations_sensitivity: int = 20_000,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute Scenarios A–F cleanly and return structured comparison."""
    reg_25 = regress_elos(post_2026_elos, alpha=0.25)
    reg_00 = dict(post_2026_elos)
    neutral = {t: 1500.0 for t in config.teams}

    scenarios_spec = [
        {
            "id": "A_elo_baseline",
            "label": "A. Historical Elo Baseline (alpha=0.25)",
            "description": "Selected Phase 3 uncalibrated elo_baseline model with 25% inter-season regression toward 1500.",
            "elos": reg_25,
            "engine": EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0),
            "rating_noise_std": 0.0,
            "n_sim": n_simulations_primary,
            "seed": seed,
        },
        {
            "id": "B_rating_uncertainty",
            "label": "B. Rating Uncertainty (sigma=50 Elo)",
            "description": "Adds per-simulation Gaussian rating uncertainty (sigma=50 Elo) reflecting squad/auction turnover.",
            "elos": reg_25,
            "engine": EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0),
            "rating_noise_std": 50.0,
            "n_sim": n_simulations_sensitivity,
            "seed": seed + 1,
        },
        {
            "id": "C_higher_variance",
            "label": "C. Higher Match Variance (logit_scale=0.60)",
            "description": "Shrinks match win log-odds to 60%, reflecting elevated T20 match randomness.",
            "elos": reg_25,
            "engine": EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=0.60),
            "rating_noise_std": 0.0,
            "n_sim": n_simulations_sensitivity,
            "seed": seed + 2,
        },
        {
            "id": "D_neutral_equal",
            "label": "D. Neutral Equal-Strength (all=1500)",
            "description": "Theoretical null benchmark where every team starts equal (expected ~10.0% champion each).",
            "elos": neutral,
            "engine": EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0),
            "rating_noise_std": 0.0,
            "n_sim": n_simulations_sensitivity,
            "seed": seed + 3,
        },
        {
            "id": "E_no_regression",
            "label": "E. Full Carry-Over Elo (alpha=0.00)",
            "description": "No inter-season regression; carries full post-2026 Elo directly into 2027.",
            "elos": reg_00,
            "engine": EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0),
            "rating_noise_std": 0.0,
            "n_sim": n_simulations_sensitivity,
            "seed": seed + 4,
        },
        {
            "id": "F_standard_logistic_elo",
            "label": "F. Standard Logistic Elo (scale=400, alpha=0.25)",
            "description": "Classic textbook Elo logistic formula 1/(1+10^((R2-R1)/400)) for parameter sensitivity comparison.",
            "elos": reg_25,
            "engine": EloMatchProbabilityEngine(mode="standard_logistic_elo", elo_scale=400.0),
            "rating_noise_std": 0.0,
            "n_sim": n_simulations_sensitivity,
            "seed": seed + 5,
        },
    ]

    results: dict[str, Any] = {}
    for spec in scenarios_spec:
        sim_out = run_monte_carlo_tournament(
            config=config,
            base_elos=spec["elos"],
            prob_engine=spec["engine"],
            nrr_dist=nrr_dist,
            n_simulations=spec["n_sim"],
            seed=spec["seed"],
            rating_noise_std=spec["rating_noise_std"],
        )
        results[spec["id"]] = {
            "label": spec["label"],
            "description": spec["description"],
            "monotonicity": spec["engine"].check_monotonicity(),
            **sim_out,
        }

    # Summarize cross-scenario range (model/parameter uncertainty) per team.
    scenario_summary: list[dict[str, Any]] = []
    for team in config.teams:
        probs_by_s = {}
        for sid, sdata in results.items():
            trow = next(r for r in sdata["team_results"] if r["team"] == team)
            probs_by_s[sid] = trow["champ_prob"]
        vals = list(probs_by_s.values())
        scenario_summary.append(
            {
                "team": team,
                "baseline_prob": probs_by_s["A_elo_baseline"],
                "min_across_scenarios": round(min(vals), 5),
                "max_across_scenarios": round(max(vals), 5),
                "spread_across_scenarios": round(max(vals) - min(vals), 5),
                "probs_by_scenario": probs_by_s,
            }
        )
    scenario_summary.sort(key=lambda r: r["baseline_prob"], reverse=True)

    return {
        "scenarios": results,
        "cross_scenario_summary": scenario_summary,
    }
