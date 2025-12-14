"""Data models and schemas"""

from .document import (
    Document,
    DocumentType,
    ProcessingStatus,
    OCRResult,
    PageOCRResult,
    BoundingBox
)
from .entity import (
    Entity,
    EntityType,
    Relationship,
    RelationshipType,
    TextPosition
)
from .property import Property, Address
from .transaction import Transaction, TransactionType
from .encumbrance import Encumbrance, EncumbranceType, EncumbranceStatus
from .validation import ValidationResult, ValidationIssue, ValidationSeverity

__all__ = [
    # Document models
    "Document",
    "DocumentType",
    "ProcessingStatus",
    "OCRResult",
    "PageOCRResult",
    "BoundingBox",
    # Entity models
    "Entity",
    "EntityType",
    "Relationship",
    "RelationshipType",
    "TextPosition",
    # Property models
    "Property",
    "Address",
    # Transaction models
    "Transaction",
    "TransactionType",
    # Encumbrance models
    "Encumbrance",
    "EncumbranceType",
    "EncumbranceStatus",
    # Validation models
    "ValidationResult",
    "ValidationIssue",
    "ValidationSeverity",
]
