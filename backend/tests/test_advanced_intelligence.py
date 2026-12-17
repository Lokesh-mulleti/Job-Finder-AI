import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.job import Job
from app.models.user import User
from app.repositories.job_repo import job_repo
from app.schemas.job import NormalizedJob
from app.services.matching_service import matching_service
from app.workers.tasks.digest_tasks import _generate_daily_digests


@pytest.mark.asyncio
async def test_salary_benchmark_agent(
    async_client: AsyncClient,
    test_user: User,
    auth_headers: dict[str, str],
) -> None:
    """
    Test Agent 5: Salary Benchmark & Negotiation Intelligence.
    """
    res = await async_client.post(
        "/api/v1/ai/salary-insights",
        json={
            "role_title": "Senior AI Engineer",
            "company": "Stripe",
            "location": "San Francisco, CA",
            "years_of_experience": 5.0,
            "skills": ["Python", "FastAPI", "pgvector", "RAG"],
        },
        headers={**auth_headers, "Content-Type": "application/json"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["estimated_base_median"] > 0
    assert data["estimated_base_min"] < data["estimated_base_max"]
    assert len(data["negotiation_leverage_points"]) > 0
    assert len(data["compensation_factors"]) > 0


@pytest.mark.asyncio
async def test_match_feedback_preference_loop(
    async_client: AsyncClient,
    test_user: User,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    """
    Test candidate match feedback loop (recording thumbs up/down and reasons).
    """
    # 1. Seed a job
    job_in = NormalizedJob(
        source="greenhouse",
        source_job_id="feedback_test_job_1",
        title="Senior Distributed Systems Engineer",
        company="Databricks",
        location="Remote",
        is_remote=True,
        description="Building scalable data query engines in Python and Rust.",
        job_url="https://databricks.com/jobs/1",
    )
    job, _ = await job_repo.upsert_normalized_job(db_session, job_in)
    await db_session.commit()

    # 2. Evaluate match
    match = await matching_service.evaluate_single_match(db_session, test_user.id, job.id)
    await db_session.commit()

    # 3. Submit thumbs up feedback
    res = await async_client.post(
        f"/api/v1/matches/{job.id}/feedback",
        json={
            "rating": "thumbs_up",
            "reasons": ["great_fit", "target_tech_stack"],
            "comments": "Exact match for my async backend skills",
        },
        headers=auth_headers,
    )
    assert res.status_code == 200
    feedback_data = res.json()
    assert feedback_data["status"] == "saved"
    assert "updated_at" in feedback_data


@pytest.mark.asyncio
async def test_daily_digest_generation_task(
    db_session: AsyncSession,
    test_user: User,
) -> None:
    """
    Test daily digest batch notification builder for active candidates.
    """
    # Seed high match job
    job_in = NormalizedJob(
        source="greenhouse",
        source_job_id="digest_job_high_match",
        title="Principal AI Architect",
        company="Anthropic",
        location="San Francisco, CA",
        is_remote=True,
        description="Scaling neural reasoning pipelines with Python, FastAPI, and Docker.",
        skills=["Python", "FastAPI", "Docker", "pgvector"],
        job_url="https://anthropic.com/jobs/1",
    )
    job, _ = await job_repo.upsert_normalized_job(db_session, job_in)
    await db_session.commit()

    # Create match
    await matching_service.recalculate_user_matches(db_session, test_user.id)
    await db_session.commit()

    # Execute digest generator
    res = await _generate_daily_digests(db_session)
    assert "digests_sent" in res

