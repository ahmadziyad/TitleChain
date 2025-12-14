"""Entity data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class EntityType(str, Enum):
    """Entity type enumeration"""
    PERSON = "person"
    ORGANIZATION = "organization"
    PROPERTY = "property"
    DATE = "date"
    AMOUNT = "amount"
    LEGAL_DESCRIPTION = "legal_description"


class RelationshipType(str, Enum):
    """Relationship type enumeration"""
    GRANTOR = "grantor"
    GRANTEE = "grantee"
    BORROWER = "borrower"
    LENDER = "lender"
    CREDITOR = "creditor"
    DEBTOR = "debtor"


@dataclass
class TextPosition:
    """Text position in document"""
    start: int
    end: int
    page: int


@dataclass
class Entity:
    """Entity extracted from documents"""
    entity_id: str
    document_id: str
    entity_type: EntityType
    value: str
    normalized_value: str
    confidence: float
    position: Optional[TextPosition] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Relationship:
    """Relationship between entities"""
    relationship_id: str
    document_id: str
    relationship_type: RelationshipType
    source_entity_id: str
    target_entity_id: str
    confidence: float
    created_at: datetime = field(default_factory=datetime.utcnow)
