import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repo import user_repo
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest


class AuthService:
    """
    Authentication domain service managing registration, login, token lifecycle and security rules.
    """

    async def register(
        self, db: AsyncSession, register_in: UserRegisterRequest
    ) -> tuple[User, TokenResponse]:
        # 1. Check if user email already exists
        existing = await user_repo.get_by_email(db, register_in.email)
        if existing:
            raise ConflictError(f"User with email '{register_in.email}' already exists")

        # 2. Hash password and create user with default profile & preferences
        hashed_password = get_password_hash(register_in.password)
        user = await user_repo.create_user_with_defaults(
            db=db,
            email=register_in.email,
            hashed_password=hashed_password,
            full_name=register_in.full_name,
        )

        detailed_user = await user_repo.get_with_details(db, user.id)

        # 3. Generate token pair
        token_response = self._generate_token_response(user.id)
        return detailed_user or user, token_response

    async def authenticate(
        self, db: AsyncSession, login_in: UserLoginRequest
    ) -> tuple[User, TokenResponse]:
        user = await user_repo.get_by_email(db, login_in.email)
        if not user or not verify_password(login_in.password, user.hashed_password):
            raise AuthenticationError("Incorrect email or password")

        if not user.is_active:
            raise AuthenticationError("User account is disabled")

        detailed_user = await user_repo.get_with_details(db, user.id)
        token_response = self._generate_token_response(user.id)
        return detailed_user or user, token_response

    async def refresh_tokens(
        self, db: AsyncSession, refresh_token: str
    ) -> TokenResponse:
        # 1. Decode refresh token
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise AuthenticationError("Invalid refresh token payload")

        # 2. Verify user existence and active status
        user = await user_repo.get(db, uuid.UUID(user_id_str))
        if not user or not user.is_active:
            raise AuthenticationError("User account is inactive or not found")

        # 3. Return new token pair
        return self._generate_token_response(user.id)

    def _generate_token_response(self, user_id: uuid.UUID) -> TokenResponse:
        access_token = create_access_token(subject=user_id)
        refresh_token = create_refresh_token(subject=user_id)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


auth_service = AuthService()
