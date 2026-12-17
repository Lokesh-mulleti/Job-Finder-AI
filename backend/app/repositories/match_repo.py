import uuid
from typing import Sequence
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.match import JobMatch
from app.repositories.base import BaseRepository


class MatchRepository(BaseRepository[JobMatch, dict, dict]):
    def __init__(self) -> None:
        super().__init__(JobMatch)

    async def get_by_user_and_job(
        self, db: AsyncSession, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> JobMatch | None:
        result = await db.execute(
            select(JobMatch)
            .options(selectinload(JobMatch.job))
            .where(JobMatch.user_id == user_id, JobMatch.job_id == job_id)
        )
        return result.scalars().first()

    async def get_user_matches(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        min_score: float | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[JobMatch], int]:
        query = select(JobMatch).options(selectinload(JobMatch.job)).where(JobMatch.user_id == user_id)

        if min_score is not None:
            query = query.where(JobMatch.overall_score >= min_score)

        if status:
            query = query.where(JobMatch.status == status)

        count_stmt = select(func.count()).select_from(query.subquery())
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one()

        query = query.order_by(JobMatch.overall_score.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        matches = result.scalars().all()
        return matches, total

    async def upsert_match(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        match_data: dict,
    ) -> JobMatch:
        existing = await self.get_by_user_and_job(db, user_id, job_id)

        if existing:
            for k, v in match_data.items():
                setattr(existing, k, v)
            db.add(existing)
            await db.flush()
            await db.refresh(existing)
            return existing
        else:
            new_match = JobMatch(
                user_id=user_id,
                job_id=job_id,
                overall_score=match_data["overall_score"],
                skill_score=match_data["skill_score"],
                semantic_score=match_data["semantic_score"],
                experience_score=match_data["experience_score"],
                location_score=match_data["location_score"],
                preference_score=match_data["preference_score"],
                freshness_score=match_data["freshness_score"],
                matched_skills=match_data["matched_skills"],
                missing_skills=match_data["missing_skills"],
                explanation=match_data["explanation"],
                status="unseen",
            )
            db.add(new_match)
            await db.flush()
            await db.refresh(new_match)
            return new_match

    async def bulk_upsert_matches(
        self, db: AsyncSession, match_records: list[dict]
    ) -> int:
        """Batch upserts job matches using PostgreSQL pg_insert and micro-batches."""
        if not match_records:
            return 0

        from datetime import datetime, timezone
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        chunk_size = 50
        inserted_total = 0
        now = datetime.now(timezone.utc)

        for i in range(0, len(match_records), chunk_size):
            chunk = match_records[i : i + chunk_size]
            for row in chunk:
                if "id" not in row:
                    row["id"] = uuid.uuid4()
                if "created_at" not in row:
                    row["created_at"] = now
                if "updated_at" not in row:
                    row["updated_at"] = now
                if "status" not in row:
                    row["status"] = "unseen"

            try:
                stmt = pg_insert(JobMatch).values(chunk)
                stmt = stmt.on_conflict_do_update(
                    constraint="uq_user_job_match",
                    set_={
                        "overall_score": stmt.excluded.overall_score,
                        "skill_score": stmt.excluded.skill_score,
                        "semantic_score": stmt.excluded.semantic_score,
                        "experience_score": stmt.excluded.experience_score,
                        "location_score": stmt.excluded.location_score,
                        "preference_score": stmt.excluded.preference_score,
                        "freshness_score": stmt.excluded.freshness_score,
                        "matched_skills": stmt.excluded.matched_skills,
                        "missing_skills": stmt.excluded.missing_skills,
                        "explanation": stmt.excluded.explanation,
                        "updated_at": now,
                    },
                )
                await db.execute(stmt)
            except Exception:
                for v in chunk:
                    existing = (
                        await db.execute(
                            select(JobMatch).where(
                                JobMatch.user_id == v["user_id"],
                                JobMatch.job_id == v["job_id"],
                            )
                        )
                    ).scalars().first()
                    if existing:
                        for k, val in v.items():
                            setattr(existing, k, val)
                        db.add(existing)
                    else:
                        db.add(JobMatch(**v))
            inserted_total += len(chunk)

        await db.commit()
        return inserted_total


match_repo = MatchRepository()
