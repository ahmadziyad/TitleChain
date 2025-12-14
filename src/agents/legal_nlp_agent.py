"""Legal NLP Agent for extracting entities and relationships from documents"""

from typing import Optional
import structlog

from src.infrastructure import (
    BaseAgent,
    MCPMessage,
    MessageType,
    EntityExtractedMessage,
    create_mcp_message
)
from src.infrastructure.message_queue import MessageQueueWrapper
from src.services.entity_extraction_service import EntityExtractionService
from src.services.relationship_extraction_service import RelationshipExtractionService
from src.repositories.entity_repository import EntityRepository, RelationshipRepository
from src.repositories.document_repository import DocumentRepository
from src.infrastructure.db_models import ProcessingStatus


logger = structlog.get_logger(__name__)


class LegalNLPAgent(BaseAgent):
    """
    Legal NLP Agent for extracting entities and relationships from documents.
    
    Subscribes to OCR completion messages, extracts entities and relationships,
    stores results in Metadata Store, and publishes completion messages.
    
    Requirements: 2.2, 2.3, 3.1, 3.2, 3.3, 3.4, 3.5
    """
    
    def __init__(
        self,
        message_queue: MessageQueueWrapper,
        entity_repository: EntityRepository,
        relationship_repository: RelationshipRepository,
        document_repository: DocumentRepository,
        entity_extraction_service: Optional[EntityExtractionService] = None,
        relationship_extraction_service: Optional[RelationshipExtractionService] = None
    ):
        """
        Initialize Legal NLP Agent.
        
        Args:
            message_queue: Message queue wrapper for A2A communication
            entity_repository: Repository for storing entities
            relationship_repository: Repository for storing relationships
            document_repository: Repository for document operations
            entity_extraction_service: Entity extraction service (optional)
            relationship_extraction_service: Relationship extraction service (optional)
        """
        super().__init__(
            agent_name="legal_nlp_agent",
            message_queue=message_queue,
            input_routing_keys=[MessageType.OCR_COMPLETED]
        )
        
        self.entity_repository = entity_repository
        self.relationship_repository = relationship_repository
        self.document_repository = document_repository
        
        # Initialize services
        if entity_extraction_service:
            self.entity_extraction_service = entity_extraction_service
        else:
            self.entity_extraction_service = EntityExtractionService(
                entity_repository=entity_repository,
                relationship_repository=relationship_repository
            )
        
        if relationship_extraction_service:
            self.relationship_extraction_service = relationship_extraction_service
        else:
            self.relationship_extraction_service = RelationshipExtractionService()
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 5  # seconds
        
        logger.info("legal_nlp_agent_initialized")
    
    async def initialize(self) -> None:
        """
        Initialize agent-specific resources.
        
        Requirement 2.3: Agent lifecycle management
        """
        logger.info("legal_nlp_agent_initializing", agent_name=self.agent_name)
        
        # Verify services are ready
        # Could add health checks here
        
        logger.info("legal_nlp_agent_initialized_successfully")
    
    async def cleanup(self) -> None:
        """
        Cleanup agent-specific resources.
        
        Requirement 2.3: Agent lifecycle management
        """
        logger.info("legal_nlp_agent_cleaning_up", agent_name=self.agent_name)
        
        # Cleanup any resources
        
        logger.info("legal_nlp_agent_cleanup_complete")
    
    async def process_message(self, message: MCPMessage) -> None:
        """
        Process incoming message.
        
        Args:
            message: MCP message to process
        
        Requirement 2.2: Subscribe to OCR completion messages from A2A pipeline
        """
        logger.info(
            "legal_nlp_agent_processing_message",
            message_type=message.message_type,
            message_id=message.message_id
        )
        
        if message.message_type == MessageType.OCR_COMPLETED:
            await self._handle_ocr_completed(message)
        else:
            logger.warning(
                "unsupported_message_type",
                agent_name=self.agent_name,
                message_type=message.message_type
            )
    
    async def _handle_ocr_completed(self, message: MCPMessage) -> None:
        """
        Handle OCR completion message.
        
        Args:
            message: OCR completion message
        
        Requirement 2.2: Process text and store entities and relationships in Metadata Store
        Requirement 2.3: Publish entity extraction completion message to Underwriting Rules Agent
        """
        document_id = message.payload.get("document_id")
        property_id = message.payload.get("property_id")
        extracted_text = message.payload.get("extracted_text")
        ocr_confidence = message.payload.get("confidence")
        
        logger.info(
            "processing_document_for_nlp",
            document_id=document_id,
            property_id=property_id,
            text_length=len(extracted_text) if extracted_text else 0,
            ocr_confidence=ocr_confidence
        )
        
        try:
            # Get document details
            document = await self.document_repository.get_by_document_id(document_id)
            if not document:
                raise ValueError(f"Document not found: {document_id}")
            
            document_type = document.document_type.value
            
            # Update document status to NLP processing
            await self.document_repository.update_processing_status(
                document_id=document_id,
                status=ProcessingStatus.NLP_PROCESSING
            )
            
            # Extract entities from text
            entities, entity_confidence = await self.entity_extraction_service.extract_and_store_entities(
                document_id=document_id,
                text=extracted_text,
                document_type=document_type
            )
            
            logger.info(
                "entities_extracted",
                document_id=document_id,
                entity_count=len(entities),
                confidence=entity_confidence
            )
            
            # Extract relationships between entities
            relationships = await self.relationship_extraction_service.extract_relationships(
                document_id=document_id,
                document_type=document_type,
                entities=entities,
                text=extracted_text
            )
            
            # Store relationships
            if relationships:
                await self.entity_extraction_service.store_relationships(relationships)
            
            logger.info(
                "relationships_extracted",
                document_id=document_id,
                relationship_count=len(relationships)
            )
            
            # Update document status to validation
            await self.document_repository.update_processing_status(
                document_id=document_id,
                status=ProcessingStatus.VALIDATION
            )
            
            # Publish entity extraction completion message to Underwriting Rules Agent
            await self._publish_entity_extracted(
                document_id=document_id,
                property_id=property_id,
                entities=entities,
                relationships=relationships,
                confidence=entity_confidence,
                correlation_id=message.correlation_id
            )
            
            logger.info(
                "nlp_processing_completed",
                document_id=document_id,
                entity_count=len(entities),
                relationship_count=len(relationships),
                confidence=entity_confidence
            )
            
        except Exception as e:
            logger.error(
                "nlp_processing_failed",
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
                    "retrying_nlp_processing",
                    document_id=document_id,
                    retry_count=message.retry_count + 1,
                    max_retries=self.max_retries
                )
                
                # Re-publish message with incremented retry count
                retry_message = create_mcp_message(
                    message_type=MessageType.OCR_COMPLETED,
                    source_agent=self.agent_name,
                    payload=message.payload,
                    correlation_id=message.correlation_id
                )
                retry_message.retry_count = message.retry_count + 1
                
                await self.message_queue.publish(retry_message)
            else:
                logger.error(
                    "nlp_processing_max_retries_exceeded",
                    document_id=document_id,
                    max_retries=self.max_retries
                )
            
            raise
    
    async def _publish_entity_extracted(
        self,
        document_id: str,
        property_id: str,
        entities: list,
        relationships: list,
        confidence: float,
        correlation_id: str
    ) -> None:
        """
        Publish entity extraction completion message to Underwriting Rules Agent.
        
        Args:
            document_id: Document identifier
            property_id: Property identifier
            entities: List of extracted entities
            relationships: List of extracted relationships
            confidence: Overall extraction confidence
            correlation_id: Correlation ID for message tracking
        
        Requirement 2.3: Publish entity extraction completion message to Underwriting Rules Agent
        """
        # Serialize entities and relationships
        serialized_entities = self.entity_extraction_service.serialize_entities(entities)
        serialized_relationships = self.entity_extraction_service.serialize_relationships(relationships)
        
        payload = EntityExtractedMessage(
            document_id=document_id,
            property_id=property_id,
            entities=serialized_entities,
            relationships=serialized_relationships,
            confidence=confidence
        ).model_dump()
        
        await self.publish_message(
            message_type=MessageType.ENTITY_EXTRACTED,
            payload=payload,
            correlation_id=correlation_id,
            target_agent="underwriting_rules_agent"
        )
        
        logger.info(
            "entity_extraction_message_published",
            document_id=document_id,
            property_id=property_id,
            correlation_id=correlation_id,
            entity_count=len(entities),
            relationship_count=len(relationships)
        )
