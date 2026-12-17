import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.ai.embeddings import embedding_engine
from app.models.job import Job
from app.models.preference import JobPreference
from app.models.profile import UserProfile
from app.models.skill import Skill, UserSkill
from app.models.user import User
from app.repositories.job_repo import job_repo
from app.schemas.job import NormalizedJob
from app.services.matching_engine import matching_engine


def test_embedding_cosine_similarity() -> None:
    """
    Test embedding generation and cosine similarity calculation.
    """
    v1 = embedding_engine.generate_embedding("Python FastAPI Backend Engineer building AI agents")
    v2 = embedding_engine.generate_embedding("Python FastAPI Backend Engineer building AI agents")
    v3 = embedding_engine.generate_embedding("Senior Chef at Italian Fine Dining Restaurant")

    sim_identical = embedding_engine.calculate_cosine_similarity(v1, v2)
    sim_unrelated = embedding_engine.calculate_cosine_similarity(v1, v3)

    assert sim_identical >= 0.99
    assert sim_unrelated < 0.60


def test_hybrid_matching_engine_high_match() -> None:
    """
    Test 6-factor hybrid match scoring on a strong candidate-job match.
    """
    # Create mock job
    job = Job(
        id=uuid.uuid4(),
        source="greenhouse",
        source_job_id="test_001",
        title="Senior AI Engineer",
        company="Stripe",
        location="San Francisco, CA",
        is_remote=True,
        salary_min=160000.0,
        salary_max=200000.0,
        currency="USD",
        description="Looking for a Senior AI Engineer with Python, FastAPI, Docker, and RAG.",
        skills=["Python", "FastAPI", "Docker", "RAG"],
        job_url="https://stripe.com/jobs/1",
    )

    # Candidate profile (5 YOE)
    profile = UserProfile(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        years_of_experience=5.0,
        location="San Francisco, CA",
    )

    # Candidate preferences (Remote only, $150k target)
    preferences = JobPreference(
        id=uuid.uuid4(),
        user_id=profile.user_id,
        remote_preference="remote_only",
        minimum_salary=150000.0,
        preferred_roles=["AI Engineer"],
    )

    # Candidate skills (Python, FastAPI, Docker, RAG)
    user_skills = [
        UserSkill(id=uuid.uuid4(), user_id=profile.user_id, skill_id=uuid.uuid4(), skill=Skill(id=uuid.uuid4(), name="Python", normalized_name="python")),
        UserSkill(id=uuid.uuid4(), user_id=profile.user_id, skill_id=uuid.uuid4(), skill=Skill(id=uuid.uuid4(), name="FastAPI", normalized_name="fastapi")),
        UserSkill(id=uuid.uuid4(), user_id=profile.user_id, skill_id=uuid.uuid4(), skill=Skill(id=uuid.uuid4(), name="Docker", normalized_name="docker")),
        UserSkill(id=uuid.uuid4(), user_id=profile.user_id, skill_id=uuid.uuid4(), skill=Skill(id=uuid.uuid4(), name="RAG", normalized_name="rag")),
    ]

    job_vec = embedding_engine.generate_embedding(job.description)
    user_vec = embedding_engine.generate_embedding("Senior AI Engineer with Python, FastAPI, Docker, and RAG")

    match_result = matching_engine.calculate_match(
        job=job,
        job_embedding=job_vec,
        profile=profile,
        preferences=preferences,
        user_skills=user_skills,
        user_embedding=user_vec,
    )

    assert match_result["overall_score"] >= 85.0
    assert match_result["skill_score"] == 100.0
    assert match_result["location_score"] == 100.0
    assert len(match_result["matched_skills"]) == 4
    assert len(match_result["missing_skills"]) == 0
    assert len(match_result["explanation"]["rationale_bullets"]) >= 3


@pytest.mark.asyncio
async def test_match_feed_and_status_api(
    async_client: AsyncClient, test_user: User, auth_headers: dict[str, str], db_session: AsyncSession
) -> None:
    """
    Test match feed retrieval, match detail breakdown, and status updates via API.
    """
    # 1. Seed job
    norm_job = NormalizedJob(
        source="greenhouse",
        source_job_id="job_match_test_01",
        title="Staff AI Engineer",
        company="Anthropic",
        location="San Francisco, CA",
        is_remote=True,
        salary_min=180000.0,
        salary_max=240000.0,
        description="Build state-of-the-art AI systems with Python and PyTorch.",
        skills=["Python", "PyTorch", "FastAPI"],
        job_url="https://anthropic.com/jobs/1",
    )
    job, _ = await job_repo.upsert_normalized_job(db_session, norm_job)
    await db_session.commit()

    # 2. Trigger match recalculation
    recalc_res = await async_client.post("/api/v1/matches/recalculate", headers=auth_headers)
    assert recalc_res.status_code == 200
    assert recalc_res.json()["evaluated_jobs"] >= 1

    # 3. Get match feed
    feed_res = await async_client.get("/api/v1/matches", headers=auth_headers)
    assert feed_res.status_code == 200
    feed_data = feed_res.json()
    assert feed_data["total"] >= 1
    assert feed_data["items"][0]["job"]["title"] == "Staff AI Engineer"

    # 4. Get match detail
    detail_res = await async_client.get(f"/api/v1/matches/{job.id}", headers=auth_headers)
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert detail_data["job_id"] == str(job.id)
    assert "explanation" in detail_data
    assert "rationale_bullets" in detail_data["explanation"]

    # 5. Update match status to 'saved'
    status_res = await async_client.put(
        f"/api/v1/matches/{job.id}/status",
        json={"status": "saved"},
        headers=auth_headers,
    )
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "saved"


@pytest.mark.asyncio
async def test_on_demand_match_detail_creation(
    async_client: AsyncClient, test_user: User, auth_headers: dict[str, str], db_session: AsyncSession
) -> None:
    """
    Verify GET /api/v1/matches/{job_id} creates and returns a match when none existed yet.
    """
    norm_job = NormalizedJob(
        source="ashby",
        source_job_id="ash_ondemand_01",
        title="Backend Engineer",
        company="Linear",
        location="Remote",
        is_remote=True,
        description="Build fast APIs with Python and FastAPI.",
        skills=["Python", "FastAPI"],
        job_url="https://jobs.ashbyhq.com/linear/1",
    )
    job, _ = await job_repo.upsert_normalized_job(db_session, norm_job)
    await db_session.commit()

    detail_res = await async_client.get(f"/api/v1/matches/{job.id}", headers=auth_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["job_id"] == str(job.id)
