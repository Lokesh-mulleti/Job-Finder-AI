from unittest.mock import patch
import pytest
from httpx import AsyncClient
from app.core.config import settings


@pytest.mark.asyncio
async def test_root_liveness_check(async_client: AsyncClient) -> None:
    """
    Test the basic /health liveness probe endpoint.
    """
    response = await async_client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == settings.APP_NAME
    assert "version" in data
    assert "environment" in data
    
    # Verify correlation ID and process time headers
    assert "x-correlation-id" in response.headers
    assert "x-process-time-ms" in response.headers


@pytest.mark.asyncio
async def test_api_v1_readiness_check_healthy(async_client: AsyncClient) -> None:
    """
    Test /api/v1/health readiness probe when dependencies are operational.
    """
    with patch("app.api.v1.endpoints.health.check_database_connection", return_value=(True, "connected")), \
         patch("app.api.v1.endpoints.health.check_redis_connection", return_value=(True, "connected")):
        
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert data["dependencies"]["database"]["status"] == "connected"
        assert data["dependencies"]["redis"]["status"] == "connected"


@pytest.mark.asyncio
async def test_api_v1_readiness_check_degraded(async_client: AsyncClient) -> None:
    """
    Test /api/v1/health readiness probe returns 503 when a backing service fails.
    """
    with patch("app.api.v1.endpoints.health.check_database_connection", return_value=(False, "Connection refused")), \
         patch("app.api.v1.endpoints.health.check_redis_connection", return_value=(True, "connected")):
        
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 503
        
        data = response.json()
        assert data["status"] == "degraded"
        assert data["dependencies"]["database"]["status"] == "disconnected"
        assert data["dependencies"]["database"]["message"] == "Connection refused"


@pytest.mark.asyncio
async def test_404_standardized_error_envelope(async_client: AsyncClient) -> None:
    """
    Test that invalid routes return standardized JSON error envelopes.
    """
    response = await async_client.get("/api/v1/non-existent-endpoint")
    assert response.status_code == 404
    
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "HTTP_404"
    assert "correlation_id" in data["error"]
    assert response.headers["x-correlation-id"] == data["error"]["correlation_id"]
