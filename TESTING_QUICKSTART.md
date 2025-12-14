# Testing Quick Start

Quick guide to get started with testing the Title Chain Automation System.

## Prerequisites

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install spaCy model
python -m spacy download en_core_web_lg

# 3. Install Tesseract OCR
# Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
# Linux: sudo apt-get install tesseract-ocr
# macOS: brew install tesseract
```

## Quick Test Commands

### Run All Tests

```bash
# Simple
pytest tests/ -v

# Or use the test runner
python run_tests.py --all
```

### Run Specific Test Types

```bash
# Unit tests only
python run_tests.py --unit

# Integration tests only
python run_tests.py --integration

# Performance tests
python run_tests.py --performance

# Quick health check
python run_tests.py --health
```

### Run with Coverage

```bash
python run_tests.py --coverage

# View HTML report
start htmlcov/index.html  # Windows
open htmlcov/index.html   # macOS
```

## Testing Without Full Setup

If you don't have all services running, you can still run unit tests:

```bash
# Run tests that don't require external services
pytest tests/test_data_models.py -v
pytest tests/test_health.py -v
```

## Testing With Services Running

### 1. Start Infrastructure

```bash
# Start required services
docker-compose up -d rabbitmq postgres neo4j minio

# Wait for services to be ready
timeout /t 60  # Windows
sleep 60       # Linux/macOS
```

### 2. Run Integration Tests

```bash
python run_tests.py --integration -v
```

### 3. Run End-to-End Tests

```bash
# Start all services including API and agents
docker-compose -f docker-compose.prod.yml up -d

# Wait for services
timeout /t 60

# Run E2E tests
pytest tests/e2e/ -v
```

## Manual API Testing

### Using Swagger UI

```bash
# 1. Start API
docker-compose up -d api

# 2. Open browser
# Navigate to: http://localhost:8000/docs

# 3. Test endpoints interactively
```

### Using curl

```bash
# Health check
curl http://localhost:8000/health

# Create property
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d '{"property_id": "TEST-001", "address": "123 Test St"}'

# Upload document
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test_data/sample.pdf" \
  -F "property_id=TEST-001"

# Check status
curl http://localhost:8000/api/documents/{document_id}/status
```

## Performance Testing

### Test Small File Processing (Requirement 10.1)

```bash
# Should complete in <10 minutes for <50 documents
pytest tests/test_performance.py::test_small_file_processing -v
```

### Test Large File Processing (Requirement 10.2)

```bash
# Should complete in <30 minutes for 50-200 documents
pytest tests/test_performance.py::test_large_file_processing -v
```

## Troubleshooting Tests

### Tests Fail with "Connection Refused"

```bash
# Ensure services are running
docker-compose ps

# Start missing services
docker-compose up -d
```

### Tests Fail with "ModuleNotFoundError"

```bash
# Install dependencies
pip install -r requirements.txt

# Set PYTHONPATH
set PYTHONPATH=%CD%  # Windows
export PYTHONPATH=$(pwd)  # Linux/macOS
```

### Tests Timeout

```bash
# Increase timeout
pytest tests/ --timeout=300
```

## Next Steps

For comprehensive testing documentation, see:
- **[docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)** - Complete testing guide
- **[docs/DEPLOYMENT_CHECKLIST.md](docs/DEPLOYMENT_CHECKLIST.md)** - Validation procedures

## Quick Reference

```bash
# Run all tests
python run_tests.py --all

# Run with coverage
python run_tests.py --coverage

# Run specific test
python run_tests.py --test tests/test_health.py

# Run health check
python run_tests.py --health

# Verbose output
python run_tests.py --unit -v

# Help
python run_tests.py --help
```

---

**For detailed testing procedures, see [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)**
