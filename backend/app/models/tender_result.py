import uuid
from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class TenderResult(TimestampMixin, Base):
    __tablename__ = "tender_results"

    tender_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=True
    )
    tender_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    procuring_entity: Mapped[str | None] = mapped_column(String(500), nullable=True)
    result: Mapped[str | None] = mapped_column(String(50), nullable=True)
    bid_price: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    winning_price: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    estimated_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True
    )
