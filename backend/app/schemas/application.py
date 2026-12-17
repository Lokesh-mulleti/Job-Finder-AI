import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.job import JobResponse


class ApplicationBase(BaseModel):
    status: str = Field(
        default="saved",
        pattern="^(saved|preparing|applied|interview|rejected|offer|withdrawn)$",
    )
    application_url: str | None = None
    notes: str | None = None
    applied_at: datetime | None = None


class ApplicationCreateRequest(BaseModel):
    job_id: uuid.UUID
    resume_version_id: uuid.UUID | None = None
    status: str = "saved"
    application_url: str | None = None
    notes: str | None = None


class ApplicationUpdateRequest(BaseModel):
    status: str | None = Field(
        default=None,
        pattern="^(saved|preparing|applied|interview|rejected|offer|withdrawn)$",
    )
    resume_version_id: uuid.UUID | None = None
    notes: str | None = None
    applied_at: datetime | None = None


class ApplicationResponse(ApplicationBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    resume_version_id: uuid.UUID | None = None
    job: JobResponse
    created_at: datetime
    updated_at: datetime


class ApplicationDetailResponse(ApplicationResponse):
    pass


class ApplicationListResponse(BaseModel):
    items: list[ApplicationResponse]
    total: int
    page: int
    size: int
    total_pages: int


class ApplicationStatsResponse(BaseModel):
    total_applications: int
    saved: int
    preparing: int
    applied: int
    interview: int
    offer: int
    rejected: int
    withdrawn: int
    conversion_rate_pct: float
