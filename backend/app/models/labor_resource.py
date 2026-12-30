import uuid

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class LaborResource(TimestampMixin, Base):
    __tablename__ = "labor_resources"

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    position: Mapped[str | None] = mapped_column(String(100), nullable=True)
    headcount: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_hours_quarterly: Mapped[int | None] = mapped_column(Integer, nullable=True)
    busy_hours: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True
    )
