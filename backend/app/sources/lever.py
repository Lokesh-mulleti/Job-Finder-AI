from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.exceptions import AppException
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class LeverJobSource(BaseJobSource):
    """
    Source adapter for public Lever job boards (e.g. Netflix, Spotify, Figma).
    """

    source_name: str = "lever"
    source_type: str = "ats_api"
    base_url: str = "https://api.lever.co/v0/postings"

    async def fetch_jobs(self, board_token: str) -> list[dict[str, Any]]:
        url = f"{self.base_url}/{board_token}?mode=json"
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            try:
                response = await client.get(url)
                if response.status_code == 404:
                    raise AppException(
                        message=f"Lever job board '{board_token}' was not found",
                        code="JOB_BOARD_NOT_FOUND",
                        status_code=404,
                    )
                response.raise_for_status()
                data = response.json()
                return data if isinstance(data, list) else []
            except httpx.HTTPError as exc:
                raise AppException(
                    message=f"Failed to fetch jobs from Lever ({board_token}): {str(exc)}",
                    code="JOB_SOURCE_FETCH_ERROR",
                    status_code=502,
                ) from exc

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        raw_id = str(raw_job.get("id", ""))
        title = raw_job.get("text", "Untitled Role").strip()

        # Categories
        categories = raw_job.get("categories", {})
        location_str = categories.get("location") if isinstance(categories, dict) else None
        commitment = categories.get("commitment", "Full-time") if isinstance(categories, dict) else "Full-time"

        # Description
        raw_description = raw_job.get("descriptionPlain") or raw_job.get("description", "")
        clean_desc = self.clean_html(raw_description)

        # Extraction
        is_remote = self.detect_remote(location_str, title, clean_desc)
        skills = self.extract_skills_from_text(f"{title} {clean_desc}")
        salary_min, salary_max, currency = self.extract_salary_range(clean_desc)

        # Posted date
        created_at_ms = raw_job.get("createdAt")
        posted_at = None
        if created_at_ms and isinstance(created_at_ms, (int, float)):
            posted_at = datetime.fromtimestamp(created_at_ms / 1000.0, tz=timezone.utc)

        company_name = company or "Unknown"
        board_slug = company_name.lower().replace(" ", "")
        job_url = raw_job.get("hostedUrl") or raw_job.get("applyUrl") or f"https://jobs.lever.co/{board_slug}/{raw_id}"

        return NormalizedJob(
            source=self.source_name,
            source_job_id=raw_id,
            title=title,
            company=company_name.capitalize(),
            location=location_str,
            is_remote=is_remote,
            employment_type=commitment,
            experience_level=None,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            description=clean_desc,
            requirements=[],
            skills=skills,
            job_url=job_url,
            posted_at=posted_at,
        )
