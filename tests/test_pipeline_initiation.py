"""Tests for pipeline initiation logic (Task 4.3)"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from src.services.pipeline_service import PipelineService
from src.services.progress_service import ProgressTracker
from src.models import DocumentType
from src.infrastructure.mcp_protocol import MessageType, MessagePriority


class TestPipelineInitiation:
    """Test pipeline initiation logic"""
    
    @pytest.mark.asyncio
    async def test_initiate_document_processing_success(self):
        """Test successful pipeline initiation"""
        service = PipelineService()
        
        with patch('src.services.pipeline_service.message_queue') as mock_queue:
            mock_queue.publish = AsyncMock()
            
            correlation_id = await service.initiate_document_processing(
                document_id="doc-123",
                property_id="prop-456",
                document_type=DocumentType.DEED,
                storage_location="s3://bucket/doc-123.pdf",
                page_count=5,
                file_size=1024000,
                jurisdiction="CA"
            )
            
            # Verify message was published
            assert mock_queue.publish.called
            call_args = mock_queue.publish.call_args
            
            # Verify message structure
            message = call_args[1]['message']
            assert message.message_type == MessageType.DOCUMENT_INGESTED
            assert message.source_agent == "document_ingestion_agent"
            assert message.target_agent == "ocr_agent"
            assert message.payload['document_id'] == "doc-123"
            assert message.payload['property_id'] == "prop-456"
            assert message.payload['document_type'] == "deed"
            
            # Verify correlation_id returned
            assert correlation_id is not None
    
    @pytest.mark.asyncio
    async def test_initiate_with_progress_tracking(self):
        """Test pipeline initiation with progress tracking"""
        service = PipelineService()
        tracker = ProgressTracker()
        
        # Initialize progress
        tracker.initialize_progress(
            document_id="doc-123",
            property_id="prop-456",
            total_steps=5
        )
        
        with patch('src.services.pipeline_service.message_queue') as mock_queue:
            mock_queue.publish = AsyncMock()
            
            await service.initiate_document_processing(
                document_id="doc-123",
                property_id="prop-456",
                document_type=DocumentType.DEED,
                storage_location="s3://bucket/doc-123.pdf",
                page_count=5,
                file_size=1024000,
                jurisdiction="CA",
                progress_tracker=tracker
            )
            
            # Verify progress was updated
            progress = tracker.get_progress("doc-123")
            assert progress is not None
            assert progress['completed_steps'] == 1
            assert progress['current_stage'] == "queued_for_ocr"
            assert progress['status'] == "processing"
    
    @pytest.mark.asyncio
    async def test_initiate_failure_updates_progress(self):
        """Test that pipeline initiation failure updates progress"""
        service = PipelineService()
        tracker = ProgressTracker()
        
        # Initialize progress
        tracker.initialize_progress(
            document_id="doc-123",
            property_id="prop-456",
            total_steps=5
        )
        
        with patch('src.services.pipeline_service.message_queue') as mock_queue:
            mock_queue.publish = AsyncMock(side_effect=Exception("Queue unavailable"))
            
            with pytest.raises(Exception):
                await service.initiate_document_processing(
                    document_id="doc-123",
                    property_id="prop-456",
                    document_type=DocumentType.DEED,
                    storage_location="s3://bucket/doc-123.pdf",
                    page_count=5,
                    file_size=1024000,
                    jurisdiction="CA",
                    progress_tracker=tracker
                )
            
            # Verify progress was marked as failed
            progress = tracker.get_progress("doc-123")
            assert progress is not None
            assert progress['status'] == "failed"
            assert "Pipeline initiation failed" in progress['error']
    
    @pytest.mark.asyncio
    async def test_publish_processing_failed(self):
        """Test publishing processing failure message"""
        service = PipelineService()
        
        with patch('src.services.pipeline_service.message_queue') as mock_queue:
            mock_queue.publish = AsyncMock()
            
            await service.publish_processing_failed(
                document_id="doc-123",
                property_id="prop-456",
                agent_name="document_ingestion_agent",
                error_type="storage_failure",
                error_message="Failed to upload to S3",
                is_retryable=True,
                retry_count=0
            )
            
            # Verify failure message was published
            assert mock_queue.publish.called
            call_args = mock_queue.publish.call_args
            
            message = call_args[1]['message']
            assert message.message_type == MessageType.PROCESSING_FAILED
            assert message.priority == MessagePriority.HIGH
            assert message.payload['error_type'] == "storage_failure"
            assert message.payload['is_retryable'] is True


class TestProgressTracking:
    """Test progress tracking functionality"""
    
    def test_initialize_progress(self):
        """Test progress initialization"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress(
            document_id="doc-123",
            property_id="prop-456",
            total_steps=5
        )
        
        progress = tracker.get_progress("doc-123")
        assert progress is not None
        assert progress['document_id'] == "doc-123"
        assert progress['property_id'] == "prop-456"
        assert progress['total_steps'] == 5
        assert progress['completed_steps'] == 0
        assert progress['percentage'] == 0
        assert progress['status'] == "processing"
    
    def test_update_progress(self):
        """Test progress updates"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress("doc-123", "prop-456", total_steps=5)
        
        # Update to 25%
        tracker.update_progress("doc-123", completed_steps=1, current_stage="ocr")
        progress = tracker.get_progress("doc-123")
        assert progress['percentage'] == 20
        assert progress['current_stage'] == "ocr"
        
        # Update to 50%
        tracker.update_progress("doc-123", completed_steps=2, current_stage="nlp")
        progress = tracker.get_progress("doc-123")
        assert progress['percentage'] == 40
        
        # Update to 100%
        tracker.update_progress("doc-123", completed_steps=5, current_stage="completed")
        progress = tracker.get_progress("doc-123")
        assert progress['percentage'] == 100
    
    def test_mark_completed(self):
        """Test marking document as completed"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress("doc-123", "prop-456", total_steps=5)
        tracker.mark_completed("doc-123")
        
        progress = tracker.get_progress("doc-123")
        assert progress['status'] == "completed"
        assert progress['percentage'] == 100
        assert progress['completed_steps'] == 5
    
    def test_mark_failed(self):
        """Test marking document as failed"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress("doc-123", "prop-456", total_steps=5)
        tracker.mark_failed("doc-123", "OCR processing failed")
        
        progress = tracker.get_progress("doc-123")
        assert progress['status'] == "failed"
        assert progress['error'] == "OCR processing failed"
    
    def test_get_property_progress(self):
        """Test getting aggregated property progress"""
        tracker = ProgressTracker()
        
        # Initialize multiple documents
        tracker.initialize_progress("doc-1", "prop-456", total_steps=5)
        tracker.initialize_progress("doc-2", "prop-456", total_steps=5)
        tracker.initialize_progress("doc-3", "prop-456", total_steps=5)
        
        # Update progress
        tracker.update_progress("doc-1", completed_steps=5, current_stage="completed")
        tracker.mark_completed("doc-1")
        
        tracker.update_progress("doc-2", completed_steps=2, current_stage="nlp")
        
        tracker.mark_failed("doc-3", "Processing error")
        
        # Get property progress
        property_progress = tracker.get_property_progress("prop-456")
        
        assert property_progress['property_id'] == "prop-456"
        assert property_progress['total_documents'] == 3
        assert property_progress['completed_documents'] == 1
        assert property_progress['processing_documents'] == 1
        assert property_progress['failed_documents'] == 1
        assert property_progress['overall_percentage'] > 0


class TestStorageFailureHandling:
    """Test storage failure handling with missing document checklist"""
    
    @pytest.mark.asyncio
    async def test_handle_storage_failure(self):
        """Test creating missing document entry on storage failure"""
        from src.services.document_ingestion_service import DocumentIngestionService
        
        service = DocumentIngestionService(None)
        
        # Mock missing document repository
        mock_repo = MagicMock()
        mock_missing_doc = MagicMock()
        mock_missing_doc.missing_doc_id = "missing-123"
        mock_repo.create = AsyncMock(return_value=mock_missing_doc)
        
        missing_doc_id = await service.handle_storage_failure(
            property_id="prop-456",
            filename="deed.pdf",
            document_type=DocumentType.DEED,
            error_message="S3 connection timeout",
            missing_doc_repo=mock_repo
        )
        
        # Verify missing document was created
        assert mock_repo.create.called
        call_args = mock_repo.create.call_args[1]
        
        assert call_args['property_id'] == "prop-456"
        assert call_args['document_type'] == DocumentType.DEED
        assert "deed.pdf" in call_args['reason']
        assert "S3 connection timeout" in call_args['reason']
        assert call_args['priority'] == 3  # High priority
        
        assert missing_doc_id == "missing-123"
