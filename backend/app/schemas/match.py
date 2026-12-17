import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.job import JobResponse


class MatchExplanation(BaseModel):
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    rationale_bullets: list[str] = Field(default_factory=list)
    skill_breakdown: str | None = None


class JobMatchBase(BaseModel):
    overall_score: float = Field(ge=0.0, le=100.0)
    skill_score: float = Field(ge=0.0, le=100.0)
    semantic_score: float = Field(ge=0.0, le=100.0)
    experience_score: float = Field(ge=0.0, le=100.0)
    location_score: float = Field(ge=0.0, le=100.0)
    preference_score: float = Field(ge=0.0, le=100.0)
    freshness_score: float = Field(ge=0.0, le=100.0)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    explanation: MatchExplanation = Field(default_factory=MatchExplanation)
    status: str = "unseen"  # unseen, viewed, dismissed, saved


class JobMatchResponse(JobMatchBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    job: JobResponse
    created_at: datetime
    updated_at: datetime


class JobMatchDetailResponse(JobMatchResponse):
    pass


class MatchListResponse(BaseModel):
    items: list[JobMatchResponse]
    total: int
    page: int
    size: int
    total_pages: int


class MatchStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(unseen|viewed|dismissed|saved)$")


class MatchFeedbackRequest(BaseModel):
    rating: str = Field(pattern="^(thumbs_up|thumbs_down)$")  # thumbs_up or thumbs_down
    reasons: list[str] = Field(
        default_factory=list
    )  # too_senior, too_junior, low_salary, wrong_location, wrong_stack, great_fit
    comments: str | None = None


class MatchFeedbackResponse(BaseModel):
    match_id: uuid.UUID
    status: str
    message: str
    updated_at: datetime


class RecalculateMatchResponse(BaseModel):
    user_id: uuid.UUID
    evaluated_jobs: int
    matches_found: int
    duration_ms: float
