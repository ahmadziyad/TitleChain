"""Document ingestion API routes"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
import structlog

from src.api.schemas import (
    DocumentUploadResponse,
    DocumentUploadMetadata,
    ErrorResponse
)
from src.infrastructure.database import get_db_session
from src.repositories.document_repository import DocumentRepository
from src.repositories.property_repository import PropertyRepository
from src.repositories.missing_document_repository import MissingDocumentRepository
from src.services.document_ingestion_service import DocumentIngestionService
from src.services.storage_service import storage_service
from src.services.pipeline_service import pipeline_service
from src.services.progress_service import progress_tracker
from src.models import ProcessingStatus

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/properties", tags=["documents"])


async def get_document_service(
    session: AsyncSession = Depends(get_db_session)
) -> DocumentIngestionService:
    """Dependency to get document ingestion service"""
    document_repo = DocumentRepository(session)
    return DocumentIngestionService(document_repo)


@router.get(
    "/{property_id}/missing-documents",
    tags=["missing-documents"]
)
async def get_missing_documents(
    property_id: str,
    include_resolved: bool = False,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Get missing documents checklist for a property.
    
    Requirement 1.5: Retrieve missing document checklist entries
    """
    missing_doc_repo = MissingDocumentRepository(session)
    missing_docs = await missing_doc_repo.get_by_property(
        property_id=property_id,
        include_resolved=include_resolved
    )
    
    return {
        "property_id": property_id,
        "total_missing": len(missing_docs),
        "missing_documents": [
            {
                "missing_doc_id": doc.missing_doc_id,
                "document_type": doc.document_type.value,
                "reason": doc.reason,
                "expected_date_range_start": doc.expected_date_range_start.isoformat() if doc.expected_date_range_start else None,
                "expected_date_range_end": doc.expected_date_range_end.isoformat() if doc.expected_date_range_end else None,
                "related_parties": doc.related_parties,
                "suggested_source": doc.suggested_source,
                "priority": doc.priority,
                "is_resolved": doc.is_resolved,
                "resolved_at": doc.resolved_at.isoformat() if doc.resolved_at else None,
                "created_at": doc.created_at.isoformat()
            }
            for doc in missing_docs
        ]
    }


@router.get(
    "/{property_id}/progress",
    tags=["progress"]
)
async def get_property_progress(property_id: str):
    """
    Get processing progress for all documents in a property.
    
    Requirement 10.4: Provide progress updates
    """
    progress = progress_tracker.get_property_progress(property_id)
    return progress


@router.get(
    "/{property_id}/documents/{document_id}/progress",
    tags=["progress"]
)
async def get_document_progress(property_id: str, document_id: str):
    """
    Get processing progress for a specific document.
    
    Requirement 10.4: Provide progress updates
    """
    progress = progress_tracker.get_progress(document_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Progress tracking not found for document {document_id}"
        )
    return progress


