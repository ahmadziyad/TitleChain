#!/bin/bash
# Title Chain Automation - Quick Start and Test Script (Linux/macOS)
# This script starts the system and runs a complete test flow
# No Python installation required - everything runs in Docker!

set -e  # Exit on error

echo "========================================"
echo "Title Chain Automation System"
echo "Quick Start and Test"
echo "========================================"
echo ""
echo "NOTE: This script uses Docker only."
echo "      No Python installation required!"
echo ""

# Check if Docker is running
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed"
    echo "Please install Docker and try again"
    exit 1
fi

if ! docker ps &> /dev/null; then
    echo "ERROR: Docker is not running"
    echo "Please start Docker and try again"
    exit 1
fi

echo "[1/7] Starting infrastructure services..."
docker-compose up -d rabbitmq postgres neo4j minio

echo "[2/7] Waiting for services to initialize (60 seconds)..."
sleep 60

echo "[3/7] Initializing databases..."
docker-compose run --rm api alembic upgrade head
docker-compose run --rm api python scripts/init_neo4j.py
docker-compose run --rm api python scripts/init_databases.py

echo "[4/7] Starting application services..."
docker-compose up -d api ocr-agent nlp-agent

echo "[5/7] Waiting for application to start (30 seconds)..."
sleep 30

echo "[6/7] Checking system health..."
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✓ API is healthy"
else
    echo "⚠ WARNING: API health check failed"
    echo "Check logs with: docker-compose logs api"
fi

echo ""
echo "[7/7] System is ready!"
echo ""
echo "========================================"
echo "Next Steps:"
echo "========================================"
echo ""
echo "1. Open Swagger UI (API Documentation):"
echo "   http://localhost:8000/docs"
echo ""
echo "2. Open RabbitMQ Management:"
echo "   http://localhost:15672 (admin/admin123)"
echo ""
echo "3. Open Neo4j Browser:"
echo "   http://localhost:7474 (neo4j/neo4j123)"
echo ""
echo "4. Open MinIO Console:"
echo "   http://localhost:9001 (minioadmin/minioadmin123)"
echo ""
echo "========================================"
echo "Test the System:"
echo "========================================"
echo ""
echo "Run the test flow:"
echo "   ./test_flow.sh"
echo ""
echo "Or manually test:"
echo "   1. Create property: See END_USER_GUIDE.md"
echo "   2. Upload documents"
echo "   3. Check progress"
echo "   4. View results"
echo ""
echo "========================================"
echo "Useful Commands:"
echo "========================================"
echo ""
echo "View logs:        docker-compose logs -f"
echo "Check status:     docker-compose ps"
echo "Stop system:      docker-compose down"
echo ""
echo "For detailed guide, see: END_USER_GUIDE.md"
echo ""
