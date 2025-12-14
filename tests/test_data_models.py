"""Tests for data models and storage layer"""

import pytest
from datetime import datetime
from src.models import (
    Document, DocumentType, ProcessingStatus,
    Property, Address,
    Entity, EntityType, TextPosition,
    Transaction, TransactionType,
    Encumbrance, EncumbranceType, EncumbranceStatus,
    ValidationResult, ValidationIssue, ValidationSeverity
)


def test_document_model():
    """Test Document model creation"""
    doc = Document(
        document_id="doc-123",
        property_id="prop-456",
        document_type=DocumentType.DEED,
        original_filename="deed.pdf",
        storage_location="s3://bucket/deed.pdf",
        uploaded_at=datetime.utcnow(),
        uploaded_by="user@example.com",
        page_count=5,
        file_size=1024000,
        processing_status=ProcessingStatus.UPLOADED
    )
    
    assert doc.document_id == "doc-123"
    assert doc.document_type == DocumentType.DEED
    assert doc.processing_status == ProcessingStatus.UPLOADED


def test_property_model():
    """Test Property model creation"""
    address = Address(
        street="123 Main St",
        city="Austin",
        state="TX",
        zip_code="78701"
    )
    
    prop = Property(
        property_id="prop-123",
        legal_description="Lot 1, Block 2, Example Subdivision",
        jurisdiction="Travis County, TX",
        address=address,
        parcel_number="12345"
    )
    
    assert prop.property_id == "prop-123"
    assert prop.address.city == "Austin"
    assert prop.jurisdiction == "Travis County, TX"


def test_entity_model():
    """Test Entity model creation"""
    position = TextPosition(start=0, end=10, page=1)
    
    entity = Entity(
        entity_id="entity-123",
        document_id="doc-456",
        entity_type=EntityType.PERSON,
        value="John Doe",
        normalized_value="john doe",
        confidence=0.95,
        position=position
    )
    
    assert entity.entity_id == "entity-123"
    assert entity.entity_type == EntityType.PERSON
    assert entity.confidence == 0.95


def test_transaction_model():
    """Test Transaction model creation"""
    trans = Transaction(
        transaction_id="trans-123",
        property_id="prop-456",
        transaction_date=datetime.utcnow(),
        transaction_type=TransactionType.DEED,
        grantor_id="entity-1",
        grantee_id="entity-2",
        document_id="doc-789",
        legal_description="Lot 1, Block 2",
        consideration=250000.0
    )
    
    assert trans.transaction_id == "trans-123"
    assert trans.transaction_type == TransactionType.DEED
    assert trans.consideration == 250000.0


def test_encumbrance_model():
    """Test Encumbrance model creation"""
    enc = Encumbrance(
        encumbrance_id="enc-123",
        property_id="prop-456",
        encumbrance_type=EncumbranceType.MORTGAGE,
        status=EncumbranceStatus.ACTIVE,
        recording_date=datetime.utcnow(),
        document_id="doc-789",
        priority=1,
        amount=200000.0,
        creditor_id="entity-1",
        debtor_id="entity-2"
    )
    
    assert enc.encumbrance_id == "enc-123"
    assert enc.encumbrance_type == EncumbranceType.MORTGAGE
    assert enc.status == EncumbranceStatus.ACTIVE
    assert enc.amount == 200000.0


def test_validation_models():
    """Test ValidationResult and ValidationIssue models"""
    issue = ValidationIssue(
        issue_id="issue-123",
        rule_id="rule-001",
        severity=ValidationSeverity.HIGH,
        description="Missing legal description",
        affected_entity_ids=["entity-1"],
        remediation="Add legal description to document"
    )
    
    result = ValidationResult(
        result_id="result-123",
        document_id="doc-456",
        is_valid=False,
        issues=[issue],
        applied_rules=["rule-001", "rule-002"]
    )
    
    assert result.result_id == "result-123"
    assert result.is_valid is False
    assert len(result.issues) == 1
    assert result.issues[0].severity == ValidationSeverity.HIGH
