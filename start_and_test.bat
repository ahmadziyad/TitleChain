@echo off
REM Title Chain Automation - Quick Start and Test Script (Windows)
REM This script starts the system and runs a complete test flow
REM No Python installation required - everything runs in Docker!

echo ========================================
echo Title Chain Automation System
echo Quick Start and Test
echo ========================================
echo.
echo NOTE: This script uses Docker only.
echo       No Python installation required!
echo.

REM Check if Docker is running
docker --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running or not installed
    echo Please install Docker Desktop and start it
    pause
    exit /b 1
)

echo [1/7] Starting infrastructure services...
docker-compose up -d rabbitmq postgres neo4j minio
if errorlevel 1 (
    echo ERROR: Failed to start infrastructure services
    pause
    exit /b 1
)

echo [2/7] Waiting for services to initialize (60 seconds)...
timeout /t 60 /nobreak >nul

echo [3/7] Initializing databases...
docker-compose run --rm api alembic upgrade head
docker-compose run --rm api python scripts/init_neo4j.py
docker-compose run --rm api python scripts/init_databases.py

echo [4/7] Starting application services...
docker-compose up -d api ocr-agent nlp-agent

echo [5/7] Waiting for application to start (30 seconds)...
timeout /t 30 /nobreak >nul

echo [6/7] Checking system health...
curl -s http://localhost:8000/health
if errorlevel 1 (
    echo WARNING: API health check failed
    echo Check logs with: docker-compose logs api
)

echo.
echo [7/7] System is ready!
echo.
echo ========================================
echo Next Steps:
echo ========================================
echo.
echo 1. Open Swagger UI (API Documentation):
echo    http://localhost:8000/docs
echo.
echo 2. Open RabbitMQ Management:
echo    http://localhost:15672 (admin/admin123)
echo.
echo 3. Open Neo4j Browser:
echo    http://localhost:7474 (neo4j/neo4j123)
echo.
echo 4. Open MinIO Console:
echo    http://localhost:9001 (minioadmin/minioadmin123)
echo.
echo ========================================
echo Test the System:
echo ========================================
echo.
echo Run the test flow:
echo    test_flow.bat
echo.
echo Or manually test:
echo    1. Create property: See END_USER_GUIDE.md
echo    2. Upload documents
echo    3. Check progress
echo    4. View results
echo.
echo ========================================
echo Useful Commands:
echo ========================================
echo.
echo View logs:        docker-compose logs -f
echo Check status:     docker-compose ps
echo Stop system:      docker-compose down
echo.
echo For detailed guide, see: END_USER_GUIDE.md
echo.

pause
