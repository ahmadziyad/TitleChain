"""OCR Agent for processing documents and extracting text"""

import os
from typing import Optional
import structlog

from src.infrastructure import (
    BaseAgent,
    MCPMessage,
    MessageType,
    OCRCompletedMessage,
    create_mcp_message
)
from src.infrastructure.message_queue import MessageQueueWrapper
from src.services.ocr_service import OCRService
from src.services.storage_service import StorageService
from src.repositories.document_repository import DocumentRepository
from src.infrastructure.db_models import ProcessingStatus


logger = structlog.get_logger(__name__)


class OCRAgent(BaseAgent):
    """
    OCR Agent for extracting text from documents.
    
    Subscribes to document ingestion messages, processes documents with OCR,
    stores results in Metadata Store, and publishes completion messages.
    
    Requirements: 1.1, 1.2, 2.1, 2.2, 2.5
    """
    
    def __init__(
        self,
        message_queue: MessageQueueWrapper,
        storage_service: StorageService,
        document_repository: DocumentRepository,
        ocr_service: Optional[OCRService] = None,
        tesseract_cmd: Optional[str] = None
    ):
        """
        Initialize OCR Agent.
        
        Args:
            message_queue: Message queue wrapper for A2A communication
            storage_service: Storage service for retrieving documents
            document_repository: Repository for storing OCR results
            ocr_service: OCR service (optional, will create if not provided)
            tesseract_cmd: Path to tesseract executable (optional)
        """
        super().__init__(
            agent_name="ocr_agent",
            message_queue=message_queue,
            input_routing_keys=[MessageType.DOCUMENT_INGESTED]
        )
        
        self.storage_service = storage_service
        self.document_repository = document_repository
        
        # Initialize OCR service
        if ocr_service:
            self.ocr_service = ocr_service
        else:
            self.ocr_service = OCRService(
                tesseract_cmd=tesseract_cmd,
                enable_handwriting=True
            )
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 5  # seconds
        
        logger.info("ocr_agent_initialized")
    
    async def initialize(self) -> None:
        """
        Initialize agent-specific resources.
        
        Requirement 2.3: Agent lifecycle management
        """
        logger.info("ocr_agent_initializing", agent_name=self.agent_name)
        
        # Verify OCR service is ready
        # Could add health checks here
        
        logger.info("ocr_agent_initialized_successfully")
    
    async def cleanup(self) -> None:
        """
        Cleanup agent-specific resources.
        
        Requirement 2.3: Agent lifecycle management
        """
        logger.info("ocr_agent_cleaning_up", agent_name=self.agent_name)
        
        # Cleanup any resources
        
        logger.info("ocr_agent_cleanup_complete")
    
    async def process_message(self, message: MCPMessage) -> None:
        """
        Process incoming message.
        
        Args:
            message: MCP message to process
        
        Requirement 2.1: Subscribe to document ingestion messages
        """
        logger.info(
            "ocr_agent_processing_message",
            message_type=message.message_type,
            message_id=message.message_id
        )
        
        if message.message_type == MessageType.DOCUMENT_INGESTED:
            await self._handle_document_ingested(message)
        else:
            logger.warning(
                "unsupported_message_type",
                agent_name=self.agent_name,
                message_type=message.message_type
            )
    
    async def _handle_document_ingested(self, message: MCPMessage) -> None:
        """
        Handle document ingested message.
        
        Args:
            message: Document ingested message
        
        Requirement 2.1: Process documents and store OCR results
        Requirement 2.2: Publish OCR completion message
        Requirement 2.5: Implement retry logic for OCR failures
        """
        document_id = message.payload.get("document_id")
        property_id = message.payload.get("property_id")
        storage_location = message.payload.get("storage_location")
        document_type = message.payload.get("document_type")
        
        logger.info(
            "processing_document_for_ocr",
            document_id=document_id,
            property_id=property_id,
            document_type=document_type
        )
        
        try:
            # Update document status to OCR processing
            await self.document_repository.update_processing_status(
                document_id=document_id,
                status=ProcessingStatus.OCR_PROCESSING
            )
            
            # Download document from storage
            local_path = await self._download_document(
                storage_location=storage_location,
                document_id=document_id
            )
            
            # Determine file type
            file_type = self._get_file_type(storage_location)
            
            # Process document with OCR
            ocr_result = await self.ocr_service.process_document(
                document_id=document_id,
                file_path=local_path,
                file_type=file_type
            )
            
            # Store OCR results in metadata store
            await self.document_repository.store_ocr_result(
                document_id=document_id,
                extracted_text=ocr_result.extracted_text,
                confidence=ocr_result.confidence,
                page_count=len(ocr_result.page_results),
                processing_time=ocr_result.processing_time
            )
            
            # Update document status
            await self.document_repository.update_processing_status(
                document_id=document_id,
                status=ProcessingStatus.NLP_PROCESSING
            )
            
            # Cleanup local file
            await self._cleanup_local_file(local_path)
            
            # Publish OCR completion message to Legal NLP Agent
            await self._publish_ocr_completed(
                document_id=document_id,
                property_id=property_id,
                extracted_text=ocr_result.extracted_text,
                confidence=ocr_result.confidence,
                page_count=len(ocr_result.page_results),
                processing_time=ocr_result.processing_time,
                correlation_id=message.correlation_id
            )
            
            logger.info(
                "ocr_processing_completed",
                document_id=document_id,
                confidence=ocr_result.confidence,
                text_length=len(ocr_result.extracted_text)
            )
            
        except Exception as e:
            logger.error(
                "ocr_processing_failed",
                document_id=document_id,
                error=str(e),
                retry_count=message.retry_count
            )
            
            # Update document status to failed
            await self.document_repository.update_processing_status(
                document_id=document_id,
                status=ProcessingStatus.FAILED
            )
            
            # Implement retry logic
            if message.retry_count < self.max_retries:
                logger.info(
                    "retrying_ocr_processing",
                    document_id=document_id,
                    retry_count=message.retry_count + 1,
                    max_retries=self.max_retries
                )
                
                # Re-publish message with incremented retry count
                retry_message = create_mcp_message(
                    message_type=MessageType.DOCUMENT_INGESTED,
                    source_agent=self.agent_name,
                    payload=message.payload,
                    correlation_id=message.correlation_id
                )
                retry_message.retry_count = message.retry_count + 1
                
                await self.message_queue.publish(retry_message)
            else:
                logger.error(
                    "ocr_processing_max_retries_exceeded",
                    document_id=document_id,
                    max_retries=self.max_retries
                )
            
            raise
    
    async def _download_document(
        self,
        storage_location: str,
        document_id: str
    ) -> str:
        """
        Download document from storage to local temporary file.
        
        Args:
            storage_location: Storage location key
            document_id: Document identifier
        
        Returns:
            Local file path
        """
        logger.debug(
            "downloading_document",
            document_id=document_id,
            storage_location=storage_location
        )
        
        # Create temporary directory if it doesn't exist
        temp_dir = "/tmp/ocr_processing"
        os.makedirs(temp_dir, exist_ok=True)
        
        # Download file
        local_path = os.path.join(temp_dir, f"{document_id}")
        
        await self.storage_service.download_file(
            key=storage_location,
            local_path=local_path
        )
        
        logger.debug(
            "document_downloaded",
            document_id=document_id,
            local_path=local_path
        )
        
        return local_path
    
    async def _cleanup_local_file(self, file_path: str) -> None:
        """
        Cleanup local temporary file.
        
        Args:
            file_path: Path to local file
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug("local_file_cleaned_up", file_path=file_path)
        except Exception as e:
            logger.warning(
                "local_file_cleanup_failed",
                file_path=file_path,
                error=str(e)
            )
    
    def _get_file_type(self, storage_location: str) -> str:
        """
        Determine file type from storage location.
        
        Args:
            storage_location: Storage location key
        
        Returns:
            File type (pdf, png, jpg, etc.)
        """
        extension = storage_location.split('.')[-1].lower()
        return extension
    
    async def _publish_ocr_completed(
        self,
        document_id: str,
        property_id: str,
        extracted_text: str,
        confidence: float,
        page_count: int,
        processing_time: float,
        correlation_id: str
    ) -> None:
        """
        Publish OCR completion message to Legal NLP Agent.
        
        Args:
            document_id: Document identifier
            property_id: Property identifier
            extracted_text: Extracted text from OCR
            confidence: OCR confidence score
            page_count: Number of pages processed
            processing_time: Processing time in seconds
            correlation_id: Correlation ID for message tracking
        
        Requirement 2.2: Publish OCR completion message to Legal NLP Agent
        """
        payload = OCRCompletedMessage(
            document_id=document_id,
            property_id=property_id,
            extracted_text=extracted_text,
            confidence=confidence,
            page_count=page_count,
            processing_time=processing_time
        ).model_dump()
        
        await self.publish_message(
            message_type=MessageType.OCR_COMPLETED,
            payload=payload,
            correlation_id=correlation_id,
            target_agent="legal_nlp_agent"
        )
        
        logger.info(
            "ocr_completion_message_published",
            document_id=document_id,
            property_id=property_id,
            correlation_id=correlation_id
        )
