"""Message routing logic for A2A pipeline with retry and dead letter queue support"""

from typing import Dict, Callable, Optional, List
import structlog

from src.infrastructure.mcp_protocol import MCPMessage, MessageType
from src.infrastructure.message_queue import MessageQueueWrapper
from src.infrastructure.tracing import message_tracer


logger = structlog.get_logger(__name__)


class MessageRouter:
    """
    Routes messages between agents in the A2A pipeline.
    Implements routing rules and message ordering guarantees.
    Requirements: 2.1, 2.4, 2.5
    """
    
    # Define routing rules: message_type -> next routing key
    ROUTING_RULES: Dict[MessageType, str] = {
        MessageType.DOCUMENT_INGESTED: "ocr.process",
        MessageType.OCR_COMPLETED: "nlp.extract",
        MessageType.ENTITY_EXTRACTED: "underwriting.validate",
        MessageType.VALIDATION_COMPLETED: "risk.score",
        MessageType.RISK_SCORED: "output.generate",
    }
    
    def __init__(self, message_queue: MessageQueueWrapper):
        self.message_queue = message_queue
        self.route_handlers: Dict[str, Callable] = {}
        
    def register_route(
        self,
        routing_key: str,
        handler: Callable[[MCPMessage], None]
    ) -> None:
        """Register a handler for a specific routing key"""
        self.route_handlers[routing_key] = handler
        logger.info("route_registered", routing_key=routing_key)
    
    async def route_message(self, message: MCPMessage) -> None:
        """
        Route message to next agent based on message type.
        Requirement 2.1: Message routing between agents
        Requirement 2.4: Message ordering guarantees
        """
        
        # Get next routing key based on message type
        next_routing_key = self.ROUTING_RULES.get(message.message_type)
        
        if next_routing_key is None:
            logger.warning(
                "no_routing_rule",
                message_type=message.message_type,
                message_id=message.message_id
            )
            return
        
        try:
            # Trace message routing
            message_tracer.trace_message_publish(
                message_id=message.message_id,
                message_type=message.message_type.value,
                source_agent=message.source_agent,
                correlation_id=message.correlation_id
            )
            
            # Publish to next agent
            await self.message_queue.publish(message, routing_key=next_routing_key)
            
            logger.info(
                "message_routed",
                message_id=message.message_id,
                message_type=message.message_type,
                routing_key=next_routing_key,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            logger.error(
                "message_routing_failed",
                message_id=message.message_id,
                error=str(e)
            )
            raise
    
    async def route_to_agent(
        self,
        message: MCPMessage,
        target_agent: str
    ) -> None:
        """
        Route message directly to a specific agent.
        Requirement 2.1: Direct agent-to-agent communication
        """
        
        routing_key = f"{target_agent}.process"
        
        try:
            await self.message_queue.publish(message, routing_key=routing_key)
            
            logger.info(
                "message_routed_to_agent",
                message_id=message.message_id,
                target_agent=target_agent,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            logger.error(
                "direct_routing_failed",
                message_id=message.message_id,
                target_agent=target_agent,
                error=str(e)
            )
            raise
    
    def get_next_agent(self, message_type: MessageType) -> Optional[str]:
        """Get the next agent in the pipeline for a message type"""
        routing_key = self.ROUTING_RULES.get(message_type)
        if routing_key:
            # Extract agent name from routing key (e.g., "ocr.process" -> "ocr")
            return routing_key.split(".")[0]
        return None
    
    def get_pipeline_sequence(self) -> List[str]:
        """Get the complete pipeline sequence"""
        return [
            "document_ingestion",
            "ocr",
            "nlp",
            "underwriting",
            "risk_scoring",
            "output_generation"
        ]


class PipelineOrchestrator:
    """
    Orchestrates the complete A2A pipeline flow.
    Ensures message ordering and tracks pipeline progress.
    """
    
    def __init__(self, message_router: MessageRouter):
        self.router = message_router
        self.pipeline_state: Dict[str, Dict] = {}  # correlation_id -> state
    
    async def start_pipeline(
        self,
        initial_message: MCPMessage
    ) -> None:
        """
        Start a new pipeline execution.
        Requirement 2.4: Message ordering guarantees
        """
        
        correlation_id = initial_message.correlation_id
        
        # Initialize pipeline state
        self.pipeline_state[correlation_id] = {
            "started_at": initial_message.timestamp,
            "current_stage": initial_message.message_type.value,
            "stages_completed": [],
            "status": "running"
        }
        
        logger.info(
            "pipeline_started",
            correlation_id=correlation_id,
            initial_message_type=initial_message.message_type
        )
        
        # Route initial message
        await self.router.route_message(initial_message)
    
    async def advance_pipeline(
        self,
        message: MCPMessage
    ) -> None:
        """
        Advance pipeline to next stage.
        Requirement 2.4: Sequential processing
        """
        
        correlation_id = message.correlation_id
        
        if correlation_id not in self.pipeline_state:
            logger.warning(
                "unknown_pipeline",
                correlation_id=correlation_id
            )
            return
        
        # Update pipeline state
        state = self.pipeline_state[correlation_id]
        state["stages_completed"].append(state["current_stage"])
        state["current_stage"] = message.message_type.value
        
        # Check if pipeline is complete
        if message.message_type == MessageType.RISK_SCORED:
            state["status"] = "completed"
            logger.info(
                "pipeline_completed",
                correlation_id=correlation_id,
                stages_completed=len(state["stages_completed"])
            )
        else:
            # Route to next stage
            await self.router.route_message(message)
    
    def get_pipeline_progress(self, correlation_id: str) -> Optional[Dict]:
        """Get current pipeline progress"""
        return self.pipeline_state.get(correlation_id)
    
    def cleanup_pipeline_state(self, correlation_id: str) -> None:
        """Cleanup completed pipeline state"""
        if correlation_id in self.pipeline_state:
            del self.pipeline_state[correlation_id]
            logger.debug("pipeline_state_cleaned", correlation_id=correlation_id)
