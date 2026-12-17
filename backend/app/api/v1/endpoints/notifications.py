import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)
from app.services.notification_service import notification_service

router = APIRouter()


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="Get User Notifications",
    description="Returns paginated notifications with filters for unread items and priority levels.",
)
async def get_notifications(
    unread_only: bool = Query(False, description="Filter only unread notifications"),
    priority: str | None = Query(None, description="Filter by priority (critical, high, normal, low)"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    return await notification_service.get_user_notifications(
        db, current_user.id, unread_only=unread_only, priority=priority, page=page, size=size
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="Get Unread Notification Count",
    description="Returns the total number of unread alerts for notification badge counters.",
)
async def get_unread_count(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountResponse:
    return await notification_service.get_unread_count(db, current_user.id)


@router.put(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    summary="Mark Notification as Read",
)
async def mark_as_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    return await notification_service.mark_as_read(db, notification_id, current_user.id)


@router.put(
    "/read-all",
    summary="Mark All Notifications as Read",
)
async def mark_all_as_read(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    updated_count = await notification_service.mark_all_as_read(db, current_user.id)
    return {"updated": updated_count}


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Notification",
)
async def delete_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await notification_service.delete_notification(db, notification_id, current_user.id)
