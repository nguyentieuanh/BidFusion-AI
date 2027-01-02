"""
Lịch sử xoá mềm tiêu chí / việc cần làm của gói thầu.

Bản ghi đang hiệu lực (ẩn nội dung) khi chưa được khôi phục và chưa bị phân tích lại thay thế.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class TenderDeletion(TimestampMixin, Base):
    __tablename__ = "tender_deletions"

    tender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    # Đúng một trong hai: tiêu chí (ẩn cả 3 tab) hoặc việc tự thêm không gắn tiêu chí
    requirement_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    activity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tender_activities.id", ondelete="SET NULL"), nullable=True,
    )

    label: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    deleted_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    deleted_by_name: Mapped[str] = mapped_column(String(255), nullable=False)
    restored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    restored_by_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Đặt khi phân tích lại: mã tiêu chí được đánh số mới nên dấu xoá cũ hết hiệu lực
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
