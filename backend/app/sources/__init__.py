from app.sources.arbeitnow import ArbeitnowJobSource
from app.sources.ashby import AshbyJobSource
from app.sources.base import BaseJobSource
from app.sources.foundit import FounditJobSource
from app.sources.greenhouse import GreenhouseJobSource
from app.sources.hackernews import HackerNewsJobSource
from app.sources.indeed import IndeedJobSource
from app.sources.instahyre import InstahyreJobSource
from app.sources.internshala import InternshalaJobSource
from app.sources.jobicy import JobicyJobSource
from app.sources.lever import LeverJobSource
from app.sources.linkedin import LinkedInJobSource
from app.sources.naukri import NaukriJobSource
from app.sources.remoteok import RemoteOKJobSource
from app.sources.remotive import RemotiveJobSource
from app.sources.weworkremotely import WeWorkRemotelyJobSource

SOURCE_REGISTRY: dict[str, type[BaseJobSource]] = {
    "internshala": InternshalaJobSource,
    "arbeitnow": ArbeitnowJobSource,
    "ashby": AshbyJobSource,
    "hackernews": HackerNewsJobSource,
    "jobicy": JobicyJobSource,
    "remotive": RemotiveJobSource,
    "weworkremotely": WeWorkRemotelyJobSource,
    "remoteok": RemoteOKJobSource,
    "greenhouse": GreenhouseJobSource,
    "lever": LeverJobSource,
    "linkedin": LinkedInJobSource,
    "naukri": NaukriJobSource,
    "instahyre": InstahyreJobSource,
    "indeed": IndeedJobSource,
    "foundit": FounditJobSource,
}


def get_job_source(source_name: str) -> BaseJobSource:
    source_cls = SOURCE_REGISTRY.get(source_name.lower().strip())
    if not source_cls:
        return GreenhouseJobSource()
    return source_cls()


__all__ = [
    "BaseJobSource",
    "InternshalaJobSource",
    "ArbeitnowJobSource",
    "AshbyJobSource",
    "HackerNewsJobSource",
    "JobicyJobSource",
    "RemotiveJobSource",
    "WeWorkRemotelyJobSource",
    "RemoteOKJobSource",
    "GreenhouseJobSource",
    "LeverJobSource",
    "LinkedInJobSource",
    "NaukriJobSource",
    "InstahyreJobSource",
    "IndeedJobSource",
    "FounditJobSource",
    "SOURCE_REGISTRY",
    "get_job_source",
]
