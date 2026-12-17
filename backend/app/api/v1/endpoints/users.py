import uuid
from typing import Sequence
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.preference import (
    JobPreferenceResponse,
    JobPreferenceUpdateRequest,
)
from app.schemas.profile import (
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.schemas.skill import (
    UserSkillCreateRequest,
    UserSkillResponse,
)
from app.schemas.user import (
    UserDetailResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.services.user_service import user_service

router = APIRouter()


@router.get(
    "/me",
    response_model=UserDetailResponse,
    summary="Get Current User Details",
    description="Returns complete authenticated user profile, linked job preferences, and verified skills.",
)
async def get_me(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserDetailResponse:
    user = await user_service.get_user_details(db, current_user.id)
    return UserDetailResponse.model_validate(user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update User Account",
    description="Updates primary account details such as full name and contact email.",
)
async def update_me(
    user_in: UserUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    updated = await user_service.update_user(db, current_user.id, user_in)
    return UserResponse.model_validate(updated)


@router.get(
    "/me/profile",
    response_model=UserProfileResponse,
    summary="Get Professional Profile",
)
async def get_profile(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    profile = await user_service.get_profile(db, current_user.id)
    return UserProfileResponse.model_validate(profile)


@router.put(
    "/me/profile",
    response_model=UserProfileResponse,
    summary="Update Professional Profile",
)
async def update_profile(
    profile_in: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    profile = await user_service.update_profile(db, current_user.id, profile_in)
    return UserProfileResponse.model_validate(profile)


@router.get(
    "/me/preferences",
    response_model=JobPreferenceResponse,
    summary="Get Job Matching Preferences",
)
async def get_preferences(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobPreferenceResponse:
    prefs = await user_service.get_preferences(db, current_user.id)
    return JobPreferenceResponse.model_validate(prefs)


@router.put(
    "/me/preferences",
    response_model=JobPreferenceResponse,
    summary="Update Job Matching Preferences",
)
async def update_preferences(
    prefs_in: JobPreferenceUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> JobPreferenceResponse:
    prefs = await user_service.update_preferences(db, current_user.id, prefs_in)
    return JobPreferenceResponse.model_validate(prefs)


@router.get(
    "/me/skills",
    response_model=list[UserSkillResponse],
    summary="List Candidate Skills",
)
async def list_skills(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Sequence[UserSkillResponse]:
    skills = await user_service.get_user_skills(db, current_user.id)
    return [UserSkillResponse.model_validate(s) for s in skills]


@router.post(
    "/me/skills",
    response_model=UserSkillResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add / Update Candidate Skill",
)
async def add_skill(
    skill_in: UserSkillCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserSkillResponse:
    user_skill = await user_service.add_user_skill(db, current_user.id, skill_in)
    return UserSkillResponse.model_validate(user_skill)


@router.delete(
    "/me/skills/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove Skill from Profile",
)
async def remove_skill(
    skill_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await user_service.remove_user_skill(db, current_user.id, skill_id)
