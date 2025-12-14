"""Transaction repository for database operations"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db_models import TransactionModel
from src.repositories.base_repository import BaseRepository
from src.models import TransactionType


class TransactionRepository(BaseRepository[TransactionModel]):
    """Repository for transaction operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(TransactionModel, session)
    
    async def get_by_transaction_id(self, transaction_id: str) -> Optional[TransactionModel]:
        """Get transaction by transaction_id"""
        return await self.get_by_id(transaction_id, "transaction_id")
    
    async def get_by_property_id(self, property_id: str) -> List[TransactionModel]:
        """Get all transactions for a property, ordered by date"""
        stmt = (
            select(self.model)
            .where(self.model.property_id == property_id)
            .order_by(self.model.transaction_date.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_entity(self, entity_id: str) -> List[TransactionModel]:
        """Get transactions where entity is grantor or grantee"""
        stmt = select(self.model).where(
            (self.model.grantor_id == entity_id) | (self.model.grantee_id == entity_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_date_range(
        self, 
        property_id: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[TransactionModel]:
        """Get transactions within a date range"""
        stmt = (
            select(self.model)
            .where(
                self.model.property_id == property_id,
                self.model.transaction_date >= start_date,
                self.model.transaction_date <= end_date
            )
            .order_by(self.model.transaction_date.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
