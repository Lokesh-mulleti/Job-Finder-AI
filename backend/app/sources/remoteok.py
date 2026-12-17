import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class RemoteOKJobSource(BaseJobSource):
    """
    Live job ingestion adapter querying active RemoteOK public API listings.
    """

    source_name: str = "remoteok"
    source_type: str = "portal"
    base_url: str = "https://remoteok.com/api"

    async def fetch_jobs(self, query: str = "dev") -> list[dict[str, Any]]:
        """Queries live RemoteOK API."""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
            }
            async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True, headers=headers) as client:
                res = await client.get(self.base_url)
                if res.status_code == 200:
                    data = res.json()
                    # First item is legal metadata; items follow
                    jobs = [item for item in data if isinstance(item, dict) and item.get("position")]
                    return jobs[:25]
        except Exception as exc:
            logger.debug(f"RemoteOK live sync notice: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("position") or "Software Engineer"
        comp = company or raw_job.get("company") or "Global Tech Startup"
        location = raw_job.get("location") or "Remote Worldwide"
        desc = self.clean_html(raw_job.get("description", ""))
        skills = raw_job.get("tags") if isinstance(raw_job.get("tags"), list) else []
        if not skills:
            skills = self.extract_skills_from_text(f"{title} {desc}")
        else:
            skills = [str(s).title() for s in skills[:6]]

        # Salary parsing
        min_sal = 110000.0
        max_sal = 190000.0
        curr = "USD"
        if raw_job.get("salary_min"):
            try:
                min_sal = float(raw_job["salary_min"])
                max_sal = float(raw_job.get("salary_max", min_sal * 1.3))
            except Exception:
                pass
        else:
            parsed_min, parsed_max, parsed_curr = self.extract_salary_range(desc)
            if parsed_min:
                min_sal = parsed_min
                max_sal = parsed_max or parsed_min * 1.4
                curr = parsed_curr or "USD"

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if any(w in title.lower() for w in ["junior", "entry", "intern", "associate"])
            else "Senior (5+ yrs)" if any(w in title.lower() for w in ["senior", "lead", "staff", "principal"])
            else "Mid-Level (2-5 yrs)"
        )

        job_id = str(raw_job.get("id") or uuid.uuid4().hex[:8])
        job_url = raw_job.get("url") or f"https://remoteok.com/remote-jobs/{job_id}"

        return NormalizedJob(
            source="remoteok",
            source_job_id=f"rok-{job_id}",
            title=title,
            company=comp,
            location=location,
            is_remote=True,
            employment_type="Full-time",
            experience_level=exp_lvl,
            salary_min=float(min_sal),
            salary_max=float(max_sal),
            currency=curr,
            description=desc[:2500],
            requirements=[
                "Demonstrated hands-on engineering experience and strong problem-solving skills",
                "Experience working productively in distributed / remote asynchronous teams",
                "Proficiency with modern programming languages, version control, and automated testing",
            ],
            skills=skills or ["Python", "JavaScript", "React", "Docker", "SQL"],
            job_url=job_url,
        )
