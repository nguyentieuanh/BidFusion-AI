import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.dal.user_dal import UserDAL
from app.models.user import User, UserRole, UserStatus

security_scheme = HTTPBearer()

DBSession = Annotated[AsyncSession, Depends(get_async_session)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security_scheme)],
    session: DBSession,
) -> User:
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise UnauthorizedException("Invalid or expired token")

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise UnauthorizedException("Invalid token payload")

    dal = UserDAL(session)
    user = await dal.get_by_id(uuid.UUID(user_id_str))
    if not user:
        raise UnauthorizedException("User not found")
    if user.status != UserStatus.ACTIVE:
        raise ForbiddenException("Account is not active")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(current_user: CurrentUser) -> User:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenException("Admin access required")
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]
