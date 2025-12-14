"""Base repository with common CRUD operations"""

from typing import TypeVar, Generic, Type, Optional, List
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database import Base

T = TypeVar('T', bound=Base)


class BaseRepository(Generic[T]):
    """Base repository implementing common CRUD operations"""
    
    def __init__(self, model: Type[T], session: AsyncSession):
        self.model = model
        self.session = session
    
    async def create(self, **kwargs) -> T:
        """Create a new record"""
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance
    
    async def get_by_id(self, id_value: str, id_field: str = "id") -> Optional[T]:
        """Get record by ID"""
        stmt = select(self.model).where(getattr(self.model, id_field) == id_value)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """Get all records with pagination"""
        stmt = select(self.model).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def update(self, id_value: str, id_field: str = "id", **kwargs) -> Optional[T]:
        """Update a record"""
        stmt = (
            update(self.model)
            .where(getattr(self.model, id_field) == id_value)
            .values(**kwargs)
            .returning(self.model)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.scalar_one_or_none()
    
    async def delete(self, id_value: str, id_field: str = "id") -> bool:
        """Delete a record"""
        stmt = delete(self.model).where(getattr(self.model, id_field) == id_value)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount > 0
    
    async def exists(self, id_value: str, id_field: str = "id") -> bool:
        """Check if record exists"""
        stmt = select(self.model).where(getattr(self.model, id_field) == id_value)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
