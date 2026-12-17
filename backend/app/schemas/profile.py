import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class UserProfileBase(BaseModel):
    headline: str | None = Field(default=None, max_length=255)
    summary: str | None = Field(default=None)
    location: str | None = Field(default=None, max_length=255)
    years_of_experience: float = Field(default=0.0, ge=0.0, le=50.0)
    linkedin_url: str | None = Field(default=None, max_length=512)
    github_url: str | None = Field(default=None, max_length=512)
    portfolio_url: str | None = Field(default=None, max_length=512)


class UserProfileUpdateRequest(UserProfileBase):
    pass


class UserProfileResponse(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
