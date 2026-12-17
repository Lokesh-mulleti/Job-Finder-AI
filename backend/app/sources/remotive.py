import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class RemotiveJobSource(BaseJobSource):
    """
    Live job ingestion adapter for Remotive API (100% genuine active remote tech opportunities).
    """

    source_name: str = "remotive"
    source_type: str = "portal"
    base_url: str = "https://remotive.com/api/remote-jobs"

    async def fetch_jobs(self, query: str = "software-dev") -> list[dict[str, Any]]:
        """Queries live Remotive API for active listings."""
        cat = query.strip() or "software-dev"
        url = f"{self.base_url}?category={cat}&limit=40"
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(12.0), follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
                res = await client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    return data.get("jobs", []) or []
        except Exception as exc:
            logger.warning(f"Remotive live fetch failed: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("title", "Remote Software Engineer")
        comp = company or raw_job.get("company_name", "Remote Tech")
        location = raw_job.get("candidate_required_location", "Worldwide / Remote")
        desc = self.clean_html(raw_job.get("description", ""))
        skills = raw_job.get("tags") or self.extract_skills_from_text(f"{title} {desc}")

        min_sal, max_sal, curr = self.extract_salary_range(raw_job.get("salary", "") or desc)
        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if any(w in title.lower() for w in ["junior", "entry", "intern", "associate"])
            else "Senior (5+ yrs)" if any(w in title.lower() for w in ["senior", "lead", "staff", "principal"])
            else "Mid-Level (2-5 yrs)"
        )

        posted_at = datetime.now(timezone.utc)
        pub_str = raw_job.get("publication_date")
        if pub_str:
            try:
                posted_at = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                if posted_at.tzinfo is None:
                    posted_at = posted_at.replace(tzinfo=timezone.utc)
            except ValueError:
                pass

        return NormalizedJob(
            source="remotive",
            source_job_id=f"rem-{raw_job.get('id', uuid.uuid4().hex[:8])}",
            title=title,
            company=comp,
            location=location,
            is_remote=True,
            employment_type="Full-time" if "full" in str(raw_job.get("job_type", "")).lower() else "Contract",
            experience_level=exp_lvl,
            salary_min=float(min_sal) if min_sal else None,
            salary_max=float(max_sal) if max_sal else None,
            currency=curr or "USD",
            description=desc[:3500],
            requirements=[],
            skills=skills[:10] if skills else ["Python", "JavaScript", "SQL"],
            job_url=raw_job.get("url", f"https://remotive.com/remote-jobs/software-dev/{raw_job.get('id', '1')}"),
            posted_at=posted_at,
        )
