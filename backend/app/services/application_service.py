import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AppException, NotFoundError
from app.models.application import Application
from app.repositories.application_repo import application_repo
from app.repositories.job_repo import job_repo
from app.schemas.application import (
    ApplicationCreateRequest,
    ApplicationDetailResponse,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationStatsResponse,
    ApplicationUpdateRequest,
)


class ApplicationService:
    """
    Candidate application lifecycle tracker, Kanban analytics engine, and official apply URL redirector.
    """

    async def create_application(
        self, db: AsyncSession, user_id: uuid.UUID, request: ApplicationCreateRequest
    ) -> Application:
        # 1. Verify job exists
        job = await job_repo.get(db, request.job_id)
        if not job:
            raise NotFoundError("Target job opportunity not found")

        # 2. Check if application already exists for this job
        existing = await application_repo.get_by_user_and_job(db, user_id, request.job_id)
        if existing:
            # Seamlessly update stage to requested status (e.g. from saved to applied)
            existing.status = request.status
            if request.status == "applied" and not existing.applied_at:
                existing.applied_at = datetime.now(timezone.utc)
            if request.notes:
                existing.notes = request.notes
            if request.application_url:
                existing.application_url = request.application_url
            await db.flush()
            await db.refresh(existing)
            return await application_repo.get_by_id_and_user(db, existing.id, user_id)  # type: ignore

        # 3. Create application
        now = datetime.now(timezone.utc)
        app_url = request.application_url or job.job_url
        applied_at = now if request.status == "applied" else None

        application = Application(
            user_id=user_id,
            job_id=request.job_id,
            resume_version_id=request.resume_version_id,
            status=request.status,
            application_url=app_url,
            applied_at=applied_at,
            notes=request.notes,
        )
        db.add(application)
        await db.flush()
        await db.refresh(application)
        return await application_repo.get_by_id_and_user(db, application.id, user_id)  # type: ignore

    async def update_application(
        self,
        db: AsyncSession,
        application_id: uuid.UUID,
        user_id: uuid.UUID,
        request: ApplicationUpdateRequest,
    ) -> Application:
        application = await application_repo.get_by_id_and_user(db, application_id, user_id)
        if not application:
            raise NotFoundError("Application not found")

        if request.status is not None:
            if request.status == "applied" and application.status != "applied":
                application.applied_at = datetime.now(timezone.utc)
            application.status = request.status

        if request.resume_version_id is not None:
            application.resume_version_id = request.resume_version_id

        if request.notes is not None:
            application.notes = request.notes

        if request.applied_at is not None:
            application.applied_at = request.applied_at

        db.add(application)
        await db.flush()
        await db.refresh(application)
        return application

    async def list_applications(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        status: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> ApplicationListResponse:
        skip = (page - 1) * size
        items, total = await application_repo.get_user_applications(
            db, user_id, status=status, skip=skip, limit=size
        )
        total_pages = (total + size - 1) // size if total > 0 else 1

        return ApplicationListResponse(
            items=[ApplicationResponse.model_validate(a) for a in items],
            total=total,
            page=page,
            size=size,
            total_pages=total_pages,
        )

    async def get_application(
        self, db: AsyncSession, application_id: uuid.UUID, user_id: uuid.UUID
    ) -> Application:
        application = await application_repo.get_by_id_and_user(db, application_id, user_id)
        if not application:
            raise NotFoundError("Application not found")
        return application

    async def get_stats(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> ApplicationStatsResponse:
        counts = await application_repo.get_stats_by_user(db, user_id)
        saved = counts.get("saved", 0)
        preparing = counts.get("preparing", 0)
        applied = counts.get("applied", 0)
        interview = counts.get("interview", 0)
        offer = counts.get("offer", 0)
        rejected = counts.get("rejected", 0)
        withdrawn = counts.get("withdrawn", 0)

        total = sum(counts.values())
        total_active_pipeline = applied + interview + offer
        conversion_rate = (
            ((interview + offer) / applied * 100.0) if applied > 0 else 0.0
        )

        return ApplicationStatsResponse(
            total_applications=total,
            saved=saved,
            preparing=preparing,
            applied=applied,
            interview=interview,
            offer=offer,
            rejected=rejected,
            withdrawn=withdrawn,
            conversion_rate_pct=round(conversion_rate, 1),
        )

    async def delete_application(
        self, db: AsyncSession, application_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        application = await application_repo.get_by_id_and_user(db, application_id, user_id)
        if not application:
            raise NotFoundError("Application not found")
        await application_repo.delete(db, id=application_id)


application_service = ApplicationService()
