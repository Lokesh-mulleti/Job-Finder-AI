import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.preference import JobPreference
from app.models.profile import UserProfile
from app.models.skill import UserSkill
from app.models.user import User
from app.repositories.base import BaseRepository
from app.schemas.user import UserUpdateRequest


class UserRepository(BaseRepository[User, dict, UserUpdateRequest]):
    def __init__(self) -> None:
        super().__init__(User)

    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        result = await db.execute(
            select(User).where(User.email == email.lower().strip())
        )
        return result.scalars().first()

    async def get_with_details(self, db: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await db.execute(
            select(User)
            .options(
                selectinload(User.profile),
                selectinload(User.preferences),
                selectinload(User.skills).selectinload(UserSkill.skill),
            )
            .where(User.id == user_id)
        )
        return result.scalars().first()

    async def create_user_with_defaults(
        self, db: AsyncSession, email: str, hashed_password: str, full_name: str
    ) -> User:
        user = User(
            email=email.lower().strip(),
            hashed_password=hashed_password,
            full_name=full_name.strip(),
            is_active=True,
            is_verified=False,
        )
        db.add(user)
        await db.flush()

        # Initialize default user profile
        profile = UserProfile(
            user_id=user.id,
            headline=None,
            summary=None,
            location=None,
            years_of_experience=0.0,
        )
        db.add(profile)

        # Initialize default job preferences
        preference = JobPreference(
            user_id=user.id,
            minimum_match_score=75.0,
            instant_alert_threshold=90.0,
            preferred_locations=[],
            preferred_roles=[],
            remote_preference="any",
            employment_types=["Full-time"],
            notification_enabled=True,
            daily_digest_enabled=True,
        )
        db.add(preference)

        await db.flush()
        await db.refresh(user)
        return user


user_repo = UserRepository()
