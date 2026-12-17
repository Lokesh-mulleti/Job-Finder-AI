import uuid
from typing import Sequence
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.application import Application
from app.repositories.base import BaseRepository
from app.schemas.application import ApplicationCreateRequest, ApplicationUpdateRequest


class ApplicationRepository(
    BaseRepository[Application, ApplicationCreateRequest, ApplicationUpdateRequest]
):
    def __init__(self) -> None:
        super().__init__(Application)

    async def get_by_id_and_user(
        self, db: AsyncSession, application_id: uuid.UUID, user_id: uuid.UUID
    ) -> Application | None:
        result = await db.execute(
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.id == application_id, Application.user_id == user_id)
        )
        return result.scalars().first()

    async def get_by_user_and_job(
        self, db: AsyncSession, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> Application | None:
        result = await db.execute(
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.user_id == user_id, Application.job_id == job_id)
        )
        return result.scalars().first()

    async def get_user_applications(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Application], int]:
        query = (
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.user_id == user_id)
        )

        if status:
            query = query.where(Application.status == status)

        count_stmt = select(func.count()).select_from(query.subquery())
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one()

        query = query.order_by(Application.updated_at.desc()).offset(skip).limit(limit)
        res = await db.execute(query)
        return res.scalars().all(), total

    async def get_stats_by_user(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> dict[str, int]:
        result = await db.execute(
            select(Application.status, func.count(Application.id))
            .where(Application.user_id == user_id)
            .group_by(Application.status)
        )
        counts = {status: count for status, count in result.all()}
        return counts


application_repo = ApplicationRepository()
