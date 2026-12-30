import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.dal.user_dal import UserDAL
from app.models.user import User, UserStatus
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.dal = UserDAL(session)
        self.session = session

    async def register(self, data: RegisterRequest) -> User:
        if await self.dal.get_by_email(data.email):
            raise ConflictException("Email already registered")
        if await self.dal.get_by_username(data.username):
            raise ConflictException("Username already taken")

        user = await self.dal.create(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )
        await self.session.commit()
        return user

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.dal.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password")
        if user.status != UserStatus.ACTIVE:
            raise ForbiddenException("Account is not active. Please wait for admin approval.")

        token = create_access_token(data={"sub": str(user.id), "role": user.role.value})
        return TokenResponse(access_token=token)

    async def approve_user(self, user_id: uuid.UUID) -> User:
        user = await self.dal.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        if user.status != UserStatus.WAITING:
            raise BadRequestException(f"Cannot approve user with status '{user.status.value}'")

        user = await self.dal.update(user_id, status=UserStatus.ACTIVE)
        await self.session.commit()
        return user

    async def reject_user(self, user_id: uuid.UUID) -> User:
        user = await self.dal.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        if user.status != UserStatus.WAITING:
            raise BadRequestException(f"Cannot reject user with status '{user.status.value}'")

        user = await self.dal.update(user_id, status=UserStatus.DEACTIVE)
        await self.session.commit()
        return user

    async def deactivate_user(self, user_id: uuid.UUID) -> User:
        user = await self.dal.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        if user.status != UserStatus.ACTIVE:
            raise BadRequestException(f"Cannot deactivate user with status '{user.status.value}'")

        user = await self.dal.update(user_id, status=UserStatus.DEACTIVE)
        await self.session.commit()
        return user
