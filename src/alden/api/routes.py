"""Operational HTTP endpoints."""

from fastapi import APIRouter, Request

from alden.api.errors import AldenError
from alden.infrastructure.database import DatabaseHealth

health_router = APIRouter(tags=["health"])


@health_router.get("/health/live")
async def liveness() -> dict[str, str]:
    """Report process liveness without probing external dependencies."""

    return {"status": "ok"}


@health_router.get("/health/ready")
async def readiness(request: Request) -> dict[str, str]:
    """Report ready only when the required database dependency is usable."""

    database_health: DatabaseHealth = request.app.state.database_health
    if not await database_health.is_ready():
        raise AldenError(
            status_code=503,
            title="Service unavailable",
            detail="The database is not ready.",
            error_type="https://alden.local/problems/dependency-unavailable",
        )
    return {"status": "ok"}
