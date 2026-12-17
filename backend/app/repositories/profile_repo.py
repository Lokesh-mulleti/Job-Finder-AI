import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.profile import UserProfile
from app.repositories.base import BaseRepository
from app.schemas.profile import UserProfileUpdateRequest


class UserProfileRepository(BaseRepository[UserProfile, dict, UserProfileUpdateRequest]):
    def __init__(self) -> None:
        super().__init__(UserProfile)

    async def get_by_user_id(self, db: AsyncSession, user_id: uuid.UUID) -> UserProfile | None:
        result = await db.execute(
            select(UserProfile).where(UserProfile.user_id == user_id)
        )
        return result.scalars().first()


profile_repo = UserProfileRepository()
