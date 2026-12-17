from app.ai.llm_client import get_llm_client
from app.schemas.ai import ATSScoreResponse


class ATSKeywordAgent:
    """
    Agent 2: Applicant Tracking System (ATS) Keyword Optimizer.
    Evaluates keyword density, missing hard skills, action verbs strength, and formatting risks.
    """

    SYSTEM_PROMPT = """You are an expert ATS (Applicant Tracking System) Algorithm Auditor and Resume Screening Specialist.
Your role is to analyze a candidate resume against a target job description and score how effectively the resume will pass
modern ATS filters (Workday, Greenhouse, Taleo, Lever) without encouraging dishonest keyword stuffing.
Identify missing hard skills and suggest high-impact action verbs."""

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def evaluate_ats(
        self,
        job_text: str,
        resume_text: str,
    ) -> ATSScoreResponse:
        prompt = f"""
Evaluate the ATS compatibility of this resume against the job description:

JOB POSTING:
{job_text[:3000]}

CANDIDATE RESUME:
{resume_text[:3000]}
"""
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=ATSScoreResponse,
            system_prompt=self.SYSTEM_PROMPT,
        )


ats_keyword_agent = ATSKeywordAgent()
