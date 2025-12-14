"""Tests for document storage and metadata extraction (Task 4.2)"""

import pytest
import io
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.services.storage_service import StorageService
from src.services.document_ingestion_service import DocumentIngestionService
from src.models import DocumentType, ProcessingStatus


class TestStorageService:
    """Test S3-compatible storage service (Requirement 1.3)"""
    
    @patch('src.services.storage_service.Minio')
    def test_upload_document_success(self, mock_minio_class):
        """Test successful document upload to S3-compatible storage"""
        # Setup mock
        mock_client = MagicMock()
        mock_minio_class.return_value = mock_client
        mock_client.bucket_exists.return_value = True
        
        # Create service
        service = StorageService()
        
        # Test data
        property_id = "prop-123"
        document_id = "doc-456"
        filename = "test_deed.pdf"
        file_data = io.BytesIO(b"test content")
        file_size = 12
        
        # Upload document
        storage_location = service.upload_document(
            property_id=property_id,
            document_id=document_id,
            filename=filename,
            file_data=file_data,
            file_size=file_size,
            content_type="application/pdf"
        )
        
        # Verify upload was called
        mock_client.put_object.assert_called_once()
        call_args = mock_client.put_object.call_args
        
        assert call_args.kwargs['bucket_name'] == 'documents'
        assert call_args.kwargs['object_name'] == f"{property_id}/{document_id}/{filename}"
        assert call_args.kwargs['length'] == file_size
        assert call_args.kwargs['content_type'] == "application/pdf"
        
        # Verify storage location format
        assert storage_location == f"s3://documents/{property_id}/{document_id}/{filename}"
    
    @patch('src.services.storage_service.Minio')
    def test_download_document_success(self, mock_minio_class):
        """Test successful document download from storage"""
        # Setup mock
        mock_client = MagicMock()
        mock_minio_class.return_value = mock_client
        mock_client.bucket_exists.return_value = True
        
        # Mock response
        mock_response = MagicMock()
        mock_response.read.return_value = b"document content"
        mock_client.get_object.return_value = mock_response
        
        # Create service
        service = StorageService()
        
        # Download document
        storage_location = "s3://documents/prop-123/doc-456/test.pdf"
        content = service.download_document(storage_location)
        
        # Verify
        assert content == b"document content"
        mock_client.get_object.assert_called_once_with("documents", "prop-123/doc-456/test.pdf")
    
    @patch('src.services.storage_service.Minio')
    def test_storage_location_format(self, mock_minio_class):
        """Test that storage location follows correct format"""
        mock_client = MagicMock()
        mock_minio_class.return_value = mock_client
        mock_client.bucket_exists.return_value = True
        
        service = StorageService()
        
        storage_location = service.upload_document(
            property_id="property-abc",
            document_id="document-xyz",
            filename="warranty_deed.pdf",
            file_data=io.BytesIO(b"test"),
            file_size=4
        )
        
        # Verify format: s3://bucket/property_id/document_id/filename
        assert storage_location.startswith("s3://")
        assert "property-abc" in storage_location
        assert "document-xyz" in storage_location
        assert "warranty_deed.pdf" in storage_location


class TestMetadataExtraction:
    """Test metadata extraction (Requirement 1.3)"""
    
    def test_extract_metadata_from_pdf(self):
        """Test extracting page count and text from PDF"""
        service = DocumentIngestionService(None)
        
        # Create a simple PDF in memory
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        
        pdf_buffer = io.BytesIO()
        c = canvas.Canvas(pdf_buffer, pagesize=letter)
        c.drawString(100, 750, "This is a test warranty deed document")
        c.drawString(100, 730, "Grantor: John Smith")
        c.drawString(100, 710, "Grantee: Jane Doe")
        c.showPage()
        c.drawString(100, 750, "Page 2 content")
        c.showPage()
        c.save()
        
        pdf_buffer.seek(0)
        
        # Extract metadata
        page_count, text_sample = service.extract_basic_metadata(
            filename="test_deed.pdf",
            file_content=pdf_buffer,
            file_size=len(pdf_buffer.getvalue())
        )
        
        # Verify
        assert page_count == 2
        assert isinstance(text_sample, str)
        assert len(text_sample) > 0
    
    def test_extract_metadata_from_image(self):
        """Test metadata extraction from image files (default page count)"""
        service = DocumentIngestionService(None)
        
        # Image files default to 1 page
        image_buffer = io.BytesIO(b"fake image data")
        
        page_count, text_sample = service.extract_basic_metadata(
            filename="scan.jpg",
            file_content=image_buffer,
            file_size=15
        )
        
        # Verify
        assert page_count == 1
        assert text_sample == ""
    
    def test_extract_metadata_handles_corrupted_pdf(self):
        """Test that corrupted PDF doesn't crash extraction"""
        service = DocumentIngestionService(None)
        
        # Corrupted PDF data
        corrupted_buffer = io.BytesIO(b"not a real pdf")
        
        # Should not raise exception, should return defaults
        page_count, text_sample = service.extract_basic_metadata(
            filename="corrupted.pdf",
            file_content=corrupted_buffer,
            file_size=14
        )
        
        # Verify defaults are returned
        assert page_count == 1
        assert text_sample == ""


