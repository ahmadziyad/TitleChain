"""Document repository for database operations"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.db_models import DocumentModel
from src.repositories.base_repository import BaseRepository
from src.models import ProcessingStatus, DocumentType


class DocumentRepository(BaseRepository[DocumentModel]):
    """Repository for document operations"""
    
    def __init__(self, session: AsyncSession):
        super().__init__(DocumentModel, session)
    
    async def get_by_document_id(self, document_id: str) -> Optional[DocumentModel]:
        """Get document by document_id"""
        return await self.get_by_id(document_id, "document_id")
    
    async def get_by_property_id(self, property_id: str) -> List[DocumentModel]:
        """Get all documents for a property"""
        stmt = select(self.model).where(self.model.property_id == property_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_status(self, status: ProcessingStatus) -> List[DocumentModel]:
        """Get documents by processing status"""
        stmt = select(self.model).where(self.model.processing_status == status)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_type(self, document_type: DocumentType, property_id: Optional[str] = None) -> List[DocumentModel]:
        """Get documents by type, optionally filtered by property"""
        stmt = select(self.model).where(self.model.document_type == document_type)
        if property_id:
            stmt = stmt.where(self.model.property_id == property_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def update_status(self, document_id: str, status: ProcessingStatus) -> Optional[DocumentModel]:
        """Update document processing status"""
        return await self.update(document_id, "document_id", processing_status=status)
    
    async def update_ocr_result(self, document_id: str, ocr_result: dict) -> Optional[DocumentModel]:
        """Update document OCR result"""
        return await self.update(document_id, "document_id", ocr_result=ocr_result)
    
    async def update_processing_status(
        self,
        document_id: str,
        status: ProcessingStatus
    ) -> Optional[DocumentModel]:
        """
        Update document processing status.
        
        Args:
            document_id: Document identifier
            status: New processing status
        
        Returns:
            Updated document model
        """
        return await self.update(document_id, "document_id", processing_status=status)
    
    async def store_ocr_result(
        self,
        document_id: str,
        extracted_text: str,
        confidence: float,
        page_count: int,
        processing_time: float
    ) -> Optional[DocumentModel]:
        """
        Store OCR result for document.
        
        Args:
            document_id: Document identifier
            extracted_text: Extracted text from OCR
            confidence: OCR confidence score
            page_count: Number of pages processed
            processing_time: Processing time in seconds
        
        Returns:
            Updated document model
        """
        ocr_result = {
            "extracted_text": extracted_text,
            "confidence": confidence,
            "page_count": page_count,
            "processing_time": processing_time
        }
        
        return await self.update(
            document_id,
            "document_id",
            ocr_result=ocr_result
        )
