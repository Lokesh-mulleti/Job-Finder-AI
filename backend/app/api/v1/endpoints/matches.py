import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.match import (
    JobMatchDetailResponse,
    JobMatchResponse,
    MatchFeedbackRequest,
    MatchFeedbackResponse,
    MatchListResponse,
    MatchStatusUpdateRequest,
    RecalculateMatchResponse,
)
from app.services.matching_service import matching_service

router = APIRouter()


@router.get(
    "",
    response_model=MatchListResponse,
    summary="Get Matched Opportunities Feed",
    description="Returns ranked job matches for the authenticated candidate, sorted by overall compatibility score.",
)
async def get_match_feed(
    min_score: float | None = Query(None, description="Minimum overall match score filter"),
    status_filter: str | None = Query(None, alias="status", description="Filter by status (unseen, viewed, saved, dismissed)"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> MatchListResponse:
    return await matching_service.get_user_match_feed(
        db=db,
        user_id=current_user.id,
        min_score=min_score,
        status=status_filter,
        page=page,
        size=size,
    )


@router.get(
    "/{job_id}",
    response_model=JobMatchDetailResponse,
    summary="Get Match Compatibility Analysis",
    description="Returns full score breakdown (skills, semantic, experience, location, preference, freshness) and explainable recommendation bullets.",
)
async def get_match_detail(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobMatchDetailResponse:
    return await matching_service.get_match_detail(
        db=db,
        user_id=current_user.id,
        job_id=job_id,
    )


@router.put(
    "/{job_id}/status",
    response_model=JobMatchResponse,
    summary="Update Match Interaction Status",
    description="Updates match status to 'viewed', 'saved', or 'dismissed'.",
)
async def update_match_status(
    job_id: uuid.UUID,
    status_in: MatchStatusUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobMatchResponse:
    return await matching_service.update_status(
        db=db,
        user_id=current_user.id,
        job_id=job_id,
        new_status=status_in.status,
    )


@router.post(
    "/{job_id}/feedback",
    response_model=MatchFeedbackResponse,
    summary="Record Candidate Match Feedback",
    description="Logs candidate feedback (thumbs up/down, reasons) into the preference learning loop.",
)
async def record_match_feedback(
    job_id: uuid.UUID,
    feedback: MatchFeedbackRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> MatchFeedbackResponse:
    return await matching_service.record_match_feedback(
        db=db,
        user_id=current_user.id,
        job_id=job_id,
        feedback=feedback,
    )


@router.post(
    "/recalculate",
    response_model=RecalculateMatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Recalculate Candidate Matches",
    description="Triggers full re-evaluation of all active jobs against the candidate's latest profile and verified skills.",
)
async def recalculate_matches(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> RecalculateMatchResponse:
    return await matching_service.recalculate_user_matches(
        db=db,
        user_id=current_user.id,
    )
