"""Tournament simulation job & scenario endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status

from backend.app.core.dependencies import provide_data_store
from backend.app.schemas.simulation import SimulationJobResponse, SimulationRunRequest
from backend.app.services.data_store import DataStore
from backend.app.services.simulation_service import SimulationJobManager, get_simulation_manager

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.get("/latest")
def get_latest_simulation(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    p4 = store.get_json_report("phase4_validation.json")
    return {
        "generated_at_utc": p4["generated_at_utc"],
        "tournament_config": p4["tournament_config_summary"],
        "nrr_proxy_distribution": p4["nrr_proxy_distribution"],
        "baseline": p4["scenarios"]["A_elo_baseline"],
    }


@router.get("/scenarios")
def get_simulation_scenarios(store: DataStore = Depends(provide_data_store)) -> dict[str, Any]:
    p4 = store.get_json_report("phase4_validation.json")
    return {
        "scenarios": p4["scenarios"],
        "cross_scenario_summary": p4["cross_scenario_summary"],
        "tournament_config": p4["tournament_config_summary"],
    }


@router.post("/run", response_model=SimulationJobResponse, status_code=status.HTTP_202_ACCEPTED)
def trigger_simulation(
    req: SimulationRunRequest,
    store: DataStore = Depends(provide_data_store),
    manager: SimulationJobManager = Depends(get_simulation_manager),
) -> dict[str, Any]:
    return manager.submit_job(
        store=store,
        n_simulations=req.n_simulations,
        seed=req.seed,
        scenario_id=req.scenario_id,
        no_result_prob=req.no_result_prob,
    )


@router.get("/jobs/{job_id}", response_model=SimulationJobResponse)
def get_job_status(
    job_id: str,
    manager: SimulationJobManager = Depends(get_simulation_manager),
) -> dict[str, Any]:
    return manager.get_job(job_id)


@router.get("/jobs/{job_id}/results")
def get_job_results(
    job_id: str,
    manager: SimulationJobManager = Depends(get_simulation_manager),
) -> dict[str, Any]:
    return manager.get_results(job_id)
