"""Validation repository for database operations"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db_models import ValidationResultModel, ValidationIssueModel
from src.repositories.base_repository import BaseRepository


class ValidationResultRepository(BaseRepository[ValidationResultModel]):
    """Repository for validation result operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(ValidationResultModel, session)
    
    async def get_by_result_id(self, result_id: str) -> Optional[ValidationResultModel]:
        """Get validation result by result_id"""
        return await self.get_by_id(result_id, "result_id")
    
    async def get_by_document_id(self, document_id: str) -> List[ValidationResultModel]:
        """Get all validation results for a document"""
        stmt = select(self.model).where(self.model.document_id == document_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_invalid_documents(self) -> List[ValidationResultModel]:
        """Get validation results for invalid documents"""
        stmt = select(self.model).where(self.model.is_valid == False)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class ValidationIssueRepository(BaseRepository[ValidationIssueModel]):
    """Repository for validation issue operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(ValidationIssueModel, session)
    
    async def get_by_issue_id(self, issue_id: str) -> Optional[ValidationIssueModel]:
        """Get validation issue by issue_id"""
        return await self.get_by_id(issue_id, "issue_id")
    
    async def get_by_result_id(self, result_id: str) -> List[ValidationIssueModel]:
        """Get all issues for a validation result"""
        stmt = select(self.model).where(self.model.result_id == result_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
