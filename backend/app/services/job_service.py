import time
import uuid
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundError
from app.core.logging import logger
from app.models.job import Job
from app.repositories.job_repo import job_repo
from app.schemas.job import (
    JobFilterParams,
    JobIngestSummary,
    JobListResponse,
    JobResponse,
    NormalizedJob,
)
from app.sources import get_job_source


class JobService:
    """
    Coordinates external job source crawling, normalization, deduplication, search filtering, and job intelligence queries.
    """

    async def ingest_from_source(
        self, db: AsyncSession, source_name: str, board_token: str
    ) -> JobIngestSummary:
        start_time = time.perf_counter()
        source = get_job_source(source_name)

        # 1. Fetch raw listings from provider
        logger.info(f"Initiating job ingestion from {source_name} ({board_token})...")
        raw_jobs = await source.fetch_jobs(board_token)
        fetched_count = len(raw_jobs)
        logger.info(f"Fetched {fetched_count} raw listings from {source_name}")

        inserted_count = 0
        updated_count = 0
        skipped_count = 0

        # 2. Process and normalize each job
        for raw_job in raw_jobs:
            try:
                normalized: NormalizedJob = source.normalize_job(
                    raw_job=raw_job, company=board_token
                )
                _, is_new = await job_repo.upsert_normalized_job(db, normalized)
                if is_new:
                    inserted_count += 1
                else:
                    updated_count += 1
            except Exception as exc:
                logger.warning(
                    f"Error normalizing job payload from {source_name}: {str(exc)}"
                )
                skipped_count += 1

        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            f"Ingestion completed: {inserted_count} new, {updated_count} updated, {skipped_count} skipped in {duration_ms:.2f}ms"
        )

        return JobIngestSummary(
            source=source_name,
            board_token=board_token,
            fetched=fetched_count,
            inserted=inserted_count,
            updated=updated_count,
            skipped=skipped_count,
            duration_ms=round(duration_ms, 2),
        )

    async def list_jobs(
        self, db: AsyncSession, filters: JobFilterParams
    ) -> JobListResponse:
        jobs, total = await job_repo.search_jobs(db, filters)
        total_pages = (total + filters.size - 1) // filters.size if total > 0 else 1

        return JobListResponse(
            items=[JobResponse.model_validate(j) for j in jobs],
            total=total,
            page=filters.page,
            size=filters.size,
            total_pages=total_pages,
        )

    async def get_job(self, db: AsyncSession, job_id: uuid.UUID) -> Job:
        job = await job_repo.get(db, job_id)
        if not job:
            raise NotFoundError("Job opportunity not found")
        return job

    async def sync_live_portals(self, db: AsyncSession, force_refresh: bool = True) -> dict[str, Any]:
        """Fetches live job listings from active online portal APIs and upserts into database."""
        from app.sources.live_aggregator import live_portal_aggregator

        start_time = time.perf_counter()
        live_jobs = await live_portal_aggregator.fetch_all_live_portals(force_refresh=force_refresh)
        
        inserted, updated = await job_repo.bulk_upsert_normalized_jobs(db, live_jobs)

        # Automatically purge expired jobs older than 1 month (30 days)
        deleted_expired = await job_repo.delete_expired_jobs(db, max_age_days=30)

        duration_ms = (time.perf_counter() - start_time) * 1000
        return {
            "status": "success",
            "total_fetched": len(live_jobs),
            "inserted": inserted,
            "updated": updated,
            "expired_purged": deleted_expired,
            "expired_deleted": deleted_expired,
            "duration_ms": round(duration_ms, 2),
        }

    async def cleanup_expired_jobs(self, db: AsyncSession, max_age_days: int = 30) -> dict[str, Any]:
        """Manually purge expired jobs older than max_age_days (default 30 days / 1 month)."""
        deleted_count = await job_repo.delete_expired_jobs(db, max_age_days=max_age_days)
        return {
            "status": "success",
            "deleted_count": deleted_count,
            "deleted_jobs": deleted_count,
            "max_age_days": max_age_days,
            "message": f"Successfully deleted {deleted_count} stale jobs older than {max_age_days} days (1 month).",
        }


job_service = JobService()
