from app.ai.llm_client import get_llm_client
from app.schemas.ai import JobAnalysisResponse


class JobAnalysisAgent:
    """
    Agent 1: Deep Job Intelligence & Scope Evaluator.
    Extracts core competencies, must-have skills, detects red/green flags, and performs candidate readiness gap analysis.
    """

    SYSTEM_PROMPT = """You are a Senior Principal Technical Recruiter and Staff Engineering Hiring Manager.
Your job is to thoroughly analyze job descriptions to separate genuine must-have requirements from nice-to-have buzzwords,
evaluate compensation reasonableness, detect red flags (e.g. unstated on-call, vague scope) and green flags (e.g. clear tech stack, autonomous culture),
and provide an honest candidate gap analysis."""

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def analyze(
        self,
        job_title: str,
        company: str,
        job_description: str,
        candidate_summary: str = "",
        candidate_skills: list[str] | None = None,
    ) -> JobAnalysisResponse:
        candidate_context = f"""
Candidate Verified Profile:
- Summary: {candidate_summary}
- Skills: {', '.join(candidate_skills or [])}
""" if candidate_summary or candidate_skills else ""

        prompt = f"""
Analyze the following job opportunity:
Company: {company}
Title: {job_title}
Job Description:
{job_description}

{candidate_context}
"""
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=JobAnalysisResponse,
            system_prompt=self.SYSTEM_PROMPT,
        )


job_analysis_agent = JobAnalysisAgent()
