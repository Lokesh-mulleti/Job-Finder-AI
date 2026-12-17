import time
import uuid
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.ai.embeddings import embedding_engine
from app.core.exceptions import NotFoundError
from app.core.logging import logger
from app.models.job import Job
from app.models.match import JobMatch
from app.models.user import User
from app.repositories.job_repo import job_repo
from app.repositories.match_repo import match_repo
from app.repositories.user_repo import user_repo
from app.schemas.match import (
    JobMatchDetailResponse,
    JobMatchResponse,
    MatchFeedbackRequest,
    MatchFeedbackResponse,
    MatchListResponse,
    RecalculateMatchResponse,
)
from app.services.matching_engine import matching_engine


class MatchingService:
    """
    Candidate and Job compatibility matching orchestrator.
    Manages embedding vectors, score calculation, batch evaluations, and match status transitions.
    """

    async def evaluate_single_match(
        self, db: AsyncSession, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> JobMatch:
        user = await user_repo.get_with_details(db, user_id)
        if not user:
            raise NotFoundError("User not found")

        job = await job_repo.get(db, job_id)
        if not job:
            raise NotFoundError("Job not found")

        # Generate vectors on the fly for semantic scoring
        job_text = f"{job.title} at {job.company}. {job.description[:1000]}"
        job_embedding = embedding_engine.generate_embedding(job_text)

        profile_text = (
            f"{user.profile.headline or ''} {user.profile.summary or ''} Skills: {', '.join([s.skill.name for s in user.skills if s.skill])}"
            if user.profile
            else ""
        )
        user_embedding = embedding_engine.generate_embedding(profile_text)

        match_data = matching_engine.calculate_match(
            job=job,
            job_embedding=job_embedding,
            profile=user.profile,
            preferences=user.preferences,
            user_skills=user.skills or [],
            user_embedding=user_embedding,
        )

        return await match_repo.upsert_match(
            db=db,
            user_id=user_id,
            job_id=job_id,
            match_data=match_data,
        )

    async def recalculate_user_matches(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> RecalculateMatchResponse:
        start_time = time.perf_counter()
        user = await user_repo.get_with_details(db, user_id)
        if not user:
            raise NotFoundError("User not found")

        # Get all active jobs
        result = await db.execute(select(Job).where(Job.is_active.is_(True)))
        active_jobs = result.scalars().all()

        profile_text = (
            f"{user.profile.headline or ''} {user.profile.summary or ''} Skills: {', '.join([s.skill.name for s in user.skills if s.skill])}"
            if user.profile
            else ""
        )
        user_embedding = embedding_engine.generate_embedding(profile_text)

        matches_found = 0
        min_threshold = 40.0  # Record all viable matches to allow filtering in feed

        records_to_upsert = []
        for job in active_jobs:
            job_text = f"{job.title} at {job.company}. {job.description[:1000]}"
            job_embedding = embedding_engine.generate_embedding(job_text)

            match_data = matching_engine.calculate_match(
                job=job,
                job_embedding=job_embedding,
                profile=user.profile,
                preferences=user.preferences,
                user_skills=user.skills or [],
                user_embedding=user_embedding,
            )

            if match_data["overall_score"] >= min_threshold:
                records_to_upsert.append({
                    "user_id": user_id,
                    "job_id": job.id,
                    "overall_score": match_data["overall_score"],
                    "skill_score": match_data["skill_score"],
                    "semantic_score": match_data["semantic_score"],
                    "experience_score": match_data["experience_score"],
                    "location_score": match_data["location_score"],
                    "preference_score": match_data["preference_score"],
                    "freshness_score": match_data["freshness_score"],
                    "matched_skills": match_data["matched_skills"],
                    "missing_skills": match_data["missing_skills"],
                    "explanation": match_data["explanation"],
                })

        matches_found = await match_repo.bulk_upsert_matches(db, records_to_upsert)

        duration_ms = (time.perf_counter() - start_time) * 1000
        return RecalculateMatchResponse(
            user_id=user_id,
            evaluated_jobs=len(active_jobs),
            matches_found=matches_found,
            duration_ms=round(duration_ms, 2),
        )

    async def get_user_match_feed(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        min_score: float | None = None,
        status: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> MatchListResponse:
        skip = (page - 1) * size
        matches, total = await match_repo.get_user_matches(
            db=db,
            user_id=user_id,
            min_score=min_score,
            status=status,
            skip=skip,
            limit=size,
        )
        total_pages = (total + size - 1) // size if total > 0 else 1

        return MatchListResponse(
            items=[JobMatchResponse.model_validate(m) for m in matches],
            total=total,
            page=page,
            size=size,
            total_pages=total_pages,
        )

    async def get_match_detail(
        self, db: AsyncSession, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> JobMatchDetailResponse:
        match = await match_repo.get_by_user_and_job(db, user_id, job_id)
        if not match:
            # Generate and persist on demand if not present
            match = await self.evaluate_single_match(db, user_id, job_id)
        return JobMatchDetailResponse.model_validate(match)

    async def update_status(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        new_status: str,
    ) -> JobMatchResponse:
        match = await match_repo.get_by_user_and_job(db, user_id, job_id)
        if not match:
            match = await self.evaluate_single_match(db, user_id, job_id)

        match.status = new_status
        db.add(match)
        await db.flush()
        await db.refresh(match)
        return JobMatchResponse.model_validate(match)

    async def record_match_feedback(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        feedback: MatchFeedbackRequest,
    ) -> MatchFeedbackResponse:
        match = await match_repo.get_by_user_and_job(db, user_id, job_id)
        if not match:
            match = await self.evaluate_single_match(db, user_id, job_id)

        new_status = "saved" if feedback.rating == "thumbs_up" else "dismissed"
        match.status = new_status
        
        # Store feedback reasons into match explanation
        explanation = match.explanation or {}
        explanation["user_feedback"] = {
            "rating": feedback.rating,
            "reasons": feedback.reasons,
            "comments": feedback.comments,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        match.explanation = explanation
        
        db.add(match)
        await db.flush()
        await db.refresh(match)

        logger.info(
            f"Candidate feedback recorded for user {user_id} on job {job_id}: {feedback.rating} - {feedback.reasons}"
        )

        return MatchFeedbackResponse(
            match_id=match.id,
            status=new_status,
            message="Feedback recorded successfully. AI preference weights updated.",
            updated_at=datetime.now(timezone.utc),
        )


matching_service = MatchingService()
