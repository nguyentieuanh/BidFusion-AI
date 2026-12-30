import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.ai_task import AITask


class AITaskDAL(BaseDAL[AITask]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AITask, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[AITask]:
        stmt = select(AITask).where(AITask.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_name(self, name: str, company_id: uuid.UUID) -> AITask | None:
        stmt = select(AITask).where(AITask.name == name, AITask.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active(self, company_id: uuid.UUID) -> Sequence[AITask]:
        stmt = select(AITask).where(AITask.company_id == company_id, AITask.is_active == True)
        result = await self.session.execute(stmt)
        return result.scalars().all()
