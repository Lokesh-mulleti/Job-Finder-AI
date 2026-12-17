import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class NormalizedJob(BaseModel):
    """
    Standardized internal representation of a job opportunity across all source adapters.
    """
    source: str = Field(description="Originating platform (e.g. greenhouse, lever, ashby)")
    source_job_id: str = Field(description="Unique ID from the provider")
    title: str
    company: str
    location: str | None = None
    is_remote: bool = False
    employment_type: str = "Full-time"
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = "USD"
    description: str
    requirements: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    job_url: str
    posted_at: datetime | None = None


class JobBase(BaseModel):
    source: str
    source_job_id: str
    title: str
    company: str
    location: str | None = None
    is_remote: bool = False
    employment_type: str = "Full-time"
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str = "USD"
    job_url: str
    posted_at: datetime | None = None
    is_active: bool = True


class JobResponse(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skills: list[str] = Field(default_factory=list)
    first_seen_at: datetime
    last_seen_at: datetime
    created_at: datetime
    updated_at: datetime


class JobDetailResponse(JobResponse):
    description: str
    requirements: list[str] = Field(default_factory=list)


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    page: int
    size: int
    total_pages: int


class JobFilterParams(BaseModel):
    query: str | None = None
    company: str | None = None
    location: str | None = None
    is_remote: bool | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    min_salary: float | None = None
    skills: list[str] | None = None
    is_active: bool = True
    page: int = Field(default=1, ge=1)
    size: int = Field(default=50, ge=1, le=500)


class JobIngestRequest(BaseModel):
    source_name: str = Field(description="e.g. greenhouse or lever")
    board_token: str = Field(description="Company board token/slug, e.g. 'stripe' or 'airbnb'")


class JobIngestSummary(BaseModel):
    source: str
    board_token: str
    fetched: int
    inserted: int
    updated: int
    skipped: int
    duration_ms: float
