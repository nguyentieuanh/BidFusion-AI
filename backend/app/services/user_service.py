import uuid
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.dal.user_dal import UserDAL
from app.models.user import User, UserStatus


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.dal = UserDAL(session)

    async def get_user(self, user_id: uuid.UUID) -> User:
        user = await self.dal.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        return user

    async def list_users(
        self, *, offset: int = 0, limit: int = 100
    ) -> Sequence[User]:
        return await self.dal.get_all(offset=offset, limit=limit)

    async def list_pending_users(
        self, *, offset: int = 0, limit: int = 100
    ) -> Sequence[User]:
        return await self.dal.get_by_status(UserStatus.WAITING, offset=offset, limit=limit)

    async def count_users(self) -> int:
        return await self.dal.count()
