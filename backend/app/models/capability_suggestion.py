"""
AI-suggested capability records extracted from evidence uploads.

Lifecycle: PENDING → APPROVED (creates real Capability record) or REJECTED.
Admin can edit the suggested_data before approving.
"""
import uuid

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class CapabilitySuggestion(TimestampMixin, Base):
    __tablename__ = "capability_suggestions"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False, index=True,
    )

    # What capability type is being suggested
    capability_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
    )  # contract, personnel, financial, certification, equipment, partner

    # Status: pending → approved / rejected
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True,
    )  # pending, approved, rejected

    # AI-extracted structured data (matches the fields of the target capability table)
    suggested_data: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Human-readable summary of what AI found
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    # Confidence score from AI extraction (0.0 - 1.0)
    confidence: Mapped[float] = mapped_column(nullable=False, default=0.0)

    # Where this suggestion came from
    source_activity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tender_activities.id"), nullable=True,
    )
    source_tender_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=True,
    )
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("capability_events.id"), nullable=True,
    )

    # Original evidence text used for extraction
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    document_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # When approved: which capability record was created
    approved_capability_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True,
    )

    # Admin review
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True,
    )
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
