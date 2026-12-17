import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SkillBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="General", max_length=100)


class SkillResponse(SkillBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    normalized_name: str
    created_at: datetime


class UserSkillCreateRequest(BaseModel):
    skill_name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="General", max_length=100)
    proficiency: str = Field(default="intermediate", description="beginner, intermediate, advanced, expert")
    years_of_experience: float = Field(default=1.0, ge=0.0, le=50.0)


class UserSkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    skill_id: uuid.UUID
    skill: SkillResponse
    proficiency: str
    years_of_experience: float
    is_verified: bool
    created_at: datetime
