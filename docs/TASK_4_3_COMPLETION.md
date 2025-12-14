# Task 4.3 Implementation: Pipeline Initiation Logic

## Overview
Task 4.3 has been successfully implemented with all required functionality for pipeline initiation, error handling, and progress tracking.

## Implementation Summary

### 1. Pipeline Initiation (Requirement 1.5, 2.1)

**File: `src/services/pipeline_service.py`**

Enhanced the `initiate_document_processing` method to:
- Publish document ingestion messages to the A2A pipeline
- Route messages from document_ingestion_agent to ocr_agent
- Support correlation IDs for message tracking
- Integrate with progress tracking system
- Handle failures gracefully with progress updates

Key features:
```python
async def initiate_document_processing(
    document_id: str,
    property_id: str,
    document_type: DocumentType,
    storage_location: str,
    page_count: int,
    file_size: int,
    jurisdiction: str,
    correlation_id: Optional[str] = None,
    progress_tracker=None
) -> str:
```

The method:
- Creates an MCP message with `DOCUMENT_INGESTED` type
- Publishes to message queue with routing key "document.ingested"
- Updates progress tracker if provided
- Returns correlation_id for tracking
- Handles exceptions and marks progress as failed

### 2. Error Handling for Storage Failures (Requirement 1.5)

**New Files:**
- `src/infrastructure/db_models.py` - Added `MissingDocumentModel`
- `src/repositories/missing_document_repository.py` - New repository
- `migrations/versions/20251113_add_missing_documents.py` - Database migration

**Enhanced Files:**
- `src/services/document_ingestion_service.py` - Added `handle_storage_failure` method
- `src/api/document_routes.py` - Integrated missing document creation on storage failure

#### Missing Documents Table Schema
```sql
CREATE TABLE missing_documents (
    missing_doc_id VARCHAR(36) PRIMARY KEY,
    property_id VARCHAR(36) REFERENCES properties(property_id),
    document_type ENUM(...),
    reason TEXT NOT NULL,
    expected_date_range_start DATETIME,
    expected_date_range_end DATETIME,
    related_parties JSON,
    suggested_source VARCHAR(255),
    priority INTEGER DEFAULT 5,
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_at DATETIME,
    resolved_by_document_id VARCHAR(36),
    created_at DATETIME,
    updated_at DATETIME
);
```

#### Storage Failure Handling Flow
1. Document upload fails during storage
2. System catches the exception
3. Creates missing document checklist entry with:
   - Document type (from classification)
   - Reason (includes filename and error message)
   - High priority (3)
   - Suggested source (re-upload)
4. Returns error to user with notification about checklist entry

**File: `src/api/document_routes.py`**
```python
except Exception as e:
    # Create missing document checklist entry for storage failure
    missing_doc_repo = MissingDocumentRepository(session)
    missing_doc_id = await service.handle_storage_failure(
        property_id=property_id,
        filename=file.filename,
        document_type=document_type,
        error_message=str(e),
        missing_doc_repo=missing_doc_repo
    )
```

### 3. Progress Tracking Integration (Requirement 10.4)

**File: `src/services/progress_service.py`**

The existing `ProgressTracker` class provides:
- Document-level progress tracking (0-100%)
- Property-level aggregated progress
- Stage tracking (uploaded, queued_for_ocr, ocr, nlp, validation, completed)
- Status tracking (processing, completed, failed)
- Milestone logging (25%, 50%, 75%, 100%)

**Integration Points:**

1. **Pipeline Initiation Success:**
   ```python
   if progress_tracker:
       progress_tracker.update_progress(
           document_id=document_id,
           completed_steps=1,
           current_stage="queued_for_ocr",
           status="processing"
       )
   ```

2. **Pipeline Initiation Failure:**
   ```python
   if progress_tracker:
       progress_tracker.mark_failed(
           document_id=document_id,
           error=f"Pipeline initiation failed: {str(e)}"
       )
   ```

3. **Document Upload Endpoint:**
   - Initializes progress tracking with 5 total steps
   - Updates progress after successful upload (step 1)
   - Passes tracker to pipeline service
   - Progress automatically updated on pipeline initiation

### 4. New API Endpoints

**GET /properties/{property_id}/missing-documents**
- Retrieves missing documents checklist for a property
- Supports filtering by resolved status
- Returns prioritized list with all metadata

