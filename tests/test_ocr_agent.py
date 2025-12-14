"""Tests for OCR Agent implementation"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from src.agents.ocr_agent import OCRAgent
from src.infrastructure.mcp_protocol import (
    MCPMessage,
    MessageType,
    create_mcp_message
)
from src.infrastructure.db_models import ProcessingStatus
from src.models.validation import OCRResult, PageOCRResult, BoundingBox


class TestOCRAgent:
    """Test OCR Agent functionality"""
    
    @pytest.fixture
    def mock_message_queue(self):
        """Create mock message queue"""
        queue = Mock()
        queue.connect = AsyncMock()
        queue.subscribe = AsyncMock()
        queue.unsubscribe = AsyncMock()
        queue.publish = AsyncMock()
        queue.is_connected = True
        return queue
    
    @pytest.fixture
    def mock_storage_service(self):
        """Create mock storage service"""
        service = Mock()
        service.download_file = AsyncMock()
        return service
    
    @pytest.fixture
    def mock_document_repository(self):
        """Create mock document repository"""
        repo = Mock()
        repo.update_processing_status = AsyncMock()
        repo.store_ocr_result = AsyncMock()
        return repo
    
    @pytest.fixture
    def mock_ocr_service(self):
        """Create mock OCR service"""
        service = Mock()
        
        # Create mock OCR result
        page_result = PageOCRResult(
            page_number=1,
            text="This is a test document",
            confidence=0.95,
            bounding_boxes=[]
        )
        
        ocr_result = OCRResult(
            document_id="test-doc-123",
            extracted_text="This is a test document",
            confidence=0.95,
            page_results=[page_result],
            processing_time=1.5
        )
        
        service.process_document = AsyncMock(return_value=ocr_result)
        return service
    
    @pytest.fixture
    def ocr_agent(
        self,
        mock_message_queue,
        mock_storage_service,
        mock_document_repository,
        mock_ocr_service
    ):
        """Create OCR agent with mocked dependencies"""
        return OCRAgent(
            message_queue=mock_message_queue,
            storage_service=mock_storage_service,
            document_repository=mock_document_repository,
            ocr_service=mock_ocr_service
        )
    
    @pytest.mark.asyncio
    async def test_ocr_agent_initialization(self, ocr_agent):
        """Test OCR agent initializes correctly"""
        assert ocr_agent.agent_name == "ocr_agent"
        assert ocr_agent.input_routing_keys == [MessageType.DOCUMENT_INGESTED]
        assert ocr_agent.max_retries == 3
    
    @pytest.mark.asyncio
    async def test_process_document_ingested_message(
        self,
        ocr_agent,
        mock_storage_service,
        mock_document_repository,
        mock_ocr_service,
        mock_message_queue
    ):
        """Test processing document ingested message"""
        # Create test message
        payload = {
            "document_id": "test-doc-123",
            "property_id": "test-prop-456",
            "storage_location": "documents/test-doc-123.pdf",
            "document_type": "deed",
            "page_count": 1,
            "file_size": 1024
        }
        
        message = create_mcp_message(
            message_type=MessageType.DOCUMENT_INGESTED,
            source_agent="document_ingestion_agent",
            target_agent="ocr_agent",
            payload=payload
        )
        
        # Mock file operations
        with patch('os.makedirs'), patch('os.path.exists', return_value=True), \
             patch('os.remove'):
            
            # Process message
            await ocr_agent.process_message(message)
        
        # Verify status updates
        assert mock_document_repository.update_processing_status.call_count == 2
        
        # First call: Update to OCR_PROCESSING
        first_call = mock_document_repository.update_processing_status.call_args_list[0]
        assert first_call[1]['document_id'] == "test-doc-123"
        assert first_call[1]['status'] == ProcessingStatus.OCR_PROCESSING
        
        # Second call: Update to NLP_PROCESSING
        second_call = mock_document_repository.update_processing_status.call_args_list[1]
        assert second_call[1]['document_id'] == "test-doc-123"
        assert second_call[1]['status'] == ProcessingStatus.NLP_PROCESSING
        
        # Verify OCR service was called
        mock_ocr_service.process_document.assert_called_once()
        
        # Verify OCR result was stored
        mock_document_repository.store_ocr_result.assert_called_once()
        store_call = mock_document_repository.store_ocr_result.call_args[1]
        assert store_call['document_id'] == "test-doc-123"
        assert store_call['extracted_text'] == "This is a test document"
        assert store_call['confidence'] == 0.95
        
        # Verify OCR completion message was published
        mock_message_queue.publish.assert_called_once()
        published_message = mock_message_queue.publish.call_args[0][0]
        assert published_message.message_type == MessageType.OCR_COMPLETED
        assert published_message.payload['document_id'] == "test-doc-123"
        assert published_message.payload['property_id'] == "test-prop-456"
    
    @pytest.mark.asyncio
    async def test_ocr_agent_handles_unsupported_message(self, ocr_agent):
        """Test OCR agent handles unsupported message types"""
        # Create unsupported message
        message = create_mcp_message(
            message_type=MessageType.ENTITY_EXTRACTED,
            source_agent="nlp_agent",
            payload={}
        )
        
        # Should not raise exception, just log warning
        await ocr_agent.process_message(message)
    
    @pytest.mark.asyncio
    async def test_ocr_agent_retry_on_failure(
        self,
        ocr_agent,
        mock_storage_service,
        mock_document_repository,
        mock_ocr_service,
        mock_message_queue
    ):
        """Test OCR agent retries on failure"""
        # Make OCR service fail
        mock_ocr_service.process_document.side_effect = Exception("OCR failed")
        
        # Create test message
        payload = {
            "document_id": "test-doc-123",
            "property_id": "test-prop-456",
            "storage_location": "documents/test-doc-123.pdf",
            "document_type": "deed"
        }
        
        message = create_mcp_message(
            message_type=MessageType.DOCUMENT_INGESTED,
            source_agent="document_ingestion_agent",
            payload=payload
        )
        message.retry_count = 0
        
        # Mock file operations
        with patch('os.makedirs'), patch('os.path.exists', return_value=True), \
             patch('os.remove'):
            
            # Process message (should fail and retry)
            with pytest.raises(Exception):
                await ocr_agent.process_message(message)
        
        # Verify status was updated to FAILED
        calls = mock_document_repository.update_processing_status.call_args_list
        failed_call = [c for c in calls if c[1]['status'] == ProcessingStatus.FAILED]
        assert len(failed_call) > 0
        
        # Verify retry message was published
        retry_calls = [
            c for c in mock_message_queue.publish.call_args_list
            if c[0][0].message_type == MessageType.DOCUMENT_INGESTED
        ]
        assert len(retry_calls) > 0


class TestOCRService:
    """Test OCR Service functionality"""
    
    def test_ocr_service_imports(self):
        """Test OCR service can be imported"""
        from src.services.ocr_service import OCRService
        
        service = OCRService()
        assert service is not None
        assert service.min_confidence == 0.0
        assert service.target_dpi == 300
    
    def test_handwriting_service_imports(self):
        """Test handwriting recognition service can be imported"""
        from src.services.handwriting_recognition_service import HandwritingRecognitionService
        
        service = HandwritingRecognitionService()
        assert service is not None


class TestOCRDataModels:
    """Test OCR data models"""
    
    def test_bounding_box_model(self):
        """Test BoundingBox data model"""
        bbox = BoundingBox(
            x=10,
            y=20,
            width=100,
            height=50,
            confidence=0.95,
            text="Test"
        )
        
        assert bbox.x == 10
        assert bbox.y == 20
        assert bbox.width == 100
        assert bbox.height == 50
        assert bbox.confidence == 0.95
        assert bbox.text == "Test"
    
    def test_page_ocr_result_model(self):
        """Test PageOCRResult data model"""
        bbox = BoundingBox(
            x=10, y=20, width=100, height=50,
            confidence=0.95, text="Test"
        )
        
        page_result = PageOCRResult(
            page_number=1,
            text="Test page",
            confidence=0.95,
            bounding_boxes=[bbox]
        )
        
        assert page_result.page_number == 1
        assert page_result.text == "Test page"
        assert page_result.confidence == 0.95
        assert len(page_result.bounding_boxes) == 1
    
    def test_ocr_result_model(self):
        """Test OCRResult data model"""
        page_result = PageOCRResult(
            page_number=1,
            text="Test page",
            confidence=0.95,
            bounding_boxes=[]
        )
        
        ocr_result = OCRResult(
            document_id="doc-123",
            extracted_text="Test page",
            confidence=0.95,
            page_results=[page_result],
            processing_time=1.5
        )
        
        assert ocr_result.document_id == "doc-123"
        assert ocr_result.extracted_text == "Test page"
        assert ocr_result.confidence == 0.95
        assert len(ocr_result.page_results) == 1
        assert ocr_result.processing_time == 1.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
