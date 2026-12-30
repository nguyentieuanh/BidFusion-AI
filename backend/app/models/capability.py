import uuid
from datetime import date

from sqlalchemy import BigInteger, Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Contract(TimestampMixin, Base):
    __tablename__ = "contracts"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    contract_name: Mapped[str] = mapped_column(String(500), nullable=False)
    client_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contract_value: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # New fields
    contract_number: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    signed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), default="completed", nullable=True)
    acceptance_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    relevant_keywords: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Personnel(TimestampMixin, Base):
    __tablename__ = "personnel"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qualification: Mapped[str | None] = mapped_column(String(255), nullable=True)
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # New fields
    certifications: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    cert_expiry: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    education: Mapped[str | None] = mapped_column(String(500), nullable=True)
    projects_participated: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    availability: Mapped[str | None] = mapped_column(String(50), default="available", nullable=True)


class Financial(TimestampMixin, Base):
    __tablename__ = "financials"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    revenue: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    profit: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    equity: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    credit_line: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # New fields
    total_assets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    audited: Mapped[bool | None] = mapped_column(Boolean, default=False, nullable=True)
    auditor: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Certification(TimestampMixin, Base):
    __tablename__ = "certifications"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    cert_name: Mapped[str] = mapped_column(String(500), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # New fields
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), default="valid", nullable=True)


class Equipment(TimestampMixin, Base):
    __tablename__ = "equipment"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    equipment_name: Mapped[str] = mapped_column(String(500), nullable=False)
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    condition: Mapped[str | None] = mapped_column(String(100), nullable=True)
    capacity: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # New fields
    status_label: Mapped[str | None] = mapped_column(String(100), nullable=True)


class Partner(TimestampMixin, Base):
    __tablename__ = "partners"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False
    )
    partner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    partnership_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # New fields
    capability: Mapped[str | None] = mapped_column(Text, nullable=True)
    cooperation_since: Mapped[str | None] = mapped_column(String(50), nullable=True)
    cooperation_history: Mapped[str | None] = mapped_column(Text, nullable=True)
