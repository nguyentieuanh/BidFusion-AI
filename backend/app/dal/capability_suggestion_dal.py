import uuid
from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.capability_suggestion import CapabilitySuggestion


class CapabilitySuggestionDAL(BaseDAL[CapabilitySuggestion]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(CapabilitySuggestion, session)

    async def get_by_company(
        self, company_id: uuid.UUID, *, status: str | None = None,
        offset: int = 0, limit: int = 50,
    ) -> Sequence[CapabilitySuggestion]:
        stmt = (
            select(CapabilitySuggestion)
            .where(CapabilitySuggestion.company_id == company_id)
        )
        if status:
            stmt = stmt.where(CapabilitySuggestion.status == status)
        stmt = stmt.order_by(CapabilitySuggestion.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_pending(self, company_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(CapabilitySuggestion.id))
            .where(CapabilitySuggestion.company_id == company_id)
            .where(CapabilitySuggestion.status == "pending")
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()
