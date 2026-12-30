import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class GateStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ApprovalGate(TimestampMixin, Base):
    __tablename__ = "approval_gates"

    tender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=False
    )
    gate_name: Mapped[str] = mapped_column(String(255), nullable=False)
    gate_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[GateStatus] = mapped_column(
        Enum(GateStatus, native_enum=False), default=GateStatus.PENDING, nullable=False
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class ApprovalDecision(TimestampMixin, Base):
    __tablename__ = "approval_decisions"

    gate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("approval_gates.id"), nullable=False
    )
    decided_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    decision: Mapped[GateStatus] = mapped_column(
        Enum(GateStatus, native_enum=False), nullable=False
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
