"""Simple test runner for OCR accuracy tests without full app dependencies"""

import sys
import asyncio
from tests.test_ocr_accuracy import (
    TestOCRAccuracy,
    TestOCRConfidenceScoring,
    TestOCRWithScannedDocuments,
    TestOCRWordAccuracy
)


async def run_tests():
    """Run all OCR accuracy tests"""
    print("=" * 80)
    print("Running OCR Accuracy Tests")
    print("=" * 80)
    
    # Test OCR Accuracy
    print("\n### TestOCRAccuracy ###")
    test_accuracy = TestOCRAccuracy()
    ocr_service = test_accuracy.ocr_service()
    test_fixtures = test_accuracy.test_fixtures()
    
    try:
        print("\n1. Testing machine-printed deed accuracy...")
        await test_accuracy.test_machine_printed_deed_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Machine-printed deed accuracy test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    try:
        print("\n2. Testing machine-printed mortgage accuracy...")
        await test_accuracy.test_machine_printed_mortgage_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Machine-printed mortgage accuracy test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    try:
        print("\n3. Testing machine-printed lien accuracy...")
        await test_accuracy.test_machine_printed_lien_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Machine-printed lien accuracy test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    # Test Confidence Scoring
    print("\n\n### TestOCRConfidenceScoring ###")
    test_confidence = TestOCRConfidenceScoring()
    ocr_service = test_confidence.ocr_service()
    test_fixtures = test_confidence.test_fixtures()
    
    try:
        print("\n4. Testing confidence score range...")
        await test_confidence.test_confidence_score_range(ocr_service, test_fixtures)
        print("✓ PASSED: Confidence score range test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    try:
        print("\n5. Testing confidence decreases with quality...")
        await test_confidence.test_confidence_decreases_with_quality(ocr_service, test_fixtures)
        print("✓ PASSED: Confidence quality correlation test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    try:
        print("\n6. Testing page-level confidence calculation...")
        await test_confidence.test_page_level_confidence_calculation(ocr_service, test_fixtures)
        print("✓ PASSED: Page-level confidence calculation test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    # Test Scanned Documents
    print("\n\n### TestOCRWithScannedDocuments ###")
    test_scanned = TestOCRWithScannedDocuments()
    ocr_service = test_scanned.ocr_service()
    test_fixtures = test_scanned.test_fixtures()
    
    try:
        print("\n7. Testing scanned document accuracy...")
        await test_scanned.test_scanned_document_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Scanned document accuracy test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    try:
        print("\n8. Testing preprocessing improves accuracy...")
        await test_scanned.test_preprocessing_improves_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Preprocessing improvement test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    # Test Word Accuracy
    print("\n\n### TestOCRWordAccuracy ###")
    test_word = TestOCRWordAccuracy()
    ocr_service = test_word.ocr_service()
    test_fixtures = test_word.test_fixtures()
    
    try:
        print("\n9. Testing word-level accuracy...")
        await test_word.test_word_level_accuracy(ocr_service, test_fixtures)
        print("✓ PASSED: Word-level accuracy test")
    except AssertionError as e:
        print(f"✗ FAILED: {e}")
    except Exception as e:
        print(f"✗ ERROR: {e}")
    
    print("\n" + "=" * 80)
    print("OCR Accuracy Tests Complete")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_tests())
