import uuid
from collections.abc import AsyncGenerator
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repo import user_repo

security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token_auth: HTTPAuthorizationCredentials | None = Depends(security_scheme),
) -> User:
    """
    Extracts Bearer token from Authorization header, decodes user UUID and verifies user state.
    """
    if not token_auth or not token_auth.credentials:
        raise AuthenticationError("Authorization header with Bearer token is required")

    payload = decode_token(token_auth.credentials, expected_type="access")
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise AuthenticationError("Invalid token subject")

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise AuthenticationError("Invalid user identity format")

    user = await user_repo.get_with_details(db, user_id)
    if not user:
        raise AuthenticationError("User associated with this token no longer exists")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Ensures the authenticated user has not been deactivated.
    """
    if not current_user.is_active:
        raise AuthenticationError("User account is inactive")
    return current_user
