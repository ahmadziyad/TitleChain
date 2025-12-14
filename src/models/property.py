"""Property data models"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class Address:
    """Property address"""
    street: str
    city: str
    state: str
    zip_code: str
    country: str = "USA"


@dataclass
class Property:
    """Property model representing real estate properties"""
    property_id: str
    legal_description: str
    jurisdiction: str
    address: Optional[Address] = None
    parcel_number: Optional[str] = None
    current_owner_id: Optional[str] = None
    document_ids: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
