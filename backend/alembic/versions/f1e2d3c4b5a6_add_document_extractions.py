"""add_document_extractions — Stage 1 cache by SHA-256 file hash

Revision ID: f1e2d3c4b5a6
Revises: a1b2c3d4e5f6
Create Date: 2027-01-02 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision: str = 'f1e2d3c4b5a6'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'document_extractions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('file_hash', sa.String(64), nullable=False, unique=True, index=True,
                  comment='SHA-256 hex digest of the original PDF file'),
        sa.Column('file_name', sa.String(500), nullable=True),
        sa.Column('file_size', sa.BigInteger(), nullable=True),
        sa.Column('total_pages', sa.Integer(), nullable=True),
        sa.Column('extraction_method', sa.String(50), nullable=True,
                  comment='pymupdf | vnpt_ocr'),
        sa.Column('toc', sa.JSON(), nullable=True),
        sa.Column('requirements', sa.JSON(), nullable=True),
        sa.Column('tender_info', sa.JSON(), nullable=True),
        sa.Column('markdown_content', sa.Text(), nullable=True),
        sa.Column('pdf_role', sa.String(50), nullable=True,
                  comment='hsmt | thong_bao | ky_thuat'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(),
                  onupdate=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('document_extractions')
