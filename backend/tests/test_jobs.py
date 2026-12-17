from unittest.mock import AsyncMock, patch
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.job_repo import job_repo
from app.schemas.job import NormalizedJob
from app.services.deduplication import deduplication_engine
from app.sources.greenhouse import GreenhouseJobSource
from app.sources.lever import LeverJobSource


def test_greenhouse_job_normalization() -> None:
    """
    Test Greenhouse job normalization, HTML stripping, salary parsing, and skill extraction.
    """
    source = GreenhouseJobSource()
    raw_greenhouse_job = {
        "id": 987654,
        "title": "Senior AI / Backend Engineer",
        "location": {"name": "San Francisco, CA (Remote Friendly)"},
        "content": """
            <div>
                <p>We are seeking a Senior AI Engineer to scale our autonomous agents.</p>
                <h3>Requirements:</h3>
                <ul>
                    <li>5+ years of experience with Python, FastAPI, and PostgreSQL.</li>
                    <li>Experience building RAG pipelines, pgvector, and Docker containers.</li>
                </ul>
                <p>Salary Range: $150,000 - $190,000 per year.</p>
            </div>
        """,
        "absolute_url": "https://boards.greenhouse.io/stripe/jobs/987654",
        "updated_at": "2026-08-30T14:30:00Z",
    }

    normalized = source.normalize_job(raw_greenhouse_job, company="stripe")

    assert normalized.source == "greenhouse"
    assert normalized.source_job_id == "987654"
    assert normalized.title == "Senior AI / Backend Engineer"
    assert normalized.company == "Stripe"
    assert normalized.is_remote is True
    assert normalized.salary_min == 150000.0
    assert normalized.salary_max == 190000.0
    assert "Python" in normalized.skills
    assert "FastAPI" in normalized.skills
    assert "PostgreSQL" in normalized.skills
    assert "Docker" in normalized.skills
    assert "RAG" in normalized.skills
    assert "pgvector" in normalized.skills
    assert "<p>" not in normalized.description


def test_lever_job_normalization() -> None:
    """
    Test Lever job normalization and category extraction.
    """
    source = LeverJobSource()
    raw_lever_job = {
        "id": "abc-123-def",
        "text": "Machine Learning Engineer",
        "categories": {
            "location": "Remote",
            "team": "AI Platform",
            "commitment": "Full-time",
        },
        "descriptionPlain": "Build PyTorch models and FastAPI services. Salary: $160k - $200k.",
        "hostedUrl": "https://jobs.lever.co/figma/abc-123-def",
        "createdAt": 1724900000000,
    }

    normalized = source.normalize_job(raw_lever_job, company="figma")

    assert normalized.source == "lever"
    assert normalized.source_job_id == "abc-123-def"
    assert normalized.title == "Machine Learning Engineer"
    assert normalized.company == "Figma"
    assert normalized.is_remote is True
    assert normalized.employment_type == "Full-time"
    assert normalized.salary_min == 160000.0
    assert normalized.salary_max == 200000.0
    assert "PyTorch" in normalized.skills
    assert "FastAPI" in normalized.skills


@pytest.mark.asyncio
async def test_deduplication_engine(db_session: AsyncSession) -> None:
    """
    Test that re-ingesting the exact same job updates last_seen_at rather than creating a duplicate row.
    """
    job_payload = NormalizedJob(
        source="greenhouse",
        source_job_id="job_001",
        title="AI Engineer",
        company="Stripe",
        location="Remote",
        is_remote=True,
        description="Build LLM applications.",
        skills=["Python", "FastAPI"],
        job_url="https://boards.greenhouse.io/stripe/jobs/job_001",
    )

    # 1. First insert
    job1, is_new1 = await job_repo.upsert_normalized_job(db_session, job_payload)
    assert is_new1 is True
    first_seen = job1.first_seen_at

    # 2. Second insert with updated description
    job_payload.description = "Updated description with RAG."
    job2, is_new2 = await job_repo.upsert_normalized_job(db_session, job_payload)
    assert is_new2 is False
    assert job2.id == job1.id
    assert job2.first_seen_at == first_seen
    assert job2.description == "Updated description with RAG."


@pytest.mark.asyncio
async def test_job_search_and_filtering(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    """
    Test querying and filtering jobs via GET /api/v1/jobs.
    """
    # Seed 2 test jobs
    j1 = NormalizedJob(
        source="greenhouse",
        source_job_id="seed_001",
        title="Principal AI Architect",
        company="Stripe",
        location="San Francisco, CA",
        is_remote=False,
        salary_min=200000.0,
        salary_max=260000.0,
        description="Lead AI systems.",
        skills=["Python", "PyTorch"],
        job_url="https://stripe.com/jobs/1",
    )
    j2 = NormalizedJob(
        source="lever",
        source_job_id="seed_002",
        title="Frontend Engineer",
        company="Figma",
        location="Remote",
        is_remote=True,
        salary_min=140000.0,
        salary_max=180000.0,
        description="React and TypeScript.",
        skills=["React", "TypeScript"],
        job_url="https://figma.com/jobs/2",
    )
    await job_repo.upsert_normalized_job(db_session, j1)
    await job_repo.upsert_normalized_job(db_session, j2)
    await db_session.commit()

    # 1. Query by search term
    res = await async_client.get("/api/v1/jobs?query=Architect")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Principal AI Architect"

    # 2. Query by remote filter
    res_remote = await async_client.get("/api/v1/jobs?is_remote=true")
    assert res_remote.status_code == 200
    assert res_remote.json()["total"] == 1
    assert res_remote.json()["items"][0]["company"] == "Figma"

    # 3. Query by minimum salary
    res_sal = await async_client.get("/api/v1/jobs?min_salary=190000")
    assert res_sal.status_code == 200
    assert res_sal.json()["total"] == 1
    assert res_sal.json()["items"][0]["company"] == "Stripe"


@pytest.mark.asyncio
async def test_job_ingest_requires_auth(async_client: AsyncClient) -> None:
    """Test mutating job ingestion & cleanup endpoints reject unauthenticated callers."""
    res_ingest = await async_client.post(
        "/api/v1/jobs/ingest",
        json={"source_name": "greenhouse", "board_token": "testco"},
    )
    assert res_ingest.status_code == 401

    res_cleanup = await async_client.delete("/api/v1/jobs/cleanup-expired?max_age_days=30")
    assert res_cleanup.status_code == 401


@pytest.mark.asyncio
async def test_job_ingest_endpoint_with_mock(
    async_client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    """
    Test POST /api/v1/jobs/ingest endpoint with mock fetch.
    """
    mock_raw_jobs = [
        {
            "id": 111222,
            "title": "Staff AI Engineer",
            "location": {"name": "Remote"},
            "content": "<p>FastAPI and Docker expert needed. $160k - $210k.</p>",
            "absolute_url": "https://boards.greenhouse.io/testco/jobs/111222",
            "updated_at": "2026-08-30T10:00:00Z",
        }
    ]

    with patch.object(
        GreenhouseJobSource, "fetch_jobs", new_callable=AsyncMock
    ) as mock_fetch:
        mock_fetch.return_value = mock_raw_jobs

        response = await async_client.post(
            "/api/v1/jobs/ingest",
            json={"source_name": "greenhouse", "board_token": "testco"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        summary = response.json()
        assert summary["source"] == "greenhouse"
        assert summary["board_token"] == "testco"
        assert summary["fetched"] == 1
        assert summary["inserted"] == 1
