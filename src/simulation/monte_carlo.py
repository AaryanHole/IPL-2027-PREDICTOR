"""
Vectorized, reproducible Monte Carlo IPL tournament simulation engine.

Supports 10,000, 50,000, 100,000+ simulations with deterministic seeding,
approximate empirical NRR tiebreaking, Wilson 95% Monte Carlo sampling CIs,
full position distributions, and convergence tracking.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .match_probability import EloMatchProbabilityEngine
from .nrr_calculator import NRRProxyDistribution
from .tournament_config import TournamentConfig

DEFAULT_CONVERGENCE_CHECKPOINTS: tuple[int, ...] = (
    100,
    500,
    1_000,
    2_500,
    5_000,
    10_000,
    25_000,
    50_000,
    100_000,
)


def wilson_ci(successes: int, n_trials: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """
    95% Wilson score interval for **Monte Carlo sampling uncertainty** ONLY.
    Does NOT represent real-world model or squad uncertainty.
    """
    if n_trials <= 0:
        return 0.0, 0.0
    p = successes / n_trials
    z2 = z * z
    denom = 1.0 + z2 / n_trials
    center = (p + z2 / (2.0 * n_trials)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n_trials)) / n_trials)
    return max(0.0, center - half), min(1.0, center + half)


def run_monte_carlo_tournament(
    config: TournamentConfig,
    base_elos: dict[str, float],
    prob_engine: EloMatchProbabilityEngine,
    nrr_dist: NRRProxyDistribution,
    n_simulations: int = 50_000,
    seed: int = 42,
    rating_noise_std: float = 0.0,
    convergence_checkpoints: tuple[int, ...] = DEFAULT_CONVERGENCE_CHECKPOINTS,
) -> dict[str, Any]:
    """
    Execute vectorized Monte Carlo simulations of the full league + IPL playoffs.
    """
    config.validate()
    if n_simulations < 100:
        raise ValueError("n_simulations must be >= 100")

    teams = list(config.teams)
    n_teams = len(teams)
    team_to_idx = {t: i for i, t in enumerate(teams)}
    n_fixtures = len(config.fixtures)

    t1_idx = np.array([team_to_idx[fx.team1] for fx in config.fixtures], dtype=np.int32)
    t2_idx = np.array([team_to_idx[fx.team2] for fx in config.fixtures], dtype=np.int32)
    base_elo_arr = np.array([float(base_elos[t]) for t in teams], dtype=float)

    rng = np.random.default_rng(seed)

    # Accumulators
    champ_counts = np.zeros(n_teams, dtype=np.int64)
    final_counts = np.zeros(n_teams, dtype=np.int64)
    playoff_counts = np.zeros(n_teams, dtype=np.int64)
    q1_counts = np.zeros(n_teams, dtype=np.int64)
    elim_counts = np.zeros(n_teams, dtype=np.int64)
    q2_counts = np.zeros(n_teams, dtype=np.int64)
    points_sum = np.zeros(n_teams, dtype=float)
    pos_sum = np.zeros(n_teams, dtype=float)
    pos_matrix = np.zeros((n_teams, n_teams), dtype=np.int64)  # [team, rank 0..n-1]

    checkpoints = sorted({cp for cp in convergence_checkpoints if cp <= n_simulations} | {n_simulations})
    convergence_trace: list[dict[str, Any]] = []

    # Process in chunks of 10,000 for memory efficiency and exact checkpointing.
    chunk_size = 10_000
    done = 0
    cp_ptr = 0

    def _run_chunk(m: int) -> None:
        # Per-simulation team Elo matrix (m, n_teams)
        if rating_noise_std > 0.0:
            sim_elos = base_elo_arr[None, :] + rng.normal(0.0, rating_noise_std, size=(m, n_teams))
        else:
            sim_elos = np.broadcast_to(base_elo_arr[None, :], (m, n_teams))

        # League-stage win probabilities (m, n_fixtures)
        diffs = sim_elos[:, t1_idx] - sim_elos[:, t2_idx]
        probs = prob_engine.predict_proba_from_diff(diffs)

        u_win = rng.random(size=(m, n_fixtures))
        u_nr = rng.random(size=(m, n_fixtures))
        is_nr = u_nr < config.no_result_prob
        t1_wins = (~is_nr) & (u_win < probs)
        t2_wins = (~is_nr) & (~t1_wins)

        # Approximate NRR deltas (strictly labelled proxy for tiebreaking)
        rpo_delta = nrr_dist.sample_winner_rpo_diff(rng, size=(m, n_fixtures))

        pts = np.zeros((m, n_teams), dtype=np.int32)
        nrr_acc = np.zeros((m, n_teams), dtype=float)
        nrr_cnt = np.zeros((m, n_teams), dtype=np.int32)

        for k in range(n_fixtures):
            a = int(t1_idx[k])
            b = int(t2_idx[k])
            w1 = t1_wins[:, k]
            w2 = t2_wins[:, k]
            nr = is_nr[:, k]
            rd = rpo_delta[:, k]

            pts[:, a] += w1 * config.points_win + nr * config.points_no_result
            pts[:, b] += w2 * config.points_win + nr * config.points_no_result

            dec = ~nr
            signed_rd = np.where(w1, rd, np.where(w2, -rd, 0.0))
            nrr_acc[:, a] += signed_rd
            nrr_acc[:, b] -= signed_rd
            nrr_cnt[:, a] += dec
            nrr_cnt[:, b] += dec

        nrr_proxy = np.where(nrr_cnt > 0, nrr_acc / np.maximum(nrr_cnt, 1), 0.0)
        # Tiny deterministic random jitter breaks exact floating ties fairly.
        jitter = rng.uniform(-1e-9, 1e-9, size=(m, n_teams))
        composite_score = pts.astype(float) + 0.001 * np.clip(nrr_proxy, -10.0, 10.0) + jitter

        # Ranking descending: order[:, 0] is Rank 1, order[:, 3] is Rank 4.
        order = np.argsort(-composite_score, axis=1)
        row_arange = np.arange(m)

        points_sum[:] += pts.sum(axis=0)
        for rank_i in range(n_teams):
            ranked_teams = order[:, rank_i]
            pos_sum[:] += np.bincount(ranked_teams, minlength=n_teams) * (rank_i + 1)
            pos_matrix[:, rank_i] += np.bincount(ranked_teams, minlength=n_teams)

        r1 = order[:, 0]
        r2 = order[:, 1]
        r3 = order[:, 2]
        r4 = order[:, 3]

        playoff_counts[:] += (
            np.bincount(r1, minlength=n_teams)
            + np.bincount(r2, minlength=n_teams)
            + np.bincount(r3, minlength=n_teams)
            + np.bincount(r4, minlength=n_teams)
        )
        q1_counts[:] += np.bincount(r1, minlength=n_teams) + np.bincount(r2, minlength=n_teams)
        elim_counts[:] += np.bincount(r3, minlength=n_teams) + np.bincount(r4, minlength=n_teams)

        # Qualifier 1: r1 vs r2
        p_q1 = prob_engine.predict_proba_from_diff(sim_elos[row_arange, r1] - sim_elos[row_arange, r2])
        q1_r1_wins = rng.random(m) < p_q1
        q1_w = np.where(q1_r1_wins, r1, r2)
        q1_l = np.where(q1_r1_wins, r2, r1)

        # Eliminator: r3 vs r4
        p_el = prob_engine.predict_proba_from_diff(sim_elos[row_arange, r3] - sim_elos[row_arange, r4])
        el_w = np.where(rng.random(m) < p_el, r3, r4)

        # Qualifier 2: q1_l vs el_w
        q2_counts[:] += np.bincount(q1_l, minlength=n_teams) + np.bincount(el_w, minlength=n_teams)
        p_q2 = prob_engine.predict_proba_from_diff(sim_elos[row_arange, q1_l] - sim_elos[row_arange, el_w])
        q2_w = np.where(rng.random(m) < p_q2, q1_l, el_w)

        # Final: q1_w vs q2_w
        final_counts[:] += np.bincount(q1_w, minlength=n_teams) + np.bincount(q2_w, minlength=n_teams)
        p_fin = prob_engine.predict_proba_from_diff(sim_elos[row_arange, q1_w] - sim_elos[row_arange, q2_w])
        champ = np.where(rng.random(m) < p_fin, q1_w, q2_w)
        champ_counts[:] += np.bincount(champ, minlength=n_teams)

    while done < n_simulations:
        next_cp = checkpoints[cp_ptr]
        step = min(chunk_size, next_cp - done)
        _run_chunk(step)
        done += step
        if done == next_cp:
            convergence_trace.append(
                {
                    "n_simulations": int(done),
                    "champ_probs": {teams[i]: round(float(champ_counts[i] / done), 5) for i in range(n_teams)},
                }
            )
            cp_ptr += 1

    # Assemble per-team results sorted by championship probability desc.
    team_results: list[dict[str, Any]] = []
    for i, t in enumerate(teams):
        ci_lo, ci_hi = wilson_ci(int(champ_counts[i]), n_simulations)
        team_results.append(
            {
                "team": t,
                "elo_input": round(float(base_elo_arr[i]), 2),
                "champ_prob": round(float(champ_counts[i] / n_simulations), 5),
                "champ_ci95_low": round(ci_lo, 5),
                "champ_ci95_high": round(ci_hi, 5),
                "final_prob": round(float(final_counts[i] / n_simulations), 5),
                "playoff_prob": round(float(playoff_counts[i] / n_simulations), 5),
                "q1_prob": round(float(q1_counts[i] / n_simulations), 5),
                "elim_prob": round(float(elim_counts[i] / n_simulations), 5),
                "q2_prob": round(float(q2_counts[i] / n_simulations), 5),
                "avg_points": round(float(points_sum[i] / n_simulations), 3),
                "avg_position": round(float(pos_sum[i] / n_simulations), 3),
                "position_distribution": [
                    round(float(pos_matrix[i, rk] / n_simulations), 5) for rk in range(n_teams)
                ],
            }
        )
    team_results.sort(key=lambda r: r["champ_prob"], reverse=True)

    return {
        "n_simulations": int(n_simulations),
        "seed": int(seed),
        "rating_noise_std": float(rating_noise_std),
        "champ_prob_sum": round(float(champ_counts.sum() / n_simulations), 6),
        "playoff_prob_sum": round(float(playoff_counts.sum() / n_simulations), 6),
        "final_prob_sum": round(float(final_counts.sum() / n_simulations), 6),
        "team_results": team_results,
        "convergence_trace": convergence_trace,
    }
