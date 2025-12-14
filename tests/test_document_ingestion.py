"""Tests for document ingestion functionality"""

import pytest
from src.services.document_classifier import DocumentClassifier
from src.models import DocumentType


class TestDocumentClassifier:
    """Test document classification"""
    
    def test_classify_deed_by_filename(self):
        """Test deed classification from filename"""
        classifier = DocumentClassifier()
        doc_type, confidence = classifier.classify_by_filename("warranty_deed_2023.pdf")
        
        assert doc_type == DocumentType.DEED
        assert confidence > 0.5
    
    def test_classify_mortgage_by_filename(self):
        """Test mortgage classification from filename"""
        classifier = DocumentClassifier()
        doc_type, confidence = classifier.classify_by_filename("mortgage_agreement.pdf")
        
        assert doc_type == DocumentType.MORTGAGE
        assert confidence > 0.5
    
    def test_classify_deed_by_content(self):
        """Test deed classification from content"""
        classifier = DocumentClassifier()
        content = """
        WARRANTY DEED
        
        This deed made this 15th day of January, 2023, between John Smith, grantor,
        and Jane Doe, grantee. The grantor does hereby grant, bargain, sell and convey
        unto the grantee the following described real estate...
        
        For and in consideration of Ten Dollars ($10.00) and other good and valuable consideration.
        """
        
        doc_type, confidence = classifier.classify_by_content(content)
        
        assert doc_type == DocumentType.DEED
        assert confidence > 0.5
    
    def test_classify_mortgage_by_content(self):
        """Test mortgage classification from content"""
        classifier = DocumentClassifier()
        content = """
        MORTGAGE AGREEMENT
        
        This mortgage made between Jane Doe, mortgagor, and First National Bank, mortgagee.
        The mortgagor hereby mortgages to the mortgagee the following property as security
        for the loan in the principal amount of $250,000 with interest at 4.5% per annum.
        """
        
        doc_type, confidence = classifier.classify_by_content(content)
        
        assert doc_type == DocumentType.MORTGAGE
        assert confidence > 0.5
    
    def test_classify_combined(self):
        """Test combined filename and content classification"""
        classifier = DocumentClassifier()
        content = """
        WARRANTY DEED
        The grantor does hereby grant unto the grantee...
        """
        
        doc_type, confidence = classifier.classify("warranty_deed.pdf", content)
        
        assert doc_type == DocumentType.DEED
        # Combined classification should have higher confidence
        assert confidence > 0.7
    
    def test_classify_unknown(self):
        """Test unknown document classification"""
        classifier = DocumentClassifier()
        doc_type, confidence = classifier.classify_by_filename("random_file.pdf")
        
        assert doc_type == DocumentType.UNKNOWN
        assert confidence == 0.0
    
    def test_classify_lien(self):
        """Test lien classification"""
        classifier = DocumentClassifier()
        content = """
        NOTICE OF LIEN
        
        The creditor hereby files this mechanic's lien against the property
        for unpaid construction work in the amount of $50,000.
        """
        
        doc_type, confidence = classifier.classify_by_content(content)
        
        assert doc_type == DocumentType.LIEN
        assert confidence > 0.5
    
    def test_classify_release(self):
        """Test release classification"""
        classifier = DocumentClassifier()
        content = """
        RELEASE OF MORTGAGE
        
        The mortgagee hereby releases and discharges the mortgage dated January 15, 2020,
        as the debt has been fully paid and satisfied.
        """
        
        doc_type, confidence = classifier.classify_by_content(content)
        
        assert doc_type == DocumentType.RELEASE
        assert confidence > 0.5


class TestDocumentValidation:
    """Test document validation"""
    
    def test_validate_valid_pdf(self):
        """Test validation of valid PDF file"""
        from src.services.document_ingestion_service import DocumentIngestionService
        
        service = DocumentIngestionService(None)
        is_valid, error = service.validate_file("document.pdf", 1024 * 1024)  # 1MB
        
        assert is_valid is True
        assert error == ""
    
    def test_validate_invalid_extension(self):
        """Test validation of invalid file extension"""
        from src.services.document_ingestion_service import DocumentIngestionService
        
        service = DocumentIngestionService(None)
        is_valid, error = service.validate_file("document.doc", 1024)
        
        assert is_valid is False
        assert "not supported" in error
    
    def test_validate_file_too_large(self):
        """Test validation of oversized file"""
        from src.services.document_ingestion_service import DocumentIngestionService
        
        service = DocumentIngestionService(None)
        is_valid, error = service.validate_file("document.pdf", 200 * 1024 * 1024)  # 200MB
        
        assert is_valid is False
        assert "exceeds maximum" in error
    
    def test_validate_empty_file(self):
        """Test validation of empty file"""
        from src.services.document_ingestion_service import DocumentIngestionService
        
        service = DocumentIngestionService(None)
        is_valid, error = service.validate_file("document.pdf", 0)
        
        assert is_valid is False
        assert "empty" in error
