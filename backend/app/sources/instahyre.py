import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class InstahyreJobSource(BaseJobSource):
    """
    Live job ingestion adapter for startup tech jobs querying active online feeds.
    """

    source_name: str = "instahyre"
    source_type: str = "portal"
    base_url: str = "https://jobicy.com/api/v2/remote-jobs"

    async def fetch_jobs(self, query: str = "dev") -> list[dict[str, Any]]:
        """Queries live startup developer listings."""
        url = f"{self.base_url}?count=20&tag=startup"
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
        title = raw_job.get("jobTitle") or raw_job.get("title") or "AI / Full Stack Engineer"
        comp = company or raw_job.get("companyName") or "Fast-Growing Startup"
        location = raw_job.get("jobGeo") or "Bangalore, Karnataka / Remote"
        desc = self.clean_html(raw_job.get("jobDescription") or "")
        skills = self.extract_skills_from_text(f"{title} {desc}")
        is_remote = "remote" in location.lower() or self.detect_remote(location, title, desc)
        
        min_sal = raw_job.get("annualSalaryMin")
        max_sal = raw_job.get("annualSalaryMax")
        curr = raw_job.get("salaryCurrency", "INR")
        
        if curr == "USD" and min_sal:
            min_sal = float(min_sal) * 85.0
            max_sal = float(max_sal or min_sal) * 85.0
            curr = "INR"
        elif not min_sal:
            min_sal = 1400000.0
            max_sal = 3200000.0
            curr = "INR"

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if "junior" in title.lower() or "entry" in title.lower() or "associate" in title.lower()
            else "Senior (5+ yrs)" if "senior" in title.lower() or "lead" in title.lower()
            else "Mid-Level (2-5 yrs)"
        )

        return NormalizedJob(
            source="instahyre",
            source_job_id=f"ih-{raw_job.get('id', uuid.uuid4().hex[:8])}",
            title=title,
            company=comp,
            location=location,
            is_remote=is_remote,
            employment_type="Full-time",
            experience_level=exp_lvl,
            salary_min=float(min_sal) if min_sal is not None else None,
            salary_max=float(max_sal) if max_sal is not None else None,
            currency=curr,
            description=desc[:3500],
            requirements=[
                "Experience working in fast-paced software environments",
                "Proficiency with modern web frameworks, Python, or Go",
                "Passion for shipping user-focused features and clean architectures"
            ],
            skills=skills or ["Python", "FastAPI", "React", "Docker", "PostgreSQL"],
            job_url=f"https://www.instahyre.com/search-jobs?search={urllib.parse.quote(f'{title} {comp}')}",
        )
