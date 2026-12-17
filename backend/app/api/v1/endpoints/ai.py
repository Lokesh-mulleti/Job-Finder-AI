from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.ai import (
    ATSScoreRequest,
    ATSScoreResponse,
    CoverLetterRequest,
    CoverLetterResponse,
    JobAnalysisRequest,
    JobAnalysisResponse,
    ResumeTailorRequest,
    ResumeTailorResponse,
    SalaryBenchmarkRequest,
    SalaryBenchmarkResponse,
)
from app.services.ai_service import ai_service

router = APIRouter()


@router.post(
    "/analyze-job",
    response_model=JobAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Agent 1: Deep Job Intelligence & Scope Analysis",
    description="Analyzes a job description to extract core competencies, must-have skills, detects red/green flags, and performs candidate gap analysis.",
)
async def analyze_job(
    request: JobAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobAnalysisResponse:
    return await ai_service.analyze_job(db, current_user.id, request)


@router.post(
    "/ats-score",
    response_model=ATSScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Agent 2: ATS Keyword Compatibility & Formatting Audit",
    description="Evaluates resume against job description to compute ATS match score, missing keywords, and formatting risks.",
)
async def evaluate_ats(
    request: ATSScoreRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ATSScoreResponse:
    return await ai_service.evaluate_ats_score(db, current_user.id, request)


@router.post(
    "/tailor-resume",
    response_model=ResumeTailorResponse,
    status_code=status.HTTP_200_OK,
    summary="Agent 3: Grounded Anti-Hallucination Resume Tailoring",
    description="Rewrites summary and experience bullet points with the STAR method and impact metrics, strictly grounded in candidate verified facts.",
)
async def tailor_resume(
    request: ResumeTailorRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeTailorResponse:
    return await ai_service.tailor_resume(db, current_user.id, request)


@router.post(
    "/cover-letter",
    response_model=CoverLetterResponse,
    status_code=status.HTTP_200_OK,
    summary="Agent 4: Targeted Cover Letter Generator",
    description="Generates a customized, high-converting 3-paragraph cover letter connecting candidate strengths to the company mission.",
)
async def generate_cover_letter(
    request: CoverLetterRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> CoverLetterResponse:
    return await ai_service.generate_cover_letter(db, current_user.id, request)


@router.post(
    "/salary-insights",
    response_model=SalaryBenchmarkResponse,
    status_code=status.HTTP_200_OK,
    summary="Agent 5: Salary Benchmark & Negotiation Intelligence",
    description="Computes realistic base compensation percentiles, equity ranges, and personalized negotiation leverage points.",
)
async def generate_salary_insights(
    request: SalaryBenchmarkRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> SalaryBenchmarkResponse:
    return await ai_service.generate_salary_benchmark(db, current_user.id, request)

