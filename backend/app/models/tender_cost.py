import uuid

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class TenderCost(TimestampMixin, Base):
    __tablename__ = "tender_costs"

    tender_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=True
    )
    item_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    amount: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    sort_order: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
