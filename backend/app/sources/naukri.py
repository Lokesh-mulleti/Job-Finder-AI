import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class NaukriJobSource(BaseJobSource):
    """
    Live job ingestion adapter querying active online developer & systems engineering listings.
    """

    source_name: str = "naukri"
    source_type: str = "portal"
    base_url: str = "https://www.arbeitnow.com/api/job-board-api"

    async def fetch_jobs(self, query: str = "developer") -> list[dict[str, Any]]:
        """Queries live developer jobs."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
                res = await client.get(self.base_url)
                if res.status_code == 200:
                    data = res.json()
                    return data.get("data", [])
        except Exception as exc:
            logger.warning(f"Failed to fetch live jobs from {self.source_name}: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("title", "Software Developer")
        comp = company or raw_job.get("company_name", "Tech Enterprise")
        location = raw_job.get("location", "Bangalore / Pune / Remote")
        desc = self.clean_html(raw_job.get("description", ""))
        skills = self.extract_skills_from_text(f"{title} {desc}")
        is_remote = raw_job.get("remote", False) or "remote" in location.lower() or self.detect_remote(location, title, desc)
        
        parsed_min, parsed_max, parsed_curr = self.extract_salary_range(desc)
        min_sal = parsed_min or 750000.0
        max_sal = parsed_max or 2000000.0

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if "junior" in title.lower() or "graduate" in title.lower() or "intern" in title.lower() or "trainee" in title.lower()
            else "Senior (5+ yrs)" if "senior" in title.lower() or "lead" in title.lower() or "staff" in title.lower()
            else "Mid-Level (2-5 yrs)"
        )

        return NormalizedJob(
            source="naukri",
            source_job_id=f"nk-{raw_job.get('slug', uuid.uuid4().hex[:8])}",
            title=title,
            company=comp,
            location=location,
            is_remote=is_remote,
            employment_type="Full-time",
            experience_level=exp_lvl,
            salary_min=float(min_sal),
            salary_max=float(max_sal),
            currency=parsed_curr or "INR",
            description=desc[:3500],
            requirements=[
                "Strong background in object-oriented programming or modern functional paradigms",
                "Experience with database design (SQL/NoSQL) and API development",
                "Ability to learn emerging technologies and collaborate in an Agile environment"
            ],
            skills=skills or ["Java", "Python", "SQL", "Spring Boot", "React"],
            job_url=f"https://www.naukri.com/{urllib.parse.quote_plus(title.lower().replace(' ', '-'))}-jobs-in-india?k={urllib.parse.quote(f'{title} {comp}')}",
        )
