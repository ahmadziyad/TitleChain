"""SQLAlchemy ORM models for PostgreSQL"""

from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime,
    Text, ForeignKey, Enum as SQLEnum, JSON
)
from sqlalchemy.orm import relationship
from src.infrastructure.database import Base
from src.models import (
    DocumentType, ProcessingStatus, EntityType, RelationshipType,
    TransactionType, EncumbranceType, EncumbranceStatus, ValidationSeverity
)


class DocumentModel(Base):
    """Document table"""
    __tablename__ = "documents"
    
    document_id = Column(String(36), primary_key=True)
    property_id = Column(String(36), ForeignKey("properties.property_id"), nullable=False, index=True)
    document_type = Column(SQLEnum(DocumentType), nullable=False)
    original_filename = Column(String(255), nullable=False)
    storage_location = Column(String(512), nullable=False)
    uploaded_at = Column(DateTime, nullable=False)
    uploaded_by = Column(String(255), nullable=False)
    page_count = Column(Integer, nullable=False)
    file_size = Column(Integer, nullable=False)
    processing_status = Column(SQLEnum(ProcessingStatus), nullable=False, default=ProcessingStatus.UPLOADED)
    ocr_result = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property = relationship("PropertyModel", back_populates="documents")
    entities = relationship("EntityModel", back_populates="document", cascade="all, delete-orphan")
    relationships = relationship("RelationshipModel", back_populates="document", cascade="all, delete-orphan")
    validation_results = relationship("ValidationResultModel", back_populates="document", cascade="all, delete-orphan")


class PropertyModel(Base):
    """Property table"""
    __tablename__ = "properties"
    
    property_id = Column(String(36), primary_key=True)
    legal_description = Column(Text, nullable=False)
    jurisdiction = Column(String(255), nullable=False, index=True)
    address_street = Column(String(255), nullable=True)
    address_city = Column(String(100), nullable=True)
    address_state = Column(String(50), nullable=True)
    address_zip_code = Column(String(20), nullable=True)
    address_country = Column(String(50), nullable=True, default="USA")
    parcel_number = Column(String(100), nullable=True, index=True)
    current_owner_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    documents = relationship("DocumentModel", back_populates="property", cascade="all, delete-orphan")
    transactions = relationship("TransactionModel", back_populates="property", cascade="all, delete-orphan")
    encumbrances = relationship("EncumbranceModel", back_populates="property", cascade="all, delete-orphan")
    missing_documents = relationship("MissingDocumentModel", back_populates="property", cascade="all, delete-orphan")


class EntityModel(Base):
    """Entity table"""
    __tablename__ = "entities"
    
    entity_id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.document_id"), nullable=False, index=True)
    entity_type = Column(SQLEnum(EntityType), nullable=False)
    value = Column(Text, nullable=False)
    normalized_value = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    position_start = Column(Integer, nullable=True)
    position_end = Column(Integer, nullable=True)
    position_page = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    document = relationship("DocumentModel", back_populates="entities")


class RelationshipModel(Base):
    """Relationship table"""
    __tablename__ = "relationships"
    
    relationship_id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.document_id"), nullable=False, index=True)
    relationship_type = Column(SQLEnum(RelationshipType), nullable=False)
    source_entity_id = Column(String(36), ForeignKey("entities.entity_id"), nullable=False)
    target_entity_id = Column(String(36), ForeignKey("entities.entity_id"), nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    document = relationship("DocumentModel", back_populates="relationships")


class TransactionModel(Base):
    """Transaction table"""
    __tablename__ = "transactions"
    
    transaction_id = Column(String(36), primary_key=True)
    property_id = Column(String(36), ForeignKey("properties.property_id"), nullable=False, index=True)
    transaction_date = Column(DateTime, nullable=False, index=True)
    transaction_type = Column(SQLEnum(TransactionType), nullable=False)
    grantor_id = Column(String(36), nullable=False)
    grantee_id = Column(String(36), nullable=False)
    document_id = Column(String(36), ForeignKey("documents.document_id"), nullable=False)
    legal_description = Column(Text, nullable=False)
    consideration = Column(Float, nullable=True)
    recording_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property = relationship("PropertyModel", back_populates="transactions")


class EncumbranceModel(Base):
    """Encumbrance table"""
    __tablename__ = "encumbrances"
    
    encumbrance_id = Column(String(36), primary_key=True)
    property_id = Column(String(36), ForeignKey("properties.property_id"), nullable=False, index=True)
    encumbrance_type = Column(SQLEnum(EncumbranceType), nullable=False)
    status = Column(SQLEnum(EncumbranceStatus), nullable=False, default=EncumbranceStatus.ACTIVE)
    recording_date = Column(DateTime, nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.document_id"), nullable=False)
    priority = Column(Integer, nullable=False)
    amount = Column(Float, nullable=True)
    release_date = Column(DateTime, nullable=True)
    creditor_id = Column(String(36), nullable=True)
    debtor_id = Column(String(36), nullable=True)
    requires_manual_review = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property = relationship("PropertyModel", back_populates="encumbrances")


class ValidationResultModel(Base):
    """Validation result table"""
    __tablename__ = "validation_results"
    
    result_id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.document_id"), nullable=False, index=True)
    is_valid = Column(Boolean, nullable=False)
    applied_rules = Column(JSON, nullable=False)
    validated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    document = relationship("DocumentModel", back_populates="validation_results")
    issues = relationship("ValidationIssueModel", back_populates="validation_result", cascade="all, delete-orphan")


class ValidationIssueModel(Base):
    """Validation issue table"""
    __tablename__ = "validation_issues"
    
    issue_id = Column(String(36), primary_key=True)
    result_id = Column(String(36), ForeignKey("validation_results.result_id"), nullable=False, index=True)
    rule_id = Column(String(100), nullable=False)
    severity = Column(SQLEnum(ValidationSeverity), nullable=False)
    description = Column(Text, nullable=False)
    affected_entity_ids = Column(JSON, nullable=False)
    remediation = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    validation_result = relationship("ValidationResultModel", back_populates="issues")


class MissingDocumentModel(Base):
    """Missing document checklist table"""
    __tablename__ = "missing_documents"
    
    missing_doc_id = Column(String(36), primary_key=True)
    property_id = Column(String(36), ForeignKey("properties.property_id"), nullable=False, index=True)
    document_type = Column(SQLEnum(DocumentType), nullable=False)
    reason = Column(Text, nullable=False)
    expected_date_range_start = Column(DateTime, nullable=True)
    expected_date_range_end = Column(DateTime, nullable=True)
    related_parties = Column(JSON, nullable=True)
    suggested_source = Column(String(255), nullable=True)
    priority = Column(Integer, nullable=False, default=5)
    is_resolved = Column(Boolean, nullable=False, default=False)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by_document_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property = relationship("PropertyModel", back_populates="missing_documents")
