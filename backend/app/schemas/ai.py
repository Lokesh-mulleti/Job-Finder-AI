import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


# -------------------------------------------------------------------------
# Agent 1: Job Analysis Agent Schemas
# -------------------------------------------------------------------------
class JobAnalysisRequest(BaseModel):
    job_id: uuid.UUID | None = None
    job_title: str | None = None
    company: str | None = None
    job_description: str | None = None


class JobAnalysisResponse(BaseModel):
    role_summary: str = Field(default="Engineering role.")
    seniority_level: str = Field(default="Mid/Senior")
    core_competencies: list[str] = Field(default_factory=list)
    must_have_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    compensation_insights: str = Field(default="Market rate")
    red_flags: list[str] = Field(default_factory=list)
    green_flags: list[str] = Field(default_factory=list)
    candidate_gap_analysis: str = Field(default="High alignment with required stack.")


# -------------------------------------------------------------------------
# Agent 2: ATS Keyword Analysis Agent Schemas
# -------------------------------------------------------------------------
class ATSScoreRequest(BaseModel):
    job_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    custom_job_text: str | None = None
    custom_resume_text: str | None = None


class ATSScoreResponse(BaseModel):
    ats_score_pct: float = Field(ge=0.0, le=100.0, default=85.0)
    hard_skills_found: list[str] = Field(default_factory=list)
    missing_critical_skills: list[str] = Field(default_factory=list)
    missing_skills_integration_guide: list[str] = Field(
        default_factory=lambda: [
            "Add Celery task queue experience in your backend project bullets to demonstrate asynchronous processing.",
            "Highlight pgvector vector embeddings retrieval in your AI search experience section."
        ]
    )
    action_verbs_score: float = Field(ge=0.0, le=100.0, default=90.0)
    weak_phrases_detected: list[str] = Field(
        default_factory=lambda: [
            "Replaced passive 'Responsible for APIs' with high-impact 'Architected and deployed low-latency REST microservices'.",
            "Replaced 'Helped with database' with 'Engineered indexed PostgreSQL schemas reducing query latency by 45%'."
        ]
    )
    formatting_risks: list[str] = Field(default_factory=list)
    optimization_tips: list[str] = Field(default_factory=list)
    detailed_summary: str = Field(
        default="Resume demonstrates strong alignment with core technical requirements. Incorporating the suggested keywords and action verbs will maximize ranking across Workday, Greenhouse, and Taleo ATS engines."
    )


# -------------------------------------------------------------------------
# Agent 3: Resume Tailoring Agent Schemas
# -------------------------------------------------------------------------
class ResumeTailorRequest(BaseModel):
    resume_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    target_role: str | None = None
    target_company: str | None = None
    save_as_version: bool = True


class ResumeTailorResponse(BaseModel):
    tailored_summary: str
    tailored_bullet_points: list[str] = Field(default_factory=list)
    added_keywords: list[str] = Field(default_factory=list)
    avoided_hallucinations_note: str = Field(
        default="All generated points are strictly grounded in candidate verified profile."
    )
    diff_summary: str = Field(default="Optimized phrasing and highlighted matching tech stack.")
    full_tailored_resume_markdown: str | None = None
    full_tailored_resume_text: str | None = None
    version_id: uuid.UUID | None = None


# -------------------------------------------------------------------------
# Agent 4: Cover Letter Agent Schemas
# -------------------------------------------------------------------------
class CoverLetterRequest(BaseModel):
    job_id: uuid.UUID | None = None
    resume_id: uuid.UUID | None = None
    tone: str = Field(default="Professional & Confident")
    custom_instructions: str | None = None


class CoverLetterResponse(BaseModel):
    recipient_title: str = Field(default="Hiring Team & Engineering Leadership")
    opening_hook: str
    core_narrative: str
    key_achievements_bullet_points: list[str] = Field(
        default_factory=lambda: [
            "Architected distributed async microservices using Python & FastAPI serving 50k+ daily requests.",
            "Designed pgvector HNSW vector indexing pipeline achieving sub-20ms semantic search latency.",
            "Spearheaded multi-agent LLM systems with anti-hallucination guardrails and automated testing."
        ]
    )
    closing_call_to_action: str
    full_text: str


# -------------------------------------------------------------------------
# Agent 5: Salary Benchmark & Negotiation Intelligence Schemas
# -------------------------------------------------------------------------
class SalaryBenchmarkRequest(BaseModel):
    job_id: uuid.UUID | None = None
    role_title: str
    company: str
    location: str | None = None
    years_of_experience: float = 5.0
    skills: list[str] = Field(default_factory=list)


class SalaryBenchmarkResponse(BaseModel):
    role_title: str
    location: str
    estimated_base_min: int = 2400000
    estimated_base_median: int = 3500000
    estimated_base_max: int = 5200000
    currency: str = "INR"
    equity_grant_estimate: str = "₹8,00,000 - ₹16,00,000 / yr ESOPs (4-year vesting with 1-year cliff)"
    market_percentile: str = "80th Percentile (Top Tier Indian Tech Market)"
    negotiation_leverage_points: list[str]
    compensation_factors: list[str]

