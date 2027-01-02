"""add_capability_suggestions

Revision ID: a1b2c3d4e5f6
Revises: da918dd8f55c
Create Date: 2027-01-01 23:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'da918dd8f55c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('capability_suggestions',
        sa.Column('company_id', sa.UUID(), nullable=False),
        sa.Column('capability_type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('suggested_data', sa.JSON(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('source_activity_id', sa.UUID(), nullable=True),
        sa.Column('source_tender_id', sa.UUID(), nullable=True),
        sa.Column('source_event_id', sa.UUID(), nullable=True),
        sa.Column('evidence_text', sa.Text(), nullable=True),
        sa.Column('document_type', sa.String(length=50), nullable=True),
        sa.Column('approved_capability_id', sa.UUID(), nullable=True),
        sa.Column('reviewed_by', sa.UUID(), nullable=True),
        sa.Column('review_note', sa.Text(), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['source_activity_id'], ['tender_activities.id'], ),
        sa.ForeignKeyConstraint(['source_event_id'], ['capability_events.id'], ),
        sa.ForeignKeyConstraint(['source_tender_id'], ['tenders.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_capability_suggestions_company_id'), 'capability_suggestions', ['company_id'], unique=False)
    op.create_index(op.f('ix_capability_suggestions_status'), 'capability_suggestions', ['status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_capability_suggestions_status'), table_name='capability_suggestions')
    op.drop_index(op.f('ix_capability_suggestions_company_id'), table_name='capability_suggestions')
    op.drop_table('capability_suggestions')
