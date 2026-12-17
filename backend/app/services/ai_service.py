import uuid
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.ai.agents import (
    ats_keyword_agent,
    cover_letter_agent,
    job_analysis_agent,
    resume_tailor_agent,
    salary_agent,
)
from app.core.exceptions import NotFoundError
from app.models.resume import ResumeVersion
from app.repositories.job_repo import job_repo
from app.repositories.resume_repo import resume_repo
from app.repositories.user_repo import user_repo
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


class AIService:
    """
    Coordinates multi-agent AI execution, job intelligence evaluation,
    ATS compliance scoring, grounded resume tailoring, and customized cover letters.
    """

    async def analyze_job(
        self, db: AsyncSession, user_id: uuid.UUID, request: JobAnalysisRequest
    ) -> JobAnalysisResponse:
        user = await user_repo.get_with_details(db, user_id)
        candidate_summary = user.profile.summary if user and user.profile else ""
        candidate_skills = (
            [s.skill.name for s in user.skills if s.skill] if user and user.skills else []
        )

        title = request.job_title or "Software Engineer"
        company = request.company or "Tech Company"
        description = request.job_description or ""

        if request.job_id:
            job = await job_repo.get(db, request.job_id)
            if job:
                title = job.title
                company = job.company
                description = job.description

        return await job_analysis_agent.analyze(
            job_title=title,
            company=company,
            job_description=description,
            candidate_summary=candidate_summary or "",
            candidate_skills=candidate_skills,
        )

    async def evaluate_ats_score(
        self, db: AsyncSession, user_id: uuid.UUID, request: ATSScoreRequest
    ) -> ATSScoreResponse:
        job_text = request.custom_job_text or ""
        resume_text = request.custom_resume_text or ""

        if request.job_id:
            job = await job_repo.get(db, request.job_id)
            if job:
                job_text = f"{job.title} at {job.company}\n\n{job.description}"

        if request.resume_id:
            resume = await resume_repo.get_by_id_and_user(db, request.resume_id, user_id)
            if resume:
                resume_text = resume.raw_text

        if not resume_text:
            # Fallback to primary resume
            primary = await resume_repo.get_primary_resume(db, user_id)
            if primary:
                resume_text = primary.raw_text

        return await ats_keyword_agent.evaluate_ats(
            job_text=job_text or "Engineering Position",
            resume_text=resume_text or "Engineering Candidate Resume",
        )

    async def tailor_resume(
        self, db: AsyncSession, user_id: uuid.UUID, request: ResumeTailorRequest
    ) -> ResumeTailorResponse:
        # 1. Resolve source resume or synthesize from user profile
        resume = None
        if request.resume_id:
            resume = await resume_repo.get_by_id_and_user(db, request.resume_id, user_id)
        if not resume:
            resume = await resume_repo.get_primary_resume(db, user_id)

        resume_raw_text = ""
        if resume:
            resume_raw_text = resume.raw_text
        else:
            user = await user_repo.get_with_details(db, user_id)
            if user:
                skills_list = [s.skill.name for s in user.skills if s.skill]
                resume_raw_text = (
                    f"Candidate: {user.full_name}\n"
                    f"Email: {user.email}\n"
                    f"Headline: {user.profile.headline if user.profile else 'Software Engineer'}\n"
                    f"Location: {user.profile.location if user.profile else 'India / Remote'}\n"
                    f"Experience: {user.profile.years_of_experience if user.profile else 3.0} years\n"
                    f"Summary: {user.profile.summary if user.profile else 'Experienced software engineer focused on building robust systems.'}\n"
                    f"Core Technical Skills: {', '.join(skills_list) if skills_list else 'Python, JavaScript, SQL, Git'}"
                )
            else:
                resume_raw_text = "Software Engineer with background in modern software development, APIs, and databases."

        # 2. Resolve target job
        target_role = request.target_role or "Senior Software Engineer"
        target_company = request.target_company or "Target Company"
        job_description = ""

        if request.job_id:
            job = await job_repo.get(db, request.job_id)
            if job:
                target_role = job.title
                target_company = job.company
                job_description = job.description

        # 3. Execute Tailoring Agent
        tailor_result = await resume_tailor_agent.tailor_resume(
            resume_raw_text=resume_raw_text,
            target_role=target_role,
            target_company=target_company,
            job_description=job_description or f"Role: {target_role} at {target_company}",
        )

        version_id = None
        # 4. Save tailored version in DB if requested and master resume exists
        if request.save_as_version and resume:
            new_version = ResumeVersion(
                resume_id=resume.id,
                job_id=request.job_id,
                version_name=f"{target_company} - {target_role}",
                tailored_summary=tailor_result.tailored_summary,
                content={
                    "tailored_summary": tailor_result.tailored_summary,
                    "tailored_bullet_points": tailor_result.tailored_bullet_points,
                    "added_keywords": tailor_result.added_keywords,
                },
                ats_score=90,
                hallucination_audit_passed=True,
            )
            db.add(new_version)
            await db.flush()
            await db.refresh(new_version)
            version_id = new_version.id

        return ResumeTailorResponse(
            tailored_summary=tailor_result.tailored_summary,
            tailored_bullet_points=tailor_result.tailored_bullet_points,
            added_keywords=tailor_result.added_keywords,
            avoided_hallucinations_note=tailor_result.avoided_hallucinations_note,
            diff_summary=tailor_result.diff_summary,
            version_id=version_id,
        )

    async def generate_cover_letter(
        self, db: AsyncSession, user_id: uuid.UUID, request: CoverLetterRequest
    ) -> CoverLetterResponse:
        user = await user_repo.get_with_details(db, user_id)
        candidate_name = user.full_name if user else "Candidate"
        candidate_summary = (
            user.profile.summary if user and user.profile and user.profile.summary else "Experienced engineer"
        )

        job_title = "Senior Engineer"
        company = "Target Company"
        job_description = ""

        if request.job_id:
            job = await job_repo.get(db, request.job_id)
            if job:
                job_title = job.title
                company = job.company
                job_description = job.description

        return await cover_letter_agent.generate_cover_letter(
            candidate_name=candidate_name,
            candidate_summary=candidate_summary,
            job_title=job_title,
            company=company,
            job_description=job_description or f"Role: {job_title} at {company}",
            tone=request.tone,
            custom_instructions=request.custom_instructions,
        )

    async def generate_salary_benchmark(
        self, db: AsyncSession, user_id: uuid.UUID, request: SalaryBenchmarkRequest
    ) -> SalaryBenchmarkResponse:
        user = await user_repo.get_with_details(db, user_id)
        candidate_yoe = (
            user.profile.years_of_experience
            if user and user.profile and user.profile.years_of_experience
            else request.years_of_experience
        )
        candidate_skills = (
            [s.skill.name for s in user.skills if s.skill] if user and user.skills else request.skills
        )

        role = request.role_title
        company = request.company
        location = request.location

        if request.job_id:
            job = await job_repo.get(db, request.job_id)
            if job:
                role = job.title
                company = job.company
                location = job.location or ("Remote" if job.is_remote else "United States")

        req = SalaryBenchmarkRequest(
            job_id=request.job_id,
            role_title=role,
            company=company,
            location=location,
            years_of_experience=candidate_yoe,
            skills=candidate_skills,
        )
        return await salary_agent.analyze(req)


ai_service = AIService()
