"""Document ingestion service for processing uploaded documents"""

import uuid
from datetime import datetime
from typing import BinaryIO, Tuple
from pathlib import Path
import PyPDF2
import structlog

from src.models import DocumentType, ProcessingStatus
from src.infrastructure.db_models import DocumentModel
from src.repositories.document_repository import DocumentRepository
from src.services.document_classifier import document_classifier
from src.config import settings

logger = structlog.get_logger(__name__)


class DocumentIngestionService:
    """
    Service for ingesting and processing documents.
    Requirements: 1.1, 1.2, 1.3, 1.4
    """
    
    # File validation constants
    ALLOWED_EXTENSIONS = {'.pdf', '.tif', '.tiff', '.jpg', '.jpeg', '.png'}
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
    
    def __init__(self, document_repo: DocumentRepository):
        self.document_repo = document_repo
    
    def validate_file(
        self,
        filename: str,
        file_size: int
    ) -> Tuple[bool, str]:
        """
        Validate uploaded file.
        Returns (is_valid, error_message)
        """
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.ALLOWED_EXTENSIONS:
            return False, f"File type {file_ext} not supported. Allowed: {', '.join(self.ALLOWED_EXTENSIONS)}"
        
        # Check file size
        if file_size > self.MAX_FILE_SIZE:
            max_mb = self.MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File size exceeds maximum of {max_mb}MB"
        
        if file_size == 0:
            return False, "File is empty"
        
        return True, ""
    
    def extract_basic_metadata(
        self,
        filename: str,
        file_content: BinaryIO,
        file_size: int
    ) -> Tuple[int, str]:
        """
        Extract basic metadata from document.
        Returns (page_count, text_sample)
        
        Requirement 1.3: Extract basic metadata (file type, page count, file size)
        """
        page_count = 1  # Default for images
        text_sample = ""
        
        file_ext = Path(filename).suffix.lower()
        
        # Extract page count and text sample from PDF
        if file_ext == '.pdf':
            try:
                file_content.seek(0)
                pdf_reader = PyPDF2.PdfReader(file_content)
                page_count = len(pdf_reader.pages)
                
                # Extract text from first page for classification
                if page_count > 0:
                    first_page = pdf_reader.pages[0]
                    text_sample = first_page.extract_text()[:2000]  # First 2000 chars
                
                logger.info(
                    "pdf_metadata_extracted",
                    filename=filename,
                    page_count=page_count,
                    text_sample_length=len(text_sample)
                )
            except Exception as e:
                logger.warning(
                    "pdf_metadata_extraction_failed",
                    filename=filename,
                    error=str(e)
                )
                # Continue with defaults
        
        return page_count, text_sample
    
    def classify_document(
        self,
        filename: str,
        text_sample: str = ""
    ) -> Tuple[DocumentType, float]:
        """
        Classify document type.
        Returns (document_type, confidence)
        
        Requirement 1.2: Route document based on type
        """
        return document_classifier.classify(filename, text_sample)
    
    async def create_document_record(
        self,
        document_id: str,
        property_id: str,
        filename: str,
        storage_location: str,
        file_size: int,
        page_count: int,
        document_type: DocumentType,
        uploaded_by: str,
        jurisdiction: str
    ) -> DocumentModel:
        """
        Create document record in database.
        
        Requirement 1.3: Store document record with status tracking
        """
        
        document = DocumentModel(
            document_id=document_id,
            property_id=property_id,
            document_type=document_type,
            original_filename=filename,
            storage_location=storage_location,
            uploaded_at=datetime.utcnow(),
            uploaded_by=uploaded_by,
            page_count=page_count,
            file_size=file_size,
            processing_status=ProcessingStatus.UPLOADED,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        created_document = await self.document_repo.create(document)
        
        logger.info(
            "document_record_created",
            document_id=document_id,
            property_id=property_id,
            document_type=document_type,
            filename=filename
        )
        
        return created_document
    
    async def get_queue_position(self, property_id: str) -> int:
        """
        Get approximate queue position for property documents.
        Returns number of documents currently being processed.
        """
        processing_docs = await self.document_repo.get_by_status(
            ProcessingStatus.OCR_PROCESSING
        )
        return len(processing_docs)
    
    async def handle_storage_failure(
        self,
        property_id: str,
        filename: str,
        document_type: DocumentType,
        error_message: str,
        missing_doc_repo
    ) -> str:
        """
        Handle storage failure by creating missing document checklist entry.
        
        Requirement 1.5: Implement error handling for storage failures 
        with missing document checklist entry
        
        Args:
            property_id: Property ID
            filename: Original filename
            document_type: Classified document type
            error_message: Storage error message
            missing_doc_repo: MissingDocumentRepository instance
        
        Returns:
            Missing document ID
        """
        reason = f"Document upload failed during storage: {filename}. Error: {error_message}"
        
        missing_doc = await missing_doc_repo.create(
            property_id=property_id,
            document_type=document_type,
            reason=reason,
            suggested_source="Re-upload document or obtain from original source",
            priority=3  # High priority since it was attempted to be uploaded
        )
        
        logger.warning(
            "storage_failure_added_to_missing_docs",
            property_id=property_id,
            filename=filename,
            document_type=document_type,
            missing_doc_id=missing_doc.missing_doc_id
        )
        
        return missing_doc.missing_doc_id
