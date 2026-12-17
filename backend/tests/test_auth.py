import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_user_registration_success(async_client: AsyncClient) -> None:
    """
    Test successful candidate registration creates user, profile, preferences, and issues tokens.
    """
    payload = {
        "email": "newcandidate@jobfinder.ai",
        "password": "StrongPassword123!",
        "full_name": "Jordan Lee",
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    
    data = response.json()
    assert data["user"]["email"] == "newcandidate@jobfinder.ai"
    assert data["user"]["full_name"] == "Jordan Lee"
    assert data["user"]["is_active"] is True
    assert "tokens" in data
    assert "access_token" in data["tokens"]
    assert "refresh_token" in data["tokens"]
    assert data["tokens"]["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_user_registration_duplicate_email(async_client: AsyncClient) -> None:
    """
    Test registering with an existing email returns 409 Conflict error.
    """
    payload = {
        "email": "duplicate@jobfinder.ai",
        "password": "StrongPassword123!",
        "full_name": "First User",
    }
    first_res = await async_client.post("/api/v1/auth/register", json=payload)
    assert first_res.status_code == 201

    # Second registration with identical email
    second_res = await async_client.post("/api/v1/auth/register", json=payload)
    assert second_res.status_code == 409
    data = second_res.json()
    assert data["error"]["code"] == "CONFLICT"


@pytest.mark.asyncio
async def test_user_login_success(async_client: AsyncClient) -> None:
    """
    Test valid credentials authentication.
    """
    register_payload = {
        "email": "loginuser@jobfinder.ai",
        "password": "LoginSecret456!",
        "full_name": "Morgan Davis",
    }
    await async_client.post("/api/v1/auth/register", json=register_payload)

    login_payload = {
        "email": "loginuser@jobfinder.ai",
        "password": "LoginSecret456!",
    }
    response = await async_client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    
    data = response.json()
    assert data["user"]["email"] == "loginuser@jobfinder.ai"
    assert "access_token" in data["tokens"]
    assert "refresh_token" in data["tokens"]


@pytest.mark.asyncio
async def test_user_login_invalid_password(async_client: AsyncClient) -> None:
    """
    Test wrong password returns 401 Unauthorized.
    """
    register_payload = {
        "email": "wrongpwd@jobfinder.ai",
        "password": "CorrectPassword123!",
        "full_name": "Sam Taylor",
    }
    await async_client.post("/api/v1/auth/register", json=register_payload)

    login_payload = {
        "email": "wrongpwd@jobfinder.ai",
        "password": "IncorrectPassword999!",
    }
    response = await async_client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_refresh_token_lifecycle(async_client: AsyncClient) -> None:
    """
    Test token refreshing with a valid refresh token.
    """
    register_payload = {
        "email": "refreshtest@jobfinder.ai",
        "password": "RefreshPassword123!",
        "full_name": "Casey Morgan",
    }
    res = await async_client.post("/api/v1/auth/register", json=register_payload)
    refresh_token = res.json()["tokens"]["refresh_token"]

    refresh_response = await async_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_response.status_code == 200
    new_tokens = refresh_response.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens
