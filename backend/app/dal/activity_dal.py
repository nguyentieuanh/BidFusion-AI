import uuid
from typing import Sequence

from sqlalchemy import select, func, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.dal.tender_deletion_dal import TenderDeletionDAL
from app.models.tender_activity import TenderActivity


class ActivityDAL(BaseDAL[TenderActivity]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(TenderActivity, session)

    async def get_by_tender(self, tender_id: uuid.UUID) -> Sequence[TenderActivity]:
        stmt = select(TenderActivity).where(
            TenderActivity.tender_id == tender_id
        ).order_by(TenderActivity.weight.desc(), TenderActivity.created_at)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_visible_by_tender(self, tender_id: uuid.UUID) -> Sequence[TenderActivity]:
        deletions = await TenderDeletionDAL(self.session).active(tender_id)
        hidden_requirements = {d.requirement_id for d in deletions if d.requirement_id}
        hidden_ids = {d.activity_id for d in deletions if d.activity_id}
        return [
            a for a in await self.get_by_tender(tender_id)
            if a.requirement_id not in hidden_requirements and a.id not in hidden_ids
        ]

    async def delete_ai_generated(self, tender_id: uuid.UUID, keep_requirements: set[str] | None = None) -> int:
        """keep_requirements: việc của tiêu chí đang bị xoá mềm được giữ nguyên để khôi phục."""
        stmt = delete(TenderActivity).where(
            TenderActivity.tender_id == tender_id,
            TenderActivity.ai_generated == True,
        )
        if keep_requirements:
            stmt = stmt.where(or_(
                TenderActivity.requirement_id.is_(None),
                TenderActivity.requirement_id.not_in(keep_requirements),
            ))
        result = await self.session.execute(stmt)
        return result.rowcount
