import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.preference import JobPreference
from app.repositories.base import BaseRepository
from app.schemas.preference import JobPreferenceUpdateRequest


class JobPreferenceRepository(BaseRepository[JobPreference, dict, JobPreferenceUpdateRequest]):
    def __init__(self) -> None:
        super().__init__(JobPreference)

    async def get_by_user_id(self, db: AsyncSession, user_id: uuid.UUID) -> JobPreference | None:
        result = await db.execute(
            select(JobPreference).where(JobPreference.user_id == user_id)
        )
        return result.scalars().first()


preference_repo = JobPreferenceRepository()
