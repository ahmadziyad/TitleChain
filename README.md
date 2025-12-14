# Title Chain Automation System

An MCP-enabled automated title chain extraction and validation system that processes historical property documents using Agent-to-Agent (A2A) pipelines.

## Overview

This system automates the extraction, validation, and analysis of property title documents including deeds, mortgages, liens, easements, probate documents, and surveys. It uses specialized agents communicating through an A2A pipeline to process documents from ingestion through risk scoring.

## Architecture

- **Document Ingestion Agent**: Processes and classifies documents
- **OCR Agent**: Extracts text from scanned and handwritten documents
- **Legal NLP Agent**: Extracts legal entities and relationships
- **Underwriting Rules Agent**: Applies title insurance validation rules
- **Risk Scoring Agent**: Calculates risk scores based on identified issues
- **Output Generators**: Produce title chains, encumbrance lists, alerts, and checklists

## Prerequisites

### For Testing (Recommended)
- **Docker Desktop** (Windows/Mac) or **Docker Engine** (Linux)
- **That's it!** No Python installation needed for testing

### For Development (Optional)
- Python 3.11+
- Tesseract OCR
- All Python dependencies in requirements.txt

> **Note:** If you encounter Python installation issues (especially `psycopg2-binary` on Windows), see [QUICK_FIX.md](QUICK_FIX.md)

## Quick Start

### Option 1: Automated Setup (Recommended)

**Windows PowerShell:**
```powershell
# Start system and run test
.\start_and_test.ps1

# Or just test the flow
.\test_flow.ps1
```

**Windows Command Prompt:**
```cmd
# Start system and run test
.\start_and_test.bat

# Or just test the flow
.\test_flow.bat
```

**Linux/macOS:**
```bash
# Make scripts executable
chmod +x start_and_test.sh test_flow.sh

# Start system and run test
./start_and_test.sh

# Or just test the flow
./test_flow.sh
```

> **PowerShell Users:** See [POWERSHELL_QUICKSTART.md](POWERSHELL_QUICKSTART.md) for detailed instructions

### Option 2: Manual Setup

#### 1. Clone and Setup

```bash
# Copy environment configuration
cp .env.example .env

# Edit .env with your configuration (optional for local testing)
```

#### 2. Start Infrastructure Services

```bash
# Start all services (RabbitMQ, PostgreSQL, Neo4j, MinIO)
docker-compose up -d rabbitmq postgres neo4j minio

# Wait for services to initialize (60 seconds)
```

#### 3. Initialize Databases

```bash
# Run database migrations
docker-compose run --rm api alembic upgrade head

# Initialize Neo4j schema
docker-compose run --rm api python scripts/init_neo4j.py

# Initialize MinIO bucket
docker-compose run --rm api python scripts/init_databases.py
```

#### 4. Start Application Services

```bash
# Start API and processing agents
docker-compose up -d api ocr-agent nlp-agent

# Check service health
docker-compose ps
```

The API will be available at `http://localhost:8000`

### Verify Installation

```bash
# Check API health
curl http://localhost:8000/health

# Open Swagger UI
# Navigate to: http://localhost:8000/docs
```

## Services

### RabbitMQ Management
- URL: http://localhost:15672
- Username: admin
- Password: admin123

### PostgreSQL
- Host: localhost:5432
- Database: title_chain
- Username: postgres
- Password: postgres123

### Neo4j Browser
- URL: http://localhost:7474
- Username: neo4j
- Password: neo4j123

### MinIO Console
- URL: http://localhost:9001
- Username: minioadmin
- Password: minioadmin123

## Project Structure

```
.
├── src/
│   ├── agents/          # Agent implementations
│   ├── api/             # API endpoints and routes
│   ├── config/          # Configuration management
│   ├── infrastructure/  # Message queue, storage, databases
│   ├── models/          # Data models and schemas
│   ├── repositories/    # Data access layer
│   ├── services/        # Business logic services
│   ├── utils/           # Utility functions
│   └── main.py          # Application entry point
├── scripts/             # Database and deployment scripts
├── tests/               # Test files
├── docker-compose.yml   # Local development services
├── requirements.txt     # Python dependencies
└── .env.example         # Environment configuration template
```

## Testing the Complete Flow

### Quick Test

```bash
# Windows
test_flow.bat

# Linux/macOS
./test_flow.sh
```

### Manual Testing

See **[END_USER_GUIDE.md](END_USER_GUIDE.md)** for step-by-step instructions on:
1. Creating properties
2. Uploading documents
3. Monitoring processing
4. Viewing results (title chains, alerts, risk scores)

### Running Automated Tests

```bash
# Run all tests
python run_tests.py --all

# Run specific test types
python run_tests.py --unit
python run_tests.py --integration
python run_tests.py --performance

# Run with coverage
python run_tests.py --coverage
```

For detailed testing documentation, see **[docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)**

## Development

### Code Quality

```bash
# Format code
black src/

# Lint code
flake8 src/

# Type checking
mypy src/
```

## Performance Requirements

- **Small files** (<50 documents): Process within 10 minutes
- **Large files** (50-200 documents): Process within 30 minutes
- **Parallel processing**: Enabled for independent documents

## API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Documentation

### For End Users
- **[END_USER_GUIDE.md](END_USER_GUIDE.md)** - Complete guide for running and testing the system
- **[TESTING_QUICKSTART.md](TESTING_QUICKSTART.md)** - Quick testing guide

### For Developers and Operators
- **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Production deployment guide
- **[docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)** - Comprehensive testing guide
- **[docs/CONFIGURATION_GUIDE.md](docs/CONFIGURATION_GUIDE.md)** - Configuration reference
- **[docs/OPERATIONS.md](docs/OPERATIONS.md)** - Operational procedures
- **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** - Troubleshooting guide
- **[docs/README.md](docs/README.md)** - Documentation index

## Stopping the System

```bash
# Stop all services
docker-compose down

# Stop and remove all data (clean slate)
docker-compose down -v
```

## License

Proprietary - All rights reserved
