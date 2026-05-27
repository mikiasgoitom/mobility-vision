from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..db import ping_database
from ..schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    try:
        await ping_database()
        database_status = "up"
    except Exception as exc:  # pragma: no cover - surfaced as HTTP error
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc

    return HealthResponse(status="ok", database=database_status, service="api-service")
