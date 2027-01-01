#!/usr/bin/env python3
"""
Phase 7 end-to-end pipeline:
  1. Ingest & validate verified IPL 2027 squads against Cricsheet player registry.
  2. Build Player Intelligence table strictly from historical canonical data (<= 2026-05-31).
  3. Compute explainable 2027 Squad Strength for all 10 franchises.
  4. Build chronologically leak-free historical pre-season squad strengths (2018-2026)
     and compare Models A (Elo), B (Franchise), C (Squad-only), D (Combined Elo+Squad)
     on expanding-window CV (2022-2025 OOF) + locked 2026 holdout.
  5. Run 50,000 Monte Carlo simulations comparing Historical Elo-Only vs Squad-Aware Hybrid.
  6. Save outputs & reports/phase7_validation.json.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_processing.ipl2027.ingestion import ingest_ipl2027_squads  # noqa: E402
from src.feature_engineering.constants import get_franchise_key  # noqa: E402
from src.models.evaluation import evaluate_predictions  # noqa: E402
from src.models.registry import predict_proba_symmetric  # noqa: E402
from src.player_intelligence.player_features import build_player_intelligence, save_player_intelligence  # noqa: E402
from src.player_intelligence.squad_strength import compute_squad_strength  # noqa: E402
from src.simulation.match_probability import EloMatchProbabilityEngine  # noqa: E402
from src.simulation.monte_carlo import run_monte_carlo_tournament  # noqa: E402
from src.simulation.nrr_calculator import estimate_nrr_distribution_from_matches  # noqa: E402
from src.simulation.tournament_config import ACTIVE_10_TEAMS, build_illustrative_ipl_2027_config  # noqa: E402
from src.simulation.uncertainty import regress_elos  # noqa: E402


def _build_prior_season_squad_strengths(
    target_season: int,
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    players_df: pd.DataFrame,
) -> dict[str, float]:
    """
    Leak-free historical proxy: for target_season Y, evaluate each team's
    (Y-1) roster using ONLY player stats with date < first_match_date(Y).
    """
    t_matches = matches_df.loc[matches_df["season_year"] == target_season]
    cutoff = str(t_matches["date"].min())
    intel_df = build_player_intelligence(matches_df, deliveries_df, players_df, cutoff_date=cutoff)
    intel_map = {str(r["player_id"]): r for r in intel_df.to_dict(orient="records")}

    prev_m = matches_df.loc[matches_df["season_year"] == target_season - 1]
    prev_ids = set(prev_m["match_id"].astype(str))
    prev_d = deliveries_df.loc[deliveries_df["match_id"].astype(str).isin(prev_ids)]

    # Build unique (team_key, player_id) roster from previous season appearances.
    raw_to_key: dict[tuple[str, str], str] = {}
    for r in prev_m.itertuples(index=False):
        mid = str(r.match_id)
        raw_to_key[(mid, str(r.team1_raw))] = get_franchise_key(r.team1_franchise_id, r.team1_current_franchise_id)
        raw_to_key[(mid, str(r.team2_raw))] = get_franchise_key(r.team2_franchise_id, r.team2_current_franchise_id)

    rosters: dict[str, dict[str, dict[str, Any]]] = {}
    for r in prev_d[["match_id", "batting_team_raw", "batter_id", "batter"]].drop_duplicates().itertuples(index=False):
        tk = raw_to_key.get((str(r.match_id), str(r.batting_team_raw)))
        if tk and pd.notna(r.batter_id):
            rosters.setdefault(tk, {})[str(r.batter_id)] = {
                "player_id": str(r.batter_id),
                "player_name": str(r.batter),
                "acquisition_type": "retained",
                "is_overseas": False,
                "is_wk_hint": False,
            }
    for r in prev_d[["match_id", "bowling_team_raw", "bowler_id", "bowler"]].drop_duplicates().itertuples(index=False):
        tk = raw_to_key.get((str(r.match_id), str(r.bowling_team_raw)))
        if tk and pd.notna(r.bowler_id):
            rosters.setdefault(tk, {})[str(r.bowler_id)] = {
                "player_id": str(r.bowler_id),
                "player_name": str(r.bowler),
                "acquisition_type": "retained",
                "is_overseas": False,
                "is_wk_hint": False,
            }

    return {
        tk: compute_squad_strength(tk, list(pdict.values()), intel_map)["overall_squad_strength"]
        for tk, pdict in rosters.items()
    }


def _evaluate_squad_models(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    players_df: pd.DataFrame,
    elo_hist_df: pd.DataFrame,
    phase3_report: dict[str, Any],
) -> dict[str, Any]:
    """Compare Models A (Elo), B (Franchise), C (Squad-only), D (Combined Elo+Squad)."""
    eval_seasons = list(range(2016, 2027))
    val_seasons = (2022, 2023, 2024, 2025)
    holdout_season = 2026

    # Compute leak-free pre-season squad strengths per season.
    sq_by_season: dict[int, dict[str, float]] = {}
    for yr in eval_seasons:
        sq_by_season[yr] = _build_prior_season_squad_strengths(yr, matches_df, deliveries_df, players_df)

    merged = matches_df.merge(elo_hist_df[["match_id", "elo_diff_pre"]], on="match_id", how="inner")
    sub = merged.loc[(merged["season_year"].isin(eval_seasons)) & (merged["outcome_type"] == "normal")].copy()
    sub = sub.sort_values(["date", "match_id"]).reset_index(drop=True)

    sq_diffs: list[float] = []
    for r in sub.itertuples(index=False):
        yr = int(r.season_year)
        t1k = get_franchise_key(r.team1_franchise_id, r.team1_current_franchise_id)
        t2k = get_franchise_key(r.team2_franchise_id, r.team2_current_franchise_id)
        smap = sq_by_season[yr]
        sq_diffs.append(float(smap.get(t1k, 50.0) - smap.get(t2k, 50.0)))
    sub["squad_diff"] = sq_diffs
    sub["y"] = (sub["winner_raw"] == sub["team1_raw"]).astype(int)

    model_specs = {
        "C_squad_only": ["squad_diff"],
        "D_elo_plus_squad": ["elo_diff_pre", "squad_diff"],
    }

    comparison: dict[str, Any] = {
        "A_elo_baseline": {
            "oof_2022_2025": phase3_report["cv_results_2022_2025"]["elo_baseline"]["aggregate_oof_2022_2025"],
            "holdout_2026": phase3_report["locked_holdout_2026"]["elo_baseline"]["uncalibrated"],
        },
        "B_franchise_only_lr": {
            "oof_2022_2025": phase3_report["cv_results_2022_2025"]["logistic_regression"]["aggregate_oof_2022_2025"],
            "holdout_2026": phase3_report["locked_holdout_2026"]["logistic_regression"]["uncalibrated"],
        },
    }

    for mname, cols in model_specs.items():
        oof_p_list: list[np.ndarray] = []
        oof_y_list: list[np.ndarray] = []
        for vs in val_seasons:
            tr = sub.loc[sub["season_year"] < vs]
            va = sub.loc[sub["season_year"] == vs]
            pipe = Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(C=0.5, max_iter=1000, random_state=42)),
                ]
            )
            pipe.fit(tr[cols], tr["y"].to_numpy())
            oof_p_list.append(predict_proba_symmetric(pipe, va[cols]))
            oof_y_list.append(va["y"].to_numpy())

        oof_metrics = evaluate_predictions(np.concatenate(oof_y_list), np.concatenate(oof_p_list))

        # Fit pre-holdout (< 2026) and score locked 2026 holdout ONCE.
        pre_df = sub.loc[sub["season_year"] < holdout_season]
        ho_df = sub.loc[sub["season_year"] == holdout_season]
        final_pipe = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=0.5, max_iter=1000, random_state=42)),
            ]
        )
        final_pipe.fit(pre_df[cols], pre_df["y"].to_numpy())
        p_ho = predict_proba_symmetric(final_pipe, ho_df[cols])
        ho_metrics = evaluate_predictions(ho_df["y"].to_numpy(), p_ho)

        comparison[mname] = {
            "features": cols,
            "oof_2022_2025": oof_metrics,
            "holdout_2026": ho_metrics,
        }

    # Select winner strictly by lowest 2022-2025 OOF Log Loss.
    winner = min(comparison.keys(), key=lambda k: comparison[k]["oof_2022_2025"]["log_loss"])
    return {
        "eval_seasons": eval_seasons,
        "validation_seasons": list(val_seasons),
        "locked_holdout_season": holdout_season,
        "selection_criterion": "lowest_oof_2022_2025_log_loss",
        "selected_model": winner,
        "retained_elo_baseline": winner == "A_elo_baseline",
        "models": comparison,
    }


def main() -> int:
    processed_dir = REPO_ROOT / "data" / "processed"
    external_dir = REPO_ROOT / "data" / "external" / "ipl2027"
    reports_dir = REPO_ROOT / "reports"
    processed_dir.mkdir(parents=True, exist_ok=True)
    external_dir.mkdir(parents=True, exist_ok=True)

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    deliveries = pd.read_parquet(processed_dir / "deliveries.parquet")
    players = pd.read_parquet(processed_dir / "players.parquet")
    elo_hist = pd.read_parquet(processed_dir / "elo_history.parquet")
    phase3 = json.loads((reports_dir / "phase3_validation.json").read_text(encoding="utf-8"))

    # 1. Ingest verified IPL 2027 squads
    squad_summary = ingest_ipl2027_squads(players, output_dir=external_dir)
    wk_ids = {r["player_id"] for r in squad_summary["records"] if r["is_wk_hint"] and r["has_ipl_history"]}

    # 2. Build Player Intelligence strictly from historical canonical data (<= 2026-05-31)
    intel_df = build_player_intelligence(matches, deliveries, players, cutoff_date=None, wk_player_ids=wk_ids)
    save_player_intelligence(intel_df, processed_dir / "player_intelligence_2026.parquet")
    intel_map = {str(r["player_id"]): r for r in intel_df.to_dict(orient="records")}

    # 3. Compute explainable Squad Strength for all 10 IPL 2027 franchises
    squad_by_team: dict[str, list[dict[str, Any]]] = {t: [] for t in ACTIVE_10_TEAMS}
    for rec in squad_summary["records"]:
        squad_by_team[rec["team_id"]].append(rec)

    squad_strengths = [
        compute_squad_strength(t, squad_by_team[t], intel_map) for t in ACTIVE_10_TEAMS
    ]
    squad_strengths.sort(key=lambda r: r["overall_squad_strength"], reverse=True)
    (processed_dir / "squad_strength_2027.json").write_text(json.dumps(squad_strengths, indent=2), encoding="utf-8")

    # 4. Chronological squad-aware model comparison (A vs B vs C vs D)
    model_comp = _evaluate_squad_models(matches, deliveries, players, elo_hist, phase3)

    # 5. Monte Carlo comparison: Historical Elo-Only vs Squad-Aware Hybrid (50,000 runs each)
    latest_elo: dict[str, float] = {}
    for row in elo_hist.itertuples(index=False):
        latest_elo[str(row.team1_key)] = float(row.team1_elo_post)
        latest_elo[str(row.team2_key)] = float(row.team2_elo_post)
    post_2026 = {t: latest_elo[t] for t in ACTIVE_10_TEAMS}
    reg_2027 = regress_elos(post_2026, alpha=0.25)

    # Construct conservative squad-adjusted Elo overlay (mean-centered, gentle 3 Elo pts per squad rating pt).
    sq_map = {r["team_id"]: float(r["overall_squad_strength"]) for r in squad_strengths}
    sq_mean = float(np.mean(list(sq_map.values())))
    squad_adj_elos = {
        t: reg_2027[t] + 3.0 * (sq_map[t] - sq_mean) for t in ACTIVE_10_TEAMS
    }

    cfg = build_illustrative_ipl_2027_config()
    nrr_dist = estimate_nrr_distribution_from_matches(matches)
    eng = EloMatchProbabilityEngine.from_phase3_artifact(REPO_ROOT / "models" / "elo_baseline")

    sim_elo = run_monte_carlo_tournament(cfg, reg_2027, eng, nrr_dist, n_simulations=50_000, seed=42)
    sim_sq = run_monte_carlo_tournament(cfg, squad_adj_elos, eng, nrr_dist, n_simulations=50_000, seed=42)

    elo_map = {r["team"]: r["champ_prob"] for r in sim_elo["team_results"]}
    sq_sim_map = {r["team"]: r["champ_prob"] for r in sim_sq["team_results"]}
    delta_comparison = [
        {
            "team": t,
            "elo_only_prob": elo_map[t],
            "squad_aware_prob": sq_sim_map[t],
            "delta_pp": round((sq_sim_map[t] - elo_map[t]) * 100.0, 2),
            "squad_strength": sq_map[t],
            "elo_regressed_2027": round(reg_2027[t], 2),
            "squad_adjusted_elo": round(squad_adj_elos[t], 2),
        }
        for t in sorted(ACTIVE_10_TEAMS, key=lambda k: sq_sim_map[k], reverse=True)
    ]

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_acquisition": {
            "metadata": squad_summary["metadata"],
            "total_teams": squad_summary["total_teams"],
            "total_players_recorded": squad_summary["total_players_recorded"],
            "matched_to_historical_registry": squad_summary["matched_to_historical_registry"],
            "uncapped_or_new_players": squad_summary["uncapped_or_new_players"],
            "match_rate_pct": squad_summary["match_rate_pct"],
            "players_per_team": squad_summary["players_per_team"],
        },
        "player_intelligence": {
            "players_total": int(len(intel_df)),
            "players_with_reliable_rating": int(intel_df["has_reliable_rating"].sum()),
            "top_10_players": intel_df.head(10)[
                ["player_id", "player_name", "role", "overall_rating", "batting_rating", "bowling_rating", "ipl_matches_prior"]
            ].to_dict(orient="records"),
        },
        "squad_strength_leaderboard": squad_strengths,
        "model_comparison": model_comp,
        "simulation_comparison_50k": {
            "is_illustrative_schedule": True,
            "n_simulations": 50_000,
            "seed": 42,
            "elo_only_baseline": sim_elo,
            "squad_aware_hybrid": sim_sq,
            "delta_comparison": delta_comparison,
        },
    }
    (reports_dir / "phase7_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Phase 7 complete — {squad_summary['total_players_recorded']} squad entries ({squad_summary['match_rate_pct']}% matched to Cricsheet)")
    print(f"Player intelligence: {len(intel_df)} players ({int(intel_df['has_reliable_rating'].sum())} reliable ratings)")
    print(f"Model comparison selected: {model_comp['selected_model']} (retained elo_baseline: {model_comp['retained_elo_baseline']})")
    for k, v in model_comp["models"].items():
        print(f"  {k:<22} OOF_LL={v['oof_2022_2025']['log_loss']:.5f}  2026_LL={v['holdout_2026']['log_loss']:.5f}  2026_AUC={v['holdout_2026']['roc_auc']:.4f}")
    print("\n--- 50k Simulation: Elo-Only vs Squad-Aware Hybrid ---")
    for r in delta_comparison:
        print(f"  {r['team']:<5} SqStr={r['squad_strength']:>5.2f}  EloOnly={r['elo_only_prob']*100:>5.2f}%  SquadAware={r['squad_aware_prob']*100:>5.2f}%  Delta={r['delta_pp']:+.2f}pp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
