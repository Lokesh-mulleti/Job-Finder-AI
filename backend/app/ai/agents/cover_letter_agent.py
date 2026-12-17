from app.ai.llm_client import get_llm_client
from app.schemas.ai import CoverLetterResponse


class CoverLetterAgent:
    """
    Agent 4: Personalized Cover Letter & Narrative Strategist.
    Crafts compelling, targeted application cover letters emphasizing alignment with company values.
    """

    SYSTEM_PROMPT = """You are a Senior Talent Strategist and Executive Communications Coach.
Generate a concise, punchy, 3-4 paragraph cover letter that captures the candidate's real engineering strengths,
connects them to the target company's mission, and avoids generic clichés."""

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def generate_cover_letter(
        self,
        candidate_name: str,
        candidate_summary: str,
        job_title: str,
        company: str,
        job_description: str,
        tone: str = "Professional & Confident",
        custom_instructions: str | None = None,
    ) -> CoverLetterResponse:
        prompt = f"""
Generate a cover letter for:
Candidate Name: {candidate_name}
Target Role: {job_title}
Target Company: {company}
Desired Tone: {tone}
{f'Custom Instructions: {custom_instructions}' if custom_instructions else ''}

JOB DESCRIPTION:
{job_description[:3000]}

CANDIDATE BACKGROUND:
{candidate_summary[:2000]}
"""
        return await self.llm.generate_structured(
            prompt=prompt,
            response_model=CoverLetterResponse,
            system_prompt=self.SYSTEM_PROMPT,
        )


cover_letter_agent = CoverLetterAgent()
