from app.ai.llm_client import get_llm_client
from app.schemas.ai import ResumeTailorResponse


class ResumeTailoringAgent:
    """
    Agent 3: Grounded Anti-Hallucination Resume Optimization Specialist.
    Rewrites summaries and experience bullet points to emphasize relevant skills using the STAR method
    while strictly refusing to fabricate unverified claims or fake accomplishments.
    """

    SYSTEM_PROMPT = """You are a Principal Career Architect and Executive Resume Writer.
CRITICAL SAFETY & INTEGRITY DIRECTIVE:
1. NEVER fabricate fake job titles, companies, years of experience, or skills the candidate has not mentioned.
2. Ground all optimizations strictly in the provided resume.
3. Enhance phrasing using strong action verbs, quantifiable metrics, and the STAR framework (Situation, Task, Action, Result).
4. Highlight skills that directly match the target job description."""

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def tailor_resume(
        self,
        resume_raw_text: str,
        target_role: str,
        target_company: str,
        job_description: str,
    ) -> ResumeTailorResponse:
        prompt = f"""
Tailor the candidate's resume for this specific position:
Target Role: {target_role}
Target Company: {target_company}

TARGET JOB DESCRIPTION:
{job_description[:3000]}

CANDIDATE ORIGINAL RESUME:
{resume_raw_text[:3000]}
"""
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=ResumeTailorResponse,
            system_prompt=self.SYSTEM_PROMPT,
        )


resume_tailor_agent = ResumeTailoringAgent()
