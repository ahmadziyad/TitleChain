"""Transaction data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class TransactionType(str, Enum):
    """Transaction type enumeration"""
    DEED = "deed"
    MORTGAGE = "mortgage"
    LIEN = "lien"
    RELEASE = "release"
    EASEMENT = "easement"


@dataclass
class Transaction:
    """Transaction model representing property ownership transfers"""
    transaction_id: str
    property_id: str
    transaction_date: datetime
    transaction_type: TransactionType
    grantor_id: str
    grantee_id: str
    document_id: str
    legal_description: str
    consideration: Optional[float] = None
    recording_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
