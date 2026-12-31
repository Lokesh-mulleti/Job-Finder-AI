import uuid
from datetime import datetime, timezone
from typing import Sequence
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification, dict, dict]):
    def __init__(self) -> None:
        super().__init__(Notification)

    async def get_user_notifications(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        unread_only: bool = False,
        priority: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)

        if unread_only:
            query = query.where(Notification.status != "read")

        if priority:
            query = query.where(Notification.priority == priority)

        count_stmt = select(func.count()).select_from(query.subquery())
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one()

        query = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit)
        res = await db.execute(query)
        notifications = res.scalars().all()
        return notifications, total

    async def get_unread_count(self, db: AsyncSession, user_id: uuid.UUID) -> int:
        query = select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id,
            Notification.status != "read",
        )
        res = await db.execute(query)
        return res.scalar_one()

    async def mark_as_read(
        self, db: AsyncSession, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> Notification | None:
        result = await db.execute(
            select(Notification).where(
                Notification.id == notification_id, Notification.user_id == user_id
            )
        )
        notif = result.scalars().first()
        if notif:
            notif.status = "read"
            notif.read_at = datetime.now(timezone.utc)
            db.add(notif)
            await db.flush()
            await db.refresh(notif)
        return notif

    async def mark_all_as_read(self, db: AsyncSession, user_id: uuid.UUID) -> int:
        now = datetime.now(timezone.utc)
        stmt = (
            update(Notification)
            .where(Notification.user_id == user_id, Notification.status != "read")
            .values(status="read", read_at=now)
        )
        res = await db.execute(stmt)
        return int(getattr(res, "rowcount", 0) or 0)

    async def create_notification(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        title: str,
        message: str,
        notif_type: str = "instant_match",
        priority: str = "normal",
        job_id: uuid.UUID | None = None,
        payload: dict | None = None,
    ) -> Notification:
        now = datetime.now(timezone.utc)
        notif = Notification(
            user_id=user_id,
            job_id=job_id,
            type=notif_type,
            title=title,
            message=message,
            priority=priority,
            status="delivered",
            payload=payload or {},
            sent_at=now,
        )
        db.add(notif)
        await db.flush()
        await db.refresh(notif)
        return notif


notification_repo = NotificationRepository()
