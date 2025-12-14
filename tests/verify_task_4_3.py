"""Verification script for Task 4.3: Pipeline Initiation Logic

This script verifies the implementation of:
1. Pipeline initiation with message publishing
2. Error handling for storage failures with missing document checklist
3. Progress tracking integration

Requirements: 1.5, 2.1, 10.4
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.pipeline_service import PipelineService
from src.services.progress_service import ProgressTracker
from src.services.document_ingestion_service import DocumentIngestionService
from src.models import DocumentType
from src.infrastructure.mcp_protocol import MessageType


async def verify_pipeline_initiation():
    """Verify pipeline initiation publishes messages correctly"""
    print("\n=== Verifying Pipeline Initiation ===")
    
    service = PipelineService()
    
    with patch('src.services.pipeline_service.message_queue') as mock_queue:
        mock_queue.publish = AsyncMock()
        
        correlation_id = await service.initiate_document_processing(
            document_id="test-doc-123",
            property_id="test-prop-456",
            document_type=DocumentType.DEED,
            storage_location="s3://test-bucket/test-doc-123.pdf",
            page_count=5,
            file_size=1024000,
            jurisdiction="CA"
        )
        
        # Verify message was published
        assert mock_queue.publish.called, "❌ Message queue publish not called"
        print("✓ Pipeline initiation publishes message to queue")
        
        # Verify message structure
        call_args = mock_queue.publish.call_args
        message = call_args[1]['message']
        
        assert message.message_type == MessageType.DOCUMENT_INGESTED, "❌ Wrong message type"
        print("✓ Message type is DOCUMENT_INGESTED")
        
        assert message.source_agent == "document_ingestion_agent", "❌ Wrong source agent"
        print("✓ Source agent is document_ingestion_agent")
        
        assert message.target_agent == "ocr_agent", "❌ Wrong target agent"
        print("✓ Target agent is ocr_agent")
        
        assert message.payload['document_id'] == "test-doc-123", "❌ Wrong document_id in payload"
        assert message.payload['property_id'] == "test-prop-456", "❌ Wrong property_id in payload"
        print("✓ Message payload contains correct document and property IDs")
        
        assert correlation_id is not None, "❌ No correlation_id returned"
        print(f"✓ Correlation ID returned: {correlation_id}")
        
        print("\n✅ Pipeline initiation verification PASSED")


async def verify_progress_tracking():
    """Verify progress tracking integration"""
    print("\n=== Verifying Progress Tracking ===")
    
    service = PipelineService()
    tracker = ProgressTracker()
    
    # Initialize progress
    tracker.initialize_progress(
        document_id="test-doc-123",
        property_id="test-prop-456",
        total_steps=5
    )
    print("✓ Progress tracking initialized")
    
    with patch('src.services.pipeline_service.message_queue') as mock_queue:
        mock_queue.publish = AsyncMock()
        
        await service.initiate_document_processing(
            document_id="test-doc-123",
            property_id="test-prop-456",
            document_type=DocumentType.DEED,
            storage_location="s3://test-bucket/test-doc-123.pdf",
            page_count=5,
            file_size=1024000,
            jurisdiction="CA",
            progress_tracker=tracker
        )
        
        # Verify progress was updated
        progress = tracker.get_progress("test-doc-123")
        assert progress is not None, "❌ Progress not found"
        assert progress['completed_steps'] == 1, "❌ Wrong completed steps"
        assert progress['current_stage'] == "queued_for_ocr", "❌ Wrong stage"
        assert progress['status'] == "processing", "❌ Wrong status"
        print("✓ Progress updated after pipeline initiation")
        print(f"  - Completed steps: {progress['completed_steps']}/5")
        print(f"  - Current stage: {progress['current_stage']}")
        print(f"  - Percentage: {progress['percentage']}%")
    
    # Test property-level progress
    tracker.initialize_progress("test-doc-124", "test-prop-456", total_steps=5)
    tracker.initialize_progress("test-doc-125", "test-prop-456", total_steps=5)
    tracker.update_progress("test-doc-124", completed_steps=3, current_stage="nlp")
    tracker.mark_completed("test-doc-125")
    
    property_progress = tracker.get_property_progress("test-prop-456")
    assert property_progress['total_documents'] == 3, "❌ Wrong document count"
    print("✓ Property-level progress aggregation works")
    print(f"  - Total documents: {property_progress['total_documents']}")
    print(f"  - Overall percentage: {property_progress['overall_percentage']}%")
    
    print("\n✅ Progress tracking verification PASSED")


async def verify_error_handling():
    """Verify error handling with missing document checklist"""
    print("\n=== Verifying Error Handling ===")
    
    service = PipelineService()
    tracker = ProgressTracker()
    
    # Initialize progress
    tracker.initialize_progress(
        document_id="test-doc-fail",
        property_id="test-prop-456",
        total_steps=5
    )
    
    # Test pipeline failure updates progress
    with patch('src.services.pipeline_service.message_queue') as mock_queue:
        mock_queue.publish = AsyncMock(side_effect=Exception("Queue unavailable"))
        
        try:
            await service.initiate_document_processing(
                document_id="test-doc-fail",
                property_id="test-prop-456",
                document_type=DocumentType.DEED,
                storage_location="s3://test-bucket/test-doc-fail.pdf",
                page_count=5,
                file_size=1024000,
                jurisdiction="CA",
                progress_tracker=tracker
            )
            assert False, "❌ Should have raised exception"
        except Exception:
            pass
        
        # Verify progress was marked as failed
        progress = tracker.get_progress("test-doc-fail")
        assert progress['status'] == "failed", "❌ Progress not marked as failed"
        assert "Pipeline initiation failed" in progress['error'], "❌ Wrong error message"
        print("✓ Pipeline failure updates progress tracker")
        print(f"  - Status: {progress['status']}")
        print(f"  - Error: {progress['error']}")
    
    # Test processing failure message
    with patch('src.services.pipeline_service.message_queue') as mock_queue:
        mock_queue.publish = AsyncMock()
        
        await service.publish_processing_failed(
            document_id="test-doc-123",
            property_id="test-prop-456",
            agent_name="document_ingestion_agent",
            error_type="storage_failure",
            error_message="Failed to upload to S3",
            is_retryable=True,
            retry_count=0
        )
        
        assert mock_queue.publish.called, "❌ Failure message not published"
        call_args = mock_queue.publish.call_args
        message = call_args[1]['message']
        
        assert message.message_type == MessageType.PROCESSING_FAILED, "❌ Wrong message type"
        assert message.payload['error_type'] == "storage_failure", "❌ Wrong error type"
        print("✓ Processing failure message published correctly")
        print(f"  - Error type: {message.payload['error_type']}")
        print(f"  - Is retryable: {message.payload['is_retryable']}")
    
    print("\n✅ Error handling verification PASSED")


async def verify_storage_failure_handling():
    """Verify storage failure creates missing document entry"""
    print("\n=== Verifying Storage Failure Handling ===")
    
    ingestion_service = DocumentIngestionService(None)
    
    # Mock missing document repository
    mock_repo = MagicMock()
    mock_missing_doc = MagicMock()
    mock_missing_doc.missing_doc_id = "missing-test-123"
    mock_repo.create = AsyncMock(return_value=mock_missing_doc)
    
    missing_doc_id = await ingestion_service.handle_storage_failure(
        property_id="test-prop-456",
        filename="test_deed.pdf",
        document_type=DocumentType.DEED,
        error_message="S3 connection timeout",
        missing_doc_repo=mock_repo
    )
    
    # Verify missing document was created
    assert mock_repo.create.called, "❌ Missing document not created"
    call_args = mock_repo.create.call_args[1]
    
    assert call_args['property_id'] == "test-prop-456", "❌ Wrong property_id"
    assert call_args['document_type'] == DocumentType.DEED, "❌ Wrong document_type"
    assert "test_deed.pdf" in call_args['reason'], "❌ Filename not in reason"
    assert "S3 connection timeout" in call_args['reason'], "❌ Error not in reason"
    assert call_args['priority'] == 3, "❌ Wrong priority (should be high)"
    
    print("✓ Storage failure creates missing document entry")
    print(f"  - Missing doc ID: {missing_doc_id}")
    print(f"  - Property ID: {call_args['property_id']}")
    print(f"  - Document type: {call_args['document_type'].value}")
    print(f"  - Priority: {call_args['priority']} (high)")
    print(f"  - Reason: {call_args['reason'][:80]}...")
    
    print("\n✅ Storage failure handling verification PASSED")


async def main():
    """Run all verifications"""
    print("=" * 70)
    print("Task 4.3 Implementation Verification")
    print("Pipeline Initiation Logic")
    print("=" * 70)
    
    try:
        await verify_pipeline_initiation()
        await verify_progress_tracking()
        await verify_error_handling()
        await verify_storage_failure_handling()
        
        print("\n" + "=" * 70)
        print("✅ ALL VERIFICATIONS PASSED")
        print("=" * 70)
        print("\nTask 4.3 Implementation Summary:")
        print("1. ✓ Pipeline initiation publishes messages to A2A pipeline")
        print("2. ✓ Progress tracking integrated with pipeline initiation")
        print("3. ✓ Error handling for pipeline failures")
        print("4. ✓ Storage failures create missing document checklist entries")
        print("\nRequirements Satisfied:")
        print("- Requirement 1.5: Document ingestion message publishing & error handling")
        print("- Requirement 2.1: Message routing to OCR agent")
        print("- Requirement 10.4: Progress tracking for document processing")
        
    except AssertionError as e:
        print(f"\n❌ VERIFICATION FAILED: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
