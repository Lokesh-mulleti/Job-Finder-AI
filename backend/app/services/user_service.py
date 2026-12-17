import uuid
from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ConflictError, NotFoundError
from app.models.preference import JobPreference
from app.models.profile import UserProfile
from app.models.skill import UserSkill
from app.models.user import User
from app.repositories.preference_repo import preference_repo
from app.repositories.profile_repo import profile_repo
from app.repositories.skill_repo import skill_repo
from app.repositories.user_repo import user_repo
from app.schemas.preference import JobPreferenceUpdateRequest
from app.schemas.profile import UserProfileUpdateRequest
from app.schemas.skill import UserSkillCreateRequest
from app.schemas.user import UserUpdateRequest


class UserService:
    """
    Candidate User Service managing profile attributes, preferences, and verified skills.
    """

    async def get_user_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> User:
        user = await user_repo.get(db, user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    async def get_user_details(self, db: AsyncSession, user_id: uuid.UUID) -> User:
        user = await user_repo.get_with_details(db, user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    async def update_user(
        self, db: AsyncSession, user_id: uuid.UUID, user_in: UserUpdateRequest
    ) -> User:
        user = await self.get_user_by_id(db, user_id)
        if user_in.email and user_in.email.lower() != user.email:
            existing = await user_repo.get_by_email(db, user_in.email)
            if existing and existing.id != user.id:
                raise ConflictError("Email is already in use by another account")
            user.email = user_in.email.lower().strip()

        if user_in.full_name:
            user.full_name = user_in.full_name.strip()

        await db.flush()
        await db.refresh(user)
        return user

    async def get_profile(self, db: AsyncSession, user_id: uuid.UUID) -> UserProfile:
        profile = await profile_repo.get_by_user_id(db, user_id)
        if not profile:
            profile = await profile_repo.create(db, obj_in={"user_id": user_id})
        return profile

    async def update_profile(
        self, db: AsyncSession, user_id: uuid.UUID, profile_in: UserProfileUpdateRequest
    ) -> UserProfile:
        profile = await self.get_profile(db, user_id)
        return await profile_repo.update(db, db_obj=profile, obj_in=profile_in)

    async def get_preferences(self, db: AsyncSession, user_id: uuid.UUID) -> JobPreference:
        prefs = await preference_repo.get_by_user_id(db, user_id)
        if not prefs:
            prefs = await preference_repo.create(db, obj_in={"user_id": user_id})
        return prefs

    async def update_preferences(
        self, db: AsyncSession, user_id: uuid.UUID, prefs_in: JobPreferenceUpdateRequest
    ) -> JobPreference:
        prefs = await self.get_preferences(db, user_id)
        return await preference_repo.update(db, db_obj=prefs, obj_in=prefs_in)

    async def get_user_skills(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> Sequence[UserSkill]:
        return await skill_repo.get_user_skills(db, user_id)

    async def add_user_skill(
        self, db: AsyncSession, user_id: uuid.UUID, skill_in: UserSkillCreateRequest
    ) -> UserSkill:
        skill = await skill_repo.get_or_create_skill(
            db, name=skill_in.skill_name, category=skill_in.category
        )
        return await skill_repo.add_skill_to_user(
            db,
            user_id=user_id,
            skill=skill,
            proficiency=skill_in.proficiency,
            years_of_experience=skill_in.years_of_experience,
        )

    async def remove_user_skill(
        self, db: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID
    ) -> None:
        deleted = await skill_repo.remove_user_skill(db, user_id, skill_id)
        if not deleted:
            raise NotFoundError("Skill not attached to user profile")


user_service = UserService()
