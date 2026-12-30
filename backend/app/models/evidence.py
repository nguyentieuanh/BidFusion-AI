import uuid

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class EvidenceMatch(TimestampMixin, Base):
    __tablename__ = "evidence_matches"

    requirement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("extracted_requirements.id"), nullable=False
    )
    capability_type: Mapped[str] = mapped_column(String(50), nullable=False)
    capability_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    keyword_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    semantic_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    llm_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    final_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    requirement: Mapped["ExtractedRequirement"] = relationship(
        "ExtractedRequirement", back_populates="evidence_matches"
    )