Response format:
```json
{
  "property_id": "prop-123",
  "total_missing": 2,
  "missing_documents": [
    {
      "missing_doc_id": "missing-456",
      "document_type": "deed",
      "reason": "Document upload failed during storage: deed.pdf. Error: S3 timeout",
      "priority": 3,
      "suggested_source": "Re-upload document or obtain from original source",
      "is_resolved": false,
      "created_at": "2025-11-13T10:30:00"
    }
  ]
}
```

**Existing Progress Endpoints Enhanced:**
- GET /properties/{property_id}/progress - Property-level progress
- GET /properties/{property_id}/documents/{document_id}/progress - Document-level progress

## Requirements Satisfied

### Requirement 1.5
✅ **Publish document ingestion message to A2A pipeline**
- Implemented in `pipeline_service.initiate_document_processing()`
- Creates MCP message with DOCUMENT_INGESTED type
- Publishes to message queue with proper routing

✅ **Implement error handling for storage failures with missing document checklist entry**
- Created `MissingDocumentModel` and repository
- Implemented `handle_storage_failure()` method
- Integrated into document upload flow
- Creates checklist entry with filename, error, and priority

### Requirement 2.1
✅ **Route messages between agents**
- Messages routed from document_ingestion_agent to ocr_agent
- Uses proper MCP message structure
- Includes correlation_id for tracking
- Supports message priority levels

### Requirement 10.4
✅ **Add progress tracking for document processing status**
- Progress initialized on document upload
- Updated on pipeline initiation
- Tracks completion percentage (0-100%)
- Provides property-level aggregation
- Logs milestone achievements (25%, 50%, 75%, 100%)

## Testing

### Test Files Created
1. **tests/test_pipeline_initiation.py** - Comprehensive unit tests
   - Pipeline initiation success
   - Progress tracking integration
   - Failure handling
   - Storage failure with missing documents

2. **tests/verify_task_4_3.py** - Verification script
   - Validates all requirements
   - Tests integration points
   - Demonstrates functionality

### Test Coverage
- ✅ Pipeline message publishing
- ✅ Message structure validation
- ✅ Progress tracking updates
- ✅ Error handling and recovery
- ✅ Missing document creation
- ✅ Property-level progress aggregation

## Database Migration

**Migration File:** `migrations/versions/20251113_add_missing_documents.py`

To apply the migration:
```bash
alembic upgrade head
```

The migration creates:
- `missing_documents` table
- Foreign key to `properties` table
- Index on `property_id` and `is_resolved` for efficient queries

## Integration with Existing Code

### Document Upload Flow (Enhanced)
1. Validate file ✓
2. Extract metadata ✓
3. Classify document ✓
4. **Initialize progress tracking** ✓ (NEW)
5. Upload to storage ✓
   - **On failure: Create missing document entry** ✓ (NEW)
6. Create document record ✓
7. **Initiate pipeline with progress tracking** ✓ (ENHANCED)
   - Publish message to queue
   - Update progress to "queued_for_ocr"
   - **On failure: Mark progress as failed** ✓ (NEW)
8. Return response ✓

### Message Flow
```
Document Upload
    ↓
[Document Ingestion Agent]
    ↓ (publishes DOCUMENT_INGESTED message)
Message Queue (RabbitMQ)
    ↓ (routes to ocr_agent)
[OCR Agent] (to be implemented in Task 5)
```

## Code Quality

### No Diagnostics Errors
All files pass linting and type checking:
- ✅ src/services/pipeline_service.py
- ✅ src/services/document_ingestion_service.py
- ✅ src/repositories/missing_document_repository.py
- ✅ src/api/document_routes.py
- ✅ src/infrastructure/db_models.py

### Logging
Comprehensive structured logging added:
- Pipeline initiation events
- Progress updates
- Error conditions
- Missing document creation

### Error Handling
Robust error handling implemented:
- Try-catch blocks for all external operations
- Graceful degradation (document stored even if pipeline fails)
- User-friendly error messages
- Detailed logging for debugging

## Next Steps

Task 4.3 is complete. The next task (Task 5) will implement the OCR Agent, which will:
1. Subscribe to DOCUMENT_INGESTED messages
2. Process documents using Tesseract OCR
3. Publish OCR_COMPLETED messages
4. Update progress tracking (step 2 of 5)

The pipeline infrastructure is now ready to support the OCR Agent implementation.

## Summary

Task 4.3 successfully implements:
1. ✅ Pipeline initiation with message publishing to A2A pipeline
2. ✅ Error handling for storage failures with missing document checklist entries
3. ✅ Progress tracking integration throughout the document processing flow

All requirements (1.5, 2.1, 10.4) have been satisfied with comprehensive error handling, logging, and testing.
