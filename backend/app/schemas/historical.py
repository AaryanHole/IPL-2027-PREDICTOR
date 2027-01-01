"""Pydantic schemas for /api/v1/historical and /api/v1/models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class GenericJSONResponse(BaseModel):
    data: dict[str, Any]
