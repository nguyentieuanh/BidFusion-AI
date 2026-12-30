import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class NotificationConfig(TimestampMixin, Base):
    __tablename__ = "notification_configs"

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trigger_event: Mapped[str | None] = mapped_column(String(100), nullable=True)
    days_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recipient_role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    channels: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True
    )
