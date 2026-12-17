import pytest
from httpx import AsyncClient
from app.models.user import User


@pytest.mark.asyncio
async def test_get_me_unauthorized(async_client: AsyncClient) -> None:
    """
    Test /api/v1/users/me without Authorization header returns 401.
    """
    response = await async_client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_get_me_authorized(
    async_client: AsyncClient, test_user: User, auth_headers: dict[str, str]
) -> None:
    """
    Test /api/v1/users/me with valid Bearer token returns full profile & preferences.
    """
    response = await async_client.get("/api/v1/users/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(test_user.id)
    assert data["email"] == test_user.email
    assert data["full_name"] == "Alex Mercer"
    assert data["profile"]["headline"] == "Senior AI Engineer"
    assert data["preferences"]["remote_preference"] == "remote_only"


@pytest.mark.asyncio
async def test_update_profile(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """
    Test updating user professional profile attributes.
    """
    update_payload = {
        "headline": "Lead AI Architect",
        "summary": "Expert in agentic workflows and LLM applications.",
        "location": "New York, NY",
        "years_of_experience": 7.5,
        "linkedin_url": "https://linkedin.com/in/alexmercer",
    }
    response = await async_client.put(
        "/api/v1/users/me/profile", json=update_payload, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["headline"] == "Lead AI Architect"
    assert data["years_of_experience"] == 7.5
    assert data["location"] == "New York, NY"


@pytest.mark.asyncio
async def test_update_preferences(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """
    Test updating job matching threshold and salary bounds.
    """
    prefs_payload = {
        "minimum_match_score": 85.0,
        "instant_alert_threshold": 92.0,
        "preferred_locations": ["Remote", "Seattle, WA"],
        "preferred_roles": ["Principal AI Engineer"],
        "remote_preference": "remote_only",
        "minimum_salary": 180000.0,
        "maximum_salary": 250000.0,
        "currency": "USD",
    }
    response = await async_client.put(
        "/api/v1/users/me/preferences", json=prefs_payload, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["minimum_match_score"] == 85.0
    assert data["minimum_salary"] == 180000.0


@pytest.mark.asyncio
async def test_skills_management_lifecycle(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """
    Test adding, listing, and removing verified skills from candidate profile.
    """
    # 1. Check initial count
    initial_res = await async_client.get("/api/v1/users/me/skills", headers=auth_headers)
    assert initial_res.status_code == 200
    initial_count = len(initial_res.json())

    # 2. Add skill
    skill_payload = {
        "skill_name": "GraphQL",
        "category": "Backend",
        "proficiency": "expert",
        "years_of_experience": 4.0,
    }
    add_res = await async_client.post(
        "/api/v1/users/me/skills", json=skill_payload, headers=auth_headers
    )
    assert add_res.status_code == 201
    skill_data = add_res.json()
    assert skill_data["skill"]["name"] == "GraphQL"
    assert skill_data["skill"]["normalized_name"] == "graphql"
    assert skill_data["proficiency"] == "expert"
    skill_id = skill_data["skill_id"]

    # 3. List skills and verify increment
    list_res = await async_client.get("/api/v1/users/me/skills", headers=auth_headers)
    assert list_res.status_code == 200
    skills_list = list_res.json()
    assert len(skills_list) == initial_count + 1

    # 4. Remove skill
    del_res = await async_client.delete(
        f"/api/v1/users/me/skills/{skill_id}", headers=auth_headers
    )
    assert del_res.status_code == 204

    # 5. Verify back to initial count
    list_res2 = await async_client.get("/api/v1/users/me/skills", headers=auth_headers)
    assert len(list_res2.json()) == initial_count
