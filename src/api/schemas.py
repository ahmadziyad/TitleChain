"""API request and response schemas"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from src.models import DocumentType, ProcessingStatus


class DocumentUploadMetadata(BaseModel):
    """Metadata for document upload"""
    jurisdiction: str = Field(..., min_length=1, max_length=255)
    submitted_by: str = Field(..., min_length=1, max_length=255)
    source_system: Optional[str] = Field(None, max_length=255)


class DocumentUploadResponse(BaseModel):
    """Response for document upload"""
    document_id: str
    property_id: str
    document_type: DocumentType
    status: ProcessingStatus
    queue_position: int
    message: str


class DocumentClassificationResult(BaseModel):
    """Result of document classification"""
    document_type: DocumentType
    confidence: float


class PropertyCreateRequest(BaseModel):
    """Request to create a new property"""
    legal_description: str = Field(..., min_length=1)
    jurisdiction: str = Field(..., min_length=1, max_length=255)
    address_street: Optional[str] = Field(None, max_length=255)
    address_city: Optional[str] = Field(None, max_length=100)
    address_state: Optional[str] = Field(None, max_length=50)
    address_zip_code: Optional[str] = Field(None, max_length=20)
    address_country: str = Field(default="USA", max_length=50)
    parcel_number: Optional[str] = Field(None, max_length=100)


class PropertyResponse(BaseModel):
    """Response for property operations"""
    property_id: str
    legal_description: str
    jurisdiction: str
    address_street: Optional[str] = None
    address_city: Optional[str] = None
    address_state: Optional[str] = None
    address_zip_code: Optional[str] = None
    address_country: str = "USA"
    parcel_number: Optional[str] = None
    current_owner_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: Optional[str] = None
    error_type: str = "validation_error"
