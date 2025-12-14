"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2025-11-13 22:41:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create properties table
    op.create_table(
        'properties',
        sa.Column('property_id', sa.String(36), primary_key=True),
        sa.Column('legal_description', sa.Text(), nullable=False),
        sa.Column('jurisdiction', sa.String(255), nullable=False),
        sa.Column('address_street', sa.String(255), nullable=True),
        sa.Column('address_city', sa.String(100), nullable=True),
        sa.Column('address_state', sa.String(50), nullable=True),
        sa.Column('address_zip_code', sa.String(20), nullable=True),
        sa.Column('address_country', sa.String(50), nullable=True, server_default='USA'),
        sa.Column('parcel_number', sa.String(100), nullable=True),
        sa.Column('current_owner_id', sa.String(36), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now())
    )
    op.create_index('ix_properties_jurisdiction', 'properties', ['jurisdiction'])
    op.create_index('ix_properties_parcel_number', 'properties', ['parcel_number'])
    
    # Create documents table
    op.create_table(
        'documents',
        sa.Column('document_id', sa.String(36), primary_key=True),
        sa.Column('property_id', sa.String(36), sa.ForeignKey('properties.property_id'), nullable=False),
        sa.Column('document_type', sa.String(50), nullable=False),
        sa.Column('original_filename', sa.String(255), nullable=False),
        sa.Column('storage_location', sa.String(512), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.Column('uploaded_by', sa.String(255), nullable=False),
        sa.Column('page_count', sa.Integer(), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('processing_status', sa.String(50), nullable=False, server_default='uploaded'),
        sa.Column('ocr_result', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now())
    )
    op.create_index('ix_documents_property_id', 'documents', ['property_id'])
    
    # Create entities table
    op.create_table(
        'entities',
        sa.Column('entity_id', sa.String(36), primary_key=True),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.document_id'), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('normalized_value', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('position_start', sa.Integer(), nullable=True),
        sa.Column('position_end', sa.Integer(), nullable=True),
        sa.Column('position_page', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now())
    )
    op.create_index('ix_entities_document_id', 'entities', ['document_id'])
    
    # Create relationships table
    op.create_table(
        'relationships',
        sa.Column('relationship_id', sa.String(36), primary_key=True),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.document_id'), nullable=False),
        sa.Column('relationship_type', sa.String(50), nullable=False),
        sa.Column('source_entity_id', sa.String(36), sa.ForeignKey('entities.entity_id'), nullable=False),
        sa.Column('target_entity_id', sa.String(36), sa.ForeignKey('entities.entity_id'), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now())
    )
    op.create_index('ix_relationships_document_id', 'relationships', ['document_id'])
    
    # Create transactions table
    op.create_table(
        'transactions',
        sa.Column('transaction_id', sa.String(36), primary_key=True),
        sa.Column('property_id', sa.String(36), sa.ForeignKey('properties.property_id'), nullable=False),
        sa.Column('transaction_date', sa.DateTime(), nullable=False),
        sa.Column('transaction_type', sa.String(50), nullable=False),
        sa.Column('grantor_id', sa.String(36), nullable=False),
        sa.Column('grantee_id', sa.String(36), nullable=False),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.document_id'), nullable=False),
        sa.Column('legal_description', sa.Text(), nullable=False),
        sa.Column('consideration', sa.Float(), nullable=True),
        sa.Column('recording_date', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now())
    )
    op.create_index('ix_transactions_property_id', 'transactions', ['property_id'])
    op.create_index('ix_transactions_transaction_date', 'transactions', ['transaction_date'])
    
    # Create encumbrances table
    op.create_table(
        'encumbrances',
        sa.Column('encumbrance_id', sa.String(36), primary_key=True),
        sa.Column('property_id', sa.String(36), sa.ForeignKey('properties.property_id'), nullable=False),
        sa.Column('encumbrance_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='active'),
        sa.Column('recording_date', sa.DateTime(), nullable=False),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.document_id'), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Float(), nullable=True),
        sa.Column('release_date', sa.DateTime(), nullable=True),
        sa.Column('creditor_id', sa.String(36), nullable=True),
        sa.Column('debtor_id', sa.String(36), nullable=True),
        sa.Column('requires_manual_review', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now())
    )
    op.create_index('ix_encumbrances_property_id', 'encumbrances', ['property_id'])
    op.create_index('ix_encumbrances_recording_date', 'encumbrances', ['recording_date'])
    
    # Create validation_results table
    op.create_table(
        'validation_results',
        sa.Column('result_id', sa.String(36), primary_key=True),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.document_id'), nullable=False),
        sa.Column('is_valid', sa.Boolean(), nullable=False),
        sa.Column('applied_rules', sa.JSON(), nullable=False),
        sa.Column('validated_at', sa.DateTime(), nullable=False, server_default=sa.func.now())
    )
    op.create_index('ix_validation_results_document_id', 'validation_results', ['document_id'])
    
    # Create validation_issues table
    op.create_table(
        'validation_issues',
        sa.Column('issue_id', sa.String(36), primary_key=True),
        sa.Column('result_id', sa.String(36), sa.ForeignKey('validation_results.result_id'), nullable=False),
        sa.Column('rule_id', sa.String(100), nullable=False),
        sa.Column('severity', sa.String(50), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('affected_entity_ids', sa.JSON(), nullable=False),
        sa.Column('remediation', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now())
    )
    op.create_index('ix_validation_issues_result_id', 'validation_issues', ['result_id'])


def downgrade() -> None:
    op.drop_table('validation_issues')
    op.drop_table('validation_results')
    op.drop_table('encumbrances')
    op.drop_table('transactions')
    op.drop_table('relationships')
    op.drop_table('entities')
    op.drop_table('documents')
    op.drop_table('properties')
