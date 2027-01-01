"""
Non-blocking Monte Carlo simulation job manager wrapping Phase 4 engine.

Features:
  - Runs simulations in a bounded ThreadPoolExecutor (never blocks API loop).
  - Prevents duplicate identical jobs while an identical job is already running/completed.
  - Preserves Phase 4 `phase4_validation.json` as the latest precomputed baseline.
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

from backend.app.core.exceptions import ConflictError, ResourceNotFoundError
from backend.app.services.data_store import DataStore
from src.simulation.match_probability import EloMatchProbabilityEngine
from src.simulation.monte_carlo import run_monte_carlo_tournament
from src.simulation.tournament_config import build_illustrative_ipl_2027_config
from src.simulation.uncertainty import regress_elos


class SimulationJobManager:
    def __init__(self, max_workers: int = 2) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._results: dict[str, dict[str, Any]] = {}
        self._active_signatures: dict[tuple[Any, ...], str] = {}

    def _build_scenario_params(
        self,
        store: DataStore,
        scenario_id: str,
    ) -> tuple[dict[str, float], EloMatchProbabilityEngine, float]:
        post_elos = store.get_post_2026_elos()
        base_pipe = store.get_elo_engine().model_pipeline
        reg25 = regress_elos(post_elos, alpha=0.25)

        if scenario_id == "A_elo_baseline":
            return reg25, EloMatchProbabilityEngine(base_pipe, mode="phase3_elo_baseline", logit_scale=1.0), 0.0
        if scenario_id == "B_rating_uncertainty":
            return reg25, EloMatchProbabilityEngine(base_pipe, mode="phase3_elo_baseline", logit_scale=1.0), 50.0
        if scenario_id == "C_higher_variance":
            return reg25, EloMatchProbabilityEngine(base_pipe, mode="phase3_elo_baseline", logit_scale=0.60), 0.0
        if scenario_id == "D_neutral_equal":
            return {t: 1500.0 for t in post_elos}, EloMatchProbabilityEngine(base_pipe, mode="phase3_elo_baseline", logit_scale=1.0), 0.0
        if scenario_id == "E_no_regression":
            return post_elos, EloMatchProbabilityEngine(base_pipe, mode="phase3_elo_baseline", logit_scale=1.0), 0.0
        if scenario_id == "F_standard_logistic_elo":
            return reg25, EloMatchProbabilityEngine(mode="standard_logistic_elo", elo_scale=400.0), 0.0
        raise ValueError(f"Unsupported scenario_id: {scenario_id}")

    def submit_job(
        self,
        store: DataStore,
        n_simulations: int,
        seed: int,
        scenario_id: str,
        no_result_prob: float,
    ) -> dict[str, Any]:
        sig = (n_simulations, seed, scenario_id, round(no_result_prob, 5))
        with self._lock:
            existing_id = self._active_signatures.get(sig)
            if existing_id and self._jobs[existing_id]["status"] in ("queued", "running"):
                raise ConflictError(
                    f"An identical simulation job ({existing_id}) is already running."
                )

            job_id = uuid.uuid4().hex[:12]
            created = datetime.now(timezone.utc).isoformat()
            job = {
                "job_id": job_id,
                "status": "queued",
                "config": {
                    "n_simulations": n_simulations,
                    "seed": seed,
                    "scenario_id": scenario_id,
                    "no_result_prob": no_result_prob,
                    "is_illustrative": True,
                },
                "created_at_utc": created,
                "completed_at_utc": None,
                "error": None,
            }
            self._jobs[job_id] = job
            self._active_signatures[sig] = job_id

        self._executor.submit(self._run_job, job_id, sig, store, n_simulations, seed, scenario_id, no_result_prob)
        return dict(job)

    def _run_job(
        self,
        job_id: str,
        sig: tuple[Any, ...],
        store: DataStore,
        n_simulations: int,
        seed: int,
        scenario_id: str,
        no_result_prob: float,
    ) -> None:
        with self._lock:
            self._jobs[job_id]["status"] = "running"
        try:
            elos, engine, noise_std = self._build_scenario_params(store, scenario_id)
            cfg = build_illustrative_ipl_2027_config(no_result_prob=no_result_prob)
            nrr_dist = store.get_nrr_distribution()
            out = run_monte_carlo_tournament(
                config=cfg,
                base_elos=elos,
                prob_engine=engine,
                nrr_dist=nrr_dist,
                n_simulations=n_simulations,
                seed=seed,
                rating_noise_std=noise_std,
            )
            with self._lock:
                self._results[job_id] = {
                    "job_id": job_id,
                    "scenario_id": scenario_id,
                    "is_illustrative": True,
                    **out,
                }
                self._jobs[job_id]["status"] = "completed"
                self._jobs[job_id]["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
                self._active_signatures.pop(sig, None)
        except Exception as exc:  # pragma: no cover
            with self._lock:
                self._jobs[job_id]["status"] = "failed"
                self._jobs[job_id]["error"] = str(exc)
                self._jobs[job_id]["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
                self._active_signatures.pop(sig, None)

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise ResourceNotFoundError(f"Simulation job not found: {job_id}")
            return dict(self._jobs[job_id])

    def get_results(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise ResourceNotFoundError(f"Simulation job not found: {job_id}")
            status = self._jobs[job_id]["status"]
            if status != "completed":
                raise ConflictError(f"Simulation job {job_id} is not completed (status={status}).")
            return dict(self._results[job_id])


_manager_instance = SimulationJobManager()


def get_simulation_manager() -> SimulationJobManager:
    return _manager_instance
