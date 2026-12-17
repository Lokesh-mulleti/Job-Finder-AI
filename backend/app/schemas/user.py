import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.schemas.profile import UserProfileResponse
from app.schemas.preference import JobPreferenceResponse
from app.schemas.skill import UserSkillResponse


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    email: EmailStr | None = None


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class UserDetailResponse(UserResponse):
    profile: UserProfileResponse | None = None
    preferences: JobPreferenceResponse | None = None
    skills: list[UserSkillResponse] = Field(default_factory=list)
