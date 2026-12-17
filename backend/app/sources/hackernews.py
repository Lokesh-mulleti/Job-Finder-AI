import asyncio
from datetime import datetime, timezone
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class HackerNewsJobSource(BaseJobSource):
    """
    Live job ingestion adapter fetching active Y Combinator startup postings
    from the official Hacker News Jobs API with direct career page URLs.
    """

    source_name: str = "hackernews"
    source_type: str = "portal"
    base_url: str = "https://hacker-news.firebaseio.com/v0"

    async def fetch_jobs(self, query: str = "") -> list[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0), follow_redirects=True) as client:
                res = await client.get(f"{self.base_url}/jobstories.json")
                if res.status_code != 200:
                    return []
                story_ids = (res.json() or [])[:20]

                sem = asyncio.Semaphore(5)

                async def fetch_item(item_id: int) -> dict[str, Any] | None:
                    async with sem:
                        try:
                            r = await client.get(f"{self.base_url}/item/{item_id}.json")
                            if r.status_code == 200:
                                data = r.json()
                                if isinstance(data, dict) and data.get("title") and data.get("url"):
                                    return data
                        except Exception:
                            return None
                        return None

                items = await asyncio.gather(*[fetch_item(sid) for sid in story_ids])
                return [item for item in items if item]
        except Exception as exc:
            logger.debug(f"HackerNews jobs fetch notice: {exc}")
        return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        raw_title = (raw_job.get("title") or "Software Engineer").strip()
        item_id = str(raw_job.get("id", ""))
        comp = company or "YC Startup"
        title = raw_title

        if " is hiring " in raw_title.lower():
            parts = raw_title.split(" is hiring ", 1)
            comp = parts[0].split("(")[0].strip() or comp
            title = parts[1].strip().rstrip(".") or raw_title
        elif " is looking for " in raw_title.lower():
            parts = raw_title.split(" is looking for ", 1)
            comp = parts[0].split("(")[0].strip() or comp
            title = parts[1].strip().rstrip(".") or raw_title

        clean_desc = self.clean_html(raw_job.get("text") or raw_title)
        is_remote = self.detect_remote("", raw_title, clean_desc)
        skills = self.extract_skills_from_text(f"{raw_title} {clean_desc}")

        posted_at = datetime.now(timezone.utc)
        ts = raw_job.get("time")
        if isinstance(ts, (int, float)):
            posted_at = datetime.fromtimestamp(ts, tz=timezone.utc)

        loc = "Remote" if is_remote else "Global / Startup Hub"
        for city in ["San Francisco", "New York", "London", "Bangalore", "India", "Europe", "NYC", "SF"]:
            if city.lower() in raw_title.lower():
                loc = city
                break

        return NormalizedJob(
            source=self.source_name,
            source_job_id=f"hn-{item_id}",
            title=title[:180],
            company=comp[:100],
            location=loc,
            is_remote=is_remote,
            employment_type="Full-time",
            experience_level="Mid-Level (2-5 yrs)",
            salary_min=None,
            salary_max=None,
            currency="USD",
            description=clean_desc[:3500] or raw_title,
            requirements=[],
            skills=skills or ["Python", "TypeScript", "React", "PostgreSQL"],
            job_url=raw_job["url"],
            posted_at=posted_at,
        )
