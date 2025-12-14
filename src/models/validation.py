"""Validation data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class ValidationSeverity(str, Enum):
    """Validation issue severity"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class ValidationIssue:
    """Validation issue identified during underwriting"""
    issue_id: str
    rule_id: str
    severity: ValidationSeverity
    description: str
    affected_entity_ids: List[str]
    remediation: str
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ValidationResult:
    """Validation result for a document"""
    result_id: str
    document_id: str
    is_valid: bool
    issues: List[ValidationIssue]
    applied_rules: List[str]
    validated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class BoundingBox:
    """Bounding box for OCR text region"""
    x: int
    y: int
    width: int
    height: int
    confidence: float
    text: str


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
