import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
import httpx
from app.core.logging import logger
from app.schemas.job import NormalizedJob
from app.sources.base import BaseJobSource


class WeWorkRemotelyJobSource(BaseJobSource):
    """
    Live job ingestion adapter for We Work Remotely RSS feeds (100% genuine active postings).
    """

    source_name: str = "weworkremotely"
    source_type: str = "portal"
    base_url: str = "https://weworkremotely.com/categories/remote-programming-jobs.rss"

    async def fetch_jobs(self, query: str = "programming") -> list[dict[str, Any]]:
        """Queries live WWR RSS feed."""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(12.0), follow_redirects=True, headers=self.DEFAULT_HEADERS) as client:
                res = await client.get(self.base_url)
                if res.status_code == 200 and "<rss" in res.text:
                    return self._parse_rss(res.text)
        except Exception as exc:
            logger.warning(f"WeWorkRemotely live RSS fetch failed: {exc}")
        return []

    def _parse_rss(self, xml_text: str) -> list[dict[str, Any]]:
        """Parses RSS XML items into structured job dictionaries."""
        try:
            root = ET.fromstring(xml_text)
            items = []
            for item in root.findall("./channel/item")[:40]:
                raw_title = (item.findtext("title", "") or "").strip()
                link = (item.findtext("link", "") or "").strip()
                guid = (item.findtext("guid", "") or link).strip()
                pub_date = (item.findtext("pubDate", "") or "").strip()
                desc = self.clean_html(item.findtext("description", ""))

                if not raw_title or not link:
                    continue

                comp = "Remote Company"
                title = raw_title
                if ":" in raw_title:
                    comp, title = [s.strip() for s in raw_title.split(":", 1)]

                posted_at = datetime.now(timezone.utc)
                if pub_date:
                    try:
                        posted_at = parsedate_to_datetime(pub_date)
                        if posted_at.tzinfo is None:
                            posted_at = posted_at.replace(tzinfo=timezone.utc)
                    except Exception:
                        pass

                items.append({
                    "id": f"wwr-{guid.rstrip('/').split('/')[-1][:40]}",
                    "title": title,
                    "company": comp,
                    "location": "Worldwide / Remote",
                    "is_remote": True,
                    "employment_type": "Full-time",
                    "description": desc,
                    "skills": self.extract_skills_from_text(f"{title} {desc}"),
                    "url": link,
                    "posted_at": posted_at,
                })
            return items
        except Exception as exc:
            logger.warning(f"WeWorkRemotely RSS parse error: {exc}")
            return []

    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        title = raw_job.get("title", "Remote Software Developer")
        comp = company or raw_job.get("company", "Worldwide Tech")
        location = raw_job.get("location", "Worldwide / Remote")
        desc = self.clean_html(raw_job.get("description", ""))
        skills = raw_job.get("skills") or self.extract_skills_from_text(f"{title} {desc}")
        min_sal, max_sal, curr = self.extract_salary_range(desc)

        exp_lvl = (
            "Entry-Level / Fresher (0-2 yrs)" if any(w in title.lower() for w in ["junior", "entry", "intern", "associate"])
            else "Senior (5+ yrs)" if any(w in title.lower() for w in ["senior", "lead", "principal", "staff"])
            else "Mid-Level (2-5 yrs)"
        )

        return NormalizedJob(
            source="weworkremotely",
            source_job_id=str(raw_job.get("id", f"wwr-{uuid.uuid4().hex[:8]}")),
            title=title,
            company=comp,
            location=location,
            is_remote=True,
            employment_type=raw_job.get("employment_type", "Full-time"),
            experience_level=exp_lvl,
            salary_min=float(min_sal) if min_sal else None,
            salary_max=float(max_sal) if max_sal else None,
            currency=curr if min_sal else "USD",
            description=desc[:3500],
            requirements=[],
            skills=skills[:10] if skills else ["Python", "JavaScript", "SQL"],
            job_url=raw_job["url"],
            posted_at=raw_job.get("posted_at") or datetime.now(timezone.utc),
        )
