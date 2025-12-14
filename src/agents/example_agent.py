"""Example agent demonstrating BaseAgent usage"""

from src.infrastructure import (
    BaseAgent,
    MCPMessage,
    MessageType,
    get_logger
)


logger = get_logger(__name__)


class ExampleAgent(BaseAgent):
    """
    Example agent demonstrating the BaseAgent implementation.
    This serves as a template for implementing specialized agents.
    """
    
    async def initialize(self) -> None:
        """Initialize agent-specific resources"""
        logger.info("example_agent_initializing", agent_name=self.agent_name)
        # Initialize any agent-specific resources here
        # e.g., ML models, database connections, etc.
    
    async def cleanup(self) -> None:
        """Cleanup agent-specific resources"""
        logger.info("example_agent_cleaning_up", agent_name=self.agent_name)
        # Cleanup any agent-specific resources here
    
    async def process_message(self, message: MCPMessage) -> None:
        """Process incoming message"""
        logger.info(
            "example_agent_processing",
            agent_name=self.agent_name,
            message_type=message.message_type,
            message_id=message.message_id
        )
        
        # Process message based on type
        if message.message_type == MessageType.DOCUMENT_INGESTED:
            await self._handle_document_ingested(message)
        else:
            logger.warning(
                "unsupported_message_type",
                agent_name=self.agent_name,
                message_type=message.message_type
            )
    
    async def _handle_document_ingested(self, message: MCPMessage) -> None:
        """Handle document ingested message"""
        document_id = message.payload.get("document_id")
        property_id = message.payload.get("property_id")
        
        logger.info(
            "processing_document",
            document_id=document_id,
            property_id=property_id
        )
        
        # Simulate processing
        # In real implementation, this would perform actual work
        
        # Publish result to next agent
        result_payload = {
            "document_id": document_id,
            "property_id": property_id,
            "status": "processed"
        }
        
        await self.publish_message(
            message_type=MessageType.OCR_COMPLETED,
            payload=result_payload,
            correlation_id=message.correlation_id
        )
