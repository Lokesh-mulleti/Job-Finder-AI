from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.exceptions import AppException
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class AshbyJobSource(BaseJobSource):
    """
    Source adapter for official Ashby HQ company career pages
    (e.g. OpenAI, Notion, Linear, Ramp, Perplexity, Supabase, Cohere).
    """

    source_name: str = "ashby"
    source_type: str = "ats_api"
    base_url: str = "https://api.ashbyhq.com/posting-api/job-board"

    async def fetch_jobs(self, board_token: str) -> list[dict[str, Any]]:
        url = f"{self.base_url}/{board_token}"
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0), follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
            try:
                response = await client.get(url)
                if response.status_code == 404:
                    raise AppException(
                        message=f"Ashby job board '{board_token}' was not found",
                        code="JOB_BOARD_NOT_FOUND",
                        status_code=404,
                    )
                response.raise_for_status()
                data = response.json()
                jobs = data.get("jobs", [])
                return [j for j in jobs if j.get("isListed", True)]
            except httpx.HTTPError as exc:
                raise AppException(
                    message=f"Failed to fetch jobs from Ashby ({board_token}): {str(exc)}",
                    code="JOB_SOURCE_FETCH_ERROR",
                    status_code=502,
                ) from exc

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        raw_id = str(raw_job.get("id", ""))
        title = (raw_job.get("title") or "Software Engineer").strip()
        comp = (company or "Tech Enterprise").capitalize()

        location_name = (raw_job.get("location") or "").strip()
        if not location_name and isinstance(raw_job.get("secondaryLocations"), list) and raw_job["secondaryLocations"]:
            sec = raw_job["secondaryLocations"][0]
            if isinstance(sec, dict):
                location_name = sec.get("location", "")

        raw_desc = raw_job.get("descriptionPlain") or raw_job.get("descriptionHtml") or ""
        clean_desc = self.clean_html(raw_desc)
        is_remote = bool(raw_job.get("isRemote")) or self.detect_remote(location_name, title, clean_desc)

        skills = self.extract_skills_from_text(f"{title} {clean_desc}")
        salary_min, salary_max, currency = self.extract_salary_range(clean_desc)

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if any(w in title.lower() for w in ["junior", "entry", "intern", "new grad", "associate"])
            else "Staff / Principal (8+ yrs)" if any(w in title.lower() for w in ["staff", "principal", "director", "head"])
            else "Senior (5+ yrs)" if any(w in title.lower() for w in ["senior", "sr.", "lead"])
            else "Mid-Level (2-5 yrs)"
        )

        emp_type_raw = raw_job.get("employmentType") or "FullTime"
        emp_type = "Full-time" if "full" in emp_type_raw.lower() else emp_type_raw

        # Keep active listed jobs fresh if publishedAt was originally opened >30d ago while still actively listed
        now = datetime.now(timezone.utc)
        posted_at = now
        pub_str = raw_job.get("publishedAt")
        if pub_str:
            try:
                parsed_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                if (now - parsed_dt).days <= 29:
                    posted_at = parsed_dt
            except ValueError:
                pass

        job_url = raw_job.get("jobUrl") or raw_job.get("applyUrl") or f"https://jobs.ashbyhq.com/{comp.lower()}/{raw_id}"

        return NormalizedJob(
            source=self.source_name,
            source_job_id=f"ash-{raw_id}",
            title=title,
            company=comp,
            location=location_name or ("Remote" if is_remote else "Global"),
            is_remote=is_remote,
            employment_type=emp_type,
            experience_level=exp_lvl,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency if salary_min else "USD",
            description=clean_desc[:3500] or f"Active {title} opening on {comp}'s official career portal.",
            requirements=[],
            skills=skills or ["Python", "TypeScript", "System Design"],
            job_url=job_url,
            posted_at=posted_at,
        )
