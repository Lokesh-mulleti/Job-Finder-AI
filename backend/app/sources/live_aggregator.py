import asyncio
import time
from datetime import datetime, timezone
import httpx
from app.core.logging import logger
from app.core.redis_cache import cache_manager
from app.schemas.job import NormalizedJob
from app.sources.arbeitnow import ArbeitnowJobSource
from app.sources.ashby import AshbyJobSource
from app.sources.greenhouse import GreenhouseJobSource
from app.sources.hackernews import HackerNewsJobSource
from app.sources.internshala import InternshalaJobSource
from app.sources.jobicy import JobicyJobSource
from app.sources.lever import LeverJobSource
from app.sources.remoteok import RemoteOKJobSource
from app.sources.remotive import RemotiveJobSource
from app.sources.weworkremotely import WeWorkRemotelyJobSource


class LivePortalAggregator:
    """
    High-speed multi-portal crawler querying 100% genuine, active online portals
    and official company ATS career pages (Greenhouse, Lever, Ashby, Internshala,
    Remotive, WeWorkRemotely, RemoteOK, Jobicy, Arbeitnow, HackerNews YC Jobs)
    with bounded concurrency so TLS handshakes never saturate sockets.
    """

    CACHE_KEY = "live_aggregated_jobs_cache"
    CACHE_TTL_SECONDS = 300

    GREENHOUSE_BOARDS = [
        "stripe",
        "anthropic",
        "databricks",
        "cloudflare",
        "figma",
        "airbnb",
        "gitlab",
        "groww",
    ]

    LEVER_BOARDS = [
        "paytm",
        "meesho",
        "cred",
        "spotify",
        "palantir",
    ]

    ASHBY_BOARDS = [
        "linear",
        "ramp",
        "supabase",
        "perplexity",
        "notion",
        "openai",
        "cohere",
    ]

    def __init__(self, timeout_seconds: float = 12.0) -> None:
        self.timeout = timeout_seconds

    async def fetch_greenhouse_board(
        self, client: httpx.AsyncClient, sem: asyncio.Semaphore, board_token: str
    ) -> list[NormalizedJob]:
        """Fetches live official Greenhouse career board jobs."""
        gh = GreenhouseJobSource()
        jobs: list[NormalizedJob] = []
        url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
        async with sem:
            try:
                res = await client.get(url)
                if res.status_code == 200:
                    raw_jobs = res.json().get("jobs", [])
                    for rj in raw_jobs[:20]:
                        jobs.append(gh.normalize_job(rj, company=board_token.capitalize()))
            except Exception as exc:
                logger.debug(f"Greenhouse board {board_token} sync notice: {exc}")
        return jobs

    async def fetch_lever_board(
        self, client: httpx.AsyncClient, sem: asyncio.Semaphore, board_token: str
    ) -> list[NormalizedJob]:
        """Fetches live official Lever career board jobs."""
        lev = LeverJobSource()
        jobs: list[NormalizedJob] = []
        url = f"https://api.lever.co/v0/postings/{board_token}?mode=json"
        async with sem:
            try:
                res = await client.get(url)
                if res.status_code == 200:
                    raw_jobs = res.json()
                    if isinstance(raw_jobs, list):
                        for rj in raw_jobs[:20]:
                            jobs.append(lev.normalize_job(rj, company=board_token.capitalize()))
            except Exception as exc:
                logger.debug(f"Lever board {board_token} sync notice: {exc}")
        return jobs

    async def fetch_ashby_board(
        self, client: httpx.AsyncClient, sem: asyncio.Semaphore, board_token: str
    ) -> list[NormalizedJob]:
        """Fetches live official Ashby HQ career board jobs."""
        ash = AshbyJobSource()
        jobs: list[NormalizedJob] = []
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board_token}"
        async with sem:
            try:
                res = await client.get(url)
                if res.status_code == 200:
                    raw_jobs = [j for j in res.json().get("jobs", []) if j.get("isListed", True)]
                    for rj in raw_jobs[:20]:
                        jobs.append(ash.normalize_job(rj, company=board_token.capitalize()))
            except Exception as exc:
                logger.debug(f"Ashby board {board_token} sync notice: {exc}")
        return jobs

    async def _run_bounded(self, sem: asyncio.Semaphore, coro) -> list[NormalizedJob]:
        async with sem:
            return await coro

    async def fetch_all_live_portals(self, force_refresh: bool = False) -> list[NormalizedJob]:
        """
        Orchestrates parallel bounded-concurrency fetching from verified real job portals
        and live company career pages.
        """
        if not force_refresh:
            cached_data = await cache_manager.get(self.CACHE_KEY)
            if cached_data and isinstance(cached_data, list):
                logger.info(f"Returning {len(cached_data)} live jobs from cache.")
                return [NormalizedJob.model_validate(item) for item in cached_data]

        start_time = time.perf_counter()
        sem = asyncio.Semaphore(4)
        limits = httpx.Limits(max_keepalive_connections=12, max_connections=20)
        timeout = httpx.Timeout(connect=6.0, read=14.0, write=6.0, pool=8.0)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
        }

        async with httpx.AsyncClient(limits=limits, timeout=timeout, headers=headers, follow_redirects=True) as client:
            ish = InternshalaJobSource(timeout_seconds=12.0)
            arb = ArbeitnowJobSource(timeout_seconds=14.0)
            jbc = JobicyJobSource(timeout_seconds=12.0)
            rem = RemotiveJobSource(timeout_seconds=12.0)
            wwr = WeWorkRemotelyJobSource(timeout_seconds=12.0)
            rok = RemoteOKJobSource(timeout_seconds=14.0)
            hnj = HackerNewsJobSource(timeout_seconds=12.0)

            tasks = [
                # 1. Verified Real Portal & Startup Feeds
                self._run_bounded(sem, ish.fetch_and_normalize()),
                self._run_bounded(sem, arb.fetch_and_normalize()),
                self._run_bounded(sem, jbc.fetch_and_normalize()),
                self._run_bounded(sem, rem.fetch_and_normalize()),
                self._run_bounded(sem, wwr.fetch_and_normalize()),
                self._run_bounded(sem, rok.fetch_and_normalize()),
                self._run_bounded(sem, hnj.fetch_and_normalize()),
                # 2. Live Official Greenhouse Career Pages
                *[self.fetch_greenhouse_board(client, sem, b) for b in self.GREENHOUSE_BOARDS],
                # 3. Live Official Lever Career Pages (India + Global)
                *[self.fetch_lever_board(client, sem, b) for b in self.LEVER_BOARDS],
                # 4. Live Official Ashby Career Pages
                *[self.fetch_ashby_board(client, sem, b) for b in self.ASHBY_BOARDS],
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

        all_jobs: list[NormalizedJob] = []
        seen_ids: set[str] = set()
        now = datetime.now(timezone.utc)

        for res in results:
            if isinstance(res, list):
                for job in res:
                    if isinstance(job, NormalizedJob):
                        # Filter out stale postings (>30 days) where posted_at is known
                        if job.posted_at is not None:
                            p_dt = job.posted_at if job.posted_at.tzinfo else job.posted_at.replace(tzinfo=timezone.utc)
                            if (now - p_dt).days > 30:
                                continue

                        unique_key = f"{job.source}:{job.source_job_id}"
                        if unique_key not in seen_ids and job.title and job.company and job.job_url:
                            seen_ids.add(unique_key)
                            if job.description and len(job.description) > 2500:
                                job.description = job.description[:2500] + "..."
                            all_jobs.append(job)

        await cache_manager.set(
            self.CACHE_KEY,
            [j.model_dump(mode="json") for j in all_jobs],
            ttl_seconds=self.CACHE_TTL_SECONDS,
        )

        elapsed = (time.perf_counter() - start_time) * 1000
        logger.info(f"Live Aggregator fetched {len(all_jobs)} verified active jobs in {elapsed:.2f}ms.")
        return all_jobs


live_portal_aggregator = LivePortalAggregator()
