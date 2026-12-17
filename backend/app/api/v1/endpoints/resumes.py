import io
import uuid
from typing import Sequence
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.resume import (
    ResumeDetailResponse,
    ResumeResponse,
    ResumeUpdateRequest,
    StructuredResumeContent,
)
from app.services.resume_service import resume_service
from pydantic import BaseModel

router = APIRouter()


class ResumeUploadResponse(BaseModel):
    resume: ResumeResponse
    parsed_content: StructuredResumeContent


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and Parse Resume Document",
    description="Uploads a candidate resume in PDF or DOCX format, extracts raw text, executes structured parsing, and persists the resume record.",
)
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (.pdf or .docx)"),
    set_as_primary: bool = Form(default=False),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeUploadResponse:
    resume, structured = await resume_service.upload_and_parse_resume(
        db=db,
        user_id=current_user.id,
        upload_file=file,
        set_as_primary=set_as_primary,
    )
    return ResumeUploadResponse(
        resume=ResumeResponse.model_validate(resume),
        parsed_content=structured,
    )


@router.get(
    "",
    response_model=list[ResumeResponse],
    summary="List Candidate Resumes",
    description="Retrieves all resumes uploaded by the authenticated user, ordered with primary resume first.",
)
async def list_resumes(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Sequence[ResumeResponse]:
    resumes = await resume_service.get_user_resumes(db, current_user.id)
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    summary="Get Resume Details & Parsed Structure",
)
async def get_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeDetailResponse:
    resume = await resume_service.get_resume(db, resume_id, current_user.id)
    return ResumeDetailResponse(
        id=resume.id,
        user_id=resume.user_id,
        file_name=resume.file_name,
        file_path=resume.file_path,
        file_type=resume.file_type,
        is_primary=resume.is_primary,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        raw_text=resume.raw_text,
        parsed_content=StructuredResumeContent.model_validate(resume.parsed_content),
    )


@router.put(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    summary="Update Parsed Resume Content",
    description="Allows candidate to manually edit, refine, or correct structured resume items.",
)
async def update_resume(
    resume_id: uuid.UUID,
    update_in: ResumeUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeDetailResponse:
    updated = await resume_service.update_resume_content(
        db, resume_id, current_user.id, update_in
    )
    return ResumeDetailResponse(
        id=updated.id,
        user_id=updated.user_id,
        file_name=updated.file_name,
        file_path=updated.file_path,
        file_type=updated.file_type,
        is_primary=updated.is_primary,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        raw_text=updated.raw_text,
        parsed_content=StructuredResumeContent.model_validate(updated.parsed_content),
    )


@router.put(
    "/{resume_id}/primary",
    response_model=ResumeResponse,
    summary="Set Resume as Primary Master",
    description="Marks this resume as the candidate's default profile document for automatic job matching.",
)
async def set_primary_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeResponse:
    resume = await resume_service.set_primary_resume(db, resume_id, current_user.id)
    return ResumeResponse.model_validate(resume)


@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Resume Document",
)
async def delete_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await resume_service.delete_resume(db, resume_id, current_user.id)


@router.get(
    "/{resume_id}/download",
    summary="Download Original Resume File",
)
async def download_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    filename, content_type, file_bytes = await resume_service.get_resume_file_bytes(
        db, resume_id, current_user.id
    )
    import os
    import re
    safe_name = re.sub(r'[^A-Za-z0-9._\- ]+', '_', os.path.basename(filename or "resume.pdf")).strip() or "resume.pdf"
    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
