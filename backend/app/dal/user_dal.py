from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.user import User, UserStatus


class UserDAL(BaseDAL[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_status(
        self, status: UserStatus, *, offset: int = 0, limit: int = 100
    ) -> Sequence[User]:
        stmt = select(User).where(User.status == status).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()
