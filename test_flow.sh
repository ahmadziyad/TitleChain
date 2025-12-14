#!/bin/bash
# Title Chain Automation - Test Flow Script (Linux/macOS)
# This script tests the complete document processing flow

set -e  # Exit on error

echo "========================================"
echo "Title Chain Automation System"
echo "Complete Flow Test"
echo "========================================"
echo ""

# Check if API is running
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "ERROR: API is not running"
    echo "Please start the system first with: ./start_and_test.sh"
    exit 1
fi

echo "[1/6] Creating test property..."
curl -X POST http://localhost:8000/api/properties \
  -H "Content-Type: application/json" \
  -d '{"property_id":"TEST-001","address":"123 Main St","city":"Springfield","state":"IL","zip_code":"62701"}'
echo ""
echo ""

echo "[2/6] Checking if test documents exist..."
if [ ! -d "test_data" ]; then
    echo "Creating test_data directory..."
    mkdir test_data
    echo ""
    echo "NOTE: Please place test PDF documents in the test_data folder"
    echo "Expected files:"
    echo "  - test_data/deed_001.pdf"
    echo "  - test_data/mortgage_001.pdf"
    echo "  - test_data/lien_001.pdf"
    echo ""
    echo "After adding documents, run this script again"
    exit 0
fi

echo "[3/6] Uploading test documents..."
count=0
for file in test_data/*.pdf; do
    if [ -f "$file" ]; then
        count=$((count + 1))
        echo "Uploading: $file"
        curl -X POST http://localhost:8000/api/documents/upload \
          -F "file=@$file" \
          -F "property_id=TEST-001" \
          -F "document_type=deed"
        echo ""
        sleep 2
    fi
done

if [ $count -eq 0 ]; then
    echo "No PDF files found in test_data folder"
    echo "Please add test documents and run again"
    exit 0
fi

echo ""
echo "Uploaded $count documents"
echo ""

echo "[4/6] Waiting for processing (60 seconds)..."
echo "This allows time for OCR and NLP processing"
sleep 60

echo ""
echo "[5/6] Checking processing progress..."
curl -s http://localhost:8000/api/properties/TEST-001/progress
echo ""
echo ""

echo "[6/6] Retrieving results..."
echo ""
echo "--- Title Chain ---"
curl -s http://localhost:8000/api/properties/TEST-001/title-chain
echo ""
echo ""

echo "--- Alerts ---"
curl -s http://localhost:8000/api/properties/TEST-001/alerts
echo ""
echo ""

echo "--- Risk Score ---"
curl -s http://localhost:8000/api/properties/TEST-001/risk-score
echo ""
echo ""

echo "========================================"
echo "Test Complete!"
echo "========================================"
echo ""
echo "View detailed results:"
echo "  - Swagger UI: http://localhost:8000/docs"
echo "  - Neo4j Browser: http://localhost:7474"
echo "  - RabbitMQ: http://localhost:15672"
echo ""
echo "Check logs:"
echo "  docker-compose logs -f"
echo ""
echo "For more information, see: END_USER_GUIDE.md"
echo ""
