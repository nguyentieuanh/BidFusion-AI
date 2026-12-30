import uuid

from sqlalchemy import BigInteger, Boolean, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Workflow(TimestampMixin, Base):
    __tablename__ = "workflows"

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    applies_to: Mapped[str | None] = mapped_column(String(100), nullable=True)
    creator_role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    approver_level1_role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    approver_level2_role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    value_threshold_for_level2: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    deadline_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True
    )
