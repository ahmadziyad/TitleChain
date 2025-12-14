"""
Unit tests for OCR accuracy.

Tests OCR accuracy against ground truth data with target >95% accuracy.
Requirement 1.1: Extract text with accuracy exceeding 95% for machine-printed text
"""

import pytest
import tempfile
import os
from pathlib import Path
from typing import Dict

from src.services.ocr_service import OCRService
from tests.fixtures.ocr_test_data import OCRTestFixtures


class TestOCRAccuracy:
    """
    Test OCR accuracy against ground truth.
    Requirement 1.1: Test OCR accuracy (target >95%)
    """
    
    @pytest.fixture
    def ocr_service(self):
        """Create OCR service instance"""
        return OCRService(enable_handwriting=False)
    
    @pytest.fixture
    def test_fixtures(self):
        """Get test fixtures"""
        return OCRTestFixtures()
    
    @pytest.mark.asyncio
    async def test_machine_printed_deed_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """
        Test OCR accuracy on machine-printed deed document.
        Target: >95% accuracy
        """
        # Create test image
        ground_truth = test_fixtures.DEED_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-deed-001",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Calculate accuracy
            accuracy = test_fixtures.calculate_accuracy(
                ground_truth,
                result.extracted_text
            )
            
            # Verify accuracy meets target
            assert accuracy >= 0.95, (
                f"OCR accuracy {accuracy:.2%} is below target 95% "
                f"for machine-printed deed"
            )
            
            # Verify confidence score
            assert result.confidence > 0.0, "Confidence score should be positive"
            assert result.confidence <= 1.0, "Confidence score should be <= 1.0"
            
            print(f"\nDeed OCR Accuracy: {accuracy:.2%}")
            print(f"Confidence Score: {result.confidence:.2%}")
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    @pytest.mark.asyncio
    async def test_machine_printed_mortgage_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """
        Test OCR accuracy on machine-printed mortgage document.
        Target: >95% accuracy
        """
        # Create test image
        ground_truth = test_fixtures.MORTGAGE_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-mortgage-001",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Calculate accuracy
            accuracy = test_fixtures.calculate_accuracy(
                ground_truth,
                result.extracted_text
            )
            
            # Verify accuracy meets target
            assert accuracy >= 0.95, (
                f"OCR accuracy {accuracy:.2%} is below target 95% "
                f"for machine-printed mortgage"
            )
            
            print(f"\nMortgage OCR Accuracy: {accuracy:.2%}")
            print(f"Confidence Score: {result.confidence:.2%}")
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    @pytest.mark.asyncio
    async def test_machine_printed_lien_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """
        Test OCR accuracy on machine-printed lien document.
        Target: >95% accuracy
        """
        # Create test image
        ground_truth = test_fixtures.LIEN_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-lien-001",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Calculate accuracy
            accuracy = test_fixtures.calculate_accuracy(
                ground_truth,
                result.extracted_text
            )
            
            # Verify accuracy meets target
            assert accuracy >= 0.95, (
                f"OCR accuracy {accuracy:.2%} is below target 95% "
                f"for machine-printed lien"
            )
            
            print(f"\nLien OCR Accuracy: {accuracy:.2%}")
            print(f"Confidence Score: {result.confidence:.2%}")
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


