"""FastAPI application factory & entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import (
    health,
    historical,
    matches,
    models,
    overview,
    phase9,
    phase10,
    phase11,
    phase12,
    phase21,
    phase22,
    phase23,
    players,
    robustness,
    simulation,
    squads,
    teams,
)
from backend.app.config import API_PREFIX, APP_TITLE, APP_VERSION, CORS_ORIGINS
from backend.app.core.exceptions import register_exception_handlers


def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_TITLE,
        version=APP_VERSION,
        description="Local academic FastAPI service for IPL 2027 analytics, match prediction, Monte Carlo simulation, and historical backtesting.",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    register_exception_handlers(app)

    for r in (
        health.router,
        overview.router,
        teams.router,
        matches.router,
        simulation.router,
        historical.router,
        models.router,
        phase9.router,
        phase10.router,
        phase11.router,
        phase12.router,
        phase21.router,
        phase22.router,
        phase23.router,
        players.router,
        squads.router,
        robustness.router,
    ):
        app.include_router(r, prefix=API_PREFIX)

    return app


app = create_app()
