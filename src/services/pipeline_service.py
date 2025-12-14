"""Pipeline service for initiating A2A processing"""

import structlog
from typing import Optional
from src.infrastructure.message_queue import message_queue
from src.infrastructure.mcp_protocol import (
    create_mcp_message,
    MessageType,
    MessagePriority,
    DocumentIngestedMessage
)
from src.models import DocumentType

logger = structlog.get_logger(__name__)


class PipelineService:
    """
    Service for initiating and managing A2A pipeline processing.
    
    Requirements: 1.5, 2.1, 10.4
    """
    
    async def initiate_document_processing(
        self,
        document_id: str,
        property_id: str,
        document_type: DocumentType,
        storage_location: str,
        page_count: int,
        file_size: int,
        jurisdiction: str,
        correlation_id: Optional[str] = None,
        progress_tracker=None
    ) -> str:
        """
        Initiate document processing by publishing to A2A pipeline.
        Returns correlation_id for tracking.
        
        Requirement 1.5: Publish document ingestion message to A2A pipeline
        Requirement 2.1: Route messages between agents
        Requirement 10.4: Add progress tracking for document processing status
        """
        # Create message payload
        payload = DocumentIngestedMessage(
            document_id=document_id,
            property_id=property_id,
            document_type=document_type.value,
            storage_location=storage_location,
            page_count=page_count,
            file_size=file_size,
            jurisdiction=jurisdiction
        ).model_dump()
        
        # Create MCP message
        message = create_mcp_message(
            message_type=MessageType.DOCUMENT_INGESTED,
            source_agent="document_ingestion_agent",
            target_agent="ocr_agent",
            payload=payload,
            correlation_id=correlation_id,
            priority=MessagePriority.NORMAL
        )
        
        try:
            # Publish to message queue
            await message_queue.publish(
                message=message,
                routing_key="document.ingested"
            )
            
            logger.info(
                "document_processing_initiated",
                document_id=document_id,
                property_id=property_id,
                correlation_id=message.correlation_id,
                message_id=message.message_id
            )
            
            # Update progress if tracker provided
            if progress_tracker:
                progress_tracker.update_progress(
                    document_id=document_id,
                    completed_steps=1,
                    current_stage="queued_for_ocr",
                    status="processing"
                )
            
            return message.correlation_id
            
        except Exception as e:
            logger.error(
                "pipeline_initiation_failed",
                document_id=document_id,
                property_id=property_id,
                error=str(e)
            )
            
            # Mark progress as failed if tracker provided
            if progress_tracker:
                progress_tracker.mark_failed(
                    document_id=document_id,
                    error=f"Pipeline initiation failed: {str(e)}"
                )
            
            raise
    
    async def publish_processing_failed(
        self,
        document_id: str,
        property_id: str,
        agent_name: str,
        error_type: str,
        error_message: str,
        is_retryable: bool = True,
        retry_count: int = 0,
        correlation_id: str = None
    ) -> None:
        """
        Publish processing failure message.
        
        Requirement 1.5: Implement error handling for storage failures
        """
        from src.infrastructure.mcp_protocol import ProcessingFailedMessage
        
        payload = ProcessingFailedMessage(
            document_id=document_id,
            property_id=property_id,
            agent_name=agent_name,
            error_type=error_type,
            error_message=error_message,
            is_retryable=is_retryable,
            retry_count=retry_count
        ).model_dump()
        
        message = create_mcp_message(
            message_type=MessageType.PROCESSING_FAILED,
            source_agent=agent_name,
            payload=payload,
            correlation_id=correlation_id,
            priority=MessagePriority.HIGH
        )
        
        try:
            await message_queue.publish(
                message=message,
                routing_key="processing.failed"
            )
            
            logger.warning(
                "processing_failure_published",
                document_id=document_id,
                property_id=property_id,
                agent_name=agent_name,
                error_type=error_type
            )
            
        except Exception as e:
            logger.error(
                "failure_message_publish_failed",
                document_id=document_id,
                error=str(e)
            )


# Global pipeline service instance
pipeline_service = PipelineService()
