"""Base agent class with lifecycle management for A2A pipeline"""

import asyncio
from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime, timezone
import structlog

from src.infrastructure.mcp_protocol import (
    MCPMessage,
    MessageType,
    AgentHealthCheckMessage,
    create_mcp_message
)
from src.infrastructure.message_queue import MessageQueueWrapper


logger = structlog.get_logger(__name__)


class AgentStatus:
    """Agent status tracking"""
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


class BaseAgent(ABC):
    """
    Base class for all agents in the A2A pipeline.
    Provides lifecycle management (start, stop, health check).
    Requirements: 2.2, 2.3, 2.4
    """
    
    def __init__(
        self,
        agent_name: str,
        message_queue: MessageQueueWrapper,
        input_routing_keys: Optional[List[str]] = None
    ):
        self.agent_name = agent_name
        self.message_queue = message_queue
        self.input_routing_keys = input_routing_keys or []
        
        # Status tracking
        self.status = AgentStatus.STOPPED
        self.start_time: Optional[datetime] = None
        self.processed_messages = 0
        self.failed_messages = 0
        self.last_activity: Optional[datetime] = None
        
        # Lifecycle control
        self._running = False
        self._tasks: List[asyncio.Task] = []
        
        logger.info("agent_initialized", agent_name=self.agent_name)
    
    async def start(self) -> None:
        """
        Start the agent and begin processing messages.
        Requirement 2.3: Agent lifecycle management
        """
        if self._running:
            logger.warning("agent_already_running", agent_name=self.agent_name)
            return
        
        try:
            self.status = AgentStatus.STARTING
            logger.info("agent_starting", agent_name=self.agent_name)
            
            # Connect to message queue if not connected
            if not self.message_queue.is_connected:
                await self.message_queue.connect()
            
            # Subscribe to input messages
            if self.input_routing_keys:
                queue_name = f"{self.agent_name}_queue"
                await self.message_queue.subscribe(
                    queue_name=queue_name,
                    routing_keys=self.input_routing_keys,
                    callback=self._handle_message,
                    prefetch_count=1
                )
            
            # Initialize agent-specific resources
            await self.initialize()
            
            self._running = True
            self.status = AgentStatus.RUNNING
            self.start_time = datetime.now(timezone.utc)
            
            logger.info("agent_started", agent_name=self.agent_name)
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error("agent_start_failed", agent_name=self.agent_name, error=str(e))
            raise
    
    async def stop(self) -> None:
        """
        Stop the agent and cleanup resources.
        Requirement 2.3: Agent lifecycle management
        """
        if not self._running:
            logger.warning("agent_not_running", agent_name=self.agent_name)
            return
        
        try:
            self.status = AgentStatus.STOPPING
            logger.info("agent_stopping", agent_name=self.agent_name)
            
            self._running = False
            
            # Cancel running tasks
            for task in self._tasks:
                if not task.done():
                    task.cancel()
            
            # Wait for tasks to complete
            if self._tasks:
                await asyncio.gather(*self._tasks, return_exceptions=True)
            
            # Unsubscribe from message queue
            if self.input_routing_keys:
                queue_name = f"{self.agent_name}_queue"
                await self.message_queue.unsubscribe(queue_name)
            
            # Cleanup agent-specific resources
            await self.cleanup()
            
            self.status = AgentStatus.STOPPED
            logger.info("agent_stopped", agent_name=self.agent_name)
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error("agent_stop_failed", agent_name=self.agent_name, error=str(e))
            raise
    
    async def health_check(self) -> AgentHealthCheckMessage:
        """
        Perform health check and return agent status.
        Requirement 2.3: Agent health check
        """
        uptime = 0.0
        if self.start_time:
            uptime = (datetime.now(timezone.utc) - self.start_time).total_seconds()
        
        health = AgentHealthCheckMessage(
            agent_name=self.agent_name,
            status=self.status,
            uptime_seconds=uptime,
            processed_messages=self.processed_messages,
            failed_messages=self.failed_messages,
            last_activity=self.last_activity or datetime.now(timezone.utc)
        )
        
        logger.debug(
            "health_check",
            agent_name=self.agent_name,
            status=self.status,
            uptime=uptime
        )
        
        return health
    
    async def _handle_message(self, message: MCPMessage) -> None:
        """
        Internal message handler with error tracking.
        Requirement 2.4: Message routing with error handling
        """
        try:
            self.last_activity = datetime.now(timezone.utc)
            
            logger.info(
                "agent_processing_message",
                agent_name=self.agent_name,
                message_id=message.message_id,
                message_type=message.message_type,
                correlation_id=message.correlation_id
            )
            
            # Process message in agent-specific logic
            await self.process_message(message)
            
            self.processed_messages += 1
            
            logger.info(
                "agent_message_processed",
                agent_name=self.agent_name,
                message_id=message.message_id,
                total_processed=self.processed_messages
            )
            
        except Exception as e:
            self.failed_messages += 1
            
            logger.error(
                "agent_message_failed",
                agent_name=self.agent_name,
                message_id=message.message_id,
                error=str(e),
                total_failed=self.failed_messages
            )
            
            # Publish failure message
            await self._publish_failure(message, str(e))
            
            raise
    
    async def _publish_failure(self, original_message: MCPMessage, error: str) -> None:
        """Publish processing failure message"""
        from src.infrastructure.mcp_protocol import ProcessingFailedMessage
        
        failure_payload = ProcessingFailedMessage(
            document_id=original_message.payload.get("document_id"),
            property_id=original_message.payload.get("property_id"),
            agent_name=self.agent_name,
            error_type=type(error).__name__,
            error_message=error,
            is_retryable=original_message.retry_count < original_message.max_retries,
            retry_count=original_message.retry_count
        ).model_dump()
        
        failure_message = create_mcp_message(
            message_type=MessageType.PROCESSING_FAILED,
            source_agent=self.agent_name,
            payload=failure_payload,
            correlation_id=original_message.correlation_id
        )
        
        await self.message_queue.publish(failure_message)
    
    async def publish_message(
        self,
        message_type: MessageType,
        payload: dict,
        correlation_id: str,
        target_agent: Optional[str] = None
    ) -> None:
        """
        Publish message to the A2A pipeline.
        Requirement 2.1: Agent-to-agent communication
        """
        message = create_mcp_message(
            message_type=message_type,
            source_agent=self.agent_name,
            target_agent=target_agent,
            payload=payload,
            correlation_id=correlation_id
        )
        
        await self.message_queue.publish(message)
        
        logger.info(
            "agent_published_message",
            agent_name=self.agent_name,
            message_type=message_type,
            message_id=message.message_id,
            correlation_id=correlation_id
        )
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize agent-specific resources. Override in subclass."""
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """Cleanup agent-specific resources. Override in subclass."""
        pass
    
    @abstractmethod
    async def process_message(self, message: MCPMessage) -> None:
        """Process incoming message. Override in subclass."""
        pass
    
    @property
    def is_running(self) -> bool:
        """Check if agent is running"""
        return self._running and self.status == AgentStatus.RUNNING
