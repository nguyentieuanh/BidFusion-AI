from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dal.base import BaseDAL
from app.models.company import Company


class CompanyDAL(BaseDAL[Company]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Company, session)

    async def get_by_tax_code(self, tax_code: str) -> Company | None:
        stmt = select(Company).where(Company.tax_code == tax_code)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Company | None:
        stmt = select(Company).where(Company.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
