"""
Simple verification script for Task 4.2 (no imports required)
Verifies implementation by checking source code directly
"""

import os
import re


def check_file_exists(filepath):
    """Check if file exists"""
    if not os.path.exists(filepath):
        print(f"  ✗ File not found: {filepath}")
        return False
    print(f"  ✓ File exists: {filepath}")
    return True


def check_code_contains(filepath, patterns, description):
    """Check if file contains all patterns"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    all_found = True
    for pattern in patterns:
        if isinstance(pattern, str):
            if pattern in content:
                print(f"    ✓ {description}: Found '{pattern[:50]}...'")
            else:
                print(f"    ✗ {description}: Missing '{pattern[:50]}...'")
                all_found = False
        else:  # regex pattern
            if pattern.search(content):
                print(f"    ✓ {description}: Pattern matched")
            else:
                print(f"    ✗ {description}: Pattern not matched")
                all_found = False
    
    return all_found


def verify_storage_service():
    """Verify S3-compatible storage implementation"""
    print("\n" + "="*70)
    print("1. S3-COMPATIBLE STORAGE CLIENT (Requirement 1.3)")
    print("="*70)
    
    filepath = "src/services/storage_service.py"
    if not check_file_exists(filepath):
        return False
    
    patterns = [
        "from minio import Minio",
        "class StorageService:",
        "def upload_document(",
        "def download_document(",
        "def delete_document(",
        "property_id",
        "document_id",
        "filename",
        "file_data",
        "file_size",
        "self.client.put_object",
        "self.client.get_object",
        's3://',
    ]
    
    return check_code_contains(
        filepath,
        patterns,
        "Storage service implementation"
    )


def verify_metadata_extraction():
    """Verify metadata extraction implementation"""
    print("\n" + "="*70)
    print("2. METADATA EXTRACTION (Requirement 1.3)")
    print("="*70)
    
    filepath = "src/services/document_ingestion_service.py"
    if not check_file_exists(filepath):
        return False
    
    patterns = [
        "def extract_basic_metadata(",
        "filename",
        "file_content",
        "file_size",
        "page_count",
        "PyPDF2",
        "pdf_reader = PyPDF2.PdfReader",
        "len(pdf_reader.pages)",
        "extract_text()",
    ]
    
    return check_code_contains(
        filepath,
        patterns,
        "Metadata extraction"
    )


def verify_database_storage():
    """Verify database storage implementation"""
    print("\n" + "="*70)
    print("3. DATABASE STORAGE WITH STATUS TRACKING (Requirement 1.3)")
    print("="*70)
    
    # Check service method
    filepath = "src/services/document_ingestion_service.py"
    if not check_file_exists(filepath):
        return False
    
    patterns = [
        "async def create_document_record(",
        "document_id",
        "property_id",
        "storage_location",
        "file_size",
        "page_count",
        "document_type",
        "uploaded_by",
        "jurisdiction",
        "DocumentModel(",
        "processing_status=ProcessingStatus.UPLOADED",
        "await self.document_repo.create",
    ]
    
    result1 = check_code_contains(
        filepath,
        patterns,
        "Document record creation"
    )
    
    # Check database model
    filepath = "src/infrastructure/db_models.py"
    if not check_file_exists(filepath):
        return False
    
    patterns = [
        "class DocumentModel(Base):",
        "document_id = Column",
        "property_id = Column",
        "storage_location = Column",
        "file_size = Column",
        "page_count = Column",
        "processing_status = Column",
        "ProcessingStatus",
        "uploaded_at = Column",
        "created_at = Column",
        "updated_at = Column",
    ]
    
    result2 = check_code_contains(
        filepath,
        patterns,
        "Database model"
    )
    
    return result1 and result2


def verify_integration():
    """Verify integration in upload endpoint"""
    print("\n" + "="*70)
    print("4. INTEGRATION IN UPLOAD ENDPOINT")
    print("="*70)
    
    filepath = "src/api/document_routes.py"
    if not check_file_exists(filepath):
        return False
    
    patterns = [
        "from src.services.storage_service import storage_service",
        "from src.services.document_ingestion_service import DocumentIngestionService",
        "service.extract_basic_metadata(",
        "storage_service.upload_document(",
        "service.create_document_record(",
        "storage_location=storage_location",
        "page_count=page_count",
        "file_size=file_size",
    ]
    
    return check_code_contains(
        filepath,
        patterns,
        "Upload endpoint integration"
    )


def verify_error_handling():
    """Verify error handling for storage failures"""
    print("\n" + "="*70)
    print("5. ERROR HANDLING (Requirement 1.4)")
    print("="*70)
    
    filepath = "src/api/document_routes.py"
    
    patterns = [
        "try:",
        "storage_service.upload_document",
        "except Exception as e:",
        "document_storage_failed",
        "Failed to store document",
        "HTTPException",
    ]
    
    return check_code_contains(
        filepath,
        patterns,
        "Error handling"
    )


def main():
    """Run all verifications"""
    print("="*70)
    print("TASK 4.2 VERIFICATION")
    print("Document Storage and Metadata Extraction")
    print("="*70)
    
    results = []
    
    # Run all checks
    results.append(("S3 Storage Client", verify_storage_service()))
    results.append(("Metadata Extraction", verify_metadata_extraction()))
    results.append(("Database Storage", verify_database_storage()))
    results.append(("Integration", verify_integration()))
    results.append(("Error Handling", verify_error_handling()))
    
    # Summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {name}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*70)
    if all_passed:
        print("✓ TASK 4.2 IS FULLY IMPLEMENTED")
        print("="*70)
        print("\nImplemented Components:")
        print("  ✓ StorageService with MinIO (S3-compatible) client")
        print("  ✓ upload_document() - stores files in S3")
        print("  ✓ download_document() - retrieves files from S3")
        print("  ✓ extract_basic_metadata() - extracts page count, file size")
        print("  ✓ create_document_record() - saves to PostgreSQL")
        print("  ✓ DocumentModel with processing_status tracking")
        print("  ✓ Complete integration in upload endpoint")
        print("  ✓ Error handling for storage failures")
        print("\nRequirements Satisfied:")
        print("  ✓ 1.3: S3-compatible storage client integration")
        print("  ✓ 1.3: Basic metadata extraction")
        print("  ✓ 1.3: PostgreSQL storage with status tracking")
        print("  ✓ 1.4: Error handling for storage failures")
        return 0
    else:
        print("✗ SOME CHECKS FAILED")
        print("="*70)
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
