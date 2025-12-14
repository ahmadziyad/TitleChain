"""Infrastructure components for MCP framework and A2A pipeline"""

from src.infrastructure.mcp_protocol import (
    MCPMessage,
    MessageType,
    MessagePriority,
    ProcessingStatus,
    DocumentIngestedMessage,
    OCRCompletedMessage,
    EntityExtractedMessage,
    ValidationCompletedMessage,
    RiskScoredMessage,
    ProcessingFailedMessage,
    AgentHealthCheckMessage,
    create_mcp_message,
)

from src.infrastructure.message_queue import (
    MessageQueueWrapper,
    message_queue,
)

from src.infrastructure.base_agent import (
    BaseAgent,
    AgentStatus,
)

from src.infrastructure.message_router import (
    MessageRouter,
    PipelineOrchestrator,
)

from src.infrastructure.tracing import (
    configure_logging,
    configure_tracing,
    instrument_fastapi,
    TracingContext,
    MessageTracer,
    message_tracer,
    get_logger,
    add_log_context,
    clear_log_context,
)


__all__ = [
    # MCP Protocol
    "MCPMessage",
    "MessageType",
    "MessagePriority",
    "ProcessingStatus",
    "DocumentIngestedMessage",
    "OCRCompletedMessage",
    "EntityExtractedMessage",
    "ValidationCompletedMessage",
    "RiskScoredMessage",
    "ProcessingFailedMessage",
    "AgentHealthCheckMessage",
    "create_mcp_message",
    
    # Message Queue
    "MessageQueueWrapper",
    "message_queue",
    
    # Base Agent
    "BaseAgent",
    "AgentStatus",
    
    # Message Router
    "MessageRouter",
    "PipelineOrchestrator",
    
    # Tracing and Logging
    "configure_logging",
    "configure_tracing",
    "instrument_fastapi",
    "TracingContext",
    "MessageTracer",
    "message_tracer",
    "get_logger",
    "add_log_context",
    "clear_log_context",
]
