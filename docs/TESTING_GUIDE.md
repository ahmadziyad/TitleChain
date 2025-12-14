# Testing Guide

This guide provides comprehensive instructions for testing the Title Chain Automation System at various levels.

## Table of Contents

- [Overview](#overview)
- [Test Environment Setup](#test-environment-setup)
- [Unit Testing](#unit-testing)
- [Integration Testing](#integration-testing)
- [End-to-End Testing](#end-to-end-testing)
- [Performance Testing](#performance-testing)
- [Manual Testing](#manual-testing)
- [Test Data](#test-data)
- [Continuous Integration](#continuous-integration)

## Overview

The Title Chain Automation System uses a multi-layered testing approach:

1. **Unit Tests**: Test individual components in isolation
2. **Integration Tests**: Test component interactions
3. **End-to-End Tests**: Test complete workflows
4. **Performance Tests**: Validate performance requirements
5. **Manual Tests**: Exploratory and user acceptance testing

### Testing Stack

- **Framework**: pytest
- **Async Testing**: pytest-asyncio
- **Coverage**: pytest-cov
- **HTTP Testing**: httpx, FastAPI TestClient
- **Mocking**: unittest.mock

## Test Environment Setup

### Prerequisites

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install spaCy model for NLP tests
python -m spacy download en_core_web_lg

# Install Tesseract for OCR tests (Windows)
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
# Add to PATH: C:\Program Files\Tesseract-OCR

# Install Tesseract for OCR tests (Linux)
sudo apt-get install tesseract-ocr
```

### Local Development Environment

```bash
# 1. Start infrastructure services
docker-compose up -d rabbitmq postgres neo4j minio

# 2. Wait for services to be ready (60 seconds)
timeout /t 60

# 3. Set up environment variables
copy .env.example .env

# 4. Run database migrations
alembic upgrade head

# 5. Initialize databases
python scripts/init_databases.py
```

### Test Database Setup

```bash
# Create test database
docker exec title-chain-postgres psql -U postgres -c "CREATE DATABASE title_chain_test;"

# Run migrations on test database
set DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/title_chain_test
alembic upgrade head
```

## Unit Testing

Unit tests focus on testing individual components in isolation.

### Running Unit Tests

```bash
# Run all unit tests
pytest tests/ -v

# Run specific test file
pytest tests/test_data_models.py -v

# Run specific test
pytest tests/test_data_models.py::test_document_model -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run tests matching pattern
pytest tests/ -k "test_ocr" -v
```

### Unit Test Examples

#### Testing Data Models

```bash
# Test document models
pytest tests/test_data_models.py -v

# Expected output:
# ✓ test_document_model_creation
# ✓ test_document_validation
# ✓ test_entity_model_creation
# ✓ test_relationship_model_creation
```

#### Testing Services

```bash
# Test storage service
pytest tests/test_storage_and_metadata.py -v

# Test OCR service
pytest tests/test_legal_nlp_service.py -v

# Test NLP service
pytest tests/test_legal_nlp_agent.py -v
```

### Writing Unit Tests

Example unit test structure:

```python
# tests/test_example.py
import pytest
from src.services.example_service import ExampleService

class TestExampleService:
    """Test ExampleService functionality"""
    
    @pytest.fixture
    def service(self):
        """Create service instance"""
        return ExampleService()
    
    def test_basic_functionality(self, service):
        """Test basic service functionality"""
        result = service.process("test input")
        assert result is not None
        assert result.status == "success"
    
    @pytest.mark.asyncio
    async def test_async_functionality(self, service):
        """Test async service functionality"""
        result = await service.async_process("test input")
        assert result is not None
```

## Integration Testing

Integration tests verify that components work together correctly.

### Running Integration Tests

```bash
# Run integration tests (requires running services)
pytest tests/test_document_ingestion.py -v

# Run with specific markers
pytest tests/ -m integration -v
```

### Integration Test Scenarios

#### Document Ingestion Flow

```bash
# Test complete document ingestion
pytest tests/test_document_ingestion.py::test_document_upload_and_processing -v

# This tests:
# 1. Document upload via API
# 2. Message queue publishing
# 3. OCR agent processing
# 4. NLP agent processing
# 5. Database storage
```

#### Message Queue Integration

```bash
# Test RabbitMQ integration
pytest tests/test_message_queue.py -v

# Tests:
# - Message publishing
# - Message consumption
# - Retry logic
# - Dead letter queue
```

#### Database Integration

```bash
# Test PostgreSQL integration
pytest tests/test_postgres_integration.py -v

# Test Neo4j integration
pytest tests/test_neo4j_integration.py -v
```

## End-to-End Testing

E2E tests validate complete user workflows from start to finish.

### Running E2E Tests

```bash
# Ensure all services are running
docker-compose -f docker-compose.prod.yml up -d

# Wait for services to be ready
timeout /t 60

# Run E2E tests
pytest tests/e2e/ -v --tb=short
```

### E2E Test Scenarios

#### Complete Title Chain Generation

```bash
# Test full workflow
pytest tests/e2e/test_title_chain_workflow.py -v

# This tests:
# 1. Upload property documents
# 2. OCR processing
# 3. Entity extraction
# 4. Title chain generation
# 5. Alert generation
# 6. Risk scoring
# 7. Report generation
```

#### Multi-Document Processing

```bash
# Test processing multiple documents
pytest tests/e2e/test_multi_document_processing.py -v
```

### Manual E2E Testing

#### Test Scenario 1: Small Property (Requirement 10.1)

```bash
# 1. Upload test documents (<50 documents)
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d '{"property_id": "TEST-001", "address": "123 Test St"}'

# 2. Upload documents
for i in {1..25}; do
  curl -X POST http://localhost:8000/api/documents/upload \
    -F "file=@test_data/deed_$i.pdf" \
    -F "property_id=TEST-001"
done

# 3. Monitor processing
curl http://localhost:8000/api/properties/TEST-001/progress

# 4. Verify completion time <10 minutes
curl http://localhost:8000/api/properties/TEST-001/metrics
```

#### Test Scenario 2: Large Property (Requirement 10.2)

```bash
# Upload 100 documents and verify processing <30 minutes
# Similar to above but with 100 documents
```

## Performance Testing

Performance tests validate that the system meets performance requirements.

### Running Performance Tests

```bash
# Run performance test suite
python run_performance_tests.py

# Run specific performance tests
pytest tests/test_performance.py -v
```

### Performance Test Scenarios

#### Small File Processing (Requirement 10.1)

```bash
# Test: <50 documents in <10 minutes
pytest tests/test_performance.py::test_small_file_processing -v

# Expected output:
# Documents: 25
# Processing time: 8.5 minutes
# Status: PASSED (< 10 minutes)
```

#### Large File Processing (Requirement 10.2)

```bash
# Test: 50-200 documents in <30 minutes
pytest tests/test_performance.py::test_large_file_processing -v

# Expected output:
# Documents: 150
# Processing time: 25.3 minutes
# Status: PASSED (< 30 minutes)
```

#### Parallel Processing (Requirement 10.3)

```bash
# Test parallel processing capabilities
pytest tests/test_performance.py::test_parallel_processing -v
```

#### Progress Tracking (Requirement 10.4)

```bash
# Test progress tracking at milestones
pytest tests/test_performance.py::test_progress_tracking -v

# Verifies progress updates at:
# - 25% completion
# - 50% completion
# - 75% completion
# - 100% completion
```

### Load Testing

```bash
# Install load testing tool
pip install locust

# Run load test
locust -f tests/load/locustfile.py --host=http://localhost:8000

# Open browser to http://localhost:8089
# Configure:
# - Number of users: 50
# - Spawn rate: 5 users/second
# - Run time: 5 minutes
```

### Stress Testing

```bash
# Test system under heavy load
python tests/stress/stress_test.py

# Tests:
# - Maximum concurrent uploads
# - Queue saturation
# - Database connection limits
# - Memory usage under load
```

## Manual Testing

### API Testing with Swagger UI

```bash
# 1. Start the API
docker-compose up -d api

# 2. Open Swagger UI
# Navigate to: http://localhost:8000/docs

# 3. Test endpoints interactively
# - POST /api/properties - Create property
# - POST /api/documents/upload - Upload document
# - GET /api/properties/{id}/progress - Check progress
# - GET /api/properties/{id}/title-chain - Get title chain
```

### API Testing with curl

#### Create Property

```bash
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d '{
    "property_id": "PROP-001",
    "address": "123 Main St",
    "city": "Springfield",
    "state": "IL",
    "zip_code": "62701"
  }'
```

#### Upload Document

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test_data/sample_deed.pdf" \
  -F "property_id=PROP-001" \
  -F "document_type=deed"
```

#### Check Processing Status

```bash
curl http://localhost:8000/api/documents/{document_id}/status
```

#### Get Title Chain

```bash
curl http://localhost:8000/api/properties/PROP-001/title-chain
```

#### Get Alerts

```bash
curl http://localhost:8000/api/properties/PROP-001/alerts
```

#### Get Risk Score

```bash
curl http://localhost:8000/api/properties/PROP-001/risk-score
```

### Testing with Postman

1. **Import Collection**: Import `tests/postman/TitleChain.postman_collection.json`
2. **Set Environment**: Configure base URL and credentials
3. **Run Collection**: Execute all requests in sequence
4. **Verify Results**: Check response status and data

### Database Verification

#### PostgreSQL Queries

```bash
# Connect to database
docker exec -it title-chain-postgres psql -U postgres -d title_chain

# Check documents
SELECT document_id, property_id, processing_status, confidence 
FROM documents 
ORDER BY uploaded_at DESC 
LIMIT 10;

# Check entities
SELECT entity_id, entity_type, name, confidence 
FROM entities 
WHERE document_id = 'DOC-001';

# Check processing metrics
SELECT property_id, document_count, processing_time_seconds 
FROM processing_metrics 
ORDER BY created_at DESC 
LIMIT 10;
```

#### Neo4j Queries

```bash
# Connect to Neo4j browser
# Navigate to: http://localhost:7474

# Check property nodes
MATCH (p:Property) RETURN p LIMIT 10;

# Check title chain
MATCH path = (p:Property {property_id: 'PROP-001'})-[*]-(e:Entity)
RETURN path;

# Check ownership transfers
MATCH (p:Property)-[:TRANSFERRED_TO]->(e:Entity)
RETURN p.property_id, e.name, e.date
ORDER BY e.date DESC;
```

### Message Queue Verification

```bash
# Open RabbitMQ Management UI
# Navigate to: http://localhost:15672
# Login: admin / admin123

# Check queues:
# - title_chain.document.ingested
# - title_chain.document.ocr.completed
# - title_chain.document.nlp.completed

# Verify:
# - Message rates
# - Queue depth
# - Consumer count
```

## Test Data

### Sample Test Documents

Test documents are located in `tests/fixtures/`:

```
tests/fixtures/
├── documents/
│   ├── deed_sample_1.pdf          # Machine-printed deed
│   ├── deed_sample_2.pdf          # Handwritten deed
│   ├── mortgage_sample_1.pdf      # Mortgage document
│   ├── lien_sample_1.pdf          # Lien document
│   └── release_sample_1.pdf       # Release document
├── images/
│   ├── clean_text.png             # High-quality scan
│   ├── noisy_text.png             # Low-quality scan
│   └── handwritten.png            # Handwritten text
└── expected_results/
    ├── deed_entities.json         # Expected entities
    └── title_chain.json           # Expected title chain
```

### Generating Test Data

```bash
# Generate synthetic test documents
python scripts/generate_test_data.py --count 100 --output tests/fixtures/generated/

# Generate test property data
python scripts/generate_test_properties.py --count 10
```

### Test Data Requirements

For comprehensive testing, you need:

1. **Document Types**:
   - Deeds (warranty, quitclaim, special warranty)
   - Mortgages
   - Liens (mechanic's, tax, judgment)
   - Releases
   - Assignments

2. **Document Quality**:
   - High-quality scans (>300 DPI)
   - Low-quality scans (<150 DPI)
   - Handwritten documents
   - Mixed printed/handwritten

3. **Document Complexity**:
   - Simple (1-2 pages, few entities)
   - Medium (5-10 pages, multiple entities)
   - Complex (20+ pages, many entities)

## Continuous Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: postgres
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      rabbitmq:
        image: rabbitmq:3.12
        options: >-
          --health-cmd "rabbitmq-diagnostics -q ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        python -m spacy download en_core_web_lg
    
    - name: Run tests
      run: |
        pytest tests/ -v --cov=src --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

### Pre-commit Hooks

```bash
# Install pre-commit
pip install pre-commit

# Set up hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

## Test Coverage

### Generating Coverage Reports

```bash
# Run tests with coverage
pytest tests/ --cov=src --cov-report=html --cov-report=term

# Open HTML report
start htmlcov/index.html  # Windows
open htmlcov/index.html   # macOS
xdg-open htmlcov/index.html  # Linux
```

### Coverage Goals

- **Overall**: >80% code coverage
- **Critical Paths**: >95% coverage
  - Document ingestion
  - OCR processing
  - Entity extraction
  - Title chain generation
- **Error Handling**: 100% coverage

### Viewing Coverage

```bash
# Terminal summary
pytest tests/ --cov=src --cov-report=term-missing

# Shows:
# - Coverage percentage per file
# - Missing line numbers
# - Branch coverage
```

## Troubleshooting Tests

### Common Test Failures

#### Database Connection Errors

```bash
# Error: Connection refused
# Solution: Ensure database is running
docker-compose up -d postgres

# Wait for database to be ready
timeout /t 10
```

#### Import Errors

```bash
# Error: ModuleNotFoundError
# Solution: Install dependencies
pip install -r requirements.txt

# Ensure PYTHONPATH is set
set PYTHONPATH=%CD%  # Windows
export PYTHONPATH=$(pwd)  # Linux/macOS
```

#### Async Test Failures

```bash
# Error: RuntimeError: Event loop is closed
# Solution: Use pytest-asyncio
pip install pytest-asyncio

# Mark async tests
@pytest.mark.asyncio
async def test_async_function():
    result = await async_operation()
    assert result is not None
```

#### Timeout Errors

```bash
# Error: Test timeout
# Solution: Increase timeout
pytest tests/ --timeout=300  # 5 minutes

# Or mark specific tests
@pytest.mark.timeout(600)  # 10 minutes
def test_long_running():
    pass
```

### Debug Mode

```bash
# Run tests with verbose output
pytest tests/ -vv

# Show print statements
pytest tests/ -s

# Drop into debugger on failure
pytest tests/ --pdb

# Stop on first failure
pytest tests/ -x
```

### Test Isolation

```bash
# Run tests in isolation
pytest tests/ --forked

# Run tests in random order
pytest tests/ --random-order
```

## Best Practices

### Writing Tests

1. **Follow AAA Pattern**: Arrange, Act, Assert
2. **One Assertion Per Test**: Focus on single behavior
3. **Use Descriptive Names**: `test_should_return_error_when_document_missing`
4. **Mock External Dependencies**: Don't rely on external services
5. **Clean Up Resources**: Use fixtures for setup/teardown

### Test Organization

```
tests/
├── unit/              # Unit tests
│   ├── test_models.py
│   ├── test_services.py
│   └── test_utils.py
├── integration/       # Integration tests
│   ├── test_api.py
│   ├── test_database.py
│   └── test_queue.py
├── e2e/              # End-to-end tests
│   └── test_workflows.py
├── performance/      # Performance tests
│   └── test_performance.py
├── fixtures/         # Test data
│   └── documents/
└── conftest.py       # Shared fixtures
```

### Continuous Testing

```bash
# Watch mode - rerun tests on file changes
pytest-watch tests/

# Run tests before commit
git config core.hooksPath .githooks
```

## Quick Reference

### Common Commands

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_health.py -v

# Run tests matching pattern
pytest tests/ -k "test_ocr" -v

# Run marked tests
pytest tests/ -m integration -v

# Run in parallel
pytest tests/ -n auto

# Generate HTML report
pytest tests/ --html=report.html --self-contained-html
```

### Test Markers

```python
# Mark as integration test
@pytest.mark.integration

# Mark as slow test
@pytest.mark.slow

# Mark as async test
@pytest.mark.asyncio

# Skip test
@pytest.mark.skip(reason="Not implemented yet")

# Skip if condition
@pytest.mark.skipif(sys.platform == "win32", reason="Unix only")
```

## References

- [pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [Requirements Document](../.kiro/specs/title-chain-automation/requirements.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

---

**Document Version**: 1.0.0  
**Last Updated**: 2024  
**Maintained By**: Title Chain Development Team
