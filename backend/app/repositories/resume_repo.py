import uuid
from typing import Any, Sequence
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.resume import Resume
from app.repositories.base import BaseRepository
from app.schemas.resume import ResumeUpdateRequest


class ResumeRepository(BaseRepository[Resume, dict, ResumeUpdateRequest]):
    def __init__(self) -> None:
        super().__init__(Resume)

    async def get_by_id_and_user(
        self, db: AsyncSession, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> Resume | None:
        result = await db.execute(
            select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id)
        )
        return result.scalars().first()

    async def get_user_resumes(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> Sequence[Resume]:
        result = await db.execute(
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
        return result.scalars().all()

    async def get_primary_resume(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> Resume | None:
        result = await db.execute(
            select(Resume).where(Resume.user_id == user_id, Resume.is_primary.is_(True))
        )
        return result.scalars().first()

    async def set_primary_resume(
        self, db: AsyncSession, user_id: uuid.UUID, resume_id: uuid.UUID
    ) -> Resume | None:
        # 1. Unset all primary flags for user
        await db.execute(
            update(Resume)
            .where(Resume.user_id == user_id)
            .values(is_primary=False)
        )

        # 2. Set primary flag on selected resume
        target = await self.get_by_id_and_user(db, resume_id, user_id)
        if target:
            target.is_primary = True
            db.add(target)
            await db.flush()
            await db.refresh(target)
        return target

    async def create_resume(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        file_name: str,
        file_path: str,
        file_type: str,
        raw_text: str,
        parsed_content: dict[str, Any],
        is_primary: bool = False,
    ) -> Resume:
        if is_primary:
            await db.execute(
                update(Resume)
                .where(Resume.user_id == user_id)
                .values(is_primary=False)
            )

        resume = Resume(
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_type=file_type,
            raw_text=raw_text,
            parsed_content=parsed_content,
            is_primary=is_primary,
        )
        db.add(resume)
        await db.flush()
        await db.refresh(resume)
        return resume


resume_repo = ResumeRepository()
