import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.job import (
    JobDetailResponse,
    JobFilterParams,
    JobIngestRequest,
    JobIngestSummary,
    JobListResponse,
)
from app.services.job_service import job_service

router = APIRouter()


@router.get(
    "",
    response_model=JobListResponse,
    summary="Search & Filter Discovered Jobs",
    description="Returns paginated job opportunities filtered by search query, company, location, remote preference, and minimum salary.",
)
async def list_jobs(
    query: str | None = Query(None, description="Search keyword in title, company, or description"),
    company: str | None = Query(None, description="Filter by company name"),
    location: str | None = Query(None, description="Filter by location"),
    is_remote: bool | None = Query(None, description="Filter remote jobs"),
    min_salary: float | None = Query(None, description="Minimum annual salary"),
    employment_type: str | None = Query(None, description="Full-time, Contract, etc."),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=500, description="Items per page"),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    filters = JobFilterParams(
        query=query,
        company=company,
        location=location,
        is_remote=is_remote,
        min_salary=min_salary,
        employment_type=employment_type,
        page=page,
        size=size,
    )
    return await job_service.list_jobs(db, filters)


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
    summary="Get Detailed Job Description",
    description="Retrieves full job description, parsed technical skills, salary bounds, and official application URL.",
)
async def get_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> JobDetailResponse:
    job = await job_service.get_job(db, job_id)
    return JobDetailResponse.model_validate(job)


@router.post(
    "/ingest",
    response_model=JobIngestSummary,
    status_code=status.HTTP_200_OK,
    summary="Trigger Job Source Ingestion",
    description="Fetches live postings from an external ATS board token (e.g. Greenhouse, Lever, or Ashby), normalizes, deduplicates, and ingests them into the platform.",
)
async def trigger_ingestion(
    ingest_in: JobIngestRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobIngestSummary:
    return await job_service.ingest_from_source(
        db=db,
        source_name=ingest_in.source_name,
        board_token=ingest_in.board_token,
    )


@router.post(
    "/sync-live-portals",
    status_code=status.HTTP_200_OK,
    summary="Sync Live Jobs Across Online Career Portals",
    description="Asynchronously queries active career portals & ATS APIs, normalizes listings, purges jobs older than 1 month, and stores active listings.",
)
async def sync_live_portals(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await job_service.sync_live_portals(db)


@router.delete(
    "/cleanup-expired",
    status_code=status.HTTP_200_OK,
    summary="Delete Jobs Older Than One Month",
    description="Permanently deletes job listings older than max_age_days (default 30 days / 1 month) along with linked matches and embeddings.",
)
async def cleanup_expired_jobs(
    max_age_days: int = Query(30, ge=1, le=365, description="Max job age in days (default 30 days)"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await job_service.cleanup_expired_jobs(db, max_age_days=max_age_days)

