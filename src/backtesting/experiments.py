"""
Phase 5 historical backtesting experiments:
  - Experiment 1: Pre-season championship prediction backtest (2010-2026, 17 seasons)
    Strictly uses information available BEFORE the first match of each target season.
  - Experiment 2: Walk-forward match prediction evaluation (2010-2026)
    Evaluates individual match predictions strictly pre-match with same-date isolation.
  - Baseline comparisons: Equal probability, Historical Elo rank, Historical win-rate rank,
    and Phase 4 Monte Carlo Elo engine on identical historical schedules.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.models.evaluation import evaluate_predictions
from src.simulation.match_probability import EloMatchProbabilityEngine
from src.simulation.monte_carlo import run_monte_carlo_tournament
from src.simulation.nrr_calculator import estimate_nrr_distribution_from_matches
from src.simulation.uncertainty import regress_elos

from .points_table_reconstructor import reconstruct_season_points_table
from .season_config import build_historical_season_config


def _get_pre_season_state(
    target_season: int,
    first_match_date: str,
    elo_history_df: pd.DataFrame,
    matches_df: pd.DataFrame,
    teams: tuple[str, ...],
    elo_regression: float = 0.25,
) -> tuple[dict[str, float], dict[str, float]]:
    """
    Compute pre-season Elo ratings and career win rates strictly from matches
    with date < first_match_date (zero target-season leakage!).
    """
    prior_elo = elo_history_df.loc[elo_history_df["date"] < first_match_date]
    latest_elo: dict[str, float] = {}
    for r in prior_elo.itertuples(index=False):
        latest_elo[str(r.team1_key)] = float(r.team1_elo_post)
        latest_elo[str(r.team2_key)] = float(r.team2_elo_post)

    raw_elos = {t: latest_elo.get(t, 1500.0) for t in teams}
    regressed = regress_elos(raw_elos, alpha=elo_regression, mean_elo=1500.0)

    # Prior career decisive win rate (strictly date < first_match_date).
    prior_m = matches_df.loc[
        (matches_df["date"] < first_match_date) & (matches_df["outcome_type"] == "normal")
    ].copy()
    from src.feature_engineering.constants import get_franchise_key

    prior_m["t1_key"] = [
        get_franchise_key(f, c) for f, c in zip(prior_m["team1_franchise_id"], prior_m["team1_current_franchise_id"])
    ]
    prior_m["t2_key"] = [
        get_franchise_key(f, c) for f, c in zip(prior_m["team2_franchise_id"], prior_m["team2_current_franchise_id"])
    ]
    prior_m["w_key"] = np.where(prior_m["winner_raw"] == prior_m["team1_raw"], prior_m["t1_key"], prior_m["t2_key"])

    wins: dict[str, int] = {t: 0 for t in teams}
    played: dict[str, int] = {t: 0 for t in teams}
    for r in prior_m.itertuples(index=False):
        for tk in (str(r.t1_key), str(r.t2_key)):
            if tk in played:
                played[tk] += 1
                if str(r.w_key) == tk:
                    wins[tk] += 1

    win_rates = {t: (wins[t] / played[t] if played[t] > 0 else 0.5) for t in teams}
    return regressed, win_rates


def _multiclass_brier(prob_map: dict[str, float], actual_champ: str) -> float:
    return float(sum((p - (1.0 if t == actual_champ else 0.0)) ** 2 for t, p in prob_map.items()))


def _rank_of_team(scores: dict[str, float], team: str) -> int:
    ordered = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    for i, (t, _) in enumerate(ordered, start=1):
        if t == team:
            return i
    return len(ordered)


def run_experiment_1_preseason_backtest(
    seasons: tuple[int, ...],
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    elo_history_df: pd.DataFrame,
    phase3_elo_dir: Path,
    n_simulations: int = 20_000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run pre-season championship prediction backtest across historical seasons."""
    prob_engine = EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0)
    season_records: list[dict[str, Any]] = []
    points_table_validations: list[dict[str, Any]] = []

    # Validate points-table reconstruction for ALL 19 seasons (2008-2026).
    for yr in sorted(int(s) for s in matches_df["season_year"].unique()):
        pt_val = reconstruct_season_points_table(yr, matches_df, deliveries_df)
        points_table_validations.append(
            {
                "season_year": yr,
                "reconstructed_top4": pt_val["reconstructed_top4"],
                "actual_playoff_teams": pt_val["actual_playoff_teams"],
                "top4_overlap_count": pt_val["top4_overlap_count"],
                "exact_top4_match": pt_val["exact_top4_match"],
                "dls_matches_flagged": pt_val["dls_matches_flagged"],
                "no_result_matches_excluded": pt_val["no_result_matches_excluded"],
            }
        )

    # Also build lookup of actual league positions from reconstructed points tables.
    actual_pos_by_season: dict[int, dict[str, int]] = {}
    for yr in seasons:
        pt = reconstruct_season_points_table(yr, matches_df, deliveries_df)
        actual_pos_by_season[yr] = {r["team"]: r["rank"] for r in pt["standings"]}

    # Track aggregate metrics across methods.
    method_stats: dict[str, dict[str, list[float]]] = {
        m: {"champ_prob": [], "champ_rank": [], "top1_hit": [], "top3_hit": [], "brier": [], "log_score": [], "po_overlap": []}
        for m in ("equal_baseline", "elo_rank_softmax", "win_rate_baseline", "phase4_monte_carlo")
    }

    for yr in seasons:
        cfg, truth = build_historical_season_config(yr, matches_df)
        # Estimate NRR proxy strictly from PRIOR matches (< first_match_date) — no target-season leakage!
        prior_matches = matches_df.loc[matches_df["date"] < truth.first_match_date]
        nrr_dist = estimate_nrr_distribution_from_matches(prior_matches)

        pre_elos, pre_win_rates = _get_pre_season_state(
            target_season=yr,
            first_match_date=truth.first_match_date,
            elo_history_df=elo_history_df,
            matches_df=matches_df,
            teams=cfg.teams,
            elo_regression=0.25,
        )

        sim = run_monte_carlo_tournament(
            config=cfg,
            base_elos=pre_elos,
            prob_engine=prob_engine,
            nrr_dist=nrr_dist,
            n_simulations=n_simulations,
            seed=seed + yr,
        )

        mc_probs = {r["team"]: r["champ_prob"] for r in sim["team_results"]}
        mc_po_probs = {r["team"]: r["playoff_prob"] for r in sim["team_results"]}
        mc_avg_pos = {r["team"]: r["avg_position"] for r in sim["team_results"]}
        mc_top4 = {r["team"] for r in sorted(sim["team_results"], key=lambda x: x["playoff_prob"], reverse=True)[:4]}

        # Simple baselines (identical teams & information cutoff)
        n_t = len(cfg.teams)
        equal_probs = {t: 1.0 / n_t for t in cfg.teams}
        # Elo proportional softmax (scaled modestly by 1/400)
        elo_exp = {t: math.exp((pre_elos[t] - 1500.0) / 120.0) for t in cfg.teams}
        elo_sum = sum(elo_exp.values())
        elo_soft_probs = {t: v / elo_sum for t, v in elo_exp.items()}
        # Win-rate proportional normalization
        wr_sum = sum(max(0.05, pre_win_rates[t]) for t in cfg.teams)
        wr_probs = {t: max(0.05, pre_win_rates[t]) / wr_sum for t in cfg.teams}

        actual_c = truth.actual_champion
        actual_po = set(truth.actual_playoff_teams)

        # Position MAE for Monte Carlo
        act_pos = actual_pos_by_season[yr]
        pos_mae = float(np.mean([abs(mc_avg_pos[t] - act_pos.get(t, 5.0)) for t in cfg.teams]))

        season_eval_methods = {
            "equal_baseline": (equal_probs, None),
            "elo_rank_softmax": (elo_soft_probs, {t for t, _ in sorted(pre_elos.items(), key=lambda x: x[1], reverse=True)[:4]}),
            "win_rate_baseline": (wr_probs, {t for t, _ in sorted(pre_win_rates.items(), key=lambda x: x[1], reverse=True)[:4]}),
            "phase4_monte_carlo": (mc_probs, mc_top4),
        }

        for mname, (pmap, pred_top4) in season_eval_methods.items():
            pc = max(pmap[actual_c], 1e-6)
            rk = _rank_of_team(pmap, actual_c) if mname != "equal_baseline" else (n_t + 1) / 2.0
            method_stats[mname]["champ_prob"].append(pc)
            method_stats[mname]["champ_rank"].append(rk)
            method_stats[mname]["top1_hit"].append(1.0 if (mname != "equal_baseline" and rk == 1) else 0.0)
            method_stats[mname]["top3_hit"].append(1.0 if (mname != "equal_baseline" and rk <= 3) else 0.0)
            method_stats[mname]["brier"].append(_multiclass_brier(pmap, actual_c))
            method_stats[mname]["log_score"].append(-math.log(pc))
            if pred_top4 is not None:
                method_stats[mname]["po_overlap"].append(len(pred_top4 & actual_po))
            else:
                method_stats[mname]["po_overlap"].append(4.0 * 4.0 / n_t)

        season_records.append(
            {
                "season_year": yr,
                "playoff_format": truth.playoff_format,
                "team_count": n_t,
                "league_matches": truth.league_match_count,
                "first_match_date": truth.first_match_date,
                "actual_champion": actual_c,
                "actual_runner_up": truth.actual_runner_up,
                "actual_playoff_teams": list(truth.actual_playoff_teams),
                "mc_champion_prob": round(mc_probs[actual_c], 5),
                "mc_champion_rank": _rank_of_team(mc_probs, actual_c),
                "mc_predicted_top_team": sim["team_results"][0]["team"],
                "mc_predicted_top_prob": sim["team_results"][0]["champ_prob"],
                "mc_playoff_top4_overlap": len(mc_top4 & actual_po),
                "mc_pos_mae": round(pos_mae, 3),
                "mc_brier": round(_multiclass_brier(mc_probs, actual_c), 5),
                "mc_log_score": round(-math.log(max(mc_probs[actual_c], 1e-6)), 5),
                "equal_prob": round(1.0 / n_t, 5),
                "equal_log_score": round(-math.log(1.0 / n_t), 5),
                "mc_champ_probs_all": {r["team"]: r["champ_prob"] for r in sim["team_results"]},
                "mc_playoff_probs_all": {k: round(v, 5) for k, v in mc_po_probs.items()},
            }
        )

    baseline_summary = {
        mname: {
            "mean_champ_prob": round(float(np.mean(st["champ_prob"])), 5),
            "mean_champ_rank": round(float(np.mean(st["champ_rank"])), 3),
            "top1_hit_rate": round(float(np.mean(st["top1_hit"])), 4),
            "top3_coverage": round(float(np.mean(st["top3_hit"])), 4),
            "mean_multiclass_brier": round(float(np.mean(st["brier"])), 5),
            "mean_log_score": round(float(np.mean(st["log_score"])), 5),
            "mean_playoff_overlap_out_of_4": round(float(np.mean(st["po_overlap"])), 3),
        }
        for mname, st in method_stats.items()
    }

    exact_po_seasons = sum(1 for p in points_table_validations if p["exact_top4_match"])
    total_po_overlap = sum(p["top4_overlap_count"] for p in points_table_validations)

    return {
        "seasons_evaluated": list(seasons),
        "n_simulations_per_season": n_simulations,
        "season_results": season_records,
        "baseline_comparison": baseline_summary,
        "points_table_reconstruction_all_19_seasons": {
            "exact_top4_seasons": exact_po_seasons,
            "total_seasons": len(points_table_validations),
            "total_playoff_team_matches": total_po_overlap,
            "total_possible_playoff_slots": 4 * len(points_table_validations),
            "per_season": points_table_validations,
        },
    }


