import uuid
from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.tender_deletion import TenderDeletion

_ACTIVE = (TenderDeletion.restored_at.is_(None), TenderDeletion.superseded_at.is_(None))


class TenderDeletionDAL(BaseDAL[TenderDeletion]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(TenderDeletion, session)

    async def history(self, tender_id: uuid.UUID) -> Sequence[TenderDeletion]:
        stmt = select(TenderDeletion).where(TenderDeletion.tender_id == tender_id).order_by(
            TenderDeletion.created_at.desc()
        )
        return (await self.session.execute(stmt)).scalars().all()

    async def active(self, tender_id: uuid.UUID) -> Sequence[TenderDeletion]:
        stmt = select(TenderDeletion).where(TenderDeletion.tender_id == tender_id, *_ACTIVE)
        return (await self.session.execute(stmt)).scalars().all()

    async def hidden_requirement_ids(self, tender_id: uuid.UUID) -> set[str]:
        return {d.requirement_id for d in await self.active(tender_id) if d.requirement_id}

    async def supersede_requirements(self, tender_id: uuid.UUID) -> None:
        await self.session.execute(
            update(TenderDeletion)
            .where(TenderDeletion.tender_id == tender_id, TenderDeletion.requirement_id.is_not(None), *_ACTIVE)
            .values(superseded_at=datetime.now(timezone.utc))
        )
