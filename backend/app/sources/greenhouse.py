from datetime import datetime
from typing import Any
import httpx
from app.core.exceptions import AppException
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class GreenhouseJobSource(BaseJobSource):
    """
    Source adapter for public Greenhouse job boards (e.g. Stripe, Figma, Airbnb).
    """

    source_name: str = "greenhouse"
    source_type: str = "ats_api"
    base_url: str = "https://boards-api.greenhouse.io/v1/boards"

    async def fetch_jobs(self, board_token: str) -> list[dict[str, Any]]:
        url = f"{self.base_url}/{board_token}/jobs?content=true"
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            try:
                response = await client.get(url)
                if response.status_code == 404:
                    raise AppException(
                        message=f"Greenhouse job board '{board_token}' was not found",
                        code="JOB_BOARD_NOT_FOUND",
                        status_code=404,
                    )
                response.raise_for_status()
                data = response.json()
                return data.get("jobs", [])
            except httpx.HTTPError as exc:
                raise AppException(
                    message=f"Failed to fetch jobs from Greenhouse ({board_token}): {str(exc)}",
                    code="JOB_SOURCE_FETCH_ERROR",
                    status_code=502,
                ) from exc

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        raw_id = str(raw_job.get("id", ""))
        title = raw_job.get("title", "Untitled Role").strip()
        
        # Location
        location_obj = raw_job.get("location")
        location_name = (
            location_obj.get("name") if isinstance(location_obj, dict) else str(location_obj or "")
        )

        # Description
        raw_content = raw_job.get("content", "")
        clean_desc = self.clean_html(raw_content)

        # Extraction
        is_remote = self.detect_remote(location_name, title, clean_desc)
        skills = self.extract_skills_from_text(f"{title} {clean_desc}")
        salary_min, salary_max, currency = self.extract_salary_range(clean_desc)

        # Posted date
        updated_str = raw_job.get("updated_at")
        posted_at = None
        if updated_str:
            try:
                posted_at = datetime.fromisoformat(updated_str.replace("Z", "+00:00"))
            except ValueError:
                pass

        company_name = company or "Unknown"
        board_slug = company_name.lower().replace(" ", "")
        job_url = raw_job.get("absolute_url") or f"https://boards.greenhouse.io/{board_slug}/jobs/{raw_id}"

        return NormalizedJob(
            source=self.source_name,
            source_job_id=raw_id,
            title=title,
            company=company_name.capitalize(),
            location=location_name if location_name else None,
            is_remote=is_remote,
            employment_type="Full-time",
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
