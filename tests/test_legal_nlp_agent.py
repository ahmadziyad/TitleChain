"""Tests for Legal NLP Agent"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from src.agents.legal_nlp_agent import LegalNLPAgent
from src.infrastructure.mcp_protocol import MCPMessage, MessageType, create_mcp_message
from src.models.entity import Entity, EntityType, Relationship, RelationshipType, TextPosition
from src.models import DocumentType, ProcessingStatus


@pytest.fixture
def mock_message_queue():
    """Create mock message queue"""
    queue = AsyncMock()
    queue.is_connected = True
    return queue


@pytest.fixture
def mock_entity_repository():
    """Create mock entity repository"""
    repo = AsyncMock()
    repo.store_entities = AsyncMock(return_value=[])
    return repo


@pytest.fixture
def mock_relationship_repository():
    """Create mock relationship repository"""
    repo = AsyncMock()
    repo.store_relationships = AsyncMock(return_value=[])
    return repo


@pytest.fixture
def mock_document_repository():
    """Create mock document repository"""
    repo = AsyncMock()
    
    # Mock document
    mock_doc = MagicMock()
    mock_doc.document_id = "test-doc-123"
    mock_doc.document_type = DocumentType.DEED
    mock_doc.property_id = "test-prop-123"
    
    repo.get_by_document_id = AsyncMock(return_value=mock_doc)
    repo.update_processing_status = AsyncMock(return_value=mock_doc)
    
    return repo


@pytest.fixture
def mock_entity_extraction_service():
    """Create mock entity extraction service"""
    service = AsyncMock()
    
    # Mock entities
    entities = [
        Entity(
            entity_id="entity-1",
            document_id="test-doc-123",
            entity_type=EntityType.PERSON,
            value="John Doe",
            normalized_value="John Doe",
            confidence=0.9,
            position=TextPosition(start=0, end=8, page=1)
        ),
        Entity(
            entity_id="entity-2",
            document_id="test-doc-123",
            entity_type=EntityType.PERSON,
            value="Jane Smith",
            normalized_value="Jane Smith",
            confidence=0.9,
            position=TextPosition(start=20, end=30, page=1)
        )
    ]
    
    service.extract_and_store_entities = AsyncMock(return_value=(entities, 0.9))
    service.store_relationships = AsyncMock(return_value=[])
    service.serialize_entities = MagicMock(return_value=[
        {
            "entity_id": "entity-1",
            "document_id": "test-doc-123",
            "entity_type": "person",
            "value": "John Doe",
            "normalized_value": "John Doe",
            "confidence": 0.9,
            "position": {"start": 0, "end": 8, "page": 1}
        }
    ])
    service.serialize_relationships = MagicMock(return_value=[])
    
    return service


@pytest.fixture
def mock_relationship_extraction_service():
    """Create mock relationship extraction service"""
    service = AsyncMock()
    
    # Mock relationships
    relationships = [
        Relationship(
            relationship_id="rel-1",
            document_id="test-doc-123",
            relationship_type=RelationshipType.GRANTOR,
            source_entity_id="entity-1",
            target_entity_id="entity-2",
            confidence=0.85
        )
    ]
    
    service.extract_relationships = AsyncMock(return_value=relationships)
    
    return service


@pytest.fixture
def legal_nlp_agent(
    mock_message_queue,
    mock_entity_repository,
    mock_relationship_repository,
    mock_document_repository,
    mock_entity_extraction_service,
    mock_relationship_extraction_service
):
    """Create Legal NLP Agent with mocked dependencies"""
    agent = LegalNLPAgent(
        message_queue=mock_message_queue,
        entity_repository=mock_entity_repository,
        relationship_repository=mock_relationship_repository,
        document_repository=mock_document_repository,
        entity_extraction_service=mock_entity_extraction_service,
        relationship_extraction_service=mock_relationship_extraction_service
    )
    return agent


@pytest.mark.asyncio
async def test_legal_nlp_agent_initialization(legal_nlp_agent):
    """Test Legal NLP Agent initialization"""
    assert legal_nlp_agent.agent_name == "legal_nlp_agent"
    assert legal_nlp_agent.input_routing_keys == [MessageType.OCR_COMPLETED]
    assert legal_nlp_agent.entity_extraction_service is not None
    assert legal_nlp_agent.relationship_extraction_service is not None


@pytest.mark.asyncio
async def test_legal_nlp_agent_lifecycle(legal_nlp_agent, mock_message_queue):
    """Test Legal NLP Agent lifecycle (start/stop)"""
    # Test start
    await legal_nlp_agent.initialize()
    assert legal_nlp_agent.status == "starting" or legal_nlp_agent.status == "stopped"
    
    # Test cleanup
    await legal_nlp_agent.cleanup()


@pytest.mark.asyncio
async def test_handle_ocr_completed_message(
    legal_nlp_agent,
    mock_entity_extraction_service,
    mock_relationship_extraction_service,
    mock_document_repository
):
    """Test handling OCR completed message"""
    # Create OCR completed message
    message = create_mcp_message(
        message_type=MessageType.OCR_COMPLETED,
        source_agent="ocr_agent",
        payload={
            "document_id": "test-doc-123",
            "property_id": "test-prop-123",
            "extracted_text": "This is a warranty deed from John Doe, grantor, to Jane Smith, grantee.",
            "confidence": 0.95,
            "page_count": 1,
            "processing_time": 2.5
        },
        correlation_id="test-correlation-123"
    )
    
    # Process message
    await legal_nlp_agent.process_message(message)
    
    # Verify entity extraction was called
    mock_entity_extraction_service.extract_and_store_entities.assert_called_once()
    call_args = mock_entity_extraction_service.extract_and_store_entities.call_args
    assert call_args[1]["document_id"] == "test-doc-123"
    assert "warranty deed" in call_args[1]["text"].lower()
    
    # Verify relationship extraction was called
    mock_relationship_extraction_service.extract_relationships.assert_called_once()
    
    # Verify document status was updated
    assert mock_document_repository.update_processing_status.call_count >= 2


@pytest.mark.asyncio
async def test_publish_entity_extracted_message(
    legal_nlp_agent,
    mock_message_queue
):
    """Test publishing entity extracted message"""
    entities = [
        Entity(
            entity_id="entity-1",
            document_id="test-doc-123",
            entity_type=EntityType.PERSON,
            value="John Doe",
            normalized_value="John Doe",
            confidence=0.9,
            position=TextPosition(start=0, end=8, page=1)
        )
    ]
    
    relationships = [
        Relationship(
            relationship_id="rel-1",
            document_id="test-doc-123",
            relationship_type=RelationshipType.GRANTOR,
            source_entity_id="entity-1",
            target_entity_id="entity-2",
            confidence=0.85
        )
    ]
    
    await legal_nlp_agent._publish_entity_extracted(
        document_id="test-doc-123",
        property_id="test-prop-123",
        entities=entities,
        relationships=relationships,
        confidence=0.9,
        correlation_id="test-correlation-123"
    )
    
    # Verify message was published
    mock_message_queue.publish.assert_called_once()
    published_message = mock_message_queue.publish.call_args[0][0]
    assert published_message.message_type == MessageType.ENTITY_EXTRACTED
    assert published_message.payload["document_id"] == "test-doc-123"
    assert published_message.payload["property_id"] == "test-prop-123"


@pytest.mark.asyncio
async def test_error_handling_and_retry(
    legal_nlp_agent,
    mock_entity_extraction_service,
    mock_document_repository,
    mock_message_queue
):
    """Test error handling and retry logic"""
    # Make entity extraction fail
    mock_entity_extraction_service.extract_and_store_entities.side_effect = Exception("Extraction failed")
    
    # Create OCR completed message
    message = create_mcp_message(
        message_type=MessageType.OCR_COMPLETED,
        source_agent="ocr_agent",
        payload={
            "document_id": "test-doc-123",
            "property_id": "test-prop-123",
            "extracted_text": "Test text",
            "confidence": 0.95,
            "page_count": 1,
            "processing_time": 2.5
        },
        correlation_id="test-correlation-123"
    )
    
    # Process message (should fail and retry)
    with pytest.raises(Exception):
        await legal_nlp_agent.process_message(message)
    
    # Verify document status was updated to failed
    mock_document_repository.update_processing_status.assert_called()
    
    # Verify retry message was published
    mock_message_queue.publish.assert_called()
