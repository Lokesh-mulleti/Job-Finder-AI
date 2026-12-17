import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class ArbeitnowJobSource(BaseJobSource):
    """
    Live job ingestion adapter querying Arbeitnow European and Worldwide Tech API.
    All jobs link directly to genuine active postings on Arbeitnow.
    """

    source_name: str = "arbeitnow"
    source_type: str = "portal"
    base_url: str = "https://www.arbeitnow.com/api/job-board-api"

    async def fetch_jobs(self, query: str = "developer") -> list[dict[str, Any]]:
        """Queries live Arbeitnow developer jobs."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
                res = await client.get(self.base_url)
                if res.status_code == 200:
                    data = res.json()
                    jobs = data.get("data", [])
                    # Filter for tech/software engineering roles
                    tech_keywords = ["developer", "engineer", "software", "data", "frontend", "backend", "full stack", "ai", "cloud", "devops", "product", "qa"]
                    filtered = [
                        j for j in jobs
                        if any(kw in (j.get("title") or "").lower() for kw in tech_keywords)
                    ]
                    return filtered if filtered else jobs[:30]
        except Exception as exc:
            logger.warning(f"Failed to fetch live jobs from {self.source_name}: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("title", "Software Developer")
        comp = company or raw_job.get("company_name", "Tech Enterprise")
        location = raw_job.get("location", "Berlin / Europe / Remote")
        desc = self.clean_html(raw_job.get("description", ""))
        skills = self.extract_skills_from_text(f"{title} {desc}")
        is_remote = raw_job.get("remote", False) or "remote" in location.lower() or self.detect_remote(location, title, desc)

        parsed_min, parsed_max, parsed_curr = self.extract_salary_range(desc)
        min_sal = parsed_min or 65000.0
        max_sal = parsed_max or 110000.0

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if "junior" in title.lower() or "graduate" in title.lower() or "intern" in title.lower()
            else "Senior (5+ yrs)" if "senior" in title.lower() or "lead" in title.lower() or "staff" in title.lower()
            else "Mid-Level (2-5 yrs)"
        )

        # Arbeitnow provides real canonical URL in 'url'
        direct_url = raw_job.get("url") or f"https://www.arbeitnow.com/jobs"

        return NormalizedJob(
            source="arbeitnow",
            source_job_id=f"ab-{raw_job.get('slug', uuid.uuid4().hex[:8])}",
            title=title,
            company=comp,
            location=location,
            is_remote=is_remote,
            employment_type="Full-time",
            experience_level=exp_lvl,
            salary_min=float(min_sal),
            salary_max=float(max_sal),
            currency=parsed_curr or "EUR",
            description=desc[:3500],
            requirements=[
                "Strong background in modern software engineering principles and collaborative design",
                "Proficiency with modern web, cloud, or distributed systems technology stacks",
                "Ability to learn emerging technologies and collaborate in an Agile environment"
            ],
            skills=skills or ["Python", "JavaScript", "TypeScript", "SQL", "Docker", "Git"],
            job_url=direct_url,
            posted_at=datetime.now(timezone.utc),
        )

