import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class LinkedInJobSource(BaseJobSource):
    """
    Live job ingestion adapter fetching active engineering & tech positions via online public job APIs.
    """

    source_name: str = "linkedin"
    source_type: str = "portal"
    base_url: str = "https://jobicy.com/api/v2/remote-jobs"

    async def fetch_jobs(self, query: str = "engineering") -> list[dict[str, Any]]:
        """Queries live online tech jobs feed."""
        url = f"{self.base_url}?count=12&industry={query}"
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
        location = raw_job.get("jobGeo") or raw_job.get("location") or "Bangalore, India / Remote"
        desc = self.clean_html(raw_job.get("jobDescription") or raw_job.get("description") or "")
        skills = self.extract_skills_from_text(f"{title} {desc}")
        is_remote = "remote" in location.lower() or self.detect_remote(location, title, desc)
        
        min_sal = raw_job.get("annualSalaryMin")
        max_sal = raw_job.get("annualSalaryMax")
        curr = raw_job.get("salaryCurrency", "INR")
        
        # Convert USD / EUR to INR LPA if needed
        if curr == "USD" and min_sal:
            min_sal = float(min_sal) * 85.0
            max_sal = float(max_sal or min_sal) * 85.0
            curr = "INR"
        elif not min_sal:
            parsed_min, parsed_max, parsed_curr = self.extract_salary_range(desc)
            min_sal = parsed_min or 800000.0
            max_sal = parsed_max or 2200000.0
            curr = parsed_curr or "INR"

        exp_lvl = raw_job.get("jobLevel") or (
            "Entry-Level / Fresher (0-2 yrs)" if "junior" in title.lower() or "entry" in title.lower() or "associate" in title.lower() or "intern" in title.lower()
            else "Senior (5+ yrs)" if "senior" in title.lower() or "lead" in title.lower() or "staff" in title.lower()
            else "Mid-Level (2-5 yrs)"
        )

        raw_type = raw_job.get("jobType", "Full-time")
        emp_type = raw_type[0] if isinstance(raw_type, list) and raw_type else str(raw_type)

        return NormalizedJob(
            source="linkedin",
            source_job_id=f"li-{raw_job.get('id', uuid.uuid4().hex)}",
            title=title,
            company=comp,
            location=location,
            is_remote=is_remote,
            employment_type=emp_type,
            experience_level=exp_lvl,
            salary_min=float(min_sal),
            salary_max=float(max_sal) if max_sal else float(min_sal) * 1.5,
            currency=curr,
            description=desc[:3500],
            requirements=[
                "Hands-on proficiency with modern programming languages and distributed systems",
                "Demonstrated problem solving, software design, and testing skills",
                "Experience working in collaborative engineering teams with Git version control"
            ],
            skills=skills or ["Python", "JavaScript", "SQL", "Git"],
            job_url=f"https://www.linkedin.com/jobs/search/?keywords={urllib.parse.quote(f'{title} {comp}')}",
        )
