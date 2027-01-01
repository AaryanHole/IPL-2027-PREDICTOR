"""FastAPI dependency providers."""

from __future__ import annotations

from backend.app.services.data_store import DataStore, get_data_store


def provide_data_store() -> DataStore:
    return get_data_store()
