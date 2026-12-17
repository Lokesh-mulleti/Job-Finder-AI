import uuid
from typing import BinaryIO, Sequence
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AppException, NotFoundError
from app.core.storage import get_storage_provider
from app.models.resume import Resume
from app.repositories.resume_repo import resume_repo
from app.schemas.resume import ResumeUpdateRequest, StructuredResumeContent
from app.services.extractors import get_document_extractor
from app.services.resume_parser import resume_parser
from app.services.user_service import user_service

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB limit


class ResumeService:
    """
    Orchestrates file upload, multi-format text extraction, structured parsing, storage, and candidate profile synchronization.
    """

    def __init__(self) -> None:
        self.storage = get_storage_provider()

    async def upload_and_parse_resume(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        upload_file: UploadFile,
        set_as_primary: bool = False,
    ) -> tuple[Resume, StructuredResumeContent]:
        filename = upload_file.filename or "resume.pdf"
        content_type = upload_file.content_type or "application/octet-stream"

        # 1. Read file bytes and validate size
        file_bytes = await upload_file.read()
        if len(file_bytes) == 0:
            raise AppException(
                message="Uploaded file is empty",
                code="EMPTY_FILE",
                status_code=400,
            )
        if len(file_bytes) > MAX_FILE_SIZE:
            raise AppException(
                message="File size exceeds maximum permitted limit of 10MB",
                code="FILE_TOO_LARGE",
                status_code=413,
            )

        # 2. Extract text using format-specific engine
        extractor = get_document_extractor(filename, content_type)
        raw_text = extractor.extract_text(file_bytes)

        # 3. Heuristic structured parsing
        structured_content = resume_parser.parse(raw_text)

        # 4. Save file to persistent storage
        relative_path, _ = await self.storage.save_file(
            file_content=file_bytes,
            filename=filename,
            subfolder=f"resumes/{user_id}",
        )

        # 5. Determine primary status (First resume is automatically primary)
        existing_resumes = await resume_repo.get_user_resumes(db, user_id)
        is_primary = set_as_primary or len(existing_resumes) == 0

        # 6. Persist to database
        resume = await resume_repo.create_resume(
            db=db,
            user_id=user_id,
            file_name=filename,
            file_path=relative_path,
            file_type=content_type,
            raw_text=raw_text,
            parsed_content=structured_content.model_dump(),
            is_primary=is_primary,
        )

        # 7. If primary, synchronize extracted skills and summary to user profile
        if is_primary:
            await self._sync_resume_to_profile(db, user_id, structured_content)

        return resume, structured_content

    async def get_user_resumes(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> Sequence[Resume]:
        return await resume_repo.get_user_resumes(db, user_id)

    async def get_resume(
        self, db: AsyncSession, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> Resume:
        resume = await resume_repo.get_by_id_and_user(db, resume_id, user_id)
        if not resume:
            raise NotFoundError("Resume not found or access denied")
        return resume

    async def set_primary_resume(
        self, db: AsyncSession, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> Resume:
        resume = await resume_repo.set_primary_resume(db, user_id, resume_id)
        if not resume:
            raise NotFoundError("Resume not found")

        # Sync profile with newly selected primary resume
        if resume.parsed_content:
            structured = StructuredResumeContent.model_validate(resume.parsed_content)
            await self._sync_resume_to_profile(db, user_id, structured)

        return resume

    async def update_resume_content(
        self,
        db: AsyncSession,
        resume_id: uuid.UUID,
        user_id: uuid.UUID,
        update_in: ResumeUpdateRequest,
    ) -> Resume:
        resume = await self.get_resume(db, resume_id, user_id)

        if update_in.is_primary is True:
            await resume_repo.set_primary_resume(db, user_id, resume_id)

        if update_in.parsed_content:
            resume.parsed_content = update_in.parsed_content.model_dump()
            db.add(resume)
            await db.flush()
            await db.refresh(resume)

        return resume

    async def delete_resume(
        self, db: AsyncSession, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        resume = await self.get_resume(db, resume_id, user_id)
        file_path = resume.file_path

        # Delete database record
        await resume_repo.delete(db, id=resume.id)

        # Delete file from storage
        await self.storage.delete_file(file_path)

    async def get_resume_file_bytes(
        self, db: AsyncSession, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> tuple[str, str, bytes]:
        resume = await self.get_resume(db, resume_id, user_id)
        content_bytes = await self.storage.get_file_bytes(resume.file_path)
        return resume.file_name, resume.file_type, content_bytes

    async def _sync_resume_to_profile(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        structured: StructuredResumeContent,
    ) -> None:
        profile = await user_service.get_profile(db, user_id)

        # Populate summary if empty
        if not profile.summary and structured.summary:
            profile.summary = structured.summary

        # Populate headline from primary experience role
        if not profile.headline and structured.work_experience:
            profile.headline = structured.work_experience[0].role

        # Populate location
        if not profile.location and structured.contact_info.location:
            profile.location = structured.contact_info.location

        # Populate contact links if empty
        if not profile.linkedin_url and structured.contact_info.linkedin_url:
            profile.linkedin_url = structured.contact_info.linkedin_url
        if not profile.github_url and structured.contact_info.github_url:
            profile.github_url = structured.contact_info.github_url

        db.add(profile)
        await db.flush()

        # Add detected skills to user profile
        from app.schemas.skill import UserSkillCreateRequest

        for skill_name in structured.skills[:20]:  # Seed top 20 skills
            await user_service.add_user_skill(
                db=db,
                user_id=user_id,
                skill_in=UserSkillCreateRequest(
                    skill_name=skill_name,
                    category="Technical",
                    proficiency="intermediate",
                ),
            )


resume_service = ResumeService()
