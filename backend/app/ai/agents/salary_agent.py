from app.ai.llm_client import get_llm_client
from app.core.logging import logger
from app.schemas.ai import SalaryBenchmarkRequest, SalaryBenchmarkResponse


class SalaryBenchmarkAgent:
    """
    Agent 5: Evaluates market compensation bands, equity benchmarks,
    and personalized negotiation leverage points for candidate offers.
    """

    SYSTEM_PROMPT = """You are an Executive Compensation Negotiator and Senior Tech Compensation Analyst.
Analyze the target job role, company profile, location tier, years of experience, and specialized skillset to compute:
1. Realistic base salary market percentiles (25th, Median, 75th/90th).
2. Equity / RSU grant estimates based on company stage and tier.
3. Concrete negotiation leverage points based on candidate's technical skills and market demand.
4. Core compensation factors driving the compensation band.

Output MUST strictly conform to the provided JSON schema.
"""

    def __init__(self) -> None:
        self.llm = get_llm_client()

    async def analyze(
        self, request: SalaryBenchmarkRequest
    ) -> SalaryBenchmarkResponse:
        logger.info(
            f"Agent 5 [SalaryBenchmarkAgent] analyzing {request.role_title} at {request.company}"
        )

        user_prompt = f"""Evaluate market compensation for the following position:
Role Title: {request.role_title}
Company: {request.company}
Location: {request.location or 'Remote / US'}
Candidate Years of Experience: {request.years_of_experience}
Key Specialized Skills: {', '.join(request.skills) if request.skills else 'Standard Backend / AI Stack'}

Generate the structured compensation breakdown and negotiation leverage points.
"""
        response = await self.llm.generate_structured(
            prompt=user_prompt,
            response_model=SalaryBenchmarkResponse,
            system_prompt=self.SYSTEM_PROMPT,
        )
        return response


salary_agent = SalaryBenchmarkAgent()
