from typing import Any
from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from app import __version__
from app.core.config import settings
from app.db.session import check_database_connection, check_redis_connection

router = APIRouter()


class ComponentHealth(BaseModel):
    status: str
    message: str | None = None


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    dependencies: dict[str, ComponentHealth] | None = None


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service Readiness Probe",
    description="Validates that the API server and all core backing infrastructure (PostgreSQL & Redis) are fully operational.",
)
async def api_health_check(response: Response) -> dict[str, Any]:
    db_ok, db_msg = await check_database_connection()
    redis_ok, redis_msg = await check_redis_connection()

    all_healthy = db_ok and redis_ok
    if not all_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "healthy" if all_healthy else "degraded",
        "service": settings.APP_NAME,
        "version": __version__,
        "environment": settings.APP_ENV,
        "dependencies": {
            "database": {
                "status": "connected" if db_ok else "disconnected",
                "message": db_msg if not db_ok else None,
            },
            "redis": {
                "status": "connected" if redis_ok else "disconnected",
                "message": redis_msg if not redis_ok else None,
            },
        },
    }
