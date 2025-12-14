"""Repository for missing document checklist operations"""

import uuid
from datetime import datetime
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from src.infrastructure.db_models import MissingDocumentModel
from src.models import DocumentType

logger = structlog.get_logger(__name__)


class MissingDocumentRepository:
    """
    Repository for managing missing document checklist entries.
    Requirement 1.5: Create missing document checklist entry on storage failure
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(
        self,
        property_id: str,
        document_type: DocumentType,
        reason: str,
        expected_date_range_start: Optional[datetime] = None,
        expected_date_range_end: Optional[datetime] = None,
        related_parties: Optional[List[str]] = None,
        suggested_source: Optional[str] = None,
        priority: int = 5
    ) -> MissingDocumentModel:
        """
        Create a missing document checklist entry.
        
        Args:
            property_id: Property ID
            document_type: Type of missing document
            reason: Reason why document is missing
            expected_date_range_start: Expected start date for document
            expected_date_range_end: Expected end date for document
            related_parties: List of parties related to missing document
            suggested_source: Suggested source to obtain document
            priority: Priority level (1=highest, 10=lowest)
        
        Returns:
            Created MissingDocumentModel
        """
        missing_doc = MissingDocumentModel(
            missing_doc_id=str(uuid.uuid4()),
            property_id=property_id,
            document_type=document_type,
            reason=reason,
            expected_date_range_start=expected_date_range_start,
            expected_date_range_end=expected_date_range_end,
            related_parties=related_parties or [],
            suggested_source=suggested_source,
            priority=priority,
            is_resolved=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        self.session.add(missing_doc)
        await self.session.commit()
        await self.session.refresh(missing_doc)
        
        logger.info(
            "missing_document_entry_created",
            missing_doc_id=missing_doc.missing_doc_id,
            property_id=property_id,
            document_type=document_type,
            reason=reason
        )
        
        return missing_doc
    
    async def get_by_property(
        self,
        property_id: str,
        include_resolved: bool = False
    ) -> List[MissingDocumentModel]:
        """
        Get all missing documents for a property.
        
        Args:
            property_id: Property ID
            include_resolved: Whether to include resolved entries
        
        Returns:
            List of MissingDocumentModel
        """
        query = select(MissingDocumentModel).where(
            MissingDocumentModel.property_id == property_id
        )
        
        if not include_resolved:
            query = query.where(MissingDocumentModel.is_resolved == False)
        
        query = query.order_by(
            MissingDocumentModel.priority.asc(),
            MissingDocumentModel.created_at.desc()
        )
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def resolve(
        self,
        missing_doc_id: str,
        resolved_by_document_id: str
    ) -> Optional[MissingDocumentModel]:
        """
        Mark a missing document as resolved.
        
        Args:
            missing_doc_id: Missing document ID
            resolved_by_document_id: Document ID that resolved this entry
        
        Returns:
            Updated MissingDocumentModel or None if not found
        """
        query = select(MissingDocumentModel).where(
            MissingDocumentModel.missing_doc_id == missing_doc_id
        )
        result = await self.session.execute(query)
        missing_doc = result.scalar_one_or_none()
        
        if missing_doc:
            missing_doc.is_resolved = True
            missing_doc.resolved_at = datetime.utcnow()
            missing_doc.resolved_by_document_id = resolved_by_document_id
            missing_doc.updated_at = datetime.utcnow()
            
            await self.session.commit()
            await self.session.refresh(missing_doc)
            
            logger.info(
                "missing_document_resolved",
                missing_doc_id=missing_doc_id,
                resolved_by_document_id=resolved_by_document_id
            )
        
        return missing_doc
    
    async def delete(self, missing_doc_id: str) -> bool:
        """
        Delete a missing document entry.
        
        Args:
            missing_doc_id: Missing document ID
        
        Returns:
            True if deleted, False if not found
        """
        query = select(MissingDocumentModel).where(
            MissingDocumentModel.missing_doc_id == missing_doc_id
        )
        result = await self.session.execute(query)
        missing_doc = result.scalar_one_or_none()
        
        if missing_doc:
            await self.session.delete(missing_doc)
            await self.session.commit()
            
            logger.info(
                "missing_document_deleted",
                missing_doc_id=missing_doc_id
            )
            return True
        
        return False
