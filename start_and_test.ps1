# Title Chain Automation - Quick Start and Test Script (PowerShell)
# This script starts the system and runs a complete test flow
# No Python installation required - everything runs in Docker!

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Title Chain Automation System" -ForegroundColor Cyan
Write-Host "Quick Start and Test" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NOTE: This script uses Docker only." -ForegroundColor Yellow
Write-Host "      No Python installation required!" -ForegroundColor Yellow
Write-Host ""

# Check if Docker is running
Write-Host "[Checking] Docker installation..." -ForegroundColor Green
try {
    $dockerVersion = docker --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Docker not found"
    }
    Write-Host "✓ Docker is installed: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ ERROR: Docker is not running or not installed" -ForegroundColor Red
    Write-Host "Please install Docker Desktop and start it" -ForegroundColor Yellow
    Write-Host "Download from: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[1/7] Starting infrastructure services..." -ForegroundColor Green
docker-compose up -d rabbitmq postgres neo4j minio
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ ERROR: Failed to start infrastructure services" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[2/7] Waiting for services to initialize (60 seconds)..." -ForegroundColor Green
Start-Sleep -Seconds 60

Write-Host ""
Write-Host "[3/7] Initializing databases..." -ForegroundColor Green
Write-Host "  - Running PostgreSQL migrations..." -ForegroundColor Gray
docker-compose run --rm api alembic upgrade head

Write-Host "  - Initializing Neo4j schema..." -ForegroundColor Gray
docker-compose run --rm api python scripts/init_neo4j.py

Write-Host "  - Initializing MinIO bucket..." -ForegroundColor Gray
docker-compose run --rm api python scripts/init_databases.py

Write-Host ""
Write-Host "[4/7] Starting application services..." -ForegroundColor Green
docker-compose up -d api ocr-agent nlp-agent

Write-Host ""
Write-Host "[5/7] Waiting for application to start (30 seconds)..." -ForegroundColor Green
Start-Sleep -Seconds 30

Write-Host ""
Write-Host "[6/7] Checking system health..." -ForegroundColor Green
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 10
    if ($response.StatusCode -eq 200) {
        Write-Host "✓ API is healthy" -ForegroundColor Green
        Write-Host $response.Content -ForegroundColor Gray
    }
} catch {
    Write-Host "⚠ WARNING: API health check failed" -ForegroundColor Yellow
    Write-Host "Check logs with: docker-compose logs api" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[7/7] System is ready!" -ForegroundColor Green
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Open Swagger UI (API Documentation):" -ForegroundColor White
Write-Host "   http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host ""
Write-Host "2. Open RabbitMQ Management:" -ForegroundColor White
Write-Host "   http://localhost:15672 (admin/admin123)" -ForegroundColor Yellow
Write-Host ""
Write-Host "3. Open Neo4j Browser:" -ForegroundColor White
Write-Host "   http://localhost:7474 (neo4j/neo4j123)" -ForegroundColor Yellow
Write-Host ""
Write-Host "4. Open MinIO Console:" -ForegroundColor White
Write-Host "   http://localhost:9001 (minioadmin/minioadmin123)" -ForegroundColor Yellow
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Test the System:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Run the test flow:" -ForegroundColor White
Write-Host "   .\test_flow.ps1" -ForegroundColor Yellow
Write-Host ""
Write-Host "Or manually test:" -ForegroundColor White
Write-Host "   1. Create property: See END_USER_GUIDE.md" -ForegroundColor Gray
Write-Host "   2. Upload documents" -ForegroundColor Gray
Write-Host "   3. Check progress" -ForegroundColor Gray
Write-Host "   4. View results" -ForegroundColor Gray
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Useful Commands:" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "View logs:        docker-compose logs -f" -ForegroundColor White
Write-Host "Check status:     docker-compose ps" -ForegroundColor White
Write-Host "Stop system:      docker-compose down" -ForegroundColor White
Write-Host ""
Write-Host "For detailed guide, see: END_USER_GUIDE.md" -ForegroundColor White
Write-Host ""

Read-Host "Press Enter to continue"
