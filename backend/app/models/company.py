from datetime import date

from sqlalchemy import BigInteger, Date, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Company(TimestampMixin, Base):
    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    settings: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)

    # New fields
    short_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tax_code: Mapped[str | None] = mapped_column(String(50), nullable=True, unique=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    representative: Mapped[str | None] = mapped_column(String(255), nullable=True)
    representative_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    established_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    charter_capital: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    industry: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    parent_company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    filter_profile: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    users: Mapped[list["User"]] = relationship("User", back_populates="company")
    tenders: Mapped[list["Tender"]] = relationship("Tender", back_populates="company")
    contracts: Mapped[list["Contract"]] = relationship("Contract", backref="company")
    personnel_list: Mapped[list["Personnel"]] = relationship("Personnel", backref="company")
    financials_list: Mapped[list["Financial"]] = relationship("Financial", backref="company")
    certifications_list: Mapped[list["Certification"]] = relationship("Certification", backref="company")
    equipment_list: Mapped[list["Equipment"]] = relationship("Equipment", backref="company")
    partners_list: Mapped[list["Partner"]] = relationship("Partner", backref="company")
