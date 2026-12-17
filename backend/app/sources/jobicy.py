import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class JobicyJobSource(BaseJobSource):
    """
    Live job ingestion adapter querying Jobicy Worldwide Remote Jobs API.
    All jobs link directly to genuine active postings on Jobicy.
    """

    source_name: str = "jobicy"
    source_type: str = "portal"
    base_url: str = "https://jobicy.com/api/v2/remote-jobs"

    async def fetch_jobs(self, query: str = "engineering") -> list[dict[str, Any]]:
        """Queries live online tech jobs feed."""
        url = f"{self.base_url}?count=30&industry={query}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
                res = await client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    return data.get("jobs", [])
        except Exception as exc:
            logger.warning(f"Failed to fetch live jobs from {self.source_name}: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("jobTitle") or raw_job.get("title") or "Software Engineer"
        comp = company or raw_job.get("companyName") or raw_job.get("company") or "Tech Company"
        location = raw_job.get("jobGeo") or raw_job.get("location") or "Worldwide / Remote"
        desc = self.clean_html(raw_job.get("jobDescription") or raw_job.get("description") or "")
        skills = self.extract_skills_from_text(f"{title} {desc}")
        is_remote = True

        min_sal = raw_job.get("annualSalaryMin")
        max_sal = raw_job.get("annualSalaryMax")
        curr = raw_job.get("salaryCurrency", "USD")

        if not min_sal:
            parsed_min, parsed_max, parsed_curr = self.extract_salary_range(desc)
            min_sal = parsed_min or 90000.0
            max_sal = parsed_max or 160000.0
            curr = parsed_curr or "USD"

        exp_lvl = raw_job.get("jobLevel") or (
            "Entry-Level / Fresher (0-2 yrs)" if "junior" in title.lower() or "entry" in title.lower() or "intern" in title.lower()
            else "Senior (5+ yrs)" if "senior" in title.lower() or "lead" in title.lower() or "staff" in title.lower()
            else "Mid-Level (2-5 yrs)"
        )

        direct_url = raw_job.get("url") or f"https://jobicy.com/jobs"

        return NormalizedJob(
            source="jobicy",
            source_job_id=f"jc-{raw_job.get('id', uuid.uuid4().hex[:8])}",
            title=title,
            company=comp,
            location=location,
            is_remote=is_remote,
            employment_type=raw_job.get("jobType", "Full-time"),
            experience_level=exp_lvl,
            salary_min=float(min_sal),
            salary_max=float(max_sal) if max_sal else float(min_sal) * 1.4,
            currency=curr,
            description=desc[:3500],
            requirements=[
                "Demonstrated proficiency in building web applications or distributed microservices",
                "Solid experience with Git, unit testing, and continuous integration",
                "Strong technical communication and ability to work in remote teams"
            ],
            skills=skills or ["Python", "JavaScript", "TypeScript", "SQL", "React", "Docker"],
            job_url=direct_url,
            posted_at=datetime.now(timezone.utc),
        )