def run_experiment_2_walk_forward_matches(
    seasons: tuple[int, ...],
    matches_df: pd.DataFrame,
    elo_history_df: pd.DataFrame,
    phase3_elo_dir: Path,
) -> dict[str, Any]:
    """
    Evaluate individual match predictions strictly pre-match (same-date isolated)
    across all decisive normal matches in 2010-2026 using Phase 3 `elo_baseline`.
    """
    engine = EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0)
    merged = matches_df.merge(
        elo_history_df[["match_id", "elo_diff_pre", "team1_elo_expected"]],
        on="match_id",
        how="inner",
    )
    normal = merged.loc[
        (merged["season_year"].isin(seasons)) & (merged["outcome_type"] == "normal")
    ].sort_values(["date", "match_id"]).reset_index(drop=True)

    y_all = (normal["winner_raw"] == normal["team1_raw"]).astype(int).to_numpy()
    p_all = engine.predict_proba_from_diff(normal["elo_diff_pre"].to_numpy())
    p_std_all = normal["team1_elo_expected"].to_numpy()

    per_season = {}
    for yr in seasons:
        mask = (normal["season_year"] == yr).to_numpy()
        per_season[str(yr)] = {
            "phase3_elo_baseline": evaluate_predictions(y_all[mask], p_all[mask]),
            "standard_logistic_elo": evaluate_predictions(y_all[mask], p_std_all[mask]),
        }

    return {
        "seasons_evaluated": list(seasons),
        "total_decisive_matches": int(len(normal)),
        "aggregate_phase3_elo_baseline": evaluate_predictions(y_all, p_all),
        "aggregate_standard_logistic_elo": evaluate_predictions(y_all, p_std_all),
        "per_season": per_season,
    }