class TestDocumentRecordCreation:
    """Test document record creation in PostgreSQL (Requirement 1.3)"""
    
    @pytest.mark.asyncio
    async def test_create_document_record(self):
        """Test creating document record with all metadata"""
        # Mock repository
        mock_repo = Mock()
        mock_document = Mock()
        mock_document.document_id = "doc-123"
        mock_document.property_id = "prop-456"
        mock_document.document_type = DocumentType.DEED
        mock_document.processing_status = ProcessingStatus.UPLOADED
        mock_repo.create = Mock(return_value=mock_document)
        
        service = DocumentIngestionService(mock_repo)
        
        # Create document record
        document = await service.create_document_record(
            document_id="doc-123",
            property_id="prop-456",
            filename="warranty_deed.pdf",
            storage_location="s3://documents/prop-456/doc-123/warranty_deed.pdf",
            file_size=1024000,
            page_count=3,
            document_type=DocumentType.DEED,
            uploaded_by="user@example.com",
            jurisdiction="CA"
        )
        
        # Verify repository was called
        mock_repo.create.assert_called_once()
        call_args = mock_repo.create.call_args[0][0]
        
        # Verify document model fields
        assert call_args.document_id == "doc-123"
        assert call_args.property_id == "prop-456"
        assert call_args.document_type == DocumentType.DEED
        assert call_args.original_filename == "warranty_deed.pdf"
        assert call_args.storage_location == "s3://documents/prop-456/doc-123/warranty_deed.pdf"
        assert call_args.file_size == 1024000
        assert call_args.page_count == 3
        assert call_args.uploaded_by == "user@example.com"
        assert call_args.processing_status == ProcessingStatus.UPLOADED
        
        # Verify timestamps are set
        assert call_args.uploaded_at is not None
        assert call_args.created_at is not None
        assert call_args.updated_at is not None
    
    @pytest.mark.asyncio
    async def test_document_status_tracking(self):
        """Test that document record includes status tracking"""
        mock_repo = Mock()
        mock_document = Mock()
        mock_document.processing_status = ProcessingStatus.UPLOADED
        mock_repo.create = Mock(return_value=mock_document)
        
        service = DocumentIngestionService(mock_repo)
        
        document = await service.create_document_record(
            document_id="doc-789",
            property_id="prop-101",
            filename="test.pdf",
            storage_location="s3://documents/prop-101/doc-789/test.pdf",
            file_size=500,
            page_count=1,
            document_type=DocumentType.MORTGAGE,
            uploaded_by="admin@example.com",
            jurisdiction="TX"
        )
        
        # Verify status is set to UPLOADED initially
        call_args = mock_repo.create.call_args[0][0]
        assert call_args.processing_status == ProcessingStatus.UPLOADED


class TestIntegratedStorageAndMetadata:
    """Test integrated storage and metadata flow"""
    
    @pytest.mark.asyncio
    @patch('src.services.storage_service.Minio')
    async def test_complete_upload_flow(self, mock_minio_class):
        """Test complete flow: upload to storage + extract metadata + create record"""
        # Setup storage mock
        mock_client = MagicMock()
        mock_minio_class.return_value = mock_client
        mock_client.bucket_exists.return_value = True
        
        # Setup repository mock
        mock_repo = Mock()
        mock_document = Mock()
        mock_document.document_id = "doc-complete"
        mock_repo.create = Mock(return_value=mock_document)
        
        # Create services
        storage_service = StorageService()
        ingestion_service = DocumentIngestionService(mock_repo)
        
        # Create test PDF
        from reportlab.pdfgen import canvas
        pdf_buffer = io.BytesIO()
        c = canvas.Canvas(pdf_buffer)
        c.drawString(100, 750, "Test document")
        c.showPage()
        c.save()
        pdf_buffer.seek(0)
        
        file_size = len(pdf_buffer.getvalue())
        
        # Step 1: Extract metadata
        page_count, text_sample = ingestion_service.extract_basic_metadata(
            filename="test.pdf",
            file_content=pdf_buffer,
            file_size=file_size
        )
        
        assert page_count >= 1
        
        # Step 2: Upload to storage
        pdf_buffer.seek(0)
        storage_location = storage_service.upload_document(
            property_id="prop-test",
            document_id="doc-complete",
            filename="test.pdf",
            file_data=pdf_buffer,
            file_size=file_size
        )
        
        assert storage_location.startswith("s3://")
        
        # Step 3: Create database record
        document = await ingestion_service.create_document_record(
            document_id="doc-complete",
            property_id="prop-test",
            filename="test.pdf",
            storage_location=storage_location,
            file_size=file_size,
            page_count=page_count,
            document_type=DocumentType.DEED,
            uploaded_by="test@example.com",
            jurisdiction="NY"
        )
        
        # Verify complete flow
        mock_repo.create.assert_called_once()
        call_args = mock_repo.create.call_args[0][0]
        assert call_args.storage_location == storage_location
        assert call_args.page_count == page_count
        assert call_args.file_size == file_size
