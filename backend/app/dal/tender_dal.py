from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dal.base import BaseDAL
from app.models.tender import Tender, TenderStatus


class TenderDAL(BaseDAL[Tender]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Tender, session)

    async def get_by_company(
        self, company_id, *, offset: int = 0, limit: int = 100
    ) -> Sequence[Tender]:
        stmt = (
            select(Tender)
            .where(Tender.company_id == company_id)
            .order_by(Tender.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_status(
        self, status: TenderStatus, *, offset: int = 0, limit: int = 100
    ) -> Sequence[Tender]:
        stmt = (
            select(Tender)
            .where(Tender.status == status)
            .order_by(Tender.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_documents(self, tender_id) -> Tender | None:
        stmt = (
            select(Tender)
            .where(Tender.id == tender_id)
            .options(selectinload(Tender.documents))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_requirements(self, tender_id) -> Tender | None:
        stmt = (
            select(Tender)
            .where(Tender.id == tender_id)
            .options(selectinload(Tender.requirements))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
