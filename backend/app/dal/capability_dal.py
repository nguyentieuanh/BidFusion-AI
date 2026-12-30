import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.capability import (
    Certification,
    Contract,
    Equipment,
    Financial,
    Partner,
    Personnel,
)


class ContractDAL(BaseDAL[Contract]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Contract, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Contract]:
        stmt = select(Contract).where(Contract.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class PersonnelDAL(BaseDAL[Personnel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Personnel, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Personnel]:
        stmt = select(Personnel).where(Personnel.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class FinancialDAL(BaseDAL[Financial]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Financial, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Financial]:
        stmt = select(Financial).where(Financial.company_id == company_id).order_by(Financial.year.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()


class CertificationDAL(BaseDAL[Certification]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Certification, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Certification]:
        stmt = select(Certification).where(Certification.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class EquipmentDAL(BaseDAL[Equipment]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Equipment, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Equipment]:
        stmt = select(Equipment).where(Equipment.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class PartnerDAL(BaseDAL[Partner]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Partner, session)

    async def get_by_company(self, company_id: uuid.UUID) -> Sequence[Partner]:
        stmt = select(Partner).where(Partner.company_id == company_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()
