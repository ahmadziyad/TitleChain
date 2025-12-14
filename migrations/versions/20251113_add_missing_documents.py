"""Add missing documents table

Revision ID: 20251113_add_missing_documents
Revises: 20251113_initial_schema
Create Date: 2025-11-13

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251113_add_missing_documents'
down_revision = '20251113_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add missing_documents table"""
    op.create_table(
        'missing_documents',
        sa.Column('missing_doc_id', sa.String(36), primary_key=True),
        sa.Column('property_id', sa.String(36), sa.ForeignKey('properties.property_id'), nullable=False, index=True),
        sa.Column('document_type', sa.Enum(
            'DEED', 'MORTGAGE', 'LIEN', 'RELEASE', 'EASEMENT', 'PROBATE', 'SURVEY', 'UNKNOWN',
            name='documenttype'
        ), nullable=False),
        sa.Column('reason', sa.Text, nullable=False),
        sa.Column('expected_date_range_start', sa.DateTime, nullable=True),
        sa.Column('expected_date_range_end', sa.DateTime, nullable=True),
        sa.Column('related_parties', postgresql.JSON, nullable=True),
        sa.Column('suggested_source', sa.String(255), nullable=True),
        sa.Column('priority', sa.Integer, nullable=False, default=5),
        sa.Column('is_resolved', sa.Boolean, nullable=False, default=False),
        sa.Column('resolved_at', sa.DateTime, nullable=True),
        sa.Column('resolved_by_document_id', sa.String(36), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False)
    )
    
    # Create index on property_id and is_resolved for efficient queries
    op.create_index(
        'ix_missing_documents_property_resolved',
        'missing_documents',
        ['property_id', 'is_resolved']
    )


def downgrade() -> None:
    """Remove missing_documents table"""
    op.drop_index('ix_missing_documents_property_resolved', table_name='missing_documents')
    op.drop_table('missing_documents')
