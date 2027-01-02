"""add_tender_deletions

Revision ID: c3d4e5f6a7b8
Revises: f1e2d3c4b5a6
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "f1e2d3c4b5a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tender_deletions",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("tender_id", sa.UUID(), sa.ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("requirement_id", sa.String(length=50), nullable=True),
        sa.Column("activity_id", sa.UUID(), sa.ForeignKey("tender_activities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("deleted_by_id", sa.UUID(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("deleted_by_name", sa.String(length=255), nullable=False),
        sa.Column("restored_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("restored_by_name", sa.String(length=255), nullable=True),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index(op.f("ix_tender_deletions_tender_id"), "tender_deletions", ["tender_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_tender_deletions_tender_id"), table_name="tender_deletions")
    op.drop_table("tender_deletions")
