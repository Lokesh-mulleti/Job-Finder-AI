from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.auth import (
    RefreshTokenRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.schemas.user import UserDetailResponse, UserResponse
from app.services.auth_service import auth_service
from pydantic import BaseModel

router = APIRouter()


class AuthResponse(BaseModel):
    user: UserDetailResponse
    tokens: TokenResponse


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register Candidate Account",
    description="Creates a new user, initializes their profile and job preferences, and issues an initial JWT token pair.",
)
async def register(
    register_in: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    user, tokens = await auth_service.register(db, register_in)
    return AuthResponse(user=UserDetailResponse.model_validate(user), tokens=tokens)


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate User",
    description="Validates email and password credentials and issues a new JWT access & refresh token pair.",
)
async def login(
    login_in: UserLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    user, tokens = await auth_service.authenticate(db, login_in)
    return AuthResponse(user=UserDetailResponse.model_validate(user), tokens=tokens)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh Access Token",
    description="Exchanges a valid refresh token for a newly minted JWT token pair.",
)
async def refresh_tokens(
    refresh_in: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    return await auth_service.refresh_tokens(db, refresh_in.refresh_token)
