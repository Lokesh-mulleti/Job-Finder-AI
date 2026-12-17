import uuid
from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.skill import Skill, UserSkill
from app.repositories.base import BaseRepository


class SkillRepository(BaseRepository[Skill, dict, dict]):
    def __init__(self) -> None:
        super().__init__(Skill)

    async def get_or_create_skill(
        self, db: AsyncSession, name: str, category: str = "General"
    ) -> Skill:
        normalized = name.lower().strip()
        result = await db.execute(
            select(Skill).where(Skill.normalized_name == normalized)
        )
        skill = result.scalars().first()
        if not skill:
            skill = Skill(name=name.strip(), normalized_name=normalized, category=category)
            db.add(skill)
            await db.flush()
            await db.refresh(skill)
        return skill

    async def get_user_skills(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> Sequence[UserSkill]:
        result = await db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == user_id)
        )
        return result.scalars().all()

    async def get_user_skill_by_skill_id(
        self, db: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID
    ) -> UserSkill | None:
        result = await db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == user_id, UserSkill.skill_id == skill_id)
        )
        return result.scalars().first()

    async def add_skill_to_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        skill: Skill,
        proficiency: str = "intermediate",
        years_of_experience: float = 1.0,
    ) -> UserSkill:
        user_skill = await self.get_user_skill_by_skill_id(db, user_id, skill.id)
        if user_skill:
            user_skill.proficiency = proficiency
            user_skill.years_of_experience = years_of_experience
        else:
            user_skill = UserSkill(
                user_id=user_id,
                skill_id=skill.id,
                proficiency=proficiency,
                years_of_experience=years_of_experience,
                is_verified=True,
            )
            db.add(user_skill)
        await db.flush()
        # Ensure skill relation is loaded
        user_skill.skill = skill
        return user_skill

    async def remove_user_skill(
        self, db: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID
    ) -> bool:
        user_skill = await self.get_user_skill_by_skill_id(db, user_id, skill_id)
        if user_skill:
            await db.delete(user_skill)
            await db.flush()
            return True
        return False


skill_repo = SkillRepository()
