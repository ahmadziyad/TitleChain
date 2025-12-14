"""MCP (Model Context Protocol) message definitions and schemas"""

from enum import Enum
from typing import Any, Dict, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field, ConfigDict
import uuid


class MessageType(str, Enum):
    """MCP message types for A2A pipeline"""
    DOCUMENT_INGESTED = "document.ingested"
    OCR_COMPLETED = "ocr.completed"
    ENTITY_EXTRACTED = "entity.extracted"
    VALIDATION_COMPLETED = "validation.completed"
    RISK_SCORED = "risk.scored"
    PROCESSING_FAILED = "processing.failed"
    AGENT_HEALTH_CHECK = "agent.health_check"


class MessagePriority(str, Enum):
    """Message priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class ProcessingStatus(str, Enum):
    """Document processing status"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class MCPMessage(BaseModel):
    """Base MCP message structure for agent communication"""
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    message_type: MessageType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source_agent: str
    target_agent: Optional[str] = None
    correlation_id: str  # Links related messages in pipeline
    priority: MessagePriority = MessagePriority.NORMAL
    retry_count: int = 0
    max_retries: int = 3
    payload: Dict[str, Any]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentIngestedMessage(BaseModel):
    """Payload for document ingestion completion"""
    document_id: str
    property_id: str
    document_type: str
    storage_location: str
    page_count: int
    file_size: int
    jurisdiction: str


class OCRCompletedMessage(BaseModel):
    """Payload for OCR completion"""
    document_id: str
    property_id: str
    extracted_text: str
    confidence: float
    page_count: int
    processing_time: float


class EntityExtractedMessage(BaseModel):
    """Payload for entity extraction completion"""
    document_id: str
    property_id: str
    entities: list[Dict[str, Any]]
    relationships: list[Dict[str, Any]]
    confidence: float


class ValidationCompletedMessage(BaseModel):
    """Payload for validation completion"""
    document_id: str
    property_id: str
    is_valid: bool
    issues: list[Dict[str, Any]]
    applied_rules: list[str]


class RiskScoredMessage(BaseModel):
    """Payload for risk scoring completion"""
    property_id: str
    overall_score: float
    risk_level: str
    requires_senior_review: bool
    component_scores: Dict[str, float]


class ProcessingFailedMessage(BaseModel):
    """Payload for processing failure"""
    document_id: Optional[str] = None
    property_id: Optional[str] = None
    agent_name: str
    error_type: str
    error_message: str
    is_retryable: bool
    retry_count: int


class AgentHealthCheckMessage(BaseModel):
    """Payload for agent health check"""
    agent_name: str
    status: str
    uptime_seconds: float
    processed_messages: int
    failed_messages: int
    last_activity: datetime


def create_mcp_message(
    message_type: MessageType,
    source_agent: str,
    payload: Dict[str, Any],
    correlation_id: Optional[str] = None,
    target_agent: Optional[str] = None,
    priority: MessagePriority = MessagePriority.NORMAL,
    metadata: Optional[Dict[str, Any]] = None
) -> MCPMessage:
    """Factory function to create MCP messages"""
    
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())
    
    return MCPMessage(
        message_type=message_type,
        source_agent=source_agent,
        target_agent=target_agent,
        correlation_id=correlation_id,
        priority=priority,
        payload=payload,
        metadata=metadata or {}
    )
