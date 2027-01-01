"""Service backing /api/v1/historical endpoints (serves verified Phase 5 JSON)."""

from __future__ import annotations

from typing import Any

from backend.app.core.exceptions import ResourceNotFoundError
from backend.app.services.data_store import DataStore


def get_historical_summary(store: DataStore) -> dict[str, Any]:
    p5 = store.get_json_report("phase5_validation.json")
    exp1 = p5["experiment_1_preseason_backtest"]
    exp2 = p5["experiment_2_walk_forward_matches"]
    return {
        "seasons_evaluated": p5["backtest_seasons"],
        "n_simulations_per_season": exp1["n_simulations_per_season"],
        "baseline_comparison": exp1["baseline_comparison"],
        "points_table_reconstruction_summary": {
            "exact_top4_seasons": exp1["points_table_reconstruction_all_19_seasons"]["exact_top4_seasons"],
            "total_seasons": exp1["points_table_reconstruction_all_19_seasons"]["total_seasons"],
            "total_playoff_team_matches": exp1["points_table_reconstruction_all_19_seasons"]["total_playoff_team_matches"],
            "total_possible_playoff_slots": exp1["points_table_reconstruction_all_19_seasons"]["total_possible_playoff_slots"],
        },
        "walk_forward_aggregate": exp2["aggregate_phase3_elo_baseline"],
        "convergence_study_2026": p5["convergence_study_2026"],
    }


def list_historical_seasons(store: DataStore) -> dict[str, Any]:
    p5 = store.get_json_report("phase5_validation.json")
    exp1 = p5["experiment_1_preseason_backtest"]
    ptv_map = {
        r["season_year"]: r for r in exp1["points_table_reconstruction_all_19_seasons"]["per_season"]
    }
    seasons = []
    for sr in exp1["season_results"]:
        yr = sr["season_year"]
        seasons.append(
            {
                **sr,
                "points_table_validation": ptv_map.get(yr),
            }
        )
    return {"seasons": seasons}


def get_historical_season(store: DataStore, year: int) -> dict[str, Any]:
    data = list_historical_seasons(store)
    for sr in data["seasons"]:
        if int(sr["season_year"]) == year:
            return sr
    raise ResourceNotFoundError(f"Backtest season not available for year={year}. Available: 2010–2026.")


def get_historical_model_performance(store: DataStore) -> dict[str, Any]:
    p5 = store.get_json_report("phase5_validation.json")
    return p5["experiment_2_walk_forward_matches"]


def get_historical_champion_predictions(store: DataStore) -> dict[str, Any]:
    p5 = store.get_json_report("phase5_validation.json")
    return {
        "seasons": p5["experiment_1_preseason_backtest"]["season_results"],
        "baseline_comparison": p5["experiment_1_preseason_backtest"]["baseline_comparison"],
    }
