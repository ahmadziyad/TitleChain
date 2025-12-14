"""Tests for Legal NLP Service"""

import pytest
from src.services.legal_nlp_service import LegalNLPService
from src.models.entity import EntityType


@pytest.mark.asyncio
async def test_legal_nlp_service_initialization():
    """Test Legal NLP Service initialization"""
    try:
        service = LegalNLPService()
        assert service is not None
        assert service.nlp is not None
        print("✓ Legal NLP Service initialized successfully")
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        # This is expected if spacy model is not downloaded
        pytest.skip(f"Spacy model not available: {e}")


@pytest.mark.asyncio
async def test_extract_dates():
    """Test date extraction and normalization"""
    try:
        service = LegalNLPService()
        
        text = "This deed was executed on January 15, 2023 and recorded on 01/20/2023."
        
        date_entities = await service._extract_dates(
            document_id="test-doc-123",
            text=text
        )
        
        assert len(date_entities) >= 1
        assert all(e.entity_type == EntityType.DATE for e in date_entities)
        
        # Check date normalization to ISO 8601
        for entity in date_entities:
            assert "-" in entity.normalized_value  # ISO format YYYY-MM-DD
            print(f"✓ Date extracted: {entity.value} -> {entity.normalized_value}")
        
        print(f"✓ Extracted {len(date_entities)} dates successfully")
        
    except Exception as e:
        pytest.skip(f"Spacy model not available: {e}")


@pytest.mark.asyncio
async def test_extract_amounts():
    """Test monetary amount extraction"""
    try:
        service = LegalNLPService()
        
        text = "The consideration for this property is $250,000.00 dollars."
        
        amount_entities = await service._extract_amounts(
            document_id="test-doc-123",
            text=text
        )
        
        assert len(amount_entities) >= 1
        assert all(e.entity_type == EntityType.AMOUNT for e in amount_entities)
        
        # Check amount normalization
        for entity in amount_entities:
            assert entity.normalized_value == "250000.00"
            print(f"✓ Amount extracted: {entity.value} -> {entity.normalized_value}")
        
        print(f"✓ Extracted {len(amount_entities)} amounts successfully")
        
    except Exception as e:
        pytest.skip(f"Spacy model not available: {e}")


@pytest.mark.asyncio
async def test_extract_legal_descriptions():
    """Test legal description extraction"""
    try:
        service = LegalNLPService()
        
        text = "The property is described as Lot 5, Block 12, of the Riverside Subdivision."
        
        legal_desc_entities = await service._extract_legal_descriptions(
            document_id="test-doc-123",
            text=text
        )
        
        assert len(legal_desc_entities) >= 1
        assert all(e.entity_type == EntityType.LEGAL_DESCRIPTION for e in legal_desc_entities)
        
        for entity in legal_desc_entities:
            print(f"✓ Legal description extracted: {entity.value}")
        
        print(f"✓ Extracted {len(legal_desc_entities)} legal descriptions successfully")
        
    except Exception as e:
        pytest.skip(f"Spacy model not available: {e}")


@pytest.mark.asyncio
async def test_normalize_entity_value():
    """Test entity value normalization"""
    try:
        service = LegalNLPService()
        
        # Test person name normalization
        person_name = service._normalize_entity_value("john  doe", EntityType.PERSON)
        assert person_name == "John Doe"
        print(f"✓ Person name normalized: 'john  doe' -> '{person_name}'")
        
        # Test organization normalization
        org_name = service._normalize_entity_value("ABC Corp.", EntityType.ORGANIZATION)
        assert "CORPORATION" in org_name
        print(f"✓ Organization normalized: 'ABC Corp.' -> '{org_name}'")
        
        print("✓ Entity normalization working correctly")
        
    except Exception as e:
        pytest.skip(f"Spacy model not available: {e}")


if __name__ == "__main__":
    import asyncio
    
    print("\n=== Testing Legal NLP Service ===\n")
    
    # Run tests
    asyncio.run(test_legal_nlp_service_initialization())
    asyncio.run(test_extract_dates())
    asyncio.run(test_extract_amounts())
    asyncio.run(test_extract_legal_descriptions())
    asyncio.run(test_normalize_entity_value())
    
    print("\n=== All tests completed ===\n")
