"""Custom API exceptions and structured error handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class PredictorAPIError(Exception):
    def __init__(self, message: str, status_code: int = 400, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.detail = detail or message


class ResourceNotFoundError(PredictorAPIError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404)


class ArtifactUnavailableError(PredictorAPIError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=503)


class ConflictError(PredictorAPIError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PredictorAPIError)
    async def handle_api_error(_: Request, exc: PredictorAPIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.__class__.__name__, "message": exc.message, "detail": exc.detail},
        )