@router.post(
    "/{property_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
    }
)
async def upload_document(
    property_id: str,
    file: Annotated[UploadFile, File(description="Document file to upload")],
    jurisdiction: Annotated[str, Form(description="Property jurisdiction")],
    submitted_by: Annotated[str, Form(description="User submitting the document")],
    source_system: Annotated[str | None, Form(description="Source system (optional)")] = None,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Upload a document for a property.
    
    This endpoint accepts document uploads with multipart form data and:
    - Validates file type and size
    - Extracts basic metadata (page count, file size)
    - Classifies document type using ML/rule-based classifier
    - Stores document record in database
    - Queues document for OCR processing
    
    Requirements: 1.1, 1.2, 1.3
    """
    logger.info(
        "document_upload_started",
        property_id=property_id,
        filename=file.filename,
        content_type=file.content_type,
        submitted_by=submitted_by
    )
    
    # Verify property exists
    property_repo = PropertyRepository(session)
    property_record = await property_repo.get_by_property_id(property_id)
    if not property_record:
        logger.warning("property_not_found", property_id=property_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Property {property_id} not found"
        )
    
    # Initialize service
    document_repo = DocumentRepository(session)
    service = DocumentIngestionService(document_repo)
    
    # Read file content
    try:
        file_content = await file.read()
        file_size = len(file_content)
    except Exception as e:
        logger.error("file_read_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded file"
        )
    
    # Validate file
    is_valid, error_msg = service.validate_file(file.filename, file_size)
    if not is_valid:
        logger.warning(
            "file_validation_failed",
            filename=file.filename,
            error=error_msg
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    
    # Extract metadata
    from io import BytesIO
    file_stream = BytesIO(file_content)
    page_count, text_sample = service.extract_basic_metadata(
        file.filename,
        file_stream,
        file_size
    )
    
    # Classify document
    document_type, confidence = service.classify_document(
        file.filename,
        text_sample
    )
    
    logger.info(
        "document_classified",
        filename=file.filename,
        document_type=document_type,
        confidence=confidence
    )
    
    # Generate document ID for storage
    import uuid
    document_id = str(uuid.uuid4())
    
    # Upload to storage
    try:
        file_stream.seek(0)  # Reset stream position
        storage_location = storage_service.upload_document(
            property_id=property_id,
            document_id=document_id,
            filename=file.filename,
            file_data=file_stream,
            file_size=file_size,
            content_type=file.content_type or "application/octet-stream"
        )
        logger.info(
            "document_stored",
            document_id=document_id,
            storage_location=storage_location
        )
    except Exception as e:
        logger.error(
            "document_storage_failed",
            property_id=property_id,
            filename=file.filename,
            error=str(e)
        )
        
        # Create missing document checklist entry for storage failure
        # Requirement 1.5: Error handling for storage failures with missing document checklist entry
        try:
            missing_doc_repo = MissingDocumentRepository(session)
            missing_doc_id = await service.handle_storage_failure(
                property_id=property_id,
                filename=file.filename,
                document_type=document_type,
                error_message=str(e),
                missing_doc_repo=missing_doc_repo
            )
            
            logger.info(
                "missing_document_entry_created_for_storage_failure",
                property_id=property_id,
                missing_doc_id=missing_doc_id
            )
        except Exception as missing_doc_error:
            logger.error(
                "failed_to_create_missing_document_entry",
                property_id=property_id,
                error=str(missing_doc_error)
            )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store document. Entry added to missing documents checklist."
        )
    
    # Create document record
    try:
        document = await service.create_document_record(
            document_id=document_id,
            property_id=property_id,
            filename=file.filename,
            storage_location=storage_location,
            file_size=file_size,
            page_count=page_count,
            document_type=document_type,
            uploaded_by=submitted_by,
            jurisdiction=jurisdiction
        )
    except Exception as e:
        logger.error(
            "document_record_creation_failed",
            property_id=property_id,
            error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create document record"
        )
    
    # Get queue position
    queue_position = await service.get_queue_position(property_id)
    
    # Initialize progress tracking
    progress_tracker.initialize_progress(
        document_id=document.document_id,
        property_id=property_id,
        total_steps=5  # Upload, OCR, NLP, Validation, Risk Scoring
    )
    progress_tracker.update_progress(
        document_id=document.document_id,
        completed_steps=1,
        current_stage="uploaded"
    )
    
    # Initiate pipeline processing
    # Requirement 1.5: Publish document ingestion message to A2A pipeline
    # Requirement 10.4: Add progress tracking for document processing status
    try:
        correlation_id = await pipeline_service.initiate_document_processing(
            document_id=document.document_id,
            property_id=property_id,
            document_type=document_type,
            storage_location=storage_location,
            page_count=page_count,
            file_size=file_size,
            jurisdiction=jurisdiction,
            progress_tracker=progress_tracker
        )
        
        logger.info(
            "pipeline_initiated",
            document_id=document.document_id,
            correlation_id=correlation_id
        )
        
        # Update document status to queued for processing
        await document_repo.update_status(
            document.document_id,
            ProcessingStatus.UPLOADED
        )
        
    except Exception as e:
        logger.error(
            "pipeline_initiation_failed",
            document_id=document.document_id,
            error=str(e)
        )
        
        # Publish failure message
        # Requirement 1.5: Implement error handling for storage failures
        try:
            await pipeline_service.publish_processing_failed(
                document_id=document.document_id,
                property_id=property_id,
                agent_name="document_ingestion_agent",
                error_type="pipeline_initiation_error",
                error_message=str(e),
                is_retryable=True
            )
        except Exception as publish_error:
            logger.error(
                "failure_message_publish_failed",
                document_id=document.document_id,
                error=str(publish_error)
            )
        
        # Don't fail the upload, just log the error
        # The document is stored and can be reprocessed
        logger.warning(
            "document_uploaded_but_pipeline_failed",
            document_id=document.document_id
        )
    
    logger.info(
        "document_upload_completed",
        document_id=document.document_id,
        property_id=property_id,
        document_type=document_type
    )
    
    return DocumentUploadResponse(
        document_id=document.document_id,
        property_id=property_id,
        document_type=document_type,
        status=ProcessingStatus.UPLOADED,
        queue_position=queue_position,
        message=f"Document uploaded successfully. Classified as {document_type.value} with {confidence:.0%} confidence."
    )
