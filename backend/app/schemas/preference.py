import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class JobPreferenceBase(BaseModel):
    minimum_match_score: float = Field(default=75.0, ge=0.0, le=100.0)
    instant_alert_threshold: float = Field(default=90.0, ge=0.0, le=100.0)
    preferred_locations: list[str] = Field(default_factory=list)
    preferred_roles: list[str] = Field(default_factory=list)
    remote_preference: Literal["remote_only", "hybrid", "onsite", "any"] = "any"
    employment_types: list[str] = Field(default_factory=lambda: ["Full-time"])
    minimum_salary: float | None = Field(default=None, ge=0.0)
    maximum_salary: float | None = Field(default=None, ge=0.0)
    currency: str = Field(default="USD", max_length=10)
    experience_levels: list[str] = Field(default_factory=list)
    notification_enabled: bool = True
    daily_digest_enabled: bool = True


class JobPreferenceUpdateRequest(JobPreferenceBase):
    pass


class JobPreferenceResponse(JobPreferenceBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
