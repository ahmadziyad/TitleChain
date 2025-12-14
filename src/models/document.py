"""Document data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List


class DocumentType(str, Enum):
    """Document type enumeration"""
    DEED = "deed"
    MORTGAGE = "mortgage"
    LIEN = "lien"
    RELEASE = "release"
    EASEMENT = "easement"
    PROBATE = "probate"
    SURVEY = "survey"
    UNKNOWN = "unknown"


class ProcessingStatus(str, Enum):
    """Document processing status"""
    UPLOADED = "uploaded"
    OCR_PROCESSING = "ocr_processing"
    NLP_PROCESSING = "nlp_processing"
    VALIDATION = "validation"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class BoundingBox:
    """Bounding box for text location"""
    x: int
    y: int
    width: int
    height: int


@dataclass
class PageOCRResult:
    """OCR result for a single page"""
    page_number: int
    text: str
    confidence: float
    bounding_boxes: List[BoundingBox] = field(default_factory=list)


@dataclass
class OCRResult:
    """Complete OCR result for a document"""
    document_id: str
    extracted_text: str
    confidence: float
    page_results: List[PageOCRResult]
    processing_time: float


@dataclass
class Document:
    """Document model representing uploaded property documents"""
    document_id: str
    property_id: str
    document_type: DocumentType
    original_filename: str
    storage_location: str
    uploaded_at: datetime
    uploaded_by: str
    page_count: int
    file_size: int
    processing_status: ProcessingStatus
    ocr_result: Optional[OCRResult] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
