"""Encumbrance repository for database operations"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db_models import EncumbranceModel
from src.repositories.base_repository import BaseRepository
from src.models import EncumbranceStatus, EncumbranceType


class EncumbranceRepository(BaseRepository[EncumbranceModel]):
    """Repository for encumbrance operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(EncumbranceModel, session)
    
    async def get_by_encumbrance_id(self, encumbrance_id: str) -> Optional[EncumbranceModel]:
        """Get encumbrance by encumbrance_id"""
        return await self.get_by_id(encumbrance_id, "encumbrance_id")
    
    async def get_by_property_id(self, property_id: str) -> List[EncumbranceModel]:
        """Get all encumbrances for a property, ordered by priority"""
        stmt = (
            select(self.model)
            .where(self.model.property_id == property_id)
            .order_by(self.model.priority.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_active_encumbrances(self, property_id: str) -> List[EncumbranceModel]:
        """Get active encumbrances for a property"""
        stmt = (
            select(self.model)
            .where(
                self.model.property_id == property_id,
                self.model.status == EncumbranceStatus.ACTIVE
            )
            .order_by(self.model.priority.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_type(
        self, 
        property_id: str, 
        encumbrance_type: EncumbranceType
    ) -> List[EncumbranceModel]:
        """Get encumbrances by type for a property"""
        stmt = (
            select(self.model)
            .where(
                self.model.property_id == property_id,
                self.model.encumbrance_type == encumbrance_type
            )
            .order_by(self.model.recording_date.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_requiring_review(self, property_id: Optional[str] = None) -> List[EncumbranceModel]:
        """Get encumbrances requiring manual review"""
        stmt = select(self.model).where(self.model.requires_manual_review == True)
        if property_id:
            stmt = stmt.where(self.model.property_id == property_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def update_status(
        self, 
        encumbrance_id: str, 
        status: EncumbranceStatus
    ) -> Optional[EncumbranceModel]:
        """Update encumbrance status"""
        return await self.update(encumbrance_id, "encumbrance_id", status=status)
