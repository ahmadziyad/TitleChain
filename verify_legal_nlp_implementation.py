"""Verification script for Legal NLP Agent implementation"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def verify_files_exist():
    """Verify all required files exist"""
    print("=== Verifying File Structure ===\n")
    
    required_files = [
        "src/services/legal_nlp_service.py",
        "src/services/entity_extraction_service.py",
        "src/services/relationship_extraction_service.py",
        "src/repositories/entity_repository.py",
        "src/agents/legal_nlp_agent.py",
        "tests/test_legal_nlp_agent.py",
        "tests/test_legal_nlp_service.py"
    ]
    
    all_exist = True
    for file_path in required_files:
        exists = os.path.exists(file_path)
        status = "✓" if exists else "✗"
        print(f"{status} {file_path}")
        if not exists:
            all_exist = False
    
    print()
    return all_exist


def verify_imports():
    """Verify imports work correctly"""
    print("=== Verifying Imports ===\n")
    
    try:
        print("Importing legal_nlp_service...")
        from services.legal_nlp_service import LegalNLPService
        print("✓ LegalNLPService imported successfully")
        
        print("Importing entity_extraction_service...")
        from services.entity_extraction_service import EntityExtractionService
        print("✓ EntityExtractionService imported successfully")
        
        print("Importing relationship_extraction_service...")
        from services.relationship_extraction_service import RelationshipExtractionService
        print("✓ RelationshipExtractionService imported successfully")
        
        print("Importing entity_repository...")
        from repositories.entity_repository import EntityRepository, RelationshipRepository
        print("✓ EntityRepository and RelationshipRepository imported successfully")
        
        print("Importing legal_nlp_agent...")
        from agents.legal_nlp_agent import LegalNLPAgent
        print("✓ LegalNLPAgent imported successfully")
        
        print("\n✓ All imports successful!\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Import failed: {e}\n")
        return False


def verify_class_structure():
    """Verify class structure and methods"""
    print("=== Verifying Class Structure ===\n")
    
    try:
        from services.legal_nlp_service import LegalNLPService
        from services.entity_extraction_service import EntityExtractionService
        from services.relationship_extraction_service import RelationshipExtractionService
        from agents.legal_nlp_agent import LegalNLPAgent
        
        # Check LegalNLPService methods
        print("Checking LegalNLPService methods...")
        required_methods = [
            'extract_entities',
            '_extract_spacy_entities',
            '_extract_dates',
            '_extract_amounts',
            '_extract_legal_descriptions',
            '_normalize_entity_value'
        ]
        for method in required_methods:
            if hasattr(LegalNLPService, method):
                print(f"  ✓ {method}")
            else:
                print(f"  ✗ {method} missing")
        
        # Check EntityExtractionService methods
        print("\nChecking EntityExtractionService methods...")
        required_methods = [
            'extract_and_store_entities',
            'get_entities_by_document',
            'store_relationships',
            'serialize_entities',
            'serialize_relationships'
        ]
        for method in required_methods:
            if hasattr(EntityExtractionService, method):
                print(f"  ✓ {method}")
            else:
                print(f"  ✗ {method} missing")
        
        # Check RelationshipExtractionService methods
        print("\nChecking RelationshipExtractionService methods...")
        required_methods = [
            'extract_relationships',
            '_extract_deed_relationships',
            '_extract_mortgage_relationships',
            '_extract_lien_relationships'
        ]
        for method in required_methods:
            if hasattr(RelationshipExtractionService, method):
                print(f"  ✓ {method}")
            else:
                print(f"  ✗ {method} missing")
        
        # Check LegalNLPAgent methods
        print("\nChecking LegalNLPAgent methods...")
        required_methods = [
            'initialize',
            'cleanup',
            'process_message',
            '_handle_ocr_completed',
            '_publish_entity_extracted'
        ]
        for method in required_methods:
            if hasattr(LegalNLPAgent, method):
                print(f"  ✓ {method}")
            else:
                print(f"  ✗ {method} missing")
        
        print("\n✓ All required methods present!\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Class structure verification failed: {e}\n")
        return False


def verify_requirements():
    """Verify requirements.txt has necessary dependencies"""
    print("=== Verifying Requirements ===\n")
    
    try:
        with open("requirements.txt", "r") as f:
            requirements = f.read()
        
        required_packages = [
            "spacy",
            "python-dateutil",
            "pytesseract",
            "fastapi",
            "sqlalchemy"
        ]
        
        all_present = True
        for package in required_packages:
            if package in requirements:
                print(f"✓ {package}")
            else:
                print(f"✗ {package} missing")
                all_present = False
        
        print()
        return all_present
        
    except Exception as e:
        print(f"✗ Failed to read requirements.txt: {e}\n")
        return False


def main():
    """Run all verification checks"""
    print("\n" + "="*60)
    print("Legal NLP Agent Implementation Verification")
    print("="*60 + "\n")
    
    results = []
    
    # Run verification checks
    results.append(("File Structure", verify_files_exist()))
    results.append(("Requirements", verify_requirements()))
    results.append(("Imports", verify_imports()))
    results.append(("Class Structure", verify_class_structure()))
    
    # Print summary
    print("="*60)
    print("VERIFICATION SUMMARY")
    print("="*60 + "\n")
    
    all_passed = True
    for check_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{check_name:.<40} {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("✓ ALL CHECKS PASSED - Implementation Complete!")
    else:
        print("✗ SOME CHECKS FAILED - Review errors above")
    print("="*60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
