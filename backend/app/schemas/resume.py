import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ContactInfo(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None


class WorkExperienceItem(BaseModel):
    company: str
    role: str
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    bullet_points: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    graduation_year: str | None = None
    gpa: str | None = None


class ProjectItem(BaseModel):
    name: str
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    link: str | None = None


class CertificationItem(BaseModel):
    name: str
    issuer: str | None = None
    year: str | None = None


class StructuredResumeContent(BaseModel):
    contact_info: ContactInfo = Field(default_factory=ContactInfo)
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    work_experience: list[WorkExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)


class ResumeBase(BaseModel):
    file_name: str
    file_type: str
    is_primary: bool = False


class ResumeResponse(ResumeBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    file_path: str
    created_at: datetime
    updated_at: datetime


class ResumeDetailResponse(ResumeResponse):
    raw_text: str
    parsed_content: StructuredResumeContent


class ResumeUpdateRequest(BaseModel):
    is_primary: bool | None = None
    parsed_content: StructuredResumeContent | None = None
