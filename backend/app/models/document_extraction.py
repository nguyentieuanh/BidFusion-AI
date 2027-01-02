"""
Stage 1 Cache — lưu kết quả bóc tách PDF theo SHA-256 file hash.

Cùng 1 file HSMT upload bởi nhiều công ty/tài khoản → bóc tách 1 lần,
tái sử dụng xuyên suốt. Không liên kết FK với tender hay company.
"""
import uuid

from sqlalchemy import BigInteger, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class DocumentExtraction(TimestampMixin, Base):
    __tablename__ = "document_extractions"

    file_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True,
        comment="SHA-256 hex digest of the original PDF file",
    )
    file_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    total_pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extraction_method: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="pymupdf | vnpt_ocr",
    )
    toc: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    requirements: Mapped[list | None] = mapped_column(JSON, nullable=True)
    tender_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    markdown_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_role: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="hsmt | thong_bao | ky_thuat",
    )
