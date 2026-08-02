from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Publiczny kontrakt endpointu zdrowia."""

    model_config = ConfigDict(
        extra="forbid",
    )

    status: str
    service: str
    version: str
    database: str
    schema_version: int
    plugins: int