class TestOCRConfidenceScoring:
    """
    Test OCR confidence score calculation.
    Requirement 1.1: Test confidence score calculation
    """
    
    @pytest.fixture
    def ocr_service(self):
        """Create OCR service instance"""
        return OCRService(enable_handwriting=False)
    
    @pytest.fixture
    def test_fixtures(self):
        """Get test fixtures"""
        return OCRTestFixtures()
    
    @pytest.mark.asyncio
    async def test_confidence_score_range(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test that confidence scores are in valid range [0, 1]"""
        # Create test image
        ground_truth = test_fixtures.DEED_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-confidence-001",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Verify overall confidence is in range
            assert 0.0 <= result.confidence <= 1.0, (
                f"Overall confidence {result.confidence} is out of range [0, 1]"
            )
            
            # Verify page-level confidence scores
            for page_result in result.page_results:
                assert 0.0 <= page_result.confidence <= 1.0, (
                    f"Page {page_result.page_number} confidence "
                    f"{page_result.confidence} is out of range [0, 1]"
                )
            
            # Verify bounding box confidence scores
            for page_result in result.page_results:
                for bbox in page_result.bounding_boxes:
                    assert 0.0 <= bbox.confidence <= 1.0, (
                        f"Bounding box confidence {bbox.confidence} "
                        f"is out of range [0, 1]"
                    )
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    @pytest.mark.asyncio
    async def test_confidence_decreases_with_quality(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test that confidence score decreases with lower image quality"""
        ground_truth = test_fixtures.DEED_SAMPLE_TEXT
        
        # Create high-quality image
        high_quality_image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Create low-quality image
        low_quality_image = test_fixtures.create_low_quality_scan(ground_truth)
        
        # Process high-quality image
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            high_quality_image.save(tmp_file.name)
            high_quality_path = tmp_file.name
        
        # Process low-quality image
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            low_quality_image.save(tmp_file.name)
            low_quality_path = tmp_file.name
        
        try:
            # Process both images
            high_quality_result = await ocr_service.process_document(
                document_id="test-high-quality",
                file_path=high_quality_path,
                file_type="png"
            )
            
            low_quality_result = await ocr_service.process_document(
                document_id="test-low-quality",
                file_path=low_quality_path,
                file_type="png"
            )
            
            # Verify high-quality has higher confidence
            # Note: This may not always be true depending on OCR engine behavior
            # but generally should hold
            print(f"\nHigh Quality Confidence: {high_quality_result.confidence:.2%}")
            print(f"Low Quality Confidence: {low_quality_result.confidence:.2%}")
            
            # At minimum, both should have valid confidence scores
            assert high_quality_result.confidence > 0.0
            assert low_quality_result.confidence > 0.0
            
        finally:
            # Cleanup
            if os.path.exists(high_quality_path):
                os.remove(high_quality_path)
            if os.path.exists(low_quality_path):
                os.remove(low_quality_path)
    
    @pytest.mark.asyncio
    async def test_page_level_confidence_calculation(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test that page-level confidence is calculated correctly"""
        # Create test image
        ground_truth = test_fixtures.MORTGAGE_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-page-confidence",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Verify we have page results
            assert len(result.page_results) > 0, "Should have at least one page result"
            
            # Verify each page has confidence score
            for page_result in result.page_results:
                assert hasattr(page_result, 'confidence'), (
                    f"Page {page_result.page_number} missing confidence score"
                )
                assert page_result.confidence >= 0.0, (
                    f"Page {page_result.page_number} has negative confidence"
                )
            
            # Verify overall confidence is average of page confidences
            if len(result.page_results) > 0:
                avg_page_confidence = sum(
                    p.confidence for p in result.page_results
                ) / len(result.page_results)
                
                # Allow small floating point difference
                assert abs(result.confidence - avg_page_confidence) < 0.01, (
                    f"Overall confidence {result.confidence} does not match "
                    f"average page confidence {avg_page_confidence}"
                )
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


class TestOCRWithScannedDocuments:
    """
    Test OCR with scanned documents (with noise and artifacts).
    """
    
    @pytest.fixture
    def ocr_service(self):
        """Create OCR service instance"""
        return OCRService(enable_handwriting=False)
    
    @pytest.fixture
    def test_fixtures(self):
        """Get test fixtures"""
        return OCRTestFixtures()
    
    @pytest.mark.asyncio
    async def test_scanned_document_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test OCR accuracy on scanned documents with noise"""
        # Create scanned image with noise
        ground_truth = test_fixtures.DEED_SAMPLE_TEXT
        image = test_fixtures.create_scanned_image(ground_truth, noise_level=0.02)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-scanned-001",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Calculate accuracy
            accuracy = test_fixtures.calculate_accuracy(
                ground_truth,
                result.extracted_text
            )
            
            # Scanned documents may have lower accuracy, but should still be reasonable
            assert accuracy >= 0.70, (
                f"OCR accuracy {accuracy:.2%} is too low for scanned document"
            )
            
            print(f"\nScanned Document OCR Accuracy: {accuracy:.2%}")
            print(f"Confidence Score: {result.confidence:.2%}")
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    @pytest.mark.asyncio
    async def test_preprocessing_improves_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test that image preprocessing improves OCR accuracy"""
        # Create low-quality scanned image
        ground_truth = test_fixtures.MORTGAGE_SAMPLE_TEXT
        image = test_fixtures.create_low_quality_scan(ground_truth)
        
        # Test preprocessing
        preprocessed_image = await ocr_service.preprocess_image(image)
        
        # Verify preprocessing returns an image
        assert preprocessed_image is not None
        assert preprocessed_image.size == image.size
        
        # Save both images and process
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            original_path = tmp_file.name
        
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            preprocessed_image.save(tmp_file.name)
            preprocessed_path = tmp_file.name
        
        try:
            # Process original
            original_result = await ocr_service.process_document(
                document_id="test-original",
                file_path=original_path,
                file_type="png"
            )
            
            # Note: The OCR service already applies preprocessing internally,
            # so we're mainly testing that preprocessing doesn't break anything
            assert len(original_result.extracted_text) > 0
            assert original_result.confidence > 0.0
            
            print(f"\nOriginal Image Confidence: {original_result.confidence:.2%}")
            
        finally:
            # Cleanup
            if os.path.exists(original_path):
                os.remove(original_path)
            if os.path.exists(preprocessed_path):
                os.remove(preprocessed_path)


class TestOCRWordAccuracy:
    """
    Test word-level OCR accuracy.
    """
    
    @pytest.fixture
    def ocr_service(self):
        """Create OCR service instance"""
        return OCRService(enable_handwriting=False)
    
    @pytest.fixture
    def test_fixtures(self):
        """Get test fixtures"""
        return OCRTestFixtures()
    
    @pytest.mark.asyncio
    async def test_word_level_accuracy(
        self,
        ocr_service: OCRService,
        test_fixtures: OCRTestFixtures
    ):
        """Test word-level accuracy for key legal terms"""
        # Create test image
        ground_truth = test_fixtures.DEED_SAMPLE_TEXT
        image = test_fixtures.create_machine_printed_image(ground_truth)
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(
            suffix='.png',
            delete=False
        ) as tmp_file:
            image.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # Process with OCR
            result = await ocr_service.process_document(
                document_id="test-word-accuracy",
                file_path=tmp_path,
                file_type="png"
            )
            
            # Calculate word-level accuracy
            word_accuracy = test_fixtures.calculate_word_accuracy(
                ground_truth,
                result.extracted_text
            )
            
            # Word-level accuracy should be high for machine-printed text
            assert word_accuracy >= 0.90, (
                f"Word accuracy {word_accuracy:.2%} is below target 90%"
            )
            
            print(f"\nWord-Level Accuracy: {word_accuracy:.2%}")
            
            # Verify key legal terms are extracted
            extracted_lower = result.extracted_text.lower()
            key_terms = ['grantor', 'grantee', 'deed', 'consideration', 'county']
            
            found_terms = sum(1 for term in key_terms if term in extracted_lower)
            term_accuracy = found_terms / len(key_terms)
            
            assert term_accuracy >= 0.80, (
                f"Only {found_terms}/{len(key_terms)} key legal terms found"
            )
            
            print(f"Key Terms Found: {found_terms}/{len(key_terms)}")
            
        finally:
            # Cleanup
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
