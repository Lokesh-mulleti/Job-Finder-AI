import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundError
from app.core.logging import logger
from app.models.notification import Notification
from app.repositories.notification_repo import notification_repo
from app.schemas.notification import (
    NotificationCreateRequest,
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)


class NotificationService:
    """
    Coordinates multi-channel notification routing, in-app notification center state,
    and priority badge accounting.
    """

    async def send_notification(
        self, db: AsyncSession, request: NotificationCreateRequest
    ) -> Notification:
        logger.info(
            f"Dispatching notification to user {request.user_id}: '{request.title}' [{request.priority}]"
        )
        notif = await notification_repo.create_notification(
            db=db,
            user_id=request.user_id,
            title=request.title,
            message=request.message,
            notif_type=request.type,
            priority=request.priority,
            job_id=request.job_id,
            payload=request.payload,
        )
        return notif

    async def get_user_notifications(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        unread_only: bool = False,
        priority: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> NotificationListResponse:
        skip = (page - 1) * size
        items, total = await notification_repo.get_user_notifications(
            db, user_id, unread_only=unread_only, priority=priority, skip=skip, limit=size
        )
        unread_count = await notification_repo.get_unread_count(db, user_id)
        total_pages = (total + size - 1) // size if total > 0 else 1

        return NotificationListResponse(
            items=[NotificationResponse.model_validate(n) for n in items],
            total=total,
            unread_count=unread_count,
            page=page,
            size=size,
            total_pages=total_pages,
        )

    async def get_unread_count(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> UnreadCountResponse:
        count = await notification_repo.get_unread_count(db, user_id)
        return UnreadCountResponse(unread_count=count)

    async def mark_as_read(
        self, db: AsyncSession, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> NotificationResponse:
        notif = await notification_repo.mark_as_read(db, notification_id, user_id)
        if not notif:
            raise NotFoundError("Notification not found")
        return NotificationResponse.model_validate(notif)

    async def mark_all_as_read(self, db: AsyncSession, user_id: uuid.UUID) -> int:
        return await notification_repo.mark_all_as_read(db, user_id)

    async def delete_notification(
        self, db: AsyncSession, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        notif = await notification_repo.get(db, notification_id)
        if not notif or notif.user_id != user_id:
            raise NotFoundError("Notification not found")
        await notification_repo.delete(db, id=notification_id)


notification_service = NotificationService()