def run_convergence_study_2026(
    matches_df: pd.DataFrame,
    elo_history_df: pd.DataFrame,
    phase3_elo_dir: Path,
) -> dict[str, Any]:
    """Compare 10k vs 20k vs 50k simulations and 3 random seeds on the 2026 season."""
    cfg, truth = build_historical_season_config(2026, matches_df)
    prior_matches = matches_df.loc[matches_df["date"] < truth.first_match_date]
    nrr_dist = estimate_nrr_distribution_from_matches(prior_matches)
    pre_elos, _ = _get_pre_season_state(2026, truth.first_match_date, elo_history_df, matches_df, cfg.teams)
    engine = EloMatchProbabilityEngine.from_phase3_artifact(phase3_elo_dir, logit_scale=1.0)

    by_n: dict[str, Any] = {}
    for n_sim in (10_000, 20_000, 50_000):
        out = run_monte_carlo_tournament(cfg, pre_elos, engine, nrr_dist, n_simulations=n_sim, seed=42)
        by_n[str(n_sim)] = {
            "actual_champ": truth.actual_champion,
            "champ_probs": {r["team"]: r["champ_prob"] for r in out["team_results"]},
        }

    by_seed: dict[str, Any] = {}
    for s in (42, 101, 2027):
        out = run_monte_carlo_tournament(cfg, pre_elos, engine, nrr_dist, n_simulations=20_000, seed=s)
        by_seed[str(s)] = {r["team"]: r["champ_prob"] for r in out["team_results"]}

    return {"season_year": 2026, "by_n_simulations": by_n, "by_seed_at_20k": by_seed}
