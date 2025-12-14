"""Property repository for database operations"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db_models import PropertyModel
from src.repositories.base_repository import BaseRepository


class PropertyRepository(BaseRepository[PropertyModel]):
    """Repository for property operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(PropertyModel, session)
    
    async def get_by_property_id(self, property_id: str) -> Optional[PropertyModel]:
        """Get property by property_id"""
        return await self.get_by_id(property_id, "property_id")
    
    async def get_by_jurisdiction(self, jurisdiction: str) -> List[PropertyModel]:
        """Get properties by jurisdiction"""
        stmt = select(self.model).where(self.model.jurisdiction == jurisdiction)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_parcel_number(self, parcel_number: str) -> Optional[PropertyModel]:
        """Get property by parcel number"""
        stmt = select(self.model).where(self.model.parcel_number == parcel_number)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update_current_owner(self, property_id: str, owner_id: str) -> Optional[PropertyModel]:
        """Update property current owner"""
        return await self.update(property_id, "property_id", current_owner_id=owner_id)
