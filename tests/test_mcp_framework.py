"""Tests for MCP framework and A2A pipeline infrastructure"""

import pytest
import asyncio
from datetime import datetime

from src.infrastructure import (
    MCPMessage,
    MessageType,
    MessagePriority,
    create_mcp_message,
    DocumentIngestedMessage,
    BaseAgent,
    MessageQueueWrapper,
    MessageRouter,
    PipelineOrchestrator,
)


class TestMCPProtocol:
    """Test MCP message protocol definitions"""
    
    def test_create_mcp_message(self):
        """Test MCP message creation"""
        payload = {"document_id": "doc123", "property_id": "prop456"}
        
        message = create_mcp_message(
            message_type=MessageType.DOCUMENT_INGESTED,
            source_agent="test_agent",
            payload=payload,
            priority=MessagePriority.HIGH
        )
        
        assert message.message_type == MessageType.DOCUMENT_INGESTED
        assert message.source_agent == "test_agent"
        assert message.payload == payload
        assert message.priority == MessagePriority.HIGH
        assert message.message_id is not None
        assert message.correlation_id is not None
    
    def test_message_serialization(self):
        """Test message JSON serialization"""
        payload = {"document_id": "doc123"}
        
        message = create_mcp_message(
            message_type=MessageType.OCR_COMPLETED,
            source_agent="ocr_agent",
            payload=payload
        )
        
        # Serialize to JSON
        json_str = message.model_dump_json()
        assert json_str is not None
        
        # Deserialize from JSON
        restored = MCPMessage.model_validate_json(json_str)
        assert restored.message_id == message.message_id
        assert restored.message_type == message.message_type
        assert restored.payload == payload
    
    def test_document_ingested_message(self):
        """Test DocumentIngestedMessage payload"""
        payload = DocumentIngestedMessage(
            document_id="doc123",
            property_id="prop456",
            document_type="deed",
            storage_location="s3://bucket/doc123.pdf",
            page_count=5,
            file_size=1024000,
            jurisdiction="CA"
        )
        
        assert payload.document_id == "doc123"
        assert payload.property_id == "prop456"
        assert payload.document_type == "deed"
        assert payload.page_count == 5


class TestMessageRouter:
    """Test message routing logic"""
    
    def test_routing_rules(self):
        """Test routing rules configuration"""
        router = MessageRouter(None)
        
        # Test routing rules exist for pipeline stages
        assert MessageType.DOCUMENT_INGESTED in router.ROUTING_RULES
        assert MessageType.OCR_COMPLETED in router.ROUTING_RULES
        assert MessageType.ENTITY_EXTRACTED in router.ROUTING_RULES
        assert MessageType.VALIDATION_COMPLETED in router.ROUTING_RULES
    
    def test_get_next_agent(self):
        """Test getting next agent in pipeline"""
        router = MessageRouter(None)
        
        next_agent = router.get_next_agent(MessageType.DOCUMENT_INGESTED)
        assert next_agent == "ocr"
        
        next_agent = router.get_next_agent(MessageType.OCR_COMPLETED)
        assert next_agent == "nlp"
    
    def test_pipeline_sequence(self):
        """Test complete pipeline sequence"""
        router = MessageRouter(None)
        
        sequence = router.get_pipeline_sequence()
        assert len(sequence) == 6
        assert sequence[0] == "document_ingestion"
        assert sequence[1] == "ocr"
        assert sequence[-1] == "output_generation"


class MockAgent(BaseAgent):
    """Mock agent for testing"""
    
    def __init__(self, agent_name: str, message_queue: MessageQueueWrapper):
        super().__init__(agent_name, message_queue, [])
        self.initialized = False
        self.cleaned_up = False
        self.messages_received = []
    
    async def initialize(self):
        self.initialized = True
    
    async def cleanup(self):
        self.cleaned_up = True
    
    async def process_message(self, message: MCPMessage):
        self.messages_received.append(message)


class TestBaseAgent:
    """Test base agent functionality"""
    
    @pytest.mark.asyncio
    async def test_agent_lifecycle(self):
        """Test agent start and stop lifecycle"""
        mock_queue = MessageQueueWrapper()
        agent = MockAgent("test_agent", mock_queue)
        
        assert agent.status == "stopped"
        assert not agent.is_running
        
        # Note: We can't fully test start/stop without RabbitMQ connection
        # This tests the basic structure
        assert agent.agent_name == "test_agent"
        assert agent.processed_messages == 0
        assert agent.failed_messages == 0
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test agent health check"""
        mock_queue = MessageQueueWrapper()
        agent = MockAgent("test_agent", mock_queue)
        
        health = await agent.health_check()
        
        assert health.agent_name == "test_agent"
        assert health.status == "stopped"
        assert health.processed_messages == 0
        assert health.failed_messages == 0
        assert isinstance(health.uptime_seconds, float)


class TestPipelineOrchestrator:
    """Test pipeline orchestration"""
    
    def test_pipeline_state_initialization(self):
        """Test pipeline state tracking"""
        router = MessageRouter(None)
        orchestrator = PipelineOrchestrator(router)
        
        assert len(orchestrator.pipeline_state) == 0
    
    def test_get_pipeline_progress(self):
        """Test getting pipeline progress"""
        router = MessageRouter(None)
        orchestrator = PipelineOrchestrator(router)
        
        # Test with non-existent correlation_id
        progress = orchestrator.get_pipeline_progress("unknown")
        assert progress is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
