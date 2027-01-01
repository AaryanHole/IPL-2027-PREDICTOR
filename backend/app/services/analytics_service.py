"""Service backing /api/v1/overview."""

from __future__ import annotations

from typing import Any

from backend.app.config import ACTIVE_10_TEAMS
from backend.app.services.data_store import DataStore


def get_overview_payload(store: DataStore) -> dict[str, Any]:
    audit = store.get_json_report("dataset_audit.json")
    phase3 = store.get_json_report("phase3_validation.json")
    phase4 = store.get_json_report("phase4_validation.json")
    cricsheet = audit["datasets"]["cricsheet_json"]
    best_model = phase3["best_model_selected_pre_holdout"]
    holdout_metrics = phase3["locked_holdout_2026"][best_model]["uncalibrated"]
    base_sim = phase4["scenarios"]["A_elo_baseline"]

    return {
        "historical_matches": int(cricsheet["total_matches"]),
        "seasons_covered": int(cricsheet["unique_seasons_raw"]),
        "date_range": cricsheet["date_range"],
        "participating_franchises": list(ACTIVE_10_TEAMS),
        "selected_model": best_model,
        "model_version": phase3["model_version"],
        "selected_model_holdout_2026": holdout_metrics,
        "latest_simulation": {
            "scenario_id": "A_elo_baseline",
            "n_simulations": base_sim["n_simulations"],
            "seed": base_sim["seed"],
            "champ_prob_sum": base_sim["champ_prob_sum"],
            "team_results": base_sim["team_results"],
        },
        "simulation_config": phase4["tournament_config_summary"],
        "data_freshness": cricsheet["date_range"]["max"],
        "disclaimer": (
            "Simulated historical-baseline probabilities under an illustrative 70-match schedule. "
            "NOT official IPL 2027 predictions."
        ),
        "limitations": [
            "The selected Phase 3 Elo baseline has modest predictive signal (2026 holdout ROC-AUC: 0.521, Log Loss: 0.6913).",
            "IPL 2027 official schedule, confirmed squads, auction/retention outcomes, and injuries are not yet available.",
            "Simulated NRR values are approximate empirical proxies used for league-stage tiebreaking, never official NRR.",
            "Sampling 95% confidence intervals reflect Monte Carlo variance only, not real-world model uncertainty.",
        ],
    }
