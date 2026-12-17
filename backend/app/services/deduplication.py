import hashlib
import re
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.job import Job
from app.schemas.job import NormalizedJob

CLEAN_PUNCT_REGEX = re.compile(r"[^\w\s]")


class JobDeduplicationEngine:
    """
    Multi-tier job deduplication system ensuring identical listings across feeds and ATS updates
    are properly unified rather than generating spam duplicate records.
    """

    def generate_content_fingerprint(
        self, company: str, title: str, location: str | None
    ) -> str:
        """
        Generates a deterministic SHA-256 fingerprint from sanitized company, title, and location.
        """
        norm_company = CLEAN_PUNCT_REGEX.sub("", company.lower()).strip()
        norm_title = CLEAN_PUNCT_REGEX.sub("", title.lower()).strip()
        norm_location = CLEAN_PUNCT_REGEX.sub("", (location or "remote").lower()).strip()

        key = f"{norm_company}|{norm_title}|{norm_location}"
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    async def find_existing_job(
        self, db: AsyncSession, normalized: NormalizedJob
    ) -> Job | None:
        """
        1. Checks exact match by (source, source_job_id).
        2. Fallback: Checks title + company match if cross-posted.
        """
        # Tier 1: Exact source ID lookup
        result = await db.execute(
            select(Job).where(
                Job.source == normalized.source,
                Job.source_job_id == normalized.source_job_id,
            )
        )
        existing = result.scalars().first()
        if existing:
            return existing

        # Tier 2: Title and Company exact match
        result = await db.execute(
            select(Job).where(
                Job.company.ilike(normalized.company.strip()),
                Job.title.ilike(normalized.title.strip()),
            )
        )
        candidates = result.scalars().all()
        target_fp = self.generate_content_fingerprint(
            normalized.company, normalized.title, normalized.location
        )

        for candidate in candidates:
            cand_fp = self.generate_content_fingerprint(
                candidate.company, candidate.title, candidate.location
            )
            if cand_fp == target_fp:
                return candidate

        return None


deduplication_engine = JobDeduplicationEngine()
