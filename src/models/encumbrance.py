"""Encumbrance data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class EncumbranceType(str, Enum):
    """Encumbrance type enumeration"""
    MORTGAGE = "mortgage"
    LIEN = "lien"
    EASEMENT = "easement"
    RESTRICTION = "restriction"


class EncumbranceStatus(str, Enum):
    """Encumbrance status enumeration"""
    ACTIVE = "active"
    RELEASED = "released"
    UNKNOWN = "unknown"


@dataclass
class Encumbrance:
    """Encumbrance model representing claims against property"""
    encumbrance_id: str
    property_id: str
    encumbrance_type: EncumbranceType
    status: EncumbranceStatus
    recording_date: datetime
    document_id: str
    priority: int
    amount: Optional[float] = None
    release_date: Optional[datetime] = None
    creditor_id: Optional[str] = None
    debtor_id: Optional[str] = None
    requires_manual_review: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
