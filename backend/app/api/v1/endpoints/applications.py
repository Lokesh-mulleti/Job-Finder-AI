import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.application import (
    ApplicationCreateRequest,
    ApplicationDetailResponse,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationStatsResponse,
    ApplicationUpdateRequest,
)
from app.services.application_service import application_service

router = APIRouter()


@router.get(
    "",
    response_model=ApplicationListResponse,
    summary="List Tracked Applications",
    description="Returns candidate applications with filtering by stage (saved, preparing, applied, interview, offer, rejected, withdrawn).",
)
async def list_applications(
    stage: str | None = Query(None, alias="status", description="Filter by status"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationListResponse:
    return await application_service.list_applications(
        db, current_user.id, status=stage, page=page, size=size
    )


@router.get(
    "/stats",
    response_model=ApplicationStatsResponse,
    summary="Get Application Pipeline Analytics",
    description="Returns aggregate counts across all Kanban stages and calculates candidate interview conversion rate.",
)
async def get_application_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationStatsResponse:
    return await application_service.get_stats(db, current_user.id)


@router.get(
    "/{application_id}",
    response_model=ApplicationDetailResponse,
    summary="Get Application Details",
)
async def get_application(
    application_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationDetailResponse:
    app = await application_service.get_application(db, application_id, current_user.id)
    return ApplicationDetailResponse.model_validate(app)


@router.post(
    "",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Track New Job Application",
    description="Creates a new tracked application record linked to a discovered job posting.",
)
async def create_application(
    request: ApplicationCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationResponse:
    app = await application_service.create_application(db, current_user.id, request)
    return ApplicationResponse.model_validate(app)


@router.put(
    "/{application_id}",
    response_model=ApplicationResponse,
    summary="Update Application Stage & Notes",
    description="Updates Kanban stage (e.g. moving from applied to interview or offer), custom notes, and interview timestamps.",
)
async def update_application(
    application_id: uuid.UUID,
    request: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationResponse:
    updated = await application_service.update_application(
        db, application_id, current_user.id, request
    )
    return ApplicationResponse.model_validate(updated)


@router.delete(
    "/{application_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Tracked Application",
)
async def delete_application(
    application_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await application_service.delete_application(db, application_id, current_user.id)
